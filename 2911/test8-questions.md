<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test8.pcap

‏תרגיל באבחון בעיות ICMP עם tshark. כל התשובות נבדקו מול הקובץ `test8.pcap` (tshark 4.6.1), ולכל שאלה יש הפקודה שמוצאת את התשובה.

**על הקובץ:** 101 מסגרות בכ-44 שניות. הלכידה נעשתה על לקוח Linux, ‏`192.168.1.10`. ה-gateway הוא `192.168.1.1`, ויש ברשת נתב שני, `192.168.1.254`, שמוביל לרשת המעבדה `10.20.0.0/16`.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test8.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. סקירה כללית

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> אילו סוגי הודעות ICMP יש בקובץ?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y icmp -T fields -e icmp.type -e icmp.code | sort | uniq -c
```

</div>

| type | code | ‏שם | ‏כמה |
|---|---|---|---|
| 8 | 0 | Echo Request | 31 |
| 0 | 0 | Echo Reply | 21 |
| 3 | 0 | Destination Unreachable — Network | 2 |
| 3 | 1 | Destination Unreachable — Host | 2 |
| 3 | 3 | Destination Unreachable — Port | 5 |
| 3 | 4 | Destination Unreachable — Fragmentation Needed | 1 |
| 3 | 13 | Destination Unreachable — Administratively Prohibited | 1 |
| 5 | 1 | Redirect for Host | 1 |
| 11 | 0 | Time Exceeded — TTL exceeded in transit | 14 |
| 13 | 0 | Timestamp Request | 1 |
| 14 | 0 | Timestamp Reply | 1 |

בפלט חלק מהשורות נראות כמו `3,8   0,0`. הודעת שגיאה של ICMP **מצטטת את החבילה המקורית** שגרמה לה: ה-IP header שלה ועוד לפחות 8 בתים. כשהחבילה המקורית היא ping, ‏tshark מפענח גם את ה-ICMP שבתוך הציטוט, ולכן יש שני ערכים: 3 של השגיאה ו-8 של ה-ping המצוטט. בטבלה כל הודעה נספרה לפי הסוג החיצוני שלה.

‏ICMP הוא לא רק ping. רוב ההודעות כאן הן **הודעות שגיאה** — הדרך של הרשת להגיד ללקוח למה החבילה שלו לא הגיעה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> המסנן <code>icmp.type == 8</code> מחזיר 39 מסגרות, אבל יש רק 31 בקשות ping. למה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "icmp.type == 8" | wc -l
tshark -r test8.pcap -Y "all icmp.type == 8" | wc -l
tshark -r test8.pcap -Y "icmp.type == 8 && !(icmp.type == 3 || icmp.type == 5 || icmp.type == 11)" | wc -l
```

</div>

39, ‏31, ‏31.

8 המסגרות הנוספות הן הודעות שגיאה שמצטטות ping (ש1): 2 Net Unreachable, ‏2 Host Unreachable, ‏2 Time Exceeded של הלולאה, Fragmentation Needed ו-Redirect. בכל אחת מהן יש שני שדות `icmp.type` — של השגיאה ושל ה-ping המצוטט. ‏`==` בודק אם **אחד** מהם שווה 8.

