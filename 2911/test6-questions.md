<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test6.pcap

‏תרגיל באבחון בעיות ARP עם tshark. כל התשובות נבדקו מול הקובץ `test6.pcap` (tshark 4.6.1), ולכל שאלה יש הפקודה שמוצאת את התשובה.

‏**על הקובץ:** 71 מסגרות בכ-33 שניות: 55 של ARP ו-16 של ICMP. הרשת היא `192.168.1.0/24`, והנתב הוא `192.168.1.1`. הלכידה נעשתה על הלקוח (MAC `00:0c:29:aa:10:01`), מהרגע שהוא עלה ועוד לא היתה לו כתובת IP. הוא קיבל כתובת מ-DHCP, אבל חבילות ה-DHCP לא נכללו בקובץ.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test6.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. סקירה כללית

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> אילו מכשירים יש ברשת, ואיך אפשר לדעת מה הם בלי לגשת אליהם?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -T fields -e eth.src -e eth.src.oui_resolved | sort | uniq -c
```

</div>

| MAC | ‏יצרן | ‏מסגרות | ‏מה זה |
|---|---|---|---|
| `00:0c:29:aa:10:01` | VMware | 23 | ‏הלקוח — מכונה וירטואלית |
| `50:c7:bf:12:34:56` | TP-Link | 4 | ‏הנתב |
| `3c:22:fb:5e:91:07` | Apple | 1 | ‏מחשב שמחזיק את `.40` |
| `f8:bc:12:4d:20:aa` | Dell | 1 | ‏שרת הקבצים `.20` |
| `00:15:5d:01:22:0b` | Microsoft | 1 | ‏מכונה וירטואלית של Hyper-V, גם היא `.20` |
| `3c:d9:2b:7a:00:25` | HP | 2 | ‏המדפסת `.25` |
| `b8:27:eb:4c:7e:21` | Raspberry Pi | 39 | ‏`.77` — הסורק והתוקף |

שלושת הבתים הראשונים של כתובת MAC הם ה-**OUI** (Organizationally Unique Identifier), והם מזהים את היצרן. tshark מתרגם אותם לפי הקובץ `manuf` של Wireshark. ‏`00:0c:29` הוא VMware ו-`00:15:5d` הוא Hyper-V, כך שרואים מיד אילו מכונות וירטואליות.

‏**שימו לב:** את ה-MAC קל לשנות (`ip link set dev eth0 address ...`), כך שהיצרן הוא רמז ולא הוכחה. ומכשיר שמחזיק 39 מתוך 71 מסגרות ברשת ביתית הוא חשוד מיד.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> איך עובד ARP? כמה בקשות ותשובות יש בקובץ?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y arp -T fields -e arp.opcode | sort | uniq -c
tshark -r test6.pcap -Y "frame.number == 8 || frame.number == 9" -T fields \
  -e frame.number -e eth.dst -e arp.opcode -e arp.src.proto_ipv4 -e arp.dst.proto_ipv4 -e arp.src.hw_mac
```

</div>

‏45 בקשות (opcode 1) ו-10 תשובות (opcode 2).

‏ARP מתרגם כתובת IP לכתובת MAC, בתוך אותה רשת מקומית. במסגרות 8–9:

1. ‏**בקשה** (מסגרת 8) לכתובת `ff:ff:ff:ff:ff:ff` (broadcast — כל המחשבים ברשת מקבלים): "מי זה `192.168.1.1`? תענה ל-`192.168.1.10`".
2. ‏**תשובה** (מסגרת 9) ישירות ללקוח (unicast): "`192.168.1.1` נמצא ב-`50:c7:bf:12:34:56`".

