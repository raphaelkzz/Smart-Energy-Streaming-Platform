"""Customer signup. The mailbox owner sets the password after following the link."""
import os
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import urlsplit

from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from .auth import token_hash


class Signup(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str = Field(min_length=3, max_length=64, pattern=r'^[a-zA-Z0-9_.-]+$')
    email: str = Field(max_length=254, pattern=r"^[A-Za-z0-9_+%-]+(?:\.[A-Za-z0-9_+%-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$")


class Confirmation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    token: str = Field(min_length=43, max_length=43, pattern=r'^[A-Za-z0-9_-]+$')
    password: str = Field(min_length=12, max_length=128)


def send_confirmation(email, username, token):
    host = os.environ.get('ENERGY_SMTP_HOST')
    sender = os.environ.get('ENERGY_MAIL_FROM')
    origin = os.getenv('ENERGY_PUBLIC_ORIGIN', 'http://127.0.0.1:8000').rstrip('/')
    url = urlsplit(origin)
    local = {'localhost', '127.0.0.1', '::1'}
    if (not host or not sender or not url.hostname or url.username or url.password
            or url.path or url.query or url.fragment
            or not (url.scheme == 'https' or url.scheme == 'http' and url.hostname in local)):
        raise ValueError('Invalid mail configuration')
    mode = os.getenv('ENERGY_SMTP_MODE', 'starttls')
    port = int(os.getenv('ENERGY_SMTP_PORT', '465' if mode == 'ssl' else '587'))
    if mode not in ('starttls', 'ssl', 'local') or mode == 'local' and host not in local:
        raise ValueError('Invalid SMTP mode')
    message = EmailMessage()
    message['Subject'] = 'Xác nhận đăng ký Smart Energy'
    message['From'] = sender
    message['To'] = email
    message.set_content(f'Bạn đã yêu cầu tạo tài khoản {username}.\n\n'
                        f'Mở liên kết để xác nhận email và đặt mật khẩu trong 30 phút:\n'
                        f'{origin}/ui/#verify={token}\n\n'
                        'Nếu bạn không đăng ký, có thể bỏ qua thư này.')
    context = ssl.create_default_context()
    connection = (smtplib.SMTP_SSL(host, port, timeout=10, context=context) if mode == 'ssl'
                  else smtplib.SMTP(host, port, timeout=10))
    with connection as smtp:
        if mode == 'starttls':
            smtp.starttls(context=context)
        if os.environ.get('ENERGY_SMTP_USER'):
            smtp.login(os.environ['ENERGY_SMTP_USER'], os.environ.get('ENERGY_SMTP_PASSWORD', ''))
        smtp.send_message(message)


def registration_routes(app, accounts, limiter):
    def throttle(request):
        if not limiter.allow(request.client.host if request.client else 'local'):
            raise HTTPException(429, 'Vui lòng thử lại sau một phút.')

    @app.post('/auth/register', status_code=202, tags=['auth'])
    def register(body: Signup, request: Request):
        throttle(request)
        try:
            token = accounts.request_registration(body.username, body.email)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        if token:
            try:
                send_confirmation(body.email, body.username, token)
            except (OSError, ValueError, smtplib.SMTPException) as exc:
                with accounts.connect() as db:
                    db.execute('DELETE FROM registrations WHERE token_hash=?', (token_hash(token),))
                raise HTTPException(503, 'Chưa gửi được email xác nhận.') from exc
        return {'message': 'Nếu email có thể đăng ký, hãy kiểm tra hộp thư để đặt mật khẩu.'}

    @app.post('/auth/confirm', status_code=204, tags=['auth'])
    def confirm(body: Confirmation, request: Request):
        throttle(request)
        try:
            valid = accounts.confirm_registration(body.token, body.password)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        if not valid:
            raise HTTPException(400, 'Liên kết đã hết hạn hoặc đã được sử dụng.')
        return Response(status_code=204)
