<div dir="rtl" align="right">

# ‏שאלות ותשובות על הקובץ test7.pcap

‏תרגיל באבחון בעיות DHCP עם tshark. כל התשובות נבדקו מול הקובץ `test7.pcap` (tshark 4.6.1), ולכל שאלה יש הפקודה שמוצאת את התשובה.

‏**על הקובץ:** 99 מסגרות בכ-45 שניות, ברשת `192.168.1.0/24`. הלכידה נעשתה על פורט mirror (SPAN) של המתג, כך שרואים את התעבורה של כל המכשירים ולא רק של מחשב אחד. שרת ה-DHCP הוא הנתב `192.168.1.1`, והמאגר (pool) שלו קטן: `192.168.1.100` עד `192.168.1.119` — 20 כתובות.

‏ב-PowerShell משתמשים ב-tshark כך:

<div dir="ltr" align="left">

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r test7.pcap
```

</div>

‏בפקודות שבהמשך כתוב רק `tshark`, לקיצור.

---

## ‏01. סקירה כללית

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> אילו הודעות DHCP יש בקובץ? מה כבר אפשר להבין מהספירה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -q -z dhcp,stat
```

</div>

| ‏הודעה | ‏כמה | ‏מי שולח |
|---|---|---|
| Discover | 24 | ‏לקוח: "יש פה שרת DHCP?" |
| Offer | 21 | ‏שרת: "קח את הכתובת הזו" |
| Request | 23 | ‏לקוח: "אני לוקח את ההצעה הזו" (או מחדש) |
| ACK | 22 | ‏שרת: "אושר, הכתובת שלך" |
| NAK | 1 | ‏שרת: "לא, אי אפשר" |
| Decline | 1 | ‏לקוח: "הכתובת תפוסה" |
| Release | 1 | ‏לקוח: "אני מחזיר את הכתובת" |

התהליך הרגיל נקרא **DORA**: ‏Discover, ‏Offer, ‏Request, ‏ACK.

‏כבר מהספירה רואים בעיה: 24 Discovers ורק 21 Offers. שלושה לקוחות (או לקוח אחד, שלוש פעמים) לא קיבלו הצעה (ש9). ו-ACK + NAK = 23, כמו מספר ה-Requests — כל בקשה קיבלה תשובה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> כמה שרתי DHCP יש ברשת?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.option.dhcp == 2" -T fields \
  -e dhcp.option.dhcp_server_id -e eth.src -e eth.src.oui_resolved | sort | uniq -c
```

</div>

| Offers | Server Identifier | MAC | ‏יצרן |
|---|---|---|---|
| 20 | `192.168.1.1` | `50:c7:bf:12:34:56` | TP-Link |
| 1 | `192.168.1.250` | `b8:27:eb:4c:7e:21` | Raspberry Pi |

‏**שניים** — וברשת ביתית צריך להיות אחד. האופציה 54 (Server Identifier) אומרת מי שלח את ההצעה. שרת שלא אמור להיות שם נקרא **rogue DHCP server** (ש11).

‏זה כמעט תמיד הדבר הראשון שבודקים כשלקוחות מקבלים כתובת, gateway או DNS מוזרים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> אילו לקוחות ביקשו כתובת, ומה אפשר לדעת עליהם מהבקשה בלבד?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.option.hostname" -T fields -E occurrence=f \
  -e dhcp.hw.mac_addr -e dhcp.option.hostname -e dhcp.option.vendor_class_id -e ip.ttl -e dhcp.flags.bc | sort -u
```

</div>

| MAC | hostname (12) | vendor class (60) | TTL | broadcast flag |
|---|---|---|---|---|
| `00:0c:29:aa:10:01` | `ubuntu-laptop` | — | 64 | 0 |
| `00:11:32:8a:4c:19` | `synology-nas` | — | 64 | 0 |
| `f8:bc:12:61:3e:d2` | `dell-latitude` | — | 64 | 0 |
| `8c:16:45:2b:9a:04` | `DESKTOP-7Q2KD4M` | `MSFT 5.0` | 128 | 1 |
| `70:1a:b8:c0:55:e3` | `LAPTOP-HR02` | `MSFT 5.0` | 128 | 1 |
| `3c:7c:3f:19:d4:88` | `fedora-ws` | — | 64 | 0 |

