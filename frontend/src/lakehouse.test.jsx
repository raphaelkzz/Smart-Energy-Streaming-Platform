import React from 'react';
import {afterEach,it,vi,expect} from 'vitest';
import {cleanup,fireEvent,render,screen} from '@testing-library/react';
import {Lakehouse,Monthly} from './Lakehouse';

afterEach(()=>{cleanup();vi.unstubAllGlobals();});
function respond(body){
  const fn=vi.fn(async()=>({ok:true,status:200,json:async()=>body}));
  vi.stubGlobal('fetch',fn);
  return fn;
}

it('loads six months on demand and handles a zero baseline',async()=>{
  const fetch=respond({items:[1,2,3,0,10,15].map((kwh,i)=>({month_id:String(i),kwh,alerts:0,peak_kw:1,peak_hour:5}))});
  render(<Monthly meter="MT_003" token="session" onExit={vi.fn()}/>);
  expect(fetch).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button',{name:'So sánh theo tháng'}));
  await screen.findByText(/Tăng 50%/);
  expect(fetch.mock.calls[0][0]).toBe('/meters/MT_003/monthly');
  fireEvent.click(screen.getByRole('button',{name:/Tháng 5/}));
  expect(screen.getByText(/Tháng trước bằng 0/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button',{name:/Tháng 1/}));
  expect(screen.getByText(/Chưa có tháng trước/)).toBeTruthy();
});

it('shows snapshot provenance and the last successful build',async()=>{
  const fetch=respond({quality:{rows:347520,eligible:345600,meters:20,dst:1920,unique_keys:347520,invalid:0,zeros:350},
    tables:[{name:'silver',bytes:1234,files:6,rows:347520,snapshot:'123456789123456789'}],
    reconciliation:{monthly:120,differences:0},source_bytes:20396393,
    built_at:'2026-12-18T01:00:00Z',history:[]});
  render(<Lakehouse token="session" onExit={vi.fn()}/>);
  await screen.findByText('123456789123456789');
  expect(screen.getByText(/Bản sao đã kiểm tra/)).toBeTruthy();
  expect(fetch.mock.calls[0][0]).toBe('/admin/lakehouse');
});
