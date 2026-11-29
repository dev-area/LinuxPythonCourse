<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test1.pcap

‏תרגיל ניתוח תעבורה עם tshark. כל התשובות נבדקו מול הקובץ `test1.pcap`, ולכל שאלה יש הפקודה שמוצאת את התשובה.

**על הקובץ:** ‏13 חבילות, 1,043 בתים, באורך של חצי שנייה. לקוח מחפש ב-DNS את הכתובת של `www.example.com`, מוריד ממנה דף ב-HTTP, ובסוף שולח בקשת שעה ב-NTP.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test1.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. סקירה כללית

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> כמה חבילות יש בקובץ, ואילו פרוטוקולים?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -q -z io,phs
```

</div>

<div dir="ltr" align="left">

```text
frame                    frames:13 bytes:1043
  eth                    frames:13 bytes:1043
    ip                   frames:13 bytes:1043
      udp                frames:3 bytes:256
        dns              frames:2 bytes:166
        ntp              frames:1 bytes:90
      tcp                frames:10 bytes:787
        http             frames:2 bytes:347
          data-text-lines frames:1 bytes:195
```

</div>

`io,phs` (Protocol Hierarchy Statistics) מציג את הפרוטוקולים כעץ, לפי השכבות. כל החבילות הן Ethernet ו-IPv4. מתחת יש 10 חבילות TCP, ‏2 מהן HTTP, ו-3 חבילות UDP: ‏2 של DNS ואחת של NTP.

‏שמונה מחבילות ה-TCP הן לא HTTP, כי אין בהן נתונים. הן רק פותחות, מאשרות וסוגרות את החיבור.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> בין אילו מחשבים עוברת התעבורה? כמה חבילות ובתים בכל כיוון?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -q -z conv,ip
tshark -r test1.pcap -q -z conv,tcp
tshark -r test1.pcap -q -z conv,udp
```

</div>

| ‏שיחה | ‏פרוטוקול | ‏חבילות | ‏בתים |
|---|---|---|---|
| ‏`192.168.1.10:51514` ↔ ‏`203.0.113.10:80` | TCP | 10 (‏6 מהלקוח, 4 מהשרת) | 787 |
| ‏`192.168.1.10:53001` ↔ ‏`192.168.1.1:53` | UDP | 2 (אחת לכל כיוון) | 166 |
| ‏`192.168.1.10:53002` → ‏`192.168.1.1:123` | UDP | 1 (רק מהלקוח) | 90 |

- ‏`192.168.1.10` — הלקוח.
- ‏`192.168.1.1` — הנתב המקומי, שמשמש גם כשרת DNS וגם כשרת NTP.
- ‏`203.0.113.10` — שרת האינטרנט. זו כתובת מהטווח `203.0.113.0/24`, ששמור לדוגמאות ולתיעוד (RFC 5737).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> למה חבילות ה-DNS מגיעות לפני חבילות ה-TCP?</summary>

‏הלקוח קיבל שם (`www.example.com`), אבל כדי לפתוח חיבור TCP הוא צריך כתובת IP. לכן קודם הוא שואל את שרת ה-DNS, מקבל `203.0.113.10` אחרי 12 מילי-שניות, ורק אז שולח SYN לכתובת הזו.

‏כל מה שמתחיל משם (כמו `curl http://www.example.com`) מתחיל ב-DNS. אם אתר נטען לאט, אחד הדברים הראשונים לבדוק הוא כמה זמן לקחה שאילתת ה-DNS.

</details>

---

## 02. TCP

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> אילו חבילות הן ה-three-way handshake? מה ה-flags בכל אחת?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp" -T fields \
  -e frame.number -e tcp.flags.str -e tcp.seq -e tcp.ack -e tcp.len
