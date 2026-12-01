<div dir="rtl" align="right">

# ‏דף תרגילים: סקריפטים בפייטון לניהול מערכת לינוקס

‏15 תרגילים של סקריפטים קצרים (20–60 שורות) למשימות אדמיניסטרציה יומיומיות: דיסק, משתמשים, קבצים, לוגים, תהליכים, שירותים ורשת. לכל תרגיל יש פתרון מלא שנפתח ונסגר, דוגמת פלט, והסבר לנקודות החשובות.

‏**דרישות:** Python 3.10 ומעלה (ב-Debian 12 יש 3.11), רק הספרייה הסטנדרטית — בלי `pip install`. כל הפתרונות נבדקו: הם רצו על קבצי `/proc` ו-`/etc` אמיתיים ממכונת Debian, על הלוג `log11`, ועל קבצי דוגמה. חלק מדוגמאות הפלט הן מהבדיקה, וחלק (תרגילים 1, 4, 6, 7, 12) ממחישות איך הפלט נראה בשרת רגיל.

---

## ‏00. לפני שמתחילים

<details dir="rtl" align="right">
<summary>‏<b>שלד של סקריפט</b> — כך נראה כל פתרון בדף</summary>

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""One line that says what the script does (argparse shows it in --help)."""
import argparse
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path")
    p.add_argument("--threshold", type=int, default=80)
    args = p.parse_args()
    ...
    sys.exit(0)                 # 0 = OK, anything else = a problem


if __name__ == "__main__":
    main()
```

</div>

- ‏**`#!/usr/bin/env python3`** — השורה הראשונה. אחרי `chmod +x script.py` מריצים `./script.py`, בלי לכתוב `python3`.
- ‏**`argparse`** — פרמטרים, ברירות מחדל ו-`--help` בחינם. אף פעם לא `sys.argv[1]` ישירות.
- ‏**`if __name__ == "__main__"`** — הקוד רץ רק כשמריצים את הקובץ, ולא כשעושים לו `import`. כך אפשר לבדוק את הפונקציות בנפרד.
- **קוד יציאה** — `sys.exit(1)` כשיש בעיה. ‏cron, ‏systemd, Ansible ו-`&&` ב-bash מחליטים לפי הקוד, לא לפי הטקסט.

</details>

<details dir="rtl" align="right">
<summary>‏<b>חמישה כללים</b> לסקריפטים של אדמין</summary>

1. ‏**הרצת פקודות:** `subprocess.run(["systemctl", "is-active", unit], capture_output=True, text=True)` — רשימה, לא מחרוזת. **לא** `os.system`, ולא `shell=True` עם קלט מבחוץ: שם משתמש כמו `x; rm -rf /` יורץ כפקודה.
2. **קבצים מ-`/proc` ו-`/etc`:** כמעט כל מה ש-`free`, ‏`df`, ‏`ps` ו-`id` מראים, נקרא מקבצי טקסט. פייטון קורא אותם ישירות, בלי להריץ את הפקודה ולפרק את הפלט שלה.
3. ‏**שגיאות צפויות:** תהליך שנעלם בזמן הקריאה, קובץ בלי הרשאה, שרת שלא עונה. תופסים את השגיאה **הספציפית** (`FileNotFoundError`, `PermissionError`) וממשיכים — לא `except:` ריק שמסתיר הכל.
4. ‏**פעולות הרסניות:** כברירת מחדל הסקריפט רק מראה מה הוא **היה** עושה (dry run). הוא מבצע רק עם דגל מפורש, כמו `--delete` או `--apply`.
5. ‏**ניתן לבדיקה:** נתיב כמו `/proc` או `/etc/passwd` הוא פרמטר עם ברירת מחדל (`--proc`, `--passwd`). כך בודקים על עותק, במחשב אחר, או בתוך מכולה.

</details>

---

## ‏01. מערכת

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 1.</b> <code>disk_check.py</code> — התראה על דיסק מלא</summary>

‏**המשימה:** סקריפט שעובר על כל מערכות הקבצים האמיתיות, ומסמן כל אחת שמלאה יותר מאחוז נתון.

- ‏רשימת נקודות העגינה מ-`/proc/mounts`. דלגו על מערכות קבצים וירטואליות (`proc`, `sysfs`, `tmpfs`, `cgroup2` ...).
- ‏לכל אחת: אחוז מלא ומקום פנוי ב-GiB, בעזרת `shutil.disk_usage`.
- ‏`-t/--threshold` (ברירת מחדל 80). אפשר גם לתת נקודות עגינה ידנית.
- ‏קוד יציאה 1 אם יש לפחות אחת מעל הסף.

‏**רמז:** האחוז צריך להיות זהה ל-`Use%` של `df`. בדקו את עצמכם מולו.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Warn about filesystems that are fuller than a threshold (like df, without the noise)."""
import argparse
import shutil
import sys

PSEUDO = {"proc", "sysfs", "devtmpfs", "devpts", "tmpfs", "cgroup", "cgroup2", "overlay", "squashfs",
          "securityfs", "pstore", "bpf", "debugfs", "tracefs", "mqueue", "hugetlbfs", "configfs",
          "fusectl", "autofs", "binfmt_misc", "ramfs", "rpc_pipefs", "nsfs", "efivarfs", "rootfs"}


