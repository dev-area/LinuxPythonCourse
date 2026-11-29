<div dir="rtl">

# שאלות ותשובות על הלוג log11 (journalctl)

תרגיל ניתוח לוג: כל התשובות נלקחו מהקובץ `log11` עצמו. לכל שאלה מופיעה גם פקודה שמוצאת את התשובה, כדי שאפשר יהיה לתרגל.

**על הלוג:** פלט של `journalctl` ממכונת Debian 13 (trixie) עם KDE Plasma על Wayland, שרצה כמכונה וירטואלית ב-VMware. 20,693 שורות, מ-16 במרץ עד 29 בנובמבר.

---

## 01. מבנה הלוג וזיהוי המערכת

<details dir="rtl">
<summary><b>ש1.</b> מה המבנה של שורה בלוג, ומה כל שדה אומר?</summary>

לדוגמה:

<div dir="ltr">

```text
Mar 16 10:09:31 debian systemd[1211]: Queued start job for default target default.target.
```

</div>

- `Mar 16 10:09:31` — חותמת זמן (בלי שנה, פורמט ה-short של journalctl).
- `debian` — שם המחשב (hostname).
- `systemd` — שם התהליך או היחידה ששלחה את ההודעה.
- `[1211]` — ה-PID של התהליך.
- כל מה שאחרי `:` — תוכן ההודעה.

`systemd[1211]` עם PID נמוך שאינו 1 הוא ה-**user manager** (systemd של המשתמש), לא ה-systemd הראשי של המערכת.

</details>

<details dir="rtl">
<summary><b>ש2.</b> כמה פעמים המכונה עלתה (boots) לאורך הלוג? איך יודעים?</summary>

journalctl מפריד בין עליות בשורה מהצורה `-- Boot <id> --`. בלוג יש 14 שורות כאלה, כלומר **15 עליות** (העלייה הראשונה מופיעה בלי שורת הפרדה לפניה).

<div dir="ltr">

```bash
grep -c '^-- Boot' log11        # 14
```

</div>

על המכונה עצמה הרשימה המלאה מתקבלת עם `journalctl --list-boots`, והלוג של עלייה מסוימת עם `journalctl -b -1` (העלייה הקודמת).

</details>

<details dir="rtl">
<summary><b>ש3.</b> איך אפשר לדעת מהלוג שזו מכונה וירטואלית של VMware ולא מחשב פיזי?</summary>

יש כמה סימנים:

- `VMware: No 3D enabled` מופיע 578 פעמים, כלומר כרטיס המסך הוא הכרטיס הווירטואלי של VMware בלי האצת 3D.
- התקן העכבר הוא `VirtualPS/2 VMware VMMouse`.
- העבודה מתבצעת בתיקייה `/mnt/hgfs/...`, שהיא תיקייה משותפת של VMware (Shared Folders).
- יש הרצה של `./vmware-install.pl`, ההתקנה של VMware Tools.

<div dir="ltr">

```bash
grep -c 'No 3D enabled' log11
grep -m1 'VMMouse' log11
```

</div>

</details>

<details dir="rtl">
<summary><b>ש4.</b> באיזו הפצה ובאיזו סביבת שולחן עבודה מדובר?</summary>

- **Debian 13 (trixie)** — המילה `trixie` מופיעה בלוג, וגרסאות החבילות נגמרות ב-`deb13u1` (למשל `libgallium-25.0.7-2+deb13u1`).
- **KDE Plasma על Wayland** — רוב ההודעות מגיעות מ-`kwin_wayland_wrapper`, `plasmashell`, `kded6`, `konsole`, `dolphin`.

<div dir="ltr">

```bash
grep -m1 -o 'trixie' log11
grep -m1 -o '[^ ]*deb13u1[^ ]*' log11
```

</div>

</details>

<details dir="rtl">
<summary><b>ש5.</b> אילו 5 תהליכים כותבים הכי הרבה הודעות ללוג?</summary>

| תהליך | הודעות |
|---|---|
| kwin_wayland_wrapper | 4,628 |
| konsole | 4,307 |
| systemd | 3,768 |
| google-chrome-stable | 1,517 |
| sudo | 1,206 |

<div dir="ltr">

```bash
awk '{u=$5; sub(/\[.*/,"",u); sub(/:$/,"",u); print u}' log11 \
  | sort | uniq -c | sort -rn | head -5
```