‏הלקוח שומר את התשובה ב-ARP cache, ורואים אותה ב-`ip neigh`. ל-ARP אין שום הזדהות: כל מי שעונה — מאמינים לו. זה הבסיס לבעיות בשאלות 10 ו-12.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> חלק ממסגרות ה-ARP בגודל 42 בתים, וחלק 60. למה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y arp -T fields -e frame.len -e eth.src | sort | uniq -c
```

</div>

‏כל 15 מסגרות ה-ARP של הלקוח הן בגודל 42. כל השאר בגודל 60.

‏החישוב: header של Ethernet (14) + הודעת ARP (28) = 42 בתים. אבל המינימום של מסגרת Ethernet הוא 60 בתים (בלי ה-FCS), ולכן כרטיס הרשת מוסיף ריפוד (padding) של 18 אפסים.

‏הלכידה תופסת מסגרות יוצאות **לפני** שכרטיס הרשת מוסיף את הריפוד, ומסגרות נכנסות כמו שהן הגיעו מהרשת. מכאן אפשר לזהות מאיזה צד נעשתה הלכידה: מסגרות של 42 בתים הן של המחשב שעליו הקליטו.

</details>

---

## ‏02. קבלת כתובת

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> במסגרת 1 הלקוח שואל על <code>192.168.1.40</code> מכתובת <code>0.0.0.0</code>. מה זה, ומה קרה במסגרת 2?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "arp.isprobe || arp.isannouncement || arp.isgratuitous" -T fields \
  -e frame.number -e arp.isprobe -e arp.isannouncement -e arp.isgratuitous -e arp.dst.proto_ipv4
tshark -r test6.pcap -Y "frame.number <= 2" -V | grep -E "Sender|Target"
```

</div>

זה **ARP Probe** (RFC 5227, ‏Address Conflict Detection). ‏DHCP הציע ללקוח את `.40`, ולפני שהוא משתמש בכתובת, הוא בודק שאף אחד אחר לא משתמש בה:

- ‏כתובת השולח היא `0.0.0.0`, כי ללקוח עוד אין כתובת, ואסור לו להכריז על `.40` לפני שבדק.
- ‏tshark מסמן את זה בעצמו: `(ARP Probe)`.

‏במסגרת 2 מחשב Apple עונה: "`192.168.1.40` נמצא ב-`3c:22:fb:5e:91:07`". הכתובת תפוסה. הלקוח לא משתמש בה, ושולח DHCPDECLINE לשרת.

‏**הסיבה:** למחשב ה-Apple יש כתובת קבועה (static) בתוך הטווח ש-DHCP מחלק. התיקון: להוציא את הכתובות הקבועות מטווח ה-DHCP, או להגדיר ל-Apple הזמנה (reservation) ב-DHCP. בלינוקס בודקים התנגשות בעצמנו עם `arping -D -I eth0 192.168.1.40`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> מה קורה במסגרות 3–7?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "frame.number >= 3 && frame.number <= 7" -T fields \
  -e frame.number -e frame.time_relative -e arp.src.proto_ipv4 -e arp.dst.proto_ipv4 -e _ws.col.Info
```

</div>

‏DHCP הציע כתובת חדשה, `.10`, והלקוח עובר את התהליך של RFC 5227 עד הסוף:

| ‏מסגרות | ‏זמן | ‏מה | ‏שולח |
|---|---|---|---|
| 3, 4, 5 | 1.5, 2.7, 4.1 | ‏3 Probes, במרווחים אקראיים של 1–2 שניות | `0.0.0.0` |
| — | — | ‏אף אחד לא עונה — הכתובת פנויה | — |
| 6, 7 | 6.1, 8.1 | ‏2 Announcements, במרווח של 2 שניות | `192.168.1.10` |

‏ב-**Announcement** הכתובת של השולח והכתובת שעליה שואלים זהות (`.10` ו-`.10`). הלקוח מודיע לכל הרשת "זו הכתובת שלי", כדי שמחשבים עם רשומה ישנה ב-cache יעדכנו אותה. מכאן הכתובת בשימוש — ה-Announcement הראשון יצא 4.6 שניות אחרי ה-Probe הראשון.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> המדפסת שולחת ARP בלי שאף אחד שאל אותה (מסגרות 22–23). למה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "eth.src == 3c:d9:2b:7a:00:25" -T fields \
  -e frame.number -e eth.dst -e arp.opcode -e arp.src.proto_ipv4 -e arp.dst.proto_ipv4 -e _ws.col.Info
```

</div>

