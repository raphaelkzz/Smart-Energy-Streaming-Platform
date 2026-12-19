import React, {useEffect, useRef, useState} from 'react';
import {createPortal} from 'react-dom';
import {apiRequest, number} from './data';
import './inbox.css';

export function useAlertInbox(token, onExit) {
  const [feed,setFeed] = useState(null);
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  const [revision,refresh] = useState(0);
  const [lastReview,setLastReview] = useState(null);
  const reload = () => refresh(v=>v+1);
  useEffect(()=>{
    if (!token) return;
    const controller = new AbortController();
    const {signal} = controller;
    async function load() {
      setBusy(true);
      try {
        const data = await apiRequest('/alerts',{token,signal});
        if (!signal.aborted) { setFeed(data); setError(''); }
      } catch (err) {
        if (signal.aborted) return;
        setFeed(null);
        if (err.status===401) onExit(err.message);
        else setError(err.message);
      } finally { if (!signal.aborted) setBusy(false); }
    }
    load();
    function poll() { if (!document.hidden) reload(); }
    const timer = setInterval(poll,60000);
    document.addEventListener('visibilitychange',poll);
    return ()=>{
      controller.abort(); clearInterval(timer);
      document.removeEventListener('visibilitychange',poll);
    };
  },[token,revision]);
  return {feed,error,busy,reload,token,onExit,lastReview,setLastReview};
}

function Bell() {
  return <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    <path d="M18 9a6 6 0 1 0-12 0c0 5-2 6-3 8h18c-1-2-3-3-3-8M10 20q2 3 4 0M12 3V2"/>
  </svg>;
}

export function AlertBell({inbox,admin,onDay,disabled,sidebar}) {
  const [open,setOpen] = useState(false);
  const count = inbox.feed?.items.filter(a=>!a.acknowledged_at).length;
  return <>
    <button className={sidebar?'nav-link inbox-bell':'inbox-bell'} aria-haspopup="dialog"
      aria-expanded={open} disabled={disabled} title="Cảnh báo điện năng bất thường"
      onClick={()=>{setOpen(true);inbox.reload();}}>
      <Bell/>Cảnh báo
      <b aria-live="polite" className={count?'has-alerts':''}>{inbox.error?'!':count??'…'}
        <i className="sr-only"> chưa xác nhận</i></b>
    </button>
    {open && createPortal(<Inbox inbox={inbox} admin={admin} onDay={onDay}
      close={()=>setOpen(false)}/>,document.body)}
  </>;
}