```

</div>

| ‏חבילה | ‏כיוון | flags | Seq | Ack |
|---|---|---|---|---|
| 3 | ‏לקוח → שרת | SYN | 0 | — |
| 4 | ‏שרת → לקוח | SYN, ACK | 0 | 1 |
| 5 | ‏לקוח → שרת | ACK | 1 | 1 |

1. ‏**SYN** — הלקוח מבקש לפתוח חיבור ושולח את מספר הרצף ההתחלתי שלו.
2. ‏**SYN-ACK** — השרת מסכים, מאשר את מספר הרצף של הלקוח, ושולח מספר רצף התחלתי משלו.
3. ‏**ACK** — הלקוח מאשר את מספר הרצף של השרת. מכאן החיבור פתוח, ושני הצדדים יכולים לשלוח נתונים.

‏כדי לראות רק חבילות שפותחות חיבור:

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp.flags.syn == 1 && tcp.flags.ack == 0"
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> tshark מציג <code>Seq=0</code> ב-SYN. האם זה באמת מספר הרצף?</summary>

‏**לא.** tshark מציג כברירת מחדל מספרי רצף **יחסיים** (relative), כלומר מחסר מכל מספר את המספר ההתחלתי של אותו צד. כך קל יותר לקרוא, אבל אלה לא המספרים שעוברים ברשת.

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp.flags.syn == 1" -T fields \
  -e frame.number -e tcp.seq -e tcp.seq_raw
```

</div>

| ‏חבילה | ‏Seq יחסי | ‏Seq אמיתי (raw) |
|---|---|---|
| ‏3 (SYN של הלקוח) | 0 | 1000 |
| ‏4 (SYN-ACK של השרת) | 0 | 5000 |

‏המספרים ההתחלתיים (ISN) הם 1000 ללקוח ו-5000 לשרת. כל צד בוחר ISN משלו, ובמערכות אמיתיות הוא אקראי, כדי שתוקף לא יוכל לנחש אותו.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> ב-SYN-ACK כתוב <code>Ack=1</code>, אבל ב-SYN לא נשלחו נתונים. למה לא 0?</summary>

‏כי **דגל SYN "צורך" מספר רצף אחד**, כאילו היה בית אחד של נתונים. השרת מאשר "קיבלתי את ה-SYN שלך, אני מצפה לבית הבא", ולכן Ack הוא ISN+1.

אותו דבר נכון לדגל **FIN**. לכן אחרי ה-FIN של הלקוח (חבילה 10, ‏Seq=99), השרת עונה עם Ack=100 (חבילה 11).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> הלקוח שלח בקשת HTTP של 98 בתים. איך זה בא לידי ביטוי במספרי ה-Seq וה-Ack?</summary>

| ‏חבילה | ‏כיוון | Seq | Len | Ack |
|---|---|---|---|---|
| 6 | ‏לקוח → שרת (GET) | 1 | 98 | 1 |
| 7 | ‏שרת → לקוח (ACK) | 1 | 0 | **99** |
| 8 | ‏שרת → לקוח (200 OK) | 1 | 141 | 99 |
| 9 | ‏לקוח → שרת (ACK) | 99 | 0 | **142** |

‏הכלל: **Ack = Seq + Len** של החבילה שמאשרים. ה-Ack אומר "קיבלתי הכול עד כאן, אני מצפה לבית הבא".

- ‏הבקשה התחילה ב-Seq=1 ונשלחו 98 בתים, ולכן השרת מאשר 1+98 = **99**.
- ‏התשובה התחילה ב-Seq=1 ונשלחו 141 בתים, ולכן הלקוח מאשר 1+141 = **142**.
- ‏גם ה-Seq הבא של הלקוח (חבילה 9) הוא 99, כי הבית הבא שהוא ישלח הוא בית 99.

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp.len > 0" -T fields \
  -e frame.number -e tcp.seq -e tcp.len -e tcp.nxtseq