def real_mounts(mounts_file="/proc/mounts"):
    seen = set()
    with open(mounts_file) as f:
        for line in f:
            fields = line.split()
            if len(fields) < 3 or fields[2] in PSEUDO:
                continue
            mnt = fields[1].replace("\\040", " ")      # a space is written as \040
            if mnt not in seen:
                seen.add(mnt)
                yield mnt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-t", "--threshold", type=int, default=80, help="alert at this percent (default 80)")
    p.add_argument("--mounts", default="/proc/mounts")
    p.add_argument("paths", nargs="*", help="mount points to check (default: all real ones)")
    args = p.parse_args()

    over = 0
    for mnt in args.paths or real_mounts(args.mounts):
        u = shutil.disk_usage(mnt)
        if u.total == 0:
            continue
        pct = u.used * 100 / (u.used + u.free)       # the same formula as Use% in df
        bad = pct >= args.threshold
        over += bad
        print(f"{'!!' if bad else 'ok'}  {pct:5.1f}%  {u.free / 2**30:8.1f} GiB free  {mnt}")
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./disk_check.py -t 85
ok   41.2%     27.3 GiB free  /
!!   91.7%      3.9 GiB free  /var
ok    8.0%    412.0 GiB free  /home
$ echo $?
1
```

</div>

- **הנוסחה:** `used / (used + free)`, ולא `used / total`. ב-ext4 שמורים 5% מהבלוקים ל-root. ‏`free` של `shutil` הוא מה שמשתמש רגיל יכול לכתוב, ו-`total` כולל את השמור. ‏`df` מחשב בדיוק כך (ומעגל למעלה). בבדיקה על WSL: 1.44% מול 1.37% עם `total`.
- ‏**`\040`:** ב-`/proc/mounts` רווח בנתיב נכתב כ-`\040`.
- ‏**כפילויות:** bind mount מופיע פעמיים, ולכן ה-`seen`.
- ‏**שימוש:** מ-cron, `*/10 * * * * /usr/local/bin/disk_check.py -t 90 || mail ...` — שולח מייל רק כשקוד היציאה הוא 1.

‏**הרחבה:** בדקו גם inodes (`os.statvfs(mnt).f_favail`). דיסק יכול להיות "מלא" עם 30% מקום פנוי, אם נגמרו ה-inodes (הרבה קבצים קטנים).

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 2.</b> <code>human_users.py</code> — מי באמת משתמש במערכת</summary>

**המשימה:** מתוך `/etc/passwd`, הדפיסו רק משתמשים אנושיים: UID בין 1000 ל-65533, ו-shell שמאפשר התחברות (לא `nologin` ולא `false`). בסוף — התרעה על כל חשבון שאינו `root` עם UID ‏0.

**רמז:** כל שורה היא 7 שדות מופרדים ב-`:`: ‏`name:x:uid:gid:gecos:home:shell`.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""List the human users in /etc/passwd, and warn about extra root accounts."""
import argparse

NOLOGIN = {"/usr/sbin/nologin", "/sbin/nologin", "/bin/false", "/usr/bin/false"}


def read_passwd(path):
    with open(path) as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            name, _pw, uid, gid, gecos, home, shell = line.split(":")
            yield {"name": name, "uid": int(uid), "gid": int(gid),
                   "gecos": gecos.split(",")[0], "home": home, "shell": shell}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--passwd", default="/etc/passwd")
    args = p.parse_args()

    users = list(read_passwd(args.passwd))
    humans = [u for u in users if 1000 <= u["uid"] < 65534 and u["shell"] not in NOLOGIN]
    print(f"{'USER':<12} {'UID':>5}  {'HOME':<20} SHELL")
    for u in humans:
        print(f"{u['name']:<12} {u['uid']:>5}  {u['home']:<20} {u['shell']}")
    print(f"\n{len(humans)} human users out of {len(users)} accounts")

    for u in users:
        if u["uid"] == 0 and u["name"] != "root":
            print(f"WARNING: {u['name']} has UID 0 (root rights)")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./human_users.py
USER           UID  HOME                 SHELL
liran         1000  /home/liran          /bin/bash

1 human users out of 21 accounts
```

</div>

- ‏**65534** הוא `nobody` — לא אדם, למרות ה-UID הגבוה.
- ‏**UID 0** הוא מה שנותן הרשאות root, לא השם. תוקף שמוסיף `toor:x:0:0::/root:/bin/bash` מקבל root מלא. זה אחד הדברים הראשונים שבודקים בחקירה.
- **`/etc/passwd` לא מכיל הכל:** משתמשים מ-LDAP או AD (דרך sssd) לא נמצאים בקובץ. ‏`pwd.getpwall()` מחזיר את כל מה ש-NSS מכיר, כמו `getent passwd`.

‏**הרחבה:** הוסיפו את מועד הכניסה האחרון של כל משתמש (`lastlog`, או `subprocess` ל-`last -n 1 user`), וסמנו משתמשים שלא נכנסו 90 יום.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 3.</b> <code>sysinfo.py</code> — זיכרון ועומס, בלי <code>free</code> ובלי <code>uptime</code></summary>

**המשימה:** קראו את `/proc/meminfo`, ‏`/proc/loadavg` ו-`/proc/cpuinfo`, והדפיסו:

- זיכרון בשימוש מתוך הכל, באחוזים, ‏ו-MemAvailable.
- ‏Swap בשימוש.
- ‏load average ל-1, 5 ו-15 דקות, ו-load לכל CPU.
- ‏התרעה אם load > מספר ה-CPUs, או אם פחות מ-10% זיכרון זמין.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Memory and load at a glance, read straight from /proc."""
import argparse
import os


def meminfo(proc):
    info = {}
    with open(os.path.join(proc, "meminfo")) as f:
        for line in f:
            key, value = line.split(":", 1)
            info[key] = int(value.split()[0])          # the values are in kB
    return info


def cpu_count(proc):
    with open(os.path.join(proc, "cpuinfo")) as f:
        return sum(1 for line in f if line.startswith("processor"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--proc", default="/proc")
    args = p.parse_args()

    m = meminfo(args.proc)
    total, avail = m["MemTotal"], m["MemAvailable"]
    swap_used = m["SwapTotal"] - m["SwapFree"]
    print(f"Memory: {(total - avail) / 2**20:.1f} of {total / 2**20:.1f} GiB used "
          f"({(total - avail) * 100 / total:.0f}%), {avail / 2**20:.1f} GiB available")
    print(f"Swap:   {swap_used / 2**20:.1f} of {m['SwapTotal'] / 2**20:.1f} GiB used")

    with open(os.path.join(args.proc, "loadavg")) as f:
        l1, l5, l15 = (float(x) for x in f.read().split()[:3])
    cpus = cpu_count(args.proc)
    print(f"Load:   {l1} {l5} {l15} on {cpus} CPUs -> {l1 / cpus:.2f} per CPU")
    if l1 > cpus:
        print("WARNING: more runnable tasks than CPUs")
    if avail < total * 0.10:
        print("WARNING: less than 10% memory available")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./sysinfo.py
Memory: 0.8 of 31.2 GiB used (3%), 30.3 GiB available
Swap:   0.0 of 8.0 GiB used
Load:   0.13 0.04 0.01 on 32 CPUs -> 0.00 per CPU
```

</div>

- **MemAvailable, לא MemFree.** לינוקס משתמש בזיכרון פנוי כ-cache לקבצים. ‏MemFree נמוך הוא תקין. ‏MemAvailable הוא הערכה של הקרנל כמה אפשר לקבל בלי swap. זו הטעות הנפוצה ביותר בקריאת `free`.
- **load average** הוא ממוצע של תהליכים שרצים או מחכים ל-CPU **או לדיסק** (מצב D). ‏load גבוה עם CPU פנוי = בדרך כלל דיסק או NFS איטי.
- **load לכל CPU:** ‏load של 8 על מכונה עם 32 ליבות — שקט. על 2 ליבות — עומס כבד.

</details>

---

## ‏02. קבצים

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 4.</b> <code>bigfiles.py</code> — מה תופס את הדיסק</summary>

‏**המשימה:** N הקבצים הגדולים ביותר מתחת לתיקייה, עם גודל קריא (`3.3M`).

- ‏דלגו על תיקיות בלי הרשאה, בלי לקרוס.
- ‏אל תעקבו אחרי קישורים סימבוליים.
- ‏`-x` — לא להיכנס לנקודות עגינה אחרות (כמו `find -xdev`).

‏**רמז:** `heapq.nlargest` לא צריך לשמור את כל הקבצים בזיכרון.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Find the largest files under a directory."""
import argparse
import heapq
import os


