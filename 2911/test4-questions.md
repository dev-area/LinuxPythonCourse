<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test4.pcap

‏תרגיל באבחון בעיות HTTP עם tshark. כל התשובות נבדקו מול הקובץ `test4.pcap` (tshark 4.6.1), ולכל שאלה יש הפקודה שמוצאת את התשובה.

‏**על הקובץ:** 127 חבילות בכ-82 שניות, ב-13 חיבורי TCP. הלכידה נעשתה בצד של הלקוח (`192.168.1.10`). שרת האתר `www.example.net` הוא nginx בכתובת `203.0.113.20`, ויש גם שרת פיתוח פנימי בכתובת `192.168.1.20`. ה-TCP בקובץ תקין לגמרי, כך שכל הבעיות הן ב-HTTP עצמו.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test4.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. סקירה כללית

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> אילו קודי תשובה יש בקובץ, וכמה מהם שגיאות?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y http.response -T fields -e http.response.code | sort | uniq -c
tshark -r test4.pcap -q -z http,stat,
```

</div>

| ‏קוד | ‏שם | ‏כמה |
|---|---|---|
| 200 | OK | 5 |
| 301 | Moved Permanently | 1 |
| 400 | Bad Request | 1 |
| 401 | Unauthorized | 1 |
| 403 | Forbidden | 1 |
| 404 | Not Found | 1 |
| 413 | Request Entity Too Large | 1 |
| 500 | Internal Server Error | 1 |
| 502 | Bad Gateway | 1 |
| 503 | Service Unavailable | 1 |
| 504 | Gateway Time-out | 1 |

‏יש 15 תשובות. 9 מהן שגיאות (קוד 400 ומעלה): 5 שגיאות 4xx ו-4 שגיאות 5xx. ה-301 הוא לא שגיאה, אלא הפניה.

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "http.response.code >= 400" | wc -l
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> מה ההבדל בין שגיאת 4xx לשגיאת 5xx, ולמה זה חשוב באבחון?</summary>

| ‏קבוצה | ‏משמעות | ‏את מי בודקים |
|---|---|---|
| 1xx | ‏מידע, הבקשה בטיפול (`100 Continue`) | — |
| 2xx | ‏הצלחה | — |
| 3xx | ‏הפניה למקום אחר | ‏את הכתובת ב-`Location` |
| 4xx | ‏הבעיה בבקשה: כתובת שגויה, אין הרשאה, בקשה לא תקינה | ‏את הלקוח: ה-URL, ההרשאות, הכותרות |
| 5xx | ‏הבקשה תקינה, אבל השרת נכשל | ‏את השרת, את האפליקציה ואת מה שמאחורי ה-proxy |

‏זו ההחלטה הראשונה באבחון: 4xx אומר שצריך לתקן את הבקשה, ו-5xx אומר שאין טעם לשלוח את אותה בקשה שוב עד שמתקנים את השרת (חוץ מ-503, ראו ש10).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> כמה חיבורי TCP יש, ובאילו מהם נשלחה יותר מבקשה אחת?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -q -z conv,tcp
tshark -r test4.pcap -Y http.request -T fields -e tcp.stream | sort -n | uniq -c
```

</div>

‏יש 13 חיבורים (streams 0 עד 12). בשלושה מהם נשלחו שתי בקשות באותו חיבור:

- ‏stream 0 — העמוד `/` ואחריו `/favicon.ico`.
- ‏stream 1 — `/old-page` ואחריו `/new-page`.
- ‏stream 2 — `/admin/` פעמיים.

‏זה **keep-alive**: ב-HTTP/1.1 החיבור נשאר פתוח אחרי התשובה, כדי לא לשלם שוב על לחיצת יד של TCP (ועם HTTPS גם על לחיצת יד של TLS). החיבור נסגר רק אם אחד הצדדים שולח `Connection: close` או סוגר אותו.

</details>

---

## ‏02. שגיאות של הלקוח (4xx) והפניות

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> בחיבור הראשון יש <code>404</code>. האם זו תקלה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "tcp.stream == 0 && http" -T fields \
  -e frame.number -e http.request.uri -e http.response.code -e http.user_agent
