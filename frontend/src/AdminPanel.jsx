import React, {useEffect, useRef, useState} from 'react';
import {apiRequest} from './data';
import './admin.css';
import {Lakehouse} from './Lakehouse';
import {AlertBell} from './AlertInbox';

const icons = {
  users: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M17 4a4 4 0 0 1 0 7 M22 21v-2a4 4 0 0 0-3-3.9',
  active: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M8 12l3 3 5-6',
  unassigned: 'M3 17a10 10 0 1 1 18 0 M12 14l4-6 M8 20h8',
  locked: 'M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3 M12 14v3',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M15 15l6 6',
  refresh: 'M20 11a8 8 0 1 0-2 7 M20 4v7h-7',
  add: 'M12 4v16 M4 12h16',
  usage: 'M4 20V9 M12 20V4 M20 20v-7',
  check: 'M5 12l4 4L19 6',
  close: 'M6 6l12 12 M6 18L18 6',
};
function Icon({name}) {
  return <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={icons[name]}/></svg>;
}
const filters = [
  ['users', 'Tất cả khách hàng', () => true],
  ['active', 'Đang hoạt động', u => u.active],
  ['unassigned', 'Chưa có công tơ', u => !u.meters.length],
  ['locked', 'Đã khóa', u => !u.active],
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
      <button className="adm-icon" disabled={busy} onClick={close} aria-label="Đóng"><Icon name="close"/></button></div>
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
      setSearch('');setFilter('users');select(item);setModal('');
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
        {lake?<button onClick={()=>setLake(false)}><Icon name="users"/>Khách hàng</button>
          :<span aria-current="page"><Icon name="users"/>Khách hàng</span>}
        {lake?<span aria-current="page">Lakehouse</span>:<button disabled={disabled} onClick={()=>{
          if(discard()){select(customer);setLake(true);}
        }}>Lakehouse</button>}
        <button disabled={disabled} onClick={()=>{if(discard())onUsage();}}><Icon name="usage"/>Theo dõi điện năng</button>
        {inbox && <AlertBell inbox={inbox} admin disabled={disabled} onDay={row=>{if(discard())onDay(row);}}/>}
      </nav>
      <div className="adm-user"><b>{username}</b><small>Quản trị viên</small></div>
      <button disabled={disabled} onClick={()=>{if(discard())onLogout();}}>Đăng xuất</button>
    </div></header>
    <main className="adm-wrap adm-main">
      {lake?<Lakehouse token={token} onExit={onExit}/>:<>
      <div className="adm-row adm-heading">
        <div><span className="eyebrow">QUẢN TRỊ HỆ THỐNG</span><h1>Quản lý khách hàng</h1>
          <p>{hosted ? 'Bản Render dùng thử. Tài khoản mới và thay đổi quyền sẽ mất khi dịch vụ ngủ hoặc khởi động lại.'
            : 'Quản lý tài khoản và quyền xem dữ liệu theo từng công tơ.'}</p></div>
        <button className="primary" disabled={disabled || !catalog} onClick={()=>{if(discard())open('new');}}>
          <Icon name="add"/>Thêm khách hàng</button>
      </div>
      {(error || logoutError) && <div className="adm-feedback danger" role="alert">{error || logoutError}
        <button onClick={refresh} disabled={disabled}>Tải lại danh sách</button></div>}
      {!catalog && !error && <p role="status">Đang tải khách hàng…</p>}
      {catalog && <>
        <div className="adm-stats" aria-label="Lọc tài khoản">
          {filters.map(([id,label,test])=><button key={id} disabled={disabled} aria-pressed={filter===id}
            onClick={()=>changeFilter(id)}><i className={'adm-symbol '+id}><Icon name={id}/></i>
            <span>{label}<strong>{items.filter(test).length}</strong></span></button>)}
        </div>
        <div className="adm-grid">
          <section className="adm-card adm-list">
            <div className="adm-row"><h2>Khách hàng <small>({visible.length})</small></h2>
              <button className="adm-icon" disabled={disabled} onClick={refresh} aria-label="Tải lại danh sách" title="Tải lại danh sách"><Icon name="refresh"/></button></div>
            <div className="adm-search"><Icon name="search"/><input aria-label="Tìm khách hàng" type="search"
              placeholder="Tên, email hoặc mã công tơ" value={search} disabled={disabled}
              onChange={e=>changeSearch(e.target.value)}/></div>
            <div className="adm-people">{visible.map(u=><button key={u.username} aria-pressed={selected===u.username}
              disabled={disabled} onClick={()=>{if(selected!==u.username && discard())select(u);}}>
              <span className="adm-initial">{u.username[0].toUpperCase()}</span>
              <span className="adm-person"><b>{u.username}</b><small>{u.meters.length} công tơ</small></span>
              {!u.active && <span className="adm-pill off">Đã khóa</span>}
              <span aria-hidden="true">›</span>
            </button>)}</div>
            {!visible.length && <p className="adm-empty">{items.length?'Không có khách hàng phù hợp.':'Chưa có tài khoản khách hàng.'}</p>}
          </section>
          <section className="adm-card adm-editor" aria-label="Phân quyền công tơ">
            {customer ? <>
              <div className="adm-row adm-profile">
                <div><div className="adm-name"><h2>{selected}</h2><span className={'adm-pill'+(customer.active?'':' off')}>
                  {customer.active?'Đang hoạt động':'Đã khóa'}</span></div>
                  <p>{customer.email || 'Chưa liên kết email'}</p></div>
                <button className={customer.active?'adm-lock':''} disabled={disabled || dirty} onClick={()=>open('status')}>
                  <Icon name={customer.active?'locked':'active'}/>{customer.active?'Khóa tài khoản':'Mở khóa'}</button>
              </div>
              <div className="adm-access">
                {notice && <div className="adm-feedback" role="status">{notice}</div>}
                {!customer.active && <p className="adm-warning">Khách hàng chỉ xem được dữ liệu sau khi mở khóa.</p>}
                <div className="adm-row adm-tools">
                  <h2>Quyền xem công tơ <small>{draft.length}/{meters.length}</small></h2>
                  <div><button disabled={disabled || draft.length===meters.length} onClick={()=>changeDraft(meters)}>Chọn tất cả</button>
                    <button disabled={disabled || !draft.length} onClick={()=>changeDraft([])}>Bỏ chọn</button></div>
                </div>
                <div className="adm-meters">{meters.map(id=><label key={id}>
                  <input type="checkbox" disabled={disabled} checked={draft.includes(id)}
                    onChange={e=>changeDraft(e.target.checked?[...draft,id]:draft.filter(x=>x!==id))}/>
                  <span><i><Icon name="check"/></i>{id}</span>
                </label>)}</div>
              </div>
              <div className="adm-row adm-save">
                <p aria-live="polite">{dirty ? 'Cấp thêm '+added.length+' · Thu hồi '+removed.length :
                  'Chọn công tơ rồi lưu để cập nhật quyền.'}</p>
                <div><button disabled={!dirty || disabled} onClick={()=>changeDraft(customer.meters)}>Hoàn tác</button>
                  <button className="primary" disabled={!dirty || disabled} onClick={()=>removed.length?open('revoke'):save()}>
                    {busy && !modal?'Đang lưu…':'Lưu thay đổi'}</button></div>
              </div>
            </> : <p className="adm-empty">Chọn một khách hàng để quản lý quyền xem công tơ.</p>}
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