def human(n):
    for unit in ("B", "K", "M", "G", "T"):
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}P"


def walk_files(top, one_fs):
    top_dev = os.stat(top).st_dev
    for dirpath, dirnames, filenames in os.walk(top, onerror=lambda e: None):
        if one_fs:                                     # like find -xdev: stay on this filesystem
            dirnames[:] = [d for d in dirnames
                           if os.lstat(os.path.join(dirpath, d)).st_dev == top_dev]
        for name in filenames:
            path = os.path.join(dirpath, name)
            try:
                st = os.lstat(path)                    # lstat: do not follow symlinks
            except OSError:
                continue
            yield st.st_size, path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("top", nargs="?", default=".")
    p.add_argument("-n", type=int, default=10, help="how many files (default 10)")
    p.add_argument("-x", "--one-file-system", action="store_true")
    args = p.parse_args()

    for size, path in heapq.nlargest(args.n, walk_files(args.top, args.one_file_system)):
        print(f"{human(size):>8}  {path}")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ sudo ./bigfiles.py /var -n 3 -x
    1.2G  /var/log/journal/6b7a2c.../system@0006...journal
  412.0M  /var/cache/apt/archives/linux-image-6.12.38+deb13-amd64_6.12.38-1_amd64.deb
  128.0M  /var/lib/docker/overlay2/.../layer.tar
```

</div>

- **`dirnames[:] = ...`** — שינוי הרשימה **במקום** אומר ל-`os.walk` לאן לא להיכנס. ‏`dirnames = ...` (בלי `[:]`) יוצר רשימה חדשה, ו-walk ממשיך להיכנס לכל התיקיות.
- ‏**`st_dev`** — מספר ההתקן. תיקייה עם `st_dev` אחר היא נקודת עגינה. בלי `-x`, סריקה של `/` נכנסת ל-`/proc` ולכל דיסק רשת.
- ‏**`onerror=lambda e: None`** — בלי זה, `os.walk` מתעלם משגיאות בשקט ממילא. כאן זה רק מפורש.
- **קובץ שנמחק אבל עדיין פתוח** לא יופיע כאן, אבל ימשיך לתפוס מקום. ‏`df` מראה מלא ו-`du` לא מוצא — מחפשים עם `lsof +L1`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 5.</b> <code>cleanup.py</code> — מחיקת קבצים ישנים, בזהירות</summary>

‏**המשימה:** מחקו קבצים ישנים מ-N ימים מתחת לתיקייה, עם סינון לפי סיומת.

- ‏**כברירת מחדל: רק להדפיס** מה היה נמחק. מחיקה בפועל רק עם `--delete`.
- ‏סכום בסוף: כמה קבצים וכמה MiB.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Delete files older than N days. Only shows what it would do, unless --delete is given."""
import argparse
import os
import time


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory")
    p.add_argument("--days", type=int, required=True)
    p.add_argument("--pattern", default="", help="only names ending with this, e.g. .log")
    p.add_argument("--delete", action="store_true", help="really delete (default: dry run)")
    args = p.parse_args()

    now = time.time()
    cutoff = now - args.days * 86400
    count = freed = 0
    for dirpath, _dirs, files in os.walk(args.directory):
        for name in files:
            if not name.endswith(args.pattern):
                continue
            path = os.path.join(dirpath, name)
            st = os.lstat(path)
            if st.st_mtime >= cutoff:
                continue
            age = (now - st.st_mtime) / 86400
            print(f"{'delete' if args.delete else 'would delete'}  {age:5.0f}d  {path}")
            if args.delete:
                os.remove(path)
            count += 1
            freed += st.st_size
    verb = "Deleted" if args.delete else "Would delete"
    print(f"{verb} {count} files, {freed / 2**20:.1f} MiB")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./cleanup.py /var/log/myapp --days 30 --pattern .log
would delete     40d  /var/log/myapp/app.3.log
would delete     95d  /var/log/myapp/app.4.log
Would delete 2 files, 1.7 MiB
$ ./cleanup.py /var/log/myapp --days 30 --pattern .log --delete
delete     40d  /var/log/myapp/app.3.log
delete     95d  /var/log/myapp/app.4.log
Deleted 2 files, 1.7 MiB
```

</div>

- **dry run כברירת מחדל:** טעות ב-`--days` או בתיקייה מתגלה לפני שמשהו נמחק. ‏`find /var/log/myapp -name '*.log' -mtime +30 -delete` עושה את אותו דבר בשורה אחת — ומוחק מיד.
- ‏**`now` נקבע פעם אחת**, לפני הלולאה. כך כל הקבצים נמדדים מול אותו רגע.
- ‏**mtime** — זמן השינוי האחרון של התוכן, ולא זמן היצירה. קובץ ישן שנערך אתמול לא יימחק.
- ‏**`os.lstat`** — קישור סימבולי נמחק בעצמו, ולא הקובץ שהוא מצביע עליו.

‏**הרחבה:** במקום למחוק, דחסו ל-`.gz` קבצים ישנים מ-7 ימים, ומחקו רק מעל 30 — מה ש-logrotate עושה.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 6.</b> <code>backup.py</code> — גיבוי עם שמירת N אחרונים</summary>

