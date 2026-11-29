<div dir="rtl" align="right">

# ‏שאלות ותשובות על לוג הקרנל klog11

‏תרגיל ניתוח לוג קרנל: כל התשובות נלקחו מהקובץ `klog11`. לכל שאלה יש גם פקודה שמוצאת את התשובה.

**על הלוג:** פלט של `dmesg` מעלייה אחת של מכונת Debian 13 שרצה ב-VMware. ‏1,401 שורות. הזמן בתחילת כל שורה הוא מספר השניות מרגע העלייה, מ-0 ועד 110,206.

---

## ‏01. מבנה הלוג וזיהוי המערכת

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> מה ההבדל בין הלוג הזה ללוג של journalctl? מה המספר שבתחילת כל שורה?</summary>

<div dir="ltr" align="left">

```text
[    0.000000] Linux version 6.12.101+deb13-amd64 ...
[  110206.720614] pcnet32 0000:02:01.0 ens33: link up
```

</div>

‏זה פלט של `dmesg`, ההודעות שהקרנל כותב ל-**ring buffer** שלו. ההבדלים מ-journalctl:

- ‏יש רק הודעות של הקרנל (דרייברים, חומרה, זיכרון, רשת), בלי הודעות של תוכנות.
- ‏אין תאריך ושם מחשב. המספר בסוגריים הוא **שניות מאז העלייה**, בדיוק של מיקרו-שנייה.
- ‏ה-ring buffer בגודל קבוע. כשהוא מתמלא, ההודעות הישנות נמחקות.

<div dir="ltr" align="left">

```bash
sudo dmesg            # ה-ring buffer
journalctl -k         # אותן הודעות, דרך journald, עם תאריכים
journalctl -k -b -1   # הודעות הקרנל מהעלייה הקודמת
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> איזו גרסת קרנל רצה, ואיך היא נבנתה?</summary>

<div dir="ltr" align="left">

```text
Linux version 6.12.101+deb13-amd64 (debian-kernel@lists.debian.org)
  (x86_64-linux-gnu-gcc-14 (Debian 14.2.0-19) 14.2.0, GNU ld ... 2.44)
  #1 SMP PREEMPT_DYNAMIC Debian 6.12.101-1 (2026-08-05)
```

</div>

- ‏`6.12.101` — גרסת הקרנל (סדרת 6.12, שהיא LTS).
- ‏`+deb13-amd64` — קרנל של Debian 13, לארכיטקטורת x86-64.
- ‏`gcc-14 ... 14.2.0` — הקומפיילר שבנה אותו.
- ‏`SMP` — תומך בכמה מעבדים.
- ‏`PREEMPT_DYNAMIC` — מצב ה-preemption נבחר בזמן העלייה ולא בזמן ההידור.

<div dir="ltr" align="left">

```bash
grep -m1 'Linux version' klog11
uname -r          # על המכונה עצמה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> מה כתוב בשורת הפקודה של הקרנל (command line), ומה כל פרמטר אומר?</summary>

<div dir="ltr" align="left">

```text
BOOT_IMAGE=/boot/vmlinuz-6.12.101+deb13-amd64 root=UUID=360474a0-9314-444c-9b91-ea2005bc60b9 ro quiet
```

</div>

- ‏`BOOT_IMAGE=` — הקובץ של הקרנל ש-GRUB טען.
- ‏`root=UUID=...` — מחיצת השורש, לפי UUID ולא לפי שם כמו `sda1`. כך העלייה לא נשברת אם סדר הדיסקים משתנה.
- ‏`ro` — מחיצת השורש עולה **לקריאה בלבד** בהתחלה, כדי ש-`fsck` יוכל לבדוק אותה בבטחה.
- ‏`quiet` — מצמצם את ההודעות שמוצגות על המסך בזמן העלייה. הן עדיין נכתבות ל-ring buffer.

<div dir="ltr" align="left">

