import { describe, it, expect, vi } from 'vitest';
import { allReadings, apiRequest, dailyEnergy, dateRange, nextDay } from './data';

describe('Source dates and complete data', () => {
  it('includes the selected last day and crosses months without local timezone conversion', () => {
    expect(nextDay('2014-01-31')).toBe('2014-02-01');
    expect(nextDay('2014-06-30')).toBe('2014-07-01');
    const params = new URLSearchParams(dateRange('2014-03-01','2014-03-31'));
    expect(params.get('end')).toBe('2014-04-01T00:00:00');
  });
  it.each([['2014-01-01','2014-02-01'],['2014-03-02','2014-03-01'],['2013-12-31','2014-01-01'],['2014-06-01','2014-07-01'],['','2014-01-01'],['2014-02-30','2014-03-01']])('rejects invalid ranges %s – %s', (from,to) => {
    expect(()=>dateRange(from,to)).toThrow();
  });
  it('excludes the DST day rather than charting its total as normal or zero', () => {
    expect(dailyEnergy([
      {source_local_time:'2014-03-29 00:00:00',energy_kwh:'2',consumption_evaluation_eligible:true},
      {source_local_time:'2014-03-29 00:15:00',energy_kwh:'3',consumption_evaluation_eligible:true},
      {source_local_time:'2014-03-30 00:00:00',energy_kwh:'100',consumption_evaluation_eligible:false},
    ])).toEqual([{label:'2014-03-29',value:5,excluded:false,count:2},{label:'2014-03-30',value:null,excluded:true,count:0}]);
  });
  it('fetches every server page before returning', async () => {
    const request = vi.fn().mockResolvedValueOnce({items:[1,2],next_after_ms:10}).mockResolvedValueOnce({items:[3],next_after_ms:null});
    expect(await allReadings(request,'MT_002','start=a&end=b')).toEqual([1,2,3]);
    expect(request.mock.calls[1][0]).toContain('after_ms=10');
  });
  it('rejects a repeated cursor, without silently returning a partial chart', async () => {
    const request = vi.fn().mockResolvedValue({items:[1],next_after_ms:10});
    await expect(allReadings(request,'MT_002','')).rejects.toThrow();
  });
  it('does not swallow a failed later page', async () => {
    const request = vi.fn().mockResolvedValueOnce({items:[1],next_after_ms:10}).mockRejectedValueOnce(new Error('offline'));
    await expect(allReadings(request,'MT_002','')).rejects.toThrow('offline');
  });
  it('maps backend errors without echoing internal bodies', async () => {
    vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:false,status:503,json:()=>({detail:'secret'})}));
    await expect(apiRequest('/summary')).rejects.toMatchObject({status:503,message:'Dữ liệu tạm thời chưa truy cập được. Vui lòng thử lại sau.'});
    vi.unstubAllGlobals();
  });
});
