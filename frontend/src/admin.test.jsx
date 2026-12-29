import React from 'react';
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {Workspace} from './main';

const auth={access_token:'admin-test',expiresAt:Date.now()+1800000};
const response=(body,status=200)=>({ok:status<400,status,json:async()=>body});
function mount({role='admin',fail=false,reports=[]}={}) {
  const meters=['MT_002','MT_003','MT_004'];
  const items=[
    {username:'alice',email:'a@example.test',active:true,meters:['MT_002']},
    {username:'bob',email:null,active:false,meters:[]},
  ];
  const fetch=vi.fn(async(path,opts)=>{
    if(path==='/admin/alert-reports')return response({items:reports});
    if(path==='/admin/alert-reports/test/receive')return response({received_by:'operator'});
    if(path==='/meters/MT_003/alerts/1/review')return response({...JSON.parse(opts.body),version:1,acknowledged_at:'now'});
    if(path==='/auth/me')return response({username:'operator',role});
    if(path==='/meters')return response({items:meters.map(meter_id=>({meter_id}))});
    if(path==='/alerts')return response({meters,items:[
      {meter_id:'MT_003',source_local_time:'2014-06-01 01:00:00',window_start_ms:1,reason:'zero'},
      {meter_id:'MT_004',source_local_time:'2014-05-30 12:15:00',window_start_ms:2,reason:'high',
        power_kw:'70',threshold_kw:'50',acknowledged_at:'reviewed'},
    ]});
    if(path==='/admin/users' && opts.method==='POST')return response({username:'new.user',active:true,email:null,meters:[]},201);
    if(path==='/admin/users')return response({items,meters});
    if(path.endsWith('/access'))return response(null,fail?409:204);
    if(path.startsWith('/summary'))return response({items:[]});
    throw new Error(path);
  });
  vi.stubGlobal('fetch',fetch);
  render(<Workspace auth={auth} onExit={vi.fn()}/>);
  return fetch;
}
beforeEach(()=>{
  HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','');};
  HTMLDialogElement.prototype.close=function(){this.removeAttribute('open');};
});
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
const click=async name=>fireEvent.click(await screen.findByRole('button',{name}));
const toggle=async name=>fireEvent.click(await screen.findByRole('checkbox',{name}));

it('sends only the explicit report message from the customer inbox',async()=>{
  const fetch=mount({role:'customer'});
  await click(/Cảnh báo.*chưa xác nhận/);
  await click('Phản hồi');
  fireEvent.click(screen.getByLabelText('Báo cáo bất thường'));
  fireEvent.change(screen.getByLabelText('Lời nhắn gửi quản trị viên'),{target:{value:'Kiểm tra giúp'}});
  await click('Gửi báo cáo');
  await screen.findByText(/Đã gửi báo cáo MT_003/);
  const [,opts]=fetch.mock.calls.find(([path])=>path.endsWith('/review'));
  expect(JSON.parse(opts.body)).toEqual({version:0,status:'abnormal',message:'Kiểm tra giúp'});
  expect(fetch.mock.calls.some(([path])=>path.startsWith('/admin/'))).toBe(false);
});

it('alerts the administrator and opens the customer report queue',async()=>{
  const reports=[{username:'alice',meter_id:'MT_003',reason:'zero',report_id:'test',
    source_local_time:'2014-06-01 01:00:00',message:'Xin kiểm tra',reported_at:'2026-12-29T08:00:00Z'}];
  const fetch=mount({reports});
  await click(/1 báo cáo chờ tiếp nhận/);
  await screen.findByText('Xin kiểm tra');
  await click('Tiếp nhận');
  await screen.findByText(/Đã tiếp nhận báo cáo của alice/);
  expect(fetch.mock.calls.find(([path])=>path.endsWith('/receive'))[1].method).toBe('PUT');
});

it.each(['admin','customer'])('opens and filters the %s alert menu',async role=>{
  mount({role});
  await click(/Cảnh báo.*1.*chưa xác nhận/);
  const dialog=await screen.findByRole('dialog');
  expect(dialog.textContent).toContain(role==='admin'?'Toàn bộ công tơ':'Chỉ các công tơ');
  expect(dialog.querySelectorAll('article')).toHaveLength(2);
  fireEvent.change(screen.getByLabelText('Loại cảnh báo'),{target:{value:'high'}});
  expect(dialog.querySelector('article').textContent).toContain('MT_004');
  fireEvent.change(screen.getByLabelText('Lọc trạng thái'),{target:{value:'pending'}});
  expect(dialog.textContent).toContain('Không có cảnh báo phù hợp');
  await click('Đóng cảnh báo');
  expect(screen.queryByRole('dialog')).toBeNull();
});

it('opens the dedicated admin page and confirms a mixed grant and revoke',async()=>{
  const fetch=mount();
  await toggle('MT_002');await toggle('MT_003');
  await click('Lưu thay đổi');
  expect(fetch.mock.calls.some(([p])=>p.endsWith('/access'))).toBe(false);
  await click('Xác nhận lưu');
  await screen.findByText(/Đã lưu quyền xem 1 công tơ cho alice/);
  const [,opts]=fetch.mock.calls.find(([p])=>p==='/admin/users/alice/access');
  expect(JSON.parse(opts.body)).toEqual({active:true,meters:['MT_003'],expected_active:true,expected_meters:['MT_002']});
  expect(opts.headers.Authorization).toBe('Bearer admin-test');
  await click('Theo dõi điện năng');
  await click('Quản lý khách hàng');
  await screen.findByText('a@example.test');
});
it('shows a conflict, then refreshes instead of reporting success',async()=>{
  mount({fail:true});
  await toggle('MT_004');await click('Lưu thay đổi');
  await screen.findByText(/Dữ liệu đã thay đổi/);
  expect(screen.queryByText(/Đã lưu quyền/)).toBeNull();
  await click('Hoàn tác');
  expect(screen.getByRole('checkbox',{name:'MT_004'}).checked).toBe(false);
});
it('filters users and asks for confirmation before unlocking',async()=>{
  mount();
  const input=await screen.findByLabelText('Tìm khách hàng');
  fireEvent.change(input,{target:{value:'bob'}});
  await click('Mở khóa');await click('Xác nhận mở khóa');
  await screen.findByText('Đã mở khóa bob.');
  await click('Khóa tài khoản');await click('Xác nhận khóa');
  await screen.findByText('Đã khóa bob.');
});
it('creates an account with no grants and validates the repeated password',async()=>{
  mount();
  await screen.findByLabelText('Tìm khách hàng');
  await click('Thêm khách hàng');
  const fill=(label,value)=>fireEvent.change(screen.getByLabelText(label),{target:{value}});
  fill('Tên đăng nhập','new.user');fill('Mật khẩu','example-only-123');fill('Nhập lại mật khẩu','incorrect-value');
  await click('Tạo tài khoản');
  await screen.findByText('Hai mật khẩu chưa khớp.');
  fill('Nhập lại mật khẩu','example-only-123');await click('Tạo tài khoản');
  await screen.findByText(/Đã tạo new.user/);
  expect(screen.getByRole('checkbox',{name:'MT_002'}).checked).toBe(false);
});
it('keeps all admin actions out of customer sessions',async()=>{
  const fetch=mount({role:'customer'});
  await waitFor(()=>expect(screen.getByText('Tổng quan tiêu thụ')).toBeTruthy());
  expect(screen.queryByText('Quản lý khách hàng')).toBeNull();
  expect(fetch.mock.calls.some(([path])=>path.startsWith('/admin'))).toBe(false);
});