</div>

השדה החמישי הוא `name[pid]:`, ולכן מוחקים את ה-PID ואת הנקודתיים כדי לספור לפי שם.

</details>

<details dir="rtl">
<summary><b>ש6.</b> שם המחשב בלוג משתנה לרגע. מתי, ומה זה אומר?</summary>

ב-7 בנובמבר, בין 16:22:15 ל-16:22:40, שם המחשב מופיע כ-**`mydeb`** במקום `debian` (7 שורות). לפני כן ואחרי כן השם הוא `debian`.

זה קרה בתוך סשן של `su` ל-root, כלומר כנראה מישהו הריץ `hostname mydeb` (שינוי זמני, לא קבוע) ואז החזיר את השם. journald רושם את שם המחשב שהיה בזמן כתיבת כל הודעה.

<div dir="ltr">

```bash
grep -n ' mydeb ' log11
```

</div>

</details>

---

## 02. הרשאות, sudo ו-su

<details dir="rtl">
<summary><b>ש7.</b> ב-17 במרץ המשתמש ניסה להריץ sudo ונכשל. מה הייתה השגיאה ואיך זה נפתר?</summary>

<div dir="ltr">

```text
Mar 17 07:51:50 ... sudo[4576]: liran : user NOT in sudoers ; ... COMMAND=/usr/bin/mount /dev/cdrom /media/cdrom
Mar 17 07:52:31 ... sudo[4581]: liran : user NOT in sudoers ; ... COMMAND=/usr/bin/su
```

</div>

המשתמש לא היה בקבוצת `sudo`. מיד אחר כך (07:52:36) הוא נכנס ל-root עם `su` (שדורש את סיסמת root), והסשן נסגר אחרי כ-2 דקות. ב-08:07:24 אותה פקודת `mount` כבר עברה עם sudo.

כלומר, בסשן ה-root הוא נתן לעצמו הרשאת sudo. הלוג לא מראה איך, כי su לא רושם פקודות. יש שתי דרכים אפשריות:

- הוספת שורה ל-`/etc/sudoers` (עם `visudo`). זה חל מיד.
- הוספה לקבוצה עם `usermod -aG sudo liran`. זה חל רק בכניסה חדשה, אבל בין 07:54 ל-08:07 אין כניסה מחדש בלוג (רק פתיחה של מסך הנעילה), ולכן האפשרות הראשונה סבירה יותר.

<div dir="ltr">

```bash
grep -n 'NOT in sudoers' log11
sed -n '856,880p' log11
```

</div>

</details>

<details dir="rtl">
<summary><b>ש8.</b> מה ההבדל בין השורות של `sudo` לשורות של `su` בלוג?</summary>

- **sudo** רושם את הפקודה המלאה: משתמש, TTY, תיקייה (`PWD`), משתמש היעד ו-`COMMAND=`. אפשר לשחזר מהלוג מה בדיוק הורץ.
- **su** רושם רק שנפתח ונסגר סשן root (`(to root) liran on pts/1`). הלוג לא מראה מה הורץ בתוך הסשן.

לכן sudo עדיף מבחינת בקרה (audit). בלוג יש 4 כניסות עם su.

<div dir="ltr">

```bash
grep -c '(to root)' log11      # 4
grep 'su\[4587\]' log11
```

</div>

</details>

<details dir="rtl">
<summary><b>ש9.</b> איזו פקודה הורצה הכי הרבה פעמים עם sudo?</summary>

`/usr/bin/dmesg`, 82 פעמים. אחריה `./run_qemu` עם 78.

<div dir="ltr">

```bash
grep -o 'COMMAND=.*' log11 | sort | uniq -c | sort -rn | head
```

</div>

`dmesg` דורש sudo כי ב-Debian מוגדר `kernel.dmesg_restrict=1`, כך שמשתמש רגיל לא יכול לקרוא את לוג הקרנל.

</details>

<details dir="rtl">
<summary><b>ש10.</b> מתי המשתמש הוסף לקבוצת docker, ומה עוד צריך לעשות כדי שזה יעבוד?</summary>

<div dir="ltr">

```text
Mar 18 04:14:53 ... sudo[5027]: liran : ... COMMAND=/usr/sbin/usermod -aG docker liran
```

</div>

`-aG` מוסיף את הקבוצה לרשימת הקבוצות הקיימת. בלי `-a` הפקודה הייתה מחליפה את כל הקבוצות ומוציאה את המשתמש גם מ-sudo.

