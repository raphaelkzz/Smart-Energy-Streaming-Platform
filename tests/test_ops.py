import csv
import tempfile
from pathlib import Path
import unittest
from ops.quality import classify, inspect, FIELDS
from ops.exporter import metrics
from api.lake import report


class TestOperations(unittest.TestCase):
    def setUp(self):
        self.row=['MT_002','2014-01-01 00:00:00','1','train','regular']

    def test_first_valid_and_conflict(self):
        seen={}
        for value,error in [('-5','power'),('1',None),('1.00','duplicate'),('4','conflict')]:
            self.row[2]=value
            self.assertEqual(classify(self.row,seen),error)
        self.assertEqual(len(seen),1)

    def test_grid_and_dst(self):
        self.row[1]='2014-02-05 00:04:00'
        self.assertEqual(classify(self.row,{}),'timestamp')
        self.row[1]='2014-03-30 00:00:00'
        self.assertEqual(classify(self.row,{}),'metadata')
        self.row[4]='dst_transition_day'
        self.row[2]='0'
        self.assertIsNone(classify(self.row,{}))

    def test_quarantine_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'in.csv'
            target=Path(tmp)/'reject.jsonl'
            with path.open('w',newline='') as f:
                csv.writer(f).writerows([FIELDS,self.row,self.row,self.row[:3]])
            info=inspect(path,target)
            self.assertEqual(info['reasons'],{'duplicate':1,'schema':1})
            self.assertEqual(len(target.read_text().splitlines()),2)
            self.assertEqual(info['complete_days'],0)

    def test_release_matches_source(self):
        data=report(object())
        self.assertTrue(all(data['quality_gate']['checks'].values()))
        self.assertEqual(data['lineage']['source_sha256'],data['source_sha256'])
        self.assertEqual(data['lineage']['models']['fact_alert']['rows'],sum(x['alerts'] for x in data['monthly']))
        self.assertEqual(data['lineage']['matched'],120)
        self.assertEqual(data['operations']['status'],'success')

    def test_failure_metrics(self):
        payload=metrics({'status':'failed','tasks':{},'quality':{'quarantined':2},'password':'should-not-export'})
        self.assertIn(b'energy_run_failed 1.0',payload)
        self.assertIn(b'energy_rows_rejected 2.0',payload)
        self.assertNotIn(b'should-not-export',payload)
        self.assertNotIn(b'rows_per_second',payload)
