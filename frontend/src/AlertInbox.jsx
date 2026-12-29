import React, {useEffect, useRef, useState} from 'react';
import {createPortal} from 'react-dom';
import {ArrowUpRight, Bell, BellOff, Check, ChevronLeft, ChevronRight, CircleCheck,
  Gauge, Info, MinusCircle, Pencil, RefreshCw, TrendingUp, X} from 'lucide-react';
import {apiRequest} from './data';
import {AlertReason, decisions, FeedbackForm, statusText} from './Alerts';
import {CustomerReports, useCustomerReports} from './CustomerReports';
import {CustomerFeedback} from './CustomerFeedback';

export function useAlertInbox(token, onExit, admin, guest) {
  const reports=useCustomerReports(admin?token:null,onExit);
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
  return {feed,error,busy,reload,token,onExit,lastReview,setLastReview,reports,guest};
}

export function AlertBell({inbox,admin,onDay,disabled,sidebar}) {
  const [open,setOpen] = useState(false);
  const pending = admin ? inbox.reports.pending : [];
  const newest = pending[0];
  const [seen,dismiss] = useState('');
  const count = inbox.feed?.items.filter(a=>!a.acknowledged_at).length;
  function show() {
    setOpen(true);inbox.reload();
    if (admin) inbox.reports.reload();
    if (newest) dismiss(newest.report_id);
  }
  return <>
    <button className={sidebar?'nav-link inbox-bell':'inbox-bell'} aria-haspopup="dialog"
      aria-expanded={open} disabled={disabled} title="Cảnh báo điện năng bất thường"
      onClick={show}>
      <Bell size={18} aria-hidden="true"/>Cảnh báo
      {newest?<b aria-live="polite" className="has-reports">{pending.length}
        <i className="sr-only"> báo cáo khách hàng chờ tiếp nhận</i></b>:
        <b aria-live="polite" className={count?'has-alerts':''}>{inbox.error?'!':count??'…'}
          <i className="sr-only"> chưa xác nhận</i></b>}
    </button>
    {newest && !open && seen!==newest.report_id && createPortal(
      <div className="report-toast" role="status">
        <button onClick={show}><Bell size={20}/><span><strong>{pending.length} báo cáo chờ tiếp nhận</strong>
          {newest.username} · {newest.meter_id}</span></button>
        <button aria-label="Ẩn thông báo" onClick={()=>dismiss(newest.report_id)}><X size={18}/></button>
      </div>,document.body)}
    {open && createPortal(<Inbox inbox={inbox} admin={admin} onDay={onDay}
      close={()=>setOpen(false)}/>,document.body)}
  </>;
}

