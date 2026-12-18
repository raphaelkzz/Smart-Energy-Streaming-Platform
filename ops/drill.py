"""Isolated fault exercise, never appended to UCI or production counters."""
import csv
from .quality import OUT, FIELDS, inspect, save, gx_checks


def main():
    row=['MT_002','2014-01-01 00:00:00','2','train','regular']
    cases=[row]*1001+[row[:2]+[p]+row[3:] for p in ['4','-10','NaN']]
    cases.extend([['MT_999']+row[1:],['MT_003','2014-01-01 00:01:00']+row[2:],row[:3]])
    demo=OUT/'drill.csv'
    with demo.open('w',encoding='utf8',newline='') as f:
        csv.writer(f).writerows([FIELDS]+cases)
    stats=inspect(demo,OUT/'drill_rejected.jsonl')
    if stats['accepted']!=1 or stats['reasons']!=dict(duplicate=1000,conflict=1,power=2,
            unknown_meter=1,timestamp=1,schema=1) or any(gx_checks(stats).values()):
        raise ValueError('Fault drill failed')
    save(OUT/'drill.json',stats)
    print('PASS isolated quarantine drill',stats)


if __name__=='__main__':
    main()
