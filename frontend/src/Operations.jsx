import React,{useState} from 'react';
import {number} from './data';

const labels={quality:'Kiểm tra nguồn',iceberg:'Tạo bảng Iceberg',dbt_star:'Dựng mô hình dbt',lineage:'Đối chiếu hai nhánh',publish:'Xuất ClickHouse'};
const aliases={stg_silver:'Bảng trung gian',dim_time:'Khung giờ',dim_date:'Ngày đo',dim_meter:'Công tơ',
  fact_alert:'Kỳ cảnh báo',fact_energy:'Số đo điện',monthly_usage:'Báo cáo tháng'};
const rules={rows:'Đủ bản ghi nguồn',accepted:'Đúng định dạng và khóa',quarantined:'Không còn bản ghi lỗi',days:'Đủ ngày theo công tơ',complete_days:'Đủ 96 kỳ mỗi ngày'};
const issues={duplicate:'Trùng số đo',power:'Công suất không hợp lệ',conflict:'Xung đột giá trị',unknown_meter:'Sai công tơ',timestamp:'Lệch mốc giờ',schema:'Sai cấu trúc',metadata:'Sai nhãn'};

export function Operations({data}) {
  const [section,switchTo]=useState('run');
  const [model,setModel]=useState('monthly_usage');
  const {lineage,operations:run,quality_gate:q,drill}=data;
  if(!lineage || !run || !q)return null;
  const node=lineage.models[model];
  return <section className="control-room">
    <div className="ops-links" aria-label="Xem kết quả kiểm tra">
      {[['run','Vận hành'],['quality','Chất lượng'],['trace','Nguồn gốc dữ liệu']].map(([key,label])=>
        <button key={key} aria-pressed={section===key} onClick={()=>switchTo(key)}>{label}</button>)}
    </div>
    {section==='run' && <>
      <div className="ops-head"><div><h2>Quy trình Airflow</h2><p>Lần chạy đã xuất · {new Date(run.last_success*1000).toLocaleString('vi-VN')}</p></div>
        <b>✓ Hoàn thành trong {number(run.elapsed)} giây</b></div>
      <ol className="ops-steps">{Object.entries(run.tasks).map(([id,t],i)=>
        <li key={id}><span>0{i+1}</span><b>{labels[id]}</b><small>{number(t.seconds)} giây</small></li>)}</ol>
      <div className="ops-detail"><span>RAM đỉnh của tác vụ Airflow <b>{number(run.peak_bytes/1048576,1)} MiB</b></span>
        <span>Kiểm thử dbt <b>{lineage.tests} đạt</b></span>
        <span>Đối chiếu Gold <b>{lineage.matched} dòng khớp</b></span></div>
    </>}
    {section==='quality' && <div className="ops-cols">
      <div><h2>Kiểm tra dữ liệu UCI</h2><p>Great Expectations · {number(q.accepted,0)} số đo đạt yêu cầu</p>
      {Object.entries(q.checks).map(([k,ok])=><div className="ops-line" key={k}><span>{rules[k]}</span><b>{ok?'✓ Đạt':'Lỗi'}</b></div>)}</div>
      <div><h2>Bản ghi cách ly</h2><p>Nguồn UCI có {q.quarantined} bản ghi phải cách ly.</p>
        {drill && <><p className="exercise">Lần thử riêng với dữ liệu lỗi · Đã cách ly {number(drill.quarantined,0)} / {number(drill.rows,0)} dòng.</p>
        {Object.entries(drill.reasons).map(([k,v])=><div className="ops-line" key={k}><span>{issues[k]}</span><b>{number(v,0)}</b></div>)}</>}
      </div></div>}
    {section==='trace' && <div className="trace">
      <h2>Truy xuất nguồn gốc</h2><p>Chọn một bảng để xem số dòng, các bảng đầu vào và dấu kiểm tra của mã SQL.</p>
      <div className="trace-map"><div><small>01 · Dữ liệu nguồn</small><b>CSV UCI → Bronze → Silver</b>
        <p>Phiên bản Silver</p><code>{data.tables.find(t=>t.name==='silver')?.snapshot}</code></div>
        <div><small>02 · Mô hình dbt</small><div className="trace-buttons">
        {Object.keys(aliases).map(k=><button key={k} aria-pressed={model===k} onClick={()=>setModel(k)}>{aliases[k]}</button>)}</div></div>
        <div><small>03 · Đầu ra đối chiếu</small><b>Gold → ClickHouse</b><p>Đối chiếu bảng tháng và từng kỳ đo trước khi xuất.</p></div></div>
      <div className="trace-node"><b>{model} · {number(node.rows,0)} dòng</b>
        <p>Đầu vào · {node.parents.join(' · ')||'silver.parquet'}</p>
        <details><summary>Mã SHA-256 và lần chạy dbt</summary><p>SQL · {node.sql_sha256}</p><p>CSV · {lineage.source_sha256}</p>
          <p>Parquet · {lineage.parquet_sha256}</p><p>dbt · {lineage.invocation}</p></details></div>
    </div>}
  </section>;
}
