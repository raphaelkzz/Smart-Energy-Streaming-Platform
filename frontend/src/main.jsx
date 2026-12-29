import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, CalendarDays, ChartNoAxesColumn, ChevronRight, Clock3, Database, Info,
  Eye, EyeOff, Gauge, LayoutDashboard, LogOut, Users, Zap } from 'lucide-react';
import '@fontsource/be-vietnam-pro/400.css';
import '@fontsource/be-vietnam-pro/500.css';
import '@fontsource/be-vietnam-pro/600.css';
import '@fontsource/be-vietnam-pro/700.css';
import './style.css';
import { createRoot } from 'react-dom/client';
import { Alerts } from './Alerts';
import { AlertBell, useAlertInbox } from './AlertInbox';
import { Coverage } from './Coverage';
import { WeeklyComparison } from './WeeklyComparison';
import { EnergyOverview } from './EnergyOverview';
import { Registration } from './Registration';
import { allReadings, apiRequest, dailyEnergy, dateRange, number } from './data';
import './login.css';
import { AdminPanel } from './AdminPanel';
import { Monthly } from './Lakehouse';
import { GridScene } from './GridScene';
import './workspace.css';

function Brand() {
  return <div className="brand">
    <span className="brand-icon"><Zap size={23} fill="currentColor" strokeWidth={1.6} aria-hidden="true" /></span>
    <span>smart<span className="brand-light">energy</span></span>
  </div>;
}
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
    <section className="login-story">
      <Brand />
      <h1>Theo dõi điện năng<br/><em>từng ngày.</em></h1>
      <GridScene />
    </section>
    <section className="login-form">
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
      }}/> : <><h2>Chào mừng trở lại</h2>
      <p className="muted">Đăng nhập để xem mức tiêu thụ và cảnh báo của các công tơ được cấp quyền.</p>
      {confirmed && <Message>{confirmed}</Message>}
      {notice && <Message>{notice}</Message>}{error && <Message error>{error}</Message>}
      <form onSubmit={submit}>
        <label>Tên đăng nhập
          <input name="username" autoComplete="username" required minLength={3} maxLength={64} disabled={busy} placeholder="Nhập tên đăng nhập" />
        </label>
        <div className="password-box">
          <label>Mật khẩu
            <input type={showPassword?'text':'password'} name="password" autoComplete="current-password" required maxLength={128} disabled={busy} placeholder="Nhập mật khẩu" />
          </label>
          <button type="button" aria-label={showPassword?'Ẩn mật khẩu':'Hiện mật khẩu'} aria-pressed={showPassword} onClick={()=>reveal(v=>!v)}>
            {showPassword ? <EyeOff size={19}/> : <Eye size={19}/>}
          </button>
        </div>
        {hosted && <label className="remember-login"><input type="checkbox" name="remember" disabled={busy}/>
          Ghi nhớ đăng nhập 7 ngày trên thiết bị này</label>}
        <button className="primary login-button" disabled={busy} aria-label={busy?'Đang đăng nhập…':'Đăng nhập →'}>
          {busy ? 'Đang đăng nhập…' : <>Đăng nhập <ArrowRight size={19}/></>}
        </button>
      </form>
      {hosted ? <p className="login-help">Cần tài khoản? Liên hệ quản trị viên để được cấp quyền.</p>
        : <p className="login-help">Chưa có tài khoản? <button className="text-button" onClick={()=>setSignup(true)}>Đăng ký</button></p>}</>}
      {hosted && <p className="login-footnote">Bản trình diễn dùng dữ liệu lịch sử UCI. Không nhập thông tin cá nhân.</p>}
    </section>
  </main>;
}

function Stat({ icon: Icon, label, value, unit, note }) {
  return <section className="stat">
    <h2><Icon aria-hidden="true"/>{label}</h2>
    <strong>{value}<small>{unit}</small></strong>
    <p>{note}</p>
  </section>;
}

const formatDay = day => day.split('-').reverse().join('/');