‏שלושה סימנים למערכת ההפעלה:

- **Vendor Class** ‏`MSFT 5.0` — כך כל Windows מזדהה ב-DHCP.
- ‏**TTL** — Windows מתחיל ב-128, לינוקס ב-64.
- ‏**Broadcast flag** — Windows מבקש מהשרת לענות ב-broadcast. לינוקס יכול לקבל unicast עוד לפני שיש לו כתובת.

‏גם רשימת האופציות שהלקוח מבקש (אופציה 55, Parameter Request List) שונה בין מערכות, וכלים כמו Fingerbank מזהים לפיה את סוג המכשיר.

‏`-E occurrence=f` נחוץ, כי `dhcp.hw.mac_addr` מופיע פעמיים בכל הודעה: ב-chaddr וגם באופציה 61 (Client Identifier).

‏16 ה-Discovers של ש10 לא ברשימה — אין להם hostname בכלל.

</details>

---

## ‏02. התהליך התקין

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> עקבו אחרי DORA של <code>ubuntu-laptop</code> (מסגרות 1–4). למה ה-Request נשלח ב-broadcast, אם הלקוח כבר יודע מי השרת?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.id == 0x3903f326" -T fields -e frame.number -e frame.time_relative \
  -e ip.src -e ip.dst -e eth.dst -e dhcp.option.dhcp -e dhcp.ip.your -e dhcp.option.requested_ip_address
```

</div>

| ‏מסגרת | ‏הודעה | ‏מ- | ‏אל | ‏מה בפנים |
|---|---|---|---|---|
| 1 | Discover | `0.0.0.0` | `255.255.255.255` | — |
| 2 | Offer | `192.168.1.1` | `192.168.1.100` | yiaddr `.100` |
| 3 | Request | `0.0.0.0` | `255.255.255.255` | ‏אופציה 50 = `.100`, אופציה 54 = `.1` |
| 4 | ACK | `192.168.1.1` | `192.168.1.100` | yiaddr `.100` |

כל ההודעות מאותו תהליך נושאות אותו **Transaction ID** (`dhcp.id`, ‏`0x3903f326`). זו הדרך לחבר ביניהן.

‏ה-Request ב-broadcast כי ייתכן שכמה שרתים שלחו הצעות. כולם צריכים לשמוע את ה-Request: השרת שנבחר (לפי אופציה 54) מאשר, והשאר משחררים את הכתובת שהם שמרו להצעה. לקוח גם לא יכול לשלוח unicast בלי כתובת IP.

‏ה-Offer וה-ACK נשלחו ישירות ל-`.100` ול-MAC של המחשב, כי ה-broadcast flag שלו כבוי (ש3). אצל Windows (מסגרות 14, 16) אותן הודעות יוצאות ל-`255.255.255.255`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> לכמה זמן ניתנה הכתובת, ומתי הלקוח ינסה לחדש אותה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "frame.number == 4" -T fields \
  -e dhcp.option.ip_address_lease_time -e dhcp.option.renewal_time_value -e dhcp.option.rebinding_time_value \
  -e dhcp.option.subnet_mask -e dhcp.option.router -e dhcp.option.domain_name_server -e dhcp.option.domain_name
```

</div>

| ‏אופציה | ‏ערך | ‏משמעות |
|---|---|---|
| 51 — Lease Time | 86400 | ‏יממה |
| 58 — T1 (Renewal) | 43200 | ‏אחרי 12 שעות: חידוש ב-unicast מול אותו שרת |
| 59 — T2 (Rebinding) | 75600 | ‏אחרי 21 שעות: אם השרת לא ענה, broadcast לכל שרת |
| 1 — Subnet Mask | `255.255.255.0` | |
| 3 — Router | `192.168.1.1` | ‏ה-default gateway |
| 6 — DNS | `192.168.1.1` | |
| 15 — Domain | `home.lan` | ‏נכנס ל-search domain |

