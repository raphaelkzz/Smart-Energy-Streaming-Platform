import React from 'react';
import {afterEach,expect,it} from 'vitest';
import {cleanup,render,screen,fireEvent} from '@testing-library/react';
import {Operations} from './Operations';
import {App} from './main';
import data from '../../research/lakehouse/gold.json';

afterEach(cleanup);
it('traces the monthly model and its input fact',()=>{
  render(<Operations data={data}/>);
  expect(screen.getByText('Quy trình Airflow')).toBeTruthy();
  fireEvent.click(screen.getByText('Nguồn gốc dữ liệu'));
  expect(screen.getByText(/monthly_usage · 120/)).toBeTruthy();
  fireEvent.click(screen.getByText('Kỳ cảnh báo'));
  expect(screen.getByText(/fact_alert · 365/)).toBeTruthy();
  expect(screen.getByText(/Đầu vào · stg_silver/)).toBeTruthy();
});
it('clearly separates the fault drill from the release',()=>{
  render(<Operations data={data}/>);
  fireEvent.click(screen.getByText('Chất lượng'));
  expect(screen.getByText(/Nguồn UCI có 0/)).toBeTruthy();
  expect(screen.getByText(/Lần thử riêng/)).toBeTruthy();
});
it('lets users check and hide their password',()=>{
  render(<App/>);
  const field=screen.getByLabelText('Mật khẩu');
  fireEvent.click(screen.getByLabelText('Hiện mật khẩu'));
  expect(field.type).toBe('text');
  fireEvent.click(screen.getByLabelText('Ẩn mật khẩu'));
  expect(field.type).toBe('password');
});