כדי שזה ייכנס לתוקף צריך להתנתק ולהתחבר (או להריץ `newgrp docker`). חשוב לדעת שחברות בקבוצת docker שקולה כמעט ל-root.

<div dir="ltr">

```bash
grep -n 'usermod' log11
```

</div>

</details>

<details dir="rtl">
<summary><b>ש11.</b> אילו כשלי הזדהות מופיעים בלוג?</summary>

- **sudo** — `pam_unix(sudo:auth): authentication failure` ב-17 במרץ, 24 במאי ו-13 באוגוסט (סיסמה שגויה).
- **מסך הנעילה** — `kscreenlocker_greet ... pam_unix(kde:auth): authentication failure` ב-17 וב-18 במרץ.
- **הרשאה** (לא סיסמה) — שני ה-`user NOT in sudoers` מ-17 במרץ.

כל הכשלים הם של המשתמש המקומי עצמו (`rhost=` ריק, כלומר לא מרחוק). אין סימן לניסיון פריצה.

<div dir="ltr">

```bash
grep -E 'authentication failure|NOT in sudoers' log11
```

</div>

</details>

<details dir="rtl">
<summary><b>ש12.</b> מה עושה הפקודה <code>sudo chmod 666 /dev/pts/4</code> שמופיעה בלוג 16 פעמים, ולמה היא בעייתית?</summary>

היא נותנת לכל המשתמשים הרשאת קריאה וכתיבה לטרמינל `pts/4`. בהקשר של הלוג זה נעשה כדי לחבר את הקונסול הטורי של QEMU לטרמינל.

הבעיה: כל משתמש במערכת יכול לקרוא את מה שמוקלד בטרמינל הזה (כולל סיסמאות) ולהזריק אליו פלט. עדיף להוסיף את המשתמש לקבוצה המתאימה (`tty` או `dialout`) או להשתמש ב-`socat`/`screen`.

</details>

---

## 03. systemd, שירותים וקריסות

<details dir="rtl">
<summary><b>ש13.</b> תוכנה אחת קרסה עם core dump. איזו, מתי, ואיפה נשמר ה-core?</summary>

**Konsole**, PID 2476, ב-20 באוקטובר בשעה 05:20:

<div dir="ltr">

```text
Oct 20 05:20:23 ... konsole[2476]: KCrash: Application 'konsole' crashing... crashRecursionCounter = 2
Oct 20 05:20:25 ... systemd-coredump[7592]: Process 2476 (konsole) of user 1000 dumped core.
Oct 20 05:20:25 ... app-org.kde.konsole@....service: Failed with result 'core-dump'.
```

</div>

הקובץ נשמר ב:

<div dir="ltr">

```text
/var/lib/systemd/coredump/core.konsole.1000.7980c90ee7354fefab01ab5e6d77946a.2476....zst
```

</div>

בשם הקובץ: שם התוכנה, ה-UID ‏(1000), ה-boot ID, ה-PID וחותמת זמן. הקובץ דחוס ב-zstd.

כדי לחקור את הקריסה על המכונה:

<div dir="ltr">

```bash
coredumpctl list konsole
coredumpctl info 2476
coredumpctl gdb 2476      # פותח gdb על ה-core
```

</div>

</details>

<details dir="rtl">
<summary><b>ש14.</b> מה קרה מיד לפני הקריסה של Konsole? האם יש קשר?</summary>

ארבע שניות קודם יש שגיאות של PipeWire (שרת האודיו):

<div dir="ltr">

```text
pipewire[1788]: spa.alsa: 'front:0': playback open failed: Device or resource busy
pipewire[1788]: pw.node: (alsa_output...) suspended -> error (Start error: Operation not supported)
```

</div>

התקן האודיו היה תפוס. ייתכן שהקריסה קשורה (למשל צליל התראה של Konsole), אבל הלוג לבדו לא מוכיח את זה. הסמיכות בזמן היא רמז, לא הוכחה. כדי לדעת צריך את ה-backtrace מתוך ה-core dump.

<div dir="ltr">

```bash
sed -n '11775,11790p' log11
```

</div>

</details>

<details dir="rtl">
<summary><b>ש15.</b> השירות <code>ssh-agent.service</code> נכשל 12 פעמים. מה הסיבה, וזה חמור?</summary>