```

</div>

‏הבקשה ל-`/favicon.ico` (מסגרת 7) קיבלה `404` במסגרת 8. ה-User-Agent הוא Firefox. דפדפן מבקש את האייקון של האתר בעצמו, גם כשהעמוד לא מפנה אליו. זה לא שבר את העמוד, שקיבל `200` במסגרת 5.

‏זו תקלה קוסמטית בלבד, אבל היא ממלאת את לוג השגיאות של השרת. בבדיקה של לוג גישה (`access.log`) כדאי לסנן אותה לפני שמחפשים בעיות אמיתיות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> לאן הופנתה הבקשה ל-<code>/old-page</code>, ומה ההבדל בין 301, 302, 307 ו-308?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y http.location -T fields -e frame.number -e http.response.code -e http.location
```

</div>

‏מסגרת 17: `301` עם `Location: http://www.example.net/new-page`. הלקוח שלח מיד בקשה לכתובת החדשה (מסגרת 19), באותו חיבור, וקיבל `200`.

| ‏קוד | ‏קבוע? | ‏האם השיטה (POST) נשמרת? |
|---|---|---|
| 301 | ‏קבוע — דפדפנים ומנועי חיפוש זוכרים אותו | ‏לא בהכרח, לקוחות רבים הופכים POST ל-GET |
| 302 | ‏זמני | ‏לא בהכרח |
| 307 | ‏זמני | ‏כן |
| 308 | ‏קבוע | ‏כן |

‏שתי בעיות נפוצות: לולאת הפניות (A מפנה ל-B ו-B ל-A, הדפדפן מציג "too many redirects"), ו-301 שגוי שהדפדפן זוכר גם אחרי שתיקנו את השרת. ב-curl צריך `-L` כדי לעקוב אחרי הפניה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> בחיבור 2 יש <code>401</code> ואחריו <code>200</code>. מה קרה, ומה הבעיה האבטחתית?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "http.www_authenticate || http.authorization" -T fields \
  -e frame.number -e http.www_authenticate -e http.authorization -e http.authbasic
```

</div>

1. ‏מסגרת 28: בקשה ל-`/admin/` בלי פרטי הזדהות.
2. ‏מסגרת 29: `401 Unauthorized` עם `WWW-Authenticate: Basic realm="Admin area"`. השרת אומר: צריך הזדהות, ובשיטת Basic.
3. ‏מסגרת 31: אותה בקשה עם `Authorization: Basic c3R1ZGVudDpQYXNzdzByZA==`, ובמסגרת 32 התשובה היא `200`.

‏**הבעיה:** Basic auth הוא רק Base64 של `user:password`, לא הצפנה. tshark מפענח אותו בעצמו בשדה `http.authbasic`, והתוצאה היא `student:Passw0rd`. אפשר לפענח גם בלי tshark:

<div dir="ltr" align="left">

```bash
echo c3R1ZGVudDpQYXNzdzByZA== | base64 -d
```

</div>

‏כל מי שנמצא בדרך (Wi-Fi ציבורי, נתב, ספק) רואה את הסיסמה. Basic auth מקובל רק מעל HTTPS.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> מה ההבדל בין <code>401</code> ל-<code>403</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "http.response.code == 401 || http.response.code == 403" -T fields \
  -e frame.number -e http.response.code -e http.request.uri
```

</div>

- ‏**401** (מסגרת 29, `/admin/`) — "לא יודע מי אתה". צריך להזדהות, והשרת מצרף `WWW-Authenticate` שאומר איך. אחרי הזדהות נכונה הבקשה תצליח.
- ‏**403** (מסגרת 41, `/reports/annual-2026.pdf`) — "אני יודע, ואסור לך". הזדהות נוספת לא תעזור.

