<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test2.pcap

‏תרגיל באבחון בעיות TCP עם tshark. כל התשובות נבדקו מול הקובץ `test2.pcap`, ולכל שאלה יש הפקודה שמוצאת את התשובה.

**על הקובץ:** ‏37 חבילות בשני חיבורי TCP. הלכידה נעשתה בצד של הלקוח (`192.168.1.10`).

- ‏**חיבור 0** (חבילות 1–34): הורדה של קובץ ב-HTTP משרת `203.0.113.20`, עם הרבה בעיות בדרך.
- ‏**חיבור 1** (חבילות 35–37): ניסיון להתחבר לפורט 8080 בשרת.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test2.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. מציאת הבעיות

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> איך מוצאים מהר את כל החבילות שיש בהן בעיה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "tcp.analysis.flags"
tshark -r test2.pcap -q -z expert
```

</div>

- ‏`tcp.analysis.flags` — מסנן שתופס כל חבילה ש-tshark סימן עם בעיה כלשהי ב-TCP: שידור חוזר, Dup ACK, חלון אפס וכדומה. בקובץ הזה יש 15 כאלה.
- ‏`-z expert` — סיכום של כל ההערות, לפי חומרה: **Warns** (אזהרות), **Notes** (הערות) ו-**Chats** (מידע רגיל, כמו פתיחה וסגירה של חיבור).

‏חשוב לזכור: **tshark מסיק את הבעיות בעצמו**. אין בחבילת TCP שדה שאומר "אני שידור חוזר". tshark עוקב אחרי מספרי הרצף בכל חיבור ומזהה דפוסים. כל השדות שמתחילים ב-`tcp.analysis` מחושבים בדרך הזו.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> כמה בעיות יש מכל סוג?</summary>

<div dir="ltr" align="left">

```bash
for f in retransmission fast_retransmission spurious_retransmission out_of_order \
         lost_segment duplicate_ack zero_window zero_window_probe window_update; do
  printf "%-25s %s\n" $f $(tshark -r test2.pcap -Y "tcp.analysis.$f" | wc -l)
done
```

</div>

| ‏סוג | ‏חבילות | ‏איפה |
|---|---|---|
| `retransmission` | 4 | 5, 16, 20, 36 |
| `fast_retransmission` | 1 | 16 |
| `spurious_retransmission` | 1 | 20 |
| `lost_segment` | 2 | 10, 22 |
| `duplicate_ack` | 4 | 11, 13, 15, 21 |
| `out_of_order` | 1 | 23 |
| `zero_window` | 2 | 26, 28 |
| `zero_window_probe` | 1 | 27 |
| `window_update` | 1 | 29 |

‏שים לב: `tcp.analysis.retransmission` מסמן **כל** שידור חוזר, כולל fast ו-spurious. לכן יש 4 שידורים חוזרים בסך הכול, ולא 6.

</details>

---

## ‏02. שידורים חוזרים (Retransmission)

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> הלקוח שלח את בקשת ה-GET פעמיים (חבילות 4 ו-5). למה, וכמה זמן זה עלה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "frame.number == 5" -T fields \
  -e tcp.analysis.retransmission -e tcp.analysis.rto -e tcp.analysis.rto_frame
```

</div>

הלקוח שלח את הבקשה (חבילה 4) ולא קיבל ACK. אחרי זמן המתנה שנקרא **RTO** ‏(Retransmission Timeout), הוא שלח אותה שוב (חבילה 5). tshark מראה ש-`rto = 0.212` שניות, ושהחבילה המקורית היא חבילה 4.

‏החבילה המקורית כנראה אבדה בדרך לשרת, כי ה-ACK של השרת (חבילה 6) הגיע רק 10ms אחרי השליחה השנייה, ולא אחרי הראשונה.