<div dir="ltr">

```text
ssh-agent[1288]: exiting on signal 15
systemd[1211]: ssh-agent.service: Main process exited, code=exited, status=2/INVALIDARGUMENT
systemd[1211]: ssh-agent.service: Failed with result 'exit-code'.
```

</div>

הכשל קורה תמיד **בזמן כיבוי הסשן**: ssh-agent מקבל SIGTERM (signal 15) ויוצא עם קוד 2. systemd מצפה ליציאה עם 0 ולכן מסמן את השירות כ-failed.

זה לא חמור. השירות עבד כל הסשן, והבעיה היא רק בקוד היציאה בסגירה. גם gcr-ssh-agent ו-gpg-agent רצים במקביל, כך שיש שלושה ssh-agents.

<div dir="ltr">

```bash
grep -B2 'ssh-agent.service: Failed' log11
systemctl --user status ssh-agent      # על המכונה
```

</div>

</details>

<details dir="rtl">
<summary><b>ש16.</b> מה המשמעות של <code>drkonqi-coredump-pickup.service: Failed with result 'timeout'</code>?</summary>

DrKonqi הוא כלי דיווח הקריסות של KDE. השירות הזה רץ בתחילת הסשן כדי לאסוף קריסות שממתינות לטיפול, ויש לו מגבלת זמן ריצה (`RuntimeMaxSec`).

`Service reached runtime time limit. Stopping.` ואחריו `'timeout'` אומרים שהוא הגיע למגבלה ו-systemd עצר אותו. זה קורה 11 פעמים, וזו התנהגות מתוכננת, לא תקלה.

</details>

<details dir="rtl">
<summary><b>ש17.</b> מה זה <code>skipped because of an unmet condition check</code>?</summary>

<div dir="ltr">

```text
drkonqi-coredump-cleanup.timer ... was skipped because of an unmet condition check (ConditionPathExistsGlob=/home/liran/.cache/kcrash-metadata/*.ini)
```

</div>

ליחידת systemd יכולים להיות תנאים (`Condition...=`). כאן היחידה רצה רק אם קיימים קבצי `.ini` בתיקייה הזו. אין כאלה, אז systemd מדלג על היחידה. זה לא כשל, והיחידה לא נספרת כ-failed.

</details>

---

## 04. ביצועים ואזהרות

<details dir="rtl">
<summary><b>ש18.</b> מה אומרת ההודעה <code>event processing lagging behind by 197ms, your system is too slow</code>?</summary>

libinput (דרך kwin) מודיע שאירועי עכבר ומקלדת מטופלים באיחור. 134 הודעות כאלה, ועוד 2,994 של `Key repeat discarded, Wayland compositor doesn't seem to be processing events fast enough!`.

הסיבה הסבירה: המכונה הווירטואלית בלי האצת 3D, אז ה-compositor מצייר בתוכנה (llvmpipe) ונתקע תחת עומס. פתרונות: להפעיל 3D ב-VMware, להוסיף ליבות או RAM ל-VM, או לעבור לסשן X11.

<div dir="ltr">

```bash
grep -c 'your system is too slow' log11     # 134
grep -c 'Key repeat discarded' log11        # 2994
```

</div>

</details>

<details dir="rtl">
<summary><b>ש19.</b> ב-29 באוקטובר יש 4,206 הודעות, הרבה יותר מכל יום אחר. מה גרם לזה?</summary>

כמעט הכול מ-Konsole (4,194 הודעות), ו-3,673 מהן זהות:

<div dir="ltr">

```text
qt.text.font.db: OpenType support missing for "", script N
```

</div>

זו אזהרה של Qt על גופן חסר. היא לא מזיקה, אבל מציפה את הלוג ומקשה למצוא הודעות חשובות.

השיטה למצוא את זה: לספור לפי יום, לבחור את היום החריג, לספור לפי תהליך, ואז להחליף מספרים ב-`N` כדי לקבץ הודעות דומות:

<div dir="ltr">

```bash
awk '{print $1,$2}' log11 | uniq -c | sort -rn | head -3
awk '$1=="Oct" && $2=="29" && $5~/konsole/' log11 \
  | cut -d' ' -f6- | sed 's/[0-9]\+/N/g' | sort | uniq -c | sort -rn | head
```

</div>

</details>

