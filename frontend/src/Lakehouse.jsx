import React, {useEffect, useState} from 'react';
import {apiRequest,number} from './data';
import './lakehouse.css';
import {Operations} from './Operations';

function useReport(path,token,onExit) {
  const [result,setResult]=useState(null);
  const [version,reload]=useState(0);
  useEffect(()=>{
    if(!path) return;
    const controller=new AbortController();
    setResult(null);
    apiRequest(path,{token,signal:controller.signal}).then(data=>{
      if (!controller.signal.aborted) setResult({path,data});
    }).catch(err=>{
      if(controller.signal.aborted) return;
      if(err.status===401) onExit(err.message);
      else setResult({path,error:err.message});
    });
    return ()=>controller.abort();
  },[path,token,version]);
  const refresh=()=>reload(n=>n+1);
  const ready=result?.path===path;
  return [ready && result.data,ready && result.error
    ? <p role="alert">{result.error} <button onClick={refresh}>Thử lại</button></p>
    : <p role="status">Đang tải dữ liệu…</p>,refresh];
}
const stamp=s=>new Date(s).toLocaleString('vi-VN');
const source=d=>d.storage==='clickhouse'?'Gold · ClickHouse':'Gold · Bản sao đã kiểm tra';

export function Lakehouse({token,onExit}) {
  const [data,wait,refresh]=useReport('/admin/lakehouse',token,onExit);
  if(!data)return wait;
  const q=data.quality;
  const gold=data.tables.filter(t=>!['bronze','silver'].includes(t.name));
  return <section className="lake">
    <div className="adm-row adm-heading"><div><span className="eyebrow">DỮ LIỆU UCI · 01–06/2014</span>
      <h1>Kho dữ liệu Lakehouse</h1>
      <p>{source(data)} · Lần xuất gần nhất {stamp(data.published_at||data.built_at)}</p></div>
      <button className="primary" onClick={refresh}>Tải lại báo cáo</button></div>
    <div className="lake-grid">{[
      ['Số đo đã kiểm tra',q.rows,q.meters+' công tơ'],
      ['Số đo dùng để tính điện',q.eligible,number(q.dst,0)+' số đo ngày đổi giờ được giữ riêng'],
      ['Chênh lệch với Flink',data.reconciliation.differences,'Đối chiếu từng công tơ và mốc giờ'],
      ['Bản ghi tổng hợp tháng',data.reconciliation.monthly,gold.length+' bảng Gold']
    ].map(([label,value,note])=><div key={label}><span>{label}</span><strong>{number(value,0)}</strong><p>{note}</p></div>)}</div>
    <Operations data={data}/>
    <div className="adm-card lake-box">
      <h2>Các bảng Apache Iceberg</h2>
      <p>{number(q.rows-q.unique_keys,0)} khóa trùng · {number(q.invalid,0)} số đo lỗi · {number(q.zeros,0)} số đo bằng 0 kW. Giá trị 0 chưa đủ để kết luận có sự cố.</p>
      <div className="table-scroll"><table><thead><tr><th>Tầng</th><th>Bảng</th><th>Số dòng</th><th>Tệp Parquet</th><th>Dung lượng</th><th>Phiên bản Iceberg</th></tr></thead>
      <tbody>{data.tables.map(t=><tr key={t.name}><td><b>{t.name==='bronze'?'Bronze':t.name==='silver'?'Silver':'Gold'}</b></td>
        <td>{t.name}</td><td>{number(t.rows,0)}</td><td>{t.files}</td><td>{number(t.bytes/1024,1)} KiB</td><td><code>{t.snapshot}</code></td></tr>)}</tbody></table></div>
      <p>Dung lượng tính theo các tệp Parquet của phiên bản này. CSV nguồn chiếm {number(data.source_bytes/1048576)} MiB.</p>
    </div>
    <div className="adm-card lake-box"><h2>Lịch sử các lần xuất thành công</h2>
      <p>Thời gian tính từ khi bắt đầu xử lý theo lô đến lúc kiểm tra xong. Báo cáo cập nhật khi xuất lại dữ liệu.</p>
      {(data.history||[]).slice().reverse().map((run,i)=><div key={i} className="lake-run">
        <span>{stamp(run.built_at)}</span><span>{number(run.rows,0)} số đo</span><b>{number(run.seconds)} giây</b></div>)}
    </div>
  </section>;
}

export function Monthly({meter,token,onExit}) {
  const [open,setOpen]=useState(false);
  const [index,choose]=useState(5);
  const [data,wait]=useReport(open?'/meters/'+meter+'/monthly':null,token,onExit);
  const rows=data?.items||[], current=rows[index], prev=rows[index-1];
  const max=Math.max(1,...rows.map(r=>r.kwh));
  const change=prev?.kwh>0 ? 100*(current.kwh/prev.kwh-1) : null;
  return <section className="panel lake-month">
    <div className="panel-title"><div><h2>Xu hướng 6 tháng</h2><p>Tháng 1–6/2014 · Toàn bộ lịch sử của {meter}</p></div>
      <button className="detail-button" aria-expanded={open} onClick={()=>setOpen(!open)}>{open?'Thu gọn':'So sánh theo tháng'}</button></div>
    {open&&(!data?wait:<>
      <div className="lake-bars" aria-label="Chọn tháng để so sánh">{rows.map((r,i)=>
        <button key={r.month_id} aria-pressed={index===i} onClick={()=>choose(i)}>
          <span>Tháng {i+1}</span><span className="lake-track"><i style={{width:(100*r.kwh/max)+'%'}}/></span>
          <b>{number(r.kwh)} kWh</b></button>)}</div>
      <div className="lake-insight" aria-live="polite">
        <strong>Tháng {index+1} · {change===null?(prev?'Tháng trước bằng 0 kWh':'Chưa có tháng trước để so sánh'):
          change===0?'Bằng tháng trước':(change>0?'Tăng ':'Giảm ')+number(Math.abs(change))+'% so với tháng trước'}</strong>
        <p>Khung giờ dùng nhiều điện nhất theo tổng tháng là {current.peak_hour}h–{current.peak_hour+1}h.
        Công suất cao nhất {number(current.peak_kw)} kW · {current.alerts} kỳ có cảnh báo.</p>
      </div>
      <p className="chart-note">{source(data)} · Tổng theo tháng phụ thuộc số ngày. Tháng 3 loại ngày đổi giờ 30/03. Các ngày đã lọc phía trên không giới hạn biểu đồ này.</p>
    </>)}
  </section>;
}
