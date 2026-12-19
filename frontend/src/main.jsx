import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Alerts } from './Alerts';
import { AlertBell, useAlertInbox } from './AlertInbox';
import { Coverage } from './Coverage';
import { WeeklyComparison } from './WeeklyComparison';
import { Registration } from './Registration';
import { allReadings, apiRequest, dailyEnergy, dateRange, number } from './data';
import './style.css';
import { AdminPanel } from './AdminPanel';
import { Monthly } from './Lakehouse';
import { GridScene } from './GridScene';
import './workspace.css';

function Bolt() {
  return <svg viewBox="0 0 24 24" width="23" height="23" aria-hidden="true"><path d="M14 2 4 14h7l-1 8 10-13h-7z" fill="currentColor" /></svg>;
}
function Brand() { return <div className="brand"><span className="brand-icon"><Bolt /></span><span>smart<span className="brand-light">energy</span><small>KHÔNG GIAN ĐIỆN NĂNG</small></span></div>; }
function Message({ children, error = false }) { return <div className={error ? 'message error' : 'message'} role={error ? 'alert' : 'status'}>{children}</div>; }

function Login({ onLogin, notice, demo, hosted }) {
  const [showPassword, reveal] = useState(false);
  const [token, setToken] = useState(() => new URLSearchParams(window.location.hash.slice(1)).get('verify'));
  const [signup, setSignup] = useState(Boolean(token));
  const [confirmed, setConfirmed] = useState('');
  useEffect(() => {
    function openConfirmation() {
      const value = new URLSearchParams(window.location.hash.slice(1)).get('verify');
      if (value) { setToken(value); setSignup(true); }
    }
    window.addEventListener('hashchange', openConfirmation);
    return () => window.removeEventListener('hashchange', openConfirmation);
  }, []);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event) {
    event.preventDefault(); setError(''); setBusy(true);
    const form = new FormData(event.currentTarget);
    try {
      const auth = await apiRequest(hosted ? '/auth/browser' : '/auth/login', { method: 'POST',
        headers: hosted ? {'X-Energy-Client':'web'} : {}, body: JSON.stringify({
        username: form.get('username').trim(), password: form.get('password'),
        ...(hosted ? {remember:form.has('remember')} : {}),
      }) });
      onLogin(auth);
    } catch (err) { setError(err.status === 401 ? 'Tên đăng nhập hoặc mật khẩu chưa đúng.' : err.message); }
    finally { setBusy(false); }
  }
  return <main className="login-page">
    <section className="login-story"><Brand /><div className="story-title">
      <h1>Điện năng qua<br/><em>từng kỳ đo.</em></h1>
      <p>Xem lúc nào bạn dùng nhiều điện nhất và so sánh mức tiêu thụ giữa các tuần, các tháng.</p>
    </div><GridScene/><small>Smart Energy &nbsp; / &nbsp; Kỹ thuật dữ liệu</small></section>
    <section className="login-form"><span className="eyebrow">CỔNG THEO DÕI ĐIỆN NĂNG</span>
      {demo ? <>
        <h2>Khám phá dữ liệu điện năng</h2>
        <p className="muted">Xem 20 công tơ từ tháng 1 đến tháng 6/2014 trên bộ dữ liệu lịch sử UCI.</p>
        {notice && <Message>{notice}</Message>}{error && <Message error>{error}</Message>}
        <button className="primary login-button" disabled={busy} onClick={async()=>{
          setBusy(true); setError('');
          try { onLogin(await apiRequest('/auth/guest', {method:'POST'})); }
          catch (err) { setError(err.message); }
          finally { setBusy(false); }
        }}>{busy ? 'Đang mở…' : 'Mở bản dùng thử →'}</button>
        <div className="login-note"><strong>Gợi ý trải nghiệm</strong>
          <p>Chọn MT_003 để xem 8 kỳ có công suất bằng 0 ngày 01/06. Với MT_002, hãy so sánh tuần 09–15/06 với tuần trước.</p>
          <p>Phiên riêng kéo dài tối đa 30 phút. Ghi chú chỉ dùng tạm trong phiên. Không nhập thông tin cá nhân.</p></div>
      </> : signup && !hosted ? <Registration token={token} onLogin={message=>{
        if (token) window.history.replaceState(null, '', window.location.pathname + window.location.search);
        setToken(null); setSignup(false); setConfirmed(message); setError('');
      }}/> : <><h2>Chào mừng trở lại</h2><p className="muted">{hosted
        ? 'Đăng nhập bằng tài khoản quản trị viên hoặc khách hàng được cấp trên Render.'
        : 'Đăng nhập để xem các công tơ được cấp quyền.'}</p>
      {confirmed && <Message>{confirmed}</Message>}
      {notice && <Message>{notice}</Message>}{error && <Message error>{error}</Message>}
      <form onSubmit={submit}><label>Tên đăng nhập<input name="username" autoComplete="username" required minLength={3} maxLength={64} disabled={busy} placeholder="Nhập tên đăng nhập" /></label>
        <div className="password-box"><label>Mật khẩu<input type={showPassword?'text':'password'} name="password" autoComplete="current-password" required maxLength={128} disabled={busy} placeholder="Nhập mật khẩu" /></label>
          <button type="button" aria-label={showPassword?'Ẩn mật khẩu':'Hiện mật khẩu'} aria-pressed={showPassword} onClick={()=>reveal(v=>!v)}>
            <svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.7"><path d="M2 12Q12 -3 22 12Q12 27 2 12Z"/><circle cx="12" cy="12" r="3"/>{showPassword&&<path d="M3 3L21 21"/>}</svg>
          </button></div>
        {hosted && <label className="remember-login"><input type="checkbox" name="remember" disabled={busy}/>
          Ghi nhớ đăng nhập 7 ngày trên thiết bị này</label>}
        <button className="primary login-button" disabled={busy}>{busy ? 'Đang đăng nhập…' : 'Đăng nhập →'}</button></form>
      <div className="login-note"><strong>Dữ liệu lịch sử UCI</strong><p>Tháng 1–6/2014 &nbsp; · &nbsp; Mỗi kỳ đo dài 15 phút</p></div>
      {hosted ? <p className="muted small">Liên hệ quản trị viên để được cấp tài khoản. Bản trình diễn sử dụng dữ liệu UCI. Không nhập thông tin cá nhân.</p>
        : <p className="muted small">Chưa có tài khoản? <button className="text-button" onClick={()=>setSignup(true)}>Đăng ký</button></p>}</>}
    </section>
  </main>;
}