<details dir="rtl">
<summary><b>ש20.</b> מה המשמעות של <code>PAM unable to dlopen(pam_sss.so)</code> במסך הנעילה?</summary>

<div dir="ltr">

```text
kscreenlocker_greet: PAM unable to dlopen(pam_sss.so): ... cannot open shared object file: No such file or directory
kscreenlocker_greet: PAM adding faulty module: pam_sss.so
```

</div>

הגדרות PAM של מסך הנעילה מפנות למודול `pam_sss` (של SSSD, להזדהות מול LDAP או Active Directory), אבל החבילה לא מותקנת. PAM מדלג על המודול וההזדהות המקומית עובדת. זו אזהרה, לא תקלה. אפשר להסיר אותה עם `apt install libpam-sss` או להוריד את השורה מ-`/etc/pam.d/`.

</details>

---

## 05. מה המשתמש עשה (שחזור פעילות)

<details dir="rtl">
<summary><b>ש21.</b> לפי פקודות ה-sudo, על איזה פרויקט המשתמש עבד?</summary>

סביבת **Linux משובץ על ARM** עם QEMU:

- הידור קרנל: `apt install gcc-arm-linux-gnueabi`, `libncurses-dev` (בשביל `make menuconfig`), `make install`.
- הרצת לוח וירטואלי:

<div dir="ltr">

```text
qemu-system-arm -M vexpress-a15 -m 512 -kernel .../linux-6.18.50/arch/arm/boot/zImage
  -dtb .../vexpress-v2p-ca15-tc1.dtb
  -append 'console=ttyAMA0,115200 ... root=/dev/nfs nfsroot=192.168.0.1:/home/liran/armsystem/outfs ip=192.168.0.2:...'
  -net tap -net nic
```

</div>

- מערכת הקבצים של הלוח עולה ברשת דרך **NFS**: `apt install nfs-kernel-server`, עריכת `/etc/exports`, `exportfs -ra`.
- דיבוג עם `gdb` ו-`strace`.

</details>

<details dir="rtl">
<summary><b>ש22.</b> בפקודת ה-QEMU, מה התפקיד של <code>root=/dev/nfs nfsroot=...</code> ושל <code>ip=...</code>?</summary>

אלה פרמטרים שמועברים לקרנל (kernel command line):

- `root=/dev/nfs` — מערכת הקבצים הראשית לא נמצאת על דיסק אלא ב-NFS.
- `nfsroot=192.168.0.1:/home/liran/armsystem/outfs` — שרת ה-NFS (המחשב המארח) והתיקייה שמשותפת.
- `ip=192.168.0.2:192.168.0.1:192.168.0.1:255.255.255.0:qemu:eth0` — הגדרת רשת סטטית, לפי הסדר: כתובת הלוח, השרת, ה-gateway, המסכה, ה-hostname והממשק.
- `-net tap` — הלוח מחובר לממשק `tap0` במארח, ולכן tshark מאזין על `tap0`.

היתרון: אפשר לשנות קבצים במארח ולראות אותם בלוח מיד, בלי לבנות image מחדש.

</details>

<details dir="rtl">
<summary><b>ש23.</b> אילו פקודות tshark הורצו? מה כל אחת עושה?</summary>

| פקודה | מה עושה |
|---|---|
| `tshark -i tap0` | לכידה חיה מהממשק של QEMU |
| `tshark -i tap0 -c 10 -w output/s1.pcap` | לכידת 10 חבילות לקובץ |
| `tshark -i ens33 -f 'tcp port 80' -a duration:8 -w /tmp/web.pcap` | לכידה עם capture filter על HTTP, עצירה אחרי 8 שניות |
| `tshark -r output/all -t d` | קריאת קובץ, הזמן מוצג כהפרש מהחבילה הקודמת (delta) |
| `tshark -V -r output/s1.pcap` | פענוח מלא של כל שכבות הפרוטוקול |
| `tshark -x -r output/s1.pcap` | הצגת תוכן החבילה ב-hex וב-ASCII |
| `tshark -r output/all -Y 'frame.number == 5608'` | display filter לחבילה אחת לפי מספר |

<div dir="ltr">

```bash
grep -o 'COMMAND=/usr/bin/tshark.*' log11 | sort | uniq -c | sort -rn
```

</div>

</details>

<details dir="rtl">
<summary><b>ש24.</b> בלוג יש <code>apt install htop</code>, אחר כך <code>apt remove htop</code> ו-<code>apt uninstall htop</code>. מה קרה?</summary>