```bash
grep 'Kernel command line' klog11
cat /proc/cmdline        # על המכונה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> על איזו חומרה המכונה רצה? כמה מעבדים, זיכרון ודיסק יש לה?</summary>

| ‏מה | ‏ערך | ‏שורה בלוג |
|---|---|---|
| ‏פלטפורמה | VMware Virtual Platform | `DMI: VMware, Inc. VMware Virtual Platform` |
| ‏מעבד | Intel Core i9-14900HX | `smpboot: CPU0: Intel(R) Core(TM) i9-14900HX` |
| ‏מספר מעבדים | 2 | `smpboot: Total of 2 processors activated` |
| זיכרון | 16GB (‏15.5GB זמינים) | `Memory: 16305172K/16776696K available` |
| דיסק | 100GiB‏ (`sda`) | `[sda] 209715200 512-byte logical blocks: (107 GB/100 GiB)` |
| swap | ‏5.1GB על `sda5` | `Adding 5363708k swap on /dev/sda5` |

‏ל-VM הוקצו רק 2 מעבדים מתוך 24 הליבות של ה-i9-14900HX. זה מסביר חלק מהאזהרות על איטיות שהופיעו בלוג של journalctl.

<div dir="ltr" align="left">

```bash
grep -E 'DMI:|CPU0:|Total of|Memory:|\[sda\].*blocks|swap on' klog11
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> מה המשמעות של <code>sda: sda1 sda2 < sda5 ></code>?</summary>

‏זו טבלת המחיצות של הדיסק, בפורמט **MBR**:

- ‏`sda1` — מחיצה ראשית (primary). לפי ה-UUID ב-command line, זו מחיצת השורש.
- ‏`sda2` — מחיצה **מורחבת** (extended), שהיא רק מיכל למחיצות אחרות.
- ‏`< sda5 >` — מחיצה **לוגית** בתוך `sda2`. הסוגריים המשולשים מסמנים מחיצות לוגיות, והמספור שלהן תמיד מתחיל ב-5. כאן זו מחיצת ה-swap.

‏ב-MBR יש מקום רק ל-4 מחיצות ראשיות, ולכן משתמשים במחיצה מורחבת. בדיסקים עם GPT אין צורך בזה.

<div dir="ltr" align="left">

```bash
grep ' sda:' klog11
lsblk -f            # על המכונה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> לפי המספר בשורה האחרונה, המכונה עלתה לפני 30.6 שעות. האם זה נכון?</summary>

‏**לא.** השורה האחרונה היא `[110206.72]`, כלומר 30.6 שעות, אבל הלוג עצמו מראה שעברו כמעט 5 ימים.

‏שורות ה-`audit` מכילות זמן אמיתי (epoch, שניות מ-1970):

<div dir="ltr" align="left">

```text
[     5.882228] audit: type=1400 audit(1795520492.163:2): ...
[110110.280300] audit: type=1400 audit(1795929349.283:133): ...
```

</div>

- ‏לפי השעון של dmesg עברו בין השורות האלה 110,104 שניות (30.6 שעות).
- ‏לפי ה-epoch עברו 408,857 שניות (4.7 ימים): מ-24 בנובמבר 11:41 UTC עד 29 בנובמבר 05:15 UTC.

‏ההפרש, כ-3.5 ימים, הוא הזמן שהמכונה הייתה **מושהית** (suspend). השעון של dmesg סופר רק זמן שבו המכונה רצה בפועל, ולא ממשיך בזמן השהיה.

‏לכן `dmesg -T` (שמציג שעה במקום שניות) **מציג שעה שגויה** אחרי השהיה. לשעה האמיתית של כל הודעה עדיף `journalctl -k`.

<div dir="ltr" align="left">

```bash
date -u -d @1795520492     # Tue Nov 24 11:41:32 UTC 2026
date -u -d @1795929349     # Sun Nov 29 05:15:49 UTC 2026
```

</div>

</details>

---

## ‏02. תהליך העלייה

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> תאר את שלבי העלייה לפי הזמנים בלוג.</summary>

| ‏זמן (שניות) | ‏שלב | ‏שורה בלוג |
|---|---|---|
| 0.000 | ‏הקרנל מתחיל, מקבל מה-BIOS מפת זיכרון | `BIOS-provided physical RAM map` |
| 0.33 | ‏שני המעבדים פעילים | `smpboot: Total of 2 processors activated` |
| 0.56 | ‏הזיכרון מאותחל | `Memory: 16305172K/16776696K available` |
| 1.36 | ‏הקרנל מריץ את ה-initramfs | `Run /init as init process` |
| 2.91 | ‏מחיצת השורש עולה לקריאה בלבד | `EXT4-fs (sda1): mounted filesystem ... ro` |
| 3.19 | ‏systemd מתחיל לרוץ (PID 1) | `systemd 257.13-1~deb13u1 running in system mode` |
| 4.11 | ‏מחיצת השורש עולה מחדש לכתיבה | `EXT4-fs (sda1): re-mounted ... r/w` |
| 5.70 | ‏ה-swap מופעל | `Adding 5363708k swap on /dev/sda5` |
| 8.56 | ‏כרטיס הרשת מחובר | `ens33: link up` |

‏כל העלייה עד שהרשת למעלה לקחה **כ-8.5 שניות**.

‏ה-initramfs הוא מערכת קבצים קטנה בזיכרון, שמכילה את הדרייברים שצריך כדי למצוא את הדיסק. אחרי שמחיצת השורש נמצאה, השליטה עוברת ל-systemd.

<div dir="ltr" align="left">

```bash
grep -E 'Total of|Memory:|Run /init|EXT4-fs|running in system mode|swap on|link up' klog11 | head -9
systemd-analyze            # על המכונה: כמה זמן לקחה העלייה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> מהי מפת ה-<code>BIOS-e820</code>, ומה המשמעות של usable, reserved ו-ACPI data?</summary>