function Stat({ label, value, unit, note }) {
  return <section className="stat"><span>{label}</span><div>{value}<small>{unit}</small></div><p>{note}</p></section>;
}

function PowerChart({ rows }) {
  if (!rows.length) return <Message>Chưa có số đo trong khoảng ngày này.</Message>;
  const max = Math.max(1, ...rows.map(row => Number(row.power_kw))) * 1.15;
  const x = index => 54 + index / Math.max(1, rows.length - 1) * 820;
  const y = value => 230 - Number(value) / max * 195;
  // Break the line for missing intervals and the excluded DST day.
  let previous = null;
  const path = rows.map((row, i) => {
    if (!row.consumption_evaluation_eligible) { previous = null; return ''; }
    const join = previous !== null && row.window_start_ms - previous === 900000;
    previous = row.window_start_ms;
    return `${join ? 'L' : 'M'}${x(i)},${y(row.power_kw)}`;
  }).join(' ');
  return <svg className="line-chart" viewBox="0 0 910 275" role="img" aria-label={`Biểu đồ công suất, ${rows.length} số đo. Xem giá trị chính xác trong bảng bên dưới.`}>
    {[0, 1, 2, 3, 4].map(tick => <g key={tick}><line x1="54" x2="874" y1={230-tick*48.75} y2={230-tick*48.75} stroke="#e7ece7" /><text x="44" y={234-tick*48.75} textAnchor="end">{number(max*tick/4, 1)}</text></g>)}
    <text x="15" y="17">kW</text><path d={path} fill="none" stroke="#287959" strokeWidth="2.5" strokeLinejoin="round" />
    {[0, Math.floor((rows.length-1)/2), rows.length-1].map((i, j) => <text key={j} x={x(i)} y="257" textAnchor={j===0 ? 'start' : j===2 ? 'end' : 'middle'}>{rows[i].source_local_time.slice(5,16).replace(' ', ' · ')}</text>)}
    {rows.filter(row => row.consumption_evaluation_eligible).map(row => { const i = rows.indexOf(row); return <circle key={row.window_start_ms} cx={x(i)} cy={y(row.power_kw)} r="5" fill="transparent"><title>{row.source_local_time}: {number(row.power_kw, 4)} kW</title></circle>; })}
  </svg>;
}