‏**המחיר: 212 מילי-שניות** של המתנה, פי 20 מה-RTT של החיבור (כ-11ms). זו הסיבה ששידור חוזר אחרי timeout הוא הבעיה היקרה ביותר ב-TCP: השולח לא יודע שהחבילה אבדה עד שהזמן נגמר.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> מה ההבדל בין שידור חוזר רגיל (חבילה 5) לבין Fast Retransmission (חבילה 16)?</summary>

| | ‏שידור חוזר רגיל (RTO) | Fast Retransmission |
|---|---|---|
| ‏מה מפעיל אותו | ‏נגמר זמן ההמתנה ולא הגיע ACK | ‏הגיעו 3 Dup ACKs |
| ‏כמה זמן לוקח לגלות את האבדן | ‏מאות מילי-שניות (כאן 212ms) | ‏זמן של RTT אחד (כאן 9ms) |
| ‏מה קורה לקצב השליחה | ‏יורד חזק, מתחיל כמעט מאפס | ‏יורד בחצי בערך |

‏ב-Fast Retransmission השולח לא מחכה ל-timeout. ה-Dup ACKs אומרים לו שהחבילות **שאחרי** החבילה החסרה כבר הגיעו, ולכן הרשת עובדת ורק חבילה אחת אבדה. הוא שולח אותה מיד.

‏כאן: ה-Dup ACK השלישי נשלח ב-0.245 (חבילה 15), והחבילה החסרה נשלחה שוב ב-0.254 (חבילה 16). ההורדה נעצרה רק ל-9ms.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> תאר את הרצף בחבילות 9–17: מה אבד, ואיך TCP התאושש?</summary>

| ‏חבילה | ‏מי | ‏מה קורה |
|---|---|---|
| 9 | ‏לקוח | ‏ACK=2001: "קיבלתי עד בית 2000" |
| — | — | ‏החבילה של השרת עם Seq=2001 **אבדה בדרך** ולא נלכדה |
| 10 | ‏שרת | ‏Seq=3001 מגיעה. tshark: `Previous segment not captured`, כי חסרים בתים 2001–3000 |
| 11 | לקוח | Dup ACK ‏#1: "אני עדיין מחכה לבית 2001" |
| 12 | ‏שרת | Seq=4001 |
| 13 | לקוח | Dup ACK ‏#2 |
| 14 | ‏שרת | Seq=5001 |
| 15 | לקוח | Dup ACK ‏#3 |
| 16 | ‏שרת | ‏Fast Retransmission של Seq=2001 |
| 17 | ‏לקוח | ‏ACK=6001: "קיבלתי הכול עד בית 6000" |

‏הלקוח שמר בצד את 3 החבילות שהגיעו אחרי החור. ברגע שהחבילה החסרה הגיעה, הוא אישר את כולן בבת אחת (ACK קופץ מ-2001 ל-6001). השרת לא צריך לשלוח אותן שוב.

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "tcp.analysis.duplicate_ack" -T fields \
  -e frame.number -e tcp.analysis.duplicate_ack_num -e tcp.analysis.duplicate_ack_frame
