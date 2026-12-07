import argparse
from datetime import datetime, timezone
import shutil
import time
from flask import Flask, jsonify, request
from server import sensors

app = Flask(__name__)


@app.before_request
def get_only():
    if request.method != 'GET':
        return jsonify(error='Method Not Allowed'), 405, {'Allow': 'GET'}


@app.errorhandler(404)
def not_found(error):
    return jsonify(error='Not Found'), 404


@app.errorhandler(500)
def server_error(error):
    return jsonify(error='Internal Server Error'), 500


@app.get('/alive')
def alive():
    return jsonify(status='alive')


@app.get('/temperature')
def temperature():
    value, _source = sensors.temperature()
    return jsonify(celsius=value)


@app.get('/rtc')
def rtc():
    now = int(time.time())
    return jsonify(unix=now, iso=datetime.fromtimestamp(now, timezone.utc).isoformat(timespec='seconds'))


@app.get('/memory')
def memory():
    with open('/proc/meminfo') as f:
        for line in f:
            if line.startswith('MemAvailable:'):
                return jsonify(free_kb=int(line.split()[1]))
    return jsonify(error='MemAvailable unavailable'), 500


@app.get('/cpu')
def cpu():
    return jsonify(usage_percent=sensors.cpu_usage())


@app.get('/storage')
def storage():
    return jsonify(free_bytes=shutil.disk_usage('/').free)


@app.get('/alerts')
def alerts():
    try:
        since = int(request.args.get('since', '0'))
        if not 0 <= since <= 2**63 - 1:
            raise ValueError
    except ValueError:
        return jsonify(error='Invalid since parameter'), 400
    return jsonify(alerts=sensors.alerts_since(since))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='0.0.0.0')
    ap.add_argument('--port', type=int, default=5001)
    args = ap.parse_args()
    # DB is initialized by the launcher or control applications, not HTTP requests.
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False)