<div dir="ltr" align="left">

```text
BIOS-e820: [mem 0x0000000000000000-0x000000000009f7ff] usable
BIOS-e820: [mem 0x000000000009f800-0x000000000009ffff] reserved
BIOS-e820: [mem 0x0000000000100000-0x00000000bfedffff] usable
BIOS-e820: [mem 0x00000000bfee0000-0x00000000bfefefff] ACPI data
```

</div>

‏זו מפת הזיכרון הפיזי שה-BIOS מוסר לקרנל בעלייה (השם בא מהפונקציה `INT 15h, AX=E820h`). היא אומרת לקרנל באיזה זיכרון מותר לו להשתמש:

- ‏`usable` — זיכרון RAM רגיל שהקרנל יכול להשתמש בו.
- ‏`reserved` — שמור לחומרה או ל-BIOS. הקרנל לא נוגע בו.
- ‏`ACPI data` — טבלאות ACPI שמתארות את החומרה. הקרנל קורא אותן, ואחר כך יכול לשחרר את הזיכרון.

‏הפער מתחת ל-4GB (מ-`0xc0000000` עד `0xffffffff`) שמור להתקני PCI, ולכן חלק מה-RAM ממופה מעל 4GB.

<div dir="ltr" align="left">

```bash
grep 'BIOS-e820' klog11
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> למה הקרנל עולה עם מחיצת השורש לקריאה בלבד ורק אחרי שנייה עובר לכתיבה?</summary>

<div dir="ltr" align="left">

```text
[2.910749] EXT4-fs (sda1): mounted filesystem 360474a0-... ro with ordered data mode.
[4.105728] EXT4-fs (sda1): re-mounted 360474a0-... r/w.
```

</div>

‏בגלל הפרמטר `ro` בשורת הפקודה. בקריאה בלבד אפשר להריץ `fsck` על המחיצה בלי שמשהו יכתוב אליה בזמן הבדיקה. אחרי הבדיקה, systemd (דרך `systemd-remount-fs`) עובר לכתיבה לפי מה שכתוב ב-`/etc/fstab`.

‏`ordered data mode` הוא מצב ה-journaling של ext4: הנתונים נכתבים לדיסק לפני שה-metadata נרשם ב-journal, כך שאחרי קריסה לא יופיע זבל בקבצים.

</details>

---

## ‏03. אזהרות ושגיאות

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> בלוג יש 42 שורות של <code>bridge window [io size 0x1000]: failed to assign</code>. זו תקלה?</summary>

‏**לא.** VMware יוצרת 32 חריצי PCIe וירטואליים (`acpiphp: Slot`), כדי שאפשר יהיה להוסיף התקנים בזמן שהמכונה רצה. כל חריץ מבקש 4KB ממרחב ה-I/O, אבל מרחב ה-I/O של x86 הוא רק 64KB בסך הכול, ואין מקום לכולם.

‏החריצים ריקים ולא צריכים I/O ports, ולכן אין לזה השפעה. זו אזהרה מוכרת וקבועה בכל מכונה וירטואלית של VMware.

<div dir="ltr" align="left">

```bash
grep -c 'failed to assign' klog11     # 42
grep -c 'acpiphp: Slot' klog11        # 32
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> מה המשמעות של <code>ACPI: [Firmware Bug]: BIOS _OSI(Linux) query ignored</code>?</summary>

