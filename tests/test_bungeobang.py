import copy
from datetime import datetime, timedelta
import json
import gzip
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from collector import KST, body_fields
from check_bungeobang import inspect
from check_evening import inspect as inspect_evening, readme_section

TARGET = json.loads(Path('config.json').read_text())['bungeobang_observation']


def row(minute, items, error=None, run='one', window='evening'):
    at=datetime(2026,12,9,17,tzinfo=KST)+timedelta(minutes=minute)
    body='<ServiceResult><msgHeader><headerCd>0</headerCd></msgHeader><msgBody>'
    for vehicle,order,tm in items:
        body+=f'<itemList><vehId>{vehicle}</vehId><sectOrd>{order}</sectOrd><sectionId>s{order}</sectionId><dataTm>{tm}</dataTm><stopFlag>1</stopFlag></itemList>'
    body+='</msgBody></ServiceResult>'
    return dict(record_type='response',api_kind='nowon03_position',window_id=window,run_id=run,
        collected_at_kst=at.isoformat(),http_status=200,error=error,**body_fields(body.encode()))


class BungeobangTests(unittest.TestCase):
    def test_two_orders_have_separate_vehicle_totals_updates_and_paths(self):
        rows=[row(i,[('bus',order,tm)]) for i,order,tm in [
            (0,13,'20261209170000'),(1,13,'20261209170000'),(2,13,'20261209170200'),
            (3,14,'20261209170300'),(4,15,'20261209170400'),(5,16,'20261209170500'),
            (6,29,'20261209170600'),(7,29,'20261209170600'),(8,28,'20261209170800')]]
        saved=copy.deepcopy(rows)
        result=inspect(rows,TARGET)
        a,b=result['episodes']
        self.assertEqual(rows,saved)
        self.assertEqual(a['observed_span_seconds'],120)
        self.assertEqual(a['data_tm_states'],{'unchanged':1,'advanced':1})
        self.assertEqual(a['observed_order_sequence'],['13','14','15','16'])
        self.assertEqual(a['next_observed_direction'],'increasing_sect_ord')
        self.assertTrue(a['direction_is_contiguous'])
        self.assertTrue(a['left_censored'])
        self.assertFalse(a['right_censored'])
        self.assertEqual(b['observed_span_seconds'],60)
        self.assertEqual(b['data_tm_states'],{'unchanged':1})
        self.assertFalse(b['data_tm_advanced_observed'])
        self.assertFalse(b['left_censored'])
        self.assertEqual(b['next_observed_direction'],'decreasing_sect_ord')
        self.assertEqual(result['by_sect_ord']['13']['bus']['total_observed_span_seconds'],120)
        self.assertEqual(result['by_sect_ord']['29']['bus']['total_observed_span_seconds'],60)

    def test_repeated_visits_and_vehicles_do_not_merge(self):
        rows=[row(i,[('a',order,f'20261209170{i}00'),('b',29,'20261209170000')])
              for i,order in enumerate([12,13,13,14,13,13,14])]
        result=inspect(rows,TARGET)
        a=result['by_sect_ord']['13']['a']
        self.assertEqual(a['episode_count'],2)
        self.assertEqual(a['total_observed_span_seconds'],120)
        self.assertEqual(result['by_sect_ord']['29']['b']['total_observed_span_seconds'],360)
        self.assertEqual(a['observed_paths'][0]['orders'],['13','14','13'])

    def test_failures_missing_vehicles_gaps_and_runs_split_episodes(self):
        rows=[row(0,[('a',13,'20261209170000')]),
              row(1,[('b',14,'20261209170100')]),
              row(2,[('a',13,'20261209170200')]),
              row(3,[],error='http_error'),
              row(4,[('a',13,'20261209170400')]),
              row(7,[('a',13,'20261209170700')]),
              row(8,[('a',13,'20261209170800')],run='two'),
              row(9,[('a',14,'20261209170900')],run='two')]
        result=inspect(rows,TARGET)
        self.assertEqual(len(result['episodes']),5)
        self.assertTrue(all(e['observed_span_seconds']==0 for e in result['episodes']))
        self.assertFalse(result['episodes'][0]['direction_is_contiguous'])
        self.assertTrue(result['episodes'][-1]['direction_is_contiguous'])
        self.assertTrue(result['episodes'][0]['right_censored'])

    def test_invalid_regressed_timestamps_and_end_censoring_remain_visible(self):
        rows=[row(0,[('a',29,'bad')]),row(1,[('a',29,'20261209170100')]),
              row(2,[('a',29,'20261209170000')])]
        result=inspect(rows,TARGET)
        episode=result['episodes'][0]
        self.assertEqual(episode['data_tm_states'],{'invalid':1,'regressed':1})
        self.assertTrue(episode['right_censored'])
        self.assertEqual(episode['next_observed_direction'],'unobserved')
        self.assertEqual(episode['observed_span_seconds'],120)

    def test_duplicate_vehicle_frame_is_not_joined_and_probe_is_excluded(self):
        rows=[row(0,[('a',13,'20261209170000')]),
              row(1,[('a',13,'20261209170100'),('a',13,'20261209170100')]),
              row(2,[('a',13,'20261209170200')]),
              row(3,[('a',13,'20261209170300')],window='smoke')]
        result=inspect(rows,TARGET)
        self.assertEqual(len(result['episodes']),2)
        self.assertEqual(result['by_sect_ord']['13']['a']['total_observed_span_seconds'],0)

    def test_report_integration_and_markdown_show_both_sections(self):
        report=inspect_evening([row(0,[('a',13,'20261209170000')]),
                               row(1,[('a',13,'20261209170100')]),
                               row(2,[('a',14,'20261209170200')])],target=TARGET)
        report.update(source_file='data/test.jsonl.gz',report_file='checks/test-evening.json')
        text=readme_section(report)
        self.assertIn('110900138',text)
        self.assertIn('13 → 14',text)
        self.assertIn('| 29 | 관측 없음',text)
        self.assertNotIn('stop_flag',json.dumps(report))
        self.assertEqual(inspect([],TARGET)['status'],'no_target_observations')

    def test_daily_cli_writes_report_even_after_previous_checked_day(self):
        root=Path.cwd()
        rows=[row(0,[('a',13,'20261209170000')]),row(1,[('a',13,'20261209170100')]),
              row(2,[('a',14,'20261209170200')])]
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            (folder/'data').mkdir()
            (folder/'checks').mkdir()
            (folder/'checks/2026-12-08-evening.json').write_text('{"status":"checked"}')
            source=folder/'data/2026-12-09.jsonl.gz'
            raw=gzip.compress(''.join(json.dumps(r)+'\n' for r in rows).encode())
            source.write_bytes(raw)
            (folder/'config.json').write_text((root/'config.json').read_text())
            (folder/'README.md').write_text('User text\n<!-- evening-observation:start -->\nold\n<!-- evening-observation:end -->\nKeep this\n')
            (folder/'docs').mkdir()
            (folder/'docs/STATUS.md').write_text('Audit preserved\n<!-- bungeobang-status:start -->\npending\n<!-- bungeobang-status:end -->\nMore user text\n')
            subprocess.run([sys.executable,str(root/'check_evening.py'),'--date','2026-12-09'],
                           cwd=folder,check=True,capture_output=True)
            report=json.loads((folder/'checks/2026-12-09-evening.json').read_text())
            self.assertEqual(report['bungeobang']['by_sect_ord']['13']['a']['total_observed_span_seconds'],60)
            self.assertEqual(source.read_bytes(),raw)
            text=(folder/'README.md').read_text()
            self.assertTrue(text.startswith('User text\n'))
            self.assertTrue(text.endswith('\nKeep this\n'))
            self.assertIn('13 → 14',text)
            status=(folder/'docs/STATUS.md').read_text()
            self.assertTrue(status.startswith('Audit preserved\n'))
            self.assertTrue(status.endswith('\nMore user text\n'))
            self.assertIn('| 13 | a | 1 | 60.0',status)
