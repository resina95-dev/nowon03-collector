import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import collector as c
from prepare_run import scheduled_window
from test_collector import Clock


class WindowTests(unittest.TestCase):
    def setUp(self):
        c.STOP=False
        self.config=json.loads(Path('config.json').read_text())

    def test_two_windows_append_one_file_and_deduplicate_independently(self):
        calls=[]
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {'DATA_GO_KR_SERVICE_KEY':'fake-secret'}), patch('collector.os.fsync'):
            for window_id,hour,minute in [('morning',8,20),('evening',16,20)]:
                clock=Clock(hour,minute)
                def request(target,key,run_id,timeout):
                    calls.append((window_id,target.service,clock()))
                    return dict(record_type='response',api_kind=target.name, service=target.service,
                        collected_at_kst=c.stamp(clock()), http_status=200,error=None,
                        **c.body_fields(b'<ServiceResult><msgHeader><headerCd>0</headerCd></msgHeader></ServiceResult>'))
                with patch('collector.now',clock):
                    self.assertEqual(c.collect(self.config,'collect',directory,clock,clock.sleep,request,window_id=window_id),0)
                    before=len(calls)
                    self.assertEqual(c.collect(self.config,'collect',directory,clock,clock.sleep,request,window_id=window_id),0)
                    self.assertEqual(len(calls),before)
            files=list(Path(directory).glob('*.gz'))
            self.assertEqual(len(files),1)
            rows=[json.loads(s) for s in gzip.decompress(files[0].read_bytes()).splitlines()]
            self.assertEqual(len(calls),840)
            self.assertEqual(sum(x[0]=='morning' for x in calls),360)
            self.assertEqual(sum(x[0]=='evening' for x in calls),480)
            self.assertEqual(min(t for w,_,t in calls if w=='evening'),Clock(17)())
            self.assertLess(max(t for w,_,t in calls if w=='evening'),Clock(21)())
            self.assertTrue(all(r['window_id'] in ('morning','evening') for r in rows))
            self.assertEqual([r['calls'] for r in rows if r['record_type']=='run_end'],[360,480])

    def test_full_day_budget_is_checked_before_any_request(self):
        self.config['windows']['evening']['intervals_seconds']['bus_position']=30
        request=Mock()
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                c.collect(self.config,'collect',directory,request=request,window_id='morning')
        request.assert_not_called()

    def test_late_morning_cannot_turn_into_evening(self):
        self.assertEqual(scheduled_window(self.config,'20 23 * * *'),'morning')
        self.assertEqual(scheduled_window(self.config,'20 7 * * *'),'evening')
        with self.assertRaises(ValueError): scheduled_window(self.config,'unknown')
        clock=Clock(18)
        request=Mock()
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ',{'DATA_GO_KR_SERVICE_KEY':'fake'}), patch('collector.now',clock):
            self.assertEqual(c.collect(self.config,'collect',directory,clock,clock.sleep,request,window_id='morning'),0)
        request.assert_not_called()

    def test_invalid_windows_and_fractional_slot_counts(self):
        items=c.targets(self.config,'collect')
        self.config['windows']['evening']['start_kst']='11:00'
        with self.assertRaises(ValueError): c.daily_plan(items,self.config)
        self.config['windows']['evening']['start_kst']='17:00'
        for window in self.config['windows'].values():
            window['intervals_seconds']['bus_arrival']=73
        plan=c.daily_plan(items,self.config)
        self.assertEqual(plan['service_calls']['bus_arrival'],148+198)

    def test_legacy_morning_record_does_not_block_evening(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'2026-12-08.jsonl.gz'
            row=dict(record_type='run_start',mode='collect',collected_at_kst='2026-12-08T08:20:00+09:00')
            path.write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
            self.assertFalse(c.has_window_run(directory,'2026-12-08','morning'))
            row['record_type']='response'
            path.write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
            self.assertTrue(c.has_window_run(directory,'2026-12-08','morning'))
            self.assertFalse(c.has_window_run(directory,'2026-12-08','evening'))