‏ה-BIOS שואל את מערכת ההפעלה "האם את Linux?" (`_OSI("Linux")`), כדי להתנהג אחרת לפי מערכת ההפעלה. הקרנל של Linux מסרב לענות כן בכוונה, כי BIOS-ים שמשנים התנהגות ל-Linux נוטים להיות פחות בדוקים. התשובה הרגילה מתחזה ל-Windows.

‏הקרנל מסמן את זה כ-`[Firmware Bug]`, אבל אין צורך לעשות שום דבר.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> מה המשמעות של <code>hrtimer: interrupt took 9837371 ns</code>?</summary>

<div dir="ltr" align="left">

```text
[1174.595588] hrtimer: interrupt took 9837371 ns
```

</div>

‏טיפול בפסיקה של טיימר לקח 9.8 מילי-שניות, כשבדרך כלל זה לוקח מיקרו-שניות. הקרנל מדווח על זה רק בפעם הראשונה.

‏במכונה וירטואלית הסיבה הכמעט ודאית היא שהמארח עצר את המעבד הווירטואלי לכמה מילי-שניות (למשל כי המחשב המארח היה עמוס). זה קרה פעם אחת בלבד, ב-20 דקות אחרי העלייה, ולכן אין סיבה לדאגה. אם זה חוזר הרבה, כדאי לבדוק את העומס על המחשב המארח.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש13.</b> מה המשמעות של שורות ה-<code>Spectre</code> וה-<code>MDS</code>, ושל <code>MMIO Stale Data: Unknown: No mitigations</code>?</summary>

<div dir="ltr" align="left">

```text
Spectre V1 : Mitigation: usercopy/swapgs barriers and __user pointer sanitization
Spectre V2 : Mitigation: IBRS
MDS: Mitigation: Clear CPU buffers
MMIO Stale Data: Unknown: No mitigations
```

</div>

‏אלה פרצות אבטחה במעבדים (התקפות side-channel). בעלייה הקרנל בודק לכל אחת אם המעבד פגיע, ומפעיל הגנה (mitigation) אם צריך. להגנות יש מחיר בביצועים.

‏`Unknown` אומר שהקרנל **לא יכול לדעת** אם המעבד פגיע. זה נפוץ ב-VM, כי ה-hypervisor לא מעביר למכונה הווירטואלית את כל המידע על המעבד.

<div dir="ltr" align="left">

```bash
grep -E 'Spectre|MDS|MMIO' klog11
grep . /sys/devices/system/cpu/vulnerabilities/*    # על המכונה: מצב כל פרצה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש14.</b> מה המשמעות של <code>kauditd_printk_skb: 111 callbacks suppressed</code>?</summary>

‏זו הגבלת קצב (rate limiting). הודעות ה-audit (של AppArmor) הגיעו מהר מדי, ולכן הקרנל לא הדפיס 111 מהן ל-ring buffer, כדי לא להציף אותו.

‏ההודעות לא אבדו בהכרח: אם `auditd` רץ, הן נשמרות ב-`/var/log/audit/audit.log`. אבל ב-dmesg הן חסרות, ולכן אי אפשר לספור אירועי audit מהקובץ הזה בלבד.

</details>

---

## ‏04. רשת

<details dir="rtl" align="right">
<summary>‏<b>ש15.</b> כרטיס הרשת <code>ens33</code> מתנתק ומתחבר שוב ושוב. כמה פעמים, לכמה זמן, ומה הסיבה?</summary>

<div dir="ltr" align="left">

```bash
grep -c 'ens33: link down' klog11     # 24
grep -E 'ens33: link (down|up)' klog11 \
  | awk -F'[][]' '{t = $2 + 0}
                  /down/ {d = t}
                  /up/ && d {printf "%.0f s\n", t - d; d = 0}' | sort -n