function Dates({ draft, setDraft, apply }) {
  return <form className="filters" onSubmit={apply}>
    {['from','to'].map(field=><label key={field}>
      {field === 'from' ? 'Từ ngày' : 'Đến hết ngày'}
      <span className="date-control">
        <input name={field} type="date" min="2014-01-01" max="2014-06-30" value={draft[field]}
          onChange={event=>setDraft({...draft,[field]:event.target.value})} required />
        {draft[field] && <span aria-hidden="true" data-label={formatDay(draft[field])}><CalendarDays size={16}/></span>}
      </span>
    </label>)}
    <button className="primary"><ChartNoAxesColumn aria-hidden="true"/>Xem dữ liệu</button>
  </form>;
}

function PowerChart({ rows }) {
  const svg = useRef(null);
  const [width, resize] = useState(900);
  const [hover, setHover] = useState(null);
  useEffect(() => {
    if (!svg.current || !window.ResizeObserver) return;
    const observer = new ResizeObserver(([entry]) => resize(Math.max(275, entry.contentRect.width)));
    observer.observe(svg.current);
    return () => observer.disconnect();
  }, []);
  if (!rows.length) return <Message>Chưa có số đo trong khoảng ngày này.</Message>;
  const valid = row => row.consumption_evaluation_eligible;
  const max = Math.max(1, ...rows.filter(valid).map(row => Number(row.power_kw))) * 1.12;
  const compact = width < 520;
  const last = rows.length - 1;
  const plot = width - 67;
  const x = i => 51 + (last ? i / last : 0.5) * plot;
  const y = value => 215 - Number(value) / max * 183;
  const multiDay = rows[0].source_local_time.slice(0,10) !== rows[last].source_local_time.slice(0,10);
  const stamp = i => {
    const time = rows[i].source_local_time;
    const day = time.slice(8,10)+'/'+time.slice(5,7);
    return (multiDay ? day+' · ' : '') + time.slice(11,16);
  };
  // A missing quarter hour must break the path, even when both endpoints are valid.
  const path = rows.map((row, i) => {
    if (!valid(row)) return '';
    const previous = rows[i - 1];
    const join = previous && valid(previous) && row.window_start_ms - previous.window_start_ms === 900000;
    return `${join ? 'L' : 'M'}${x(i)},${y(row.power_kw)}`;
  }).join(' ');
  const markers = [...new Set(compact ? [0, last] : [0, Math.floor(last/2), last])];
  const inspect = event => {
    const px = event.clientX - svg.current.getBoundingClientRect().left;
    const index = Math.min(last, Math.max(0, Math.round((px - 51) / plot * last)));
    setHover(valid(rows[index]) ? index : null);
  };
  return <div className="power-plot">
    <svg className="line-chart" ref={svg} viewBox={`0 0 ${width} 251`} role="img"
      onPointerMove={inspect} onPointerDown={inspect} onPointerLeave={()=>setHover(null)}
      aria-label={`Biểu đồ công suất, ${rows.length} số đo. Xem giá trị chính xác trong bảng bên dưới.`}>
      {[0,1,2,3,4].map(i=><g key={i}>
        <line x1="51" x2={width-16} y1={215-i*45.75} y2={215-i*45.75} stroke="#e1ebe6"/>
        <text x="43" y={219-i*45.75} textAnchor="end">{number(max*i/4,1)}</text>
      </g>)}
      <path d={path} fill="none" stroke="#087957" strokeWidth={compact?1.8:2.5} strokeLinejoin="round"/>
      {markers.map(i=><text key={i} x={x(i)} y="238" textAnchor={!last?'middle':i===0?'start':i===last?'end':'middle'}>{stamp(i)}</text>)}
      {rows.map((row,i)=>valid(row) && <circle key={row.window_start_ms} cx={x(i)} cy={y(row.power_kw)} r={last?1.25:4} fill="#087957"/>)}
      {hover !== null && <g>
        <line x1={x(hover)} x2={x(hover)} y1="31" y2="215" stroke="#729a87" strokeDasharray="4 3"/>
        <circle cx={x(hover)} cy={y(rows[hover].power_kw)} r="5" fill="#007654" stroke="#fff" strokeWidth="2"/>
        <text x={width/2} y="16" textAnchor="middle">{stamp(hover)} · {number(rows[hover].power_kw,4)} kW</text>
      </g>}
    </svg>
  </div>;
}