```

</div>

‏`duplicate_ack_frame = 9` אומר שכל ה-Dup ACKs הם העתקים של חבילה 9.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> ההודעה <code>Previous segment not captured</code> אומרת תמיד שחבילה אבדה ברשת?</summary>

‏**לא.** היא אומרת רק שיש חור במספרי הרצף: tshark ראה חבילה, אבל לא ראה את החבילה שהייתה צריכה להגיע לפניה. יש לזה שלוש סיבות אפשריות:

1. ‏החבילה **אבדה ברשת**.
2. ‏החבילה הגיעה, אבל **כלי הלכידה לא הספיק לתפוס אותה** (למשל בעומס גבוה).
3. ‏החבילה **עוד בדרך**, ותגיע בסדר הפוך.

‏כדי לדעת מה קרה, בודקים מה קרה אחר כך:

- ‏בחבילה 10, השרת שלח שוב את החבילה החסרה (חבילה 16). זה מוכיח שהיא **באמת אבדה** (סיבה 1).
- ‏בחבילה 22, החבילה החסרה הגיעה מילי-שנייה אחר כך (חבילה 23), בלי ששלחו אותה שוב. זה **סדר הפוך** (סיבה 3).

‏ההודעה המלאה ב-`-z expert` אפילו מזכירה את זה: `(common at capture start)`, כי בתחילת לכידה תמיד חסרות חבילות שנשלחו לפניה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> חבילה 20 מסומנת <code>Spurious Retransmission</code>. מה זה, ומה קרה בפועל?</summary>

‏**Spurious Retransmission** הוא שידור חוזר **מיותר**: השולח שלח שוב נתונים שכבר הגיעו ואושרו.

| ‏חבילה | ‏זמן | ‏מה קורה |
|---|---|---|
| 18 | 0.260 | ‏השרת שולח Seq=6001 |
| 19 | 0.261 | ‏הלקוח מאשר: ACK=7001 |
| 20 | 0.480 | ‏השרת שולח **שוב** את Seq=6001 |
| 21 | 0.481 | הלקוח עונה ב-Dup ACK ‏(ACK=7001 שוב) |

‏הלקוח אישר תוך מילי-שנייה, ובכל זאת השרת חיכה 220ms ושלח שוב. המסקנה: **ה-ACK של הלקוח (חבילה 19) אבד בדרך לשרת**. השרת לא קיבל אישור, והגיע ל-timeout.

‏tshark יודע שזה מיותר כי הלכידה בצד של הלקוח: הוא כבר ראה את ה-ACK על הנתונים האלה. בלכידה בצד של השרת אותה חבילה הייתה נראית כשידור חוזר רגיל, כי שם לא רואים את ה-ACK שאבד.

‏**מכאן כלל חשוב: מה שרואים בלכידה תלוי במקום שבו לוכדים.** לאבחון מלא של בעיה כדאי ללכוד בשני הצדדים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> חבילה 23 הגיעה עם Seq נמוך מהחבילה שלפניה. למה tshark סימן אותה כ-Out-Of-Order ולא כשידור חוזר?</summary>

| ‏חבילה | ‏זמן | Seq |
|---|---|---|
| 22 | 0.490 | ‏8001 (חסרים 7001–8000) |
| 23 | 0.491 | 7001 |

‏tshark מבדיל בין השניים לפי **הזמן**:

- ‏חבילה 23 הגיעה **1ms** אחרי חבילה 22, פחות מה-RTT של החיבור (11ms). אין מספיק זמן כדי שהשולח יגלה אבדן וישלח שוב. לכן מדובר באותה חבילה מקורית, שפשוט הגיעה מאוחר: הרשת החליפה את הסדר של שתי החבילות.
- ‏שידור חוזר היה מגיע לפחות RTT אחד אחרי החור, כי השולח צריך קודם לקבל Dup ACKs או להגיע ל-timeout.

‏Out-Of-Order הוא לא אבדן: שום נתון לא נשלח פעמיים. אבל אם זה קורה הרבה, זה יכול לגרום ל-Fast Retransmission מיותר (3 Dup ACKs בגלל סדר הפוך בלבד).

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "tcp.stream == 0" -T fields -e tcp.analysis.initial_rtt | sort -u
```

</div>

</details>

---

## ‏03. חלון אפס (Zero Window)

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> מה קרה בחבילות 26–29?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "frame.number >= 26 && frame.number <= 29" -T fields \
  -e frame.number -e frame.time_relative -e ip.src -e tcp.window_size -e tcp.len
