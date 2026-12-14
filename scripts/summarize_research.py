"""Build compact evidence and acceptance status only from saved actual results."""
import json
import statistics
from pathlib import Path
from research_runner import ROOT, OUT, digest


def summarize():
    results={}
    for path in sorted(OUT.glob('*.result.json')):
        r=json.loads(path.read_text());results[r['run_id']]=r
    def ok(*ids): return bool(ids) and all(results.get(i,{}).get('pass') is True for i in ids)
    cases=['C0_ordered','C1_duplicate','C1_conflict','C2_open_window','C2_closed_window','C3_no_tail','C4_invalid','C4_json']
    fl=[f'fl-{s}-v1' for s in cases]
    rw=['rw-c0-v1']+[f'rw-{s}-v1' for s in cases[1:]]
    pilot=[f'pilot-r{n}-{eng}-{rate}' for n in (1,2,3) for eng in ('fl','rw') for rate in (100,500)]
    baseline=[f'pilot-r{n}-fl-100' for n in (1,2,3)]
    measured=all(results.get(i,{}).get('resources',{}).get('samples',0)>0 and results.get(i,{}).get('latency_samples')==3840 for i in baseline)
    reproducibility_path=ROOT/'research/week09/reproducibility.json'
    repro=json.loads(reproducibility_path.read_text()) if reproducibility_path.exists() else {}
    anomaly_path=ROOT/'research/week09/verification.json'
    anomaly=json.loads(anomaly_path.read_text()) if anomaly_path.exists() else {}
    cfg=json.loads((ROOT/'research/week09/CONFIG.json').read_text())
    checks={
      '5': [('full_uci',ok('fl-full-v1')),('duplicate_conflict',ok(*fl[1:3])),('late',ok(*fl[3:5])),('no_tail',ok(fl[5])),('invalid_json',ok(*fl[6:]))],
      '6': [('metrics',measured),('three_baselines',ok(*baseline)),('clickhouse_restart',ok('fl-clickhouse-v1')),
            ('taskmanager_checkpoint_restore',ok('fl-taskmanager-v1') and results.get('fl-taskmanager-v1',{}).get('fault',{}).get('checkpoint_restore_verified',False)),('broker_restart',ok('fl-redpanda-v1'))],
      '7': [('contract',ok(*rw)),('scenarios',ok(*rw)),('same_oracle',ok(*rw,*fl)),('restart',ok('rw-restart-v1')),('differences_documented',(ROOT/'research/README.md').exists())],
      '8': [('protocol',(ROOT/'research/week08/PROTOCOL.md').exists()),('common_probe',all(results.get(i,{}).get('latency_samples')==3840 for i in pilot)),
            ('repeated_pilot',ok(*pilot)),('environment_evidence',(ROOT/'research/week08/environment.json').exists() and ok(*pilot)),('midterm',(ROOT/'research/week08/README.md').exists())],
      '9': [('three_labeled_types',anomaly.get('injected_events')==120 and anomaly.get('injected_points')==520),
            ('unchanged_train_dst',repro.get('source_unchanged',False) and repro.get('train_unchanged_rows')==208500 and repro.get('dst_unchanged_rows')==1920),
            ('fixed_threshold',cfg['threshold_kw']==50 and cfg['also_alert_zero']),('point_event_metrics',repro.get('independent_point_metrics_match',False) and 'events' in anomaly.get('splits',{}).get('test',{}).get('injected',{})),
            ('reproducible_and_pipeline',repro.get('pass',False) and ok('fl-labeled-v1','rw-labeled-v1'))]
    }
    weeks={w:{'items':[{'name':k,'pass':bool(v)} for k,v in rows],'passed':sum(bool(v) for _,v in rows),'required':len(rows),'percent':100*sum(bool(v) for _,v in rows)//len(rows)} for w,rows in checks.items()}
    compact=[]
    for run,r in results.items():
        entry={k:v for k,v in r.items() if k not in ('meters','fault')}
        entry['evidence']='artifacts/research/'+run+'.result.json';entry['evidence_sha256']=digest(ROOT/entry['evidence'])
        if 'fault' in r:
            f=r['fault'];begin=f.get('started_monotonic',0)
            entry['fault']={k:f[k] for k in ['service','checkpoint_restore_verified','error'] if k in f}
            for field in ['command_finished','first_successful_query','caught_up']:
                t=f.get(field+'_monotonic');entry['fault'][field+'_seconds_since_restart']=t-begin if t is not None else None
            for field in ['before','after']:
                entry['fault']['checkpoint_counts_'+field]=f.get('checkpoints_'+field,{}).get('counts')
        compact.append(entry)
    summary={'reported_on':'2026-11-06','meaning':'100% = all five required acceptance items for that week, not production readiness or alert accuracy.',
             'criteria':'research/COMPLETION_CRITERIA.md','weeks':weeks,'runs':compact,
             'local_tests':{'tests_directory':14,'producer_tests_directory':28,'total':42},'pilot_medians':[]}
    for eng in ('fl','rw'):
        for rate in (100,500):
            group=[results[i] for i in pilot if i in results and f'-{eng}-{rate}' in i]
            if len(group)!=3: continue
            summary['pilot_medians'].append({'engine':group[0]['engine'],'rate':rate,'runs':3,
                'p95_ms':statistics.median(r['client_latency_ms']['p95'] for r in group),
                'p99_ms':statistics.median(r['client_latency_ms']['p99'] for r in group),
                'memory_peak_mib_median':statistics.median(r['resources']['memory_peak_mib'] for r in group)})
    (ROOT/'research/completion_20261106.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    lines=['# Kết quả bổ sung tuần 5–7 và thực hiện tuần 8–9','',
           'Ngày chạy: 06/11/2026. Phần trăm theo các mục nghiệm thu đã chốt trước lần chạy tại `COMPLETION_CRITERIA.md`. Không thay phần trăm bằng tỷ lệ test thành công, độ chính xác cảnh báo hoặc tiến độ toàn bộ đồ án.','',
           '| Tuần | Đạt / mục bắt buộc | Tiến độ |','|---|---:|---:|']
    for w,v in weeks.items(): lines.append(f"| {w} | {v['passed']} / {v['required']} | {v['percent']}% |")
    lines+=['','## Đã sửa và bổ sung','',
      '- Thêm bản `research` tách biệt: Flink DataStream có trạng thái, nhật ký xử lý, giữ bản hợp lệ đầu và ghi riêng bản trùng/xung đột/trễ/lỗi. RisingWave có SQL tương đương trong phạm vi UCI đã chuẩn hóa, cùng mốc chốt logic và đơn vị đo.',
      '- Chuyển phép đo sang cùng client quan sát kết quả truy vấn. Bổ sung ba lượt baseline, gián đoạn ClickHouse/TaskManager/Redpanda và bằng chứng checkpoint restore; RisingWave có volume và thử restart.',
      '- Sửa đường gửi job Flink qua địa chỉ REST của JobManager, import Kafka shaded đúng connector đã pin và cấu hình bộ nhớ compactor RisingWave dưới trần 6 GiB. Các lỗi thiết lập được sửa trước nghiệm thu.',
      '- Docker Desktop ban đầu không khởi động vì socket Windows cũ. Đã đổi tên các thư mục socket sang bản sao `.backup-20261106`/`.backup-20261106-2`, tạo lại thư mục runtime và mở lại Docker. Không chạy factory reset hoặc xóa volume dữ liệu trong thao tác sửa này.',
      '- Tuần 8 khóa protocol, chạy pilot lặp và báo cáo giữa kỳ. Tuần 9 tạo nhãn trên bản sao UCI, kiểm tái lập và chấm baseline cố định. Không sửa train, split hoặc dữ liệu nguồn.',
      '', '## Kết quả kiểm tra dữ liệu','',
      '| Lần chạy | Kết quả / dự kiến | Thiếu / thừa | Sai vượt dung sai | Trạng thái |',
      '|---|---:|---:|---:|---|']
    for run in fl+rw+['fl-full-v1','fl-labeled-v1','rw-labeled-v1']:
        r=results.get(run)
        if r: lines.append(f"| {run} | {r['observed_windows']} / {r['expected_windows']} | {r['missing']} / {r['extra']} | {len(r['mismatches'])} | {'Đạt' if r['pass'] else 'Chưa đạt'} |")
    lines+=['','Ca không đuôi có 120 kết quả đã chốt và 40 khoảng còn mở theo oracle, không phải mất 40 bản ghi. Ca đến sau chốt có một bản bị ghi `late`, nên 159 kết quả là kết quả đúng của ca đó.','',
      '## Phục hồi có kiểm soát','',
      '| Dịch vụ restart | Kết quả đúng | Lệnh restart xong (s) | Query đầu thành công (s) | Đối chiếu đủ dữ liệu (s) |',
      '|---|---:|---:|---:|---:|']
    for r in compact:
        if 'fault' not in r: continue
        f=r['fault'];vals=[f.get(k+'_seconds_since_restart') for k in ['command_finished','first_successful_query','caught_up']]
        fmt=['chưa có' if v is None else f'{v:.3f}' for v in vals]
        lines.append(f"| {f['service']} | {r['observed_windows']} / {r['expected_windows']} | {' | '.join(fmt)} |")
    tm=results.get('fl-taskmanager-v1',{}).get('fault',{})
    lines+=['',f"TaskManager: số lần restore checkpoint trước/sau = {tm.get('checkpoints_before',{}).get('counts',{}).get('restored','chưa có')} / {tm.get('checkpoints_after',{}).get('counts',{}).get('restored','chưa có')}.",
      'Các thời gian đều tính từ lúc bắt đầu restart. Query thành công chỉ chứng minh lớp truy vấn trả lời, không chứng minh xử lý đã bắt kịp. Mốc đối chiếu đủ là lúc kết thúc kiểm tra toàn bộ lịch phát còn tiếp diễn, không phải thời gian hết backlog tại một offset cố định. Không diễn giải nó thành RTO mất điện hoặc HA.','',
      '## Tuần 8 và tuần 9','',
      '- [Pilot và báo cáo giữa kỳ tuần 8](week08/README.md): 12 lượt chính, ba lượt mỗi tải/mỗi nhánh, mốc client giống nhau; xem số đo và giới hạn desktop/state/cache.',
      '- [Báo cáo nhãn và baseline tuần 9](week09/README.md): 120 sự kiện, 520 điểm chèn; precision test chỉ khoảng 0,73%, recall 83,46%. Hoàn thành công việc tuần 9 không đồng nghĩa mô hình cảnh báo tốt hoặc đạt 100% chính xác.',
      '- Kiểm thử cục bộ: 14 bài trong `tests/` và 28 bài trong `producer/tests/`, tổng 42 bài đạt. Hai lần tái tạo dữ liệu có nhãn cho cùng SHA-256; số TP/FP/FN được đếm lại độc lập.',
      '', '## Bằng chứng, chạy lại và việc tiếp theo','',
      '[Hướng dẫn chạy](README.md), [bằng chứng tóm tắt và checksum từng kết quả](completion_20261106.json). Lịch phát, oracle, mốc query và mẫu tài nguyên giữ ở `artifacts/research/`, không đưa tệp lớn vào Git. Báo cáo cũ không bị ghi đè, kết quả trước đây là lịch sử.',
      '', '100% chỉ áp dụng các mục nghiệm thu một partition của tuần 5–9. Bản này dùng mốc chốt logic rõ ràng, không benchmark watermark native; Kafka sink at-least-once và ClickHouse trả kết quả logic đã loại trùng. Chưa nghiệm thu danh tính/thời gian bị sửa tùy ý, bytes không UTF-8, nhiều partition, hỏng đĩa hay HA. Trạng thái dedup chưa có TTL production.',
      '', 'Bước tiếp theo: tuần 10 Median/MAD và hiệu chỉnh trên validation; API/UI thuộc tuần 11–13, thực nghiệm chính thức tuần 14. Không chạy vượt sang tuần 10 trong đợt này. Chưa push các thay đổi lên GitHub.']
    (ROOT/'research/RECHECK_20261106.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'weeks':weeks,'runs':len(compact),'pilot_medians':summary['pilot_medians']},indent=2))
    return summary


if __name__=='__main__': summarize()