```

</div>

‏`tcp.nxtseq` הוא שדה ש-tshark מחשב: המספר שה-Ack הבא אמור להכיל.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> מי סגר את החיבור ראשון? למה הסגירה היא 3 חבילות ולא 4?</summary>

| ‏חבילה | ‏כיוון | flags |
|---|---|---|
| 10 | ‏לקוח → שרת | FIN, ACK |
| 11 | ‏שרת → לקוח | FIN, ACK |
| 12 | ‏לקוח → שרת | ACK |

‏**הלקוח סגר ראשון** (חבילה 10), כי הבקשה כללה `Connection: close` והוא קיבל את כל התשובה.

סגירה מלאה היא בעיקרון 4 חבילות, כי כל צד סוגר את הכיוון שלו בנפרד: FIN, ‏ACK, ‏FIN, ‏ACK. כאן השרת **איחד** את ה-ACK על ה-FIN של הלקוח עם ה-FIN שלו לחבילה אחת (חבילה 11), כי גם הוא סיים לשלוח. לכן יש רק 3 חבילות.

‏הצד שסוגר ראשון (כאן הלקוח) הוא זה שנכנס למצב `TIME_WAIT` אחרי החבילה האחרונה.

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp.flags.fin == 1"
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> מה זמן ה-RTT (הלוך-חזור) בין הלקוח לשרת?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp.analysis.ack_rtt" -T fields \
  -e frame.number -e ip.src -e tcp.analysis.ack_rtt
```

</div>

| ‏חבילה | ‏מי מאשר | RTT |
|---|---|---|
| 4 | ‏השרת | 25ms |
| 7 | ‏השרת | 25ms |
| 11 | ‏השרת | 24ms |
| 5, 9, 12 | ‏הלקוח | 1ms |

‏**ה-RTT לשרת הוא כ-25 מילי-שניות.** זה הזמן מהרגע שהלקוח שלח חבילה ועד שהגיע האישור מהשרת.

‏ה-1ms בצד של הלקוח הוא לא RTT אמיתי. זה הזמן שלקח ללקוח עצמו לענות. מכיוון שהלכידה נעשתה אצל הלקוח, הוא רואה את החבילות שלו יוצאות כמעט מיד.

‏`tcp.analysis.ack_rtt` הוא שדה ש-tshark מחשב לבד. הוא לא נמצא בתוך החבילה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> מה זה <code>MSS=1460</code>, ולמה דווקא 1460?</summary>

**MSS** ‏(Maximum Segment Size) הוא הגודל המקסימלי של נתונים שצד אחד מוכן לקבל בחבילת TCP אחת. כל צד שולח אותו ב-SYN, וכאן שני הצדדים בחרו 1460.

‏החישוב: ה-MTU של Ethernet הוא 1500 בתים, פחות 20 בתים של כותרת IP, פחות 20 בתים של כותרת TCP, שווה **1460**.

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp.options.mss_val" -T fields \
  -e frame.number -e tcp.options.mss_val
```

</div>

בחיבור אמיתי ה-SYN כולל אופציות נוספות, כמו SACK (אישור של חבילות שהגיעו לא לפי הסדר) ו-Window Scale. לכן `tshark -z expert` מציג הערה: ‏`The SYN packet does not contain a SACK PERM option`.

</details>

---

## 03. HTTP

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> מה הלקוח ביקש, ובאיזו תוכנה הוא השתמש?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "http.request" -T fields \
  -e http.request.method -e http.host -e http.request.uri -e http.user_agent
```

</div>

<div dir="ltr" align="left">

```text
GET    www.example.com    /    curl/8.14.1
```

</div>

- ‏**שיטה:** `GET` (קבלת דף).
- ‏**אתר:** `www.example.com`, מהכותרת `Host`.
- ‏**נתיב:** `/` (דף הבית).
- ‏**תוכנה:** `curl` בגרסה 8.14.1, מהכותרת `User-Agent`.

‏הכותרת `Host` חשובה: על אותה כתובת IP יכולים לשבת אתרים רבים, והשרת יודע איזה אתר ביקשו רק לפי הכותרת הזו.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> מה השרת החזיר, וכמה זמן לקח לו לענות?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "http.response" -T fields \
  -e http.response.code -e http.content_type -e http.content_length -e http.time
