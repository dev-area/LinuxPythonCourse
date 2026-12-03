# Client side classes for the three channels.
# The Serial Control channel is exposed by QEMU as TCP (127.0.0.1:5002),
# so the same class works for Control and for Serial Control.

import os
import socket
import struct
import sys

import requests

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "task3_protocol"))

import protocol


class ControlClient:
    def __init__(self, host="127.0.0.1", port=5000, timeout=3):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock = None

    def connect(self):
        self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout)

    def close(self):
        if self.sock:
            self.sock.close()
            self.sock = None

    def send_raw(self, raw):
        # sends raw bytes and returns (cmd, status, data) of the answer
        if self.sock is None:
            self.connect()
        try:
            self.sock.sendall(raw)
            answer = protocol.read_message(self.sock.recv)
        except Exception:
            self.close()
            raise
        if answer is None:
            self.close()
            raise ConnectionError("server closed the connection")
        return protocol.parse_response(answer)

    def send(self, cmd, payload=b""):
        return self.send_raw(protocol.build_message(cmd, payload))

    def alive(self):
        cmd, status, data = self.send(protocol.CMD_ALIVE)
        return status

    def get_sensor(self, sensor_id):
        # returns (status, value)
        cmd, status, data = self.send(protocol.CMD_GET_SENSOR, struct.pack(">B", sensor_id))
        if status != protocol.STATUS_OK:
            return status, None
        sid, value = struct.unpack(">Bh", data)
        return status, value

    def set_limits(self, sensor_id, lower, upper):
        payload = struct.pack(">Bhh", sensor_id, lower, upper)
        cmd, status, data = self.send(protocol.CMD_SET_LIMITS, payload)
        return status


class MonitorClient:
    def __init__(self, url="http://127.0.0.1:5001", timeout=3):
        self.url = url
        self.timeout = timeout

    def get(self, path):
        r = requests.get(self.url + path, timeout=self.timeout)
        return r.status_code, r.json()

    def request(self, method, path):
        r = requests.request(method, self.url + path, timeout=self.timeout)
        return r.status_code