```

</div>

| ‏חבילה | ‏זמן | ‏מי | ‏חלון | ‏מה קורה |
|---|---|---|---|---|
| 26 | 0.501 | ‏לקוח | **0** | ‏`ZeroWindow`: "הבאפר שלי מלא, אל תשלח" |
| 27 | 0.801 | ‏שרת | | ‏`ZeroWindowProbe`: שולח בית אחד, לבדוק אם החלון נפתח |
| 28 | 0.802 | ‏לקוח | **0** | ‏`ZeroWindowProbeAck`: "עדיין מלא" |
| 29 | 1.400 | ‏לקוח | 64240 | ‏`Window Update`: "יש מקום, אפשר להמשיך" |

‏החלון (window) ב-TCP הוא כמה בתים הצד המקבל מוכן לקבל עכשיו. חלון 0 אומר שהבאפר מלא, והשולח חייב לעצור.

‏ההורדה נעצרה ל-**899 מילי-שניות** (מ-0.501 עד 1.400).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> חלון אפס הוא בעיה ברשת?</summary>

‏**לא.** זו הבעיה הכי חשובה להבין בקובץ: חלון אפס אומר שה**תוכנה בצד המקבל** לא קוראת את הנתונים מהר מספיק. הרשת עבדה מצוין: הנתונים הגיעו, נכנסו לבאפר, ושם נתקעו.

‏סיבות אופייניות:

- ‏התוכנה עסוקה במשהו אחר (למשל כותבת לדיסק איטי).
- ‏המחשב המקבל עמוס (CPU או זיכרון).
- ‏באג בתוכנה: היא הפסיקה לקרוא מהסוקט.

‏בראיונות זו שאלה נפוצה: **"האתר איטי, הרשת אשמה?"** אם רואים Zero Window מהלקוח, הבעיה אצל הלקוח. אם רואים אותו מהשרת, הבעיה בשרת. בשני המקרים, הוספת רוחב פס לא תעזור.

‏בדיקה על המחשב עצמו:

<div dir="ltr" align="left">

```bash
ss -tm        # Recv-Q גבוה = נתונים שהתוכנה עוד לא קראה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> למה השרת שלח בית אחד בלבד בחבילה 27?</summary>

‏זה **Zero Window Probe**. כשהחלון 0, השולח לא שולח נתונים, אבל הוא גם לא יכול לחכות בלי סוף ל-Window Update: אם ה-Window Update יאבד ברשת, שני הצדדים יחכו זה לזה לנצח (deadlock).

‏לכן השולח שולח מדי פעם חבילה קטנה, בית אחד, כדי לחייב את הצד השני לענות ולהודיע מה החלון שלו. כאן הלקוח ענה שהחלון עדיין 0 (חבילה 28), ולכן השרת המשיך לחכות.

‏הבית הזה לא אושר (ACK נשאר 10001), ולכן השרת שלח אותו שוב בתחילת חבילה 30, כשהחלון נפתח.

</details>

---

## ‏04. חיבור לפורט סגור

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> מה קרה בחיבור לפורט 8080 (חבילות 35–37)?</summary>

| ‏חבילה | ‏זמן | ‏מה קורה |
|---|---|---|
| 35 | 2.000 | ‏הלקוח שולח SYN |
| 36 | 3.004 | ‏אין תשובה, הלקוח שולח שוב SYN (`TCP Retransmission`) |
| 37 | 3.014 | ‏השרת עונה **RST, ACK** |

‏**RST** כתשובה ל-SYN אומר: "אין כלום על הפורט הזה". זו הודעת **Connection refused** שהתוכנה מקבלת.

‏ה-SYN נשלח שוב אחרי **1.004 שניות**. זה ה-RTO ההתחלתי ב-Linux: לפני שיש מדידה של RTT, ההמתנה הראשונה היא שנייה אחת. אם גם השני לא נענה, ההמתנה מוכפלת (2, 4, 8 שניות...).

‏ה-SYN הראשון כנראה אבד, כי ה-RST הגיע 10ms (RTT אחד) אחרי השני.

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "tcp.stream == 1"
tshark -r test2.pcap -Y "tcp.flags.reset == 1"
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> מה ההבדל בין RST, לבין SYN שלא נענה בכלל?</summary>

