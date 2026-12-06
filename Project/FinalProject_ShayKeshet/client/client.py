"""Run on Debian outside QEMU. Serial traffic goes to QEMU's TCP UART bridge."""
import argparse
import json
import socket
import struct
import time
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from common.protocol import (MessageParser, build_message, ALIVE, GET_SENSOR, SET_LIMITS,
                      OK, UNKNOWN_CMD, BAD_CRC, BAD_PAYLOAD, NO_SENSOR)


class Client:
    def __init__(self, host='127.0.0.1', tcp_port=5000, serial_port=5002, http_port=5001):
        self.host = host
        self.ports = {'tcp': tcp_port, 'serial': serial_port}
        self.http_url = f'http://{host}:{http_port}'

    def control(self, channel, cmd, payload=b'', corrupt=False):
        packet = build_message(cmd, payload)
        if corrupt:
            packet = packet[:-1] + bytes([packet[-1] ^ 1])
        parser = MessageParser()
        with socket.create_connection((self.host, self.ports[channel]), timeout=5) as sock:
            sock.sendall(packet)
            while True:
                data = sock.recv(4096)
                if not data:
                    raise ConnectionError('Server closed before response')
                for reply, body, valid in parser.feed(data):
                    if reply != (cmd | 0x80) or not valid or not body:
                        raise ValueError('Invalid response')
                    return body[0], body[1:]

    def get(self, path, method='GET'):
        with urlopen(Request(self.http_url + path, method=method), timeout=5) as response:
            return json.load(response)

    def alive(self):
        for channel in ('tcp', 'serial'):
            try:
                status, _ = self.control(channel, ALIVE)
                if status == OK:
                    return channel + ': alive'
                print(channel, 'status:', status)
            except (OSError, ValueError) as exc:
                print(channel, 'failed:', exc)
        raise ConnectionError('Both control channels failed')


def self_test(client):
    results = []

    def check(name, action):
        try:
            if not action():
                raise ValueError('Unexpected response')
            print('[PASS]', name)
            results.append(True)
        except Exception as exc:
            print('[FAIL]', name, '-', exc)
            results.append(False)

    def response_status(channel, cmd, payload=b'', corrupt=False):
        return client.control(channel, cmd, payload, corrupt)[0]

    def sensor_value(channel):
        status, data = client.control(channel, GET_SENSOR, b'\x00')
        if status != OK or len(data) != 3 or data[0] != 0:
            raise ValueError('Invalid sensor response')
        return struct.unpack('>Bh', data)[1]

    def verify_sensor(channel):
        return isinstance(sensor_value(channel), int)

    def limits(channel, lower, upper):
        return response_status(channel, SET_LIMITS, struct.pack('>Bhh', 0, lower, upper)) == OK

    print('SELF TEST changes sensor 0 limits; restores project defaults 0..800, not prior custom limits.')
    for channel in ('tcp', 'serial'):
        check(channel + ' Alive', lambda: response_status(channel, ALIVE) == OK)
        check(channel + ' Get Sensor Value', lambda: verify_sensor(channel))
        check(channel + ' Set Sensor Limits', lambda: limits(channel, 0, 800))
        check(channel + ' bad CRC', lambda: response_status(channel, ALIVE, corrupt=True) == BAD_CRC)
        check(channel + ' unknown command', lambda: response_status(channel, 0x40) == UNKNOWN_CMD)
        check(channel + ' invalid payload', lambda: response_status(channel, GET_SENSOR) == BAD_PAYLOAD)
        check(channel + ' invalid Alive payload', lambda: response_status(channel, ALIVE, b'\x00') == BAD_PAYLOAD)
        check(channel + ' missing sensor', lambda: response_status(channel, GET_SENSOR, b'\xff') == NO_SENSOR)
        check(channel + ' missing sensor limits', lambda: response_status(channel, SET_LIMITS, struct.pack('>Bhh', 255, 0, 800)) == NO_SENSOR)
        check(channel + ' reversed limits', lambda: response_status(channel, SET_LIMITS, struct.pack('>Bhh', 0, 800, 0)) == BAD_PAYLOAD)

    for path, key in [('/alive', 'status'), ('/temperature', 'celsius'), ('/rtc', 'unix'),
                      ('/memory', 'free_kb'), ('/cpu', 'usage_percent'),
                      ('/storage', 'free_bytes'), ('/alerts?since=0', 'alerts')]:
        check('HTTP GET ' + path, lambda: key in client.get(path))

    def rejected(path, method, status):
        try:
            client.get(path, method)
        except HTTPError as exc:
            return exc.code == status
        return False

    for method in ('POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'):
        check('HTTP rejects ' + method, lambda: rejected('/temperature', method, 405))
    check('HTTP invalid since', lambda: rejected('/alerts?since=abc', 'GET', 400))

    def alert_test():
        # Normalize first; force a high alert over TCP, then read via HTTP.
        try:
            if not limits('serial', -32768, 32767):
                return False
            previous = client.get('/alerts?since=0')['alerts']
            last_id = max((a['id'] for a in previous), default=0)
            if not limits('tcp', -32768, -30000):
                return False
            alerts = client.get(f'/alerts?since={last_id}')['alerts']
            return any(a['sensor'] == 0 and a['kind'] == 'HIGH' for a in alerts)
        finally:
            if not limits('serial', 0, 800):
                raise ValueError('Failed to restore default limits')

    check('Shared state and alerts across all three channels', alert_test)
    print(f'\n{sum(results)}/{len(results)} checks passed')
    return all(results)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--tcp-port', type=int, default=5000)
    ap.add_argument('--serial-port', type=int, default=5002)
    ap.add_argument('--http-port', type=int, default=5001)
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--interval', type=float, default=3)
    ap.add_argument('--once', action='store_true')
    ap.add_argument('--channel', choices=['auto', 'tcp', 'serial', 'http'], default='auto')
    ap.add_argument('--command', choices=['alive', 'get', 'set'], default='alive')
    ap.add_argument('--sensor', type=int, default=0)
    ap.add_argument('--lower', type=int, default=0)
    ap.add_argument('--upper', type=int, default=800)
    ap.add_argument('--path', default='/alive')
    args = ap.parse_args()
    if args.interval <= 0:
        ap.error('interval must be positive')
    client = Client(args.host, args.tcp_port, args.serial_port, args.http_port)
    if args.self_test:
        return 0 if self_test(client) else 1
    if args.command != 'alive' and args.channel not in ('tcp', 'serial'):
        ap.error('get/set require --channel tcp or serial')
    if args.command == 'set' and not args.once:
        ap.error('set requires --once')
    while True:
        try:
            if args.channel == 'auto':
                print(client.alive())
            elif args.channel == 'http':
                print(client.get(args.path))
            else:
                cmd, payload = ALIVE, b''
                if args.command == 'get':
                    cmd, payload = GET_SENSOR, struct.pack('>B', args.sensor)
                elif args.command == 'set':
                    cmd, payload = SET_LIMITS, struct.pack('>Bhh', args.sensor, args.lower, args.upper)
                status, data = client.control(args.channel, cmd, payload)
                print('Status:', status)
                if cmd == GET_SENSOR and status == OK:
                    sensor, value = struct.unpack('>Bh', data)
                    print('Sensor:', sensor, 'Raw value:', value, 'Celsius:', value / 10)
                if status != OK and args.once:
                    return 1
        except (OSError, ValueError, struct.error) as exc:
            print('Error:', exc)
            if args.once:
                return 1
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('\nClient stopped')
