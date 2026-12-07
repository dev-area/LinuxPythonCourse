"""Unit tests.  Run:  python3 -m unittest discover -s tests"""
import os
import socket
import struct
import sys
import tempfile
import threading
import tty
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

import device                      # noqa: E402
import pcap_analyzer               # noqa: E402
import protocol as P               # noqa: E402
import rest_server                 # noqa: E402
import serial_server               # noqa: E402
import tcp_server                  # noqa: E402
from client import Channel         # noqa: E402


def setUpModule():
    device.STATE_FILE = os.path.join(tempfile.mkdtemp(), "state.json")   # fresh state for the tests


def one_frame(data):
    frames = P.extract_frames(bytearray(data))
    assert len(frames) == 1
    return frames[0]


class TestProtocol(unittest.TestCase):
    def test_crc_check_value(self):
        self.assertEqual(P.crc16(b"123456789"), 0x29B1)

    def test_alive_frame(self):
        self.assertEqual(P.build_frame(1)[:5], bytes.fromhex("aa55010000"))

    def test_set_frame_is_big_endian_signed(self):
        self.assertEqual(P.set_frame(1, -2, 300)[5:10], bytes([1, 0xFF, 0xFE, 0x01, 0x2C]))

    def test_roundtrip(self):
        self.assertEqual(one_frame(P.build_frame(0x82, b"\x00\x01")), (0x82, b"\x00\x01", True))

    def test_bad_crc(self):
        self.assertFalse(one_frame(P.build_frame(1, bad_crc=True))[2])

    def test_byte_by_byte(self):
        buf, frames = bytearray(), []
        for byte in P.get_frame(2):
            buf.append(byte)
            frames += P.extract_frames(buf)
        self.assertEqual(len(frames), 1)

    def test_two_frames(self):
        buf = bytearray(P.build_frame(1) + P.get_frame(1))
        self.assertEqual(len(P.extract_frames(buf)), 2)

    def test_junk_before_frame(self):
        buf = bytearray(b"\x01\xAA\x00" + P.build_frame(1))
        self.assertEqual([f[0] for f in P.extract_frames(buf)], [1])

    def test_false_magic_with_huge_length(self):
        buf = bytearray(b"\xAA\x55\x01\xFF\xFF" + P.build_frame(1))
        self.assertEqual([f[0] for f in P.extract_frames(buf)], [1])


class TestHandler(unittest.TestCase):
    def ask(self, frame):
        reply = one_frame(device.handle_request(*one_frame(frame)))
        return reply[0], reply[1]

    def test_alive(self):
        self.assertEqual(self.ask(P.build_frame(1)), (0x81, b"\x00"))

    def test_get_every_sensor(self):
        for sensor in device.SENSORS:
            cmd, payload = self.ask(P.get_frame(sensor))
            self.assertEqual((cmd, payload[0], payload[1]), (0x82, P.OK, sensor))

    def test_errors(self):
        self.assertEqual(self.ask(P.get_frame(9))[1], bytes([P.NO_SENSOR]))
        self.assertEqual(self.ask(P.build_frame(2))[1], bytes([P.BAD_PAYLOAD]))
        self.assertEqual(self.ask(P.build_frame(1, b"x"))[1], bytes([P.BAD_PAYLOAD]))
        self.assertEqual(self.ask(P.set_frame(1, 5, 4))[1], bytes([P.BAD_PAYLOAD]))
        self.assertEqual(self.ask(P.set_frame(8, 0, 4))[1], bytes([P.NO_SENSOR]))
        self.assertEqual(self.ask(P.build_frame(0x55)), (0xD5, bytes([P.UNKNOWN_CMD])))
        self.assertEqual(self.ask(P.build_frame(2, b"\x01", bad_crc=True)), (0x82, bytes([P.BAD_CRC])))

    def test_alert_when_out_of_limits(self):
        last = device.get_alerts()[1]
        self.assertEqual(self.ask(P.set_frame(5, 101, 102))[1], b"\x00")
        value = struct.unpack(">Bh", self.ask(P.get_frame(5))[1][1:])[1]
        alerts, new_last = device.get_alerts(last)
        self.assertEqual((len(alerts), alerts[0]["value"]), (1, value))
        self.assertEqual(new_last, last + 1)
        self.ask(P.set_frame(5, 0, 100))

    def test_internal_error(self):
        old = device.get_value
        device.get_value = lambda sensor: 1 / 0
        try:
            self.assertEqual(self.ask(P.get_frame(1))[1], bytes([P.INTERNAL]))
        finally:
            device.get_value = old


