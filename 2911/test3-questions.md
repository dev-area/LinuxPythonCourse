<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test3.pcap

‏תרגיל באבחון בעיות DNS עם tshark. כל התשובות נבדקו מול הקובץ `test3.pcap`, ולכל שאלה יש הפקודה שמוצאת את התשובה.

**על הקובץ:** ‏34 חבילות בכ-12 שניות. הלכידה נעשתה בצד של הלקוח (`192.168.1.10`). שרת ה-DNS של הרשת הוא הנתב, `192.168.1.1`.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test3.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. סקירה כללית

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> כמה תשובות DNS יש בקובץ, וכמה מהן הצליחו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.flags.response == 1" -T fields -e dns.flags.rcode | sort | uniq -c
```

</div>

| rcode | ‏שם | ‏משמעות | ‏תשובות |
|---|---|---|---|
| 0 | NOERROR | ‏אין שגיאה | 7 |
| 2 | SERVFAIL | ‏השרת לא הצליח לענות | 1 |
| 3 | NXDOMAIN | ‏השם לא קיים | 4 |
| 5 | REFUSED | ‏השרת מסרב לענות | 1 |

‏יש 13 תשובות, ורק 7 מהן בלי שגיאה. גם מבין ה-7 האלה, לא כולן באמת נתנו כתובת: אחת קטועה (שאלה 10), אחת ריקה (שאלה 11), ואחת חשודה (שאלה 12).

**rcode** ‏(Response Code) הוא שדה בכותרת של תשובת DNS שאומר אם השאילתה הצליחה. זה הדבר הראשון לבדוק בכל בעיית DNS.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> DNS עובר ב-UDP, בלי חיבור. איך מתאימים תשובה לשאילתה?</summary>

‏לפי שני דברים, שחייבים להתאים שניהם:

1. **Transaction ID** ‏(`dns.id`) — מספר של 16 ביט שהלקוח שם בשאילתה, והשרת מעתיק לתשובה.
2. ‏**הפורט** — השאילתה יוצאת מפורט אקראי, והתשובה חייבת לחזור לאותו פורט.

‏tshark עושה את ההתאמה בעצמו, ומוסיף שדות:

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.flags.response == 1" -T fields \
  -e frame.number -e dns.id -e dns.response_to -e dns.time
tshark -r test3.pcap -2 -Y "dns.flags.response == 0" -T fields \
  -e frame.number -e dns.response_in
```

</div>

- ‏`dns.response_to` — בתשובה: מספר החבילה של השאילתה.
- ‏`dns.response_in` — בשאילתה: מספר החבילה של התשובה.
- ‏`dns.time` — הזמן מהשאילתה עד התשובה.

‏ל-`dns.response_in` צריך את הדגל **`-2`** (קריאה בשני מעברים). בלי זה tshark קורא את הקובץ פעם אחת, וכשהוא מגיע לשאילתה הוא עוד לא ראה את התשובה שאחריה.

</details>

---

## 02. ‏NXDOMAIN: השם לא קיים

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> מה הבעיה בחבילות 1–2, ולמה יש בתשובה רשומת SOA?</summary>

<div dir="ltr" align="left">

```text
1  Standard query 0x51c3 A www.exmaple.com
2  Standard query response 0x51c3 No such name A www.exmaple.com SOA a.gtld-servers.net
```

</div>

שגיאת כתיב: `exmaple` במקום `example`. השם לא קיים, והשרת עונה **NXDOMAIN** ‏(rcode 3).

‏רשומת ה-**SOA** במקטע ה-authority אומרת למי ששאל: "התשובה הזו מגיעה מהאזור `com`, ואפשר לשמור אותה ב-cache". השדה `minimum` ב-SOA קובע כמה זמן לשמור **תשובה שלילית**:

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.soa.minimum_ttl" -T fields \
  -e frame.number -e dns.qry.name -e dns.soa.mname -e dns.soa.minimum_ttl