‏**המשימה:** צרו `tar.gz` של תיקייה, עם תאריך ושעה בשם (`etc-20261201-093918.tar.gz`). אחר כך מחקו גיבויים ישנים, כך שיישארו רק N האחרונים.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Back up a directory to a dated .tar.gz and keep only the newest N backups."""
import argparse
import glob
import os
import tarfile
from datetime import datetime


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("dest")
    p.add_argument("--keep", type=int, default=7)
    args = p.parse_args()

    name = os.path.basename(os.path.normpath(args.source))
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    os.makedirs(args.dest, exist_ok=True)
    archive = os.path.join(args.dest, f"{name}-{stamp}.tar.gz")
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(args.source, arcname=name)
    print(f"created {archive} ({os.path.getsize(archive) / 2**20:.1f} MiB)")

    backups = sorted(glob.glob(os.path.join(args.dest, f"{name}-*.tar.gz")))   # the date sorts as text
    for old in backups[:-args.keep]:
        os.remove(old)
        print(f"removed {old}")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ sudo ./backup.py /etc /backup --keep 2
created /backup/etc-20261201-093917.tar.gz (0.6 MiB)
$ sudo ./backup.py /etc /backup --keep 2
created /backup/etc-20261201-093918.tar.gz (0.6 MiB)
$ sudo ./backup.py /etc /backup --keep 2
created /backup/etc-20261201-093919.tar.gz (0.6 MiB)
removed /backup/etc-20261201-093917.tar.gz
```

</div>

- ‏**פורמט `%Y%m%d-%H%M%S`** — מיון לפי טקסט הוא גם מיון לפי זמן. עם `01-12-2026` זה לא היה עובד.
- ‏**`backups[:-args.keep]`** — כל הרשימה חוץ מ-N האחרונים. אם יש פחות מ-N, זו רשימה ריקה ולא נמחק כלום.
- ‏**`arcname=name`** — בתוך הארכיון הנתיב יהיה `etc/...`, ולא `/etc/...` המלא.
- ‏**גיבוי שלא נבדק הוא לא גיבוי:** `tar -tzf` לבדיקה שהארכיון נקרא, ומדי פעם שחזור אמיתי.

‏**הרחבה:** הוסיפו `--exclude` (פרמטר `filter=` של `tar.add`), והעתיקו את הגיבוי למחשב אחר עם `rsync` דרך `subprocess`.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 7.</b> <code>integrity.py</code> — מי שינה קבצים ב-<code>/etc</code></summary>

‏**המשימה:** שני מצבים:

- ‏`init` — שמרו SHA-256 של כל קובץ מתחת לתיקייה, בקובץ JSON.
- ‏`check` — השוו למצב השמור, והדפיסו מה **נוסף**, מה **נמחק** ומה **השתנה**. קוד יציאה 1 אם יש שינוי.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Save SHA-256 hashes of files, and later report what was added, removed or changed."""
import argparse
import hashlib
import json
import os


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def scan(top):
    result = {}
    for dirpath, _dirs, files in os.walk(top):
        for name in files:
            path = os.path.join(dirpath, name)
            try:
                result[path] = sha256(path)
            except OSError as e:
                print(f"skip {path}: {e.strerror}")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["init", "check"])
    p.add_argument("top")
    p.add_argument("--db", default="baseline.json")
    args = p.parse_args()

    current = scan(args.top)
    if args.mode == "init":
        with open(args.db, "w") as f:
            json.dump(current, f, indent=1, sort_keys=True)
        print(f"saved {len(current)} hashes to {args.db}")
        return

    with open(args.db) as f:
        old = json.load(f)
    added = sorted(current.keys() - old.keys())
    removed = sorted(old.keys() - current.keys())
    changed = sorted(p for p in current.keys() & old.keys() if current[p] != old[p])
    for label, paths in (("ADDED", added), ("REMOVED", removed), ("CHANGED", changed)):
        for path in paths:
            print(f"{label:8} {path}")
    if not (added or removed or changed):
        print("no changes")
    raise SystemExit(1 if added or removed or changed else 0)


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ sudo ./integrity.py init /etc --db /root/etc.json
saved 1342 hashes to /root/etc.json
$ sudo ./integrity.py check /etc --db /root/etc.json
ADDED    /etc/cron.d/updater
REMOVED  /etc/motd
CHANGED  /etc/ssh/sshd_config
```

</div>

- **קריאה בבלוקים של 64KB** — קובץ של כמה GB לא נטען כולו לזיכרון. ‏`iter(lambda: f.read(65536), b"")` קורא עד שמגיעים למחרוזת ריקה.
- ‏**פעולות על קבוצות:** `keys() - keys()` אלה הקבצים שנוספו, `&` אלה שבשניהם.
- ‏**זה AIDE או Tripwire בקטן.** החולשה: תוקף עם root יכול לעדכן גם את קובץ ה-JSON. לכן שומרים אותו במחשב אחר, או חותמים עליו.
- ‏`/etc/cron.d/updater` חדש שאף אחד לא זוכר שהוסיף — זה בדיוק מה שמחפשים.

</details>

---

## ‏03. לוגים

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 8.</b> <code>auth_failures.py</code> — ניסיונות התחברות שנכשלו</summary>

‏**המשימה:** ספרו כשלונות הזדהות בלוג:

- ‏שורות PAM: `pam_unix(sudo:auth): authentication failure; ... user=liran` — לפי שירות ומשתמש.
- ‏שורות SSH: `sshd[...]: Failed password for [invalid user] X from IP` — לפי כתובת IP ולפי שם משתמש.
- ‏קלט מקבצים, או מ-stdin כשלא נותנים קובץ — כדי לעבוד גם עם `journalctl | ./auth_failures.py`.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Count login failures in a syslog-style log (auth.log, or journalctl output on stdin)."""
import argparse
import fileinput
import re
from collections import Counter

PAM_FAIL = re.compile(r"pam_unix\((?P<service>[^:]+):auth\): authentication failure;.*\buser=(?P<user>\S+)")
SSH_FAIL = re.compile(r"sshd\[\d+\]: Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+)")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="*", help="log files (default: stdin)")
    p.add_argument("--top", type=int, default=5)
    args = p.parse_args()

    by_service, ssh_by_ip, ssh_by_user = Counter(), Counter(), Counter()
    for line in fileinput.input(args.files, encoding="utf-8", errors="replace"):
        m = PAM_FAIL.search(line)
        if m:
            by_service[(m["service"], m["user"])] += 1
        m = SSH_FAIL.search(line)
        if m:
            ssh_by_ip[m["ip"]] += 1
            ssh_by_user[m["user"]] += 1

    print("PAM authentication failures (service, user):")
    for (service, user), n in by_service.most_common(args.top):
        print(f"  {n:5}  {service:<10} {user}")
    if ssh_by_ip:
        print("SSH failed passwords by source IP:")
        for ip, n in ssh_by_ip.most_common(args.top):
            print(f"  {n:5}  {ip}")
        print("SSH failed passwords by user name:")
        for user, n in ssh_by_user.most_common(args.top):
            print(f"  {n:5}  {user}")


if __name__ == "__main__":
    main()
```