function DailyChart({ rows }) {
  const days = dailyEnergy(rows);
  const max = Math.max(1, ...days.map(day => day.value || 0));
  return <div className="daily-chart" role="img" aria-label="Điện năng từng ngày, đơn vị kWh; ngày đổi giờ không được cộng vào tổng.">
    {days.map(day => <div className="day-column" key={day.label} title={`${day.label}: ${day.excluded ? 'Ngày đổi giờ — không đánh giá' : number(day.value, 3)+' kWh'}`}>
      <span className="day-value">{day.excluded ? '—' : number(day.value, 0)}</span><div className="bar-track"><div className={day.excluded ? 'day-bar excluded' : 'day-bar'} style={{ height: day.excluded ? '4px' : `${Math.max(1, (day.value/max)*100)}%` }} /></div><small>{day.label.slice(8)}/{day.label.slice(5,7)}</small>
    </div>)}
  </div>;
}

function ReadingTable({ rows }) {
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(rows.length/24));
  return <section className="panel"><div className="panel-title"><div><h2>Số đo chi tiết</h2><p>Giờ ghi trong bộ dữ liệu · Mỗi khoảng 15 phút</p></div><span className="badge">{number(rows.length,0)} số đo</span></div>
    <div className="table-scroll"><table><thead><tr><th>Thời điểm</th><th>Công suất (kW)</th><th>Điện năng (kWh)</th><th>Ghi chú</th></tr></thead><tbody>
      {rows.slice(page*24,(page+1)*24).map(row => <tr key={row.window_start_ms}><td>{row.source_local_time}</td><td title={row.power_kw}>{number(row.power_kw,4)}</td><td title={row.energy_kwh}>{number(row.energy_kwh,4)}</td><td>{row.consumption_evaluation_eligible ? <span className="muted">Được tính vào tổng</span> : <span className="warning-text">Ngày đổi giờ · Không tính vào tổng</span>}</td></tr>)}
    </tbody></table></div><div className="pagination"><span>Trang {page+1} / {pages} · Hiển thị tối đa 24 dòng/trang</span><div><button disabled={page===0} onClick={()=>setPage(page-1)}>← Trước</button><button disabled={page+1>=pages} onClick={()=>setPage(page+1)}>Sau →</button></div></div>
  </section>;
}

