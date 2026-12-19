import React from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { App, Workspace } from './main';

// Exercise browser storage from jsdom even when Node also provides these globals.
beforeEach(()=>{
  vi.stubGlobal('localStorage', jsdom.window.localStorage);
  vi.stubGlobal('sessionStorage', jsdom.window.sessionStorage);
});
afterEach(()=>{cleanup();localStorage.clear();sessionStorage.clear();vi.unstubAllGlobals();});
const row = {meter_id:'MT_002',window_start_ms:1577836800000,window_end_ms:1577837700000,source_local_time:'2014-01-01 00:00:00',power_kw:'12',energy_kwh:'3',reading_count:1,consumption_evaluation_eligible:true};
const totals = [{meter_id:'MT_002',energy_kwh:'3',peak_power_kw:'12',windows:1}];
const auth = {access_token:'test-only-token',expiresAt:Date.now()+1800000};
function response(body,status=200){return {ok:status<400,status,json:async()=>body};}
function mockApi(overrides={}){
  const fetch = vi.fn(async(path,options)=>{
    for (const [match,fn] of Object.entries(overrides)) if(path.startsWith(match)) return fn(path,options);
    if(path==='/auth/login') return response({access_token:'test-only-token',expires_in:1800});
    if(path==='/auth/session') return response(null);
    if(path==='/auth/browser') return response({session:'tab-tag',expires_in:1800});
    if(path==='/auth/me') return response({username:'alice',role:'customer',meters:['MT_002']});
    if(path==='/auth/logout') return response(null,204);
    if(path==='/meters') return response({items:[{meter_id:'MT_002'}]});
    if(path.includes('/readings?')) return response({items:[row],next_after_ms:null});
    if(path.includes('/coverage?')) return response({items:[{day:'2014-01-01',status:'measured',expected:96,received:1,missing:['00:15'],pending:[]}]});
    return response({items:totals});
  });
  vi.stubGlobal('fetch',fetch);return fetch;
}
describe('Customer UI behavior',()=>{
  it('requires a named account on Render even with a verification fragment',async()=>{
    const api = mockApi();
    window.location.hash='#verify=test';
    try {
      render(<App hosted/>);
      await screen.findByLabelText('Tên đăng nhập');
      expect(screen.queryByText('Đăng ký')).toBeNull();
      expect(screen.queryByText('Mở bản dùng thử →')).toBeNull();
      fireEvent.change(screen.getByLabelText('Tên đăng nhập'),{target:{value:'demo_dien'}});
      fireEvent.change(screen.getByLabelText('Mật khẩu'),{target:{value:'test-only-secret'}});
      fireEvent.click(screen.getByRole('button',{name:'Đăng nhập →'}));
      await screen.findByRole('button',{name:'Xem MT_002'});
      expect(api.mock.calls[0][0]).toBe('/auth/session');
      expect(api.mock.calls[1][0]).toBe('/auth/browser');
      expect(api.mock.calls[2][1].headers['X-Energy-Session']).toBe('tab-tag');
    } finally {window.location.hash='';}
  });
  it('opens the public demo without asking for credentials',async()=>{
    const fetch = mockApi({'/auth/guest':()=>response({access_token:'guest-token',expires_in:1800})});
    render(<App demo/>);
    expect(screen.queryByLabelText('Tên đăng nhập')).toBeNull();
    fireEvent.click(screen.getByRole('button',{name:'Mở bản dùng thử →'}));
    await screen.findByRole('button',{name:'Xem MT_002'});
    expect(fetch.mock.calls[0][0]).toBe('/auth/guest');
    expect(screen.getByLabelText('Từ ngày').value).toBe('2014-06-01');
  });
  it('hides old week figures when a new comparison lacks readings', async () => {
    const weeks = [{start:'2014-06-02', received:672, kwh:'100'}, {start:'2014-06-09', received:672, kwh:'110'}];
    mockApi({'/meters/MT_002/weekly-comparison': path => path.endsWith('2014-06-09')
      ? response({status:'complete', weeks, delta:'10', percent:'10',
        intervals:[{hour:16, previous:'100', current:'110', delta:'10', highlight:true}]})
      : response({status:'incomplete', weeks:[weeks[1], {start:'2014-06-16',received:671}]})});
    render(<Workspace auth={auth} onExit={vi.fn()}/>);
    fireEvent.click(await screen.findByRole('button',{name:'Xem MT_002'}));
    const picker = await screen.findByLabelText('Tuần cần so sánh');
    fireEvent.change(picker,{target:{value:'2014-06-09'}});
    await screen.findByText(/Tăng nhiều nhất vào 16:00.*100% mức tăng/);
    fireEvent.change(picker,{target:{value:'2014-06-16'}});
    await screen.findByText(/671\/672 kỳ đo/);
    expect(screen.queryByText(/Tăng nhiều nhất/)).toBeNull();
  });
  it('logs in, shows only granted meters and keeps the session out of browser storage',async()=>{
    mockApi();render(<App/>);
    fireEvent.change(screen.getByLabelText('Tên đăng nhập'),{target:{value:'alice'}});
    fireEvent.change(screen.getByLabelText('Mật khẩu'),{target:{value:'long-password'}});
    fireEvent.click(screen.getByRole('button',{name:'Đăng nhập →'}));
    await screen.findByRole('button',{name:'Xem MT_002'});
    expect(screen.queryByText('MT_003')).toBeNull();
    expect(window.localStorage.length).toBe(0);expect(window.sessionStorage.length).toBe(0);
    fireEvent.click(screen.getByRole('button',{name:'Đăng xuất'}));
    await screen.findByText('Đã đăng xuất.');
    expect(screen.queryByRole('button',{name:'Xem MT_002'})).toBeNull();
  });
  it('displays a wrong-password message',async()=>{
    mockApi({'/auth/login':()=>response({},401)});render(<App/>);
    fireEvent.change(screen.getByLabelText('Tên đăng nhập'),{target:{value:'alice'}});
    fireEvent.change(screen.getByLabelText('Mật khẩu'),{target:{value:'wrong'}});
    fireEvent.submit(screen.getByRole('button',{name:'Đăng nhập →'}).closest('form'));
    await screen.findByText('Tên đăng nhập hoặc mật khẩu chưa đúng.');
  });
  it('returns to login on session expiry from the server',async()=>{
    mockApi({'/summary':()=>response({},401)});const exit=vi.fn();
    render(<Workspace auth={auth} onExit={exit}/>);
    await waitFor(()=>expect(exit).toHaveBeenCalledWith('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.'));
  });
  it('shows a useful empty-permission state',async()=>{
    mockApi({'/meters':()=>response({items:[]}),'/summary':()=>response({items:[]})});
    render(<Workspace auth={auth} onExit={vi.fn()}/>);
    await screen.findByText('Chưa có công tơ được cấp quyền');
  });
  it('reads detail data and clears it when permission is revoked',async()=>{
    let denied=false;
    mockApi({'/meters/MT_002/readings':()=>response(denied?{}:{items:[row],next_after_ms:null},denied?404:200)});
    render(<Workspace auth={auth} onExit={vi.fn()}/>);
    fireEvent.click(await screen.findByRole('button',{name:'Xem MT_002'}));
    await screen.findByText('2014-01-01 00:00:00');
    expect(screen.getByText(/Thiếu 1 kỳ/)).toBeTruthy();
    denied=true;fireEvent.click(screen.getByRole('button',{name:'Xem dữ liệu'}));
    await screen.findByText('Công tơ này không còn nằm trong phạm vi được phép xem.');
    expect(screen.queryByText('2014-01-01 00:00:00')).toBeNull();
  });
  it('does not submit invalid date ranges',async()=>{
    const fetch=mockApi();render(<Workspace auth={auth} onExit={vi.fn()}/>);
    await screen.findByRole('button',{name:'Xem MT_002'});const count=fetch.mock.calls.length;
    fireEvent.change(screen.getByLabelText('Đến hết ngày'),{target:{value:'2014-03-01'}});
    fireEvent.click(screen.getByRole('button',{name:'Xem dữ liệu'}));
    await screen.findByText('Mỗi lần xem tối đa 31 ngày.');
    expect(fetch.mock.calls.length).toBe(count);
  });
  it('submits the date currently displayed by the native date field',async()=>{
    const fetch=mockApi();render(<Workspace auth={auth} onExit={vi.fn()}/>);
    await screen.findByRole('button',{name:'Xem MT_002'});
    // Some native date editors commit the DOM value before React's change event.
    screen.getByLabelText('Đến hết ngày').value='2014-01-31';
    fireEvent.click(screen.getByRole('button',{name:'Xem dữ liệu'}));
    await waitFor(()=>expect(fetch.mock.calls.some(([url])=>url.startsWith('/summary?') &&
      new URLSearchParams(url.split('?')[1]).get('end')==='2014-02-01T00:00:00')).toBe(true));
    await screen.findByText('01/01/2014 – 31/01/2014');
  });
  it('clears stale figures on service failure and supports retry',async()=>{
    let offline=false;mockApi({'/summary':()=>response(offline?{}:{items:totals},offline?503:200)});
    render(<Workspace auth={auth} onExit={vi.fn()}/>);
    await screen.findByRole('button',{name:'Xem MT_002'});
    offline=true;fireEvent.click(screen.getByRole('button',{name:'Xem dữ liệu'}));
    await screen.findByText('Dữ liệu tạm thời chưa truy cập được. Vui lòng thử lại sau.');
    expect(screen.queryByRole('button',{name:'Xem MT_002'})).toBeNull();
    offline=false;fireEvent.click(screen.getByRole('button',{name:'Thử lại'}));
    await screen.findByRole('button',{name:'Xem MT_002'});
  });
  it('ignores an old delayed response when the requested period changes',async()=>{
    let resolveFirst;
    const first = new Promise(resolve=>{resolveFirst=resolve;});let calls=0;
    mockApi({'/summary':()=>++calls===1?first:response({items:totals})});
    render(<Workspace auth={auth} onExit={vi.fn()}/>);
    await waitFor(()=>expect(calls).toBe(1));
    fireEvent.change(screen.getByLabelText('Từ ngày'),{target:{value:'2014-01-02'}});
    fireEvent.click(screen.getByRole('button',{name:'Xem dữ liệu'}));
    await screen.findByRole('button',{name:'Xem MT_002'});
    resolveFirst(response({items:[{meter_id:'STALE',energy_kwh:'999',peak_power_kw:'999',windows:999}]}));
    await waitFor(()=>expect(calls).toBe(2));
    expect(screen.queryByText('STALE')).toBeNull();
  });
});
