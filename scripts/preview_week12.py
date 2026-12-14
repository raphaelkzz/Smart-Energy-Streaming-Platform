"""Disposable accounts for local UI verification; does not change real users.

The printed random password is only for this temporary loopback test server.
Ctrl+C stops the server and removes the temporary accounts and sessions.
"""
import json
import secrets
import sys
import tempfile
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from api.app import create_app
from api.auth import Accounts
from api.data import CONFIG, ClickHouse


def main():
    if not (ROOT / 'frontend/dist/index.html').is_file():
        raise SystemExit('Build frontend first')
    parent = ROOT / 'artifacts/week12'
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ui-check-', dir=parent) as temporary:
        auth = Accounts(Path(temporary) / 'accounts.sqlite3')
        password = secrets.token_urlsafe(18)
        auth.create('qa_admin',password,'admin')
        auth.create('qa_customer',password,meters=['MT_002','MT_003'])
        auth.create('qa_empty',password)
        print('Temporary QA accounts: qa_admin, qa_customer, qa_empty',flush=True)
        print('Temporary QA password: '+password,flush=True)
        print('QA database: '+str(auth.path),flush=True)
        print('Local UI: http://127.0.0.1:8000/ui/',flush=True)
        app = create_app(auth,ClickHouse(json.loads(CONFIG.read_text(encoding='utf-8'))))
        uvicorn.run(app,host='127.0.0.1',port=8000,access_log=False)


if __name__=='__main__':
    main()
