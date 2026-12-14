"""Run fresh, sequential week 14 blocks. Use a new series id for each experiment."""
import argparse
import contextlib
import json
import re
from datetime import date

import research_runner as runner
from research_environment import capture
from research_services import start


def benchmark(series):
    if not re.fullmatch(r'w14-[a-z0-9-]{1,28}',series):
        raise ValueError('Use a new series starting with w14-')
    folder=runner.OUT/series
    folder.mkdir(exist_ok=False,parents=True)
    capture(folder/'environment.json',date.today().isoformat(),
            ['One Windows client and Docker host. Host page cache is not reset between blocks.'],
            ['compose.yaml','scripts/research_services.py','scripts/benchmark_week14.py','research/week14/PROTOCOL.md'])
    for round_no,engines in enumerate([('risingwave','flink'),('flink','risingwave'),('risingwave','flink')],1):
        for engine in engines:
            block=f'{series}-r{round_no}-{engine}'
            runner.COMPOSE[runner.COMPOSE.index('-p')+1]=block
            if runner.command('docker','volume','ls','-q','--filter',f'label=com.docker.compose.project={block}').strip():
                raise ValueError(f'Existing volume for {block}; use a new series')
            try:
                print('Starting '+block,flush=True)
                start(engine)
                for label,intervals,rate in [('warm',8,100),('100',384,100),('500',384,500)]:
                    run=block+'-'+label
                    print(run,flush=True)
                    with (folder/(run+'.log')).open('x',encoding='utf-8') as log, contextlib.redirect_stdout(log):
                        result=runner.run_case(engine,'C0_ordered',intervals,rate,run,timeout=300,trace=True)
                    if result['latency_samples']!=intervals*20 or not result['resources']['samples']:
                        raise ValueError('Missing observations in '+run)
            finally:
                runner.compose('down')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('series')
    benchmark(parser.parse_args().series)