‏זה **Gratuitous ARP**: הודעה שהכתובת של השולח והכתובת שעליה שואלים זהות (`.25` ו-`.25`), ונשלחת ל-broadcast. המדפסת שולחת שתי גרסאות — אחת כבקשה (מסגרת 22) ואחת כתשובה (מסגרת 23), כי מכשירים שונים מגיבים לסוג אחר.

‏שימושים רגילים:

- ‏**מכשיר עלה** — כמו כאן, המדפסת הופעלה מחדש.
- ‏**החלפת כרטיס רשת או מכשיר** — מעדכן את ה-cache אצל כולם מיד, במקום לחכות שהרשומה הישנה תפוג.
- ‏**failover** — ב-VRRP/keepalived, כשהשרת הגיבוי לוקח את הכתובת הוירטואלית, הוא שולח Gratuitous ARP כדי שכל הרשת תעבור אליו.

‏זה תקין לגמרי. אבל זה בדיוק אותו מנגנון שבו משתמש התוקף בש12. ההבדל: כאן המדפסת מכריזה על הכתובת **של עצמה**.

</details>

---

## ‏03. קישוריות

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> הלקוח שולח ping ל-<code>1.1.1.1</code>. למה הוא שולח בקשת ARP לנתב, ולא ל-<code>1.1.1.1</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "frame.number >= 8 && frame.number <= 15" -T fields \
  -e frame.number -e eth.dst -e ip.dst -e ip.ttl -e _ws.col.Info
```

</div>

‏`1.1.1.1` לא ברשת המקומית (`192.168.1.0/24`), אז הלקוח שולח לנתב. בחבילות ICMP (מסגרות 10–15):

- ‏**כתובת ה-IP** של היעד היא `1.1.1.1` — היעד הסופי.
- ‏**כתובת ה-MAC** של היעד היא `50:c7:bf:12:34:56` — הנתב, רק ה-hop הבא.

‏לכן הלקוח צריך רק את ה-MAC של הנתב. ARP לא עובר נתבים בכלל: הוא עובד רק בתוך הרשת המקומית.

התשובות חוזרות עם TTL ‏56. אם השרת מתחיל ב-64 (ברירת המחדל בלינוקס), יש 8 נתבים בדרך. חשוב לזכור את המספר הזה לש13.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> המשתמש הריץ <code>ping 192.168.1.30</code> וקיבל שגיאה. מה הוא ראה, ולמה אין בקובץ אף חבילת ICMP אל <code>.30</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "arp.dst.proto_ipv4 == 192.168.1.30 || ip.addr == 192.168.1.30" -T fields \
  -e frame.number -e frame.time_relative -e eth.src -e _ws.col.Info
```

</div>

‏מסגרות 16, 17, 18 — שלוש בקשות ARP מהלקוח, בדיוק שנייה ביניהן, ואין תשובה. (גם מסגרת 57 מופיעה, אבל זו הסריקה של ה-Pi, ש11.)

‏אין חבילת ICMP, כי הלקוח לא יכול לבנות מסגרת Ethernet בלי MAC של היעד. ה-ping בכלל לא יוצא לרשת. המשתמש רואה:

<div dir="ltr" align="left">

```text
From 192.168.1.10 icmp_seq=1 Destination Host Unreachable
```

</div>

‏השגיאה מגיעה מ-`192.168.1.10` — **הלקוח עצמו**, לא מנתב. וב-`ip neigh` הרשומה של `.30` היא `FAILED` (או `INCOMPLETE` בזמן הניסיון).

‏המסקנה: `.30` כבוי, מנותק, או בכתובת אחרת. חומת אש על `.30` לא מסבירה את זה: חומת אש חוסמת ICMP, אבל ARP עובר תמיד. אם יש תשובת ARP ואין תשובת ping — זו חומת אש.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> במסגרות 24–26 הלקוח שואל על <code>192.168.2.50</code>. מה לא בסדר בהגדרות שלו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "arp.opcode == 1 && eth.src == 00:0c:29:aa:10:01" -T fields \
  -e frame.number -e arp.dst.proto_ipv4 | sort -u -k2