export function Workspace({ auth, onExit }) {
  const [user, setUser] = useState(null);
  const inbox = useAlertInbox(user && auth.access_token, onExit);
  const [manage, setManage] = useState(true);
  const [meters, setMeters] = useState([]);
  const [selected, setSelected] = useState('');
  const [draft, setDraft] = useState(auth.demo ? { from:'2014-06-01', to:'2014-06-01' } : { from:'2014-01-01', to:'2014-01-07' });
  const [range, setRange] = useState(draft);
  const [formError, setFormError] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const [loggingOut, setLoggingOut] = useState(false);
  const sequence = useRef(0);
  const key = `${selected}|${range.from}|${range.to}|${refresh}`;
  const ready = result?.key === key;
  const request = (path, options={}) => apiRequest(path, { ...options, token:auth.access_token });

  useEffect(() => {
    const timeout = setTimeout(() => onExit('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.'), Math.max(0,auth.expiresAt-Date.now()));
    return () => clearTimeout(timeout);
  }, [auth, onExit]);

  useEffect(() => {
    if (manage && user?.role === 'admin') return;
    const abort = new AbortController();
    const id = ++sequence.current;
    setResult(null); setError('');
    async function load() {
      try {
        const opts = {signal:abort.signal};
        const [identity, catalog] = await Promise.all([request('/auth/me',opts),request('/meters',opts)]);
        if (abort.signal.aborted) return;
        setUser(identity); setMeters(catalog.items);
        if (identity.role === 'admin' && manage) return;
        const query = dateRange(range.from,range.to);
        if (selected && !catalog.items.some(m => m.meter_id===selected)) {
          const denied = new Error('Quyền xem công tơ đã thay đổi. Hãy quay lại tổng quan.'); denied.status = 404; throw denied;
        }
        const [summary, rows, coverage] = await Promise.all([
          request(selected ? `/meters/${selected}/summary?${query}` : `/summary?${query}`,opts),
          selected ? allReadings(request,selected,query,abort.signal) : Promise.resolve([]),
          selected ? request(`/meters/${selected}/coverage?${query}`,opts) : Promise.resolve(null),
        ]);
        if (!abort.signal.aborted && sequence.current===id) setResult({key,summary:summary.items,rows,coverage:coverage?.items});
      } catch (err) {
        if (abort.signal.aborted) return;
        if (err.status===401) onExit(err.message);
        else setError(err.message);
      }
    }
    load();
    return () => abort.abort();
  }, [key, auth.access_token, manage]);

  async function logout() {
    setLoggingOut(true);
    try { await request('/auth/logout',{method:'POST'}); onExit('Đã đăng xuất.'); }
    catch (err) { if (err.status===401) onExit('Đã đăng xuất.'); else { setResult(null); setError('Chưa hủy được phiên trên máy chủ. Vui lòng thử đăng xuất lại.'); } }
    finally { setLoggingOut(false); }
  }
  function apply(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const dates = { from: form.get('from'), to: form.get('to') };
    try { dateRange(dates.from,dates.to); setFormError(''); setDraft(dates); setRange(dates); setRefresh(v=>v+1); }
    catch (err) { setFormError(err.message); }
  }
  const summary = ready ? result.summary : [];
  const total = summary.reduce((sum,item)=>sum+Number(item.energy_kwh),0);
  const windows = summary.reduce((sum,item)=>sum+item.windows,0);
  const peak = Math.max(0,...summary.map(item=>Number(item.peak_power_kw)));
  const maxEnergy = Math.max(1,...summary.map(item=>Number(item.energy_kwh)));
  function openDay(alert) {
    const day = alert.source_local_time.slice(0,10);
    const dates = {from:day, to:day};
    setDraft(dates); setRange(dates); setFormError('');
    setManage(false); setSelected(alert.meter_id); setRefresh(v=>v+1);
    window.scrollTo(0,0);
  }
  if (user?.role === 'admin' && manage) {
    return <AdminPanel brand={<Brand/>} username={user.username} token={auth.access_token} hosted={auth.hosted && !auth.persistent}
      inbox={inbox} onDay={openDay}
      onExit={onExit} onLogout={logout} loggingOut={loggingOut} logoutError={error}
      onUsage={()=>{setSelected('');setManage(false);}}/>;
  }
  if (!user && !error) return <div className="loading" role="status">Đang xác thực tài khoản…</div>;
  return <div className="app-shell"><aside className="sidebar"><Brand /><div className="nav-caption">KHÔNG GIAN LÀM VIỆC</div><button className={!selected?'nav-link active':'nav-link'} onClick={()=>setSelected('')}><span>▦</span> Tổng quan</button>
    {user && <AlertBell inbox={inbox} admin={user.role==='admin'} onDay={openDay} sidebar/>}
    {user?.role === 'admin' && <button className="nav-link" onClick={()=>{setError('');setManage(true);}}><span aria-hidden="true">⚙</span> Quản lý khách hàng</button>}
    <div className="nav-caption meter-caption">CÔNG TƠ ĐƯỢC CẤP <span>{meters.length}</span></div><nav aria-label="Công tơ được phép xem">{meters.map(item=><button key={item.meter_id} className={selected===item.meter_id?'nav-link active':'nav-link'} onClick={()=>setSelected(item.meter_id)}><span>◉</span> {item.meter_id}</button>)}</nav>
    <div className="sidebar-note"><span className="status-dot" /> Dữ liệu lịch sử UCI<p>Tháng 1–6 / 2014<br />Không phải số đo trực tiếp</p></div></aside>
    <div className="workspace"><header className="topbar"><span>Không gian làm việc <span className="muted">/ {selected || 'Tổng quan'}</span></span><div className="account"><span className="avatar">{user?.username?.slice(0,1).toUpperCase() || '·'}</span><span>{user?.username || 'Đang xác thực…'}<small>{user?.role==='admin'?'Quản trị viên':'Khách hàng'}</small></span><button className="text-button" disabled={loggingOut} onClick={logout}>{loggingOut?'Đang thoát…':'Đăng xuất'}</button></div></header>
      <main className="content"><div className="heading"><div><span className="eyebrow">THEO DÕI ĐIỆN NĂNG</span><h1>{selected || 'Tổng quan tiêu thụ'}</h1><p className="muted">{selected?'Xem xu hướng và số đo của công tơ theo khoảng ngày.':'Góc nhìn chung về điện năng của các công tơ được phép xem.'}</p></div><span className="historical-badge"><span className="status-dot" /> Dữ liệu lịch sử</span></div>
        <form className="filters" onSubmit={apply}><label>Từ ngày<input name="from" type="date" min="2014-01-01" max="2014-06-30" value={draft.from} onChange={e=>setDraft({...draft,from:e.target.value})} required /></label><span className="date-arrow">→</span><label>Đến hết ngày<input name="to" type="date" min="2014-01-01" max="2014-06-30" value={draft.to} onChange={e=>setDraft({...draft,to:e.target.value})} required /></label><button className="primary">Xem dữ liệu</button><span className="filter-note">Tối đa 31 ngày mỗi lần xem<br />Theo giờ ghi trong bộ dữ liệu</span></form>
        {formError && <Message error>{formError}</Message>}
        {error ? <Message error>{error} <button onClick={()=>setRefresh(v=>v+1)}>Thử lại</button>{selected && <button onClick={()=>setSelected('')}>Về tổng quan</button>}</Message> : !ready ? <div className="loading" role="status"><span className="spinner" /> Đang tải dữ liệu điện năng…</div> : <>
          <p className="period-label">Đang xem: <strong>{range.from.split('-').reverse().join('/')} – {range.to.split('-').reverse().join('/')}</strong><span>Đơn vị: kWh và kW</span></p>
          {!meters.length ? <section className="empty panel"><span>◌</span><h2>Chưa có công tơ được cấp quyền</h2><p>Liên hệ người quản lý để được cấp công tơ. Khi có quyền mới, bấm “Xem dữ liệu” để cập nhật.</p></section> : <>
            <div className="stats"><Stat label="Điện năng tiêu thụ" value={summary.length?number(total):'—'} unit="kWh" note="Tổng trong khoảng ngày đã chọn" /><Stat label={selected?'Công suất cao nhất':'Số công tơ có dữ liệu'} value={selected ? (summary.length?number(peak):'—') : summary.length} unit={selected?'kW':`/ ${meters.length}`} note={selected?'Trong các số đo được tính':'Trong phạm vi được cấp quyền'} /><Stat label="Số khoảng được tính" value={number(windows,0)} unit="khoảng" note="Mỗi khoảng tương ứng 15 phút" /></div>
            <div className="data-note">ⓘ Tổng hợp không tính ngày đổi giờ 30/03/2014. Số đo ngày này vẫn có trong bảng chi tiết và được đánh dấu.</div>
            {!summary.length && <Message>Không có số đo đủ điều kiện tính tổng trong khoảng ngày đã chọn.</Message>}
            {selected ? <>
              {!auth.demo && <Monthly key={selected} meter={selected} token={auth.access_token} onExit={onExit}/>}
              <WeeklyComparison key={'weekly-'+key} meter={selected} from={range.from}
                token={auth.access_token} onExit={onExit} onDenied={()=>setRefresh(v=>v+1)} />
              <Coverage days={result.coverage} />
              <Alerts key={'alerts-'+key} meter={selected} query={dateRange(range.from, range.to)} onReview={inbox.reload} lastReview={inbox.lastReview}
                token={auth.access_token} onExit={onExit} onDenied={()=>setRefresh(v=>v+1)} />
              <section className="panel"><div className="panel-title"><div><h2>{result.rows.length<=192?'Công suất theo thời gian':'Điện năng từng ngày'}</h2><p>{result.rows.length<=192?'Mỗi điểm là một khoảng 15 phút · kW':'Tổng các khoảng hợp lệ trong ngày · kWh'}</p></div><span className="legend"><i />{selected}</span></div>{result.rows.length<=192?<PowerChart rows={result.rows}/>:<DailyChart rows={result.rows}/>}<p className="chart-note">{result.rows.length>192?'Di chuột vào cột để xem giá trị. ':'Di chuột vào điểm để xem số đo. '}Ngày bị loại khỏi đánh giá không được nối hoặc cộng vào biểu đồ.</p></section>
              <ReadingTable key={key} rows={result.rows} />
            </> : <section className="panel"><div className="panel-title"><div><h2>Điện năng theo công tơ</h2><p>Chọn công tơ để xem biểu đồ và số đo chi tiết</p></div><span className="badge">{summary.length} công tơ</span></div><div className="table-scroll"><table className="meter-table"><thead><tr><th>Công tơ</th><th>Điện năng tiêu thụ</th><th>Công suất cao nhất</th><th>Số khoảng</th><th><span className="sr-only">Chi tiết</span></th></tr></thead><tbody>{summary.map(item=><tr key={item.meter_id}><td><button className="meter-button" onClick={()=>setSelected(item.meter_id)}>{item.meter_id}</button></td><td><div className="energy-cell"><span>{number(item.energy_kwh)} <small>kWh</small></span><div className="energy-track"><div style={{width:`${Number(item.energy_kwh)/maxEnergy*100}%`}} /></div></div></td><td>{number(item.peak_power_kw)} <small>kW</small></td><td>{number(item.windows,0)}</td><td><button className="detail-button" aria-label={`Xem ${item.meter_id}`} onClick={()=>setSelected(item.meter_id)}>Xem chi tiết ↗</button></td></tr>)}</tbody></table></div></section>}
          </>}
        </>}
        <footer>Smart Energy <span>UCI · Tháng 1–6/2014 · Số liệu hiển thị được làm tròn</span></footer>
      </main></div></div>;
}