‏בשרת לינוקס, `403` הוא הרבה פעמים בעיה בצד השרת ולא בהרשאות של המשתמש: הקובץ שייך למשתמש אחר ול-nginx (`www-data`) אין הרשאת קריאה, אין הרשאת `x` על אחת התיקיות בדרך, או ש-SELinux/AppArmor חוסמים. בודקים עם `namei -l /path/to/file`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> למה הבקשה במסגרת 117 קיבלה <code>400 Bad Request</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y http.request -T fields -e frame.number -e http.host -e http.user_agent
tshark -r test4.pcap -q -z follow,tcp,ascii,12
```

</div>

‏בבקשה של מסגרת 117 אין כותרת `Host`, והיא נשלחה מ-`python-script/1.0` — סקריפט שמישהו כתב בעצמו. ב-HTTP/1.1 הכותרת `Host` חובה, כי על אותה כתובת IP יושבים הרבה אתרים (virtual hosting) והשרת צריך לדעת לאיזה מהם הבקשה. בלי `Host` השרת מחזיר `400` ומוסיף `Connection: close`.

‏זה גם ההסבר לשגיאות כמו "404 על כל האתר" כשניגשים לשרת לפי כתובת IP: הבקשה מגיעה עם `Host` של IP, ו-nginx מגיש את האתר שמוגדר כ-`default_server`. לבדיקה עוקפים DNS עם `curl --resolve www.example.net:80:203.0.113.20 http://www.example.net/`.

</details>

---

## ‏03. שגיאות של השרת (5xx) ו-proxy

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> מה השרת החזיר ל-POST במסגרת 49, ומה הבעיה בתשובה עצמה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -q -z follow,tcp,ascii,4
```

</div>

הבקשה היא `POST /api/orders` עם גוף JSON (‏`"item":"usb-cable","qty":2`). התשובה, אחרי 0.187 שניות, היא `500 Internal Server Error` עם הגוף:

<div dir="ltr" align="left">

```text
{"error":"database error","detail":"relation \"orders\" does not exist"}
```

</div>

- ‏**מה קרה:** האפליקציה קיבלה את הבקשה, אבל הטבלה `orders` לא קיימת במסד הנתונים (זה ניסוח השגיאה של PostgreSQL). כנראה migration שלא רץ אחרי עדכון גרסה. הבקשה של הלקוח תקינה, ולכן זה 5xx ולא 4xx.
- ‏**הבעיה בתשובה:** השרת חושף פרטים פנימיים — סוג המסד ושם הטבלה. בסביבת ייצור מחזירים ללקוח הודעה כללית, ואת הפרטים כותבים רק ללוג של השרת.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> בקובץ יש <code>502</code>, <code>503</code> ו-<code>504</code>. מה ההבדל ביניהם?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "http.response.code >= 502" -T fields \
  -e frame.number -e http.response.code -e http.time -e http.request.uri
tshark -r test4.pcap -Y 'http.response.line contains "Retry-After"' -T fields -e frame.number -e http.response.line
```

</div>

‏כל השלושה מגיעים מה-nginx, שעובד כ-reverse proxy מול שרת אפליקציה (backend) שמאחוריו:

| ‏קוד | ‏מסגרת | ‏זמן | ‏מה קרה | ‏איפה מחפשים |
|---|---|---|---|---|
| 502 Bad Gateway | 59 | 0.012 s | ‏nginx לא הצליח לדבר עם ה-backend: הוא לא רץ, או החזיר תשובה לא תקינה | ‏האם ה-backend רץ (`systemctl status`, `ss -tlnp`), `error.log` של nginx ("connection refused") |
| 503 Service Unavailable | 83 | 0.009 s | ‏השרת לא זמין זמנית, בכוונה: תחזוקה או עומס | ‏`Retry-After: 120` — לנסות שוב בעוד 120 שניות |
| 504 Gateway Time-out | 123 | 60.004 s | ‏ה-backend קיבל את הבקשה ולא ענה בזמן | ‏למה ה-backend איטי (שאילתה כבדה, נעילה), ו-`proxy_read_timeout` |

‏רמז מהזמנים: 502 מגיע מהר, כי החיבור ל-backend נכשל מיד. 504 מגיע בדיוק אחרי ה-timeout.