`apt remove htop` מסיר את החבילה (קובצי ההגדרות נשארים; `apt purge` מוחק גם אותם). `apt uninstall` **אינה פקודה של apt** ונכשלה, אבל sudo רושם את הפקודה לפני שהיא רצה, ולכן היא בלוג.

זו נקודה חשובה: שורת `COMMAND=` של sudo מראה שהפקודה **הופעלה**, לא שהיא **הצליחה**. אותו דבר קרה עם `libsdl3*`.

</details>

---

## 06. שאלות תרגול

<details dir="rtl">
<summary><b>ת1.</b> כמה הודעות יש בכל חודש? באיזה חודש הכי פחות פעילות?</summary>

<div dir="ltr">

```bash
awk '$4 ~ /debian|mydeb/ {print $1}' log11 | uniq -c
```

</div>

| חודש | הודעות |
|---|---|
| מרץ | 3,946 |
| אפריל | 148 |
| מאי | 195 |
| יוני | 1,537 |
| יולי | 0 |
| אוגוסט | 1,938 |
| ספטמבר | 3,532 |
| אוקטובר | 5,003 |
| נובמבר | 4,261 |

**ביולי אין אף הודעה.** הפקודה לא מדפיסה חודש שאין בו שורות, ולכן צריך לשים לב שהוא חסר. מבין החודשים שמופיעים, הכי פחות פעילות באפריל (148 הודעות, כולן ב-9 באפריל).

הסינון `$4 ~ /debian|mydeb/` משאיר רק שורות לוג אמיתיות. בלעדיו נספרות גם שורות ההפרדה `-- Boot` ושורות ההמשך של stack traces.

</details>

<details dir="rtl">
<summary><b>ת2.</b> מצא את כל הפקודות שהורצו עם sudo מתוך <code>/mnt/hgfs</code>. על אילו פרויקטים מדובר?</summary>

<div dir="ltr">

```bash
grep -o 'PWD=/mnt/hgfs[^;]*; USER=[^;]*; COMMAND=.*' log11 \
  | sed 's/; USER=[^;]*; COMMAND=/ :: /' | sort | uniq -c
```

</div>

יש 4 פקודות, כולן מאותה תיקייה, `/mnt/hgfs/work/dotnetapps/MicckService/MicckService`:

| פעמים | פקודה |
|---|---|
| 2 | `systemctl restart pcscd` |
| 1 | `apt install pcscd pcsc-tools libccid` |
| 1 | `usermod -aG docker liran` |

מדובר בפרויקט אחד: **MicckService**, שירות ‎.NET שעובד מול **קורא כרטיסים חכמים** (smart card). `pcscd` הוא השירות שמנהל קוראי כרטיסים, ו-`libccid` הוא הדרייבר לקוראי USB. ההוספה לקבוצת docker מרמזת שהשירות רץ גם בקונטיינר.

</details>

<details dir="rtl">
<summary><b>ת3.</b> כמה זמן נמשך כל סשן?</summary>

<div dir="ltr">

```bash
awk 'BEGIN {b = 1}
     /^-- Boot/ {b++; next}
     $4 ~ /debian|mydeb/ {
         if (!(b in first)) first[b] = $1" "$2" "$3
         last[b] = $1" "$2" "$3
     }
     END {for (i = 1; i <= b; i++) print i, first[i], "->", last[i]}' log11
```

</div>

| boot | התחלה | סוף |
|---|---|---|
| 1 | Mar 16 10:09 | Mar 16 10:37 |
| 2 | Mar 16 10:38 | Mar 17 08:11 |
| 3 | Mar 17 08:12 | Mar 17 08:22 |
| 4 | Mar 17 08:22 | Mar 17 09:02 |
| 5 | Mar 17 09:03 | Mar 18 04:38 |
| 6 | Mar 18 04:38 | Mar 18 05:30 |
| 7 | Mar 18 05:31 | May 25 02:17 |
| 8 | Jun 03 02:25 | Jun 09 07:22 |
| 9 | Jun 16 07:01 | Jun 16 08:27 |
| 10 | Jun 16 08:28 | Aug 12 15:30 |
| 11 | Aug 12 15:30 | Sep 08 08:54 |
| 12 | Sep 08 08:55 | Sep 22 02:03 |
| 13 | Oct 14 05:40 | Nov 04 07:00 |
| 14 | Nov 04 11:42 | Nov 24 06:41 |
| 15 | Nov 24 06:41 | Nov 29 00:21 |

