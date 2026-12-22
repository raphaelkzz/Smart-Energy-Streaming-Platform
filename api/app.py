"""Start with: python -m uvicorn api.app:create_app --factory --host 127.0.0.1."""
import hashlib
import secrets
import json
import os
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .auth import Accounts, CustomerChanged, METERS, SESSION_SECONDS, REMEMBER_SECONDS
from . import alerts, lake
from .registration import registration_routes
from .data import CONFIG, ROOT, RUN_ID, SOURCE_START, SOURCE_END, ClickHouse, DataUnavailable, metadata, source_label, to_ms
from .schemas import Identity, MeterDetail, MeterList, ReadingPage, Summary, Token


class Login(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str = Field(min_length=3, max_length=64, pattern=r'^[a-zA-Z0-9_.-]+$')
    password: str = Field(min_length=1, max_length=128)


class NewCustomer(Login):
    password: str = Field(min_length=12, max_length=128)


class BrowserLogin(Login):
    remember: bool = False


COOKIE = '__Host-smart-energy'


def session_tag(token):
    # Bind each UI tab to its original login even if another tab changes the cookie.
    return hashlib.sha256(('browser:' + token).encode()).hexdigest()


class CustomerAccess(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    active: bool
    meters: list[str] = Field(max_length=len(METERS))
    expected_active: bool
    expected_meters: list[str] = Field(max_length=len(METERS))


class LoginLimiter:
    """Single-process demo: at most 10 login attempts/client/minute, bounded keys."""
    def __init__(self):
        self.entries = {}
        self.lock = threading.Lock()

    def allow(self, key):
        now = time.monotonic()
        with self.lock:
            self.entries = {k: v for k, v in self.entries.items() if now - v[0] < 60}
            if key not in self.entries:
                if len(self.entries) >= 1024:
                    return False
                self.entries[key] = [now, 0]
            self.entries[key][1] += 1
            return self.entries[key][1] <= 10


class Review(BaseModel):
    model_config = ConfigDict(extra='forbid')
    note: str = Field(max_length=500)
    version: int = Field(ge=0)


def create_app(accounts=None, data=None, *, guest_only=False, hosted=False):
    if (guest_only or hosted) and (accounts is None or data is None):
        raise RuntimeError('Snapshot mode requires isolated accounts and data')
    if guest_only and hosted:
        raise RuntimeError('Hosted accounts and guest sessions must be isolated')
    if accounts is None or data is None:
        if not CONFIG.exists():
            raise RuntimeError('Run python -m api.manage setup first')
        config = json.loads(CONFIG.read_text(encoding='utf-8'))
        accounts = accounts or Accounts(ROOT / 'artifacts/api/accounts.sqlite3')
        data = data or ClickHouse(config)
    run_id = getattr(data, 'run_id', RUN_ID)
    meta = metadata(run_id)
    if guest_only or hosted:
        meta['source'] = data.source
    app = FastAPI(title='Smart Energy', version='1.2.0',
                  description=meta['source'] + '. Customer access is restricted to assigned meters.')
    bearer = HTTPBearer(auto_error=False)
    limiter = LoginLimiter()
    if not guest_only and not hosted:
        registration_routes(app, accounts, LoginLimiter())

    @app.middleware('http')
    async def response_headers(request, call_next):
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        # Pydantic errors can contain the password/body. Return only field locations.
        return JSONResponse(status_code=422, content={'detail': [
            {'loc': list(e['loc']), 'type': e['type']} for e in exc.errors()]})

    @app.exception_handler(DataUnavailable)
    async def unavailable(request, exc):
        return JSONResponse(status_code=503, content={'detail': 'Dữ liệu tạm thời chưa truy cập được'})

    def session(request: Request, credentials: HTTPAuthorizationCredentials = Depends(bearer)):
        token = credentials.credentials if credentials else ''
        if hosted and 'authorization' not in request.headers:
            cookie = request.cookies.get(COOKIE, '')
            if cookie and request.headers.get('x-energy-session') == session_tag(cookie):
                token = cookie
        user = accounts.resolve(token) if 0 < len(token) <= 128 else None
        if not user:
            raise HTTPException(401, 'Cần đăng nhập hoặc phiên đăng nhập đã hết hạn',
                                headers={'WWW-Authenticate': 'Bearer'})
        return user, token

    def admin(auth=Depends(session)):
        if auth[0]['role'] != 'admin':
            raise HTTPException(403, 'Chỉ tài khoản quản trị được thay đổi quyền')
        return auth[0]

    def permitted(meter_id, user):
        if meter_id not in METERS or meter_id not in accounts.allowed(user):
            # Same answer for missing and forbidden IDs; do not disclose existence.
            raise HTTPException(404, 'Không tìm thấy công tơ trong phạm vi được phép')

    def period(start: datetime = Query(default=datetime(2014, 1, 1)),
               end: datetime = Query(default=datetime(2014, 1, 2))):
        if start.tzinfo is not None or end.tzinfo is not None:
            raise HTTPException(422, 'Dùng nhãn giờ nguồn, không thêm múi giờ hoặc Z')
        if not SOURCE_START <= start < end <= SOURCE_END or end-start > timedelta(days=31):
            raise HTTPException(422, 'Khoảng thời gian phải nằm trong 01/01–30/06/2014 và không quá 31 ngày')
        if any(t.minute % 15 or t.second or t.microsecond for t in (start, end)):
            raise HTTPException(422, 'Mốc giờ phải trùng khoảng 15 phút')
        return start, end

    instance = secrets.token_hex(8)

    @app.get('/health', tags=['service'])
    def health():
        result = {'status': 'ok', 'check': 'API process only'}
        if hosted:
            result['instance'] = instance
            result['account_store'] = 'postgresql' if hasattr(accounts, 'pool') else 'temporary'
        if (guest_only or hosted) and os.getenv('RENDER_GIT_COMMIT'):
            result['commit'] = os.environ['RENDER_GIT_COMMIT']
        return result

    def limit_login(request):
        if not limiter.allow(request.client.host if request.client else 'local'):
            raise HTTPException(429, 'Thử lại sau một phút', headers={'Retry-After': '60'})

    if guest_only:
        @app.post('/auth/guest', tags=['auth'], response_model=Token)
        def guest(request: Request):
            limit_login(request)
            return Token(access_token=accounts.issue(), token_type='bearer', expires_in=SESSION_SECONDS)
    else:
        # Limit concurrent Argon2 allocations on the small hosted instance.
        slots = threading.BoundedSemaphore(2)

        def authenticate(body, request, lifetime):
            limit_login(request)
            if hosted and not slots.acquire(blocking=False):
                raise HTTPException(429, 'Máy chủ đang bận. Hãy thử lại sau vài giây.')
            try:
                token = accounts.login(body.username, body.password, lifetime)
            finally:
                if hosted:
                    slots.release()
            if not token:
                raise HTTPException(401, 'Tên đăng nhập hoặc mật khẩu chưa đúng')
            return token

        @app.post('/auth/login', tags=['auth'], response_model=Token)
        def login(body: Login, request: Request):
            token = authenticate(body, request, SESSION_SECONDS)
            return Token(access_token=token, token_type='bearer', expires_in=SESSION_SECONDS)

        if hosted:
            def browser_request(request: Request):
                if (request.headers.get('x-energy-client') != 'web' or
                        request.headers.get('sec-fetch-site', 'same-origin') != 'same-origin'):
                    raise HTTPException(403, 'Yêu cầu phải đến từ ứng dụng Smart Energy.')

            def browser_state(token, seconds):
                return dict(session=session_tag(token), expires_in=seconds,
                            persistent=hasattr(accounts, 'pool'))

            @app.post('/auth/browser', tags=['auth'], dependencies=[Depends(browser_request)])
            def browser_login(body: BrowserLogin, request: Request, response: Response):
                seconds = REMEMBER_SECONDS if body.remember else SESSION_SECONDS
                token = authenticate(body, request, seconds)
                previous = request.cookies.get(COOKIE)
                if previous:
                    accounts.logout(previous)
                response.set_cookie(COOKIE, token, max_age=seconds if body.remember else None,
                                    secure=True, httponly=True, samesite='strict', path='/')
                return browser_state(token, seconds)

            @app.get('/auth/session', tags=['auth'], dependencies=[Depends(browser_request)])
            def restore(request: Request):
                cookie = request.cookies.get(COOKIE)
                seconds = accounts.remaining(cookie) if cookie else 0
                return browser_state(cookie, seconds) if seconds else None

    @app.post('/auth/logout', status_code=204, tags=['auth'])
    def logout(request: Request, auth=Depends(session)):
        accounts.logout(auth[1])
        response = Response(status_code=204)
        if hosted and request.cookies.get(COOKIE) == auth[1]:
            response.delete_cookie(COOKIE, path='/', secure=True, httponly=True, samesite='strict')
        return response

    @app.get('/auth/me', tags=['auth'], response_model=Identity)
    def me(auth=Depends(session)):
        return dict(**auth[0], meters=accounts.allowed(auth[0]))

    @app.get('/meters', tags=['data'], response_model=MeterList)
    def meters(auth=Depends(session)):
        return dict(items=[{'meter_id': m} for m in accounts.allowed(auth[0])], metadata=meta)

    @app.get('/meters/{meter_id}', tags=['data'], response_model=MeterDetail)
    def meter(meter_id: str, auth=Depends(session)):
        permitted(meter_id, auth[0])
        return dict(meter_id=meter_id, metadata=meta)

    @app.get('/meters/{meter_id}/readings', tags=['data'], response_model=ReadingPage)
    def readings(meter_id: str, auth=Depends(session), dates=Depends(period),
                 limit: int = Query(default=100, ge=1, le=1000),
                 after_ms: int = Query(default=-1, ge=-1, le=2**63-1)):
        permitted(meter_id, auth[0])
        return dict(**data.readings(meter_id, *dates, after_ms, limit), metadata=meta)

    @app.get('/meters/{meter_id}/coverage', tags=['data'])
    def coverage(meter_id: str, auth=Depends(session), dates=Depends(period)):
        permitted(meter_id, auth[0])
        return dict(items=data.coverage(meter_id, *dates), metadata=meta)

    @app.get('/meters/{meter_id}/weekly-comparison', tags=['data'])
    def weekly_comparison(meter_id: str, week: date, auth=Depends(session)):
        permitted(meter_id, auth[0])
        start = datetime.combine(week, datetime.min.time())
        if week.weekday() != 0 or not SOURCE_START + timedelta(days=7) <= start <= SOURCE_END - timedelta(days=7):
            raise HTTPException(422, 'Chọn thứ Hai có đủ hai tuần trong phạm vi dữ liệu.')
        return data.weekly_comparison(meter_id, start)

    @app.get('/alerts', tags=['alerts'])
    def alert_inbox(auth=Depends(session)):
        return alerts.inbox(accounts, data, auth[0], run_id)

    @app.get('/meters/{meter_id}/alerts', tags=['alerts'])
    def meter_alerts(meter_id: str, auth=Depends(session), dates=Depends(period)):
        permitted(meter_id, auth[0])
        scope = (auth[0]['username'], run_id, alerts.frozen()[3], meter_id)
        return dict(items=alerts.list_alerts(accounts, data, scope, *dates), metadata=meta)

    @app.put('/meters/{meter_id}/alerts/{stamp}/review', tags=['alerts'])
    def review(meter_id: str, stamp: int, body: Review, auth=Depends(session)):
        permitted(meter_id, auth[0])
        if not to_ms(SOURCE_START) <= stamp < to_ms(SOURCE_END) or (stamp-to_ms(SOURCE_START)) % 900000:
            raise HTTPException(422, 'Mốc số đo không hợp lệ')
        start = datetime.fromisoformat(source_label(stamp))
        rows = data.readings(meter_id, start, start+timedelta(minutes=15), stamp-1, 1)['items']
        if not rows or rows[0]['window_start_ms'] != stamp or not alerts.detect(rows[0]):
            raise HTTPException(404, 'Không tìm thấy cảnh báo')
        scope = (auth[0]['username'], run_id, alerts.frozen()[3], meter_id)
        return alerts.acknowledge(accounts, auth[0], scope, stamp, body.note.strip(), body.version)

    @app.get('/summary', tags=['data'], response_model=Summary)
    def summary(auth=Depends(session), dates=Depends(period), include_dst: bool = False):
        return dict(items=data.summary(accounts.allowed(auth[0]), *dates, include_dst),
                    include_dst=include_dst, metadata=meta)

    @app.get('/meters/{meter_id}/summary', tags=['data'], response_model=Summary)
    def meter_summary(meter_id: str, auth=Depends(session), dates=Depends(period), include_dst: bool = False):
        permitted(meter_id, auth[0])
        return dict(items=data.summary([meter_id], *dates, include_dst),
                    include_dst=include_dst, metadata=meta)

    def grant(username: str, meter_id: str, user=Depends(admin)):
        if not accounts.grant(username, meter_id, True):
            raise HTTPException(404, 'Không tìm thấy khách hàng hoặc công tơ')
        return Response(status_code=204)

    def revoke(username: str, meter_id: str, user=Depends(admin)):
        if not accounts.grant(username, meter_id, False):
            raise HTTPException(404, 'Không tìm thấy khách hàng hoặc công tơ')
        return Response(status_code=204)

    if not guest_only:
        @app.get('/meters/{meter_id}/monthly', tags=['data'])
        def monthly(meter_id: str, auth=Depends(session)):
            permitted(meter_id, auth[0])
            return lake.months(data, meter_id)

        @app.get('/admin/lakehouse', tags=['admin'])
        def lake_status(user=Depends(admin)):
            release = lake.report(data)
            release.pop('monthly')
            return release

        @app.get('/admin/users', tags=['admin'])
        def customers(user=Depends(admin)):
            return dict(items=accounts.customers(), meters=list(METERS))

        @app.post('/admin/users', tags=['admin'], status_code=201)
        def create_customer(body: NewCustomer, user=Depends(admin)):
            try:
                accounts.create(body.username, body.password, role='customer')
            except sqlite3.IntegrityError as exc:
                raise HTTPException(409, 'Tên đăng nhập đã được sử dụng.') from exc
            return dict(username=body.username, active=True, email=None, meters=[])

        @app.put('/admin/users/{username}/access', tags=['admin'], status_code=204)
        def update_access(username: str, body: CustomerAccess, user=Depends(admin)):
            for ids in (body.meters, body.expected_meters):
                if len(set(ids)) != len(ids) or not set(ids).issubset(METERS):
                    raise HTTPException(422, 'Danh sách công tơ không hợp lệ.')
            try:
                found = accounts.update_customer(username, **body.model_dump())
            except CustomerChanged as exc:
                raise HTTPException(409, 'Quyền đã thay đổi. Hãy tải lại danh sách.') from exc
            if not found:
                raise HTTPException(404, 'Không tìm thấy khách hàng.')
            return Response(status_code=204)

        path = '/admin/users/{username}/meters/{meter_id}'
        app.put(path, status_code=204, tags=['admin'])(grant)
        app.delete(path, status_code=204, tags=['admin'])(revoke)

    if hosted and hasattr(accounts, 'pool'):
        # Single approved manifest. The fingerprint binds the exact set of separately
        # salted Argon2id verifiers without publishing any of them in the repository.
        @app.post('/admin/import-demo-meters', status_code=201, tags=['admin'])
        def import_demo_meters(manifest: dict[str, str], user=Depends(admin)):
            payload = json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()
            expected = 'ce484a7bd61a31bc218949e2f5081913b030212aff7b741818e4b91df6b8cd1a'
            grants = [('demo_' + meter[-3:], meter) for meter in METERS]
            if (not secrets.compare_digest(hashlib.sha256(payload).hexdigest(), expected)
                    or set(manifest) != {name for name, _ in grants}):
                raise HTTPException(422, 'Unexpected demo manifest')
            try:
                with accounts.connect() as db:
                    db.execute('BEGIN IMMEDIATE')
                    db.executemany("INSERT INTO users(username,password_hash,role) VALUES(?,?,'customer')",
                                   [(name, manifest[name]) for name, _ in grants])
                    db.executemany('INSERT INTO grants(username,meter_id) VALUES(?,?)', grants)
            except sqlite3.IntegrityError as exc:
                raise HTTPException(409, 'Account already exists, batch rolled back') from exc
            return {'created': len(grants)}

    # Serve the built customer UI from the same origin; existing API paths remain unchanged.
    ui = ROOT / 'frontend/dist'
    if (ui / 'index.html').is_file():
        @app.get('/', include_in_schema=False)
        def home():
            return RedirectResponse('/ui/')

        app.mount('/ui', StaticFiles(directory=ui, html=True), name='customer-ui')

    return app
