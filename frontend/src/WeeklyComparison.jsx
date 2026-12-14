import React, { useEffect, useState } from 'react';
import { apiRequest, number } from './data';

function shift(day, offset) {
  const date = new Date(day + 'T00:00:00Z');
  date.setUTCDate(date.getUTCDate() + offset);
  return date.toISOString().slice(0, 10);
}

function weekLabel(start) {
  const short = day => day.slice(5).split('-').reverse().join('/');
  return short(start) + ' – ' + short(shift(start, 6));
}

// The first full week starts on 6 January. A comparison requires its successor.
const mondays = [];
for (let day = '2014-01-13'; day <= '2014-06-23'; day = shift(day, 7)) {
  mondays.push(day);
}

function bandLabel(hour) {
  const label = value => String(value).padStart(2, '0') + ':00';
  return label(hour) + '–' + label(hour + 4);
}

function ChangeChart({ result }) {
  const { weeks, intervals, percent } = result;
  const delta = Number(result.delta);
  const change = delta > 0 ? 'Tăng' : 'Giảm';
  const maximum = Math.max(...intervals.flatMap(item => [Number(item.current), Number(item.previous)]));
  const highlights = intervals.filter(item => item.highlight);
  const share = highlights.length === 1 && delta !== 0 ? Number(highlights[0].delta) / delta : null;
  return <>
    <div className="week-totals">
      {weeks.map((week, index) => <div key={week.start}>
        <span><i className={index ? 'current-week' : 'prior-week'} />{weekLabel(week.start)}</span>
        <strong>{number(week.kwh)} kWh</strong>
        <small>{week.received}/672 kỳ đo</small>
      </div>)}
      <div>
        <span>Chênh lệch</span>
        <strong>{delta === 0 ? 'Bằng nhau' : change + ' ' + number(Math.abs(delta)) + ' kWh'}</strong>
        <small>{percent === null ? 'Tuần trước bằng 0 kWh' : number(Math.abs(Number(percent))) + '% so với tuần trước'}</small>
      </div>
    </div>
    {highlights.length > 0 && <p className="week-insight">
      {change} nhiều nhất vào {highlights.map(item => bandLabel(item.hour)).join(', ')}
      {' '}({number(Math.abs(Number(highlights[0].delta)))} kWh{highlights.length > 1 ? ' mỗi khung' : ''}).
      {share > 0 && share <= 1 && ` Khung giờ này chiếm ${number(share * 100)}% mức ${delta > 0 ? 'tăng' : 'giảm'} của cả tuần.`}
    </p>}
    <div className="week-row week-head"><span>Khung giờ</span><span>Điện năng (kWh)</span><span>Thay đổi</span></div>
    {intervals.map(item => <div key={item.hour} className={'week-row' + (item.highlight ? ' peak-change' : '')}>
      <span>{bandLabel(item.hour)}</span>
      <div>{['previous', 'current'].map((field, index) => <div className="week-bar" key={field}>
        <span className="sr-only">{weekLabel(weeks[index].start)}</span>
        <div><i className={index ? 'current-week' : 'prior-week'}
          style={{width: maximum ? (100 * Number(item[field]) / maximum) + '%' : '0%'}} /></div>
        {number(item[field])}
      </div>)}</div>
      <strong>{Number(item.delta) > 0 ? '+' : ''}{number(item.delta)}</strong>
    </div>)}
  </>;
}

function ComparisonResult({ result }) {
  if (result.status === 'complete') return <ChangeChart result={result} />;
  if (result.status === 'dst') return <p className="message">Một trong hai tuần có ngày đổi giờ 30/03/2014. Chọn tuần khác để so sánh đủ 7 ngày.</p>;
  if (result.status === 'outside_replay') return <p className="message">Lượt phát này chỉ có một ngày. Cần dữ liệu hai tuần liên tiếp để so sánh.</p>;
  return <div className="message">Chưa đủ số đo để kết luận mức tăng giảm.
    {result.weeks.map(week => <div key={week.start}>{weekLabel(week.start)} · Đã nhận {week.received}/672 kỳ đo</div>)}
  </div>;
}

export function WeeklyComparison({ meter, from, token, onDenied, onExit }) {
  const [week, setWeek] = useState(() => mondays.find(day => day <= from && from < shift(day, 7)) || '');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    if (!week) return;
    const controller = new AbortController();
    const signal = controller.signal;
    apiRequest(`/meters/${meter}/weekly-comparison?week=${week}`, { token, signal })
      .then(data => { if (!signal.aborted) setResult(data); })
      .catch(err => {
        if (signal.aborted) return;
        if (err.status === 401) onExit(err.message);
        else if (err.status === 404) onDenied();
        else setError(err.message);
      });
    return () => controller.abort();
  }, [meter, week, token, retry]);
  return <section className="panel weekly" aria-label="So với tuần trước">
    <div className="panel-title"><div><h2>So với tuần trước</h2>
      <p>Chọn riêng một tuần từ thứ Hai đến Chủ nhật năm 2014.</p></div>
      <select aria-label="Tuần cần so sánh" value={week} onChange={event => {
        setResult(null); setError(''); setWeek(event.target.value);
      }}>
        <option value="">Chọn tuần</option>
        {mondays.map(day => <option value={day} key={day}>{weekLabel(day)}</option>)}
      </select>
    </div>
    {week && <div className="week-body" aria-live="polite">
      {error ? <div className="message error">{error} <button onClick={() => {
        setError(''); setRetry(value => value + 1);
      }}>Thử lại</button></div> : result ? <ComparisonResult result={result} /> : 'Đang so sánh…'}
    </div>}
  </section>;
}
