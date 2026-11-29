<div dir="rtl" align="right">

# ‏בנק שאלות לראיונות — לינוקס, Bash ודיאגנוסטיקה

‏אוסף שאלות ותשובות להכנה לראיון או להעברת ראיון טכני. לחצו על שאלה כדי לפתוח את התשובה. חמישה תחומים, מהבסיס ועד כלים מתקדמים.

---

## ‏01. לינוקס בסיסי

_‏הרשאות, מערכת קבצים, תהליכים ופקודות יומיום. מתאים לבדיקת הבנה בסיסית של המערכת._

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> מה המשמעות של הרשאות <code>rwx</code> וכיצד קוראים ערך כמו <code>755</code>?</summary>

‏כל קובץ נושא שלוש קבוצות הרשאות: **בעלים (user)**, **קבוצה (group)** ו**אחרים (others)**. בכל קבוצה: `r`=קריאה (4), `w`=כתיבה (2), `x`=הרצה/כניסה לתיקייה (1).

‏`755` = בעלים `rwx` (7=4+2+1), קבוצה `r-x` (5), אחרים `r-x` (5). משנים עם `chmod 755 file` או `chmod u+x file`.

‏**על תיקייה:** `x` פירושו הרשאת כניסה/מעבר דרכה, לא הרצה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> מה ההבדל בין קישור קשיח (hard link) לקישור סימבולי (symlink)?</summary>

- ‏**Hard link** — רשומה נוספת שמצביעה לאותו inode. מחיקת השם המקורי לא פוגעת בנתונים כל עוד קיים קישור נוסף. לא חוצה מערכות קבצים ולא חל על תיקיות.
- ‏**Symlink** — קובץ קטן שמכיל נתיב ליעד. יכול להצביע לתיקיות ולחצות מערכות קבצים, אך "נשבר" אם היעד נמחק.

<div dir="ltr" align="left">

```bash
ln  target hardlink      # hard link
ln -s target symlink     # symbolic link
ls -li                   # מציג inode + ספירת קישורים
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> מה עושה <code>chmod</code> לעומת <code>chown</code>?</summary>

‏`chmod` משנה את **ההרשאות** של קובץ. `chown` משנה את **הבעלות** (משתמש ו/או קבוצה).

<div dir="ltr" align="left">

```bash
chmod 640 report.txt
chown user:group report.txt
chown -R user /var/app      # רקורסיבי
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> איך בודקים כמה מקום פנוי יש בדיסק ומה תופס מקום?</summary>

<div dir="ltr" align="left">

```bash
df -h                 # שטח פנוי לפי מערכת קבצים
du -sh /var/*         # גודל כל תיקייה
du -sh * | sort -rh | head  # הכי גדולים למעלה
```

</div>

‏`df` = disk free (רמת ה-filesystem), `du` = disk usage (רמת קבצים/תיקיות).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> מהי מערכת הקבצים של לינוקס? מה שמורים ב-<code>/etc</code>, <code>/var</code>, <code>/tmp</code>, <code>/proc</code>?</summary>

- ‏`/etc` — קבצי תצורה (configuration).
- ‏`/var` — נתונים משתנים: לוגים (`/var/log`), תורים, מטמון.
- ‏`/tmp` — קבצים זמניים, נמחק לרוב באתחול.
- ‏`/proc` — מערכת קבצים וירטואלית עם מידע על הקרנל ועל תהליכים חיים.
- ‏`/home` — תיקיות בית, `/bin`,`/usr/bin` — תוכנות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> מה ההבדל בין <code>sudo</code> ל-<code>su</code>?</summary>

‏`su` פותח shell חדש בזהות משתמש אחר (ברירת מחדל root) ודורש את **הסיסמה של אותו משתמש**. `sudo` מריץ פקודה בודדת כ-root (או משתמש אחר) ודורש את **הסיסמה של עצמך**, לפי הרשאות ב-`/etc/sudoers`. `sudo` עדיף: מתועד בלוג, מצומצם לפקודה, ולא חושף את סיסמת ה-root.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> איך מוצאים קבצים במערכת? הבדל בין <code>find</code> ל-<code>locate</code>?</summary>