```

</div>

- ‏**קוד:** `200`, הצלחה.
- ‏**סוג תוכן:** `text/html`.
- ‏**גודל הדף:** 58 בתים (`Content-Length`).
- **זמן תגובה:** ‏28 מילי-שניות מהבקשה (חבילה 6) עד התשובה (חבילה 8). זה השדה `http.time`, ש-tshark מחשב.

‏מתוך ה-28ms, כ-25ms הם ה-RTT ברשת (שאלה 9). כלומר השרת עצמו עיבד את הבקשה בכ-3ms בלבד. כך אפשר לדעת אם איטיות נובעת מהרשת או מהשרת.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> איך רואים את כל השיחה (בקשה ותשובה) כטקסט?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -q -z follow,tcp,ascii,0
```

</div>

<div dir="ltr" align="left">

```text
GET / HTTP/1.1
Host: www.example.com
User-Agent: curl/8.14.1
Accept: */*
Connection: close

HTTP/1.1 200 OK
Content-Type: text/html
Content-Length: 58
Connection: close

<html><body><h1>Hello from example.com</h1></body></html>
```

</div>

ה-`0` בסוף הוא מספר ה-stream (‏`tcp.stream`). לכל חיבור TCP בקובץ יש מספר משלו, ובקובץ הזה יש רק חיבור אחד, מספר 0.

‏HTTP רגיל (לא HTTPS) עובר **בלי הצפנה**, ולכן כל מי שמאזין לרשת רואה את כל התוכן. ב-HTTPS אותה פקודה הייתה מציגה רק נתונים מוצפנים.

</details>

---

## 04. UDP: ‏DNS ו-NTP

<details dir="rtl" align="right">
<summary>‏<b>ש14.</b> איך tshark יודע שחבילה 2 היא התשובה לחבילה 1?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "dns" -T fields \
  -e frame.number -e dns.id -e dns.flags.response -e dns.qry.name -e dns.a -e dns.resp.ttl -e dns.time
```

</div>

| ‏חבילה | ‏מזהה | ‏תשובה? | ‏שם | ‏כתובת | TTL | ‏זמן |
|---|---|---|---|---|---|---|
| 1 | `0x4a2b` | ‏לא | www.example.com | | | |
| 2 | `0x4a2b` | ‏כן | www.example.com | 203.0.113.10 | 300 | 12ms |

ב-UDP אין חיבור, ולכן DNS משתמש ב-**Transaction ID** (‏`dns.id`): הלקוח שם מספר בשאילתה, והשרת מחזיר את אותו מספר בתשובה. גם הפורטים מתאימים: השאילתה יצאה מפורט 53001, והתשובה חזרה אליו.

‏`TTL=300` אומר שאפשר לשמור את התשובה ב-cache ל-5 דקות, ובזמן הזה לא צריך לשאול שוב.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש15.</b> למה ב-UDP אין handshake ואין חבילות ACK כמו ב-TCP?</summary>

‏UDP הוא פרוטוקול **בלי חיבור**. כל חבילה נשלחת לבד, בלי לבדוק קודם שהצד השני מוכן, ובלי אישור שהיא הגיעה.

| | TCP | UDP |
|---|---|---|
| ‏פתיחת חיבור | ‏3 חבילות | ‏אין |
| ‏אישור קבלה | ‏ACK על כל נתון | ‏אין |
| ‏שידור חוזר כשחבילה אובדת | ‏אוטומטי | ‏רק אם התוכנה עושה את זה |
| ‏גודל כותרת | ‏20 בתים לפחות | ‏8 בתים |

‏לכן DNS מסתפק בשתי חבילות, כשב-TCP אותה שאלה הייתה דורשת לפחות 3 חבילות לפתיחה ועוד לסגירה. אם תשובת DNS לא מגיעה, הלקוח פשוט שולח את השאילתה שוב אחרי timeout.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש16.</b> בחבילת ה-NTP השדה <code>udp.length</code> הוא 56. ממה הוא מורכב?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "ntp" -T fields \
  -e frame.len -e udp.length -e ntp.flags.vn -e ntp.flags.mode
```