```

</div>

‏הכרטיס התנתק **24 פעמים**, כל פעם ל-8 עד 34 שניות. ההתחברות הראשונה בעלייה היא ה-`link up` ה-25.

‏הכרטיס הוא `pcnet32`, אמולציה של כרטיס AMD PCnet ישן. במכונה וירטואלית "ניתוק כבל" הוא אירוע שמגיע מהמארח, למשל:

- ‏המחשב המארח (מחשב נייד) עבר בין רשתות Wi-Fi, או התנתק מהרשת.
- ‏ה-VM מוגדרת כ-Bridged, והמתאם שאליו היא מחוברת במארח השתנה.
- ‏המכונה חזרה מהשהיה.

בלוג הזה יש רמז לסיבה השלישית. תשובה ת1 מראה שבין כל שתי שורות audit המכונה הייתה מושהית כמה שעות, וכל שורת audit כזו מופיעה שנייה או שתיים אחרי ניתוק (בזמנים 34,568, ‏65,865, ‏86,336 ו-110,108). זה מתאים לחזרה מהשהיה, שמנתקת ומחברת את הרשת. אבל שורות ה-audit מראות רק שהשהיה קרתה **מתישהו** בין שתי שורות, לא מתי בדיוק, ולכן זו השערה ולא הוכחה.

‏כדי להבין עד הסוף, מסתכלים על הלוגים של המחשב המארח באותן שעות. מומלץ גם להחליף את הכרטיס הווירטואלי ל-`vmxnet3` או `e1000`, שנתמכים טוב יותר מ-`pcnet32`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש16.</b> מה המשמעות של <code>entered promiscuous mode</code> ו-<code>left promiscuous mode</code>? מה הן מראות על המשתמש?</summary>

‏במצב **promiscuous** כרטיס הרשת מקבל את כל החבילות שעוברות ברשת, ולא רק את אלה שמיועדות אליו. הקרנל רושם כל כניסה ויציאה מהמצב הזה.

‏תוכנות לכידה כמו `tshark` ו-`tcpdump` מעבירות את הכרטיס למצב הזה כשהן מתחילות, ומחזירות אותו כשהן נגמרות. כל זוג שורות הוא לכידה אחת:

| ‏ממשק | ‏לכידות |
|---|---|
| ‏`tap0` (הממשק של QEMU) | 19 |
| ‏`ens33` (כרטיס הרשת) | 5 |

‏הלכידה הארוכה ביותר על `tap0` נמשכה 454 שניות. זה מתאים לפקודות `tshark -i tap0` שהופיעו בלוג של journalctl.

‏גם בלי לוגים של התוכנות, dmesg מראה מתי מישהו האזין לרשת. אם זה לא צפוי, זה סימן אזהרה.

<div dir="ltr" align="left">

```bash
grep 'entered promiscuous' klog11 | grep -o '[a-z0-9]*: entered' | sort | uniq -c
```

</div>

</details>

<details dir="rtl" align="right">
<summary><b>ש17.</b> מה אומרות השורות של <code>tun</code>, ‏<code>bridge</code> ו-<code>XFRM</code>?</summary>

<div dir="ltr" align="left">

```text
[   14.346376] bridge: filtering via arp/ip/ip6tables is no longer available by default...
[   14.352426] Bridge firewalling registered
[   14.719289] Initializing XFRM netlink socket
[53291.836712] tun: Universal TUN/TAP device driver, 1.6
```

</div>

- ‏**bridge ו-XFRM, אחרי 14 שניות** — Docker עלה. הוא יוצר גשר רשת (`docker0`) לקונטיינרים וטוען מודולים. גם הפרופיל `docker-default` של AppArmor נטען באותו זמן.
- ‏**tun, אחרי 14.8 שעות** — המודול נטען רק כשהיה צריך אותו: כש-QEMU הופעל עם `-net tap` ויצר את `tap0`. ממשק TAP מעביר חבילות Ethernet בין הקרנל לתוכנה, ולכן הלוח הווירטואלי של QEMU מקבל כרטיס רשת.

‏מודולים בקרנל נטענים בזמן הצורך, ולכן הזמן שבו מודול נטען מראה מתי התחיל השימוש בו.

<div dir="ltr" align="left">

```bash
grep -nE 'bridge|XFRM|tun:|docker-default' klog11
lsmod | grep -E 'tun|bridge'       # על המכונה
```

</div>

</details>

---

## ‏05. אבטחה (AppArmor ו-LSM)

<details dir="rtl" align="right">
<summary>‏<b>ש18.</b> אילו מודולי אבטחה (LSM) פעילים בקרנל?</summary>

<div dir="ltr" align="left">

```text
LSM: initializing lsm=lockdown,capability,landlock,yama,apparmor,tomoyo,bpf,ipe,ima,evm
```

</div>

- ‏`lockdown` — מגביל גם את root מלשנות את הקרנל שרץ.
- ‏`capability` — מחלק את הרשאות root להרשאות קטנות (כמו `net_admin`).
- ‏`landlock` — מאפשר לתוכנה להגביל את עצמה.
- ‏`yama` — מגביל את `ptrace` (למשל, שתוכנה לא תוכל לחבר debugger לתוכנה אחרת).
- ‏`apparmor` — מגביל כל תוכנה לפי פרופיל. זו מערכת ההגבלה הראשית ב-Debian.
- ‏`ima`/`evm` — בדיקת שלמות של קבצים.

‏רק אחד מהמודולים ה"גדולים" (AppArmor, SELinux, TOMOYO) אוכף בפועל, וב-Debian זה AppArmor.

</details>

<details dir="rtl" align="right">
<summary><b>ש19.</b> מה ההבדל בין <code>apparmor="STATUS"</code>, ‏<code>"ALLOWED"</code> ו-<code>"DENIED"</code>?</summary>

- **STATUS** — טעינה של פרופיל. בעלייה נטענים פרופילים ל-Discord, ‏1password, ‏brave, ‏Xorg ועוד. רובם `unconfined`, כלומר הם רק נותנים לתוכנה שם בלי להגביל אותה.
- ‏**ALLOWED** — הפרופיל במצב **complain**: הפעולה הייתה נחסמת, אבל מותרת ורק נרשמת. בלוג יש 4 כאלה, כולן של `Xorg`. זה מצב לבדיקה של פרופיל חדש.
- ‏**DENIED** — הפרופיל במצב **enforce**, והפעולה **נחסמה**. בלוג יש 6 כאלה, כולן של `cupsd`.

<div dir="ltr" align="left">

```bash
grep -o 'apparmor="[A-Z]*"' klog11 | sort | uniq -c
sudo aa-status        # על המכונה: אילו פרופילים במצב enforce ואילו ב-complain
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש20.</b> שירות ההדפסה <code>cupsd</code> נחסם 6 פעמים. מה הוא ניסה לעשות, ולמה זה קורה דווקא בזמנים האלה?</summary>

