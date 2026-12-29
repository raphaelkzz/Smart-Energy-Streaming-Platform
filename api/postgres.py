"""Persistent store for the hosted app. Meter readings remain in the read-only snapshot."""
import sqlite3
from contextlib import contextmanager

import certifi
import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

from .auth import Accounts, FEEDBACK_SCHEMA
from .data import DataUnavailable


SCHEMA = """
CREATE SCHEMA IF NOT EXISTS smart_energy_auth;
SET LOCAL search_path TO smart_energy_auth;
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY, password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','customer')),
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS grants (
    username TEXT REFERENCES users(username), meter_id TEXT NOT NULL,
    PRIMARY KEY(username,meter_id));
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY, username TEXT REFERENCES users(username),
    expires_at DOUBLE PRECISION NOT NULL);
CREATE INDEX IF NOT EXISTS session_expiry ON sessions(expires_at);
CREATE TABLE IF NOT EXISTS customer_emails (
    email TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL REFERENCES users(username));
CREATE TABLE IF NOT EXISTS alert_reviews (
    username TEXT REFERENCES users(username), run_id TEXT NOT NULL,
    model_id TEXT NOT NULL, meter_id TEXT NOT NULL, stamp BIGINT NOT NULL,
    acknowledged_at TEXT NOT NULL, note TEXT NOT NULL, version INTEGER NOT NULL,
    PRIMARY KEY(username,run_id,model_id,meter_id,stamp));
""" + FEEDBACK_SCHEMA


class Transaction:
    """Adapt the account store's fixed, parameterized statements to psycopg."""

    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, args=()):
        if sql == 'BEGIN IMMEDIATE':
            # Serialize check-then-write transactions, including concurrent grant edits.
            return self.conn.execute('LOCK TABLE users, grants, alert_reviews IN SHARE ROW EXCLUSIVE MODE')
        return self.conn.execute(sql.replace('?', '%s'), args)

    def executemany(self, sql, args):
        with self.conn.cursor() as cur:
            cur.executemany(sql.replace('?', '%s'), args)


class PostgresAccounts(Accounts):
    def __init__(self, url, hashes):
        try:
            config = conninfo_to_dict(url)
        except psycopg.Error:
            raise RuntimeError('Invalid ENERGY_DATABASE_URL') from None
        if not config.get('host') or not config.get('dbname'):
            raise RuntimeError('Missing database host or name')
        if config['host'] not in ('localhost', '127.0.0.1', '::1'):
            # Bundled libpq may look for roots outside Debian's system CA directory.
            config.update(sslmode='verify-full', sslrootcert=certifi.where())
        self.pool = ConnectionPool(
            kwargs=dict(config, row_factory=dict_row, prepare_threshold=None, connect_timeout=10),
            min_size=0, max_size=4, max_idle=45, timeout=15, open=True,
            check=ConnectionPool.check_connection)
        try:
            with self.pool.connection() as conn:
                conn.execute('SELECT pg_advisory_xact_lock(22133031)')
                conn.execute(SCHEMA)
                for name, role in [('admin_dien', 'admin'), ('demo_dien', 'customer')]:
                    created = conn.execute(
                        'INSERT INTO users(username,password_hash,role) VALUES(%s,%s,%s) '
                        'ON CONFLICT (username) DO NOTHING RETURNING username',
                        (name, hashes[name], role)).fetchone()
                    if created and role == 'customer':
                        conn.execute("INSERT INTO grants VALUES ('demo_dien','MT_002'), ('demo_dien','MT_003')")
        except Exception:
            self.pool.close()
            raise RuntimeError('Persistent account database initialization failed') from None

    def lock_login(self, db, username):
        db.execute('SELECT username FROM users WHERE username=? FOR UPDATE', (username,))

    @contextmanager
    def connect(self):
        try:
            with self.pool.connection() as conn:
                conn.execute('SET LOCAL search_path TO smart_energy_auth')
                yield Transaction(conn)
        except psycopg.errors.UniqueViolation:
            raise sqlite3.IntegrityError('Duplicate account') from None
        except (psycopg.Error, PoolTimeout):
            raise DataUnavailable() from None