**זו לא כמות הזמן שהמכונה פעלה.** boot 7, למשל, "נמשך" יותר מחודשיים ויש בו רק 1,114 הודעות. מכונה וירטואלית של VMware מושהית (suspend) כשסוגרים אותה, וחוזרת לאותו boot בפעם הבאה. לכן ההפרש בין השורה הראשונה לאחרונה כולל גם את כל הזמן שהמכונה הייתה מושהית.

הסשנים הקצרים באמת הם 1, 3, 4 ו-6 (בין 10 ל-50 דקות), כולם ב-16 עד 18 במרץ, בזמן ההתקנה הראשונה (VMware Tools, sudo, כונן CD).

</details>

<details dir="rtl">
<summary><b>ת4.</b> איזה שירות של systemd צרך הכי הרבה זיכרון?</summary>

systemd כותב שורת סיכום כשיחידה נעצרת, למשל `Consumed 2h 5min CPU time, 8.3G memory peak`. מחלצים את השיא, ממירים G ל-M כדי שהמיון יהיה נכון, וממיינים:

<div dir="ltr">

```bash
grep -o '[^ ]*: Consumed .*memory peak' log11 \
  | sed -E 's/^([^:]*): .* ([0-9.]+)([MG]) memory peak/\2 \3 \1/' \
  | awk '{v = $1; if ($2 == "G") v *= 1024; print v, $1 $2, $3}' \
  | sort -rn | head -5
```

</div>

| שיא זיכרון | יחידה | מתי נעצרה |
|---|---|---|
| 12.1G | `app.slice` | Sep 08 08:54 |
| 11.9G | `app.slice` | Sep 08 08:54 |
| 8.3G | `app-org.kde.konsole@0406f4956d....service` | Sep 22 02:03 |
| 7.6G | `app-org.kde.konsole-2085.scope` | Sep 22 02:03 |
| 7.4G | `app-org.kde.konsole-1989.scope` | Sep 22 02:03 |

`app.slice` הוא לא שירות אלא **קבוצה** (cgroup) שמכילה את כל האפליקציות של המשתמש, ולכן הוא גבוה תמיד. השירות הבודד שצרך הכי הרבה הוא **Konsole, עם 8.3G**.

הטרמינל עצמו לא צורך 8GB. systemd סופר את כל התהליכים שבתוך ה-cgroup, כולל כל מה שהורץ מתוך הטרמינל. ב-boot 12 (8 עד 22 בספטמבר) כנראה רץ שם משהו כבד, כמו הידור של קרנל או QEMU.

</details>

<details dir="rtl">
<summary><b>ת5.</b> כתוב סקריפט awk שמדפיס לכל boot את מספר ההודעות שלו.</summary>

<div dir="ltr">

```bash
awk 'BEGIN {b = 1}
     /^-- Boot/ {b++; next}
     $4 ~ /debian|mydeb/ {n[b]++}
     END {for (i = 1; i <= b; i++) print "boot " i ": " n[i]}' log11
```

</div>

- `BEGIN {b = 1}` — לפני השורה הראשונה מתחילים ב-boot 1, כי אין לפניו שורת הפרדה.
- `/^-- Boot/ {b++; next}` — כל שורת הפרדה מקדמת את המונה, ו-`next` מדלג עליה כדי שלא תיספר כהודעה.
- `n[b]++` — מערך אסוציאטיבי עם מונה לכל boot.
- `END` — מדפיס בסוף, לפי הסדר. לולאה עם `for (i in n)` הייתה מדפיסה בסדר לא מוגדר.

| boot | הודעות | boot | הודעות |
|---|---|---|---|
| 1 | 500 | 9 | 570 |
| 2 | 536 | 10 | 1,166 |
| 3 | 544 | 11 | 2,525 |
| 4 | 522 | 12 | 2,337 |
| 5 | 577 | 13 | **5,488** |
| 6 | 496 | 14 | 2,954 |
| 7 | 1,114 | 15 | 822 |
| 8 | 409 | | |

הכי הרבה הודעות ב-boot 13 (14 באוקטובר עד 4 בנובמבר). זה ה-boot שבו Konsole קרס, ושבו יש את ההצפה של 29 באוקטובר.

</details>

</div>