```

</div>

‏כאן `minimum_ttl = 900`, כלומר 15 דקות. זה נקרא **negative caching**.

‏למה זה חשוב: אם יוצרים רשומת DNS חדשה ומישהו שאל עליה ממש לפני כן, הוא ימשיך לקבל NXDOMAIN עד 15 דקות. "יצרתי את הרשומה ועדיין לא עובד" נגרם הרבה פעמים מזה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> המשתמש ניסה להגיע ל-<code>intranet</code>. למה נשלחו 3 שאילתות (חבילות 3–8)?</summary>

| ‏חבילה | ‏שאילתה | ‏תשובה |
|---|---|---|
| 3–4 | `intranet.home.lan` | NXDOMAIN |
| 5–6 | `intranet.corp.example.com` | NXDOMAIN |
| 7–8 | `intranet` | NXDOMAIN |

‏זו **רשימת search domains**. כשמקלידים שם קצר בלי נקודות, ה-resolver במחשב מוסיף לו כל אחד מהדומיינים שברשימה, לפי הסדר, ורק בסוף שואל על השם כמו שהוא. ב-Linux הרשימה נמצאת ב-`/etc/resolv.conf`:

<div dir="ltr" align="left">

```text
search home.lan corp.example.com
```

</div>

‏כל הניסיונות נכשלו: השם לא קיים באף אחד מהדומיינים.

- ‏**הבעיה:** שם אחד עלה 3 שאילתות ו-44ms. בשם שלא קיים, כל אפליקציה שמנסה שוב ושוב מכפילה את התעבורה.
- ‏**הפתרון:** להשתמש בשם מלא (FQDN), ואפילו עם נקודה בסוף (`intranet.corp.example.com.`), כדי שה-resolver לא ינסה search domains בכלל.

</details>

---

## ‏03. שגיאות של השרת

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> מה ההבדל בין SERVFAIL (חבילה 15) לבין NXDOMAIN?</summary>

| | NXDOMAIN | SERVFAIL |
|---|---|---|
| ‏מה זה אומר | ‏**השם לא קיים**. זו תשובה ודאית | ‏**השרת לא הצליח לברר** אם השם קיים |
| ‏נשמר ב-cache | ‏כן, לפי ה-SOA | ‏בדרך כלל לא, או לזמן קצר מאוד |
| ‏מה עושים | ‏בודקים את השם | ‏בודקים את השרת או את הדומיין |

‏השאילתה על `secure.badsig.example` לקחה 415ms ונכשלה ב-SERVFAIL. סיבות נפוצות:

- ‏**חתימות DNSSEC לא תקינות** בדומיין: ה-resolver בודק את החתימה, היא נכשלת, והוא מסרב לתת תשובה שאולי זויפה.
- ‏שרתי ה-DNS של הדומיין לא זמינים, או לא עונים.
- ‏הגדרה שגויה של הדומיין אצל הרשם.

‏כדי לבדוק אם הבעיה היא DNSSEC, שואלים שוב עם `+cd` (Checking Disabled). אם התשובה מגיעה, הבעיה היא בחתימות:

<div dir="ltr" align="left">

```bash
dig secure.badsig.example        # SERVFAIL
dig +cd secure.badsig.example    # מגיעה תשובה = בעיית DNSSEC
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> למה השרת <code>198.51.100.53</code> סירב לענות (חבילה 17)?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.flags.response == 1 && dns.flags.recavail == 0" -T fields \
  -e frame.number -e ip.src -e dns.flags.rcode
```

</div>

השרת ענה **REFUSED** ‏(rcode 5), ובתשובה הדגל **RA** ‏(Recursion Available) כבוי. כלומר: "אני לא מבצע חיפושים בשביל לקוחות כמוך".

‏זה שרת DNS שלא שייך לרשת שלנו: הוא לא `192.168.1.1`, וה-TTL של החבילות שלו הוא 55, כלומר הוא כ-9 נתבים מאיתנו. שרתי DNS מוגדרים לענות רק ללקוחות של הארגון שלהם, כי שרת שעונה לכולם (open resolver) משמש תוקפים להתקפות DDoS.

‏**הסיבה האפשרית בצד שלנו:** הוגדר במחשב שרת DNS לא נכון, למשל כתובת שהועתקה מרשת אחרת. בודקים מה כתוב ב-`/etc/resolv.conf`, או מריצים `resolvectl status`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> חבילה 18 היא שאילתת DNS, והתשובה (חבילה 19) היא ICMP. מה קרה?</summary>

<div dir="ltr" align="left">

```text
18  192.168.1.10 → 192.168.1.53  DNS   Standard query 0x4f11 A www.example.com
19  192.168.1.53 → 192.168.1.10  ICMP  Destination unreachable (Port unreachable)
```

</div>

המחשב `192.168.1.53` קיים ועונה, אבל **אין עליו שרת DNS**. כשמגיעה חבילת UDP לפורט שאף תוכנה לא מאזינה לו, הקרנל עונה ב-ICMP מסוג 3 קוד 3, ‏`Port Unreachable`.

‏בתוך הודעת ה-ICMP יש העתק של תחילת החבילה המקורית: כותרת ה-IP ו-8 הבתים הראשונים של ה-UDP. כך הלקוח יודע לאיזו שאילתה ההודעה מתייחסת.

| ‏מה רואים | ‏מה זה אומר |
|---|---|
| ICMP Port Unreachable | ‏המחשב קיים, אבל אין עליו שרת DNS |
| ‏אין תשובה בכלל | ‏המחשב לא קיים, או שחומת אש חוסמת בשקט |
| REFUSED | ‏יש שרת DNS, אבל הוא לא מוכן לענות לנו |

‏ICMP הוא למעשה "חדשות טובות": הלקוח יודע מיד שאין טעם לחכות, ועובר לשרת הבא. בלי ICMP הוא היה מחכה עד timeout.

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "icmp.type == 3 && icmp.code == 3"
```