```

</div>

‏`192.168.2.50` לא ב-`192.168.1.0/24`. אם ה-netmask של הלקוח היה נכון, הוא היה שולח את החבילה לנתב (כמו ב-ש7), ולא שואל ARP. הוא שואל ARP, אז הוא חושב ש-`.2.50` ברשת המקומית — כלומר ה-netmask שלו רחב מדי, כנראה `/16` (`255.255.0.0`) במקום `/24`.

‏הסימפטום: כל הכתובות ב-`192.168.0.0/16` שלא ב-`192.168.1.x` לא נגישות, וכל השאר עובד. בודקים:

<div dir="ltr" align="left">

```bash
ip -4 addr show
ip route get 192.168.2.50
```

</div>

‏אם `ip route get` מראה `dev eth0` בלי `via 192.168.1.1`, הלקוח חושב שהיעד מחובר ישירות.

</details>

---

## ‏04. כתובת כפולה

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> מה מיוחד בתשובות על <code>192.168.1.20</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "arp.src.proto_ipv4 == 192.168.1.20" -T fields \
  -e frame.number -e frame.time_relative -e arp.src.hw_mac -e eth.src.oui_resolved
tshark -r test6.pcap -Y arp.duplicate-address-detected -T fields \
  -e frame.number -e arp.duplicate-address-frame -e _ws.expert.message
```

</div>

‏לבקשה אחת (מסגרת 19) הגיעו **שתי תשובות**:

- ‏מסגרת 20, אחרי 0.8ms — `f8:bc:12:4d:20:aa` (Dell).
- ‏מסגרת 21, אחרי 1.5ms — `00:15:5d:01:22:0b` (Hyper-V).

‏tshark מסמן את מסגרת 21 בעצמו: "Duplicate IP address configured (192.168.1.20)", ו-`arp.duplicate-address-frame` מצביע על מסגרת 20, שבה הוא ראה את הכתובת הראשונה.

‏**הסימפטום:** השרת "עובד לפעמים". ה-cache שומר את התשובה האחרונה, אז הלקוח הזה ידבר עם ה-VM של Hyper-V, ולקוח אחר אולי עם ה-Dell. חיבורים נשברים כשאחד מהם שולח ARP והרשומות משתנות.

‏**מי הנכון:** ה-Dell הוא שרת הקבצים. ה-VM קיבל את `.20` ידנית, מישהו העתיק הגדרות. מוצאים אותו בטבלת ה-MAC של המתג (`show mac address-table address 0015.5d01.220b`), ומשנים לו כתובת.

</details>

---

## ‏05. אבטחה

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> מה עושה <code>192.168.1.77</code> במסגרות 27–57?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "arp.src.proto_ipv4 == 192.168.1.77" -T fields \
  -e frame.number -e frame.time_relative -e arp.dst.proto_ipv4
tshark -r test6.pcap -o arp.detect_request_storms:TRUE -o arp.detect_storm_number_of_packets:10 \
  -Y '_ws.expert.message contains "storm"' -T fields -e frame.number -e _ws.expert.message
```

</div>

‏**סריקת ARP:** 30 בקשות, לכל כתובת מ-`.1` עד `.30` לפי הסדר, אחת כל 3ms (25.000 עד 25.087). כך עובדים `arp-scan -l` או `nmap -sn` ברשת מקומית. זה מהיר ואמין יותר מ-ping, כי אי אפשר לחסום ARP בחומת אש. כל מכשיר שקיים חייב לענות.

‏הלקוח ענה (מסגרת 37), ועכשיו הסורק יודע שהוא קיים ומה ה-MAC שלו. זה השלב הראשון לפני התקפה (ש12).

‏בברירת המחדל tshark לא מזהה את זה: הזיהוי `arp.detect_request_storms` כבוי, והסף הוא 30 חבילות ב-100ms. עם הסף שהורד ל-10, tshark מסמן "ARP packet storm detected" במסגרות 38 ו-49.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> מה קורה מהשנייה 27?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "arp.src.proto_ipv4 == 192.168.1.1" -T fields \
  -e frame.number -e frame.time_relative -e arp.src.hw_mac -e eth.src.oui_resolved
tshark -r test6.pcap -q -z expert
```

</div>

