import React, { useEffect, useRef, useState } from 'react';
import { apiRequest, number } from './data';

function AlertReview({ alert, save, busy }) {
  const [note, setNote] = useState(alert.note);
  return <article className="alert-review">
    <div><strong>{alert.source_local_time}</strong><p>{alert.reason === 'zero'
      ? 'Công suất bằng 0 kW'
      : `Công suất ${number(alert.power_kw)} kW vượt ngưỡng ${number(alert.threshold_kw)} kW`}</p>
      <span className="badge">{alert.acknowledged_at ? 'Đã xác nhận' : 'Chờ xem xét'}</span></div>
    <form onSubmit={e => { e.preventDefault(); save(alert, note); }}>
      <label>Ghi chú cá nhân<input value={note} maxLength={500} disabled={busy}
        onChange={e => setNote(e.target.value)} placeholder="Có thể để trống" /></label>
      <button disabled={busy || (alert.version > 0 && note.trim() === alert.note)}>
        {alert.version ? 'Lưu ghi chú' : 'Xác nhận cảnh báo'}</button>
    </form>
  </article>;
}

export function Alerts({ meter, query, token, onDenied, onExit, onReview, lastReview }) {
  const [items, setItems] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [page, setPage] = useState(0);
  const controller = useRef(null);
  useEffect(() => {
    if (lastReview?.meter_id === meter) {
      setItems(rows => rows && rows.map(row =>
        row.window_start_ms === lastReview.window_start_ms && row.version < lastReview.version
          ? {...row,...lastReview} : row));
    }
  }, [lastReview, meter]);
  useEffect(() => () => controller.current?.abort(), []);
  const base = `/meters/${meter}/alerts`;

  async function perform(action) {
    controller.current?.abort();
    const active = new AbortController();
    controller.current = active;
    setBusy(true); setError('');
    try { await action(active.signal); }
    catch (err) {
      if (active.signal.aborted) return;
      if (err.status === 401) onExit(err.message);
      else if (err.status === 404) onDenied();
      else { setItems(null); setError(err.message); }
    }
    finally { if (!active.signal.aborted) setBusy(false); }
  }
  function load() {
    perform(async signal => {
      const result = await apiRequest(base + '?' + query, { token, signal });
      if (!signal.aborted) { setItems(result.items); setPage(0); }
    });
  }
  function save(alert, note) {
    perform(async signal => {
      const review = await apiRequest(`${base}/${alert.window_start_ms}/review`, {
        token, signal, method: 'PUT', body: JSON.stringify({ version: alert.version, note }),
      });
      if (!signal.aborted) onReview?.();
      if (!signal.aborted) setItems(rows => rows.map(row =>
        row.window_start_ms === alert.window_start_ms ? { ...row, ...review } : row));
    });
  }
  return <section className="panel" aria-label="Cảnh báo tiêu thụ">
    <div className="panel-title"><div><h2>Cảnh báo tiêu thụ</h2>
      <p>Các khoảng 15 phút có công suất bằng 0 hoặc vượt ngưỡng theo giờ của công tơ.</p></div>
      <button disabled={busy} onClick={load}>{busy ? 'Đang xử lý…' : items ? 'Tải lại cảnh báo' : 'Xem cảnh báo'}</button></div>
    {error && <p className="message error" role="alert">{error}</p>}
    {items && <><p className="chart-note" role="status">{items.length
      ? `${items.length} khoảng cần xem xét · Đã xác nhận ${items.filter(r => r.version > 0).length}`
      : 'Không có cảnh báo trong khoảng ngày đã chọn.'}</p>
      {items.slice(page*8, (page+1)*8).map(row =>
        <AlertReview key={row.window_start_ms + '-' + row.version} alert={row} busy={busy} save={save} />)}
      {items.length > 8 && <div className="pagination">
        <button disabled={busy || page === 0} onClick={() => setPage(page-1)}>Cảnh báo trước</button>
        <span>Trang {page+1}/{Math.ceil(items.length/8)}</span>
        <button disabled={busy || (page+1)*8 >= items.length} onClick={() => setPage(page+1)}>Cảnh báo tiếp</button>
      </div>}</>}
  </section>;
}