</div>

‏`udp.length` כולל את כותרת ה-UDP ואת הנתונים: 8 בתים של כותרת ועוד 48 בתים של הודעת NTP, בסך הכול **56**.

כל החבילה (`frame.len`) היא 90 בתים: 14 של Ethernet, ‏20 של IP ו-56 של UDP.

‏שדות ה-NTP מראים `ntp.flags.vn = 4` (גרסה 4) ו-`ntp.flags.mode = 3`, כלומר **client**: זו בקשה לשעה, לא תשובה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש17.</b> לבקשת ה-NTP אין תשובה בקובץ. מה האפשרויות?</summary>

- שרת ה-NTP (‏`192.168.1.1`) לא רץ, או שהנתב לא מספק שירות NTP.
- ‏חומת אש חוסמת את פורט 123.
- ‏התשובה הגיעה אחרי שהלכידה נעצרה. הבקשה נשלחה בשנייה 0.5, וזו החבילה האחרונה בקובץ.

אי אפשר לדעת מהקובץ לבד מה מהן נכון. ב-TCP היינו רואים `RST` אם הפורט סגור. ב-UDP, אם הפורט סגור, השרת בדרך כלל מחזיר הודעת ICMP ‏`Port Unreachable`, ואין כזו בקובץ. זה מחזק את האפשרות שהלכידה נעצרה מוקדם, או שחומת אש חוסמת בשקט.

‏כדי לבדוק אם חבילה קיבלה תשובה, מחפשים חבילה עם הפורטים בסדר הפוך:

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "udp.srcport == 123 || icmp"
```

</div>

</details>

---

## ‏05. שכבות וזיהוי

<details dir="rtl" align="right">
<summary>‏<b>ש18.</b> חבילה 5 היא 54 בתים. ממה היא מורכבת?</summary>

‏חבילה 5 היא ACK בלי נתונים:

| ‏שכבה | ‏בתים |
|---|---|
| Ethernet | 14 |
| IPv4 | 20 |
| TCP | 20 |
| ‏**סך הכול** | **54** |

54 בתים הוא הגודל המינימלי של חבילת TCP בלי נתונים ובלי אופציות. חבילות ה-SYN (‏3 ו-4) גדולות ב-4 בתים, 58, בגלל אופציית ה-MSS.

‏ב-Ethernet אמיתי חבילה קטנה מ-60 בתים מקבלת ריפוד (padding) ברשת. כאן אין ריפוד, וזה מה שרואים גם בלכידה אמיתית שנעשתה על המחשב ששולח: הריפוד מתווסף רק אחרי שהחבילה עוזבת אותו.

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "frame.number == 5" -V | grep -E "^(Frame|Ethernet|Internet|Transmission)"
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש19.</b> מה אפשר ללמוד מכתובות ה-MAC?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -T fields -e ip.src -e eth.src | sort -u
```

</div>

| ‏כתובת IP | ‏כתובת MAC |
|---|---|
| 192.168.1.10 | `00:0c:29:aa:10:01` |
| 192.168.1.1 | `00:50:56:bb:00:01` |
| 203.0.113.10 | `00:50:56:bb:00:01` |

- ‏שלושת הבתים הראשונים של כתובת MAC הם **OUI**, המזהה של היצרן. גם `00:0c:29` וגם `00:50:56` שייכים ל-**VMware**, כלומר שני הצדדים הם כרטיסי רשת וירטואליים.
- ‏לשרת האינטרנט ולנתב יש **אותה כתובת MAC**. זה צפוי: MAC עובר רק ברשת המקומית. חבילה לשרת מרוחק נשלחת לנתב, והנתב מעביר אותה הלאה. ברשת המקומית רואים רק את ה-MAC של הנתב, אף פעם לא של השרת המרוחק.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש20.</b> אילו סימנים בקובץ מראים שהוא נוצר באופן מלאכותי, ולא נלכד מרשת אמיתית?</summary>