</div>

</details>

---

## ‏04. זמנים

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> השאילתה על <code>mail.example.org</code> נשלחה פעמיים (חבילות 9 ו-10). איך יודעים שזו אותה שאילתה, ולא שתי שאילתות?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y 'dns.qry.name == "mail.example.org"' -T fields \
  -e frame.number -e frame.time_relative -e dns.id -e udp.srcport -e dns.retransmit_request_in
```

</div>

שתי השאילתות זהות: אותו ID ‏(`0x7a90`), אותו פורט מקור (55375), ואותו שם. tshark מסמן את חבילה 10 בשדה `dns.retransmit_request_in = 9`, ובאזהרה ב-`-z expert`: ‏`DNS query retransmission. Original request in frame 9`.

‏הלקוח שלח את השאילתה, לא קיבל תשובה תוך שנייה, ושלח שוב. השאילתה הראשונה כנראה אבדה.

- ‏ב-`dns.time` של התשובה (חבילה 11) רשום **1.022** שניות, כי tshark מודד מהשאילתה **המקורית**. ה-resolver עצמו ענה תוך 21ms מהשאילתה השנייה.
- זמן ההמתנה של ה-resolver נקבע ב-`/etc/resolv.conf` (‏`options timeout:N`). ב-glibc ברירת המחדל היא **5 שניות**, כך ששאילתה אחת שאבדה יכולה לעכב את האתר בחמש שניות שלמות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> איך מוצאים את השאילתות האיטיות? מה האיטית ביותר?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.time > 0.1" -T fields -e frame.number -e dns.qry.name -e dns.time
```

</div>

| ‏חבילה | ‏שם | ‏זמן |
|---|---|---|
| 13 | `cdn.example.net` | **2.312** |
| 11 | `mail.example.org` | 1.022 |
| 15 | `secure.badsig.example` | 0.415 |

האיטית ביותר היא `cdn.example.net`, עם **2.3 שניות**. בתשובה יש שרשרת: ‏`cdn.example.net` הוא **CNAME** (שם נרדף) של `edge.cdn-provider.example`, ורק לשם הזה יש כתובת.

‏כל CNAME יכול לחייב את ה-resolver לבצע חיפוש נוסף בשרתים של דומיין אחר, ולכן שרשראות ארוכות מאטות את התשובה. סיבות אפשריות נוספות: שרתי ה-DNS של ספק ה-CDN רחוקים או עמוסים, או שה-cache של ה-resolver היה ריק.

‏שאילתות DNS תקינות לוקחות בדרך כלל עד כמה עשרות מילי-שניות. כל מה שמעל 100ms שווה בדיקה.

</details>

---

## ‏05. גודל, TCP ותשובות ריקות

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> למה הלקוח שאל על <code>pool.example.org</code> פעם ב-UDP ופעם ב-TCP (חבילות 20–29)?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.flags.truncated == 1" -T fields \
  -e frame.number -e udp.length -e dns.count.answers
