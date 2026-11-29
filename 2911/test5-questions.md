<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test5.pcap

‏תרגיל באבחון בעיות TLS עם tshark. כל התשובות נבדקו מול הקובץ `test5.pcap` (tshark 4.6.1), ולכל שאלה יש הפקודה שמוצאת את התשובה.

‏**על הקובץ:** 103 חבילות בכ-20 שניות, ב-11 חיבורי TCP (streams 0 עד 10). הלכידה נעשתה בצד של הלקוח (`192.168.1.10`), ביום 29.11.2026. אין בקובץ מפתחות, אז אי אפשר לפענח את התוכן המוצפן — וגם לא צריך: כל הבעיות נראות בחלק הגלוי של לחיצת היד.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test5.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. סקירה כללית

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> לאילו שרתים הלקוח ניסה להתחבר ב-TLS, ואיך יודעים את שם השרת אם הכל מוצפן?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tls.handshake.type == 1" -T fields \
  -e tcp.stream -e ip.dst -e tcp.dstport -e tls.handshake.extensions_server_name
```

</div>

| stream | ‏כתובת | SNI |
|---|---|---|
| 0 | `203.0.113.20` | `www.example.net` |
| 1 | `203.0.113.20` | `shop.example.net` |
| 2 | `203.0.113.20` | `api.example.net` |
| 3 | `203.0.113.20` | `portal.example.net` |
| 4 | `192.168.1.1` | `router.home.lan` |
| 5 | `203.0.113.20` | `www.example.net` |
| 6 | `203.0.113.20` | `www.example.net` |
| 9 | `198.51.100.77` | `blocked.example.org` |
| 10 | `203.0.113.50` | `vpn.example.net` |

‏השם מגיע מההרחבה **SNI** (Server Name Indication) ב-ClientHello, ההודעה הראשונה של הלקוח. היא נשלחת גלויה, כי השרת צריך לדעת איזה אתר הלקוח רוצה לפני שהוא בוחר איזו תעודה לשלוח. על `203.0.113.20` יש לפחות ארבעה אתרים, והשרת מבדיל ביניהם רק לפי ה-SNI.

‏חסרים כאן streams 7 ו-8. ב-7 לא נשלח TLS בכלל (ש12), וב-8 נשלח TLS לפורט 8080, ש-tshark לא מפענח כ-TLS (ש13).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> אילו התראות (alerts) יש בקובץ, ומי שלח כל אחת?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y tls.alert_message -T fields \
  -e frame.number -e tcp.stream -e ip.src -e tls.alert_message.level -e tls.alert_message.desc
tshark -r test5.pcap -Y tls.alert_message
```

</div>

| ‏מסגרת | stream | ‏שולח | ‏קוד | ‏שם |
|---|---|---|---|---|
| 22 | 1 | ‏לקוח | 45 | certificate_expired |
| 32 | 2 | ‏לקוח | 42 | bad_certificate |
| 42 | 3 | ‏לקוח | 48 | unknown_ca |
| 52 | 4 | ‏לקוח | 48 | unknown_ca |
| 60 | 5 | ‏שרת | 70 | protocol_version |
| 68 | 6 | ‏שרת | 40 | handshake_failure |
| 100 | 10 | ‏שרת | 40 | handshake_failure |

‏`-T fields` מראה רק את המספרים. הפקודה השנייה מראה גם את השמות, בעמודת Info. כל ההתראות הן ברמה 2, כלומר Fatal: החיבור נסגר מיד.

‏**מי שלח זה הרמז הכי חשוב:**
- ‏**הלקוח שולח התראה** — הוא קיבל את התעודה של השרת ולא סמך עליה. הבעיה בתעודה, או באמון של הלקוח (רשימת ה-CA שלו).
- ‏**השרת שולח התראה** — הוא לא מוכן לעבוד עם מה שהלקוח הציע: גרסה, צפנים, או תעודת לקוח.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> באיזו גרסת TLS עבד כל חיבור? שדה הגרסה ב-ServerHello מראה 1.2 בכולם.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tls.handshake.type == 2" -T fields -e frame.number -e tcp.stream \
  -e tls.handshake.version -e tls.handshake.extensions.supported_version -e tls.handshake.ciphersuite