class TestServers(unittest.TestCase):
    def test_tcp_server(self):
        server = tcp_server.Server(("127.0.0.1", 0), tcp_server.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        ch = Channel("tcp", "127.0.0.1", server.server_address[1], 3)
        self.assertEqual(ch.ask(P.build_frame(1))[1], b"\x00")
        self.assertEqual(ch.ask(P.build_frame(2, b"\x01", bad_crc=True))[1], bytes([P.BAD_CRC]))
        ch.close()
        server.shutdown()
        server.server_close()

    def test_serial_server_on_a_pty(self):
        master, slave = os.openpty()                 # a fake serial port
        tty.setraw(slave)
        threading.Thread(target=serial_server.serve, args=(slave,), daemon=True).start()
        os.write(master, P.get_frame(3))
        buf = bytearray()
        while len(buf) < 11:                         # a GET reply is 11 bytes
            buf += os.read(master, 100)
        cmd, payload, crc_ok = one_frame(bytes(buf))
        self.assertEqual((cmd, payload[0], payload[1], crc_ok), (0x82, P.OK, 3, True))

    def test_rest_server(self):
        client = rest_server.app.test_client()
        for name in ["alive", "temperature", "rtc", "memory", "cpu", "storage", "alerts"]:
            self.assertEqual(client.get("/" + name).status_code, 200, name)
        self.assertEqual(client.get("/nope").status_code, 404)
        self.assertEqual(client.get("/alerts?since=x").status_code, 400)
        for method in ["post", "put", "delete", "patch", "options", "head"]:
            self.assertEqual(getattr(client, method)("/alive").status_code, 405, method)

    def test_rest_alerts_since(self):
        device.set_limits(5, 101, 102)
        client = rest_server.app.test_client()
        first = client.get("/alerts").get_json()["last_id"]
        client.get("/storage")
        client.get("/storage")
        data = client.get("/alerts?since=%d" % first).get_json()
        self.assertEqual(data["count"], 2)
        self.assertEqual(client.get("/alerts?since=%d" % (first + 1)).get_json()["count"], 1)
        device.set_limits(5, 0, 100)


class TestPcapAnalyzer(unittest.TestCase):
    def packet(self, sport, dport, seq, payload):
        tcp = struct.pack(">HHIIBBHHH", sport, dport, seq, 0, 5 << 4, 0x18, 65535, 0, 0) + payload
        ip = struct.pack(">BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), 0, 0, 64, 6, 0, bytes(4), bytes(4))
        return bytes(12) + b"\x08\x00" + ip + tcp

    def test_streams(self):
        request, reply = P.build_frame(1), P.build_frame(0x81, b"\x00")
        packets = [self.packet(40000, 5000, 100, request), self.packet(5000, 40000, 900, reply),
                   self.packet(40000, 5000, 100, request)]                  # a retransmit
        path = os.path.join(tempfile.mkdtemp(), "t.pcap")
        with open(path, "wb") as f:
            f.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
            for packet in packets:
                f.write(struct.pack("<IIII", 0, 0, len(packet), len(packet)) + packet)
        streams = pcap_analyzer.get_streams(path)
        data = streams[(40000, 5000)]
        self.assertEqual(pcap_analyzer.join(data["request"]), request)    # retransmit dropped
        self.assertEqual(pcap_analyzer.join(data["reply"]), reply)


if __name__ == "__main__":
    unittest.main()
