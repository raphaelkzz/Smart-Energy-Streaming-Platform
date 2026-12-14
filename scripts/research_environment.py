"""Record selected environment fields; never serialize Compose environment/secrets."""
import json
import platform
from pathlib import Path
from research_runner import command, compose, ROOT, digest


def capture(target=None, captured_on='2026-11-06', limitations=None, extra_files=()):
    config=json.loads(compose('config','--format','json'))
    names=['redpanda','jobmanager','taskmanager','clickhouse','risingwave']
    services={}
    for name in names:
        s=config['services'][name]
        img=json.loads(command('docker','image','inspect',s['image']))[0]
        services[name]={'image':s['image'],'image_id':img['Id'],'repo_digests':img.get('RepoDigests',[]),
                        'cpus':s.get('cpus'),'mem_limit':s.get('mem_limit')}
    info=json.loads(command('docker','info','--format','{{json .}}'))
    files=['compose.research.yaml','flink/research/ResearchJob.java','risingwave/sql/research.sql',
           'risingwave/research.toml','clickhouse/init/003_research.sql','scripts/research_runner.py',
           'research/week08/PROTOCOL.md','research/week04/replay_plan.json']
    files.extend(extra_files)
    r={'captured_on':captured_on,'platform':platform.platform(),'python':platform.python_version(),
       'docker':{k:info[k] for k in ['ServerVersion','NCPU','MemTotal','OperatingSystem','KernelVersion']},
       'services':services,'sha256':{p:digest(ROOT/p) for p in files},
       'limitations':limitations if limitations is not None else ['Windows desktop applications remained open. No OS process isolation.',
                       'First RisingWave 100/s pilot overlapped a short offline anomaly build on host; retained and disclosed, not silently excluded.',
                       'Documentation editing and spreadsheet preview activity were not isolated from the Windows host during pilot.',
                       'Container resource measurements exclude Windows/WSL/producer/client.']}
    target=target or ROOT/'research/week08/environment.json'
    target.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(target)


if __name__=='__main__': capture()