‏`all icmp.type == 8` דורש שכל השדות יהיו 8 (מ-Wireshark 4.0). זו מלכודת נפוצה: כל שדה שמופיע גם בציטוט, כמו `ip.dst`, `ip.ttl` או `udp.dstport`, מחזיר שני ערכים. למשל, `ip.dst == 10.20.0.5` מוצא גם את ה-Redirect במסגרת 63, ש-`ip.dst` החיצוני שלו הוא הלקוח.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> לפי <code>-z icmp,srt</code>, 51.6% מה-ping "אבדו". זה נכון?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -q -z icmp,srt
tshark -r test8.pcap -2 -Y "icmp.resp_not_found" -T fields -e frame.number -e ip.dst -e icmp.seq
```

</div>

‏tshark סופר 31 בקשות, 15 תשובות, ו-16 "אבדו". אבל רק 3 מהן באמת אבדו (ש11). השאר:

| ‏מה | ‏בקשות | ‏למה tshark סופר אותן כאבודות |
|---|---|---|
| ‏קיבלו הודעת שגיאה במקום תשובה | 7 | ‏Unreachable, Time Exceeded, Fragmentation Needed — אין Echo Reply |
| ‏המנהרה (ש14) | 6 | ‏יש תשובות, אבל התוכן שלהן שונה מהבקשה, ו-tshark לא מצמיד אותן |
| ‏אבדו באמת | 3 | ‏seq 3, 6, 7 ל-`9.9.9.9` |

‏ו-15 התשובות? יש 21 Echo Replies, אבל 6 מהן במנהרה, שלא הוצמדו.

‏הלקח: סטטיסטיקה אוטומטית היא נקודת התחלה. "אבדה" אצל tshark אומר רק "אין Echo Reply מתאים". לפני שמסיקים, בודקים מה **כן** חזר.

</details>

---

## 02. Destination Unreachable

<details dir="rtl" align="right">
<summary><b>ש4.</b> ‏ping ל-<code>172.16.5.20</code> ול-<code>198.51.100.99</code> נכשל, בשני המקרים עם Destination Unreachable. מה ההבדל?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "icmp.type == 3 && (icmp.code == 0 || icmp.code == 1)" -T fields \
  -e frame.number -e ip.src -e icmp.code -e ip.dst -e ip.ttl
tshark -r test8.pcap -Y "frame.number >= 7 && frame.number <= 14" -T fields \
  -e frame.number -e frame.time_relative -e _ws.col.Info
```

</div>

| | ‏172.16.5.20 | ‏198.51.100.99 |
|---|---|---|
| code | 0 — **Network** Unreachable | 1 — **Host** Unreachable |
| ‏מי שלח | ‏`203.0.113.1` (נתב של הספק) | ‏`198.51.100.1` (הנתב האחרון לפני היעד) |
| ‏אחרי כמה זמן | 8ms | ‏**3.02 שניות** |

- **Network Unreachable:** לנתב אין בכלל דרך (route) לרשת הזו. ‏`172.16.0.0/12` היא כתובת פרטית (RFC 1918), וספקי אינטרנט לא מנתבים אותה. אם המשתמש ציפה להגיע אליה, חסר לו VPN.
- ‏**Host Unreachable:** הנתב האחרון יודע איפה הרשת — היא מחוברת אליו ישירות. אבל הוא שאל ב-ARP "מי זה `198.51.100.99`?" ואף אחד לא ענה (כמו ב-test6, ש8). ה-3 שניות הן זמן ההמתנה שלו ל-ARP. **המחשב היעד כבוי או לא מחובר** — הרשת עצמה בסדר.

ה-TTL גם עוזר: נתבים מתחילים בדרך כלל ב-255. ‏`203.0.113.1` מגיע עם 253 — התשובה עברה 2 נתבים בדרך חזרה, אז הוא ה-hop השלישי. ‏`198.51.100.1` מגיע עם 251 — ה-hop החמישי. זה מתאים בדיוק ל-traceroute בש7.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> מה קרה להודעות ה-syslog שנשלחו ל-<code>192.168.1.20</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "udp.dstport == 514" -T fields -e frame.number -e icmp.type -e icmp.code -e syslog.msg
tshark -r test8.pcap -Y "frame.number == 16" -T fields -e frame.len -e ip.len
```

</div>

שתי הודעות syslog (מסגרות 15, 17), ועל כל אחת `192.168.1.20` עונה **Port Unreachable** (type 3, code 3). המחשב חי ועונה, אבל אף תוכנה לא מקשיבה לפורט `514/udp`. ‏rsyslog לא מוגדר לקבל הודעות מרשת (`module(load="imudp")`), או שהשירות לא רץ.

‏ההודעות ב-UDP — הלקוח לא מקבל שגיאה, ולוגים פשוט הולכים לאיבוד. רק ICMP מספר את זה. בודקים בשרת: `ss -ulnp | grep 514`.

‏**Linux מצטט הרבה:** `ip.len` הוא 111 בחבילה החיצונית ו-83 בציטוט — כל הודעת ה-syslog המקורית נמצאת בתוך השגיאה. נתבים מצטטים בדרך כלל רק 28 בתים (ש4: מסגרות של 70 בתים), ולכן שם tshark לא יכול להציג את תוכן ההודעה המקורית.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> המשתמש הריץ <code>ssh 203.0.113.80</code> וקיבל <code>No route to host</code>. הנתב בסדר, ה-ping לאינטרנט עובד. מה קרה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "frame.number == 19 || frame.number == 20" -T fields \
  -e frame.number -e ip.src -e icmp.type -e icmp.code -e tcp.dstport -e _ws.col.Info
```

