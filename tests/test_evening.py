import copy
from pathlib import Path
import tempfile
import unittest
from collector import body_fields
from check_evening import inspect, readme_section, update_readme, START, END


def row(minute,data_tm,section='10',vehicle='123',error=None):
    raw=f'<ServiceResult><msgHeader><headerCd>0</headerCd></msgHeader><msgBody><itemList><vehId>{vehicle}</vehId><sectionId>{section}</sectionId><sectOrd>2</sectOrd><dataTm>{data_tm}</dataTm><stopFlag>1</stopFlag></itemList></msgBody></ServiceResult>'.encode()
    return dict(record_type='response',api_kind='nowon03_position',window_id='evening',
        collected_at_kst=f'2026-12-08T17:{minute:02}:00+09:00',http_status=200,error=error,**body_fields(raw))


class EveningTests(unittest.TestCase):
    def test_repeated_regressed_and_updated_source_times_are_distinct(self):
        rows=[row(0,'20261208165950'),row(1,'20261208165950'),row(2,'20261208170155'),row(3,'20261208170150')]
        before=copy.deepcopy(rows)
        result=inspect(rows)
        self.assertEqual(rows,before)
        self.assertEqual(result['timestamp_summary']['states'],dict(unchanged=1,advanced=1,regressed=1))
        self.assertEqual(result['timestamp_summary']['minimum_positive_seconds'],125)
        self.assertEqual(len(result['same_section_pairs']),3)
        self.assertNotIn('stop_flag',str(result))

    def test_failures_missing_vehicles_and_large_gaps_break_sequence(self):
        self.assertEqual(inspect([row(0,'20261208170000'),row(1,'20261208170100',error='http_error'),row(2,'20261208170200')])['timestamp_pairs'],[])
        self.assertEqual(inspect([row(0,'20261208170000'),row(1,'20261208170100',vehicle='456'),row(2,'20261208170200')])['timestamp_pairs'],[])
        self.assertEqual(inspect([row(0,'20261208170000'),row(3,'20261208170300')])['timestamp_pairs'],[])

    def test_section_change_does_not_count_as_same_section(self):
        result=inspect([row(0,'20261208170000'),row(1,'20261208170100',section='11')])
        self.assertEqual(len(result['timestamp_pairs']),1)
        self.assertEqual(result['same_section_pairs'],[])

    def test_invalid_time_and_readme_region_preserve_existing_text(self):
        result=inspect([row(0,'invalid'),row(1,'20261208170100')])
        self.assertEqual(result['timestamp_summary']['states'],{'invalid':1})
        result.update(source_file='data/test.jsonl.gz',report_file='checks/test-evening.json')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'README.md'
            path.write_text('User content\n'+START+'\nold\n'+END+'\nKeep this\n')
            update_readme(path,readme_section(result))
            saved=path.read_text()
            self.assertTrue(saved.startswith('User content\n'))
            self.assertTrue(saved.endswith('\nKeep this\n'))
            self.assertIn('실제 원천 갱신 주기는',saved)