‏T1 הוא חצי מה-lease ו-T2 הוא 7/8 — ברירות המחדל של RFC 2131. אם שום שרת לא עונה עד סוף ה-lease, הלקוח מאבד את הכתובת.

‏בלינוקס רואים את ה-lease עם `nmcli -f DHCP4 device show eth0`, או בקובץ ה-lease (`/var/lib/dhcp/dhclient.leases` אצל dhclient).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> מה ההבדל בין ה-Request של ה-NAS (מסגרת 5) לבין ה-Request במסגרת 3?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "frame.number == 3 || frame.number == 5" -T fields -e frame.number \
  -e ip.src -e ip.dst -e eth.dst -e dhcp.ip.client -e dhcp.option.requested_ip_address -e dhcp.option.dhcp_server_id
```

</div>

| | ‏מסגרת 3 (lease חדש) | ‏מסגרת 5 (חידוש) |
|---|---|---|
| ‏IP מקור | `0.0.0.0` | `192.168.1.50` |
| ‏IP יעד | `255.255.255.255` | `192.168.1.1` |
| ‏`ciaddr` | `0.0.0.0` | `192.168.1.50` |
| ‏אופציה 50 (Requested IP) | `.100` | — |
| ‏אופציה 54 (Server ID) | `.1` | — |

‏ה-NAS כבר מחזיק בכתובת `.50`, ונמצא במצב **RENEWING** (אחרי T1). הוא משתמש בכתובת שלו ופונה ישירות לשרת. הכתובת שלו ב-`ciaddr` ולא באופציה 50. אין Discover ואין Offer — רק Request ו-ACK.

‏`.50` לא נמצאת במאגר (`.100`–`.119`). זו **הזמנה** (reservation): השרת נותן ל-MAC של ה-NAS תמיד את אותה כתובת. זה הפתרון הנכון לשרתים ולמדפסות (וההפך ממה שקרה בש8).

</details>

---

## ‏03. תקלות

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> למה <code>dell-latitude</code> קיבל NAK במסגרת 8?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y 'dhcp.hw.mac_addr == f8:bc:12:61:3e:d2' -T fields -e frame.number \
  -e dhcp.option.dhcp -e dhcp.option.requested_ip_address -e dhcp.option.dhcp_server_id \
  -e dhcp.ip.your -e dhcp.option.message
```

</div>

1. ‏מסגרת 7: Request ל-`10.20.30.45`, בלי Server Identifier ובלי Discover לפני. זה מצב **INIT-REBOOT**: הלקוח זוכר lease קודם שעוד לא פג, ומנסה לחזור אליו מיד.
2. ‏מסגרת 8: NAK, עם ההודעה (אופציה 56) "wrong network". השרת יודע ש-`10.20.30.45` לא שייכת לרשת `192.168.1.0/24`.
3. ‏מסגרות 9–12: DORA רגיל, הלקוח מקבל `.101`.

‏המסנן הוא לפי `dhcp.hw.mac_addr` (השדה chaddr בתוך DHCP), ולא לפי `eth.addr`. ה-NAK נשלח ב-broadcast מה-MAC של השרת, ולכן ה-MAC של הלקוח לא מופיע ב-header של Ethernet. מסנן `eth.addr` היה מפספס אותו.

‏`10.20.30.45` היא כתובת מהמשרד — המחשב עבר רשת. NAK כאן הוא **תקין** — זו הדרך של השרת להגיד "התחל מחדש". הכל לקח 16ms.