</div>

‏SYN לפורט 22 (מסגרת 19), ובחזרה ICMP מ-`203.0.113.80` עצמו: type 3, code 13 — **Communication Administratively Prohibited**.

‏זו חומת אש. בשרת יש כלל כמו:

<div dir="ltr" align="left">

```bash
iptables -A INPUT -p tcp --dport 22 -j REJECT --reject-with icmp-admin-prohibited
```

</div>

‏Linux ממיר את code 13 לשגיאה `EHOSTUNREACH`, וזה מה ש-ssh מציג: "No route to host". ההודעה מטעה — יש route, והמחשב חי. מי שבודק רק `ip route` יחפש במקום הלא נכון.

| ‏מה רואים | ‏מה זה אומר |
|---|---|
| RST | ‏אף תוכנה לא מקשיבה לפורט (או `REJECT --reject-with tcp-reset`) |
| ICMP Port Unreachable | ‏בדרך כלל `REJECT` עם ברירת המחדל |
| ICMP Admin Prohibited | `REJECT --reject-with icmp-admin-prohibited` |
| ‏כלום — SYN חוזר שוב ושוב | ‏`DROP` — חומת אש שלא עונה בכלל (timeout) |

</details>

---

## ‏03. TTL ו-traceroute

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> קראו את ה-traceroute במסגרות 21–53. איזה מסלול עוברות החבילות ל-<code>8.8.8.8</code>?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "udp.dstport >= 33434 && udp.dstport <= 33451 && !icmp" -T fields \
  -e frame.number -e ip.ttl -e udp.dstport
tshark -r test8.pcap -Y "icmp && udp.dstport >= 33434" -T fields -E occurrence=f \
  -e frame.number -e ip.src -e icmp.type -e ip.ttl
```

</div>

Linux `traceroute` שולח חבילות UDP לפורטים גבוהים (מ-33434 ומעלה, אחד לכל ניסיון), עם TTL ‏1, ‏2, ‏3, ... — שלוש חבילות לכל TTL. כל נתב מוריד 1 מה-TTL. נתב שמקבל חבילה עם TTL ‏1 זורק אותה, ושולח ללקוח **Time Exceeded** (type 11) — וכך מגלה את עצמו.

| hop | ‏נתב | ‏מה ענה |
|---|---|---|
| 1 | `192.168.1.1` | Time Exceeded |
| 2 | `100.64.0.1` | Time Exceeded |
| 3 | `203.0.113.1` | Time Exceeded |
| 4 | — | ‏**שום דבר** (`* * *`) |
| 5 | `198.51.100.1` | Time Exceeded |
| 6 | `8.8.8.8` | ‏**Port Unreachable** — היעד |

- ‏`100.64.0.1` הוא מ-`100.64.0.0/10`, טווח **CGNAT** (RFC 6598). הספק עושה NAT נוסף, ולמשתמש אין כתובת ציבורית משלו.
- ב-hop 6, ‏`8.8.8.8` לא מוריד את ה-TTL לאפס — החבילה הגיעה אליו. אבל אף תוכנה לא מקשיבה לפורט 33449, אז הוא שולח Port Unreachable. זה הסימן ל-traceroute שהגיע ליעד.
- כל 18 החבילות נשלחות כמעט יחד (בתוך 5ms). ‏traceroute של Linux שולח במקביל, ולא מחכה לתשובה לפני הניסיון הבא.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> hop 4 לא ענה. האם יש שם תקלה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "udp.dstport >= 33443 && udp.dstport <= 33445" -T fields \
  -e frame.number -e ip.ttl -e icmp.type
```

