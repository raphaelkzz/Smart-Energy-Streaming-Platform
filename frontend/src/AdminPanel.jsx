import React, {useEffect, useRef, useState} from 'react';
import {
  ChartNoAxesCombined, Check, ChevronRight, CircleAlert, CircleCheck, Database, Gauge,
  LockKeyhole, LockKeyholeOpen, LogOut, Mail, RefreshCw, Save, Search, ShieldCheck,
  Undo2, UserRoundCheck, UserRoundPlus, UserRoundSearch, UsersRound, X,
} from 'lucide-react';
import {apiRequest} from './data';
import './admin.css';
import {Lakehouse} from './Lakehouse';
import {AlertBell} from './AlertInbox';

const filters = [
  ['users', 'Tất cả khách hàng', () => true, UsersRound],
  ['active', 'Đang hoạt động', u => u.active, UserRoundCheck],
  ['unassigned', 'Chưa có công tơ', u => !u.meters.length, Gauge],
  ['locked', 'Đã khóa', u => !u.active, LockKeyhole],
];
function Dialog({title, close, busy, children}) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return <dialog className="adm-dialog" ref={ref} aria-labelledby="adm-title"
    onCancel={e=>{e.preventDefault(); if (!busy) close();}}>
    <div className="adm-row"><h2 id="adm-title">{title}</h2>
      <button className="adm-icon" disabled={busy} onClick={close} aria-label="Đóng"><X size={18}/></button></div>
    {children}
  </dialog>;
}

