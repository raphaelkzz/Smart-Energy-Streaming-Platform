import React, { useState } from 'react';
import { ArrowUpRight, Gauge } from 'lucide-react';
import { number } from './data';

const tones = ['#047c60', '#afdc64', '#459cc4', '#f0b454', '#a9c8be'];
const energy = item => Number(item.energy_kwh);

function Breakdown({ ranked, total }) {
  const parts = ranked.length <= tones.length ? ranked : [
    ...ranked.slice(0, 4),
    { meter_id: `${ranked.length - 4} công tơ khác`, energy_kwh: ranked.slice(4).reduce((sum, item) => sum + energy(item), 0) },
  ];
  let offset = 0;
  const slices = parts.map((item, i) => {
    const percent = energy(item) / total * 100;
    const slice = { label: item.meter_id, percent, offset, color: tones[i] };
    offset += percent;
    return slice;
  });
  return <section className="panel breakdown">
    <div className="panel-title"><h2>Tỷ trọng tiêu thụ</h2></div>
    <div className="distribution">
      <div className="donut" aria-hidden="true">
        <svg viewBox="0 0 118 118">
          {slices.map(slice => <circle key={slice.label} cx="59" cy="59" r="49" pathLength="100"
            stroke={slice.color} strokeWidth="18" fill="none" transform="rotate(-90 59 59)"
            strokeDasharray={`${slice.percent} ${100-slice.percent}`} strokeDashoffset={-slice.offset}/>)}
        </svg>
        <span><strong>{number(slices[0].percent, 1)}%</strong>{slices[0].label}</span>
      </div>
      <ul>{slices.map(slice => <li key={slice.label}>
        <i style={{background: slice.color}}/>{slice.label}<b>{number(slice.percent, 1)}%</b>
      </li>)}</ul>
    </div>
  </section>;
}

export function EnergyOverview({ summary, total, onSelect }) {
  const [sortBy, setSortBy] = useState('energy');
  const ranked = [...summary].sort((a,b) => energy(b) - energy(a));
  const rows = sortBy === 'energy' ? ranked : [...summary].sort((a,b) =>
    sortBy === 'peak' ? Number(b.peak_power_kw) - Number(a.peak_power_kw) : a.meter_id.localeCompare(b.meter_id));
  const showBreakdown = total > 0 && summary.length > 1;
  return <div className={showBreakdown ? 'overview with-chart' : 'overview'}>
    <section className="panel meter-list">
      <div className="panel-title">
        <div><h2>Điện năng theo công tơ</h2><p>Chọn công tơ để xem biểu đồ và từng kỳ đo.</p></div>
        <select aria-label="Sắp xếp công tơ" value={sortBy} onChange={event=>setSortBy(event.target.value)}>
          <option value="energy">Tiêu thụ cao nhất</option>
          <option value="peak">Công suất cao nhất</option>
          <option value="meter">Mã công tơ A–Z</option>
        </select>
      </div>
      <table className="meter-table">
        <thead><tr><th>Công tơ</th><th>Điện năng</th><th>Công suất đỉnh</th><th>Số kỳ đo</th><th><span className="sr-only">Chi tiết</span></th></tr></thead>
        <tbody>{rows.map(item => <tr key={item.meter_id}>
          <td><button className="meter-button" onClick={()=>onSelect(item.meter_id)}><Gauge size={17}/>{item.meter_id}</button></td>
          <td><strong>{number(item.energy_kwh)} <small>kWh</small></strong>
            <div className="energy-track"><div style={{width: total ? `${energy(item)/energy(ranked[0])*100}%` : '0%'}}/></div></td>
          <td><span>Công suất đỉnh</span>{number(item.peak_power_kw)} <small>kW</small></td>
          <td><span>Số kỳ đo</span>{number(item.windows,0)}</td>
          <td><button className="open-meter" aria-label={`Xem ${item.meter_id}`} title={`Xem chi tiết ${item.meter_id}`} onClick={()=>onSelect(item.meter_id)}><ArrowUpRight size={18}/></button></td>
        </tr>)}</tbody>
      </table>
    </section>
    {showBreakdown && <Breakdown ranked={ranked} total={total}/>}
  </div>;
}
