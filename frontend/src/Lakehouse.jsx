import React, { useEffect, useState } from 'react';
import {
  AlarmClock, Bell, ChartColumn, ChevronDown, ChevronUp, Database, DatabaseZap,
  FileCheck2, Gauge, GitCompareArrows, History, RefreshCw, Table2,
} from 'lucide-react';
import { apiRequest, number } from './data';
import { Operations } from './Operations';
import './lakehouse.css';

function useReport(path, token, onExit) {
  const [result, setResult] = useState(null);
  const [version, reload] = useState(0);
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    setResult(null);
    apiRequest(path, { token, signal: controller.signal }).then(data => {
      if (!controller.signal.aborted) setResult({ path, data });
    }).catch(err => {
      if (controller.signal.aborted) return;
      if (err.status === 401) onExit(err.message);
      else setResult({ path, error: err.message });
    });
    return () => controller.abort();
  }, [path, token, version]);
  const refresh = () => reload(n => n + 1);
  const ready = result?.path === path;
  return [ready && result.data, ready && result.error
    ? <div className="message error" role="alert">{result.error} <button onClick={refresh}>Thử lại</button></div>
    : <div className="lake-wait" role="status"><span className="spinner" />Đang tải dữ liệu…</div>, refresh];
}

const stamp = value => new Date(value).toLocaleString('vi-VN');
const source = data => data.storage === 'clickhouse' ? 'Gold · ClickHouse' : 'Gold · Bản sao đã kiểm tra';

function StorageTables({ data }) {
  const { quality, tables } = data;
  return <section className="adm-card lake-box">
    <div className="lake-box-title"><Table2 aria-hidden="true" size={20} /><h2>Các bảng Apache Iceberg</h2></div>
    <p>{number(quality.rows - quality.unique_keys, 0)} khóa trùng · {number(quality.invalid, 0)} số đo lỗi · {number(quality.zeros, 0)} số đo bằng 0 kW. Riêng giá trị 0 chưa đủ để kết luận có sự cố.</p>
    <div className="table-scroll">
      <table aria-label="Các bảng và phiên bản Iceberg">
        <thead><tr><th>Tầng</th><th>Bảng</th><th>Số dòng</th><th>Tệp Parquet</th><th>Dung lượng</th><th>Phiên bản Iceberg</th></tr></thead>
        <tbody>{tables.map(table => {
          const layer = table.name === 'bronze' ? 'Bronze' : table.name === 'silver' ? 'Silver' : 'Gold';
          return <tr key={table.name}>
            <td><span className={'lake-layer ' + layer}>{layer}</span></td>
            <td><b>{table.name}</b></td>
            <td data-label="Số dòng">{number(table.rows, 0)}</td>
            <td data-label="Tệp Parquet">{table.files}</td>
            <td data-label="Dung lượng">{number(table.bytes / 1024, 1)} KiB</td>
            <td data-label="Phiên bản Iceberg"><code>{table.snapshot}</code></td>
          </tr>;
        })}</tbody>
      </table>
    </div>
    <p>Dung lượng tính theo các tệp Parquet của từng bảng. Tệp CSV gốc có dung lượng {number(data.source_bytes / 1048576)} MiB.</p>
  </section>;
}

export function Lakehouse({ token, onExit }) {
  const [data, wait, refresh] = useReport('/admin/lakehouse', token, onExit);
  if (!data) return wait;
  const { quality: q, reconciliation, history = [] } = data;
  const gold = data.tables.filter(t => !['bronze', 'silver'].includes(t.name));
  const metrics = [
    [Database, 'Số đo đã kiểm tra', q.rows, 'Từ ' + q.meters + ' công tơ'],
    [FileCheck2, 'Số đo tính vào tổng', q.eligible, 'Giữ riêng ' + number(q.dst, 0) + ' số đo ngày đổi giờ'],
    [GitCompareArrows, 'Chênh lệch với Flink', reconciliation.differences, 'Đối chiếu từng công tơ và kỳ đo'],
    [DatabaseZap, 'Bản ghi theo tháng', reconciliation.monthly, gold.length + ' bảng ở tầng Gold'],
  ];
  return <section className="lake">
    <div className="adm-row adm-heading">
      <div>
        <span className="eyebrow">DỮ LIỆU UCI · THÁNG 1–6/2014</span>
        <h1>Kho dữ liệu Lakehouse</h1>
        <p>{source(data)} · Lần xuất gần nhất {stamp(data.published_at || data.built_at)}</p>
      </div>
      <button className="primary" onClick={refresh}><RefreshCw size={16} aria-hidden="true" />Tải lại báo cáo</button>
    </div>
    <div className="lake-grid">
      {metrics.map(([Icon, label, value, note]) => <div key={label} className="adm-card">
        <span>{label}</span>
        <strong>{number(value, 0)}</strong>
        <i><Icon size={21} aria-hidden="true" /></i>
        <p>{note}</p>
      </div>)}
    </div>
    <Operations data={data} />
    <StorageTables data={data} />
    <section className="adm-card lake-box">
      <div className="lake-box-title"><History aria-hidden="true" size={20} /><h2>Lịch sử xuất dữ liệu</h2></div>
      <p>Thời gian xử lý theo lô tính đến khi kiểm tra xong. Chỉ hiển thị những lần xuất thành công.</p>
      {!history.length && <p>Chưa có lịch sử xuất dữ liệu.</p>}
      {history.slice().reverse().map(run => <div key={run.built_at} className="lake-run">
        <time dateTime={run.built_at}>{stamp(run.built_at)}</time>
        <span>{number(run.rows, 0)} số đo</span>
        <b>{number(run.seconds)} giây</b>
      </div>)}
    </section>
  </section>;
}