<div dir="ltr" align="left">

```bash
find /var -name "*.log" -mtime -1      # שונו ביממה האחרונה
find . -type f -size +100M            # גדולים מ-100MB
find /tmp -type f -mmin -10 -delete   # חיפוש + פעולה
locate nginx.conf                     # מהיר, מתוך אינדקס
```

</div>

‏`find` סורק בזמן אמת ומדויק; `locate` מהיר אך מסתמך על מסד נתונים (`updatedb`) שעלול להיות לא מעודכן.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> מהם stdin, stdout, stderr ומה המספרים שלהם?</summary>

- ‏`0` stdin — קלט
- ‏`1` stdout — פלט רגיל
- ‏`2` stderr — פלט שגיאות

<div dir="ltr" align="left">

```bash
cmd > out.txt 2> err.txt   # הפרדה
cmd > all.txt 2>&1          # איחוד שגיאות לפלט
cmd 2>/dev/null             # השתקת שגיאות
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> איך מציגים ומנהלים תהליכים? מה ההבדל בין <code>kill</code>, <code>kill -9</code> ו-<code>SIGTERM</code>?</summary>

<div dir="ltr" align="left">

```bash
ps aux | grep nginx
top / htop
kill  1234     # SIGTERM (15) — בקשה מנומסת לסיום
kill -9 1234   # SIGKILL — סיום כפוי, לא ניתן להתעלם
```

</div>

‏`SIGTERM` מאפשר לתהליך לסגור משאבים בצורה מסודרת; `SIGKILL` הורג מיד ללא ניקוי — להשתמש כמוצא אחרון.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> מה עושה <code>grep</code> ומהם <code>-i</code>, <code>-r</code>, <code>-v</code>, <code>-E</code>?</summary>

<div dir="ltr" align="left">

```bash
grep -i error log        # לא תלוי אותיות גדולות/קטנות
grep -r "TODO" src/      # רקורסיבי בתיקייה
grep -v "^#" conf        # הפוך — שורות ללא התאמה
grep -E "warn|error" log # regex מורחב
grep -c pattern file     # ספירת התאמות
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש11.</b> איך בודקים מי מחובר למערכת ואיזה משתמש אתה כרגע?</summary>

<div dir="ltr" align="left">

```bash
whoami        # שם המשתמש הנוכחי
id            # UID, GID, קבוצות
who / w       # מי מחובר כעת
last          # היסטוריית התחברויות
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש12.</b> מה ההבדל בין משתני סביבה (environment) למשתני shell? איך מגדירים?</summary>

‏משתנה shell קיים רק ב-shell הנוכחי. משתנה סביבה מיוצא (`export`) ומועבר לתהליכי בן.

<div dir="ltr" align="left">

```bash
NAME=value          # shell variable
export NAME=value   # environment variable
env                 # הצגת כל משתני הסביבה
echo $PATH
```

</div>

‏הגדרה קבועה: `~/.bashrc` / `~/.profile`.

</details>

---

## ‏02. Bash — כתיבת סקריפטים

_‏משתנים, לולאות, תנאים, פונקציות ופרקטיקות בטוחות לכתיבת סקריפטים._

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> מהו shebang ולמה הוא חשוב?</summary>

‏השורה הראשונה `#!/bin/bash` (או `#!/usr/bin/env bash`) מציינת איזה מפענח יריץ את הסקריפט. בלעדיה הסקריפט ירוץ ב-shell ברירת המחדל וייתכנו הבדלי התנהגות (למשל `sh` מול `bash`).

<div dir="ltr" align="left">

