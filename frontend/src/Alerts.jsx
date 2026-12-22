import React, { useEffect, useRef, useState } from 'react';
import { Bell, Check, ChevronLeft, ChevronRight, CircleCheck, Clock, MinusCircle, RefreshCw, Save, TrendingUp } from 'lucide-react';
import { apiRequest, number } from './data';
import './inbox.css';

export function AlertReason({ alert }) {
  const zero = alert.reason === 'zero';
  const Icon = zero ? MinusCircle : TrendingUp;
  return <div className={'alert-reason ' + (zero ? 'inbox-zero' : 'inbox-high')}>
    <Icon size={18} aria-hidden="true"/>
    <div>{zero ? 'Công suất bằng 0 kW' : 'Vượt ngưỡng theo giờ'}
      {!zero && <small>{number(alert.power_kw)} kW · Ngưỡng {number(alert.threshold_kw)} kW</small>}
    </div>
  </div>;
}

function AlertReview({ alert, save, busy }) {
  const [note, setNote] = useState(alert.note);
  const reviewed = Boolean(alert.acknowledged_at);
  return <article className="alert-review">
    <div>
      <div className="review-heading">
        <time dateTime={alert.source_local_time.replace(' ','T')}>{alert.source_local_time}</time>
        <span className={reviewed ? 'reviewed' : 'pending'}>
          {reviewed ? <CircleCheck size={14} aria-hidden="true"/> : <Clock size={14} aria-hidden="true"/>}
          {reviewed ? 'Đã xác nhận' : 'Chờ xem xét'}
        </span>
      </div>
      <AlertReason alert={alert}/>
    </div>
    <form onSubmit={e => { e.preventDefault(); save(alert, note); }}>
      <label>Ghi chú cá nhân<input value={note} maxLength={500} disabled={busy}
        onChange={e => setNote(e.target.value)} placeholder="Có thể để trống" /></label>
      <button disabled={busy || (alert.version > 0 && note.trim() === alert.note)}>
        {alert.version ? <Save size={16} aria-hidden="true"/> : <Check size={16} aria-hidden="true"/>}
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
  const summary = useRef(null);
  const reviewed = items?.filter(row => row.version > 0).length;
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
  function showPage(nextPage) {
    setPage(nextPage);
    summary.current?.scrollIntoView?.({block:'nearest'});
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
  return <section className="panel meter-alerts" aria-label="Cảnh báo tiêu thụ">
    <div className="panel-title"><div><h2>Cảnh báo tiêu thụ</h2>
      <p>Các khoảng 15 phút có công suất bằng 0 hoặc vượt ngưỡng theo giờ của công tơ.</p></div>
      <button className="detail-button" disabled={busy} onClick={load}>
        {items ? <RefreshCw size={16} aria-hidden="true"/> : <Bell size={16} aria-hidden="true"/>}
        {busy ? 'Đang xử lý…' : items ? 'Tải lại cảnh báo' : 'Xem cảnh báo'}
      </button></div>
    {error && <p className="message error" role="alert">{error}</p>}
    {items && <><p className="review-count" role="status" ref={summary}>
      {reviewed === items.length ? <CircleCheck size={16} aria-hidden="true"/> : <Clock size={16} aria-hidden="true"/>}
      {items.length
        ? `Đã xác nhận ${reviewed} / ${items.length} cảnh báo`
        : 'Không có cảnh báo trong khoảng ngày đã chọn.'}
    </p>
      {items.slice(page*8, (page+1)*8).map(row =>
        <AlertReview key={row.window_start_ms + '-' + row.version} alert={row} busy={busy} save={save} />)}
      {items.length > 8 && <div className="pagination">
        <button disabled={busy || page === 0} onClick={() => showPage(page-1)}><ChevronLeft size={16} aria-hidden="true"/>Cảnh báo trước</button>
        <span>Trang {page+1}/{Math.ceil(items.length/8)}</span>
        <button disabled={busy || (page+1)*8 >= items.length} onClick={() => showPage(page+1)}>Cảnh báo tiếp<ChevronRight size={16} aria-hidden="true"/></button>
      </div>}</>}
  </section>;
}