```

</div>

| ‏מסגרת | stream | `version` | `supported_version` | ‏צופן |
|---|---|---|---|---|
| 5 | 0 | 0x0303 | 0x0304 | 0x1301 |
| 20, 30, 40, 50, 97 | 1–4, 10 | 0x0303 | — | 0xc02b |

‏0x0303 הוא TLS 1.2 ו-0x0304 הוא TLS 1.3. ב-TLS 1.3 השדה `version` נשאר 1.2 בכוונה, כי middleboxes ישנים זרקו חבילות עם מספר גרסה שהם לא הכירו. הגרסה האמיתית נמצאת בהרחבה `supported_versions`. לכן:

- ‏stream 0 הוא **TLS 1.3** (צופן `TLS_AES_128_GCM_SHA256`).
- ‏streams 1–4 ו-10 הם **TLS 1.2** (צופן `TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256`). הלקוח הציע 1.3, אבל השרתים האלה תומכים רק ב-1.2.

‏tshark עצמו מזהיר על זה ב-`-z expert`: "This legacy_version field MUST be ignored". מאותה סיבה, שכבת ה-record ב-ClientHello מראה 0x0301 (TLS 1.0), גם אצל לקוח מודרני.

</details>

---

## ‏02. בעיות בתעודה

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> נסו לראות את התעודה של <code>www.example.net</code> ב-stream 0. למה אין אותה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tcp.stream == 0 && tls" -T fields -e frame.number -e _ws.col.Info
tshark -r test5.pcap -Y "tcp.stream == 0 && tls.handshake.type == 11"
```

</div>

‏הפקודה השנייה לא מחזירה כלום. במסגרת 5 השרת שולח `Server Hello, Change Cipher Spec, Application Data`. ב-TLS 1.3 כל מה שאחרי ה-ServerHello מוצפן — כולל התעודה, ה-ALPN (איזה פרוטוקול נבחר, h2 או http/1.1) ו-Finished. tshark מציג את כל זה כ-`Application Data`.

‏ב-TLS 1.2 (streams 1–4, 10) התעודה עוברת גלויה, וכך אפשר לאבחן את הבעיות בשאלות הבאות.

‏כדי לראות את התעודה של שרת TLS 1.3, מתחברים אליו בעצמכם:

<div dir="ltr" align="left">

```bash
openssl s_client -connect www.example.net:443 -servername www.example.net -showcerts </dev/null
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> למה הלקוח דחה את <code>shop.example.net</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "frame.number == 20" -V | grep -E "rdnSequence|utcTime|dNSName"
```

</div>

‏הלקוח שלח `certificate_expired` (מסגרת 22). בתעודה הראשונה (של השרת):

- subject: `CN=shop.example.net`
- notBefore: `2026-08-03 00:00:00`
- notAfter: `2026-11-01 23:59:59`

‏הלכידה היא מ-29.11.2026, אז התעודה פגה לפני 28 ימים.

התעודה השנייה בהודעה היא של ה-CA ‏`Example Issuing CA R3`, והיא תקפה עד 2030. בודקים את התאריכים של כל תעודה בשרשרת בנפרד.

‏**סיבה נפוצה:** התעודה של Let's Encrypt תקפה ל-90 יום, ו-certbot לא חידש (הטיימר נכשל, או פורט 80 נחסם ואימות HTTP-01 לא עבר). בודקים עם `systemctl list-timers | grep certbot` ו-`certbot renew --dry-run`. אם התעודה חודשה ועדיין מוגשת הישנה — שכחו `systemctl reload nginx`.

‏**הבדל חשוב:** אם השעון של הלקוח לא נכון, גם תעודה תקינה תיראה פגה (או "עוד לא בתוקף"). לפני שמאשימים את השרת, בודקים `timedatectl` אצל הלקוח.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> הלקוח ביקש את <code>api.example.net</code>, וקיבל <code>bad_certificate</code>. מה לא בסדר?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tcp.stream == 2 && tls.handshake" -T fields \
  -e frame.number -e tls.handshake.extensions_server_name -e x509ce.dNSName
