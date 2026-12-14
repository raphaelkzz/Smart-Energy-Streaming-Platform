"""Local operator commands. Passwords are prompted, never command-line arguments."""
import argparse
import base64
import csv
import getpass
import json
import os
import re
import secrets
import subprocess
import urllib.request

from .auth import Accounts
from .data import CONFIG, ROOT

COMPOSE = ['docker', 'compose', '-p', 'smart-energy-research', '-f', 'compose.yaml', '-f', 'compose.research.yaml']


def protect_state_directory():
    """Keep local credentials away from other ordinary OS accounts."""
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    if os.name == 'nt':
        identity = subprocess.check_output(['whoami','/user','/fo','csv','/nh'],text=True)
        sid = next(csv.reader(identity.strip().splitlines()))[1]
        subprocess.run(['icacls',str(CONFIG.parent),'/inheritance:r','/grant:r',
                        f'*{sid}:(OI)(CI)F','*S-1-5-18:(OI)(CI)F','*S-1-5-32-544:(OI)(CI)F'],
                       check=True,capture_output=True)
    else:
        CONFIG.parent.chmod(0o700)


def setup():
    protect_state_directory()
    config = json.loads(subprocess.check_output(COMPOSE + ['config', '--format', 'json'], cwd=ROOT))
    env = config['services']['clickhouse']['environment']
    auth = base64.b64encode(f"{env['CLICKHOUSE_USER']}:{env['CLICKHOUSE_PASSWORD']}".encode()).decode()
    if CONFIG.exists():
        reader = json.loads(CONFIG.read_text(encoding='utf-8'))
    else:
        reader = {'url': 'http://127.0.0.1:8123', 'user': 'api_week11_reader', 'password': secrets.token_hex(32)}
    if reader['url'] != 'http://127.0.0.1:8123' or reader['user'] != 'api_week11_reader' or not re.fullmatch('[0-9a-f]{64}', reader['password']):
        raise ValueError('Unexpected local reader configuration')
    # Strictly local provisioning with fixed identifiers, no user-provided SQL.
    statements = [
        """CREATE OR REPLACE VIEW smart_energy.api_week11_windows
        DEFINER = CURRENT_USER SQL SECURITY DEFINER AS
        SELECT meter_id,window_start_ms,window_end_ms,power_kw,energy_kwh,reading_count
        FROM smart_energy.research_records FINAL WHERE run_id='fl-full-v1' AND kind='window'""",
        """CREATE OR REPLACE VIEW smart_energy.api_week13_demo_windows
        DEFINER = CURRENT_USER SQL SECURITY DEFINER AS
        SELECT run_id,meter_id,window_start_ms,window_end_ms,power_kw,energy_kwh,reading_count
        FROM smart_energy.research_records FINAL WHERE startsWith(run_id,'w13-demo-') AND kind='window'""",
        "CREATE USER IF NOT EXISTS api_week11_reader IDENTIFIED WITH sha256_password BY '" + reader['password'] + "'",
        'GRANT SELECT ON smart_energy.api_week11_windows TO api_week11_reader',
        'GRANT SELECT ON smart_energy.api_week13_demo_windows TO api_week11_reader',
        """CREATE OR REPLACE VIEW smart_energy.api_coverage
        DEFINER = CURRENT_USER SQL SECURITY DEFINER AS
        SELECT run_id,kind,meter_id,window_start_ms,watermark_ms
        FROM smart_energy.research_records
        WHERE (run_id='fl-full-v1' OR startsWith(run_id,'w13-demo-'))
          AND kind IN ('window','audit')""",
        'GRANT SELECT ON smart_energy.api_coverage TO api_week11_reader',
        'ALTER USER api_week11_reader SETTINGS readonly=1, max_execution_time=10, max_memory_usage=268435456, max_result_rows=1001, result_overflow_mode=\'throw\''
    ]
    for sql in statements:
        request = urllib.request.Request(reader['url'] + '/', data=sql.encode(),
                                         headers={'Authorization': 'Basic ' + auth})
        with urllib.request.urlopen(request, timeout=15) as response:
            response.read()
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    if not CONFIG.exists():
        with CONFIG.open('x', encoding='utf-8') as handle:
            json.dump(reader, handle, indent=2)
    Accounts(ROOT / 'artifacts/api/accounts.sqlite3')
    print('Read-only ClickHouse account and local auth database ready; secrets remain in artifacts/api/.')


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('setup')
    create = sub.add_parser('create-user')
    create.add_argument('username')
    create.add_argument('--role', choices=['admin', 'customer'], default='customer')
    create.add_argument('--meters', nargs='*', default=[])
    reset = sub.add_parser('password')
    reset.add_argument('username')
    args = parser.parse_args()
    if args.command == 'setup':
        setup()
        return
    protect_state_directory()
    password = getpass.getpass('Password (12–128 characters): ')
    if getpass.getpass('Repeat password: ') != password:
        parser.error('Passwords do not match')
    accounts = Accounts(ROOT / 'artifacts/api/accounts.sqlite3')
    if args.command == 'create-user':
        accounts.create(args.username, password, args.role, args.meters)
    else:
        accounts.password(args.username, password)
    print('Account updated. Passwords and tokens are not printed.')


if __name__ == '__main__':
    main()
