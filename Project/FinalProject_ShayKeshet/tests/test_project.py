"""Offline tests: python3 -m unittest -v tests.test_project (no Flask required for core tests)."""
import os
import struct
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from common import protocol as p
from server import sensors
from server.control import handle_message
from tools.analyze_pcap import analyze_binary


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_db = sensors.DB
        sensors.DB = os.path.join(self.tmp.name, 'test.db')
        self.env = patch.dict(os.environ, {'SIM_TEMP': '42'})
        self.env.start()
        sensors.init_db()

    def tearDown(self):
        self.env.stop()
        sensors.DB = self.old_db
        self.tmp.cleanup()

    def call(self, cmd, payload=b'', valid=True):
        reply = p.MessageParser().feed(handle_message(cmd, payload, valid))[0]
        self.assertEqual(reply[0], cmd | 0x80)
        self.assertTrue(reply[2])
        return reply[1]

    def test_crc_known_vector(self):
        self.assertEqual(p.crc16(b'123456789'), 0x29B1)

    def test_alive_wire_format(self):
        self.assertEqual(p.build_message(1).hex(), 'aa55010000fbac')
        self.assertEqual(self.call(1), b'\0')

    def test_partial_and_combined_frames(self):
        a, b = p.build_message(1), p.build_message(2, b'\0')
        parser = p.MessageParser()
        self.assertEqual(parser.feed(b'junk' + a[:1]), [])
        self.assertEqual(parser.feed(a[1:] + b), [(1, b'', True), (2, b'\0', True)])

    def test_bad_crc(self):
        raw = p.build_message(1)
        bad = raw[:-1] + bytes([raw[-1] ^ 1])
        self.assertEqual(p.MessageParser().feed(bad), [(1, b'', False)])
        self.assertEqual(self.call(1, valid=False), bytes([p.BAD_CRC]))

    def test_get_sensor(self):
        self.assertEqual(self.call(2, b'\0'), b'\0' + struct.pack('>Bh', 0, 420))

    def test_status_codes(self):
        self.assertEqual(self.call(99), bytes([p.UNKNOWN_CMD]))
        self.assertEqual(self.call(1, b'x'), bytes([p.BAD_PAYLOAD]))
        self.assertEqual(self.call(2), bytes([p.BAD_PAYLOAD]))
        self.assertEqual(self.call(2, b'\xff'), bytes([p.NO_SENSOR]))
        self.assertEqual(self.call(3, struct.pack('>Bhh', 0, 500, 0)), bytes([p.BAD_PAYLOAD]))
        self.assertEqual(self.call(3, struct.pack('>Bhh', 9, 0, 500)), bytes([p.NO_SENSOR]))
        with patch('server.sensors.get_sensor', side_effect=RuntimeError('test')):
            self.assertEqual(self.call(2, b'\0'), bytes([p.INTERNAL_ERROR]))

    def test_limits_and_alerts(self):
        self.assertEqual(self.call(3, struct.pack('>Bhh', 0, 0, 300)), b'\0')
        a = sensors.alerts_since(0)
        self.assertEqual((a[0]['sensor'], a[0]['kind'], a[0]['value']), (0, 'HIGH', 420))
        self.assertEqual(self.call(3, struct.pack('>Bhh', 0, 0, 200)), b'\0')
        self.assertEqual(sensors.alerts_since(a[0]['id']), [])
        self.assertEqual(self.call(3, struct.pack('>Bhh', 0, 500, 800)), b'\0')
        self.assertEqual(sensors.alerts_since(a[0]['id'])[0]['kind'], 'LOW')

    def test_capture_parser_reassembly(self):
        frame = p.build_message(1)
        rows = [f'0\t1234\t5000\t4\t{frame[3:].hex()}',
                f'0\t1234\t5000\t1\t{frame[:3].hex()}',
                f'0\t1234\t5000\t1\t{frame[:3].hex()}']
        with redirect_stdout(StringIO()):
            stats = analyze_binary(rows)
        self.assertEqual(stats['frames'], 1)
        self.assertEqual(stats['valid'], 1)

    def test_http_if_flask_installed(self):
        try:
            from server.http_server import app
        except ModuleNotFoundError as exc:
            if exc.name == 'flask':
                self.skipTest('Flask not installed in test environment')
            raise
        c = app.test_client()
        for path, key in [('/alive','status'),('/temperature','celsius'),('/rtc','unix'),('/memory','free_kb'),('/cpu','usage_percent'),('/storage','free_bytes'),('/alerts','alerts')]:
            response = c.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn(key, response.json)
        for method in ('POST','PUT','HEAD','OPTIONS','DELETE','PATCH'):
            self.assertEqual(c.open('/temperature', method=method).status_code, 405)
        self.assertEqual(c.get('/alerts?since=x').status_code, 400)


if __name__ == '__main__':
    unittest.main()
