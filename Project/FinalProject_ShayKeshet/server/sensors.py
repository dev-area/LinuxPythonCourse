"""Shared SQLite state for the three independent server applications."""
import glob
import os
try:
    import sqlite3
except ModuleNotFoundError:
    sqlite3 = None

import json
import fcntl
import time
from pathlib import Path
from contextlib import contextmanager

DB = os.environ.get('PROJECT_DB', str(Path(__file__).resolve().parents[1] / 'data' / 'state.db'))


@contextmanager
def connect(readonly=False):
    if readonly:
        conn = sqlite3.connect(Path(DB).resolve().as_uri() + '?mode=ro', uri=True, timeout=5)
    else:
        conn = sqlite3.connect(DB, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def read_temperature():
    # The QEMU guest may have no physical temperature sensor.
    if 'SIM_TEMP' in os.environ:
        return round(float(os.environ['SIM_TEMP']) * 10), 'simulated'
    for pattern in ('/sys/class/thermal/thermal_zone*/temp', '/sys/class/hwmon/hwmon*/temp*_input'):
        for path in sorted(glob.glob(pattern)):
            try:
                value = round(int(Path(path).read_text()) / 100)
                if -1000 <= value <= 2000:
                    return value, 'hardware'
            except (OSError, ValueError):
                pass
    return 420, 'simulated'


def init_db():
    value, source = read_temperature()
    with connect() as db:
        db.executescript('''
            CREATE TABLE IF NOT EXISTS sensor (
                id INTEGER PRIMARY KEY, value INTEGER, lower_limit INTEGER,
                upper_limit INTEGER, kind TEXT, source TEXT);
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, sensor INTEGER,
                kind TEXT, value INTEGER, time INTEGER);
            CREATE TABLE IF NOT EXISTS metrics (id INTEGER PRIMARY KEY, cpu REAL);
            INSERT OR IGNORE INTO metrics VALUES (1, 0.0);
        ''')
        db.execute('INSERT OR IGNORE INTO sensor VALUES (0, ?, 0, 800, ?, ?)',
                   (value, 'NORMAL', source))


def update_alert(db, sensor):
    row = db.execute('SELECT * FROM sensor WHERE id=?', (sensor,)).fetchone()
    value = row['value']
    kind = 'HIGH' if value > row['upper_limit'] else 'LOW' if value < row['lower_limit'] else 'NORMAL'
    if kind != row['kind']:
        db.execute('UPDATE sensor SET kind=? WHERE id=?', (kind, sensor))
        if kind != 'NORMAL':
            db.execute('INSERT INTO alerts(sensor,kind,value,time) VALUES (?,?,?,?)',
                       (sensor, kind, value, int(time.time())))


def get_sensor(sensor):
    with connect(readonly=True) as db:
        row = db.execute('SELECT value FROM sensor WHERE id=?', (sensor,)).fetchone()
        return None if row is None else row['value']


def set_limits(sensor, lower, upper):
    with connect() as db:
        cursor = db.execute('UPDATE sensor SET lower_limit=?,upper_limit=? WHERE id=?',
                            (lower, upper, sensor))
        if not cursor.rowcount:
            return False
        update_alert(db, sensor)
        return True


def cpu_counters():
    with open('/proc/stat') as f:
        parts = [int(x) for x in f.readline().split()[1:9]]
    return sum(parts), parts[3] + parts[4]


def sample_forever(stop):
    previous = cpu_counters()
    while not stop.wait(1):
        try:
            current = cpu_counters()
            total = current[0] - previous[0]
            idle = current[1] - previous[1]
            previous = current
            cpu = round(max(0, min(100, 100 * (total - idle) / total)), 2) if total > 0 else 0
            value, source = read_temperature()
            with connect() as db:
                db.execute('UPDATE sensor SET value=?,source=? WHERE id=0', (value, source))
                db.execute('UPDATE metrics SET cpu=? WHERE id=1', (cpu,))
                update_alert(db, 0)
        except (OSError, sqlite3.Error, ValueError) as exc:
            print('Sampling error:', exc, flush=True)


def temperature():
    with connect(readonly=True) as db:
        row = db.execute('SELECT value,source FROM sensor WHERE id=0').fetchone()
        return row['value'] / 10, row['source']


def cpu_usage():
    with connect(readonly=True) as db:
        return db.execute('SELECT cpu FROM metrics WHERE id=1').fetchone()['cpu']


def alerts_since(since):
    with connect(readonly=True) as db:
        return [dict(row) for row in db.execute('SELECT * FROM alerts WHERE id>? ORDER BY id', (since,))]


# Minimal Buildroot Python may be built without sqlite3. In that case all
# three processes share a JSON file, protected by a separate lock file.
if sqlite3 is None:
    DB = os.environ.get('PROJECT_DB', '/tmp/finalproject_state.json')

    @contextmanager
    def json_state(write=False, initial=None):
        path = Path(DB)
        with open(str(path) + '.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
            try:
                if path.exists():
                    with path.open() as file:
                        state = json.load(file)
                elif initial is not None:
                    state = initial
                else:
                    raise FileNotFoundError(path)
                yield state
                if write:
                    temp = path.with_name(path.name + '.tmp')
                    with temp.open('w') as file:
                        json.dump(state, file)
                    os.replace(temp, path)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def init_db():
        value, source = read_temperature()
        initial = {'value': value, 'source': source, 'lower': 0,
                   'upper': 800, 'kind': 'NORMAL', 'cpu': 0.0, 'alerts': []}
        with json_state(write=True, initial=initial):
            pass

    def update_json_alert(state):
        value = state['value']
        kind = ('HIGH' if value > state['upper'] else
                'LOW' if value < state['lower'] else 'NORMAL')
        if kind != state['kind']:
            state['kind'] = kind
            if kind != 'NORMAL':
                state['alerts'].append({'id': len(state['alerts']) + 1,
                                        'sensor': 0, 'kind': kind,
                                        'value': value, 'time': int(time.time())})

    def get_sensor(sensor):
        if sensor != 0:
            return None
        with json_state() as state:
            return state['value']

    def set_limits(sensor, lower, upper):
        if sensor != 0:
            return False
        with json_state(write=True) as state:
            state['lower'], state['upper'] = lower, upper
            update_json_alert(state)
        return True

    def sample_forever(stop):
        previous = cpu_counters()
        while not stop.wait(1):
            try:
                current = cpu_counters()
                total = current[0] - previous[0]
                idle = current[1] - previous[1]
                previous = current
                cpu = round(max(0, min(100, 100 * (total - idle) / total)), 2) if total > 0 else 0
                value, source = read_temperature()
                with json_state(write=True) as state:
                    state.update(value=value, source=source, cpu=cpu)
                    update_json_alert(state)
            except (OSError, ValueError) as exc:
                print('Sampling error:', exc, flush=True)

    def temperature():
        with json_state() as state:
            return state['value'] / 10, state['source']

    def cpu_usage():
        with json_state() as state:
            return state['cpu']

    def alerts_since(since):
        with json_state() as state:
            return [alert for alert in state['alerts'] if alert['id'] > since]