</div>

‏על `log11` מתרגילי ה-journalctl:

<div dir="ltr" align="left">

```text
$ ./auth_failures.py log11
PAM authentication failures (service, user):
      9  sudo       liran
      3  kde        liran
```

</div>

‏ועל שרת שחשוף לאינטרנט:

<div dir="ltr" align="left">

```text
$ journalctl -u ssh --since today | ./auth_failures.py --top 3
PAM authentication failures (service, user):
SSH failed passwords by source IP:
     26  203.0.113.45
     14  198.51.100.7
SSH failed passwords by user name:
     10  test
      9  oracle
      8  liran
```

</div>

- ‏**`fileinput.input(files)`** — קורא מכל הקבצים ברצף, או מ-stdin כשהרשימה ריקה. כמו `cat` או `grep`.
- ‏**`errors="replace"`** — לוגים מכילים לפעמים בתים שאינם UTF-8. בלי זה הסקריפט קורס על השורה הראשונה כזו.
- **`(?:invalid user )?`** — קבוצה שלא שומרת ערך, ואופציונלית. ‏sshd כותב `invalid user` כשהמשתמש לא קיים.
- ‏**בלוג 11:** 9 כשלונות של sudo — סיסמה שגויה ב-sudo; ו-3 של `kde` — מסך הנעילה. כולם של `liran` עצמו, בלי שום כתובת מרוחקת.
- ‏בשרת: 40 ניסיונות מ-2 כתובות, עם שמות כמו `oracle` ו-`test` — סריקת brute force רגילה. מכאן ל-fail2ban או להתחברות במפתח בלבד.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 9.</b> <code>journal_errors.py</code> — אילו שירותים כתבו שגיאות מאז ה-boot</summary>

‏**המשימה:** הריצו `journalctl -o json -p err -b`, ספרו הודעות לפי שירות (`_SYSTEMD_UNIT`, ואם אין — `SYSLOG_IDENTIFIER`), והדפיסו לכל שירות כמה שגיאות ודוגמה להודעה.

- ‏`--file` — קריאה מפלט JSON שנשמר, במקום להריץ את journalctl.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Which units logged errors since boot? Reads journalctl JSON output."""
import argparse
import json
import subprocess
from collections import Counter


def journal_lines(saved_file):
    if saved_file:
        with open(saved_file, encoding="utf-8") as f:
            yield from f
        return
    cmd = ["journalctl", "-o", "json", "-p", "err", "-b", "--no-pager"]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    yield from out.splitlines()


def message(entry):
    msg = entry.get("MESSAGE", "")
    if isinstance(msg, list):                     # not valid UTF-8: journald sends a list of bytes
        msg = bytes(msg).decode("utf-8", errors="replace")
    return msg


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--file", help="read saved 'journalctl -o json' output instead of running it")
    p.add_argument("--top", type=int, default=10)
    args = p.parse_args()

    count, example = Counter(), {}
    for line in journal_lines(args.file):
        if not line.strip():
            continue
        e = json.loads(line)
        source = e.get("_SYSTEMD_UNIT") or e.get("SYSLOG_IDENTIFIER") or "?"
        count[source] += 1
        example.setdefault(source, message(e))

    print(f"{sum(count.values())} error messages from {len(count)} sources")
    for source, n in count.most_common(args.top):
        print(f"{n:5}  {source:<32} {example[source][:60]}")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./journal_errors.py --top 5
66 error messages from 4 sources
   59  kernel                           PCI: Fatal: No config space access function found
    4  systemd-tmpfiles-setup.service   rm_rf(/tmp/.X11-unix): Read-only file system
    2  ?                                Operation canceled @p9io.cpp:258 (AcceptAsync)
    1  Exception
```

</div>

‏(הפלט מ-Debian על WSL, ולכן השגיאות הן של WSL.)

- ‏**`-o json`** — כל שורה היא אובייקט JSON עם כל השדות. הרבה יותר אמין מפירוק של הטקסט הרגיל.
- ‏**`MESSAGE` כרשימה:** כשההודעה אינה UTF-8 תקין, journalctl מחזיר אותה כרשימת מספרים (בתים). בלי הטיפול הזה, הסקריפט היה מדפיס רשימה של מספרים במקום טקסט.
- ‏**`check=True`** — אם journalctl נכשל (למשל אין הרשאה לקרוא את היומן), נזרקת שגיאה, ולא מתקבל "0 שגיאות" שקרי.
- ‏**`setdefault`** — שומר רק את ההודעה **הראשונה** מכל מקור.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 10.</b> <code>access_log.py</code> — סיכום של לוג גישה ל-nginx</summary>

‏**המשימה:** פרקו לוג בפורמט combined, והדפיסו:

- ‏כמה בקשות, וכמה שורות לא הצליחו להתפרק.
- ‏ספירה לפי קוד תשובה.
- ‏הלקוחות (IP) הכי פעילים.
- ‏הנתיבים עם שגיאות 5xx.
- ‏404 לפי לקוח ונתיב.

‏שורה לדוגמה:

<div dir="ltr" align="left">

```text
192.0.2.10 - - [01/Dec/2026:09:00:00 +0000] "GET /index.html HTTP/1.1" 200 5120 "-" "Mozilla/5.0"
```

</div>

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Summarize an nginx/Apache access log (combined format)."""
import argparse
import re
from collections import Counter

