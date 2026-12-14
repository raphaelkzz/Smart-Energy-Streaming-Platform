"""Execute/resume protocol rounds. Existing successful evidence is never overwritten."""
import json
from research_runner import OUT, run_case
from research_services import start


def main():
    for round_number,engines in [(1,['risingwave','flink']),(2,['flink','risingwave']),(3,['risingwave','flink'])]:
        for engine in engines:
            short='rw' if engine=='risingwave' else 'fl'
            ids=[f'pilot-r{round_number}-{short}-{suffix}' for suffix in ['warm',100,500]]
            if all((OUT/(run+'.result.json')).exists() and json.loads((OUT/(run+'.result.json')).read_text())['pass'] for run in ids): continue
            start(engine)
            for run,rate,intervals in zip(ids,[100,100,500],[8,192,192]):
                path=OUT/(run+'.result.json')
                if path.exists():
                    if not json.loads(path.read_text())['pass']: raise RuntimeError('Failed evidence retained: '+run)
                    continue
                run_case(engine,'C0_ordered',intervals,rate,run)


if __name__=='__main__': main()
