# משימה 6 - ניטור עם WireShark

כל שלושת הערוצים עוברים דרך `127.0.0.1` במכונת ה-Debian (QEMU מעביר אותם פנימה),
לכן מקליטים על ממשק ה-loopback (`lo`).

| ערוץ | פורט |
|---|---|
| Control | 5000 |
| Monitor (HTTP) | 5001 |
| Serial Control | 5002 |

## הקלטה

אפשרות 1 - עם הסקריפט (tcpdump):

```bash
sudo ./record.sh capture.pcap 60
```

ובמקביל בטרמינל אחר להריץ את הלקוח, למשל:

```bash
python3 ../task4_full_system/client.py --selftest
```

אפשרות 2 - מתוך Wireshark:
1. לבחור את הממשק `Loopback: lo`
2. ב-Capture filter לכתוב: `tcp port 5000 or tcp port 5001 or tcp port 5002`
3. Start, להריץ את הלקוח, Stop
4. File -> Save As -> `capture.pcap`

## פילטרים שימושיים ב-Wireshark

| מה רוצים לראות | Display filter |
|---|---|
| רק ערוץ Control | `tcp.port == 5000` |
| רק ערוץ Serial | `tcp.port == 5002` |
| רק בקשות HTTP | `http.request` |
| בקשות שקיבלו 405 | `http.response.code == 405` |
| הודעות של הפרוטוקול (מתחילות ב-AA 55) | `tcp.payload[0:2] == aa:55` |
| רק תשובות (CMD עם 0x80) | `tcp.payload[0:2] == aa:55 && tcp.payload[2] & 0x80` |

כדי ש-Wireshark יציג את פורט 5001 כ-HTTP: Analyze -> Decode As -> TCP port 5001 -> HTTP.

## איך נראית הודעה בהקלטה

בקשת Get Sensor Value לחיישן 0:

```
aa 55 | 02 | 00 01 | 00 | xx xx
SOF     CMD  LEN     sensor  CRC
```

התשובה:

```
aa 55 | 82 | 00 04 | 00 | 00 | 01 09 | xx xx
SOF     CMD  LEN    STATUS sensor value=265  CRC
```

ניתוח אוטומטי של קובץ ההקלטה נמצא במשימה 7.