LINE = re.compile(r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+) [^"]*" '
                  r'(?P<status>\d{3}) (?P<size>\d+|-)')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("logfile", nargs="?", default="/var/log/nginx/access.log")
    p.add_argument("--top", type=int, default=5)
    args = p.parse_args()

    status, ips, errors, not_found = Counter(), Counter(), Counter(), Counter()
    total = bad = 0
    with open(args.logfile, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LINE.match(line)
            if not m:
                bad += 1
                continue
            total += 1
            code = int(m["status"])
            status[code] += 1
            ips[m["ip"]] += 1
            if code >= 500:
                errors[m["path"]] += 1
            elif code == 404:
                not_found[(m["ip"], m["path"])] += 1

    print(f"{total} requests ({bad} lines not parsed)")
    print("Status codes:", ", ".join(f"{c}={n}" for c, n in sorted(status.items())))
    print("Top clients:")
    for ip, n in ips.most_common(args.top):
        print(f"  {n:5}  {ip}")
    print("5xx by path:")
    for path, n in errors.most_common(args.top):
        print(f"  {n:5}  {path}")
    print("404 by client and path:")
    for (ip, path), n in not_found.most_common(args.top):
        print(f"  {n:5}  {ip:<15} {path}")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./access_log.py --top 3
44 requests (1 lines not parsed)
Status codes: 200=30, 304=5, 404=6, 500=2, 502=1
Top clients:
     15  192.0.2.11
     13  198.51.100.23
     12  192.0.2.10
5xx by path:
      2  /api/orders
      1  /api/status
404 by client and path:
      3  45.155.205.9    /.env
      1  192.0.2.11      /favicon.ico
      1  192.0.2.11      /.env
```

</div>

- ‏**קבוצות עם שם** (`(?P<status>...)`) — `m["status"]` קריא הרבה יותר מ-`m.group(6)`.
- ‏**לספור שורות שלא התפרקו** — אם פתאום יש 30%, הפורמט של הלוג השתנה, והסטטיסטיקה לא שווה כלום.
- ‏**`/.env` ו-`/wp-login.php`** — סורקים אוטומטיים שמחפשים סודות ו-WordPress. `45.155.205.9` ביקש את `/.env` שלוש פעמים, ולא ביקש שום עמוד אמיתי.
- ‏**5xx לפי נתיב** אומר איפה לחפש: `/api/orders` נכשל, ושאר האתר בסדר.

</details>

---

## ‏04. תהליכים ושירותים

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 11.</b> <code>topmem.py</code> — התהליכים שתופסים הכי הרבה זיכרון</summary>

**המשימה:** עברו על כל `/proc/<pid>/status`, והדפיסו את N התהליכים עם ה-RSS הגדול ביותר: PID, ‏UID, ‏RSS ב-MiB ושם. בסוף — סכום ה-RSS של כולם.

‏**רמז:** בקובץ יש שורות כמו `VmRSS:	   12012 kB` ו-`Uid:	0	0	0	0`.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""The processes that use the most memory (RSS), read from /proc/<pid>/status."""
import argparse
import os


def processes(proc):
    for pid in os.listdir(proc):
        if not pid.isdigit():
            continue
        fields = {}
        try:
            with open(os.path.join(proc, pid, "status")) as f:
                for line in f:
                    key, _, value = line.partition(":")
                    fields[key] = value.strip()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue                                   # the process ended while we were reading
        if "VmRSS" not in fields:                      # kernel threads have no user memory
            continue
        yield int(fields["VmRSS"].split()[0]), int(pid), fields["Name"], fields.get("Uid", "").split("\t")[0]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-n", type=int, default=10)
    p.add_argument("--proc", default="/proc")
    args = p.parse_args()

    procs = sorted(processes(args.proc), reverse=True)
    print(f"{'PID':>7} {'UID':>6} {'RSS':>9}  NAME")
    for rss, pid, name, uid in procs[:args.n]:
        print(f"{pid:>7} {uid:>6} {rss / 1024:7.1f}M  {name}")
    print(f"total RSS of {len(procs)} processes: {sum(p[0] for p in procs) / 1024:.1f} MiB")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./topmem.py -n 5
    PID    UID       RSS  NAME
      1      0    11.7M  systemd
    117      0     7.7M  systemd-logind
    106      0     3.6M  (udev-worker)
    107      0     3.4M  (udev-worker)
    116      0     3.4M  (udev-worker)
total RSS of 40 processes: 137.4 MiB
```

</div>

- **מרוץ (race):** בין `os.listdir` לפתיחת הקובץ, תהליך יכול להסתיים. ‏`FileNotFoundError` או `ProcessLookupError` הם מצב רגיל, לא באג.
- ‏**thread של הקרנל** (`kthreadd`, `kworker/...`) — אין להם `VmRSS`, כי אין להם זיכרון של משתמש.
- **סכום ה-RSS גדול מהזיכרון בשימוש:** ספריות משותפות (`libc`) נספרות בכל תהליך שמשתמש בהן. ‏PSS (ב-`/proc/<pid>/smaps_rollup`) מחלק אותן בין התהליכים, והוא מדויק יותר.
- ‏**`Uid`** מכיל 4 ערכים: real, effective, saved, filesystem. הראשון הוא מי שהריץ.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 12.</b> <code>services.py</code> — האם השירותים רצים</summary>

‏**המשימה:** קבלו רשימת שירותים, ולכל אחד בדקו `systemctl is-active`. לשירות שלא רץ, הציגו את 5 שורות הלוג האחרונות שלו. קוד היציאה = מספר השירותים שלא רצים.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Check that systemd services are running; show the last log lines of those that are not."""
import argparse
import subprocess
import sys


def state(unit):
    r = subprocess.run(["systemctl", "is-active", unit], capture_output=True, text=True)
    return r.stdout.strip() or "unknown"        # active, inactive, failed, activating ...


def last_logs(unit, lines=5):
    r = subprocess.run(["journalctl", "-u", unit, "-n", str(lines), "--no-pager", "-o", "cat"],
                       capture_output=True, text=True)
    return r.stdout.rstrip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("units", nargs="+", help="e.g. ssh cron nginx")
    args = p.parse_args()

    down = 0
    for unit in args.units:
        s = state(unit)
        print(f"{'ok' if s == 'active' else '!!'}  {unit:<20} {s}")
        if s != "active":
            down += 1
            for line in last_logs(unit).splitlines():
                print(f"      | {line}")
    sys.exit(down)                                # the exit code says how many are down


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./services.py systemd-journald cron ssh nginx
ok  systemd-journald     active
ok  cron                 active
!!  ssh                  inactive
!!  nginx                failed
      | nginx: [emerg] unknown directive "server_nme" in /etc/nginx/sites-enabled/default:3
      | nginx: configuration file /etc/nginx/nginx.conf test failed
      | nginx.service: Control process exited, code=exited, status=1/FAILURE
      | nginx.service: Failed with result 'exit-code'.
      | Failed to start nginx.service - A high performance web server and a reverse proxy server.
$ echo $?
2
```

</div>

- ‏**רשימה, לא מחרוזת:** `["systemctl", "is-active", unit]`. אם `unit` מגיע מקובץ או מהמשתמש, אין דרך להזריק דרכו פקודה.
- ‏**`is-active` מחזיר קוד יציאה שונה מ-0** כשהשירות לא רץ. בלי `check=True` זה לא שגיאה — אנחנו קוראים את הטקסט.
- ‏**`-o cat`** — רק ההודעה, בלי תאריך ושם מחשב.
- ‏**בשירות `failed`** הלוג כמעט תמיד מסביר: כאן, שגיאת כתיב בקובץ ההגדרות של nginx. הסקריפט חוסך את ה-`journalctl -u` הידני.

‏**הרחבה:** הוסיפו `--restart` שמנסה `systemctl restart` פעם אחת לשירות שנפל, ובודק שוב אחרי 5 שניות.

</details>

---

## ‏05. רשת

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 13.</b> <code>portcheck.py</code> — האם הפורט פתוח, ואם לא — למה</summary>

‏**המשימה:** קבלו רשימה של `host:port`, ונסו להתחבר ב-TCP לכל אחד. הבדילו בין ארבעה מצבים:

- ‏**open** — החיבור הצליח (הדפיסו כמה זמן לקח).
- ‏**refused** — התקבל RST.
- ‏**timeout** — אין תשובה.
- ‏**no such host** — השם לא קיים ב-DNS.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Check TCP ports: open, refused, timed out, or the name does not resolve."""
import argparse
import socket
import time


def check(host, port, timeout):
    start = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return f"open      {(time.monotonic() - start) * 1000:6.1f} ms"
    except socket.gaierror:
        return "no such host (DNS)"
    except ConnectionRefusedError:
        return "refused   (host is up, nothing listens: RST)"
    except socket.timeout:
        return f"timeout   (no answer in {timeout}s: down, or a firewall drops)"
    except OSError as e:
        return f"error     {e.strerror}"           # e.g. No route to host


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("targets", nargs="+", help="host:port, e.g. 192.168.1.1:22 www.example.com:443")
    p.add_argument("--timeout", type=float, default=3.0)
    args = p.parse_args()

    for target in args.targets:
        host, _, port = target.rpartition(":")
        print(f"{target:<28} {check(host, int(port), args.timeout)}")


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./portcheck.py 127.0.0.1:22 127.0.0.1:5432 no-such-host.invalid:22 10.255.255.1:80 --timeout 1
127.0.0.1:22                 open         0.1 ms
127.0.0.1:5432               refused   (host is up, nothing listens: RST)
no-such-host.invalid:22      no such host (DNS)
10.255.255.1:80              timeout   (no answer in 1.0s: down, or a firewall drops)
```

</div>

- ‏**refused מול timeout** — אותו הבדל כמו ב-tshark: RST אומר שהמחשב חי ואין שירות (או `REJECT` בחומת אש). timeout אומר שהחבילות נעלמות: המחשב כבוי, או `DROP`.
- ‏**סדר ה-`except` חשוב:** `ConnectionRefusedError` ו-`socket.timeout` הן תת-מחלקות של `OSError`. אם `OSError` היה ראשון, הוא היה תופס הכל.
- ‏**`with socket.create_connection(...)`** — החיבור נסגר מיד, גם אם יש שגיאה.
- ‏**`rpartition(":")`** — מפצל לפי הנקודתיים **האחרונות**.
- ‏**ב-Windows** פורט סגור לוקח כ-2 שניות להחזיר refused (Windows מנסה שוב אחרי RST). בלינוקס זה מיידי.

</details>

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 14.</b> <code>certcheck.py</code> — כמה ימים נשארו לתעודת TLS</summary>

‏**המשימה:** התחברו ב-TLS לרשימת שרתים, וקראו מתי התעודה פגה. התריעו כשנשארו פחות מ-N ימים (ברירת מחדל 21), וגם כשהתעודה לא תקינה: פגה, שם לא נכון, CA לא מוכר.

- ‏`--cafile` — לסמוך על CA מסוים (למשל CA פנימי של הארגון).
- ‏`--servername` — ה-SNI, כשמתחברים לכתובת IP.

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""How many days until the TLS certificate of a server expires?"""
import argparse
import socket
import ssl
import sys
import time


def days_left(host, port, servername, cafile, timeout=5):
    ctx = ssl.create_default_context(cafile=cafile)
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=servername or host) as tls:
            cert = tls.getpeercert()
    expires = ssl.cert_time_to_seconds(cert["notAfter"])
    return (expires - time.time()) / 86400, cert["notAfter"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("hosts", nargs="+", help="host or host:port (default port 443)")
    p.add_argument("--warn", type=int, default=21, help="warn when fewer days are left (default 21)")
    p.add_argument("--cafile", help="trust this CA file instead of the system store")
    p.add_argument("--servername", help="SNI name, when it differs from the host")
    args = p.parse_args()

    problems = 0
    for target in args.hosts:
        host, _, port = target.partition(":")
        try:
            days, not_after = days_left(host, int(port or 443), args.servername, args.cafile)
        except ssl.SSLCertVerificationError as e:
            print(f"!!  {target:<28} {e.verify_message}")
            problems += 1
            continue
        except OSError as e:
            print(f"!!  {target:<28} {e}")
            problems += 1
            continue
        bad = days < args.warn
        problems += bad
        print(f"{'!!' if bad else 'ok'}  {target:<28} {days:5.0f} days left  ({not_after})")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
```

</div>

‏הבדיקה הורצה מול שרתים מקומיים עם התעודות של `test5.pcap` (תאריך הבדיקה: 1.12.2026):

<div dir="ltr" align="left">

```text
$ ./certcheck.py www.example.net shop.example.net portal.example.net --cafile root.crt
!!  www.example.net                 14 days left  (Dec 14 23:59:59 2026 GMT)
!!  shop.example.net             certificate has expired
!!  portal.example.net           unable to get local issuer certificate
$ ./certcheck.py 127.0.0.1:443 --servername api.example.net --cafile root.crt
!!  127.0.0.1:443                Hostname mismatch, certificate is not valid for 'api.example.net'.
```

</div>

‏אותן ארבע בעיות כמו ב-test5: תעודה שעומדת לפוג, תעודה שפגה, CA מתווך חסר, ושם לא נכון.

- ‏**`create_default_context()`** — בודק הכל: שרשרת, תוקף ושם. הסקריפט לא צריך לבדוק בעצמו.
- ‏**`e.verify_message`** — ההודעה של OpenSSL. היא מבחינה בין הסיבות, ו-`str(e)` ארוך ופחות ברור.
- ‏**`portal`:** "unable to get local issuer certificate" — השרת לא שלח את ה-CA המתווך. דפדפן אולי יסתדר, הסקריפט לא.
- ‏**אל תשתמשו ב-`ssl.CERT_NONE`** כדי "לעקוף" את השגיאה. אז הסקריפט לא יגלה בדיוק את הבעיות שהוא נועד לגלות.

</details>

---

## ‏06. אוטומציה

<details dir="rtl" align="right">
<summary>‏<b>תרגיל 15.</b> <code>create_users.py</code> — יצירת משתמשים מ-CSV</summary>

‏**המשימה:** קראו קובץ CSV עם `username,full_name,groups`, ולכל שורה בנו פקודת `useradd`.

- ‏בדקו שהשם חוקי (`^[a-z_][a-z0-9_-]{0,31}$`), ושהמשתמש לא קיים.
- ‏**כברירת מחדל: רק להדפיס** את הפקודות. רק עם `--apply` — להריץ, ורק כ-root.

<div dir="ltr" align="left">

```text
username,full_name,groups
dana,Dana Levi,"developers,docker"
yossi,Yossi Cohen,
liran,Liran,sudo
Bad User,Bad Name,
roni,Roni Mizrahi,developers
dana,Dana Again,
```

</div>

<div dir="ltr" align="left">

```python
#!/usr/bin/env python3
"""Create users from a CSV file (username,full_name,groups). Dry run unless --apply is given."""
import argparse
import csv
import os
import re
import shlex
import subprocess
import sys

VALID = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")


def existing_users(passwd):
    with open(passwd) as f:
        return {line.split(":", 1)[0] for line in f if line.strip()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csvfile")
    p.add_argument("--apply", action="store_true", help="really run useradd (needs root)")
    p.add_argument("--passwd", default="/etc/passwd")
    args = p.parse_args()

    if args.apply and os.geteuid() != 0:
        sys.exit("--apply needs root: run it with sudo")

    have = existing_users(args.passwd)
    with open(args.csvfile, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            user = row["username"].strip()
            if not VALID.match(user):
                print(f"skip  {user!r}: not a valid user name")
                continue
            if user in have:
                print(f"skip  {user}: already exists")
                continue
            cmd = ["useradd", "-m", "-s", "/bin/bash", "-c", row["full_name"].strip()]
            groups = row.get("groups", "").strip()
            if groups:
                cmd += ["-G", groups.replace(" ", "")]
            cmd.append(user)
            print(("run   " if args.apply else "would ") + shlex.join(cmd))
            if args.apply:
                subprocess.run(cmd, check=True)
            have.add(user)


if __name__ == "__main__":
    main()
```

</div>

<div dir="ltr" align="left">

```text
$ ./create_users.py users.csv
would useradd -m -s /bin/bash -c 'Dana Levi' -G developers,docker dana
would useradd -m -s /bin/bash -c 'Yossi Cohen' yossi
skip  liran: already exists
skip  'Bad User': not a valid user name
would useradd -m -s /bin/bash -c 'Roni Mizrahi' -G developers roni
skip  dana: already exists
```

</div>

- **`csv.DictReader`** — מטפל בגרשיים: `"developers,docker"` הוא שדה אחד, למרות הפסיק. ‏`line.split(",")` היה שובר אותו.
- ‏**`shlex.join`** — מדפיס את הפקודה עם גרשיים נכונים (`'Dana Levi'`), כך שאפשר להעתיק ולהריץ אותה ידנית.
- ‏**`have.add(user)`** — מונע כפילות **בתוך** ה-CSV: `dana` מופיעה פעמיים, והשנייה מדולגת.
- ‏**בדיקת root לפני הכל:** אחרת הסקריפט יצליח לחלק מהמשתמשים וייכשל באמצע.
- ‏**הסיסמה:** `useradd` יוצר משתמש **בלי** סיסמה (נעול). אחר כך `passwd -e` או `chpasswd`, ולעולם לא סיסמה בתוך ה-CSV.

‏**הרחבה:** הוסיפו בדיקה שהקבוצות קיימות (`/etc/group`), ו-`--remove` שמוחק משתמשים שנמצאים במערכת ולא ב-CSV — רק עם dry run!

</details>

---

## ‏07. תרגילים נוספים, בלי פתרון

1. ‏**`ssh_keys_audit.py`** — לכל משתמש אנושי (תרגיל 2), קראו את `~/.ssh/authorized_keys` והדפיסו את סוג המפתח וההערה. סמנו מפתחות `ssh-rsa` קצרים מ-3072 ביט, ומפתחות עם `from=` חסר.
2. ‏**`suid_finder.py`** — מצאו את כל הקבצים עם ביט SUID (`st_mode & stat.S_ISUID`) מתחת ל-`/usr`, והשוו לרשימה שמורה (כמו תרגיל 7).
3. ‏**`log_follow.py`** — כמו `tail -f`: עקבו אחרי קובץ לוג, והדפיסו כל שורה שמתאימה לביטוי רגולרי. טפלו במצב שבו logrotate מחליף את הקובץ (בדקו `st_ino`).
4. **`cron_report.py`** — אספו את כל משימות ה-cron במערכת (`/etc/crontab`, ‏`/etc/cron.d/*`, ‏`crontab -l -u` לכל משתמש) וגם את ה-timers של systemd (`systemctl list-timers --all -o json`), והדפיסו טבלה אחת.
5. ‏**`net_listen.py`** — במקום `ss -tlnp`: קראו את `/proc/net/tcp` ו-`/proc/net/tcp6`, מצאו את השורות במצב `0A` (LISTEN), והמירו את הכתובת והפורט מהקסדצימלי.

</div>