‏503 הוא היחיד מבין שגיאות ה-5xx שבו נכון לנסות שוב אוטומטית, ו-`Retry-After` אומר מתי.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> הבקשה ל-<code>/api/export</code> נשלחה בשנייה 22, אבל התשובה היא החבילה כמעט האחרונה בקובץ. למה, ומה המספר 60 אומר?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "tcp.stream == 7" -T fields -e frame.number -e frame.time_relative -e _ws.col.Info
```

</div>

הבקשה היא מסגרת 77 (שנייה 22.011), השרת אישר אותה ב-TCP אחרי 10ms (מסגרת 78), והתשובה `504` הגיעה במסגרת 123, בשנייה 82.015. ‏`http.time` הוא 60.004.

‏בזמן הזה נפתחו ונסגרו חמישה חיבורים אחרים, ולכן התשובה מופיעה בסוף הקובץ. **מספרי מסגרות לא מסודרים לפי חיבור.** לכן מסננים לפי `tcp.stream` ולא מחפשים את התשובה "בחבילה הבאה".

‏60 שניות זה ערך ברירת המחדל של `proxy_read_timeout` ב-nginx. זמן עגול כזה הוא כמעט תמיד timeout שמוגדר במקום כלשהו, ולא זמן אמיתי של עבודה. אם ה-export באמת צריך יותר זמן, מגדילים את ה-timeout רק ל-location הזה, או מעבירים את העבודה לרקע.

</details>

---

## ‏04. זמנים

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> אילו בקשות לקחו יותר משנייה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "http.time > 1" -T fields -e frame.number -e http.time -e http.response.code -e http.request.uri
```

</div>

| ‏מסגרת | ‏זמן | ‏קוד | URI |
|---|---|---|---|
| 69 | 4.812 s | 200 | `/api/search?q=linux&limit=50` |
| 123 | 60.004 s | 504 | `/api/export?year=2026` |

‏`http.time` נמדד מהבקשה ועד התחלת התשובה (Time To First Byte). שאר הבקשות לקחו פחות מ-0.2 שניות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> החיפוש במסגרת 69 לקח 4.8 שניות. האשמה ברשת או בשרת?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "tcp.stream == 6" -T fields -e frame.number -e frame.time_relative -e tcp.len -e _ws.col.Info
```

</div>

| ‏מסגרת | ‏זמן | ‏מה |
|---|---|---|
| 64–66 | 15.000–15.0105 | ‏לחיצת יד, RTT של 10ms |
| 67 | 15.011 | ‏הבקשה |
| 68 | 15.021 | ‏ACK של TCP מהשרת — אחרי 10ms |
| 69 | 19.823 | ‏התשובה — אחרי עוד 4.8 שניות |

‏הרשת בסדר: לחיצת היד וה-ACK על הבקשה לקחו 10ms, ואין שידורים חוזרים (`tcp.analysis.flags` ריק בכל הקובץ). ה-ACK במסגרת 68 אומר שהבקשה הגיעה לשרת, ומערכת ההפעלה שלו אישרה אותה. את 4.8 השניות שאחר כך בילתה האפליקציה. גם התשובה עצמה מודה בזה: `"took_ms":4790`.

‏זו השיטה הכללית: **RTT קצר ו-TTFB ארוך = בעיה בשרת. RTT ארוך או שידורים חוזרים = בעיה ברשת.**

</details>

---

## ‏05. דברים ש-tshark לא מראה מעצמו

<details dir="rtl" align="right">
<summary>‏<b>ש14.</b> יש תשובת <code>413</code> במסגרת 92, אבל לא רואים לאיזו בקשה. איפה הבקשה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y http.request -T fields -e frame.number -e http.request.method | grep POST
tshark -r test4.pcap -o http.desegment_body:FALSE -Y "http.request.method == POST" -T fields \
  -e frame.number -e http.request.uri -e http.content_length_header
```

</div>

‏בלי האפשרות, tshark מראה רק POST אחד (מסגרת 49). עם האפשרות מופיע גם השני: מסגרת 91, `POST /upload` עם `Content-Length: 52428800` (50MB) ו-`Expect: 100-continue`.

‏**למה הוא הוסתר:** tshark מרכיב את גוף הבקשה לפני שהוא מציג אותה כ-HTTP. הכותרות הבטיחו 50MB, אז tshark חיכה לגוף, שלא הגיע אף פעם. בברירת המחדל מסגרת 91 מוצגת כ-TCP רגיל עם `Len=174`.

