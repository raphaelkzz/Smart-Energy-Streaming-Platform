"""Password-protected UCI snapshot. Never read the operator's local account files."""
import json
import os
import tempfile
from pathlib import Path

from argon2 import Type, extract_parameters
from argon2.exceptions import InvalidHashError

from . import alerts
from .app import create_app
from .auth import Accounts
from .data import SOURCE_START, SOURCE_END
from .snapshot import Snapshot


def initial_accounts():
    """Require both Argon2id verifiers. No passwords, defaults or anonymous fallback."""
    try:
        hashes = json.loads(os.environ['ENERGY_RENDER_HASHES'])
        if not isinstance(hashes, dict) or set(hashes) != {'admin_dien', 'demo_dien'}:
            raise ValueError
        if hashes['admin_dien'] == hashes['demo_dien']:
            raise ValueError
        for encoded in hashes.values():
            if not isinstance(encoded, str):
                raise ValueError
            settings = extract_parameters(encoded)
            if (settings.type != Type.ID or settings.salt_len < 16 or settings.hash_len < 32
                    or not 19456 <= settings.memory_cost <= 65536 or not 2 <= settings.time_cost <= 5):
                raise ValueError
    except (KeyError, ValueError, InvalidHashError, TypeError):
        raise RuntimeError('Configure ENERGY_RENDER_HASHES with both account verifiers') from None
    return hashes


def create_hosted():
    hashes = initial_accounts()
    alerts.frozen()
    data = Snapshot()
    if not data.slots('MT_002', SOURCE_START, SOURCE_END, limit=1):
        raise RuntimeError('Missing UCI data')
    if os.getenv('RENDER') and not os.getenv('ENERGY_DATABASE_URL'):
        raise RuntimeError('Configure ENERGY_DATABASE_URL on Render')
    if 'ENERGY_DATABASE_URL' in os.environ:
        from .postgres import PostgresAccounts
        accounts = PostgresAccounts(os.environ['ENERGY_DATABASE_URL'], hashes)
        app = create_app(accounts, data, hosted=True)
        app.router.add_event_handler('shutdown', accounts.pool.close)
        return app
    directory = tempfile.TemporaryDirectory(prefix='energy-hosted-')
    accounts = Accounts(Path(directory.name) / 'accounts.db')
    with accounts.connect() as db:
        db.executemany('INSERT INTO users(username,password_hash,role) VALUES(?,?,?)', [
            ('admin_dien', hashes['admin_dien'], 'admin'),
            ('demo_dien', hashes['demo_dien'], 'customer'),
        ])
        db.executemany('INSERT INTO grants VALUES(?,?)',
                       [('demo_dien', 'MT_002'), ('demo_dien', 'MT_003')])
    app = create_app(accounts, data, hosted=True)
    app.state.hosted_directory = directory
    return app
