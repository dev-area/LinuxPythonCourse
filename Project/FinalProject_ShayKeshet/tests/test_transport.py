"""Local integration smoke test (Linux TCP socket and simulated serial terminal)."""
import os
import pty
import select
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from client.client import Client
from common.protocol import ALIVE, GET_SENSOR, SET_LIMITS, MessageParser, build_message


class TransportTests(unittest.TestCase):
    def test_tcp_and_serial_shared_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, PROJECT_DB=os.path.join(tmp, 'state.db'), SIM_TEMP='42')
            with socket.socket() as probe:
                probe.bind(('127.0.0.1', 0))
                port = probe.getsockname()[1]
            master, slave = pty.openpty()
            processes = []
            try:
                for script, args in [('server.tcp_server', ['--host','127.0.0.1','--port',str(port)]),
                                     ('server.serial_server', ['--device',os.ttyname(slave)])]:
                    proc = subprocess.Popen([sys.executable, '-u', '-m', script, *args], env=env,
                                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                    processes.append(proc)
                    self.assertTrue(select.select([proc.stdout], [], [], 5)[0], 'Server startup timeout')
                    self.assertIn('listening' if script.endswith('tcp_server') else 'ready', proc.stdout.readline())
                client = Client(tcp_port=port)
                self.assertEqual(client.control('tcp', ALIVE), (0, b''))
                self.assertEqual(client.control('tcp', GET_SENSOR, b'\0'), (0, struct.pack('>Bh',0,420)))
                self.assertEqual(client.control('tcp', SET_LIMITS, struct.pack('>Bhh',0,0,300)), (0,b''))
                os.write(master, build_message(GET_SENSOR, b'\0'))
                parser = MessageParser()
                deadline = time.monotonic() + 5
                result = []
                while time.monotonic() < deadline and not result:
                    if select.select([master], [], [], 0.25)[0]:
                        result.extend(parser.feed(os.read(master, 4096)))
                self.assertEqual(result, [(0x82, b'\0' + struct.pack('>Bh',0,420), True)])
                os.write(master, build_message(SET_LIMITS, struct.pack('>Bhh',0,500,800)))
                self.assertTrue(select.select([master],[],[],5)[0])
                data = parser.feed(os.read(master,4096))
                self.assertEqual(data, [(0x83,b'\0',True)])
                import sqlite3
                with sqlite3.connect(env['PROJECT_DB']) as db:
                    self.assertEqual(db.execute('SELECT kind FROM alerts ORDER BY id').fetchall(), [('HIGH',),('LOW',)])
                db.close()
            finally:
                for proc in processes:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.kill(); proc.wait()
                    proc.stdout.close()
                os.close(master); os.close(slave)


if __name__ == '__main__':
    unittest.main()
