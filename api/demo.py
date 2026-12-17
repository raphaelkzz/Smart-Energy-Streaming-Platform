"""Public demo factory. Only guest sessions can be issued in this process."""
import secrets
import tempfile
import time
from pathlib import Path

from fastapi import HTTPException

from . import alerts
from .app import create_app
from .auth import Accounts, METERS, SESSION_SECONDS, token_hash
from .data import SOURCE_START, SOURCE_END
from .snapshot import Snapshot


class Guests(Accounts):
    def issue(self):
        token = secrets.token_urlsafe(32)
        name = 'guest_' + secrets.token_hex(5)
        now = time.time()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('DELETE FROM sessions WHERE expires_at<=?', (now,))
            # Dedicated guest-only database. Also purge accounts left after logout.
            for table in ('alert_reviews', 'grants', 'users'):
                db.execute(f'DELETE FROM {table} WHERE username NOT IN (SELECT username FROM sessions)')
            if db.execute('SELECT count(*) FROM sessions').fetchone()[0] >= 200:
                raise HTTPException(429, 'Bản dùng thử đang đầy. Vui lòng thử lại sau.')
            db.execute("INSERT INTO users VALUES(?, '!', 'customer', 1)", (name,))
            db.executemany('INSERT INTO grants VALUES(?,?)', [(name, m) for m in METERS])
            db.execute('INSERT INTO sessions VALUES(?,?,?)', (token_hash(token), name, now + SESSION_SECONDS))
        return token


def create_demo():
    alerts.frozen()
    data = Snapshot()
    if not data.slots(METERS[0], SOURCE_START, SOURCE_END, limit=1):
        raise RuntimeError('Missing snapshot')
    directory = tempfile.TemporaryDirectory(prefix='smart-energy-')
    app = create_app(Guests(Path(directory.name) / 'guests.db'), data, guest_only=True)
    app.state.guest_directory = directory
    return app
