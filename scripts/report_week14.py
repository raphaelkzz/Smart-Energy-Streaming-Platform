"""Recompute benchmark measures from raw observations and export the evidence."""
import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'artifacts/research'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def read_run(run, round_no, engine, rate, size):
    prefix = RAW / run
    result = read(prefix.with_suffix('.result.json'))
    expected = read(prefix.with_suffix('.expected.json'))
    stats = read(prefix.with_suffix('.resources.json'))
    polls = read(prefix.with_suffix('.polls.json'))
    with prefix.with_suffix('.visibility.csv').open(newline='') as f:
        trace = list(csv.DictReader(f))
    keys = {(x['meter_id'],int(x['window_start_ms'])) for x in trace}
    oracle = {(x['meter_id'],x['window_start_ms']) for x in expected['windows']}
    counts = {'accepted':size,'tail':40}
    first_offset = 0 if size==160 else (200 if rate==100 else 7920)
    checked(result['pass'] and result['stability_verified'] and result['run_id']==run
            and result['engine']==engine and result['rate']==rate and result['scenario']=='C0_ordered'
            and result['expected_counts']==result['actual_counts']==counts
            and result['expected_windows']==result['observed_windows']==result['latency_samples']==size
            and result['missing']==result['extra']==0 and not result['mismatches']
            and not result['producer_errors'] and result['broker_confirmed']==size+40
            and result['offsets']==[first_offset,first_offset+size+39]
            and keys==oracle and len(keys)==len(trace)==size, 'Incomplete run '+run)
    checked(polls[-1]['watermark_ms']==expected['final_watermark_ms'], 'Final watermark '+run)
    sends = [float(x['send_monotonic_s']) for x in trace]
    seen = [float(x['visible_monotonic_s']) for x in trace]
    delays = sorted((b-a)*1000 for a,b in zip(sends,seen))
    checked(delays[0]>=0, 'Invalid clock '+run)
    latency = {f'p{p}':delays[math.ceil(size*p/100)-1] for p in (50,95,99)}
    checked(latency==result['client_latency_ms'], 'Latency reconstruction '+run)
    good = [p for p in polls if 'windows_finished' in p]
    query_ms = [(p['windows_finished']-p['started'])*1000 for p in good]
    checked(set(seen)<={p['windows_finished'] for p in good}, 'Missing matching poll '+run)
    samples = [s['containers'] for s in stats if 'containers' in s]
    services = set(result['resources']['scope'])
    checked(all({c['name'].rsplit('-',2)[-2] for c in sample}==services for sample in samples)
            and len(samples)==result['resources']['samples']>0,'Missing container samples '+run)
    ram = max(sum(c['memory_bytes'] for c in sample)/2**20 for sample in samples)
    cpu = max(sum(c['cpu_percent'] for c in sample) for sample in samples)
    checked((ram,cpu)==(result['resources']['memory_peak_mib'],result['resources']['cpu_peak_sum']),
            'Resource reconstruction '+run)
    return dict(run=run,round=round_no,engine=engine,target_msg_s=rate,windows=size,
                messages=result['broker_confirmed'],send_msg_s=result['sender']['actual_messages_per_second'],
                visible_windows_s=size/(max(seen)-min(sends)),p50_ms=latency['p50'],p95_ms=latency['p95'],
                p99_ms=latency['p99'],query_median_ms=statistics.median(query_ms),ram_peak_mib=ram,
                cpu_peak_pct=cpu,resource_samples=len(samples),resource_errors=len(stats)-len(samples),
                poll_errors=len(polls)-len(good),max_abs_error=result['max_absolute_error'])


