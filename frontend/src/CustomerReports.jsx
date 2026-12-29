import React, {useEffect, useState} from 'react';
import {ArrowUpRight, Check, CircleCheck, RefreshCw} from 'lucide-react';
import {apiRequest} from './data';
import {AlertReason} from './Alerts';

// Only query the account store. The meter feed runs a separate energy query.
export function useAdminFeed(path, token, onExit) {
  const [data,setData] = useState(null);
  const [error,setError] = useState('');
  const [revision,reload] = useState(0);
  useEffect(()=>{
    if (!token) return;
    const controller = new AbortController();
    const {signal} = controller;
    let loading = false;
    async function poll() {
      if (document.hidden || loading) return;
      loading = true;
      try {
        const result = await apiRequest(path,{token,signal});
        if (!signal.aborted) { setData(result); setError(''); }
      } catch (err) {
        if (signal.aborted) return;
        if (err.status===401) onExit(err.message);
        else { setError(err.message); if(err.status===403) setData(null); }
      } finally { loading=false; }
    }
    poll();
    const timer = setInterval(poll,10000);
    document.addEventListener('visibilitychange',poll);
    return ()=>{
      controller.abort(); clearInterval(timer);
      document.removeEventListener('visibilitychange',poll);
    };
  },[path,token,revision]);
  return {data,error,reload:()=>reload(v=>v+1)};
}

export function useCustomerReports(token, onExit) {
  const feed=useAdminFeed('/admin/alert-reports',token,onExit);
  const rows=feed.data?.items || [];
  return {...feed,rows,pending:rows.filter(r=>!r.received_at)};
}

function when(utc) {
  return new Date(utc).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
}

export function CustomerReports({inbox,onDay}) {
  const {rows,error,pending,reload}=inbox.reports;
  const [showAll,toggle]=useState(false);
  const [limit,more]=useState(6);
  const [saving,save]=useState(false);
  const [notice,notify]=useState('');
  const items=showAll?rows:pending;
  async function receive(row) {
    save(true); notify('');
    try {
      const result=await apiRequest('/admin/alert-reports/'+row.report_id+'/receive',
        {token:inbox.token,method:'PUT'});
      notify('Đã tiếp nhận báo cáo của '+row.username+' · '+row.meter_id+' ('+result.received_by+').');
    } catch (err) {
      if (err.status===401) return inbox.onExit(err.message);
      notify(err.status===404?'Khách hàng đã thay đổi hoặc rút báo cáo.':err.message);
    } finally {save(false);reload();}
  }
  return <div className="customer-reports">
    <div className="report-tools">
      <select aria-label="Trạng thái báo cáo" value={showAll?'all':'pending'}
        onChange={e=>{toggle(e.target.value==='all'); more(6);notify('');}}>
        <option value="pending">Chờ tiếp nhận ({pending.length})</option>
        <option value="all">Tất cả báo cáo ({rows.length})</option>
      </select>
      <button onClick={reload}><RefreshCw size={15}/>Tải lại</button>
    </div>
    {error && <p role="alert">Chưa tải được báo cáo mới. {error}</p>}
    {notice && <p role="status">{notice}</p>}
    {!error && !items.length && <p className="inbox-empty"><CircleCheck size={24}/>
      {showAll?'Chưa có báo cáo của khách hàng.':'Không có báo cáo chờ tiếp nhận.'}</p>}
    {items.slice(0,limit).map(row=><section key={row.report_id} className="report-row">
      <div><strong>{row.meter_id} · {row.username}</strong>
        <time>Kỳ đo {row.source_local_time.split(' ')[1].slice(0,5)} ngày {row.source_local_time.slice(0,10).split('-').reverse().join('/')}</time></div>
      <AlertReason alert={row}/>
      {row.message && <p className="report-message">{row.message}</p>}
      <div className="report-actions">
        <small>Gửi lúc {when(row.reported_at)}
          {row.received_at && <span>Đã tiếp nhận bởi {row.received_by} · {when(row.received_at)}</span>}
        </small>
        <button onClick={()=>onDay(row)}>Xem ngày<ArrowUpRight size={15}/></button>
        {!row.received_at && <button className="save-feedback" disabled={saving} onClick={()=>receive(row)}><Check size={16}/>Tiếp nhận</button>}
      </div>
    </section>)}
    {items.length>limit && <button onClick={()=>more(v=>v+6)}>Xem thêm báo cáo</button>}
  </div>;
}