| ‏מה רואים | ‏מה זה אומר | ‏מה התוכנה מקבלת |
|---|---|---|
| ‏SYN, ואחריו **RST** | ‏השרת זמין, אבל אין שום תוכנה שמאזינה לפורט | ‏`Connection refused` מיד |
| SYN, ‏SYN, ‏SYN... **בלי תשובה** | חומת אש חוסמת בשקט, או שהשרת לא זמין בכלל | `Connection timed out` אחרי בערך דקה |
| ‏SYN, ואחריו **ICMP Unreachable** | ‏חומת אש או נתב דוחים את החיבור | ‏`No route to host` או `Connection refused` |

‏כאן יש RST, ולכן ידוע שהשרת עצמו עובד, ורק לא רץ עליו שירות בפורט 8080.

</details>

---

## ‏05. ניתוח מעמיק

<details dir="rtl" align="right">
<summary>‏<b>ש14.</b> ההורדה של 11,000 בתים לקחה 1.4 שניות, ב-RTT של 11ms. לאן הלך הזמן?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "http.response" -T fields -e frame.number -e http.time
```

</div>

‏`http.time = 1.398`: מהבקשה (חבילה 4) ועד שהתשובה הושלמה (חבילה 30).

| ‏בעיה | ‏חבילות | ‏זמן שאבד |
|---|---|---|
| ‏חלון אפס | 26–29 | **899ms** |
| ‏ACK שאבד, ושידור חוזר מיותר | 18–20 | 220ms |
| ‏הבקשה אבדה, ושידור חוזר אחרי timeout | 4–5 | 212ms |
| ‏חבילה שאבדה, ו-Fast Retransmission | 10–16 | 12ms |
| ‏**סך הכול** | | ‏**כ-1,343ms** |

‏בלי הבעיות, ההורדה הייתה לוקחת כ-55ms. כמעט כל הזמן הלך על המתנה.

‏שתי מסקנות:

- ‏**הבעיה הכי גדולה לא הייתה ברשת:** 899ms מתוך 1.4 שניות היו בגלל הלקוח עצמו (חלון אפס).
- ‏**אבדן שמתגלה מהר זול, אבדן שמתגלה לאט יקר:** ה-Fast Retransmission עלה 12ms, ושני ה-timeouts עלו יחד 432ms.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש15.</b> ב-<code>-z expert</code> מופיעה הערה <code>Ambiguous ACK following Karn's definition</code>. מה זה?</summary>

‏כשהשולח שלח חבילה פעמיים ואז מקבל ACK, הוא **לא יכול לדעת לאיזה מהשתיים ה-ACK שייך**. לכן הוא לא יכול למדוד RTT מהחבילה הזו: אם ה-ACK הוא על המקורית, ה-RTT ארוך מאוד, ואם על השנייה, הוא קצר.

‏**האלגוריתם של Karn** אומר: אל תמדוד RTT מחבילות ששודרו שוב. tshark מסמן ACK כזה כ-Ambiguous (לא חד-משמעי).

‏בקובץ יש 3 כאלה, וכולם תשובות לחבילות ששודרו פעמיים:

- ‏חבילה 6 — ה-ACK של השרת על הבקשה, שנשלחה פעמיים (חבילות 4 ו-5).
- ‏חבילה 21 — ה-Dup ACK של הלקוח, אחרי ה-Spurious Retransmission.
- ‏חבילה 37 — ה-RST, שהגיע אחרי שה-SYN נשלח פעמיים.

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y '_ws.expert.message contains "Karn"' -T fields -e frame.number
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש16.</b> מה ה-TTL של החבילות מהשרת, ומה זה אומר על המרחק אליו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -T fields -e ip.src -e ip.ttl | sort -u
```

</div>

| ‏מקור | TTL |
|---|---|
| ‏192.168.1.10 (הלקוח) | 64 |
| ‏203.0.113.20 (השרת) | 52 |

‏Linux שולח חבילות עם TTL התחלתי של 64, וכל נתב בדרך מוריד 1. אם השרת מריץ Linux, הוא נמצא **12 נתבים** מהלקוח (64 − 52 = 12).