```

</div>

- ‏מסגרת 29: ה-SNI הוא `api.example.net`.
- ‏מסגרת 30: התעודה שהשרת שלח היא של `mail.example.net`, וה-SAN שלה הוא `mail.example.net, smtp.example.net`.

‏השם שהלקוח ביקש לא מופיע בתעודה. הלקוח בודק את השם מול ה-**SAN** (Subject Alternative Name), ולא מול ה-CN: דפדפנים מודרניים מתעלמים מה-CN לגמרי.

‏**הסיבה בשרת:** ל-nginx אין `server_block` עם `server_name api.example.net` על פורט 443, אז הוא בחר את ה-`default_server` — במקרה הזה האתר של mail. זה קורה הרבה אחרי שמוסיפים DNS לשם חדש ושוכחים להגדיר אותו בשרת. התיקון: להוסיף את השם ל-`server_name` ולתעודה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> התעודה של <code>portal.example.net</code> תקפה ושמה נכון. למה הלקוח שלח <code>unknown_ca</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tls.handshake.type == 11 && ip.src != 192.168.1.10" -T fields \
  -e frame.number -e tls.handshake.certificate_length
tshark -r test5.pcap -Y "frame.number == 40" -V | grep -E "rdnSequence|utcTime"
```

</div>

| ‏מסגרת | ‏אורכי התעודות | ‏כמה תעודות |
|---|---|---|
| 20 (shop) | 474, 451 | 2 |
| 30 (mail) | 493, 451 | 2 |
| **40 (portal)** | **479** | **1** |
| 50 (router) | 457 | 1 |
| 97 (vpn) | 474, 451 | 2 |

‏השרתים האחרים שולחים שתי תעודות: של האתר, ושל ה-CA המתווך `Example Issuing CA R3` (התעודה של 451 בתים). portal שולח רק את התעודה של האתר. הלקוח סומך רק על ה-Root CA, ובלי התעודה שבאמצע הוא לא יכול לבנות שרשרת מהתעודה של האתר עד ה-Root.

**למה "בדפדפן זה עובד":** דפדפנים שומרים CA מתווכים שהם ראו באתרים אחרים, ולפעמים גם מורידים אותם לבד (AIA fetching). ‏curl, Python ו-Java לא עושים את זה, ולכן התקלה מופיעה רק אצלם.

‏**התיקון ב-nginx:** ב-`ssl_certificate` מגדירים את הקובץ `fullchain.pem` (האתר + המתווך), ולא את `cert.pem`. בודקים עם `openssl s_client -connect portal.example.net:443 -showcerts` כמה תעודות מגיעות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> גם הנתב <code>192.168.1.1</code> קיבל <code>unknown_ca</code>. מה ההבדל מ-portal?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "frame.number == 50" -V | grep -E "rdnSequence|utcTime|dNSName|iPAddress"
```

</div>

‏בתעודה של הנתב, ה-issuer וה-subject זהים: `O=HomeRouter, CN=router.home.lan`. זו תעודה **self-signed** — הנתב חתם על עצמו. היא תקפה (2024 עד 2034) והשם בה נכון, אבל אף CA לא אישר אותה, ולכן ללקוח אין סיבה לסמוך עליה.

‏ב-portal חסרה חוליה בשרשרת. כאן אין שרשרת בכלל. ההתראה זהה (`unknown_ca`), ולכן חייבים להסתכל על התעודה כדי להבדיל.

‏זה מצב רגיל בציוד ביתי ובציוד רשת. הפתרון הנכון הוא להוסיף את התעודה לרשימת האמון של הלקוח (`/usr/local/share/ca-certificates/` ואז `update-ca-certificates`), ולא `curl -k`, שמבטל את כל הבדיקות — גם מול תוקף שמתחזה לנתב.

</details>

---

## ‏03. כשלים במשא ומתן

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> בחיבור 5 השרת שלח <code>protocol_version</code>. מה הלקוח הציע?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tls.handshake.type == 1" -T fields -e frame.number \
  -e tls.handshake.version -e tls.handshake.extensions.supported_version -e tls.handshake.ciphersuite
```

