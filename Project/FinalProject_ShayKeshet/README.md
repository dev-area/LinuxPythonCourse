# Final Project – Stage A
## Shay Keshet

## תיאור הפרויקט

מערכת Client-Server ב-Python.
הלקוח רץ על Debian והשרתים רצים בתוך QEMU ARM.
התקשורת מתבצעת באמצעות TCP, UART ו-HTTP.

## ערוצי תקשורת

| Channel | Port | Description |
|---|---|---|
| TCP Control | 5000 | Alive, Get Sensor Value, Set Sensor Limits |
| Serial Control | 5002 | UART - /dev/ttyAMA0 |
| HTTP Monitor | 5001 | System Monitoring |

ערוצי TCP ו-UART משתמשים בפרוטוקול בינארי
עם CRC16-CCITT-FALSE.

## מבנה הפרויקט

```text
FinalProject_ShayKeshet/
├── client/
├── server/
├── common/
├── scripts/
├── tools/
├── tests/
├── captures/
├── data/
├── docs/
├── requirements.txt
└── README.md
```

## סביבת עבודה

- Debian
- Python 3
- QEMU ARM - vexpress-a15
- Flask
- NFS
- TAP
- Socat
- Wireshark
- Tshark

## הפעלת המערכת

ההפעלה מבוססת על סביבת המעבדה הקיימת
בתיקיית /home/liran/armsystem.

### 1. העברת הקבצים ל-QEMU

מתיקיית הפרויקט ב-Debian:

```bash
sudo mkdir -p ~/armsystem/outfs2/root/FinalProject
sudo cp -r server common scripts data requirements.txt \
~/armsystem/outfs2/root/FinalProject/
```

### 2. הפעלת QEMU

```bash
sudo bash scripts/start_qemu.sh
```

### 3. הפעלת השרתים בתוך QEMU

```bash
cd /root/FinalProject
sh scripts/start_servers.sh
```

### 4. הפעלת גשרי התקשורת ב-Debian

בטרמינל נפרד:

```bash
bash scripts/start_bridges.sh
```

### 5. הפעלת Client

בטרמינל נוסף:

```bash
python3 -m client.client
```

## HTTP API

כל הבקשות מתבצעות באמצעות GET.

- /alive
- /temperature
- /rtc
- /memory
- /cpu
- /storage
- /alerts

דוגמה:

```bash
curl http://127.0.0.1:5001/alive
```

## בדיקות

Unit Tests:

```bash
python3 -m unittest discover -v -s tests
```

Self Test:

```bash
python3 -m client.client --host 127.0.0.1 --self-test
```

תוצאות הבדיקה בסביבת QEMU:

35/35 checks passed.

תוצאות הבדיקות נשמרו בקובץ:

tests/self_test_results.txt

## Wireshark

הקלטת התקשורת בממשק Loopback:

```bash
wireshark -i lo -k -f "tcp portrange 5000-5002"
```

קובץ ההקלטה:

captures/self_test.pcap

ניתוח ההקלטה:

```bash
python3 -m tools.analyze_pcap captures/self_test.pcap
```

תוצאות הניתוח:

captures/analysis_results.txt

## הערות

- חיישן 0 מייצג טמפרטורה בעשיריות מעלה.
- בהיעדר חיישן פיזי נעשה שימוש בערך מדומה.
- שמירת הנתונים מתבצעת באמצעות SQLite או JSON.
- בסביבת QEMU נעשה שימוש ב-JSON עקב היעדר SQLite.
- נתוני JSON נשמרים ב-/tmp.
- התקן UART במערכת הוא /dev/ttyAMA0.
- פעולות HTTP מוגדרות כ-GET בלבד בהתאם לדרישה הכללית במסמך המטלה.
- שגיאות CRC בהקלטה נוצרו במכוון כחלק מהבדיקות.
- סקריפטי ההפעלה מותאמים לסביבת המעבדה הקיימת.