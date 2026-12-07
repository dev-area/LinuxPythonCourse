# Gil & Mori - Final Project

פרויקט סיום קורס Linux & Python.

בפרויקט בנינו מערכת תקשורת בין Debian ל־QEMU באמצעות TCP ותקשורת טורית (Serial).

## מבנה הפרויקט

- `initial` – קוד התקשורת הראשוני.
- `final` – קוד הפרויקט הסופי.
- `scripts` – סקריפטים להפעלת QEMU והשרתים.
- `captures` – הקלטת התקשורת.
- `tools` – סקריפט לניתוח ההקלטה.

## הפרוטוקול

התקשורת מבוססת על פרוטוקול בינארי במבנה:

`SOF | CMD | LEN | PAYLOAD | CRC`

הפקודות שמימשנו:

 * Alive
 * Get Sensor Value
 * Set Sensor Limits

## בדיקות

מתוך תיקיית `final`:

```bash
python3 combined_client.py --test
```

כל 14 הבדיקות עברו בהצלחה.

## ניתוח התקשורת

מתוך תיקיית הפרויקט:

```bash
PYTHONPATH=final python3 tools/analyze_pcap.py captures/capture.pcap
```

תוצאות ההקלטה:

- Total messages: 28
- Valid messages: 26
- Invalid messages: 2

שתי ההודעות השגויות נשלחו בכוונה לצורך בדיקת CRC.

המימוש כולל TCP ו־Serial ללא REST API.