</div>

‏במסגרת 59 ה-ClientHello הוא בגרסה 0x0301 (**TLS 1.0**), בלי ההרחבה `supported_versions`, עם צפנים ישנים (`0x002f`, `0x0035`, `0x000a`). שאר הלקוחות מציעים `0x0304,0x0303`.

‏TLS 1.0 ו-1.1 בוטלו רשמית ב-2021 (RFC 8996), ושרתים מודרניים לא מקבלים אותם. ה-ClientHello לא כולל User-Agent, אז מהלכידה לא רואים איזה תוכנה זו. בדרך כלל זה מכשיר ישן, Java ישנה, או ספריית OpenSSL ישנה.

‏**התיקון הוא לעדכן את הלקוח,** לא להחזיר את TLS 1.0 לשרת. אם אין ברירה, פותחים גרסה ישנה רק בשרת נפרד, ולא לכל האתרים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> בחיבור 6 הגרסה בסדר (TLS 1.2), ובכל זאת השרת שלח <code>handshake_failure</code>. למה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "frame.number == 67" -V | grep -A3 "Cipher Suites ("
```

</div>

‏הלקוח מציע רק שני צפנים:

- ‏`TLS_RSA_WITH_RC4_128_SHA` (0x0005) — RC4 שבור, ואסור לשימוש מ-2015 (RFC 7465).
- ‏`TLS_RSA_WITH_3DES_EDE_CBC_SHA` (0x000a) — 3DES, פגיע ל-Sweet32.

לשרת אין צופן משותף עם הלקוח, אז הוא מסרב. ‏`handshake_failure` היא התראה כללית, ולכן תמיד בודקים מה הלקוח הציע. כדי לבדוק מה השרת מקבל:

<div dir="ltr" align="left">

```bash
nmap --script ssl-enum-ciphers -p 443 www.example.net
openssl s_client -connect www.example.net:443 -cipher 'RC4-SHA' -tls1_2
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> מה קרה בחיבור ל-<code>vpn.example.net</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tcp.stream == 10 && tls" -T fields -e frame.number -e ip.src -e _ws.col.Info
tshark -r test5.pcap -Y "frame.number == 97" -V | grep -A1 "Distinguished Name:"
tshark -r test5.pcap -Y "frame.number == 99" -V | grep -E "Handshake Type|Certificates Length"
```

</div>

1. ‏מסגרת 97: בנוסף לתעודה שלו, השרת שולח **Certificate Request**: הוא דורש תעודת לקוח (mTLS), שהונפקה ע"י `CN=Example VPN Client CA, O=Example Corp`.
2. ‏מסגרת 99: הלקוח שולח הודעת Certificate עם `Certificates Length: 0` — אין לו תעודה מתאימה.
3. ‏מסגרת 100: השרת שולח `handshake_failure`.

‏כאן התעודה של השרת תקינה. הבעיה היא בלקוח: לא הוגדרה לו תעודת לקוח, או שיש לו תעודה מ-CA אחר. ב-curl מוסיפים `--cert client.crt --key client.key`.

‏ב-TLS 1.3, ה-Certificate Request מוצפן, וההתראה היא `certificate_required` (116). שם רואים רק שהשרת סגר.

</details>

---

## ‏04. פרוטוקול לא נכון בפורט

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> מה קרה ב-stream 7?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tcp.stream == 7 && http" -T fields -e frame.number -e http.request.method -e http.request.uri -e http.response.code
tshark -r test5.pcap -q -z follow,tcp,ascii,7
tshark -r test5.pcap -q -z expert
```

</div>

הלקוח שלח בקשת HTTP רגילה (`GET / HTTP/1.1`, עם `Host: www.example.net:443`) לפורט 443. ‏nginx זיהה שזה לא TLS, וענה בטקסט גלוי `400 Bad Request` עם ההודעה "The plain HTTP request was sent to HTTPS port".