| ‏מסגרות | ‏זמן | "192.168.1.1 is at" | ‏יצרן |
|---|---|---|---|
| 9 | 9.0012 | `50:c7:bf:12:34:56` | ‏TP-Link — תשובה לבקשה במסגרת 8 |
| 58, 63, 68, 71 | 27, 29, 31, 33 | `b8:27:eb:4c:7e:21` | ‏Raspberry Pi — בלי שאף אחד שאל |

‏זו **ARP spoofing** (או ARP poisoning). ה-Pi שולח ללקוח תשובות ARP כל 2 שניות: "הנתב זה אני". הלקוח מעדכן את ה-cache, ומכאן כל מה שהוא שולח לאינטרנט עובר דרך ה-Pi. בדרך כלל התוקף שולח את אותו שקר גם לנתב ("`192.168.1.10` זה אני"), ואז הוא באמצע בשני הכיוונים — **Man-in-the-Middle**. את זה לא רואים, כי הלכידה היא על הלקוח.

‏סימנים:

1. ‏**הנתב החליף MAC** — אותה כתובת IP, MAC אחר. tshark מזהיר "Duplicate IP address configured (192.168.1.1)" 4 פעמים.
2. ‏**תשובות שלא ביקשו** — אין בקשת ARP לפני 58, 63, 68 ו-71.
3. ‏**חזרה כל 2 שניות** — ההרעלה צריכה להתחדש, לפני שהרשומה הנכונה חוזרת. כלים כמו `arpspoof` ו-`bettercap` עושים בדיוק את זה.
4. ‏**היצרן** — נתב שהוא Raspberry Pi, וגם אותו מכשיר שסרק את הרשת ב-ש11.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> ה-ping ממשיך לעבוד גם אחרי ההרעלה. איך מוכיחים מהלכידה שהוא עובר דרך ה-Pi?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y icmp -T fields \
  -e frame.number -e icmp.type -e icmp.seq -e eth.dst -e eth.src -e ip.ttl -e icmp.resptime
```

</div>

| seq | ‏MAC של ה-hop הבא | ‏TTL בתשובה | ‏זמן |
|---|---|---|---|
| 1–3 | ‏`50:c7:bf:12:34:56` (הנתב) | 56 | 14.5 ms |
| 4–8 | ‏`b8:27:eb:4c:7e:21` (ה-Pi) | **55** | 14.5 ms |

- ‏כתובת ה-IP לא השתנתה (`1.1.1.1`), אבל ה-MAC של ה-hop הבא כן.
- **ה-TTL ירד באחד:** ה-Pi מעביר את החבילות כמו נתב (`ip_forward=1`), ומוריד מה-TTL. יש עכשיו hop נוסף בדרך. ‏`traceroute 1.1.1.1` יראה את `192.168.1.77` לפני `192.168.1.1`.
- ‏**הזמן לא השתנה** — 14.5ms לפני ואחרי. אי אפשר לזהות MitM לפי זמן תגובה. המשתמש לא ירגיש כלום.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש14.</b> איך מגינים מפני ARP spoofing?</summary>

| ‏הגנה | ‏איפה | ‏הערות |
|---|---|---|
| **Dynamic ARP Inspection** (DAI) | ‏מתג מנוהל | ‏המתג בודק כל תשובת ARP מול טבלת ה-DHCP snooping, וזורק תשובות שקריות. ההגנה הטובה ביותר ברשת ארגונית |
| ‏**רשומה קבועה לנתב** | ‏הלקוח | ‏`ip neigh replace 192.168.1.1 lladdr 50:c7:bf:12:34:56 dev eth0 nud permanent`. עובד, אבל קשה לתחזק בהרבה מחשבים |
| **ניטור** | שרת ברשת | ‏`arpwatch` שולח התראה כשכתובת IP מחליפה MAC |
| **802.1X** | ‏מתג | ‏רק מכשירים מאושרים מתחברים לרשת בכלל. ה-Pi לא היה מגיע לרשת |
| ‏**הצפנה** | ‏אפליקציות | ‏HTTPS, SSH, VPN. ההרעלה עדיין עובדת, אבל התוקף רואה רק תוכן מוצפן, ותעודות לא תקינות מסגירות אותו |

‏בלינוקס, `arp_ignore` ו-`arp_announce` ב-sysctl שולטים על איך המחשב **עונה** ל-ARP. הם לא מגינים מפני הרעלה.

</details>

---

## ‏06. תשובות לשאלות התרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> מצאו כל כתובת IP שהופיעה בתשובות ARP עם יותר מ-MAC אחד.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "arp.opcode == 2" -T fields -e arp.src.proto_ipv4 -e arp.src.hw_mac \
  | sort -u | awk '{n[$1]++; m[$1] = m[$1] " " $2} END {for (ip in n) if (n[ip] > 1) print ip ":" m[ip]}'
```