<div dir="ltr" align="left">

```text
apparmor="DENIED" operation="open" profile="/usr/sbin/cupsd" name="/etc/paperspecs"
apparmor="DENIED" operation="capable" profile="/usr/sbin/cupsd" capability=12 capname="net_admin"
```

</div>

‏cupsd ניסה לפתוח את `/etc/paperspecs` (הגדרת גודל הנייר) ולקבל את ההרשאה `net_admin` (שינוי הגדרות רשת). הפרופיל לא מתיר אף אחד מהם.

‏הזמנים של החסימות מתאימים לזמנים שבהם הרשת התנתקה:

| ‏חסימה של cupsd | ‏ניתוק של ens33 |
|---|---|
| 34569 | 34568 |
| 65865 | 65865 |
| 86335 | 86336 |
| 110110 | 110108 |

‏כשהרשת משתנה, cupsd נטען מחדש כדי לחפש מדפסות ברשת, ובכל טעינה הוא נתקל באותן חסימות. ייתכן שגם הניתוקים עצמם נגרמו מחזרה מהשהיה (ראו ש15 ות1), ואז השרשרת היא: חזרה מהשהיה, ניתוק וחיבור של הרשת, טעינה מחדש של cupsd, חסימה של AppArmor. החסימות האלה לא פוגעות בהדפסה, ואפשר להוסיף את שתי ההרשאות לפרופיל ב-`/etc/apparmor.d/local/usr.sbin.cupsd`.