‏הסיבה כמעט תמיד בצד הלקוח: `http://www.example.net:443` במקום `https://www.example.net`. גם tshark מסמן את זה ב-`-z expert`, כאזהרה ברמת Security: "Unencrypted HTTP protocol detected over encrypted port".

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> ב-stream 8 tshark מראה חבילת TCP עם 228 בתים, ותשובת HTTP. מה זה, ומה curl הציג למשתמש?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tcp.stream == 8" -T fields -e frame.number -e _ws.col.Protocol -e _ws.col.Info
tshark -r test5.pcap -d tcp.port==8080,tls -Y "tcp.stream == 8" -T fields -e frame.number -e _ws.col.Protocol -e _ws.col.Info
```

</div>

‏זה המקרה ההפוך מ-ש12: הלקוח שלח ClientHello של TLS לפורט 8080, שבו השרת מדבר HTTP רגיל. tshark מפענח את 8080 כ-HTTP, אז מסגרת 83 מוצגת כ-TCP רגיל. עם `-d tcp.port==8080,tls` היא מוצגת כ-`Client Hello (SNI=www.example.net)`.

‏השרת לא הבין את הבקשה וענה `HTTP/1.1 400 Bad Request` (מסגרת 84). הלקוח ציפה ל-TLS, וקרא את חמשת הבתים הראשונים כ-header של record:

| ‏בית | ‏ערך | ‏הלקוח מבין |
|---|---|---|
| 1 | `H` (0x48) | ‏סוג record: לא ידוע |
| 2–3 | `TT` (0x5454) | ‏גרסה: 0x5454 |

‏לכן curl עם OpenSSL מציג `SSL routines::wrong version number`. השגיאה הזו כמעט תמיד אומרת "הצד השני לא מדבר TLS בכלל", ולא שיש בעיית גרסה. הסיבה היא `https://` לפורט שמגיש HTTP.

</details>

---

## 05. middlebox

<details dir="rtl" align="right">
<summary>‏<b>ש14.</b> החיבור ל-<code>blocked.example.org</code> נסגר ב-RST מ-<code>198.51.100.77</code>. האם השרת באמת שלח אותו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tcp.stream == 9" -T fields \
  -e frame.number -e frame.time_relative -e ip.src -e ip.ttl -e tcp.flags.str
```

</div>

| ‏מסגרת | ‏זמן | ‏מאת | TTL | |
|---|---|---|---|---|
| 88 | 18.0000 | ‏לקוח | 64 | SYN |
| 89 | 18.0250 | ‏שרת | **50** | SYN/ACK |
| 91 | 18.0255 | ‏לקוח | 64 | ClientHello (SNI=blocked.example.org) |
| 92 | 18.0296 | ‏"שרת" | **62** | RST/ACK |

‏שני סימנים שה-RST לא הגיע מהשרת:

1. ‏**TTL שונה.** ה-SYN/ACK הגיע עם 50, ה-RST עם 62. שתי חבילות מאותו שרת עוברות את אותו מסלול ומגיעות עם אותו TTL. 62 אומר שהמקור במרחק 2 hops (64 - 2) — מכשיר קרוב, כמו חומת אש בארגון או אצל הספק.
2. ‏**מהר מדי.** ה-RTT לשרת הוא 25ms (SYN עד SYN/ACK), אבל ה-RST הגיע 4ms אחרי ה-ClientHello. אין דרך שהשרת קיבל את ה-ClientHello וענה כל כך מהר.

‏המכשיר באמצע קרא את ה-SNI הגלוי, וחסם לפיו. החיבור נחסם רק אחרי ה-SNI, כי ה-SYN והלחיצה עברו. זה איך שחומות אש מסננות HTTPS בלי לפענח אותו. ECH (Encrypted Client Hello) מצפין את ה-SNI ומונע את זה.

</details>

---

## ‏06. תשובות לשאלות התרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> בנו טבלה: לכל stream — השרת, מה הוא שלח ראשון אחרי ה-ClientHello, ואיך החיבור נגמר.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tls || http || tcp.flags.reset == 1" -T fields \
  -e tcp.stream -e frame.number -e ip.src -e _ws.col.Info
```

