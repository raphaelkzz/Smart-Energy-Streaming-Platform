import React, { useState } from 'react';
import {
  ArrowRight, Binary, Check, CircleCheck, CircleX, Database, GitBranch, GitCompareArrows,
  Layers, ListChecks, MemoryStick, Network, ShieldCheck, Workflow,
} from 'lucide-react';
import { number } from './data';

const sections = [
  ['run', 'Vận hành', Workflow],
  ['quality', 'Chất lượng', ShieldCheck],
  ['trace', 'Nguồn gốc dữ liệu', GitBranch],
];
const tasks = {
  quality: ['Kiểm tra nguồn', ListChecks],
  iceberg: ['Tạo bảng Iceberg', Layers],
  dbt_star: ['Tạo mô hình dbt', Network],
  lineage: ['Đối chiếu hai nhánh', GitCompareArrows],
  publish: ['Xuất sang ClickHouse', Database],
};
const aliases = {
  stg_silver: 'Bảng trung gian', dim_time: 'Khung giờ', dim_date: 'Ngày đo', dim_meter: 'Công tơ',
  fact_alert: 'Kỳ cảnh báo', fact_energy: 'Số đo điện', monthly_usage: 'Báo cáo tháng',
};
const rules = {
  rows: 'Đủ số đo từ nguồn', accepted: 'Đúng định dạng và khóa', quarantined: 'Không có bản ghi cần cách ly',
  days: 'Đủ ngày đo cho từng công tơ', complete_days: 'Đủ 96 kỳ mỗi ngày',
};
const issues = {
  duplicate: 'Trùng số đo', power: 'Công suất không hợp lệ', conflict: 'Xung đột giá trị', unknown_meter: 'Sai công tơ',
  timestamp: 'Lệch mốc giờ', schema: 'Sai cấu trúc', metadata: 'Sai nhãn',
};

function RunSummary({ run, lineage }) {
  return <>
    <div className="ops-head">
      <div>
        <h2>Quy trình Airflow</h2>
        <p>Lần chạy gần nhất đã xuất dữ liệu · {new Date(run.last_success * 1000).toLocaleString('vi-VN')}</p>
      </div>
      <b><CircleCheck size={16} aria-hidden="true" />Hoàn thành trong {number(run.elapsed)} giây</b>
    </div>
    <ol className="ops-steps">
      {Object.entries(run.tasks).map(([id, task]) => {
        const [label, Icon] = tasks[id] || [id, Workflow];
        return <li key={id}>
          <span><Icon size={20} aria-hidden="true" /></span>
          <b>{label}</b>
          <small>{number(task.seconds)} giây</small>
        </li>;
      })}
    </ol>
    <div className="ops-detail">
      <div><MemoryStick aria-hidden="true" size={18} />RAM đỉnh của tác vụ <b>{number(run.peak_bytes / 1048576, 1)} MiB</b></div>
      <div><Check aria-hidden="true" size={18} />Kiểm thử dbt <b>{lineage.tests} đạt</b></div>
      <div><GitCompareArrows aria-hidden="true" size={18} />Đối chiếu Gold <b>{number(lineage.matched, 0)} dòng khớp</b></div>
    </div>
  </>;
}

function Checks({ quality, drill }) {
  return <div className="ops-cols">
    <div>
      <h2>Kiểm tra dữ liệu UCI</h2>
      <p>Great Expectations · {number(quality.accepted, 0)} số đo đạt yêu cầu</p>
      {Object.entries(quality.checks).map(([key, ok]) => <div className="ops-line" key={key}>
        <span>{rules[key] || key}</span>
        {ok ? <b><CircleCheck size={15} aria-hidden="true" />Đạt</b>
          : <b className="ops-error"><CircleX size={15} aria-hidden="true" />Lỗi</b>}
      </div>)}
    </div>
    <div>
      <h2>Bản ghi cách ly</h2>
      <p>Nguồn UCI có {number(quality.quarantined, 0)} bản ghi cần cách ly.</p>
      {drill && <>
        <p className="exercise">Lần thử riêng với dữ liệu lỗi · Đã cách ly <b>{number(drill.quarantined, 0)}/{number(drill.rows, 0)}</b> dòng.</p>
        {Object.entries(drill.reasons).map(([key, value]) => <div className="ops-line" key={key}>
          <span>{issues[key] || key}</span><b>{number(value, 0)}</b>
        </div>)}
      </>}
    </div>
  </div>;
}

function Trace({ data, model, setModel }) {
  const { lineage } = data;
  const node = lineage.models[model];
  return <div className="trace">
    <h2>Truy xuất nguồn gốc</h2>
    <p>Chọn một bảng dbt để xem số dòng, nguồn đầu vào và mã kiểm tra.</p>
    <div className="trace-map">
      <div>
        <small>Nguồn dữ liệu</small><b>CSV UCI → Bronze → Silver</b>
        <p>Phiên bản Silver</p><code>{data.tables.find(t => t.name === 'silver')?.snapshot}</code>
      </div>
      <ArrowRight size={18} aria-hidden="true" />
      <div>
        <small>Mô hình dbt</small>
        <div className="trace-buttons" role="group" aria-label="Chọn bảng dbt">
          {Object.keys(aliases).map(key => <button key={key} aria-pressed={model === key} onClick={() => setModel(key)}>
            {aliases[key]}
          </button>)}
        </div>
      </div>
      <ArrowRight size={18} aria-hidden="true" />
      <div>
        <small>Đầu ra</small><b>Gold → ClickHouse</b>
        <p>Đối chiếu tổng tháng và từng kỳ đo trước khi xuất.</p>
      </div>
    </div>
    <div className="trace-node">
      <div aria-live="polite">
        <b><Binary size={18} aria-hidden="true" />{model} · {number(node.rows, 0)} dòng</b>
        <p>Đầu vào · {node.parents.join(' · ') || 'silver.parquet'}</p>
      </div>
      <details>
        <summary>Mã SHA-256 và lần chạy dbt</summary>
        <p>SQL · <code>{node.sql_sha256}</code></p>
        <p>CSV · <code>{lineage.source_sha256}</code></p>
        <p>Parquet · <code>{lineage.parquet_sha256}</code></p>
        <p>dbt · <code>{lineage.invocation}</code></p>
      </details>
    </div>
  </div>;
}

export function Operations({ data }) {
  const [section, switchTo] = useState('run');
  const [model, setModel] = useState('monthly_usage');
  const { lineage, operations, quality_gate, drill } = data;
  if (!lineage || !operations || !quality_gate) return null;
  return <section className="control-room adm-card">
    <div className="ops-links" role="group" aria-label="Xem kết quả kiểm tra">
      {sections.map(([key, label, Icon]) => <button key={key} aria-pressed={section === key} onClick={() => switchTo(key)}>
        <Icon aria-hidden="true" size={17} />{label}
      </button>)}
    </div>
    {section === 'run' && <RunSummary run={operations} lineage={lineage} />}
    {section === 'quality' && <Checks quality={quality_gate} drill={drill} />}
    {section === 'trace' && <Trace data={data} model={model} setModel={setModel} />}
  </section>;
}
