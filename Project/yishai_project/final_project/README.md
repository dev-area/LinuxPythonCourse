# פרויקט גמר

לקוח Python מדבר עם שלושה שרתים שרצים בתוך מכונה וירטואלית (QEMU).
הערוצים: TCP בפורט 5000, סריאלי בפורט 5002, ו‑REST (GET בלבד) בפורט 5001.
הודעה בינארית נראית כך: `AA 55 | CMD | LEN | PAYLOAD | CRC16` (Big‑Endian).

## תיקיות

* `app/` – הקוד: השרתים, הלקוח, הפרוטוקול ומנתח ה‑pcap
* `tests/` – בדיקות יחידה
* `scripts/` – הפעלה ועצירה של ה‑VM, בניית התמונה ולכידה עם tshark
* `scripts/vm/` – הסקריפט שרץ בתוך ה‑VM ומפעיל את השרתים
* `captures/` – קובץ הלכידה `final_project.pcap` והניתוח שלו
* `docs/screenshots/` – צילומי מסך

## איך מריצים

```
scripts/start_qemu.sh
python3 app/client.py --interval 5
python3 app/client.py --self-test
python3 -m unittest discover -s tests
sudo scripts/capture.sh
python3 app/pcap_analyzer.py captures/final_project.pcap
scripts/stop_qemu.sh
```

## צילומי מסך

* `01_unit_tests.png` – בדיקות היחידה
* `02_vm_boot.png` – אתחול ה‑VM
* `03_self_test_vm.png` – ה‑self-test מול ה‑VM
* `04_client_loop.png` – לולאת הלקוח
* `05_rest_curl.png` – קריאות curl ל‑REST
* `06_tshark_capture.png` – חבילות מהלכידה
* `07_pcap_analyzer.png` – סוף הפלט של מנתח ה‑pcap
* `08_pcap_analyzer_start.png` – תחילת הפלט של מנתח ה‑pcap