</div>

<div dir="ltr" align="left">

```text
192.168.1.20: 00:15:5d:01:22:0b f8:bc:12:4d:20:aa
192.168.1.1: 50:c7:bf:12:34:56 b8:27:eb:4c:7e:21
```

</div>

- ‏`for (ip in n)` ב-awk לא שומר על סדר, אז סדר השורות יכול להשתנות.
- ‏`sort -u` משאיר כל זוג (IP, MAC) פעם אחת, ו-awk סופר כמה MAC יש לכל IP.
- ‏שתי התוצאות זהות למה ש-tshark מצא בעצמו (`arp.duplicate-address-detected`). אבל לאחת הסיבה תקלה (ש10), ולשנייה התקפה (ש12). הכלי מוצא — האדם מבין.
- ‏הפקודה מסתכלת רק על תשובות. Gratuitous ARP בתור בקשה (מסגרת 22) לא נכנס, אבל זה לא משנה כאן.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> מצאו את כל תשובות ה-ARP שהלקוח לא ביקש.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y arp -T fields \
  -e frame.number -e arp.opcode -e arp.src.proto_ipv4 -e arp.dst.proto_ipv4 -e eth.src \
  | awk -F'\t' '$5 == "00:0c:29:aa:10:01" { if ($2 == 1) pending[$4] = 1; next }
                $2 == 2 { if (pending[$3]) delete pending[$3]; else print }'
```

</div>

‏ה-awk זוכר כל כתובת שהלקוח שאל עליה (`pending`). כשמגיעה תשובה על כתובת כזו, הוא מוחק אותה מהרשימה. תשובה שאין לה בקשה פתוחה — מודפסת.

| ‏מסגרת | ‏כתובת | MAC | ‏מה זה |
|---|---|---|---|
| 21 | `.20` | Hyper-V | ‏תשובה שנייה לאותה בקשה — כתובת כפולה |
| 23 | `.25` | HP | ‏Gratuitous ARP של המדפסת — תקין |
| 58, 63, 68, 71 | `.1` | Raspberry Pi | ‏ההרעלה |

‏ה-awk לא מבדיל בין שקר לבין Gratuitous ARP תקין (23). את זה מבדילים לפי ההקשר: המדפסת מכריזה על הכתובת של עצמה, ל-broadcast, פעמיים. ה-Pi מכריז על הכתובת של מישהו אחר, ישירות ללקוח, כל 2 שניות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> הלקוח ענה לסריקה של ה-Pi. האם הוא היה חייב?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test6.pcap -Y "frame.number == 37" -T fields -e eth.dst -e arp.src.proto_ipv4 -e arp.dst.proto_ipv4
```

</div>

‏כן. מסגרת 37 היא תשובה רגילה ל-`192.168.1.77`, שביקש את `.10`. מחשב חייב לענות ל-ARP על הכתובת שלו, אחרת אף אחד ברשת לא יכול לדבר איתו. חומת אש על המחשב (iptables/nftables) לא חוסמת ARP, כי ARP הוא לא IP.

‏זה ההבדל מסריקת ping: מחשב יכול להתעלם מ-ping ולהיראות כבוי, אבל לא מ-ARP. לכן בתוך רשת מקומית, `nmap -sn` משתמש ב-ARP ולא ב-ICMP, ומוצא כל מכשיר שדולק. ההגנה היא ברמת הרשת (802.1X, הפרדה ל-VLANs), לא על המחשב.

</details>

</div>