‏NAK הופך לבעיה כשאין סיבה ברורה: למשל, שני שרתי DHCP עם מאגרים שונים באותה רשת, שכל אחד שולח NAK להחלטות של השני. אז הלקוחות מתנתקים כל פעם שהם מחדשים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> מחשב ה-Windows קיבל ACK על <code>.102</code>, ומיד שלח Decline. למה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "frame.number >= 13 && frame.number <= 23" -T fields \
  -e frame.number -e frame.time_relative -e eth.src.oui_resolved -e _ws.col.Info
```

</div>

| ‏מסגרות | ‏מה |
|---|---|
| 13–16 | DORA: `.102` |
| 17 | ‏ARP Probe מ-`0.0.0.0`: "מי זה `.102`?" |
| 18 | ‏המדפסת (HP) עונה: "`.102` אצלי" |
| 19 | ‏**DHCPDECLINE** עם אופציה 50 = `.102` |
| 20–23 | ‏DORA חדש (Transaction ID חדש): `.103` |

‏לפני שהוא משתמש בכתובת, Windows בודק שאף אחד לא משתמש בה (Address Conflict Detection, כמו ב-test6). המדפסת מוגדרת עם `.102` **קבוע**, בתוך המאגר של ה-DHCP. השרת לא יודע עליה, ונתן את הכתובת למישהו אחר.

‏השרת מסמן את `.102` כ-"abandoned", ולא יחלק אותה שוב לזמן מה. אם יש הרבה כתובות קבועות בתוך המאגר, הוא מתרוקן מכתובות abandoned.

‏**התיקון:** כתובות קבועות מחוץ למאגר (למשל `.2`–`.99`), או הזמנה ב-DHCP למדפסת, כמו ל-NAS (ש6).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> <code>LAPTOP-HR02</code> שלח שלושה Discovers. מה קרה לו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y 'eth.src == 70:1a:b8:c0:55:e3' -T fields \
  -e frame.number -e frame.time_relative -e dhcp.id -e dhcp.secs -e _ws.col.Info
```

</div>

| ‏מסגרת | ‏זמן | `secs` | |
|---|---|---|---|
| 88 | 22 | 0 | Discover |
| 89 | 26 | 4 | Discover |
| 90 | 34 | 12 | Discover |
| 91–93 | 35.1–35.5 | | ‏ARP Probe ל-`169.254.37.112` |
| 94 | 36.1 | | ‏ARP Announcement ל-`169.254.37.112` |

- ‏כל ה-Discovers עם אותו Transaction ID (`0x0d9e44a1`), כלומר אותו ניסיון שחוזר. המרווח מכפיל את עצמו (4, ואז 8 שניות) — **exponential backoff**.
- ‏השדה `secs` אומר כמה שניות עברו מתחילת הניסיון.
- ‏אף Offer לא הגיע. אחרי 12 שניות, Windows ויתר ובחר לעצמו כתובת **APIPA** (Automatic Private IP Addressing) מ-`169.254.0.0/16`, ובדק אותה ב-ARP.

‏עם APIPA המחשב יכול לדבר רק עם מחשבים אחרים ב-`169.254.x.x` — אין gateway ואין DNS. המשתמש רואה "No Internet". כתובת `169.254.x.x` היא תמיד הסימן: **DHCP לא ענה**.

‏למה השרת לא ענה? השרת עבד מצוין ב-15 השניות הקודמות. התשובה בש10.

</details>

---

## ‏04. אבטחה

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> מה קרה במסגרות 24–87?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.option.dhcp == 1 && !dhcp.option.hostname" -T fields -E occurrence=f \
  -e frame.number -e frame.time_relative -e dhcp.hw.mac_addr -e eth.src.lg