</div>

שלוש חבילות עם TTL ‏4 (פורטים 33443–33445, מסגרות 33–35), ואף תשובה. אבל hops 5 ו-6 עונים, כלומר החבילות **עברו** דרך hop 4. הנתב עובד ומעביר תעבורה — הוא פשוט לא שולח Time Exceeded.

זה נפוץ מאוד: נתבים של ספקים מגבילים או חוסמים הודעות ICMP שהם עצמם שולחים (ICMP rate limiting, ‏`no ip unreachables`), כדי להגן על המעבד שלהם. `* * *` באמצע ה-traceroute, כשהמשך המסלול עונה, הוא **לא** בעיה.

‏בעיה אמיתית נראית אחרת: `* * *` מ-hop מסוים **ועד הסוף**. שם המסלול באמת נשבר.

</details>

<details dir="rtl" align="right">
<summary><b>ש9.</b> ‏ping ל-<code>203.0.113.200</code> קיבל Time Exceeded. למה זה מוזר?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "frame.number >= 54 && frame.number <= 57" -T fields -E occurrence=a \
  -e frame.number -e frame.time_delta_displayed -e ip.src -e ip.ttl -e _ws.col.Info
```

</div>

ה-ping יצא עם TTL ‏**64** (מסגרות 54, 56). כדי ש-TTL ייגמר, החבילה עברה 64 נתבים. המסלול ל-`8.8.8.8` הוא 6 hops, ובאינטרנט כמעט שום יעד לא רחוק מ-30.

‏החבילה הסתובבה ב-**לולאת ניתוב** (routing loop): `203.0.113.2` שולח את `203.0.113.200` לנתב אחר, והנתב האחר מחזיר אליו. כל סיבוב מוריד 2 מה-TTL, עד שהוא נגמר. התשובה הגיעה אחרי 93ms — הרבה יותר מ-14ms של ping רגיל, כי החבילה עשתה 64 hops.

‏`traceroute 203.0.113.200` יראה את אותם שני נתבים מתחלפים: `.2`, `.3`, `.2`, `.3` ... עד hop 30. זה בדרך כלל route סטטי שגוי, או שני נתבים שכל אחד מהם חושב שהשני הוא הדרך. זו בעיה של הספק, לא של המשתמש.

</details>

---

## ‏04. MTU ו-Redirect

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> מה מראות מסגרות 58–61 על ה-MTU בדרך?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "frame.number >= 58 && frame.number <= 61" -T fields -E occurrence=f \
  -e frame.number -e ip.len -e ip.flags.df -e icmp.type -e icmp.code -e icmp.mtu
```

</div>

| מסגרת | מה | ‏`ip.len` | DF |
|---|---|---|---|
| 58 | `ping -M do -s 1472 1.1.1.1` | 1500 | 1 |
| 59 | `192.168.1.1`: **Fragmentation Needed**, ‏MTU **1492** | | |
| 60 | `ping -M do -s 1464 1.1.1.1` | 1492 | 1 |
| 61 | Echo Reply | 1492 | |

