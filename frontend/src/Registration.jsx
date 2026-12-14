import React, { useState } from 'react';
import { apiRequest } from './data';

export function Registration({ token, onLogin }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = token ? {token, password: form.get('password')} :
      {username: form.get('username').trim(), email: form.get('email').trim()};
    setBusy(true); setError(''); setNotice('');
    try {
      const result = await apiRequest(token ? '/auth/confirm' : '/auth/register', {
        method: 'POST', body: JSON.stringify(body),
      });
      if (token) onLogin('Email đã được xác nhận. Bạn có thể đăng nhập ngay.');
      else setNotice(result.message + ' Có thể yêu cầu gửi lại sau một phút.');
    } catch (err) {
      const messages = {
        400: 'Liên kết đã hết hạn hoặc đã dùng. Hãy đăng ký lại để nhận thư mới.',
        409: 'Tên đăng nhập đã được sử dụng. Hãy chọn tên khác khi đăng ký.',
        422: token ? 'Kiểm tra liên kết và nhập mật khẩu từ 12 đến 128 ký tự.' : 'Kiểm tra tên đăng nhập và địa chỉ email.',
        503: 'Chưa gửi được email xác nhận. Vui lòng thử lại hoặc liên hệ người quản lý.',
      };
      setError(messages[err.status] || err.message);
    } finally { setBusy(false); }
  }
  return <>
    <h2>{token ? 'Xác nhận email' : 'Tạo tài khoản'}</h2>
    <p className="muted">{token ? 'Đặt mật khẩu để hoàn tất đăng ký.' : 'Liên kết xác nhận sẽ được gửi đến hộp thư của bạn.'}</p>
    {notice && <p className="message" role="status">{notice}</p>}
    {error && <p className="message error" role="alert">{error}</p>}
    <form onSubmit={submit}>
      {token ? <label>Mật khẩu mới<input name="password" type="password" required minLength={12} maxLength={128} autoComplete="new-password" placeholder="Từ 12 ký tự" /></label> : <>
        <label>Tên đăng nhập<input name="username" autoComplete="username" required minLength={3} maxLength={64} pattern="[A-Za-z0-9_.\-]+" title="Dùng chữ cái không dấu, chữ số, dấu chấm, gạch dưới hoặc gạch ngang" /></label>
        <label>Email<input type="email" name="email" autoComplete="email" required maxLength={254} /></label>
      </>}
      <button className="primary login-button" disabled={busy}>{busy ? 'Đang xử lý…' : token ? 'Xác nhận và tạo tài khoản' : 'Gửi email xác nhận'}</button>
    </form>
    <button className="text-button" disabled={busy} onClick={()=>onLogin('')}>Quay lại đăng nhập</button>
  </>;
}
