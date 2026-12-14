import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from research_runner import fixture, compare, percentile
from anomalies_week09 import evaluate, intervals


class ResearchTests(unittest.TestCase):
    def test_all_fixture_counts(self):
        checks={'C0_ordered':(160,200),'C1_duplicate':(160,205),'C1_conflict':(160,201),
                'C2_open_window':(160,200),'C2_closed_window':(159,200),'C3_no_tail':(120,160),
                'C4_invalid':(160,204),'C4_json':(160,201)}
        for scenario,(windows,messages) in checks.items():
            s,e,_=fixture(8,scenario,'test')
            self.assertEqual(len(s),messages);self.assertEqual(len(e['windows']),windows)
            self.assertEqual(sum(e['counts'].values()),messages)
            self.assertTrue(all(x['run_id']=='test' for x in s))

    def test_oracle_compare_detects_corruption(self):
        _,e,_=fixture(8,'C0_ordered','test')
        rows=[[r['meter_id'],r['window_start_ms'],r['window_end_ms'],r['avg_kw'],r['energy_kwh'],r['reading_count']] for r in e['windows']]
        self.assertTrue(compare(rows,e)['pass'])
        self.assertFalse(compare(rows[:-1],e)['pass'])
        bad=copy.deepcopy(rows);bad[0][4]='9999';self.assertFalse(compare(bad,e)['pass'])
        bad=copy.deepcopy(rows);bad[0][2]+=1;self.assertFalse(compare(bad,e)['pass'])
        with self.assertRaises(AssertionError): compare(rows+[rows[0]],e)

    def test_nearest_rank(self):
        self.assertEqual(percentile([5,1,3,2,4],.5),3)
        self.assertIsNone(percentile([], .99))

    def test_event_intervals(self):
        self.assertEqual(intervals([False,True,True,False,True]),[(1,3),(4,5)])
        self.assertEqual(intervals([]),[])

    def test_metrics_no_point_adjustment(self):
        rows=[{'meter_id':'m','power_kw':str(p),'injected_event_id':'e' if y else '',
               'source_day_quality':'regular'} for p,y in [(1,False),(60,True),(1,True),(0,False),(1,False)]]
        r=evaluate(rows,{'threshold_kw':50,'also_alert_zero':True,'event_iou_threshold':.1})
        self.assertEqual(r['points']['tp'],1);self.assertEqual(r['points']['fn'],1)
        self.assertEqual(r['points']['fp_under_injection_labels'],1)
        self.assertEqual(r['events']['tp'],1);self.assertEqual(r['events']['fp_under_injection_labels'],1)
        self.assertEqual(r['detected_event_delay_minutes'],[0])

    def test_empty_and_masked_metrics(self):
        cfg={'threshold_kw':50,'also_alert_zero':True,'event_iou_threshold':.1}
        self.assertIsNone(evaluate([],cfg)['points']['precision'])
        r=evaluate([{'meter_id':'m','power_kw':'0','injected_event_id':'','source_day_quality':'dst_transition_day'}],cfg)
        self.assertEqual(r['outside_injected_alert_points'],0)
        self.assertEqual(r['events']['fp_under_injection_labels'],0)

if __name__=='__main__': unittest.main()