function Inbox({inbox,admin,onDay,close}) {
  const {feed,busy,error,reload} = inbox;
  const dialog = useRef(null);
  const list = useRef(null);
  const [meter,pick] = useState('');
  const [reason,filter] = useState('');
  const [status,select] = useState('');
  const [page,go] = useState(0);
  const [saving,save] = useState(false);
  const [notice,notify] = useState(null);
  const [editing,edit] = useState('');
  const [tab,setTab] = useState(admin && inbox.reports.pending.length?'reports':'alerts');
  const customer = !admin && !inbox.guest;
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
    && (!status || (status==='pending'?!row.acknowledged_at:
      status==='done'?Boolean(row.acknowledged_at):row.status===status)));
  const perPage = 6;
  const pages = Math.max(1,Math.ceil(matches.length/perPage));
  const current = Math.min(page,pages-1);
  async function confirm(row,fields={note:''}) {
    save(true); notify(null);
    try {
      const review = await apiRequest('/meters/'+row.meter_id+'/alerts/'+row.window_start_ms+'/review',{
        method:'PUT',token:inbox.token,body:JSON.stringify({version:row.version||0,...fields}),
      });
      inbox.setLastReview({...row,...review});
      edit('');
      notify({text:review.status==='abnormal'?'Đã gửi báo cáo '+row.meter_id+' cho quản trị viên.':
        row.status==='abnormal'?'Đã rút báo cáo và lưu phản hồi.':
        customer?'Đã lưu phản hồi cho '+row.meter_id+'.':'Đã xác nhận cảnh báo của ' + row.meter_id + '.'});
    } catch (err) {
      if (err.status===401) return inbox.onExit(err.message);
      notify({error:true, text:err.status===409?'Trạng thái đã thay đổi. Đang tải lại cảnh báo.':err.message});
    } finally { save(false); reload(); }
  }
  function change(setter) {
    return event=>{setter(event.target.value);go(0);notify(null);edit('');};
  }
  function reset() {
    pick(''); filter(''); select(''); go(0); notify(null); edit('');
  }
  function changePage(page) {
    go(page); notify(null); edit('');
    list.current?.scrollIntoView?.({block:'nearest'});
  }
  const high = rows.filter(a=>a.reason==='high').length;
  return <dialog ref={dialog} aria-labelledby="inbox-title" className="energy-inbox"
    onCancel={e=>{e.preventDefault();close();}}>
    <header>
      <span className="inbox-symbol"><Bell size={22} aria-hidden="true"/></span>
      <div>
      <h2 id="inbox-title">Cảnh báo điện năng bất thường</h2>
      <p>{admin?'Toàn bộ công tơ trong hệ thống':'Chỉ các công tơ được cấp quyền'} · UCI, tháng 1–6/2014</p>
      </div>
      <button aria-label="Đóng cảnh báo" onClick={close}><X size={20}/></button>
    </header>
    {admin && <div className="report-tabs">
      <button aria-pressed={tab==='alerts'} onClick={()=>setTab('alerts')}>Cảnh báo công tơ</button>
      <button aria-pressed={tab==='feedback'} onClick={()=>setTab('feedback')}>Phản hồi khách hàng</button>
      <button aria-pressed={tab==='reports'} onClick={()=>setTab('reports')}>Báo cáo khách hàng
        <b aria-live="polite">{inbox.reports.error?'!':inbox.reports.pending.length}</b></button>
    </div>}
    {tab==='feedback'?<div className="inbox-body">
      <CustomerFeedback inbox={inbox} onDay={row=>{close();onDay(row);}}/>
    </div>:tab==='reports'?<div className="inbox-body">
      <CustomerReports inbox={inbox} onDay={row=>{close();onDay(row);}}/>
    </div>:<div className="inbox-body">
      {error && <p role="alert">{error}</p>}
      {!feed && !error && <p className="inbox-empty" role="status">Đang tải cảnh báo…</p>}
      {feed && <>
        <div className="inbox-metrics">
          <div><Gauge size={21} aria-hidden="true"/><strong>{counts.size}/{meters.length}</strong>Công tơ có cảnh báo</div>
          <div className="inbox-high"><TrendingUp size={21} aria-hidden="true"/><strong>{high}</strong>Kỳ vượt ngưỡng</div>
          <div className="inbox-zero"><MinusCircle size={21} aria-hidden="true"/><strong>{rows.length-high}</strong>Kỳ bằng 0 kW</div>
        </div>
        <div className="inbox-filters">
          <select aria-label="Lọc công tơ" value={chosen} onChange={change(pick)}>
            <option value="">Tất cả công tơ</option>
            {meters.map(id=><option key={id} value={id}>{id} ({counts.get(id)||0})</option>)}
          </select>
          <select aria-label="Loại cảnh báo" value={reason} onChange={change(filter)}>
            <option value="">Mọi loại cảnh báo</option><option value="high">Vượt ngưỡng</option><option value="zero">Bằng 0 kW</option>
          </select>
          <select aria-label="Lọc trạng thái" value={status} onChange={change(select)}>
            <option value="">Mọi trạng thái</option><option value="pending">Chưa xem</option><option value="done">Đã xem</option>
            {customer && Object.entries(decisions).map(([id,[label]])=><option key={id} value={id}>{label}</option>)}
          </select>
        </div>
        <div className="inbox-caption" ref={list}>
          <p aria-live="polite"><strong>{matches.length} kỳ đo</strong> · Mới nhất trước</p>
          {(chosen || reason || status) && <button onClick={reset}><X size={14} aria-hidden="true"/>Xóa bộ lọc</button>}
        </div>
        {notice && <p role={notice.error?'alert':'status'}>{notice.text}</p>}
        {!matches.length && <p className="inbox-empty">
          <BellOff size={26} aria-hidden="true"/>
          {!meters.length?'Tài khoản chưa được cấp công tơ.':'Không có cảnh báo phù hợp.'}
        </p>}
        {matches.slice(current*perPage,(current+1)*perPage).map(row=>{
          const [day,time] = row.source_local_time.split(' ');
          const key = row.meter_id+':'+row.window_start_ms;
          return <article key={key}>
            <div><strong>{row.meter_id}</strong>
              <time dateTime={day+'T'+time}>{time.slice(0,5)} · {day.split('-').reverse().join('/')}</time>
            </div>
            <AlertReason alert={row}/>
            <div className="inbox-actions">
              {customer?<button className={'feedback-toggle '+(row.status||'')} aria-expanded={editing===key}
                disabled={saving} onClick={()=>{edit(editing===key?'':key);notify(null);}}>
                {statusText(row)}{row.acknowledged_at && <Pencil size={13} aria-hidden="true"/>}</button>:
              row.acknowledged_at?<b><CircleCheck size={16} aria-hidden="true"/>Đã xác nhận</b>:
              <button disabled={busy||saving} onClick={()=>confirm(row)}><Check size={16} aria-hidden="true"/>Xác nhận</button>}
              <button onClick={()=>{close();onDay(row);}}>Xem ngày<ArrowUpRight size={16} aria-hidden="true"/></button>
            </div>
            {customer && editing===key && <FeedbackForm key={row.version} row={row} busy={saving}
              cancel={()=>edit('')} submit={fields=>confirm(row,fields)}/>}
          </article>;
        })}
        <p className="inbox-help"><Info size={16} aria-hidden="true"/>Mỗi kỳ đo dài 15 phút. Cần kiểm tra thêm để xác định nguyên nhân bất thường.</p>
      </>}
    </div>}
    {tab!=='alerts'?<footer>{tab==='feedback'?'Phản hồi':'Báo cáo'} tự cập nhật mỗi 10 giây khi mở ứng dụng.</footer>:<footer>
      <button disabled={busy||saving} aria-busy={busy} onClick={reload}><RefreshCw size={15} aria-hidden="true"/>Tải lại</button>
      <span>Tự cập nhật mỗi phút</span>
      {pages>1 && <div>
        <button aria-label="Trước" disabled={!current} onClick={()=>changePage(current-1)}><ChevronLeft size={18}/></button>
        <b aria-live="polite">{current+1} / {pages}</b>
        <button aria-label="Sau" disabled={current===pages-1} onClick={()=>changePage(current+1)}><ChevronRight size={18}/></button>
      </div>}
    </footer>}
  </dialog>;
}