‏הקובץ תקין לגמרי מבחינה טכנית, אבל כמה פרטים לא קורים ברשת אמיתית:

- ‏**TTL של 64 בחבילות של שרת האינטרנט.** שרת Linux מתחיל ב-TTL של 64, וכל נתב בדרך מוריד 1. שרת באינטרנט נמצא כמה נתבים מאיתנו, ולכן ה-TTL היה צריך להגיע נמוך יותר, למשל 50 עד 60.
- **שדה ה-IP ID עולה ב-1 בכל חבילה, בלי קשר למי שלח אותה** (‏`0x1001`, ‏`0x1002`, ‏`0x1003`...). לכל מחשב יש מונה משלו, ולכן שלושה מחשבים שונים לא יכולים לייצר רצף משותף.
- ‏**מספרי רצף התחלתיים עגולים** (1000 ו-5000). במערכות אמיתיות הם אקראיים.
- ‏**חלון TCP קבוע** של 64240 בכל החבילות, ו-SYN בלי SACK ו-Window Scale.
- **זמנים עגולים** (‏0.012, ‏0.020, ‏0.045), כשבלכידה אמיתית יש בהם 9 ספרות אחרי הנקודה.

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -T fields -e frame.number -e ip.src -e ip.id -e ip.ttl
```

</div>

‏חשוב לזהות סימנים כאלה בעבודה של אבטחת מידע: תוקפים מייצרים לפעמים חבילות מזויפות, ופרטים כמו TTL ו-IP ID עוזרים לחשוף אותן.

</details>

---

## ‏06. שאלות תרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> כתוב פקודה אחת שסופרת כמה חבילות יש מכל פרוטוקול (לפי העמודה Protocol).</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -T fields -e _ws.col.protocol | sort | uniq -c | sort -rn
```

</div>

<div dir="ltr" align="left">

```text
      8 TCP
      2 HTTP
      2 DNS
      1 NTP
```

</div>

‏העמודה Protocol מציגה את הפרוטוקול **העליון** בכל חבילה, ולכן שתי חבילות ה-HTTP לא נספרות כ-TCP. לספירה לפי שכבה עדיף `-z io,phs` (שאלה 1).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> כמה בתים של נתונים (בלי כותרות) עברו בחיבור ה-TCP בכל כיוון?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp" -T fields -e ip.src -e tcp.len \
  | awk '{sum[$1] += $2} END {for (ip in sum) print ip, sum[ip]}'
```

</div>

| ‏מי שלח | ‏בתים של נתונים |
|---|---|
| ‏192.168.1.10 (הלקוח) | 98 |
| ‏203.0.113.10 (השרת) | 141 |

כל החיבור הוא 787 בתים (שאלה 2), אבל רק 239 מהם הם נתונים. השאר הן כותרות וחבילות בקרה (handshake, ‏ACK, ‏FIN). בהעברות קטנות כמו זו, רוב התעבורה היא תקורה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> כתוב display filter שמציג רק את חבילות ה-TCP שאין בהן נתונים ואינן חלק מה-handshake או מהסגירה.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test1.pcap -Y "tcp.len == 0 && tcp.flags.syn == 0 && tcp.flags.fin == 0"
```

</div>

‏התוצאה היא חבילות 5, 7, 9 ו-12: ACK-ים בלבד.

- ‏חבילה 5 — האישור האחרון של ה-handshake. אין בה SYN, ולכן היא עוברת את המסנן, למרות שהיא שייכת ל-handshake.
- ‏חבילות 7 ו-9 — אישורים על הבקשה ועל התשובה.
- ‏חבילה 12 — האישור האחרון של הסגירה. אין בה FIN, ולכן גם היא עוברת.

‏כדי להוציא גם את 5 ו-12, צריך לסנן לפי מספרי החבילות (`!(frame.number in {5 12})`), כי אין בכותרת של TCP שדה שאומר "החבילה הזו שייכת ל-handshake". זה ידוע רק מהמיקום שלה ברצף.

</details>

</div>