- ‏`-M do` מדליק את הדגל **DF** (Don't Fragment): אסור לפצל את החבילה בדרך.
- ‏1472 בתים של נתונים + 8 של ICMP + 20 של IP = 1500. הנתב לא יכול להעביר את זה, ואסור לו לפצל, אז הוא זורק ומודיע מה ה-MTU שלו: 1492.
- ‏1492 = 1500 - 8 — הכותרת של **PPPoE**, פרוטוקול שספקי DSL וסיבים משתמשים בו.

‏על המנגנון הזה, **Path MTU Discovery**, מתבססים TCP וכל החיבורים. אם חומת אש בדרך חוסמת את כל ה-ICMP, הודעת Fragmentation Needed לא מגיעה. אז חיבורים קטנים עובדים, וחבילות גדולות נעלמות: SSH מתחבר ונתקע, אתר נטען חצי. זה נקרא **PMTU black hole**.

‏לכן "לחסום את כל ה-ICMP" זו טעות. לפחות type 3 code 4 חייב לעבור. פתרונות נפוצים: `ip link set eth0 mtu 1492`, או `iptables ... -j TCPMSS --clamp-mss-to-pmtu` בנתב.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> מה קרה ב-ping ל-<code>10.20.0.5</code> (מסגרות 62–68)?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "frame.number >= 62 && frame.number <= 68" -T fields -E occurrence=f \
  -e frame.number -e eth.src -e eth.dst -e icmp.type -e icmp.redir_gw -e _ws.col.Info
```

</div>

| ‏מסגרת | ‏MAC יעד | ‏מה |
|---|---|---|
| 62 | `50:c7:bf:12:34:56` (`192.168.1.1`) | ping, seq 1 |
| 63 | | ‏`192.168.1.1`: **Redirect** — "ל-`10.20.0.5` לך דרך `192.168.1.254`" |
| 64 | | ‏תשובה, מגיעה מה-MAC של `.254` |
| 65, 67 | `00:1b:21:3a:4f:01` (`192.168.1.254`) | ‏seq 2, 3 — ישר ל-`.254` |

‏ה-gateway הראשי יודע ש-`10.20.0.0/16` נמצא מאחורי `192.168.1.254`, שגם הוא ברשת המקומית. הוא העביר את החבילה הראשונה ל-`.254`, ואמר ללקוח שבפעם הבאה ישלח ישר. מה-ping השני, ה-MAC של היעד השתנה.

‏זה עובד, אבל זה סימן שהניתוב של הלקוח לא שלם. הפתרון הנכון: route ללקוחות, דרך DHCP (אופציה 121) או ידנית: `ip route add 10.20.0.0/16 via 192.168.1.254`.

‏**אבטחה:** Redirect מזויף יכול להפנות תעבורה לתוקף, כמו ARP spoofing. לכן בשרתים מכבים: `sysctl net.ipv4.conf.all.accept_redirects=0`. בלינוקס רואים redirects שהתקבלו ב-`ip route show cache`.

</details>

---

## ‏05. איבוד חבילות ואבטחה

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> כמה ping ל-<code>9.9.9.9</code> אבדו, ומה עוד אפשר לומר על הקו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -2 -Y "ip.dst == 9.9.9.9 && icmp.resp_not_found" -T fields -e frame.number -e icmp.seq
tshark -r test8.pcap -Y "ip.src == 9.9.9.9" -T fields -e icmp.seq -e icmp.resptime
```

</div>

3 מתוך 10 (30%): seq 3, 6, 7. ‏`icmp.resp_not_found` צריך `-2`, כמו ב-DNS ו-HTTP.

| seq | ‏זמן (ms) |
|---|---|
| 1 | 18.2 |
| 2 | 21.5 |
| 3 | — |
| 4 | **94.7** |
| 5 | 19.8 |
| 6, 7 | — |
| 8 | **62.3** |
| 9 | 18.9 |
| 10 | 20.1 |

‏איבוד, ומיד אחריו זמן גבוה (4 אחרי 3, ו-8 אחרי 6–7). זה הדפוס של **עומס (congestion)**: תור בנתב בדרך מתמלא, חבילות נזרקות, ואלה שעוברות מחכות בתור. הסיבה יכולה להיות קו עמוס (מישהו מוריד קובץ גדול), או Wi-Fi חלש.

‏`mtr 9.9.9.9` מראה את האיבוד לפי hop ומגלה איפה הוא מתחיל. ההערה מש8 תקפה גם כאן: איבוד ב-hop אמצעי שלא ממשיך ל-hops הבאים הוא rate limiting של ICMP, לא איבוד אמיתי.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> מה עשה <code>192.168.1.77</code> במסגרות 86–89, ומה הלקוח גילה לו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "ip.addr == 192.168.1.77" -T fields -e frame.number -e ip.src -e ip.ttl -e _ws.col.Info
tshark -r test8.pcap -Y "icmp.type == 14" -V | grep -i timestamp
```

</div>

‏שתי בדיקות, בהפרש של 10ms:

1. ‏Echo Request **בלי שום נתונים** (מסגרת 86, 60 בתים עם ריפוד). ping של Linux שולח 56 בתים, ושל Windows 32. ICMP ריק הוא חתימה של **nmap** (`-PE`).
2. **Timestamp Request** (type 13, מסגרת 88). כמעט אף תוכנה רגילה לא שולחת את זה. ‏nmap שולח אותו (`-PP`) כי חומות אש רבות חוסמות ping אבל שוכחות את timestamp.

ה-TTL מסגיר עוד משהו: 49 ו-46, מ-`.77` שנמצא ברשת המקומית — הוא היה צריך להגיע עם 64. ‏nmap שם TTL אקראי בחבילות שהוא בונה בעצמו.

‏הלקוח ענה לשתיהן. ב-Timestamp Reply (מסגרת 89) הוא מסר את **השעה המדויקת שלו**: 13:00:41.010 UTC. זה מאפשר לחשב את סטיית השעון, ולפעמים לזהות מכשירים, ולכן מומלץ לחסום:

<div dir="ltr" align="left">

```bash
iptables -A INPUT -p icmp --icmp-type timestamp-request -j DROP
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש14.</b> מה מוזר בתעבורה ל-<code>198.51.100.66</code> (מסגרות 90–101)?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "ip.addr == 198.51.100.66" -T fields -e frame.number -e frame.len -e icmp.type -e icmp.seq
tshark -r test8.pcap -Y "frame.number == 90" -T fields -e data.data \
  | tr -d '\r\n' | xxd -r -p | tail -c +7 | base64 -d | head -3
```

</div>

‏ארבעה דברים לא מתאימים ל-ping רגיל:

1. ‏**גודל:** הבקשות 1,048 בתים, התשובות 110. ב-ping, השרת מחזיר בדיוק את מה שקיבל, אז בקשה ותשובה תמיד באותו גודל.
2. ‏**תוכן:** הבקשות מתחילות ב-`PTNL` ואחריו base64. התשובות מתחילות ב-`PTNL` ואחריו `ACK`. ה-ping של Linux שולח timestamp ובתים עוקבים (`0x10`, `0x11`, ...).
3. ‏**קצב:** אחת כל 120ms, ולא אחת לשנייה.
4. ‏**tshark לא מצמיד:** כל 6 הבקשות מסומנות "no response seen" (ש3), כי התוכן של התשובה שונה.

‏הפקודה השנייה מפענחת את ה-base64 מהבקשה הראשונה:

<div dir="ltr" align="left">

```text
user=0000;card=4580065957943786;exp=01/29
user=0001;card=4580058600132092;exp=02/29
user=0002;card=4580036484166240;exp=03/29
```

</div>

‏זו **מנהרת ICMP** (ICMP tunnel): כלים כמו `ptunnel` או `icmpsh` מעבירים נתונים בתוך ה-payload של ping. כאן הם מוציאים מהרשת קובץ של כרטיסי אשראי (**exfiltration**). זה עובד, כי חומות אש רבות מאפשרות ping לכל מקום ולא מסתכלות על התוכן.

‏(הנתונים בקובץ מומצאים.)

</details>

---

## ‏06. תשובות לשאלות התרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> כתבו פקודה שמציגה לכל הודעת שגיאת ICMP: מי שלח, מה הסוג, ולאיזו כתובת נשלחה החבילה המקורית.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "icmp.type == 3 || icmp.type == 5 || icmp.type == 11" -T fields \
  -e frame.number -e ip.src -e icmp.type -e icmp.code -e ip.dst \
  | awk -F'\t' '{split($2,s,","); split($3,t,","); split($4,c,","); split($5,d,",");
                 print $1, s[1], t[1] "/" c[1], "->", d[2]}'
```

</div>

‏`ip.src` ו-`ip.dst` מחזירים שני ערכים מופרדים בפסיק: החבילה החיצונית (השגיאה) והמצוטטת (המקורית). ה-awk מפרק אותם: `s[1]` הוא מי ששלח את השגיאה, ו-`d[2]` הוא היעד של החבילה המקורית.

<div dir="ltr" align="left">

```text
8 203.0.113.1 3/0 -> 172.16.5.20
13 198.51.100.1 3/1 -> 198.51.100.99
16 192.168.1.20 3/3 -> 192.168.1.20
20 203.0.113.80 3/13 -> 203.0.113.80
25 192.168.1.1 11/0 -> 8.8.8.8
59 192.168.1.1 3/4 -> 1.1.1.1
63 192.168.1.1 5/1 -> 10.20.0.5
```

</div>

‏(חלק מהשורות. יש 26 הודעות: 25 שגיאות ועוד ה-Redirect.)

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> מצאו את כל ה-Echo Replies שהגודל שלהם שונה מגודל הבקשה.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "all icmp.type == 8 || all icmp.type == 0" -T fields \
  -e icmp.type -e icmp.ident -e icmp.seq -e ip.len \
  | awk '$1 == 8 {req[$2" "$3] = $4} $1 == 0 && ($2" "$3) in req && req[$2" "$3] != $4 {print $2, $3, req[$2" "$3], "->", $4}'
```

</div>

<div dir="ltr" align="left">

```text
3815 1 1034 -> 96
3815 2 1034 -> 96
...
3815 6 1034 -> 96
```

</div>

רק המנהרה: ident ‏3815, שהוא `0x0ee7` — ‏`-T fields` מדפיס את `icmp.ident` בעשרוני. ה-awk שומר את הגודל של כל בקשה לפי ident ו-seq, ומשווה לתשובה.

‏`all` חשוב כאן: בלי זה, הודעות שגיאה שמצטטות ping נכנסות לחישוב (ש2). ב-ping תקין התשובה תמיד באותו גודל — גם ב-ping של 1464 בתים (ש10).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> לאיזה hop של ה-traceroute הכי לוקח זמן לענות?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test8.pcap -Y "udp.dstport >= 33434 && udp.dstport <= 33451" -T fields -E occurrence=l \
  -e frame.number -e frame.time_relative -e udp.dstport -e icmp.type \
  | awk -F'\t' '$4 == "" {sent[$3] = $2; next} {printf "%s %.1f ms\n", $3, ($2 - sent[$3]) * 1000}'
```

</div>

חבילת UDP בלי `icmp.type` היא probe שנשלח. הודעת ICMP מצטטת את אותו פורט, אז ה-awk מחשב את ההפרש לפי מספר הפורט. ‏`occurrence=l` לוקח את הערך האחרון, כלומר את ה-UDP המצוטט.

| hop | ‏פורטים | ‏זמן |
|---|---|---|
| 1 | 33434–33436 | 1.2–1.6 ms |
| 2 | 33437–33439 | 6.8–7.2 ms |
| 3 | 33440–33442 | 8.1–8.5 ms |
| 5 | 33446–33448 | 13.2–13.6 ms |
| 6 | 33449–33451 | 14.9–15.3 ms |

‏הקפיצה הגדולה היא בין hop 1 ל-2: מהנתב בבית אל הספק (`100.64.0.1`), כ-6ms. זה הקו של הספק (DSL/סיבים), בדרך כלל החלק האיטי במסלול. מכאן הזמן עולה לאט, וזה תקין.

</details>

</div>