export function App({ demo = import.meta.env.VITE_PUBLIC_DEMO === 'true', hosted = import.meta.env.VITE_HOSTED === 'true' }) {
  const [auth,setAuth] = useState(null);
  const [notice,setNotice] = useState('');
  const [checking,setChecking] = useState(hosted);
  function enter(value) {
    setNotice('');
    setAuth({...value, access_token:value.session ? {session:value.session} : value.access_token,
      demo,hosted,expiresAt:Date.now()+value.expires_in*1000});
  }
  useEffect(()=>{
    if(!hosted) return;
    const controller=new AbortController();
    const {signal}=controller;
    apiRequest('/auth/session',{headers:{'X-Energy-Client':'web'},signal})
      .then(value=>{if(value?.session && !signal.aborted) enter(value);})
      .catch(()=>{if(!signal.aborted) setNotice('Chưa kiểm tra được phiên. Hãy tải lại trang hoặc đăng nhập.');})
      .finally(()=>{if(!signal.aborted) setChecking(false);});
    return ()=>controller.abort();
  },[hosted]);
  function exit(message) { setAuth(null); setNotice(message); }
  if(checking) return <div className="loading" role="status">Đang kiểm tra phiên đăng nhập…</div>;
  return auth ? <Workspace auth={auth} onExit={exit}/> : <Login demo={demo && !hosted} hosted={hosted} notice={notice} onLogin={enter}/>;
}

if (document.getElementById('root')) createRoot(document.getElementById('root')).render(<App/>);
