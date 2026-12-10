import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from record_window_status import record_status


class WindowStatusTest(unittest.TestCase):
    def test_only_current_run_counted_and_append_is_idempotent(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            (root / 'data').mkdir()
            (root / 'docs').mkdir()
            (root / 'docs/STATUS.md').write_text('Existing evidence\n')
            rows = [dict(run_id=rid, window_id=win, record_type='response', api_kind='nowon03_position')
                    for rid, win in [('7-uuid', 'evening'), ('77-uuid', 'evening'), ('7-uuid', 'morning')]]
            rows += [dict(run_id='7-uuid', window_id='evening', record_type='collection_start', actual_start_kst='2026-12-11T17:00:00+09:00')]
            path = root / 'data/2026-12-11.jsonl.gz'
            path.write_bytes(b''.join(gzip.compress((json.dumps(r)+'\n').encode()) for r in rows))
            before = path.read_bytes()
            event = {'inputs': {'dispatcher_call_kst':'2026-12-11T16:40:00+09:00', 'scheduler_slot':'first'}}
            report = record_status(root,'7','2026-12-11','evening',event)
            self.assertEqual(report['response_counts'], {'nowon03_position':1})
            self.assertEqual(report['collection_start_kst'], '2026-12-11T17:00:00+09:00')
            record_status(root,'7','2026-12-11','evening',event)
            self.assertEqual((root/'docs/STATUS.md').read_text().count('<!-- window-run:7 -->'),1)
            self.assertEqual(path.read_bytes(), before)