‏**למה הגוף לא נשלח:** זה בדיוק התפקיד של `Expect: 100-continue`. הלקוח שולח רק את הכותרות, ומחכה ש-השרת יענה `100 Continue` לפני שהוא שולח 50MB. השרת ענה מיד `413 Request Entity Too Large` (ב-nginx המגבלה היא `client_max_body_size`, וברירת המחדל שלה 1MB), וסגר את החיבור. כך נחסכה העלאה של 50MB לחינם.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש15.</b> איזו בקשה לא קיבלה תשובה בכלל, ומה קרה בחיבור שלה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -2 -Y "http.request && !http.response_in" -T fields -e frame.number -e http.request.uri
tshark -r test4.pcap -Y "tcp.stream == 10" -T fields -e frame.number -e frame.time_relative -e ip.src -e _ws.col.Info
```

</div>

‏בקשה אחת: מסגרת 100, `GET /download/debian-13.iso`. כמו ב-DNS, ל-`http.response_in` צריך `-2`. בלי הדגל, tshark עוד לא ראה את התשובות כשהוא מגיע לבקשה, ולכן כל 15 הבקשות נראות "בלי תשובה".

‏בחיבור עצמו: השרת אישר את הבקשה ב-TCP, ואחרי 0.3 שניות שלח FIN (מסגרת 102) בלי אף בית של תשובה. ב-curl זה נראה כך: `curl: (52) Empty reply from server`.

‏סיבות נפוצות: האפליקציה קרסה תוך כדי טיפול בבקשה (worker שנהרג, למשל ע"י OOM killer), timeout בין שרתים, או proxy שמסרב לבקשה בלי להסביר. בודקים את לוג השגיאות של השרת ו-`journalctl -k` בזמן הזה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש16.</b> שרת הפיתוח עובד בפורט 5000, שהוא לא פורט HTTP רגיל. איך tshark ידע שזה HTTP?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "tcp.port == 5000" -T fields -e frame.number -e _ws.col.Protocol
tshark -r test4.pcap --disable-heuristic http_tcp -Y "tcp.port == 5000" -T fields -e frame.number -e _ws.col.Protocol
tshark -r test4.pcap --disable-heuristic http_tcp -d tcp.port==5000,http -Y "tcp.port == 5000 && http"
```

</div>

‏tshark מזהה פרוטוקול בשתי דרכים:

1. ‏**לפי פורט** — לפורט 80, 8080 ועוד יש רשימה קבועה.
2. ‏**היוריסטיקה** — tshark מסתכל על תוכן החבילה. ההיוריסטיקה `http_tcp` רואה שורה שמתחילה ב-`GET /health HTTP/1.1`, ומזהה HTTP בכל פורט. ב-tshark 4.6.1 היא מופעלת בברירת המחדל.

‏עם `--disable-heuristic http_tcp` מסגרות 108–109 מוצגות כ-TCP רגיל. עם `-d tcp.port==5000,http` (Decode As) מכריחים את tshark לפענח פורט מסוים כפרוטוקול מסוים. זה הכלי כשהיוריסטיקה לא מזהה, למשל כשהבקשה מפוצלת לכמה חבילות, או בגרסאות ישנות.

</details>

---

## ‏06. אבטחה וכלים

<details dir="rtl" align="right">
<summary>‏<b>ש17.</b> מה אפשר ללמוד על השרתים מהתשובות עצמן?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y http.response -T fields -e ip.src -e http.server | sort | uniq -c
```

</div>

| ‏כמה | ‏שרת | `Server` |
|---|---|---|
| 14 | `203.0.113.20` | `nginx/1.26.3` |
| 1 | `192.168.1.20` | `Werkzeug/3.1.3 Python/3.13.5` |

‏הכותרת `Server` חושפת את התוכנה ואת הגרסה המדויקת. תוקף משווה אותה מיד לרשימת חולשות ידועות. ב-nginx מסתירים את הגרסה עם `server_tokens off;`.

‏השרת השני גרוע יותר: Werkzeug הוא שרת הפיתוח של Flask, והתיעוד שלו אומר במפורש לא להשתמש בו בייצור. בייצור מריצים את האפליקציה מאחורי gunicorn או uWSGI.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש18.</b> איך מוציאים מהקובץ את כל מה שעבר ב-HTTP, ומה צריך לבדוק בקבצים שיוצאים?</summary>

<div dir="ltr" align="left">

```bash
mkdir objs
tshark -r test4.pcap -q --export-objects http,objs
ls objs
file objs/annual-2026.pdf
```

</div>

‏tshark שומר 16 קבצים: כל גוף של בקשה או תשובה, בשם שנלקח מה-URI.

‏**מה צריך לבדוק:** השם לא אומר מה בתוך הקובץ. `annual-2026.pdf` הוא לא PDF, אלא עמוד ה-HTML של `403 Forbidden`, כי זו התשובה שהשרת שלח. `file` מראה את זה מיד. כך גם בחקירת אירוע: תמיד בודקים את התוכן (`file`, `sha256sum`) ולא סומכים על השם.

</details>

---

## ‏07. תשובות לשאלות התרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> הפיקו רשימה של כל הבקשות שנכשלו: מסגרת, קוד, ו-URI.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "http.response.code >= 400" -T fields \
  -e frame.number -e http.response.code -e http.request.uri
```