```

</div>

| ‏חבילה | ‏מה קורה |
|---|---|
| 20 | ‏שאילתה ב-UDP |
| 21 | תשובה **בלי כתובות** ועם דגל **TC** ‏(Truncated) דלוק: "התשובה גדולה מדי ל-UDP" |
| 22–24 | ‏הלקוח פותח חיבור TCP לפורט 53 |
| 25 | ‏אותה שאילתה ב-TCP |
| 26 | ‏התשובה המלאה: 40 כתובות, 1,370 בתים |
| 27–29 | ‏סגירת החיבור |

‏ב-DNS הבסיסי, תשובה ב-UDP מוגבלת ל-**512 בתים**. התשובה כאן גדולה פי 2.5, ולכן השרת שלח רק את הכותרת עם הדגל TC, והלקוח עבר ל-TCP.

‏שני דברים לשים לב אליהם:

- ‏**tshark לא מסמן את זה.** חבילה 21 נראית כמו תשובה רגילה. רק הפילטר `dns.flags.truncated == 1` מוצא אותה.
- ‏**DNS ב-TCP מתחיל באורך.** לפני כל הודעה יש 2 בתים של אורך (`dns.length = 1314`), כי ב-TCP אין גבולות בין הודעות.

‏**חשוב בעבודה:** אם חומת אש חוסמת **TCP** לפורט 53 (הגדרה נפוצה ושגויה), שמות עם תשובות גדולות פשוט לא יעבדו, וכל השאר יעבדו. זו תקלה שקשה מאוד למצוא בלי לכידה.

‏ההרחבה **EDNS0** מאפשרת ללקוח להודיע שהוא מקבל תשובות UDP גדולות יותר (בדרך כלל 1232 בתים). בשאילתות בקובץ הזה אין EDNS0, ולכן חלה מגבלת 512.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> השאילתה בחבילה 30 קיבלה NOERROR, אבל בלי אף כתובת. איך זה ייתכן?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.flags.response == 1 && dns.flags.rcode == 0 && dns.count.answers == 0 && dns.flags.truncated == 0" \
  -T fields -e frame.number -e dns.qry.name -e dns.qry.type
```

</div>

‏זו תשובה מסוג **NODATA**: השם `legacy.example.com` **קיים**, אבל אין לו רשומה מהסוג שביקשו. השאילתה הייתה על **AAAA** (כתובת IPv6), ולשרת יש רק כתובת IPv4.

| | NXDOMAIN | NODATA |
|---|---|---|
| rcode | 3 | 0 (NOERROR) |
| ‏מספר תשובות | 0 | 0 |
| ‏מה זה אומר | ‏השם לא קיים בכלל | ‏השם קיים, אבל אין לו רשומה מהסוג הזה |

‏זו לא שגיאה: מחשבים מודרניים שואלים גם A וגם AAAA, ומשתמשים במה שיש.

‏בפילטר צריך את `dns.flags.truncated == 0`. בלעדיו גם חבילה 21 (התשובה הקטועה) הייתה נתפסת, כי גם בה rcode הוא 0 ואין כתובות.

</details>

---

## ‏06. אבטחה

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> לשאילתה על <code>bank.example.com</code> הגיעו שתי תשובות. מה קרה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y 'dns.qry.name == "bank.example.com"' -T fields \
  -e frame.number -e frame.time_relative -e dns.id -e dns.a -e dns.resp.ttl -e dns.unsolicited
```

</div>

| ‏חבילה | ‏זמן | ID | ‏כתובת | TTL | |
|---|---|---|---|---|---|
| 32 | 12.000 | `0x6e3a` | | | ‏השאילתה |
| 33 | 12.003 | `0x9b14` | 198.51.100.66 | **86400** | `dns.unsolicited` |
| 34 | 12.021 | `0x6e3a` | 203.0.113.80 | 300 | ‏התשובה האמיתית |

‏חבילה 33 היא תשובה **שאף אחד לא ביקש**: ה-ID שלה לא מתאים לאף שאילתה בקובץ. tshark מסמן אותה ב-`dns.unsolicited`.

‏הסימנים שמדובר ב-**ניסיון זיוף (DNS spoofing)**:

- ‏היא הגיעה **מהר מדי**: אחרי 3ms, כשהתשובה האמיתית לקחה 21ms. תוקף צריך לנצח את התשובה האמיתית במרוץ.
- ‏היא נותנת **כתובת אחרת**, לשם רגיש (בנק).
- ה-**TTL של יום שלם** (‏86400) נועד שהכתובת המזויפת תישאר ב-cache כמה שיותר זמן.
- ‏כתובת המקור היא של שרת ה-DNS שלנו (`192.168.1.1`). ב-UDP קל לזייף כתובת מקור.

‏הלקוח **דחה** את התשובה המזויפת, כי ה-ID שלה לא התאים. לכן ההגנה הבסיסית היא Transaction ID אקראי **ופורט מקור אקראי**: התוקף צריך לנחש את שניהם, כלומר כ-4 מיליארד אפשרויות. הגנה מלאה מזיופים נותן **DNSSEC**, שבו כל תשובה חתומה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> פורטי המקור של השאילתות שונים זה מזה. למה זה חשוב?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.flags.response == 0 && udp" -T fields -e frame.number -e udp.srcport -e dns.id
```