function Inbox({inbox,admin,onDay,close}) {
  const {feed,busy,error,reload} = inbox;
  const dialog = useRef(null);
  const [meter,pick] = useState('');
  const [reason,filter] = useState('');
  const [status,select] = useState('');
  const [page,go] = useState(0);
  const [saving,save] = useState(false);
  const [notice,notify] = useState('');
  useEffect(()=>{
    const node = dialog.current;
    node.showModal();
    return ()=>node.close();
  },[]);
  const rows = feed?.items || [];
  const meters = feed?.meters || [];
  const chosen = meters.includes(meter) ? meter : '';
  const counts = new Map();
  for (const row of rows) counts.set(row.meter_id, (counts.get(row.meter_id)||0)+1);
  const matches = rows.filter(row=>(!chosen || row.meter_id===chosen)
    && (!reason || row.reason===reason)
    && (!status || Boolean(row.acknowledged_at)===(status==='done')));
  const pages = Math.max(1,Math.ceil(matches.length/6));
  const current = Math.min(page,pages-1);
  async function confirm(row) {
    save(true); notify('');
    try {
      const review = await apiRequest('/meters/'+row.meter_id+'/alerts/'+row.window_start_ms+'/review',{
        method:'PUT',token:inbox.token,body:JSON.stringify({version:0,note:''}),
      });
      inbox.setLastReview({...row,...review});
      notify('Đã xác nhận cho tài khoản của bạn.');
    } catch (err) {
      if (err.status===401) return inbox.onExit(err.message);
      notify(err.status===409?'Trạng thái đã thay đổi. Đã yêu cầu tải lại.':err.message);
    } finally { save(false); reload(); }
  }
  function change(setter) {
    return event=>{setter(event.target.value);go(0);notify('');};
  }
  const high = rows.filter(a=>a.reason==='high').length;
  return <dialog ref={dialog} aria-labelledby="inbox-title" className="energy-inbox"
    onCancel={e=>{e.preventDefault();close();}}>
    <header><div><small>SMART ENERGY &nbsp; / &nbsp; THÁNG 1–6 NĂM 2014</small>
      <h2 id="inbox-title">Cảnh báo điện năng bất thường</h2>
      <p>{admin?'Toàn bộ công tơ trong hệ thống':'Chỉ các công tơ được cấp quyền'} · Dữ liệu lịch sử UCI</p>
    </div><button aria-label="Đóng cảnh báo" onClick={close}>×</button></header>
    <div className="inbox-body">
      {error && <p role="alert">{error}</p>}
      {feed && <>
        <div className="inbox-metrics">
          <div><strong>{counts.size}/{meters.length}</strong>Công tơ có cảnh báo</div>
          <div><strong>{high}</strong>Kỳ vượt ngưỡng</div>
          <div><strong>{rows.length-high}</strong>Kỳ bằng 0 kW</div>
        </div>
        <div className="inbox-filters">
          <select aria-label="Lọc công tơ" value={chosen} onChange={change(pick)}>
            <option value="">Tất cả công tơ</option>
            {meters.map(id=><option key={id} value={id}>{id} ({counts.get(id)||0})</option>)}
          </select>
          <select aria-label="Loại cảnh báo" value={reason} onChange={change(filter)}>
            <option value="">Tất cả loại</option><option value="high">Vượt ngưỡng</option><option value="zero">Bằng 0 kW</option>
          </select>
          <select aria-label="Lọc trạng thái" value={status} onChange={change(select)}>
            <option value="">Mọi trạng thái</option><option value="pending">Chưa xác nhận</option><option value="done">Đã xác nhận</option>
          </select>
        </div>
        <p className="inbox-caption">{matches.length} kỳ đo · Mới nhất trước · Mỗi kỳ dài 15 phút</p>
        {notice && <p role="status">{notice}</p>}
        {!matches.length && <p className="inbox-empty">{!meters.length?'Tài khoản chưa được cấp công tơ.':'Không có cảnh báo phù hợp.'}</p>}
        {matches.slice(current*6,current*6+6).map(row=>{
          const [day,time] = row.source_local_time.split(' ');
          return <article key={row.meter_id+':'+row.window_start_ms}>
            <div><strong>{row.meter_id}</strong><time>{time.slice(0,5)} · {day.split('-').reverse().join('/')}</time></div>
            <div className={'inbox-'+row.reason}>{row.reason==='zero'?'Công suất bằng 0 kW':'Vượt ngưỡng theo giờ'}
              {row.reason==='high'&&<small>{number(row.power_kw)} kW · Ngưỡng {number(row.threshold_kw)} kW</small>}</div>
            <div className="inbox-actions">
              {row.acknowledged_at?<b>✓ Đã xác nhận</b>:
              <button disabled={busy||saving} onClick={()=>confirm(row)}>Xác nhận</button>}
              <button onClick={()=>{close();onDay(row);}}>Xem ngày ↗</button>
            </div>
          </article>;
        })}
      </>}
      <footer>
        <button disabled={busy||saving} onClick={reload}>{busy?'Đang cập nhật…':'Tải lại'}</button>
        {pages>1 && <div><button disabled={!current} onClick={()=>go(current-1)}>Trước</button>
          {current+1} / {pages}<button disabled={current===pages-1} onClick={()=>go(current+1)}>Sau</button></div>}
      </footer>
      <p className="inbox-caption">Tự cập nhật mỗi phút khi mở trang. Cảnh báo là dấu hiệu cần kiểm tra, chưa xác định nguyên nhân.</p>
    </div>
  </dialog>;
}
