"""Local accounts, explicit meter grants and revocable opaque sessions."""
import hashlib
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from pwdlib import PasswordHash

METERS = tuple(f"MT_{i:03d}" for i in range(2, 22))
PASSWORDS = PasswordHash.recommended()
DUMMY_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))
SESSION_SECONDS = 1800
REMEMBER_SECONDS = 7 * 86400

# Separate from legacy acknowledgements: no private notes are copied into reports.
FEEDBACK_SCHEMA = """
    CREATE TABLE IF NOT EXISTS alert_feedback (
        username TEXT NOT NULL, run_id TEXT NOT NULL, model_id TEXT NOT NULL,
        meter_id TEXT NOT NULL, stamp BIGINT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('normal','abnormal','unsure')),
        report_id TEXT UNIQUE, reported_at TEXT, message TEXT NOT NULL DEFAULT '',
        power_kw TEXT, threshold_kw TEXT, reason TEXT,
        received_at TEXT, received_by TEXT,
        PRIMARY KEY(username,run_id,model_id,meter_id,stamp),
        FOREIGN KEY(username,run_id,model_id,meter_id,stamp)
            REFERENCES alert_reviews(username,run_id,model_id,meter_id,stamp) ON DELETE CASCADE);
    CREATE INDEX IF NOT EXISTS alert_feedback_inbox ON alert_feedback(run_id,model_id,status,reported_at);
"""