‏זו הדגמה של שיטה חשובה: כששתי הודעות שונות מופיעות שוב ושוב באותו זמן, כנראה שיש סיבה אחת לשתיהן.

<div dir="ltr" align="left">

```bash
grep 'apparmor="DENIED"' klog11 | awk -F'[][]' '{printf "%.0f\n", $2}'
grep 'ens33: link down' klog11 | awk -F'[][]' '{printf "%.0f\n", $2}'
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש21.</b> אילו שורות מראות ש-VMware Tools עובדים?</summary>

<div dir="ltr" align="left">

```text
vmw_vmci 0000:00:07.7: Using capabilities 0x3c
VMCI host device registered (name=vmci, major=10, minor=260)
NET: Registered PF_VSOCK protocol family
input: VMware DnD UInput pointer as /devices/virtual/input/input7
```

</div>

- ‏**VMCI** — ערוץ תקשורת ישיר בין ה-VM למארח, בלי רשת.
- ‏**VSOCK** — סוקטים מעל VMCI. דרכם עובדים שיתוף הלוח (copy/paste), התיקיות המשותפות ועוד.
- ‏**VMware DnD** — גרירה ושחרור של קבצים בין המארח ל-VM.
- ‏**vmwgfx** — הדרייבר של כרטיס המסך הווירטואלי, עם 128MB VRAM.

</details>

---

## ‏06. שאלות תרגול

<details dir="rtl" align="right">
<summary>‏<b>ת1.</b> כתוב פקודה שמחשבת כמה זמן המכונה הייתה מושהית, לפי שורות ה-audit.</summary>

‏הרעיון: לכל שורת audit יש גם זמן dmesg וגם זמן אמיתי. ההפרש ביניהם צריך להיות קבוע (זמן העלייה). אם הוא גדל, המכונה הייתה מושהית.

<div dir="ltr" align="left">

```bash
grep 'audit(' klog11 \
  | sed -E 's/^\[ *([0-9.]+)\].*audit\(([0-9]+)\..*/\1 \2/' \
  | awk 'NR == 1 {base = $2 - $1}
         {printf "%9.0f  suspended so far: %.1f h\n", $1, ($2 - $1 - base) / 3600}' \
  | uniq -f3
```

</div>

‏התוצאה מראה באילו נקודות ההפרש קפץ. סך הזמן שהמכונה הייתה מושהית הוא כ-83 שעות (כ-3.5 ימים).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת2.</b> כמה הודעות כתב כל דרייבר או רכיב? מי כתב הכי הרבה?</summary>

<div dir="ltr" align="left">

```bash
sed -E 's/^\[ *[0-9.]+\] //' klog11 | awk -F'[: ]' '{print $1}' \
  | sort | uniq -c | sort -rn | head -5
```

</div>

| ‏רכיב | ‏הודעות |
|---|---|
| pci | 474 |
| pci_bus | 96 |
| systemd[1] | 90 |
| pcieport | 64 |
| pcnet32 | 63 |

‏רוב הלוג (יותר מ-600 שורות) הוא סריקה של PCI בעלייה, בגלל 32 החריצים הווירטואליים. כל ההודעות של `pcnet32` אחרי העלייה הן הניתוקים של הרשת.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ת3.</b> כמה זמן עבר מהעלייה עד שה-tshark הראשון הופעל, ומתי הופעל ה-tshark האחרון?</summary>

<div dir="ltr" align="left">

```bash
grep 'promiscuous' klog11 | sed -n '1p;$p'
```

</div>

‏הלכידה הראשונה התחילה אחרי 53,566 שניות (14.9 שעות של זמן ריצה), על `tap0`. האחרונה הסתיימה אחרי 64,884 שניות (18 שעות), על `ens33`.

‏כזכור משאלה 6, אלה שעות שבהן המכונה רצה ולא שעות של שעון קיר, כי באמצע היו השהיות.

</details>

</div>
