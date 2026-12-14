import copy
import json
import sys
import tempfile
import unittest
from datetime import datetime,timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import median_mad_week10 as m

CFG=json.loads(m.PROTOCOL.read_text())


def row(p='10',split='train',time='2014-01-01 00:00:00',label='',kind='spike',quality='regular',meter='m'):
    return {'power_kw':p,'split':split,'source_local_time':time,'meter_id':meter,
            'source_day_quality':quality,'injected_event_id':label,'anomaly_type':kind}


class Week10Tests(unittest.TestCase):
    def test_median_and_mad(self):
        self.assertEqual(m.stats([Decimal(x) for x in [1,2,3,100]]),{'n':4,'median':'2.5','mad':'1.0'})

    def test_train_only_and_dst(self):
        a=[row(str(x)) for x in range(1,41)]
        clean=m.fit(a)
        contaminated=a+[row('999999',split='test'),row('999999',split='validation'),row('999999',quality='dst_transition_day')]
        self.assertEqual(clean,m.fit(contaminated));self.assertEqual(clean['training_rows'],40)

    def test_constant_group_floor_and_boundary(self):
        model=m.fit([row() for _ in range(40)])
        alarm,threshold,status=m.predict(model,CFG,3,row('13'))
        self.assertFalse(alarm);self.assertEqual(Decimal(threshold),Decimal(13));self.assertIn('scale_floor',status)
        self.assertTrue(m.predict(model,CFG,3,row('13.00001'))[0])
        self.assertTrue(m.predict(model,CFG,3,row('0'))[0])

    def test_fallback_hour_missing(self):
        model=m.fit([row(str(x)) for x in range(1,41)])
        self.assertIn('meter_fallback',m.predict(model,CFG,3,row(time='2014-02-01 01:00:00'))[2])

    def test_insufficient_history(self):
        model=m.fit([row() for _ in range(31)])
        self.assertEqual(m.predict(model,CFG,3,row())[2],'insufficient_history')
        self.assertIsNone(m.predict(model,CFG,3,row(meter='unknown'))[0])

    def test_zero_hour_mad_uses_meter_scale(self):
        model={'meters':{'m':{'n':100,'median':'20','mad':'5'}},'hours':{'m|00':{'n':40,'median':'10','mad':'0'}}}
        _,threshold,status=m.predict(model,CFG,2,row())
        self.assertEqual(Decimal(threshold),Decimal('24.8260'));self.assertIn('zero_mad_meter_scale',status)

    def test_prediction_does_not_use_label_split_or_future(self):
        model=m.fit([row() for _ in range(40)]);r=row('15',split='validation')
        first=m.predict(model,CFG,3,r)
        r.update(injected_event_id='changed',anomaly_type='changed',split='test')
        self.assertEqual(first,m.predict(model,CFG,3,r))

    def test_invalid_and_dst(self):
        model=m.fit([row() for _ in range(40)])
        for value in ['NaN','Infinity','-1','x']: self.assertEqual(m.predict(model,CFG,3,row(value))[2],'invalid')
        self.assertEqual(m.predict(model,CFG,3,row(quality='dst_transition_day'))[2],'excluded_dst')

    def test_fixed_boundaries(self):
        self.assertFalse(m.fixed(row('49.999')));self.assertTrue(m.fixed(row('50')));self.assertTrue(m.fixed(row('0')))

    def test_segments_gaps_ids(self):
        rows=[row(time=t) for t in ['2014-01-01 00:00:00','2014-01-01 00:15:00','2014-01-01 01:00:00']]
        self.assertEqual(m.segments(rows,[True]*3),[(0,2),(2,3)])
        self.assertEqual(m.segments(rows,[True]*3,['a','b','b']),[(0,1),(1,2),(2,3)])

    def test_metrics_abstention_and_delay(self):
        rows=[row(time=f'2014-01-01 00:{i*15:02d}:00',label='e' if i<2 else '') for i in range(3)]
        r=m.metrics(rows,[None,True,True])
        self.assertEqual((r['points']['tp'],r['points']['fn'],r['points']['fp_under_injection_labels']),(1,1,1))
        self.assertEqual(r['covered_points'],2);self.assertEqual(r['eligible_points'],3)
        self.assertEqual(r['events']['tp'],1);self.assertEqual(r['detected_event_delay_minutes'],[15])

    def test_choose_recall_constraint_and_ties(self):
        def c(k,recall,f1): return {'k':k,'metrics':{'events':{'recall':recall,'f1':f1},'points':{'f1':f1},'outside_injected_alert_points':2}}
        base={'events':{'recall':.5}}
        self.assertEqual(m.choose([c(2,.4,.9),c(3,.6,.5),c(4,.6,.5)],base)[0]['k'],4)
        best,met=m.choose([c(2,.3,.9),c(3,.4,.5)],base)
        self.assertFalse(met);self.assertEqual(best['k'],3)

    def test_lock_tamper_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp);(d/'source').write_text('original');(d/'labels').write_text('labels');(d/'model.json').write_text('{}')
            lock={'hashes':{'model.json':m.digest(d/'model.json')},'source_sha256':m.digest(d/'source'),
                  'labeled_sha256':m.digest(d/'labels'),'script_sha256':m.digest(Path(m.__file__))}
            (d/'lock.json').write_text(json.dumps(lock))
            with patch.object(m,'SOURCE',d/'source'),patch.object(m,'LABELED',d/'labels'):
                self.assertEqual(m.verify_lock(d),lock)
                (d/'model.json').write_text('{"edited":true}')
                with self.assertRaises(ValueError): m.verify_lock(d)

    def test_exclusive_result_write(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'result.json';m.write_json(path,{'x':1})
            with self.assertRaises(FileExistsError): m.write_json(path,{'x':2})


if __name__=='__main__': unittest.main()