ערכי TTL התחלתיים נפוצים: 64 ב-Linux וב-macOS, ‏128 ב-Windows, ו-255 בציוד רשת. כך אפשר לפעמים גם לנחש איזו מערכת הפעלה שלחה את החבילה.

‏ה-TTL של הלקוח הוא 64, כי הלכידה נעשתה אצלו, לפני שהחבילה עברה נתב כלשהו.

</details>

---

## ‏06. שאלות תרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> כתוב פקודה שמציגה כמה שידורים חוזרים היו בכל חצי שנייה.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -q -z io,stat,0.5,"tcp.analysis.retransmission","tcp.analysis.flags"
```

</div>

| ‏זמן | ‏שידורים חוזרים | ‏כל הבעיות |
|---|---|---|
| 0.0–0.5 | 3 | 10 |
| 0.5–1.0 | 0 | 3 |
| 1.0–1.5 | 0 | 1 |
| 3.0–3.5 | 1 | 1 |

‏`io,stat` מחלק את הלכידה לפרקי זמן ומונה חבילות לפי מסנן. בלכידה ארוכה, כך מוצאים **מתי** התחילה בעיה, למשל אם השידורים החוזרים קופצים בשעה מסוימת.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> מצא לכל שידור חוזר את מספר החבילה המקורית, ואת הזמן שעבר ביניהן.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "tcp.analysis.rto" -T fields \
  -e frame.number -e tcp.analysis.rto_frame -e tcp.analysis.rto
```

</div>

| ‏שידור חוזר | ‏חבילה מקורית | ‏זמן |
|---|---|---|
| 5 | 4 | 0.212 |
| 36 | 35 | 1.004 |

‏tshark ממלא את `tcp.analysis.rto` רק בשידורים חוזרים שנגרמו מ-timeout. ב-Fast Retransmission (חבילה 16) וב-Spurious Retransmission (חבילה 20) השדה ריק, ולכן הן לא מופיעות. את הזמן שלהן מחשבים לבד, לפי ה-Seq:

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "tcp.stream == 0 && tcp.len > 0 && ip.src == 203.0.113.20" \
  -T fields -e frame.number -e frame.time_relative -e tcp.seq | sort -k3 -n
```

</div>

‏שתי שורות עם אותו Seq הן אותם נתונים שנשלחו פעמיים:

- ‏Seq=6001 בחבילות 18 ו-20: ה-Spurious Retransmission, בהפרש של 220ms.
- ‏Seq=10001 בחבילות 27 ו-30: ה-Zero Window Probe, ואחריו הנתונים שנשלחו כשהחלון נפתח (הבית הראשון שלהם הוא אותו בית של ה-probe).

‏ל-Seq=2001 יש רק שורה אחת (חבילה 16), כי החבילה המקורית אבדה לפני שהגיעה ללקוח ולא נלכדה. לכן את ה-Fast Retransmission אי אפשר למצוא בשיטה הזו, אלא רק לפי הסימון של tshark.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> כתוב מסנן שמציג רק בעיות שנגרמו מהרשת, בלי בעיות שנגרמו מהמחשבים עצמם.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test2.pcap -Y "tcp.analysis.retransmission || tcp.analysis.lost_segment || tcp.analysis.out_of_order || tcp.analysis.duplicate_ack"
```

</div>

התוצאה: 11 חבילות, ‏5, ‏10, ‏11, ‏13, ‏15, ‏16, ‏20, ‏21, ‏22, ‏23 ו-36.

‏לא נכללו:

- ‏**Zero Window ו-Window Update** — הבעיה בתוכנה המקבלת, לא ברשת (שאלה 10).
- ‏**RST** — השרת דחה את החיבור. זו תשובה, לא בעיית רשת (שאלה 12).

‏החלוקה הזו היא הצעד הראשון בכל אבחון: להבין אם צריך לבדוק את הרשת, או את המחשבים שבקצוות שלה.

</details>

</div>
