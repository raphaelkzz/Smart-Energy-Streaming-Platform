import React, {useMemo, useState} from 'react';
import {ArrowUpRight, CircleCheck, CircleHelp, Clock, RefreshCw, TriangleAlert} from 'lucide-react';
import {useAdminFeed} from './CustomerReports';
import {AlertReason} from './Alerts';
import './feedback.css';

const states = {
  normal: ['Bình thường', CircleCheck],
  abnormal: ['Báo cáo bất thường', TriangleAlert],
  unsure: ['Chưa xác định', CircleHelp],
  pending: ['Chưa phản hồi', Clock],
};

// The operator's own acknowledgement is independent of each customer's decision.
export function feedbackRows(alerts, {assignments, items}) {
  const meters = new Map();
  for (const {meter_id,username} of assignments) {
    if (!meters.has(meter_id)) meters.set(meter_id,new Set());
    meters.get(meter_id).add(username);
  }
  const key = r=>r.meter_id+':'+r.window_start_ms;
  const windows = new Map(alerts.map(a=>[key(a),a]));
  const responded = new Set();
  const rows = [];
  for (const answer of items) {
    const alert=windows.get(key(answer));
    if (!alert) continue;
    responded.add(key(answer)+':'+answer.username);
    rows.push({...alert,...answer,former:!meters.get(answer.meter_id)?.has(answer.username)});
  }
  for (const alert of alerts) {
    for (const username of meters.get(alert.meter_id)||[]) {
      if (!responded.has(key(alert)+':'+username))
        rows.push({...alert,username,status:'pending',received_at:null});
    }
  }
  return rows;
}

export function CustomerFeedback({inbox,onDay}) {
  const {data,error,reload}=useAdminFeed('/admin/alert-feedback',inbox.token,inbox.onExit);
  const [filters,setFilters]=useState({});
  const [limit,setLimit]=useState(6);
  const rows=useMemo(()=>data && inbox.feed?feedbackRows(inbox.feed.items,data):[],[data,inbox.feed]);
  if (!data || !inbox.feed) return error || inbox.error
    ? <p role="alert">{error || inbox.error} <button onClick={()=>{reload();inbox.reload();}}>Thử lại</button></p>
    : <p className="inbox-empty" role="status">Đang tải phản hồi…</p>;

  const {meter='',user='',start='',end='',status=''}=filters;
  const change=(field,value)=>{setFilters({...filters,[field]:value});setLimit(6);};
  const names=[...new Set([...data.assignments,...data.items].map(r=>r.username))].sort();
  const invalid=start && end && start>end;
  const scope=rows.filter(r=>{
    const day=r.source_local_time.slice(0,10);
    return (!meter || meter===r.meter_id) && (!user || user===r.username)
      && (!start || day>=start) && (!end || day<=end);
  });
  const shown=status?scope.filter(r=>r.status===status):scope;
  return <div className="feedback-board">
    <div className="fb-filters">
      <label>Tài khoản<select value={user} onChange={e=>change('user',e.target.value)}>
        <option value="">Tất cả khách hàng</option>
        {names.map(name=><option key={name}>{name}</option>)}
      </select></label>
      <label>Công tơ<select value={meter} onChange={e=>change('meter',e.target.value)}>
        <option value="">Tất cả công tơ</option>
        {inbox.feed.meters.map(id=><option key={id}>{id}</option>)}
      </select></label>
      <label>Từ ngày đo<input type="date" min="2014-01-01" max="2014-06-30" value={start}
        onChange={e=>change('start',e.target.value)}/></label>
      <label>Đến ngày đo<input type="date" min="2014-01-01" max="2014-06-30" value={end}
        onChange={e=>change('end',e.target.value)}/></label>
    </div>
    {error && <p role="alert">Chưa cập nhật được phản hồi. {error}</p>}
    {invalid && <p role="alert">Ngày kết thúc phải từ ngày bắt đầu trở đi.</p>}
    <div className="fb-states" role="group" aria-label="Lọc theo trạng thái phản hồi">
      {Object.entries(states).map(([id,[label,Icon]])=>
        <button key={id} className={id} aria-pressed={status===id} onClick={()=>change('status',status===id?'':id)}>
          <strong>{scope.filter(row=>row.status===id).length}</strong><Icon size={19} aria-hidden="true"/>
          <span>{label}</span>
        </button>)}
    </div>
    <p className="fb-help">Mỗi kỳ đo tính riêng cho từng khách hàng. Chọn một ô để lọc theo trạng thái.</p>
    <div className="fb-tools">
      <strong aria-live="polite">{shown.length} kết quả</strong>
      {(meter||user||status||start||end) && <button onClick={()=>{setFilters({});setLimit(6);}}>Xóa bộ lọc</button>}
      <button onClick={reload}><RefreshCw size={14}/>Tải lại</button>
    </div>
    {!invalid && !shown.length && <p className="inbox-empty">Không có kỳ đo phù hợp.</p>}
    {shown.slice(0,limit).map(row=>{
      const [day,time]=row.source_local_time.split(' ');
      return <section className="fb-row" key={[row.username,row.meter_id,row.window_start_ms].join(':')}>
        <div><strong>{row.username} · {row.meter_id}</strong>
          <time dateTime={day+'T'+time}>{time.slice(0,5)} · {day.split('-').reverse().join('/')}</time>
          {row.former && <small>Quyền xem không còn hiệu lực</small>}
        </div>
        <AlertReason alert={row}/>
        <div><b className={row.status}>{states[row.status][0]}</b>
          {row.status==='abnormal' && <small>{row.received_at?'Đã tiếp nhận':'Chờ tiếp nhận'}</small>}
          {row.responded_at && <small>Phản hồi lúc {new Date(row.responded_at).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'})}</small>}
        </div>
        <button onClick={()=>onDay(row)}>Xem ngày<ArrowUpRight size={14}/></button>
      </section>;
    })}
    {shown.length>limit && <button className="fb-more" onClick={()=>setLimit(n=>n+6)}>Xem thêm kết quả</button>}
  </div>;
}
