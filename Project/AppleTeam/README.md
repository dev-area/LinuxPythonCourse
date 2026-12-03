**נוצר על ידי : בן רפאל חן , לירן זולדן , אורלי ווללה** 

# פרוייקט סיום - שלב א

לקוח שרץ על מכונת Debian ומדבר עם שרת שרץ בתוך מכונת QEMU בשלושה ערוצים:

| ערוץ | בצד הלקוח | בצד השרת |
|---|---|---|
| Control (TCP, פרוטוקול בינארי) | `127.0.0.1:5000` | `tcp_server.py` על פורט 5000 |
| Serial Control (אותו פרוטוקול) | `127.0.0.1:5002` | `serial_server.py` על `/dev/ttyS1` |
| Monitor (HTTP, GET בלבד) | `http://127.0.0.1:5001` | `monitor_api.py` (Flask) |

## מבנה התיקיות

| תיקייה | משימה | קבצים |
|---|---|---|
| `task1_infrastructure` | 1 - תשתית מינימלית | `serial_app.py`, `tcp_server.py`, `rest_api.py`, `client.py` |
| `task2_scripts` | 2 - סקריפטים ב-BASH | `start_qemu.sh` (2.1), `start_apps.sh` (2.2), `copy_to_vm.sh` |
| `task3_protocol` | 3 - תשתית הפרוטוקול | `protocol.py` - בניית הודעה (3.1), פירוק הודעה (3.2), CRC |
| `task4_full_system` | 4 - כל ההודעות | שרתים, לקוח, חיישנים, מצב משותף |
| `task5_tests` | 5 - SELF TEST | `self_test.py` |
| `task6_wireshark` | 6 - הקלטה | `record.sh`, `README.md` |
| `task7_pcap_analysis` | 7 - ניתוח PCAP | `analyze_pcap.py` |

## התקנה

```bash
pip3 install -r requirements.txt
```

בתוך ה-VM מספיקים `flask` ו-`pyserial`. במכונת ה-Debian צריך `requests` (ו-`scapy` למשימה 7).

## הרצה

1. במכונת ה-Debian - להפעיל את QEMU:
   ```bash
   ./task2_scripts/start_qemu.sh debian.qcow2
   ```
2. להעתיק את הפרוייקט ל-VM:
   ```bash
   ./task2_scripts/copy_to_vm.sh user
   ```
3. בתוך ה-VM - להפעיל את שלושת האפליקציות:
   ```bash
   ./final-project/task2_scripts/start_apps.sh
   ```
   (צריך הרשאה ל-`/dev/ttyS1`, למשל להוסיף את המשתמש לקבוצה `dialout`)
4. במכונת ה-Debian - להריץ את הלקוח:
   ```bash
   python3 task4_full_system/client.py --interval 5
   python3 task4_full_system/client.py --channel serial
   python3 task4_full_system/client.py --set-limits 0 -100 270
   ```
5. SELF TEST:
   ```bash
   python3 task4_full_system/client.py --selftest
   ```

## חיישנים

| מזהה | חיישן | יחידות | גבולות ברירת מחדל |
|---|---|---|---|
| 0 | טמפרטורה | עשיריות מעלה (265 = 26.5) | -400 .. 1000 |
| 1 | לחות | % | 0 .. 100 |
| 2 | לחץ | hPa | 900 .. 1100 |

אין חיישנים אמיתיים ב-VM, לכן הערכים מחושבים לפי השעון (גל סינוס איטי). חיישן 0 לוקח טמפרטורה אמיתית אם יש `/sys/class/thermal`.
כשחיישן יוצא מהגבולות נוצרת התראה (HIGH / LOW) שאפשר לקרוא ב-`GET /alerts?since=<id>`.

הגבולות וההתראות נשמרים בקובץ `/tmp/project_state.json` כי שלוש האפליקציות הן תהליכים נפרדים.

## הערה על ה-API של Monitor

בטבלה בהגדרת הפרויקט חלק מהבקשות כתובות כ-`POST` (temperature, rtc, memory, cpu), אבל באותו מסמך כתוב
שהערוץ הוא GET בלבד וכל מתודה אחרת מחזירה 405. מימשתי את כולן כ-GET, ו-POST מחזיר 405.