export function AdminPanel({brand, username, token, hosted, onExit, onUsage, onLogout, loggingOut, logoutError, inbox, onDay}) {
  const [catalog,setCatalog] = useState(null);
  const [lake,setLake] = useState(false);
  const [reload,setReload] = useState(0);
  const [selected,setSelected] = useState('');
  const [draft,setDraft] = useState([]);
  const [search,setSearch] = useState('');
  const [filter,setFilter] = useState('users');
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState('');
  const [notice,setNotice] = useState('');
  const [modal,setModal] = useState('');
  const [formError,setFormError] = useState('');
  const editor = useRef(null);
  const items = catalog?.items || [];
  const meters = catalog?.meters || [];
  const customer = items.find(u=>u.username===selected);
  const match = filters.find(([id])=>id===filter)[2];
  const matches = (u, text) => match(u) && [u.username, u.email, ...u.meters].some(
    value=>value?.toLowerCase().includes(text.trim().toLowerCase()));
  const visible = items.filter(u=>matches(u, search));
  const added = draft.filter(id=>!customer?.meters.includes(id));
  const removed = customer?.meters.filter(id=>!draft.includes(id)) || [];
  const dirty = Boolean(added.length || removed.length);
  const disabled = busy || loggingOut;
  function select(u) {
    setSelected(u?.username || '');
    setDraft(u?.meters || []);
    setError(''); setNotice('');
  }
  function showCustomer(u) {
    if (selected!==u.username) select(u);
    if (window.innerWidth<=760) editor.current?.scrollIntoView?.({block:'start'});
  }
  function discard() {
    return !dirty || window.confirm('Bỏ các thay đổi quyền chưa lưu của ' + selected + '?');
  }
  function open(name) { setFormError(''); setModal(name); }
  function refresh() {
    if (!discard()) return;
    setCatalog(null); setError(''); setNotice(''); setDraft([]);
    setSearch(''); setFilter('users'); setReload(n=>n+1);
  }
  useEffect(()=>{
    const controller = new AbortController();
    apiRequest('/admin/users',{token,signal:controller.signal}).then(data=>{
      if (controller.signal.aborted) return;
      setCatalog(data);
      select(data.items.find(u=>u.username===selected) || data.items[0]);
    }).catch(err=>{
      if (controller.signal.aborted) return;
      if (err.status===401 || err.status===403) onExit('Vui lòng đăng nhập lại bằng tài khoản quản trị.');
      else setError('Không tải được danh sách khách hàng. Hãy thử tải lại.');
    });
    return ()=>controller.abort();
  },[token,reload]);

  async function create(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const name = form.get('username').trim();
    if (form.get('password')!==form.get('repeat')) {
      setFormError('Hai mật khẩu chưa khớp.'); return;
    }
    setBusy(true); setFormError('');
    try {
      const item = await apiRequest('/admin/users',{token,method:'POST',
        body:JSON.stringify({username:name,password:form.get('password')})});
      setCatalog({...catalog,items:[item,...items]});
      setSearch('');setFilter('users');showCustomer(item);setModal('');
      setNotice('Đã tạo ' + item.username + '. Chọn công tơ để cấp quyền xem.');
    } catch(err) {
      if (err.status===401 || err.status===403) onExit('Vui lòng đăng nhập lại.');
      else setFormError(err.status===409?'Tên đăng nhập đã được sử dụng.':err.status===422?
        'Kiểm tra lại tên đăng nhập và độ dài mật khẩu.':'Chưa tạo được tài khoản. Hãy thử lại.');
    } finally {setBusy(false);}
  }

  async function save(toggleStatus=false) {
    const active = toggleStatus ? !customer.active : customer.active;
    const next = toggleStatus ? customer.meters : meters.filter(id=>draft.includes(id));
    setBusy(true);setError('');setNotice('');
    try {
      await apiRequest('/admin/users/'+encodeURIComponent(selected)+'/access',{
        token,method:'PUT',body:JSON.stringify({active,meters:next,
          expected_active:customer.active,expected_meters:customer.meters})});
      const updated = {...customer,active,meters:next};
      setCatalog({...catalog,items:items.map(u=>u.username===selected?updated:u)});
      setDraft(next);
      if (!matches(updated,search)) {
        setFilter('users');setSearch('');
      }
      setNotice(toggleStatus ? (active?'Đã mở khóa ':'Đã khóa ')+selected+'.' :
        'Đã lưu quyền xem '+next.length+' công tơ cho '+selected+'.');
    } catch(err) {
      if (err.status===401 || err.status===403) onExit('Vui lòng đăng nhập lại.');
      else setError(err.status===409?'Dữ liệu đã thay đổi ở phiên khác. Tải lại danh sách trước khi sửa.':
        'Chưa lưu được thay đổi. Hãy tải lại danh sách để kiểm tra.');
    } finally {setBusy(false);setModal('');}
  }
  function changeDraft(ids) {setDraft(ids); setNotice('');}
  function changeFilter(id) {
    if (!discard()) return;
    setFilter(id); setSearch('');
    select(items.find(filters.find(([key])=>key===id)[2]));
  }
  function changeSearch(value) {
    if (!customer || !matches(customer,value)) {
      if (!discard()) return;
      select(items.find(u=>matches(u,value)));
    }
    setSearch(value);
  }
  return <div className="adm">
    <header className="adm-top"><div className="adm-wrap">
      {brand}
      <nav aria-label="Không gian quản trị">
        {lake?<button onClick={()=>setLake(false)}><UsersRound size={18}/>Khách hàng</button>
          :<span aria-current="page"><UsersRound size={18}/>Khách hàng</span>}
        {lake?<span aria-current="page"><Database size={18}/>Lakehouse</span>:<button disabled={disabled} onClick={()=>{
          if(discard()){select(customer);setLake(true);}
        }}><Database size={18}/>Lakehouse</button>}
        <button disabled={disabled} aria-label="Theo dõi điện năng" onClick={()=>{if(discard())onUsage();}}>
          <ChartNoAxesCombined size={18}/><span className="adm-wide">Theo dõi điện năng</span>
          <span className="adm-compact">Điện năng</span></button>
        {inbox && <AlertBell inbox={inbox} admin disabled={disabled} onDay={row=>{if(discard())onDay(row);}}/>}
      </nav>
      <div className="adm-user"><ShieldCheck size={19}/><div><b title={username}>{username}</b><small>Quản trị viên</small></div></div>
      <button className="adm-logout" disabled={disabled} aria-label="Đăng xuất" title="Đăng xuất" onClick={()=>{if(discard())onLogout();}}>
        <LogOut size={18}/></button>
    </div></header>
    <main className="adm-wrap adm-main">
      {logoutError && <div className="adm-feedback danger" role="alert">{logoutError}</div>}
      {lake?<Lakehouse token={token} onExit={onExit}/>:<>
      <div className="adm-row adm-heading">
        <div><h1>Quản lý khách hàng</h1>
          <p>Chọn khách hàng để cấp hoặc thu hồi quyền xem từng công tơ.</p></div>
        <button className="primary" disabled={disabled || !catalog} onClick={()=>{if(discard())open('new');}}>
          <UserRoundPlus size={18}/>Thêm khách hàng</button>
      </div>
      {hosted && <p className="adm-demo"><CircleAlert size={17}/>Bản dùng thử trên Render sẽ mất tài khoản mới và thay đổi quyền khi dịch vụ ngủ hoặc khởi động lại.</p>}
      {error && !catalog && <div className="adm-feedback danger" role="alert">{error}
        <button onClick={refresh} disabled={disabled}>Tải lại danh sách</button></div>}
      {!catalog && !error && <p role="status">Đang tải khách hàng…</p>}
      {catalog && <>
        <div className="adm-stats" role="group" aria-label="Lọc tài khoản">
          {filters.map(([id,label,test,Icon])=><button key={id} disabled={disabled} aria-pressed={filter===id}
            onClick={()=>changeFilter(id)}>
            <span>{label}<strong>{items.filter(test).length}</strong></span>
            <i className={'adm-symbol '+id}><Icon size={22}/></i>
          </button>)}
        </div>
        <div className="adm-grid">
          <section className="adm-card adm-list">
            <div className="adm-row"><h2>Khách hàng <small className="adm-count">{visible.length}</small></h2>
              <button className="adm-icon" disabled={disabled} onClick={refresh} aria-label="Tải lại danh sách" title="Tải lại danh sách"><RefreshCw size={16}/></button></div>
            <div className="adm-search"><Search size={17}/><input aria-label="Tìm khách hàng" type="search"
              placeholder="Tên, email hoặc mã công tơ" value={search} disabled={disabled}
              onChange={e=>changeSearch(e.target.value)}/></div>
            <div className="adm-people">{visible.map(u=><button key={u.username} aria-pressed={selected===u.username}
              disabled={disabled} onClick={()=>{if(selected===u.username || discard())showCustomer(u);}}>
              <span className="adm-initial" aria-hidden="true">{u.username[0].toUpperCase()}</span>
              <span className="adm-person"><b>{u.username}</b><small>{u.meters.length} công tơ</small></span>
              {!u.active && <span className="adm-pill off">Đã khóa</span>}
              <ChevronRight size={17}/>
            </button>)}</div>
            {!visible.length && <div className="adm-empty">
              <p>{items.length?'Không có khách hàng phù hợp.':'Chưa có tài khoản khách hàng.'}</p>
              {!!items.length && <button disabled={disabled} onClick={()=>changeFilter('users')}>Xóa bộ lọc</button>}
            </div>}
          </section>
          <section className="adm-card adm-editor" ref={editor} aria-label="Phân quyền công tơ">
            {customer ? <>
              <div className="adm-row adm-profile">
                <div><div className="adm-name"><h2>{selected}</h2><span className={'adm-pill'+(customer.active?'':' off')}>
                  {customer.active?'Đang hoạt động':'Đã khóa'}</span></div>
                  <p><Mail size={15}/>{customer.email || 'Chưa liên kết email'}</p></div>
                <button className={customer.active?'adm-lock':''} disabled={disabled || dirty} onClick={()=>open('status')}
                  title={dirty?'Lưu hoặc hoàn tác các thay đổi trước khi đổi trạng thái tài khoản.':undefined}>
                  {customer.active?<><LockKeyhole size={16}/>Khóa tài khoản</>:<><LockKeyholeOpen size={16}/>Mở khóa</>}</button>
              </div>
              <div className="adm-access">
                {notice && <div className="adm-feedback" role="status"><CircleCheck size={17}/>{notice}</div>}
                {!customer.active && <p className="adm-warning">Khách hàng chỉ xem được dữ liệu sau khi mở khóa.</p>}
                <div className="adm-row adm-tools">
                  <h2>Quyền xem công tơ <small className="adm-count">{draft.length}/{meters.length}</small></h2>
                  <div><button disabled={disabled || draft.length===meters.length} onClick={()=>changeDraft(meters)}>Chọn tất cả</button>
                    <button disabled={disabled || !draft.length} onClick={()=>changeDraft([])}>Bỏ chọn</button></div>
                </div>
                <div className="adm-meters">{meters.map(id=><label key={id} className={removed.includes(id)?'adm-removed':''}>
                  <input type="checkbox" disabled={disabled} checked={draft.includes(id)}
                    onChange={e=>changeDraft(e.target.checked?[...draft,id]:draft.filter(x=>x!==id))}/>
                  <span><i><Check size={13}/></i>{id}</span>
                </label>)}</div>
              </div>
              <div className={'adm-save'+(dirty?' pending':'')}>
                {error && <div className="adm-feedback danger" role="alert">{error}
                  <button onClick={refresh} disabled={disabled}>Tải lại danh sách</button></div>}
                <div className="adm-row">
                  <p aria-live="polite">{dirty ? 'Cấp thêm '+added.length+' · Thu hồi '+removed.length :
                    'Chọn công tơ rồi lưu để cập nhật quyền.'}</p>
                  <div className="adm-actions"><button disabled={!dirty || disabled} onClick={()=>changeDraft(customer.meters)}><Undo2 size={16}/>Hoàn tác</button>
                    <button className="primary" disabled={!dirty || disabled} onClick={()=>removed.length?open('revoke'):save()}>
                      <Save size={16}/>{busy && !modal?'Đang lưu…':'Lưu thay đổi'}</button></div>
                </div>
              </div>
            </> : <div className="adm-empty"><UserRoundSearch size={32}/><p>Chọn một khách hàng để quản lý quyền xem công tơ.</p></div>}
          </section>
        </div>
      </>}
      </>}
    </main>
    {modal==='new' && <Dialog title="Thêm khách hàng" close={()=>setModal('')} busy={busy}>
      <p>Tài khoản tạo trực tiếp có thể đăng nhập ngay. Sau khi tạo, hãy chọn công tơ cho khách hàng.</p>
      <form onSubmit={create}>
        <label>Tên đăng nhập<input name="username" required minLength={3} maxLength={64} pattern={'[A-Za-z0-9_.\\-]{3,64}'}
          autoComplete="off" title="3–64 ký tự gồm chữ không dấu, số, dấu chấm, gạch ngang hoặc gạch dưới"/></label>
        <label>Mật khẩu<input name="password" required type="password" minLength={12} maxLength={128}
          placeholder="Từ 12 đến 128 ký tự" autoComplete="new-password"/></label>
        <label>Nhập lại mật khẩu<input name="repeat" required type="password" autoComplete="new-password"/></label>
        {formError && <p className="adm-warning" role="alert">{formError}</p>}
        <div className="adm-actions"><button type="button" disabled={busy} onClick={()=>setModal('')}>Hủy</button>
          <button className="primary" disabled={busy}>{busy?'Đang tạo…':'Tạo tài khoản'}</button></div>
      </form>
    </Dialog>}
    {modal==='status' && <Dialog title={customer.active?'Khóa tài khoản?':'Mở khóa tài khoản?'} close={()=>setModal('')} busy={busy}>
      <p><b>{selected}</b>{customer.active?' sẽ bị đăng xuất khỏi tất cả các phiên. Quyền công tơ và ghi chú được giữ lại.':' sẽ có thể đăng nhập lại và xem các công tơ đã được cấp.'}</p>
      <div className="adm-actions"><button disabled={busy} onClick={()=>setModal('')}>Hủy</button>
        <button disabled={busy} className={customer.active?'adm-danger':'primary'} onClick={()=>save(true)}>{customer.active?'Xác nhận khóa':'Xác nhận mở khóa'}</button></div>
    </Dialog>}
    {modal==='revoke' && <Dialog title="Xác nhận thay đổi quyền" close={()=>setModal('')} busy={busy}>
      <p>Khách hàng <b>{selected}</b> sẽ mất quyền xem {removed.join(', ')}.</p>
      {!!added.length && <p>Cấp thêm quyền xem {added.join(', ')}.</p>}
      <div className="adm-actions"><button disabled={busy} onClick={()=>setModal('')}>Hủy</button>
        <button disabled={busy} className="primary" onClick={()=>save()}>Xác nhận lưu</button></div>
    </Dialog>}
  </div>;
}
