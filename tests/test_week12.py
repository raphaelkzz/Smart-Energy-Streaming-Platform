import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from api.app import create_app
from api.auth import Accounts


class Week12StaticTests(unittest.TestCase):
    def test_built_ui_same_origin_and_api_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build = root / 'frontend/dist'
            build.mkdir(parents=True)
            (build/'index.html').write_text('<html lang="vi">UI test fixture</html>',encoding='utf-8')
            (root/'secret.txt').write_text('private')
            with patch('api.app.ROOT',root):
                app=create_app(Accounts(root/'accounts.db'),object())
            with TestClient(app) as client:
                self.assertEqual(client.get('/').status_code,200)
                self.assertIn('UI test fixture',client.get('/ui/').text)
                self.assertEqual(client.get('/meters').status_code,401)
                self.assertEqual(client.get('/ui/%2e%2e/%2e%2e/secret.txt').status_code,404)
                self.assertEqual(client.get('/ui/missing.js').status_code,404)

    def test_api_can_run_without_frontend_build(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch('api.app.ROOT',root):
                app=create_app(Accounts(root/'accounts.db'),object())
            with TestClient(app) as client:
                self.assertEqual(client.get('/ui/').status_code,404)
                self.assertEqual(client.get('/health').status_code,200)
                self.assertEqual(client.get('/summary').status_code,401)