</div>

| ‏מסגרת | ‏קוד | URI |
|---|---|---|
| 8 | 404 | `/favicon.ico` |
| 29 | 401 | `/admin/` |
| 41 | 403 | `/reports/annual-2026.pdf` |
| 50 | 500 | `/api/orders` |
| 59 | 502 | `/api/status` |
| 83 | 503 | `/shop/cart` |
| 92 | 413 | ‏(ריק) |
| 118 | 400 | `/` |
| 123 | 504 | `/api/export?year=2026` |

- ‏`http.request.uri` בתשובה הוא שדה ש-tshark מוסיף מהבקשה המתאימה. ב-413 הוא ריק, כי tshark לא זיהה את הבקשה (ש14). עם `-o http.desegment_body:FALSE` מופיע שם `/upload`.
- ‏הרשימה לא כוללת את הבקשה ל-`/download/debian-13.iso`, שנכשלה בלי שום קוד (ש15). רשימה של קודי שגיאה היא לא רשימה של כל הכישלונות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> באילו חיבורים השרת סגר ראשון, ולמה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y "tcp.flags.fin == 1" -T fields -e tcp.stream -e frame.number -e ip.src | awk '!seen[$1]++'
tshark -r test4.pcap -Y 'http.connection == "close"' -T fields -e frame.number -e http.response.code
```

</div>

‏ה-awk משאיר רק את ה-FIN הראשון בכל stream. השרת (`203.0.113.20`) סגר ראשון בשלושה חיבורים:

| stream | ‏FIN ראשון | ‏למה |
|---|---|---|
| 9 | 94 | ‏`413` עם `Connection: close` — הלקוח הודיע על 50MB, ולשרת לא כדאי להמשיך להקשיב בחיבור הזה |
| 10 | 102 | ‏השרת סגר בלי תשובה (ש15) |
| 12 | 120 | ‏`400` עם `Connection: close` — בקשה לא תקינה, אין סיבה להשאיר את החיבור |

‏בשאר החיבורים הלקוח (curl או Firefox) סגר ראשון, כשסיים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> חפשו בקובץ סיסמאות שעוברות בטקסט גלוי.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test4.pcap -Y http.authorization -T fields -e frame.number -e ip.src -e http.host -e http.authbasic
tshark -r test4.pcap -Y 'http.request.method == "POST"' -T fields -e frame.number -e http.file_data
```

</div>

- ‏הראשונה מוצאת את `student:Passw0rd` במסגרת 31, מ-`192.168.1.10` אל `www.example.net` (ש6).
- ‏השנייה מראה את הגוף של POST. כאן יש רק הזמנה (`"customer_id":1042`), אבל בטופס התחברות בדרך כלל הסיסמה נמצאת בגוף, ולא בכותרת `Authorization`. ב-tshark 4.6 `http.file_data` מוצג בהקסדצימלי, ולכן קל יותר לקרוא אותו עם `-z follow,tcp,ascii,4`.

‏הלקח: כל מה שעובר ב-HTTP בלי TLS — סיסמאות, cookies, טפסים — פתוח לכל מי שנמצא בדרך. הפתרון הוא HTTPS, יחד עם HSTS כדי שהדפדפן לא ינסה HTTP בכלל.

</details>

</div>
