"""Regression cases added and run against 3913b59 before changing production code."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
import os
from unittest.mock import Mock, patch

import collector as c
from test_collector import Clock


class ScheduleRegressions(unittest.TestCase):
    def setUp(self):
        c.STOP = False
        self.config = json.loads(Path('config.json').read_text())

    def run_window(self, clock, window):
        calls, sleeps = [], []
        def sleep(seconds):
            sleeps.append(seconds)
            clock.sleep(seconds)
        def request(target, key, run_id, timeout):
            calls.append(clock())
            return dict(record_type='response', api_kind=target.name, service=target.service,
                        collected_at_kst=c.stamp(clock()), http_status=200, error=None,
                        **c.body_fields(b'<ServiceResult><msgHeader><headerCd>0</headerCd></msgHeader></ServiceResult>'))
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {'DATA_GO_KR_SERVICE_KEY': 'fake-key'}), patch('collector.now', clock), patch('collector.os.fsync'):
            result = c.collect(self.config, 'collect', directory, clock, sleep, request, window_id=window)
            rows = [json.loads(line) for path in Path(directory).glob('*.gz')
                    for line in gzip.decompress(path.read_bytes()).splitlines()]
        return result, rows, calls, sleeps

    def test_after_window_exits_without_wait_or_run_start(self):
        result, rows, calls, sleeps = self.run_window(Clock(12, 1), 'morning')
        self.assertEqual(result, 0)
        self.assertFalse(calls)
        self.assertFalse(sleeps)
        self.assertFalse(any(r['record_type'] == 'run_start' for r in rows))

    def test_delayed_evening_after_midnight_does_not_wait_for_next_evening(self):
        clock = Clock(4, 37)
        clock.value = clock.value.replace(day=9)
        result, rows, calls, sleeps = self.run_window(clock, 'evening')
        self.assertEqual(result, 0)
        self.assertEqual(len(sleeps), 0, 'Stale evening event must not wait until the next 17:00')
        self.assertFalse(calls)
        self.assertFalse(any(r['record_type'] == 'run_start' for r in rows))

    def test_mid_window_collects_only_remaining_slots(self):
        clock = Clock(20, 58)
        clock.value = clock.value.replace(second=30)
        result, rows, calls, _ = self.run_window(clock, 'evening')
        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 4)
        self.assertEqual(min(calls), Clock(20, 58)().replace(second=30))
        self.assertLess(max(calls), Clock(21)())
        self.assertEqual(rows[-1]['calls'], 4)

    def test_empty_start_from_real_incident_does_not_block_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            row = dict(record_type='run_start', mode='collect', window_id='evening',
                       collected_at_kst='2026-12-09T04:37:17+09:00')
            (Path(directory)/'2026-12-09.jsonl.gz').write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
            self.assertFalse(c.has_window_run(directory, '2026-12-09', 'evening'))

    def test_zero_response_finished_run_does_not_block_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = [dict(record_type=kind, mode='collect', window_id='evening',
                         collected_at_kst='2026-12-09T17:00:00+09:00', calls=0)
                    for kind in ['run_start', 'collection_start', 'run_end']]
            (Path(directory)/'2026-12-09.jsonl.gz').write_bytes(gzip.compress(
                ''.join(json.dumps(r)+'\n' for r in rows).encode()))
            self.assertFalse(c.has_window_run(directory, '2026-12-09', 'evening'))

    def test_even_one_failed_request_blocks_duplicate_window(self):
        with tempfile.TemporaryDirectory() as directory:
            row = dict(record_type='response', window_id='evening',
                       collected_at_kst='2026-12-09T17:01:00+09:00', error='transport_timeout')
            (Path(directory)/'2026-12-09.jsonl.gz').write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
            self.assertTrue(c.has_window_run(directory, '2026-12-09', 'evening'))
            self.assertFalse(c.has_window_run(directory, '2026-12-09', 'morning'))

    def test_empty_run_retry_actually_collects_and_preserves_old_record(self):
        clock=Clock(20,59)
        clock.value=clock.value.replace(day=9)
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {'DATA_GO_KR_SERVICE_KEY':'fake'}), patch('collector.now',clock):
            path=Path(directory)/'2026-12-09.jsonl.gz'
            old=dict(record_type='run_start',mode='collect',window_id='evening',
                     collected_at_kst='2026-12-09T04:37:17+09:00')
            path.write_bytes(gzip.compress((json.dumps(old)+'\n').encode()))
            def request(target,key,run_id,timeout):
                return dict(record_type='response',api_kind=target.name,service=target.service,
                            collected_at_kst=c.stamp(clock()),http_status=200,error=None,
                            **c.body_fields(b'<ServiceResult><msgHeader><headerCd>0</headerCd></msgHeader></ServiceResult>'))
            self.assertEqual(c.collect(self.config,'collect',directory,clock,clock.sleep,request,window_id='evening'),0)
            rows=[json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
            self.assertEqual(rows[0],old)
            self.assertEqual(sum(r['record_type']=='response' for r in rows),2)
            self.assertTrue(c.has_window_run(directory,'2026-12-09','evening'))

    def test_utc_cron_date_resolution_across_midnight(self):
        morning, evening = self.config['windows']['morning'], self.config['windows']['evening']
        self.assertEqual(c.collection_bounds(Clock(8, 20)(), morning)[0], Clock(9)())
        self.assertEqual(c.collection_bounds(Clock(4, 37)(), evening)[0].day, 7)
        self.assertEqual(c.collection_bounds(Clock(16, 20)(), evening)[0], Clock(17)())
        self.assertEqual(c.collection_bounds(Clock(20)(), evening)[1], Clock(21)())

    def test_explicit_future_date_cannot_create_overnight_wait(self):
        with tempfile.TemporaryDirectory() as directory, patch('collector.now', Clock(16,20)):
            request, sleeper = Mock(), Mock()
            self.assertEqual(c.collect(self.config, 'collect', directory, Clock(16,20), sleeper, request,
                                       window_id='evening', window_date='2026-12-09'), 0)
            request.assert_not_called()
            sleeper.assert_not_called()
            self.assertFalse(list(Path(directory).glob('*.gz')))

    def test_guard_rejects_expired_event_and_allows_today_empty_retry(self):
        import prepare_run
        previous = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path('config.json').write_text(json.dumps(self.config))
                output = Path(directory)/'outputs'
                for day, hour, minute, event, mode, cron, date, expected in [
                    (9,4,37,'schedule','', '20 7 * * *','','skip=true'),
                    (9,16,20,'workflow_dispatch','collect','','2026-12-09','skip=false'),
                    (9,21,0,'workflow_dispatch','collect','','2026-12-09','skip=true'),
                ]:
                    clock=Clock(hour,minute)
                    clock.value=clock.value.replace(day=day)
                    output.write_text('')
                    with patch.dict('os.environ',dict(GITHUB_OUTPUT=str(output),EVENT_NAME=event,
                        REQUESTED_MODE=mode,SCHEDULE_CRON=cron,REQUESTED_WINDOW='evening',REQUESTED_DATE=date)), patch('prepare_run.now',clock):
                        prepare_run.main()
                    self.assertIn(expected, output.read_text())
            finally:
                os.chdir(previous)

    def test_five_minute_diagnostic_budget_is_added_to_normal_day(self):
        from smoke import smoke_config
        cfg, start, end, extra = smoke_config(self.config, Clock(14, 2)())
        self.assertEqual((end-start).total_seconds(),300)
        self.assertEqual(extra, {'core_bus_combined':10})
        self.assertEqual(c.daily_plan(c.targets(cfg,'collect'),cfg)['bucket_calls'], extra)
        self.config['quota_buckets']['core_bus_combined']['daily_limit']=865
        with self.assertRaises(ValueError):
            smoke_config(self.config, Clock(14,2)())