tshark -r test7.pcap -Y "dhcp.option.dhcp == 5 && frame.number >= 24 && frame.number <= 87" -T fields -e dhcp.ip.your
tshark -r test7.pcap -Y "frame.number == 24" -V | grep -A6 "Option: (53)"
```

</div>

‏**DHCP starvation** (הרעבת DHCP). ב-0.75 שניות (15.000 עד 15.750), 16 "מחשבים" חדשים עשו DORA מלא, אחד כל 50ms. הם קיבלו את `.104` עד `.119` — כל מה שנשאר במאגר.

‏הסימנים שזה לא 16 מחשבים אמיתיים:

1. ‏**קצב** — 16 מכשירים חדשים בפחות משנייה, ברשת ביתית.
2. ‏**אין hostname, אין Client ID, אין Parameter Request List** — רק אופציה 53. כל מערכת הפעלה אמיתית שולחת לפחות רשימת אופציות.
3. ‏**כל ה-MAC הם locally administered** (`eth.src.lg` = True): הביט השני של הבית הראשון דולק (`02:`, `1e:`, `52:` …). כתובות כאלה נוצרו בתוכנה, ולא נצרבו בכרטיס במפעל.

‏כלים כמו `yersinia` ו-`dhcpstarv` עושים את זה. המטרה בדרך כלל היא לא רק לשבש: כשהשרת האמיתי לא יכול לענות, שרת מזויף יכול (ש11).

‏7 שניות אחר כך, `LAPTOP-HR02` לא קיבל כלום (ש9). המאגר ריק עד שה-leases האלה יפוגו — 24 שעות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> מה קיבל <code>fedora-ws</code> (מסגרות 95–98), ומה הבעיה בזה?</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.id == 0x6c3f9e12" -T fields -e frame.number -e frame.time_delta \
  -e eth.src.oui_resolved -e dhcp.option.dhcp_server_id -e dhcp.ip.your -e dhcp.option.router \
  -e dhcp.option.domain_name_server -e dhcp.option.ip_address_lease_time
```

</div>

| | ‏ACK רגיל (מסגרת 4) | ‏ACK ל-fedora (מסגרת 98) |
|---|---|---|
| ‏שרת | `192.168.1.1` (TP-Link) | `192.168.1.250` (Raspberry Pi) |
| ‏כתובת | ‏`.100` (מהמאגר) | ‏`.200` (מחוץ למאגר) |
| Router | `192.168.1.1` | **`192.168.1.250`** |
| DNS | `192.168.1.1` | **`192.168.1.250`** |
| Lease | ‏86400 (יום) | ‏300 (5 דקות) |

‏זה **rogue DHCP server**. ה-Pi נתן ל-fedora את עצמו כ-gateway וכ-DNS:

- ‏כל התעבורה של fedora לאינטרנט עוברת דרכו — **Man-in-the-Middle**, בלי שום ARP spoofing.
- ‏הוא עונה לשאילתות DNS, אז הוא יכול להפנות כל שם לכל כתובת (למשל דף התחברות מזויף).
- ‏lease קצר — כדי שהלקוח יחזור אליו לעתים קרובות, וכדי שאם ה-Pi ייעלם, הכל יחזור מהר לנורמלי ויקשה לחקור.

‏השרת האמיתי לא ענה כלל, כי המאגר שלו ריק (ש10). ה-Offer של ה-Pi הגיע אחרי 0.9ms, אבל גם אילו השרת האמיתי היה עונה, הלקוח בדרך כלל לוקח את ה-Offer הראשון שהגיע.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> איך מגינים, ואיך מזהים rogue DHCP מצד הלקוח?</summary>

‏**ברשת:**

| ‏הגנה | ‏נגד |
|---|---|
| ‏**DHCP Snooping** במתג | ‏מגדירים רק את הפורט של השרת האמיתי כ-trusted. Offer/ACK מכל פורט אחר נזרק. זו ההגנה העיקרית נגד rogue DHCP |
| ‏**Port Security** / הגבלת MACs לפורט | ‏starvation: כל ה-MACs האקראיים יוצאים מאותו פורט |
| **DHCP Snooping rate limit** | ‏starvation: מגביל כמה הודעות DHCP בשנייה מכל פורט |
| **802.1X** | ‏שני הדברים: מכשיר לא מאושר לא מתחבר לרשת בכלל |

‏DHCP Snooping גם בונה את הטבלה ש-Dynamic ARP Inspection משתמש בה (test6, ש14).

‏**מצד הלקוח בלינוקס:**