```bash
#!/usr/bin/env bash   # נייד יותר — מוצא את bash ב-PATH
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> מה ההבדל בין <code>"$var"</code>, <code>'$var'</code> ו-<code>$var</code>?</summary>

- ‏**מרכאות כפולות** `"$var"` — מרחיבות משתנים אך שומרות על רווחים (הכי בטוח).
- ‏**מרכאות בודדות** `'$var'` — מילולי לגמרי, בלי הרחבה.
- ‏**ללא מרכאות** `$var` — מסוכן: word splitting ו-globbing, שובר ערכים עם רווחים.

‏כלל זהב: **תמיד לעטוף משתנים במרכאות כפולות** אלא אם יש סיבה טובה אחרת.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> מה המשמעות של <code>set -euo pipefail</code>?</summary>

- ‏`-e` — יציאה מיידית אם פקודה נכשלת.
- ‏`-u` — שגיאה בשימוש במשתנה לא מוגדר.
- ‏`-o pipefail` — ה-pipeline נכשל אם כל פקודה בו נכשלת, לא רק האחרונה.

‏זו ה"חגורת בטיחות" הסטנדרטית בראש כל סקריפט רציני.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> כתוב לולאה שעוברת על כל קבצי <code>.log</code> בתיקייה.</summary>

<div dir="ltr" align="left">

```bash
for f in /var/log/*.log; do
  echo "Processing: $f"
  wc -l "$f"
done
```

</div>

‏קריאת קובץ שורה-שורה בבטחה:

<div dir="ltr" align="left">

```bash
while IFS= read -r line; do
  echo "$line"
done < input.txt
```

</div>

‏`IFS=` ו-`-r` מונעים חיתוך רווחים ופרשנות backslash.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> מה ההבדל בין <code>[ ]</code>, <code>[[ ]]</code> ו-<code>(( ))</code>?</summary>

- ‏`[ ]` — test קלאסי (POSIX), דורש זהירות עם מרכאות.
- ‏`[[ ]]` — גרסת bash משופרת: תומך ב-`&&`, `||`, `=~` (regex), בטוח יותר.
- ‏`(( ))` — חישוב אריתמטי.

<div dir="ltr" align="left">

```bash
if [[ "$x" == a* ]]; then ... fi
if (( count > 10 )); then ... fi
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> מהם <code>$?</code>, <code>$#</code>, <code>$@</code>, <code>$0</code>, <code>$1</code>?</summary>

- ‏`$?` — קוד היציאה של הפקודה האחרונה (0=הצלחה).
- ‏`$#` — מספר הארגומנטים.
- ‏`"$@"` — כל הארגומנטים, כל אחד כמחרוזת נפרדת.
- ‏`$0` — שם הסקריפט; `$1`,`$2` — ארגומנטים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> איך כותבים פונקציה ומחזירים ממנה ערך?</summary>

<div dir="ltr" align="left">

```bash
greet() {
  local name="$1"
  echo "Hello, $name"      # "החזרת" ערך דרך stdout
}
result="$(greet World)"    # לכידה

is_even() {
  (( $1 % 2 == 0 ))        # return דרך קוד יציאה
}
if is_even 4; then echo "even"; fi
```

</div>

‏`return` מחזיר רק קוד יציאה (0–255), לא מחרוזת. ערכים מחזירים ב-`echo` + command substitution.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> מה ההבדל בין <code>$(cmd)</code> ל-backticks, ומה עדיף?</summary>

‏שניהם מבצעים command substitution. `$(...)` עדיף: קריא יותר, ניתן לקינון בקלות, ופחות בעיות עם escaping.

<div dir="ltr" align="left">

```bash
files="$(ls /tmp)"
nested="$(echo "$(date)")"
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> איך בודקים אם קובץ/תיקייה קיימים בסקריפט?</summary>

<div dir="ltr" align="left">

```bash
[[ -f "$file" ]]   # קובץ רגיל קיים
[[ -d "$dir" ]]    # תיקייה קיימת
[[ -e "$path" ]]   # קיים (כל סוג)
[[ -r "$f" ]]      # קריא
[[ -s "$f" ]]      # קיים ולא ריק
[[ -z "$v" ]]      # מחרוזת ריקה
[[ -n "$v" ]]      # מחרוזת לא ריקה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> מהו <code>trap</code> ומתי משתמשים בו?</summary>

‏`trap` תופס סיגנלים או אירועי יציאה כדי לבצע ניקוי (מחיקת קבצים זמניים, שחרור lock).

<div dir="ltr" align="left">

```bash
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT     # ניקוי בכל יציאה
trap 'echo "interrupted"; exit 1' INT TERM
```

</div>

</details>

---

## ‏03. דיאגנוסטיקה של המערכת

_‏מה לעשות כשמשהו נתקע, איטי או קורס — CPU, זיכרון, דיסק, רשת ולוגים._

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> השרת איטי. מה הצעדים הראשונים לאבחון?</summary>

‏גישה שיטתית — לבדוק את ארבעת המשאבים העיקריים:

- ‏**CPU:** `top` / `htop` — load average, תהליכים שאוכלים מעבד.
- ‏**זיכרון:** `free -h` — האם יש swapping.
- ‏**דיסק I/O:** `iostat -x 1`, `iotop` — האם הדיסק רווי.
- ‏**רשת:** `ss -s`, `iftop`.

‏ואז לצלול ללוגים: `dmesg`, `journalctl -xe`, `/var/log/`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> מה המשמעות של load average ב-<code>top</code>? מתי הוא "גבוה"?</summary>

‏שלושת המספרים הם ממוצע תהליכים שרצים או ממתינים (כולל המתנה ל-I/O) ל-1, 5 ו-15 דקות. מנורמלים למספר הליבות: **load של 4 על מערכת עם 4 ליבות = ניצול מלא (1.0 לליבה)**. מעל מספר הליבות — יש תור והמערכת עמוסה.

<div dir="ltr" align="left">

```bash
nproc        # מספר הליבות
uptime       # load average בקצרה
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> איך בודקים צריכת זיכרון ומה זה swap? מה אומר <code>free -h</code>?</summary>

<div dir="ltr" align="left">

```bash
free -h
#        total  used  free  shared  buff/cache  available
```

</div>

‏העמודה החשובה היא **available** — כמה זיכרון זמין בפועל לאפליקציות (כולל שחרור cache). `buff/cache` הוא לרוב "טוב" — לינוקס משתמש בזיכרון פנוי למטמון. אם `swap` בשימוש כבד — המערכת חסרת RAM וביצועים נפגעים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> איך מוצאים איזה תהליך תופס פורט מסוים?</summary>

<div dir="ltr" align="left">

```bash
ss -tulpn | grep :80       # מודרני, מהיר
lsof -i :80                # אילו תהליכים על הפורט
netstat -tulpn | grep :80  # ישן יותר
```

</div>

‏`-t` TCP, `-u` UDP, `-l` listening, `-p` process, `-n` מספרים במקום שמות.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> איך בודקים חיבוריות רשת ואיפה "נשברת" הדרך ליעד?</summary>

<div dir="ltr" align="left">

```bash
ping -c4 8.8.8.8          # קישוריות בסיסית
traceroute example.com    # איפה בדרך זה נתקע
mtr example.com           # traceroute + ping רציף
dig example.com           # בדיקת DNS
curl -v https://host      # בדיקת HTTP/TLS מפורטת
```

</div>

‏סדר אבחון טוב: קישוריות (ping) → שם (dig) → נתיב (traceroute) → שכבת אפליקציה (curl).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> כיצד צופים בלוגים בזמן אמת ומחפשים בהם?</summary>

<div dir="ltr" align="left">

```bash
tail -f /var/log/syslog           # מעקב חי
tail -n 100 app.log               # 100 שורות אחרונות
journalctl -u nginx -f            # לוג של שירות systemd
journalctl --since "10 min ago"
grep -i error app.log | tail
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> "No space left on device" אבל <code>df</code> מראה מקום פנוי. מה קורה?</summary>

‏שני חשודים נפוצים:

- ‏**אוזל ה-inodes** (הרבה קבצים קטנים) — לבדוק עם `df -i`.
- ‏**קובץ שנמחק אך עדיין פתוח** ע"י תהליך — השטח לא משוחרר עד שהתהליך נסגר. לבדוק עם `lsof | grep deleted`.

<div dir="ltr" align="left">

```bash
df -i                     # ניצול inodes
lsof +L1                  # קבצים מחוקים שעדיין פתוחים
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> איך בודקים אם שירות (service) רץ ואיך מפעילים/מפסיקים אותו?</summary>

<div dir="ltr" align="left">

```bash
systemctl status nginx
systemctl start|stop|restart nginx
systemctl enable nginx     # הפעלה אוטומטית באתחול
systemctl is-active nginx
journalctl -u nginx
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> כיצד תאבחן תהליך שתקוע או צורך CPU גבוה?</summary>

<div dir="ltr" align="left">

```bash
top -o %CPU               # מיון לפי CPU
ps -eo pid,ppid,%cpu,%mem,cmd --sort=-%cpu | head
strace -p <pid>            # באילו קריאות מערכת הוא תקוע
cat /proc/<pid>/status
```

</div>

‏`strace` מראה אם התהליך תקוע בהמתנה ל-I/O, ל-lock או ל-syscall מסוים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש10.</b> מהו OOM Killer וכיצד יודעים שהוא הרג תהליך?</summary>

‏כש-RAM אוזל לחלוטין, הקרנל מפעיל את **Out-Of-Memory Killer** שהורג תהליך כדי לשחרר זיכרון. הראיות נמצאות ב-kernel log:

<div dir="ltr" align="left">

```bash
dmesg | grep -i "killed process"
journalctl -k | grep -i oom
```

</div>

‏פתרונות: להוסיף RAM/swap, להגביל צריכה (cgroups/limits), או לתקן דליפת זיכרון.

</details>

---

## 04. sed / awk

_‏עיבוד טקסט שורה-שורה: החלפות, סינון, חילוץ שדות וצבירה._

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> מה ההבדל המהותי בין <code>sed</code> ל-<code>awk</code>?</summary>

- ‏**sed** — stream editor להחלפות ועריכות טקסט פשוטות (חפש-החלף, מחיקת שורות).
- ‏**awk** — שפת עיבוד מבוססת-שדות, חזקה יותר: מפצלת שורה לעמודות, תומכת במשתנים, תנאים, חישובים וצבירה.

‏כלל אצבע: החלפת מחרוזת → sed; עבודה עם עמודות/חישוב → awk.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> כיצד מבצעים חפש-והחלף עם <code>sed</code>, כולל במקום (in-place)?</summary>

<div dir="ltr" align="left">

```bash
sed 's/old/new/'  file       # החלפה ראשונה בכל שורה
sed 's/old/new/g' file       # כל המופעים (global)
sed 's/old/new/gi' file      # גם ללא תלות אותיות
sed -i 's/old/new/g' file    # עריכה בקובץ עצמו
sed -i.bak 's/old/new/g' f   # עם גיבוי f.bak
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> איך מוחקים או מדפיסים שורות מסוימות ב-<code>sed</code>?</summary>

<div dir="ltr" align="left">

```bash
sed '3d' file           # מחיקת שורה 3
sed '2,5d' file         # מחיקת שורות 2–5
sed '/^#/d' file        # מחיקת שורות הערה
sed '/^$/d' file        # מחיקת שורות ריקות
sed -n '10,20p' file    # הדפסת שורות 10–20 בלבד
```

</div>

‏`-n` מכבה הדפסה אוטומטית; `p` מדפיס במפורש.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> איך מחלצים עמודה מסוימת עם <code>awk</code>? מה הם <code>$1</code>, <code>$NF</code>?</summary>

<div dir="ltr" align="left">

```bash
awk '{print $1}' file        # עמודה ראשונה
awk '{print $1, $3}' file    # עמודות 1 ו-3
awk '{print $NF}' file       # העמודה האחרונה
awk '{print NF}' file        # מספר העמודות בשורה
```

</div>

‏`$0`=כל השורה, `NF`=מספר השדות, `NR`=מספר השורה הנוכחית.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> איך משנים את מפריד השדות (delimiter) ב-<code>awk</code>, למשל ל-CSV?</summary>

<div dir="ltr" align="left">

```bash
awk -F',' '{print $2}' data.csv      # מפריד פסיק
awk -F':' '{print $1}' /etc/passwd   # שמות משתמשים
awk 'BEGIN{FS=":"; OFS="|"} {print $1,$3}' /etc/passwd
```

</div>

‏`FS`=מפריד קלט, `OFS`=מפריד פלט.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> איך מסננים שורות לפי תנאי ב-<code>awk</code>?</summary>

<div dir="ltr" align="left">

```bash
awk '$3 > 100' file                 # עמודה 3 גדולה מ-100
awk '/error/ {print $0}' log        # שורות עם "error"
awk '$1=="GET" {print $7}' access   # לפי ערך שדה
awk 'NR > 1' file                   # דילוג על שורת כותרת
awk 'length($0) > 80' file          # שורות ארוכות
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> איך סוכמים עמודה או מחשבים ממוצע עם <code>awk</code>?</summary>

<div dir="ltr" align="left">

```bash
awk '{sum += $1} END {print sum}' file
awk '{sum += $1} END {print sum/NR}' file   # ממוצע
awk '{print; total += $2} END {print "Total:", total}' file
```

</div>

‏`BEGIN` רץ לפני השורות, `END` אחרי כולן — מקום טבעי להדפסת סיכומים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> איך סופרים ערכים ייחודיים ותדירות (word/IP count) עם <code>awk</code>?</summary>

<div dir="ltr" align="left">

```bash
awk '{count[$1]++} END {for (ip in count) print count[ip], ip}' access.log \
  | sort -rn | head
```

</div>

‏מערכים אסוציאטיביים הם הכוח של awk: מפתח = הערך, הערך = מונה. דפוס קלאסי לניתוח לוגים (ה-IP-ים שהכי הרבה פנו).

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> דוגמה מעשית: מהלוג חלץ את כל ה-IP שהחזירו שגיאת 404.</summary>

<div dir="ltr" align="left">

```bash
# פורמט access log סטנדרטי: IP בעמודה 1, קוד סטטוס בעמודה 9
awk '$9 == 404 {print $1}' access.log | sort | uniq -c | sort -rn
```

</div>

‏זה משלב awk (סינון + חילוץ שדה) עם `sort | uniq -c` לספירה — תרגיל ראיון נפוץ מאוד.

</details>

---

## ‏05. tshark — ניתוח תעבורת רשת

_‏ה-CLI של Wireshark: לכידה, פילטרים, חילוץ שדות וניתוח תעבורה מתוך הטרמינל._

<details dir="rtl" align="right">
<summary>‏<b>ש1.</b> מהו <code>tshark</code> וכיצד הוא קשור ל-Wireshark ו-<code>tcpdump</code>?</summary>

‏`tshark` הוא **גרסת שורת הפקודה של Wireshark** — אותו מנוע פענוח פרוטוקולים (dissectors), ללא ממשק גרפי. לעומת `tcpdump` הוא מבין הרבה יותר פרוטוקולים ברמת האפליקציה ומאפשר display filters עשירים. מתאים לשרתים ללא GUI ולאוטומציה בסקריפטים.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש2.</b> איך מתחילים לכידה בסיסית על ממשק מסוים?</summary>

<div dir="ltr" align="left">

```bash
tshark -D                 # רשימת ממשקים זמינים
tshark -i eth0            # לכידה חיה על eth0
tshark -i eth0 -c 100     # עצירה אחרי 100 חבילות
tshark -i eth0 -w cap.pcap # כתיבה לקובץ
```

</div>

‏לכידה דורשת לרוב הרשאות root או חברות בקבוצת `wireshark`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש3.</b> מה ההבדל בין capture filter (<code>-f</code>) ל-display filter (<code>-Y</code>)?</summary>

- ‏**Capture filter** (`-f`, תחביר BPF כמו tcpdump) — מסנן *לפני* הלכידה; חבילות שלא עוברות לא נשמרות כלל. יעיל לתעבורה גבוהה.
- ‏**Display filter** (`-Y`, תחביר Wireshark) — מסנן *אחרי* הלכידה/בעת הצגה; עשיר וגמיש הרבה יותר.

<div dir="ltr" align="left">

```bash
tshark -i eth0 -f "tcp port 443"      # capture (BPF)
tshark -r cap.pcap -Y "http.response.code == 404"  # display
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש4.</b> איך קוראים קובץ pcap קיים ומסננים אותו?</summary>

<div dir="ltr" align="left">

```bash
tshark -r capture.pcap
tshark -r capture.pcap -Y "ip.addr == 10.0.0.5"
tshark -r capture.pcap -Y "dns"
tshark -r capture.pcap -Y "tcp.flags.syn == 1 && tcp.flags.ack == 0"
```

</div>

‏`-r` קורא מקובץ במקום מלכידה חיה — שימושי לניתוח offline.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש5.</b> איך מחלצים שדות ספציפיים לפלט מסודר (למשל IP מקור ויעד)?</summary>

<div dir="ltr" align="left">

```bash
tshark -r cap.pcap -T fields \
  -e frame.time -e ip.src -e ip.dst -e tcp.dstport \
  -E header=y -E separator=,
```

</div>

‏`-T fields` + `-e` (שדה לכל אחד) מפיקים פלט דמוי-CSV קל לעיבוד עם awk או טעינה לכלי אחר. `-E separator=,` קובע מפריד.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש6.</b> איך מסננים לפי פרוטוקול או כתובת/פורט?</summary>

<div dir="ltr" align="left">

```bash
tshark -r cap.pcap -Y "http"
tshark -r cap.pcap -Y "tls.handshake.type == 1"   # Client Hello
tshark -r cap.pcap -Y "ip.src == 192.168.1.10"
tshark -r cap.pcap -Y "tcp.port == 22"
tshark -r cap.pcap -Y "dns.qry.name contains \"example\""
```

</div>

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש7.</b> איך מפיקים סטטיסטיקות עם <code>-z</code> (למשל פרוטוקולים או שיחות)?</summary>

<div dir="ltr" align="left">

```bash
tshark -r cap.pcap -q -z io,phs            # היררכיית פרוטוקולים
tshark -r cap.pcap -q -z conv,tcp          # שיחות TCP
tshark -r cap.pcap -q -z endpoints,ip      # סיכום לפי IP
tshark -r cap.pcap -q -z http,tree         # סטטיסטיקת HTTP
```

</div>

‏`-q` משתיק פלט חבילות כדי שיודפס רק הדוח.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש8.</b> כיצד תזהה handshake של TCP (SYN/SYN-ACK/ACK) ב-tshark?</summary>

<div dir="ltr" align="left">

```bash
tshark -r cap.pcap -Y "tcp.flags.syn == 1"
# SYN בלבד (בקשת חיבור):
tshark -r cap.pcap -Y "tcp.flags.syn==1 && tcp.flags.ack==0"
# איפוסים — יכולים להעיד על פורט סגור:
tshark -r cap.pcap -Y "tcp.flags.reset == 1"
```

</div>

‏שימושי לאבחון בעיות חיבור: לראות אם ה-SYN יוצא, אם חוזר SYN-ACK, או אם מתקבל RST.

</details>

<details dir="rtl" align="right">
<summary>‏<b>ש9.</b> תרחיש: שאילתות DNS איטיות. איך תשתמש ב-tshark כדי לחקור?</summary>

<div dir="ltr" align="left">

```bash
# לכידת כל תעבורת DNS עם חותמות זמן
tshark -i eth0 -f "udp port 53" -T fields \
  -e frame.time_relative -e dns.qry.name -e dns.flags.response

# מקובץ: לזווג שאילתות לתשובות ולראות השהיות
tshark -r cap.pcap -Y "dns" -T fields \
  -e dns.id -e dns.time -e dns.qry.name
```

</div>

‏`dns.time` הוא שדה מחושב של Wireshark — הזמן בין שאילתה לתשובה, בדיוק מה שצריך כדי לאתר resolvers איטיים.

</details>

</div>