</div>

| stream | SNI | ‏מה קרה | ‏איך נגמר |
|---|---|---|---|
| 0 | `www.example.net` | ‏TLS 1.3, נתונים עברו | ‏close_notify (מוצפן) ו-FIN |
| 1 | `shop.example.net` | ‏תעודה פגה | ‏הלקוח: certificate_expired |
| 2 | `api.example.net` | ‏תעודה של mail | ‏הלקוח: bad_certificate |
| 3 | `portal.example.net` | ‏חסר CA מתווך | ‏הלקוח: unknown_ca |
| 4 | `router.home.lan` | self-signed | ‏הלקוח: unknown_ca |
| 5 | `www.example.net` | ‏לקוח TLS 1.0 | ‏השרת: protocol_version |
| 6 | `www.example.net` | ‏רק RC4/3DES | ‏השרת: handshake_failure |
| 7 | — | ‏HTTP לפורט 443 | HTTP 400 |
| 8 | ‏(רק עם `-d`) | ‏TLS לפורט 8080 | HTTP 400 |
| 9 | `blocked.example.org` | ‏חסימה לפי SNI | ‏RST מזויף |
| 10 | `vpn.example.net` | ‏אין תעודת לקוח | ‏השרת: handshake_failure |

‏רק חיבור אחד מתוך 11 הצליח.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> הוציאו את התעודה של <code>shop.example.net</code> מהקובץ, ופתחו אותה ב-openssl.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "frame.number == 20" -T fields -e tls.handshake.certificate -E occurrence=f \
  | tr -d '\r\n' | xxd -r -p > shop.der
openssl x509 -inform DER -in shop.der -noout -subject -issuer -dates -ext subjectAltName
```

</div>

<div dir="ltr" align="left">

```text
subject=CN=shop.example.net
issuer=O=Example Trust, CN=Example Issuing CA R3
notBefore=Aug  3 00:00:00 2026 GMT
notAfter=Nov  1 23:59:59 2026 GMT
X509v3 Subject Alternative Name:
    DNS:shop.example.net
```

</div>

- ‏`tls.handshake.certificate` מחזיר את התעודה ב-hex. ‏`-E occurrence=f` לוקח רק את הראשונה (של השרת), בלי ה-CA.
- ‏`xxd -r -p` הופך hex לבינארי (DER).
- ‏`tr -d '\r\n'` נחוץ ב-Windows: tshark מסיים את השורה ב-`\r\n`, ו-xxd נכשל עליו.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> לאילו מהתעודות הגלויות בקובץ נשאר פחות מ-35 יום לתוקף (ביחס ליום הלכידה)?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test5.pcap -Y "tls.handshake.type == 11 && ip.src != 192.168.1.10" -V \
  | grep -E "^Frame|Handshake Protocol: Certificate|utcTime|dNSName"
```

</div>

| ‏תעודה | notAfter | ‏ימים מ-29.11.2026 |
|---|---|---|
| shop.example.net | 2026-11-01 | ‏פגה לפני 28 ימים |
| vpn.example.net | 2026-12-30 | 31 |
| mail.example.net | 2026-12-31 | 32 |
| portal.example.net | 2027-01-18 | 50 |
| router.home.lan | 2034-03-08 | ‏יותר מ-7 שנים |

‏שלוש תעודות: shop (כבר פגה), vpn ו-mail. המשמעות: shop לא חודשה, ושתיים נוספות ייפלו בעוד חודש אם החידוש האוטומטי לא עובד גם אצלן.

‏לא כל ה-utcTime בפלט שייכים לאתרים: בהודעות עם שתי תעודות יש גם את התאריכים של ה-CA (2025-01-01 עד 2030-12-31). לכן מסתכלים רק על הזוג הראשון בכל הודעה. התעודה של www לא ברשימה בכלל, כי ב-TLS 1.3 היא מוצפנת (ש4).

</details>

</div>