<div dir="ltr" align="left">

```bash
ip route show default          # האם ה-gateway הוא מה שצריך?
resolvectl status              # מי שרת ה-DNS?
nmcli -f DHCP4 device show eth0  # dhcp_server_identifier
sudo nmap --script broadcast-dhcp-discover   # שולח Discover ומראה כל שרת שעונה
```

</div>

</details>

---

## ‏05. תשובות לשאלות התרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> בנו טבלה של כל הכתובות שחולקו: MAC, hostname, כתובת, ומי השרת.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.option.dhcp == 5" -T fields -E occurrence=f \
  -e frame.number -e dhcp.hw.mac_addr -e dhcp.ip.your -e dhcp.option.dhcp_server_id
```

</div>

‏יש 22 ACKs. בלי ה-starvation:

| ‏מסגרת | MAC | ‏מי | ‏כתובת | ‏שרת |
|---|---|---|---|---|
| 4 | `00:0c:29:aa:10:01` | ubuntu-laptop | `.100` | `.1` |
| 6 | `00:11:32:8a:4c:19` | synology-nas | `.50` | `.1` |
| 12 | `f8:bc:12:61:3e:d2` | dell-latitude | `.101` | `.1` |
| 16 | `8c:16:45:2b:9a:04` | DESKTOP-7Q2KD4M | `.102` (Decline) | `.1` |
| 23 | `8c:16:45:2b:9a:04` | DESKTOP-7Q2KD4M | `.103` | `.1` |
| 98 | `3c:7c:3f:19:d4:88` | fedora-ws | `.200` | **`.250`** |

‏ועוד 16 ACKs (מסגרות 27–87) ל-`.104`–`.119`.

‏ב-ACK אין hostname (אופציה 12 נשלחת רק מהלקוח), אז ממלאים לפי ה-MAC מש3. בשרת עצמו המידע הזה נמצא בקובץ ה-leases (`/var/lib/dhcp/dhcpd.leases` ב-ISC, או `/var/lib/misc/dnsmasq.leases`).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> מצאו כל Transaction ID של Discover שלא קיבל Offer.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.option.dhcp == 1 || dhcp.option.dhcp == 2" -T fields \
  -e dhcp.id -e dhcp.option.dhcp \
  | awk '$2 == 1 {d[$1]++} $2 == 2 {o[$1]++} END {for (x in d) if (!o[x]) print x, d[x] " discovers"}'
```

</div>

<div dir="ltr" align="left">

```text
0x0d9e44a1 3 discovers
```

</div>

‏רק Transaction ID אחד — של `LAPTOP-HR02`, שלושה ניסיונות. זה ההסבר להפרש 24 מול 21 בש1: ההפרש הוא לא שלושה לקוחות, אלא לקוח אחד שניסה שלוש פעמים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> כתבו מסנן שמוצא בקשות DHCP חשודות: כתובת MAC locally administered, או בלי hostname.</summary>

<div dir="ltr" align="left">

```bash
tshark -r test7.pcap -Y "dhcp.option.dhcp == 1 && (eth.src.lg == 1 || !dhcp.option.hostname)" \
  -T fields -e frame.number -e eth.src | wc -l
```

</div>

‏התוצאה: 16 — בדיוק ה-Discovers של ה-starvation, ואף מחשב אמיתי.

‏זה לא מסנן מושלם, ובשתי הכיוונים:

- ‏**אזעקת שווא:** אנדרואיד ו-iOS משתמשים ב-**MAC אקראי** לכל רשת Wi-Fi (פרטיות). גם הם locally administered, ולפעמים בלי hostname. ברשת עם הרבה טלפונים, המסנן יתפוס גם אותם.
- ‏**פספוס:** כלי תקיפה טוב יכול לשלוח hostname ורשימת אופציות מזויפים.

‏לכן מסתכלים גם על **קצב** — 16 Discovers חדשים בפחות משנייה זה לא התנהגות של טלפונים.

</details>

</div>