class CustomerChanged(Exception):
    """The administrator's copy no longer matches the database."""


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Accounts:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY, password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('admin','customer')),
                    active INTEGER NOT NULL DEFAULT 1);
                CREATE TABLE IF NOT EXISTS grants (
                    username TEXT REFERENCES users(username), meter_id TEXT NOT NULL,
                    PRIMARY KEY(username,meter_id));
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, username TEXT REFERENCES users(username),
                    expires_at REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS customer_emails (
                    email TEXT PRIMARY KEY COLLATE NOCASE,
                    username TEXT UNIQUE NOT NULL REFERENCES users(username));
                CREATE TABLE IF NOT EXISTS registrations (
                    token_hash TEXT PRIMARY KEY, email TEXT NOT NULL COLLATE NOCASE,
                    username TEXT NOT NULL, created REAL NOT NULL);
                CREATE INDEX IF NOT EXISTS registrations_email ON registrations(email,created);
                CREATE TABLE IF NOT EXISTS alert_reviews (
                    username TEXT NOT NULL REFERENCES users(username), run_id TEXT NOT NULL,
                    model_id TEXT NOT NULL, meter_id TEXT NOT NULL, stamp INTEGER NOT NULL,
                    acknowledged_at TEXT NOT NULL, note TEXT NOT NULL, version INTEGER NOT NULL,
                    PRIMARY KEY(username,run_id,model_id,meter_id,stamp));
            """ + FEEDBACK_SCHEMA)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def create(self, username, password, role='customer', meters=()):
        if not re.fullmatch(r'[a-zA-Z0-9_.-]{3,64}', username):
            raise ValueError('Username must contain 3–64 letters, digits, _, . or -')
        if not 12 <= len(password) <= 128:
            raise ValueError('Password must contain 12–128 characters')
        if role not in ('admin', 'customer') or not set(meters) <= set(METERS):
            raise ValueError('Unknown role or meter')
        hashed = PASSWORDS.hash(password)
        with self.connect() as db:
            db.execute('INSERT INTO users(username,password_hash,role) VALUES(?,?,?)',
                       (username, hashed, role))
            db.executemany('INSERT INTO grants VALUES(?,?)', [(username, m) for m in set(meters)])

    def request_registration(self, username, email):
        now = time.time()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('DELETE FROM registrations WHERE created<=?', (now - 1800,))
            if db.execute('SELECT 1 FROM users WHERE username=?', (username,)).fetchone():
                raise ValueError('Tên đăng nhập đã được sử dụng.')
            if db.execute('SELECT 1 FROM customer_emails WHERE email=?', (email,)).fetchone():
                return None
            if db.execute('SELECT 1 FROM registrations WHERE email=? AND created>?',
                          (email, now - 60)).fetchone():
                return None
            token = secrets.token_urlsafe(32)
            db.execute('INSERT INTO registrations VALUES(?,?,?,?)',
                       (token_hash(token), email, username, now))
            return token

    def confirm_registration(self, token, password):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM registrations WHERE token_hash=? AND created>?',
                             (token_hash(token), time.time() - 1800)).fetchone()
            if not row:
                return False
            try:
                db.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,'customer')",
                           (row['username'], PASSWORDS.hash(password)))
                db.execute('INSERT INTO customer_emails VALUES(?,?)', (row['email'], row['username']))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Tên đăng nhập hoặc email đã được sử dụng.') from exc
            db.execute('DELETE FROM registrations WHERE email=? OR username=?',
                       (row['email'], row['username']))
            return True

    def login(self, username, password, lifetime=SESSION_SECONDS):
        with self.connect() as db:
            user = db.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
            good = PASSWORDS.verify(password, user['password_hash'] if user else DUMMY_HASH)
            if not user or not good or not user['active']:
                return None
            token = secrets.token_urlsafe(32)
            now = time.time()
            self.lock_login(db, username)
            db.execute('DELETE FROM sessions WHERE expires_at<=?', (now,))
            # A lock or password change may have happened during verification.
            created = db.execute('''INSERT INTO sessions
                SELECT ?,username,? FROM users WHERE username=? AND active=1 AND password_hash=?''',
                (token_hash(token), now + lifetime, username, user['password_hash']))
            if not created.rowcount:
                return None
            return token

    def lock_login(self, db, username):
        # SQLite serializes writes. PostgreSQL also locks the user against concurrent deactivation.
        pass

    def remaining(self, token):
        with self.connect() as db:
            row = db.execute('''SELECT expires_at FROM sessions JOIN users USING (username)
                WHERE token_hash=? AND active=1''', (token_hash(token),)).fetchone()
            return max(0, int(row['expires_at'] - time.time())) if row else 0

    def resolve(self, token):
        with self.connect() as db:
            row = db.execute('''SELECT u.username,u.role FROM sessions s JOIN users u
                ON u.username=s.username WHERE s.token_hash=? AND s.expires_at>?
                AND u.active=1''', (token_hash(token), time.time())).fetchone()
            return dict(row) if row else None

    def logout(self, token):
        with self.connect() as db:
            db.execute('DELETE FROM sessions WHERE token_hash=?', (token_hash(token),))

    def allowed(self, user):
        if user['role'] == 'admin':
            return list(METERS)
        with self.connect() as db:
            return [r['meter_id'] for r in db.execute(
                'SELECT meter_id FROM grants WHERE username=? ORDER BY meter_id', (user['username'],))]

    def customers(self):
        with self.connect() as db:
            rows = db.execute('''SELECT u.username, u.active, e.email, g.meter_id
                FROM users u LEFT JOIN customer_emails e ON e.username=u.username
                LEFT JOIN grants g ON g.username=u.username WHERE u.role='customer'
                ORDER BY lower(u.username), u.username, g.meter_id''')
            items = {}
            for row in rows:
                name = row['username']
                if name not in items:
                    items[name] = dict(username=name, email=row['email'],
                                       active=bool(row['active']), meters=[])
                if row['meter_id']:
                    items[name]['meters'].append(row['meter_id'])
            return list(items.values())

    def update_customer(self, username, active, meters, expected_active, expected_meters):
        """Update status and grants atomically, including checks against older admin tabs."""
        wanted = set(meters)
        if not wanted.issubset(METERS):
            raise ValueError('Unknown meter')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute("SELECT active FROM users WHERE username=? AND role='customer'",
                             (username,)).fetchone()
            if not row:
                return False
            current = {r['meter_id'] for r in db.execute('SELECT meter_id FROM grants WHERE username=?', (username,))}
            if bool(row['active']) != expected_active or current != set(expected_meters):
                raise CustomerChanged()
            db.execute('UPDATE users SET active=? WHERE username=?', (int(active), username))
            if not active:
                db.execute('DELETE FROM sessions WHERE username=?', (username,))
            db.executemany('DELETE FROM grants WHERE username=? AND meter_id=?',
                           [(username, m) for m in current - wanted])
            db.executemany('INSERT INTO grants VALUES(?,?)', [(username, m) for m in wanted - current])
            return True

    def grant(self, username, meter, enabled):
        if meter not in METERS:
            return False
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM users WHERE username=? AND role='customer'", (username,)).fetchone():
                return False
            if enabled:
                db.execute('INSERT INTO grants VALUES(?,?) ON CONFLICT DO NOTHING', (username, meter))
            else:
                db.execute('DELETE FROM grants WHERE username=? AND meter_id=?', (username, meter))
            return True

    def password(self, username, password):
        if not 12 <= len(password) <= 128:
            raise ValueError('Password must contain 12–128 characters')
        with self.connect() as db:
            updated = db.execute('UPDATE users SET password_hash=? WHERE username=?',
                                 (PASSWORDS.hash(password), username)).rowcount
            if not updated:
                raise ValueError('Unknown account')
            db.execute('DELETE FROM sessions WHERE username=?', (username,))