def write_csv(path, rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def plot(rows, medians, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes=plt.subplots(2,2,figsize=(10,7),layout='constrained')
    panels=[('p95_ms','Độ trễ nhìn thấy kết quả p95 (giây)',1000),
            ('visible_windows_s','Tốc độ nhìn thấy kết quả (khoảng/giây)',1),
            ('ram_peak_mib','RAM đỉnh lấy mẫu (GiB)',1024),('cpu_peak_pct','CPU đỉnh lấy mẫu (%)',1)]
    for ax,(key,title,scale) in zip(axes.flat,panels):
        for pos,m in enumerate(medians):
            values=[r[key]/scale for r in rows if (r['engine'],r['target_msg_s'])==(m['engine'],m['target_msg_s'])]
            color='#235e81' if m['engine']=='flink' else '#b65425'
            ax.plot([min(values),max(values)],[pos,pos],color=color,linewidth=1)
            ax.scatter(values,[pos-.13,pos,pos+.13],s=23,facecolors='white',edgecolors=color,zorder=3)
            ax.scatter(m[key]/scale,pos,s=39,marker='D',color=color,zorder=4)
        ax.set_yticks(range(4),['Flink · 100','RisingWave · 100','Flink · 500','RisingWave · 500'])
        ax.set_ylim(3.5,-.5)
        ax.set_xlim(left=0)
        ax.set_title(title,loc='left',fontsize=11,weight='bold')
        ax.grid(axis='x',alpha=.2)
        ax.spines[['right','top','left']].set_visible(False)
    fig.suptitle('Thực nghiệm trên dữ liệu UCI\nBa lượt tại mỗi tải 100 và 500 bản tin/giây',fontsize=15)
    fig.supxlabel('Vòng tròn: từng lượt đo     ◆  Trung vị ba lượt     |     Tài nguyên bao gồm Redpanda',fontsize=9)
    fig.savefig(out,dpi=170)
    plt.close(fig)


def report(series, out):
    rows=[]
    all_runs=[]
    env=RAW/series/'environment.json'
    oracle_hashes={160:set(),7680:set()}
    for n in range(1,4):
        for engine in ('flink','risingwave'):
            for label,size,rate in [('warm',160,100),('100',7680,100),('500',7680,500)]:
                run=f'{series}-r{n}-{engine}-{label}'
                row=read_run(run,n,engine,rate,size)
                oracle_hashes[size].add(hashlib.sha256((RAW/(run+'.expected.json')).read_bytes()).hexdigest())
                all_runs.append(run)
                if label!='warm':
                    rows.append(row)
    checked(all(len(h)==1 for h in oracle_hashes.values()),'Oracle differs between repeats')
    metrics=('send_msg_s','visible_windows_s','p50_ms','p95_ms','p99_ms','query_median_ms','ram_peak_mib','cpu_peak_pct')
    medians=[]
    for rate in (100,500):
        for engine in ('flink','risingwave'):
            group=[r for r in rows if r['target_msg_s']==rate and r['engine']==engine]
            medians.append(dict(engine=engine,target_msg_s=rate,repeats=len(group),
                                **{k:statistics.median(r[k] for r in group) for k in metrics}))
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'runs.csv',rows)
    write_csv(out/'medians.csv',medians)
    plot(rows,medians,out/'comparison.png')
    with ZipFile(out/'observations.zip','w',ZIP_DEFLATED,compresslevel=6) as archive:
        archive.write(env,'environment.json')
        for run in all_runs:
            for suffix in ['.result.json','.resources.json','.polls.json','.visibility.csv']:
                archive.write(RAW/(run+suffix),run+suffix)
    summary=dict(series=series,warmups=len(all_runs)-len(rows),measured=len(rows),windows=sum(r['windows'] for r in rows),
                 confirmed=sum(r['messages'] for r in rows),oracle_sha256={n:next(iter(h)) for n,h in oracle_hashes.items()},
                 poll_errors=sum(r['poll_errors'] for r in rows),resource_errors=sum(r['resource_errors'] for r in rows),
                 medians=medians,raw_archive_sha256=hashlib.sha256((out/'observations.zip').read_bytes()).hexdigest())
    (out/'verification.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('series')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(report(args.series,args.out),indent=2))