</div>

כל שאילתה יוצאת מפורט אחר (47797, ‏44273, ‏55533...), חוץ משאילתה ששודרה שוב (חבילה 10), שיוצאת מאותו פורט כמו המקורית.

‏עד 2008 שרתי DNS רבים שלחו את כל השאילתות מאותו פורט. אז התוקף היה צריך לנחש רק את ה-Transaction ID, כלומר 65,536 אפשרויות, ואפשר לעשות את זה בכמה שניות. זו הייתה **התקפת Kaminsky**, שאיפשרה להרעיל את ה-cache של שרתי DNS שלמים. הפתרון היה פורט מקור אקראי לכל שאילתה.

‏כשמנתחים לכידה, פורט מקור קבוע בשאילתות DNS הוא סימן לתוכנה ישנה או לא מאובטחת.

</details>

---

## ‏07. שאלות תרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> הצג טבלה של כל השאילתות שנכשלו: השם, והשגיאה במילים.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.flags.response == 1 && dns.flags.rcode != 0" -T fields \
  -e frame.number -e dns.qry.name -e dns.flags.rcode \
  | awk 'BEGIN {e[2] = "SERVFAIL"; e[3] = "NXDOMAIN"; e[5] = "REFUSED"}
         {printf "%-4s %-28s %s\n", $1, $2, e[$3]}'
```

</div>

<div dir="ltr" align="left">

```text
2    www.exmaple.com              NXDOMAIN
4    intranet.home.lan            NXDOMAIN
6    intranet.corp.example.com    NXDOMAIN
8    intranet                     NXDOMAIN
15   secure.badsig.example        SERVFAIL
17   www.example.com              REFUSED
```

</div>

‏שתי בעיות לא מופיעות בטבלה, כי לא הייתה עליהן תשובת DNS עם שגיאה: השאילתה לשרת שלא קיים (חבילה 18, עם ICMP), והתשובה הקטועה (חבילה 21, עם rcode 0).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> חשב את הזמן הממוצע של תשובת DNS. האם הממוצע מייצג נכון את המצב?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -Y "dns.time" -T fields -e dns.time \
  | sort -n | awk '{t[NR] = $1; s += $1}
                   END {printf "count=%d  avg=%.3f  median=%.3f  max=%.3f\n", NR, s/NR, t[int((NR+1)/2)], t[NR]}'
```

</div>

<div dir="ltr" align="left">

```text
count=12  avg=0.327  median=0.021  max=2.312
```

</div>

‏**לא.** הממוצע הוא 327ms, אבל רוב השאילתות ענו תוך כ-20ms (החציון הוא 21ms). שלוש שאילתות איטיות "מושכות" את הממוצע למעלה.

בניתוח ביצועים מסתכלים על **חציון** (median) ועל **מקסימום** או על אחוזונים גבוהים (p95, ‏p99), ולא רק על ממוצע. משתמש לא חווה ממוצע. הוא חווה את השאילתה האיטית.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> מצא את כל השאילתות שלא קיבלו תשובת DNS.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test3.pcap -2 -Y "dns.flags.response == 0 && !dns.response_in" \
  -T fields -e frame.number -e dns.qry.name -e dns.retransmit_request_in
```

</div>

| ‏חבילה | ‏שם | ‏הסבר |
|---|---|---|
| 10 | `mail.example.org` | ‏שידור חוזר של חבילה 9. tshark משייך את התשובה לחבילה המקורית |
| 18 | `www.example.com` | ‏נשלחה לשרת שאין עליו DNS, וקיבלה ICMP |

‏שני פרטים בפקודה:

- ‏**`-2`** — בלעדיו `dns.response_in` ריק בכל השאילתות, וכולן ייראו כאילו לא נענו (ראו ש2).
- ‏**`dns.retransmit_request_in`** — מבדיל בין שאילתה שבאמת לא נענתה לבין שידור חוזר.

‏הודעת ה-ICMP (חבילה 19) לא מופיעה בתוצאה, למרות שיש בתוכה העתק של השאילתה. היא מכילה רק כותרת IP ו-8 בתים של UDP, בלי תוכן ה-DNS, ולכן tshark לא מפענח אותה כשאילתה.

</details>

</div>
