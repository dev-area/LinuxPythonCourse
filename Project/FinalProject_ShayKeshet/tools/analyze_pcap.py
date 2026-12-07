"""Inspect PCAP/PCAPNG using tshark, reassembling binary TCP streams by sequence."""
import argparse
import collections
import subprocess
from common.protocol import MessageParser

PORTS = {'5000': 'TCP Control', '5002': 'Serial Control'}
NAMES = {1: 'Alive', 2: 'Get Sensor Value', 3: 'Set Sensor Limits'}


def tshark(path, display_filter, fields, extra=()):
    command = ['tshark', '-n', '-r', path, *extra, '-Y', display_filter,
               '-T', 'fields', '-E', 'separator=/t', '-E', 'occurrence=f']
    for field in fields:
        command.extend(['-e', field])
    return subprocess.check_output(command, text=True).splitlines()


def analyze_binary(lines):
    streams = collections.defaultdict(list)
    for line in lines:
        stream, src, dst, seq, payload = line.split('\t')
        if not payload or not seq:
            continue
        if dst in PORTS:
            port, direction = dst, 'request'
        elif src in PORTS:
            port, direction = src, 'response'
        else:
            continue
        streams[(stream, port, direction)].append((int(seq), bytes.fromhex(payload.replace(':', ''))))
    stats = collections.Counter()
    for (stream, port, direction), segments in sorted(streams.items()):
        parser = MessageParser()
        next_seq = None
        for seq, data in sorted(segments):
            if next_seq is not None and seq > next_seq:
                stats['gaps'] += 1
                parser = MessageParser()
            if next_seq is not None and seq < next_seq:
                data = data[next_seq - seq:]
                seq = next_seq
            if not data:
                continue
            next_seq = seq + len(data)
            for cmd, payload, valid in parser.feed(data):
                stats['frames'] += 1
                stats['valid' if valid else 'bad_crc'] += 1
                reply_status = f' status={payload[0]}' if cmd & 0x80 and payload else ''
                print(f'{PORTS[port]} stream={stream} {direction}: '
                      f'{NAMES.get(cmd & 0x7f, "Unknown")} CMD=0x{cmd:02X} '
                      f'LEN={len(payload)} CRC={"OK" if valid else "BAD"}'
                      f'{reply_status} payload={payload.hex()}')
        if parser.buffer:
            stats['incomplete'] += 1
    return stats


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('capture')
    args = ap.parse_args()
    try:
        binary = tshark(args.capture, '(tcp.port == 5000 || tcp.port == 5002) && tcp.len > 0',
                        ['tcp.stream', 'tcp.srcport', 'tcp.dstport', 'tcp.seq', 'tcp.payload'])
        stats = analyze_binary(binary)
        print('\nHTTP Monitor:')
        http = tshark(args.capture, 'tcp.port == 5001 && (http.request || http.response)',
                      ['frame.number', 'tcp.stream', 'http.request.method', 'http.request.uri', 'http.response.code'],
                      ['-d', 'tcp.port==5001,http'])
        for line in http:
            frame, stream, method, uri, status = line.split('\t')
            print(f'Frame {frame} stream={stream}: {method + " " + uri if method else "HTTP " + status}')
        print('\nSummary:', dict(stats), 'HTTP messages:', len(http))
        return 0
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        print('Analysis failed:', exc)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
