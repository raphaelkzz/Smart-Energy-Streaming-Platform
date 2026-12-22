import React from 'react';
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { EnergyOverview } from './EnergyOverview';

afterEach(cleanup);

const meters = [
  { meter_id: 'MT_002', energy_kwh: '25', peak_power_kw: '37', windows: 96 },
  { meter_id: 'MT_003', energy_kwh: '75', peak_power_kw: '29', windows: 96 },
];

it('orders meters by consumption or peak, without changing their shares or selection', () => {
  const select = vi.fn();
  render(<EnergyOverview summary={meters} total={100} onSelect={select}/>);
  const first = () => screen.getAllByRole('button', { name: /^Xem MT_/ })[0];
  expect(first().getAttribute('aria-label')).toBe('Xem MT_003');
  fireEvent.change(screen.getByLabelText('Sắp xếp công tơ'), {target:{value:'peak'}});
  expect(first().getAttribute('aria-label')).toBe('Xem MT_002');
  expect(screen.getByRole('list').textContent).toContain('MT_00375%');
  fireEvent.click(first());
  expect(select).toHaveBeenCalledWith('MT_002');
});

it('preserves zero readings and omits a meaningless share chart if all totals are zero', () => {
  const summary = meters.map(row => ({...row, energy_kwh: '0', peak_power_kw: '0'}));
  render(<EnergyOverview summary={summary} total={0} onSelect={vi.fn()}/>);
  expect(screen.getAllByRole('button', {name:/^Xem MT_/})).toHaveLength(2);
  expect(screen.queryByText('Tỷ trọng tiêu thụ')).toBeNull();
});

it('groups smaller shares while retaining access to every meter', () => {
  const summary = Array.from({length: 6}, (_,i) => ({
    ...meters[0], meter_id:'MT_00'+(i+2), energy_kwh:String(i+1),
  }));
  render(<EnergyOverview summary={summary} total={21} onSelect={vi.fn()}/>);
  expect(screen.getByText('2 công tơ khác').textContent).toContain('14,3%');
  expect(screen.getAllByRole('button', {name:/^Xem MT_/})).toHaveLength(6);
});