function monthlyChange(current, previous) {
  if (!previous) return 'Chưa có tháng trước để so sánh';
  if (Number(previous.kwh) === 0) return 'Tháng trước bằng 0 kWh';
  const change = 100 * (current.kwh / previous.kwh - 1);
  if (!change) return 'Bằng tháng trước';
  return (change > 0 ? 'Tăng ' : 'Giảm ') + number(Math.abs(change)) + '% so với tháng trước';
}

function MonthlyChart({ data, selected, choose }) {
  const rows = data.items;
  const index = selected ?? rows.length - 1;
  const current = rows[index];
  if (!current) return <p className="chart-note">Chưa có số đo theo tháng.</p>;
  const max = Math.max(1, ...rows.map(r => Number(r.kwh)));
  const peakHour = Number(current.peak_hour);
  return <>
    <div className="lake-comparison">
      <div className="lake-bars" role="group" aria-label="Chọn tháng để so sánh">
        {rows.map((r, i) => <button key={r.month_id} aria-pressed={index === i} onClick={() => choose(i)}>
          <span>Tháng {i + 1}</span>
          <span className="lake-track"><i style={{ width: (100 * r.kwh / max) + '%' }} /></span>
          <b>{number(r.kwh)} kWh</b>
        </button>)}
      </div>
      <div className="lake-insight" aria-live="polite" aria-atomic="true">
        <strong>Tháng {index + 1} · {monthlyChange(current, rows[index - 1])}</strong>
        <dl>
          <div><dt><AlarmClock size={16} aria-hidden="true" />Giờ dùng nhiều điện nhất</dt>
            <dd>{Number(current.kwh) > 0 ? peakHour + 'h–' + (peakHour + 1) + 'h' : '—'}</dd>
          </div>
          <div><dt><Gauge size={16} aria-hidden="true" />Công suất cao nhất</dt><dd>{number(current.peak_kw)} kW</dd></div>
          <div><dt><Bell size={16} aria-hidden="true" />Kỳ đo có cảnh báo</dt><dd>{number(current.alerts, 0)}</dd></div>
        </dl>
      </div>
    </div>
    <p className="chart-note">{source(data)} · Tổng điện năng phụ thuộc số ngày trong tháng. Tháng 3 bỏ qua ngày đổi giờ 30/03.</p>
  </>;
}

export function Monthly({ meter, token, onExit }) {
  const [open, setOpen] = useState(false);
  const [selected, choose] = useState(null);
  const [data, wait] = useReport(open ? '/meters/' + meter + '/monthly' : null, token, onExit);
  return <section className="panel lake-month">
    <div className="panel-title">
      <div>
        <h2>Xu hướng 6 tháng</h2>
        <p>{meter} · Tháng 1–6/2014 · Bộ lọc ngày không áp dụng cho biểu đồ này.</p>
      </div>
      <button className="detail-button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? <><ChevronUp size={16} aria-hidden="true" />Thu gọn</>
          : <><ChartColumn size={16} aria-hidden="true" />So sánh theo tháng<ChevronDown size={16} aria-hidden="true" /></>}
      </button>
    </div>
    {open && (data ? <MonthlyChart data={data} selected={selected} choose={choose} /> : wait)}
  </section>;
}