function DailyChart({ rows }) {
  const days = dailyEnergy(rows);
  const max = Math.max(1, ...days.map(day => day.value || 0));
  return <div className="daily-chart" role="img" aria-label="Điện năng từng ngày, đơn vị kWh; ngày đổi giờ không được cộng vào tổng.">
    {days.map(day => <div className="day-column" key={day.label} title={`${day.label}: ${day.excluded ? 'Ngày đổi giờ — không đánh giá' : number(day.value, 3)+' kWh'}`}>
      <span className="day-value">{day.excluded ? '—' : number(day.value, 0)}</span><div className="bar-track"><div className={day.excluded ? 'day-bar excluded' : 'day-bar'} style={{ height: day.excluded ? '4px' : `${(day.value/max)*100}%` }} /></div><small>{day.label.slice(8)}/{day.label.slice(5,7)}</small>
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
  const inbox = useAlertInbox(user && auth.access_token, onExit, user?.role === 'admin', auth.demo);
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
  const hasDst = range.from <= '2014-03-30' && range.to >= '2014-03-30';
  const period = range.from === range.to ? formatDay(range.from) : [range.from, range.to].map(formatDay).join(' – ');
  const admin = user?.role === 'admin';
  function chooseMeter(id) {
    setSelected(id);
    setDraft(range);
    setFormError('');
    if (window.scrollY) window.scrollTo(0,0);
  }
  function openDay(alert) {
    const day = alert.source_local_time.slice(0,10);
    const dates = {from:day, to:day};
    setDraft(dates); setRange(dates); setFormError('');
    setManage(false); setSelected(alert.meter_id); setRefresh(v=>v+1);
    if (window.scrollY) window.scrollTo(0,0);
  }
  if (user?.role === 'admin' && manage) {
    return <AdminPanel brand={<Brand/>} username={user.username} token={auth.access_token} hosted={auth.hosted && !auth.persistent}
      inbox={inbox} onDay={openDay}
      onExit={onExit} onLogout={logout} loggingOut={loggingOut} logoutError={error}
      onUsage={()=>{setSelected('');setManage(false);}}/>;
  }
  if (!user && !error) return <div className="loading" role="status">Đang xác thực tài khoản…</div>;
  return <div className="app-shell">
    <aside className="sidebar">
      <Brand/>
      <div className="nav-caption">ĐIỀU HƯỚNG</div>
      <button className={!selected?'nav-link active':'nav-link'} aria-current={!selected?'page':undefined} onClick={()=>chooseMeter('')}>
        <LayoutDashboard/>Tổng quan
      </button>
      {user && <AlertBell inbox={inbox} admin={admin} onDay={openDay} sidebar/>}
      {admin && <button className="nav-link" onClick={()=>{setError('');setManage(true);}}><Users/>Quản lý khách hàng</button>}
      <div className="nav-caption meter-caption">{admin?'TẤT CẢ CÔNG TƠ':'CÔNG TƠ ĐƯỢC CẤP'}<span>{meters.length}</span></div>
      <nav aria-label="Công tơ được phép xem">
        {meters.map(({meter_id:id})=><button key={id} className={selected===id?'nav-link active':'nav-link'}
          aria-current={selected===id?'page':undefined} onClick={()=>chooseMeter(id)}><Gauge/>{id}</button>)}
      </nav>
      <div className="sidebar-note"><Database/>Dữ liệu lịch sử UCI<p>Tháng 1–6/2014</p></div>
    </aside>
    <div className="workspace">
      <header className="topbar">
        <div className="breadcrumb">
          {selected ? <button onClick={()=>chooseMeter('')}>Tổng quan</button> : 'Theo dõi điện năng'}
          <ChevronRight size={15}/><strong>{selected || 'Tổng quan'}</strong>
        </div>
        {meters.length > 0 && <label className="mobile-picker">
          <span className="sr-only">Chọn công tơ</span>
          <select value={selected} onChange={event=>chooseMeter(event.target.value)}>
            <option value="">Tất cả ({meters.length})</option>
            {meters.map(({meter_id:id})=><option value={id} key={id}>{id}</option>)}
          </select>
        </label>}
        <div className="account">
          <span className="avatar">{user?.username?.slice(0,1).toUpperCase() || '·'}</span>
          <span title={user?.username}>{user?.username || 'Đang xác thực…'}<small>{admin?'Quản trị viên':'Khách hàng'}</small></span>
          <button className="logout" disabled={loggingOut} onClick={logout} title="Đăng xuất" aria-label={loggingOut?'Đang thoát…':'Đăng xuất'}>
            <LogOut size={16}/><span>{loggingOut?'Đang thoát…':'Đăng xuất'}</span>
          </button>
        </div>
      </header>
      <main className="content">
        <div className="heading">
          <div>
            <h1>{selected ? 'Công tơ '+selected : 'Tổng quan tiêu thụ'}</h1>
            <p className="period-label"><CalendarDays size={16}/><strong>{period}</strong></p>
          </div>
          <Dates draft={draft} setDraft={setDraft} apply={apply}/>
        </div>
        {formError && <Message error>{formError}</Message>}
        {error ? <Message error>{error} <button onClick={()=>setRefresh(v=>v+1)}>Thử lại</button>{selected && <button onClick={()=>setSelected('')}>Về tổng quan</button>}</Message> : !ready ? <div className="loading" role="status"><span className="spinner" /> Đang tải dữ liệu điện năng…</div> : <>
          {!meters.length ? <section className="empty panel">
            <Gauge size={38}/><h2>Chưa có công tơ được cấp quyền</h2>
            <p>Liên hệ người quản lý để được cấp công tơ. Khi có quyền mới, bấm “Xem dữ liệu” để cập nhật.</p>
          </section> : <>
            <div className="stats">
              <Stat icon={Zap} label="Điện năng tiêu thụ" value={summary.length?number(total):'—'} unit="kWh"
                note={selected ? 'Tổng điện năng của '+selected : 'Tổng của các công tơ có dữ liệu'}/>
              <Stat icon={Gauge} label={selected?'Công suất đỉnh':'Công tơ có dữ liệu'}
                value={selected ? (summary.length?number(peak):'—') : summary.length} unit={selected?'kW':`/ ${meters.length}`}
                note={selected?'Mức cao nhất trong kỳ đã chọn':admin?'Trong toàn hệ thống':'Trong số công tơ được cấp'}/>
              <Stat icon={Clock3} label="Số kỳ đo hợp lệ" value={number(windows,0)} unit="kỳ" note="Mỗi kỳ đo dài 15 phút"/>
            </div>
            {hasDst && <p className="data-note"><Info size={17}/>Ngày 30/03/2014 có đổi giờ. Số đo ngày này chỉ hiện trong bảng chi tiết và không tính vào tổng.</p>}
            {!summary.length && <Message>Không có số đo đủ điều kiện tính tổng trong khoảng ngày đã chọn.</Message>}
            {selected ? <>
              <section className="panel history-chart">
                <div className="panel-title">
                  <div><h2>{result.rows.length<=192?'Công suất theo thời gian':'Điện năng từng ngày'}</h2>
                    <p>{result.rows.length<=192?'Công suất mỗi 15 phút (kW)':'Tổng điện năng mỗi ngày (kWh)'}</p>
                  </div>
                  <span className="badge">{selected}</span>
                </div>
                {result.rows.length<=192 ? <PowerChart rows={result.rows}/> : <DailyChart rows={result.rows}/>}
              </section>
              <Alerts key={'alerts-'+key} meter={selected} query={dateRange(range.from, range.to)} onReview={inbox.reload} customer={!admin && !auth.demo}
                lastReview={inbox.lastReview} token={auth.access_token} onExit={onExit} onDenied={()=>setRefresh(v=>v+1)} />
              {!auth.demo && <Monthly key={selected} meter={selected} token={auth.access_token} onExit={onExit}/>}
              <WeeklyComparison key={'weekly-'+key} meter={selected} from={range.from}
                token={auth.access_token} onExit={onExit} onDenied={()=>setRefresh(v=>v+1)} />
              <Coverage days={result.coverage} />
              <ReadingTable key={key} rows={result.rows} />
            </> : summary.length > 0 && <EnergyOverview summary={summary} total={total} onSelect={chooseMeter}/>}
          </>}
        </>}
        <footer>Smart Energy <span>Dữ liệu lịch sử UCI · Tháng 1–6/2014 · Số liệu được làm tròn</span></footer>
      </main>
    </div>
  </div>;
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
