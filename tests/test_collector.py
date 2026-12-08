import base64
import copy
from datetime import datetime, timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import collector as c


def configuration():
    config = json.loads(Path('config.json').read_text())
    config.update(route_id='123456789', station_ars_ids=['01234', '56789'],
                  targets_verified=True, quotas_verified=True)
    for bucket in config['quota_buckets'].values():
        bucket['daily_limit'] = 1000
    return config


class Clock:
    def __init__(self, hour, minute=0):
        self.value = datetime(2026, 12, 8, hour, minute, tzinfo=c.KST)

    def __call__(self):
        return self.value

    def sleep(self, seconds):
        self.value += timedelta(seconds=seconds)


class CollectorTests(unittest.TestCase):
    def setUp(self):
        c.STOP = False
        self.config = configuration()

    def test_quota_counts_and_fallback(self):
        items = c.targets(self.config, 'collect')
        periods, counts = c.plan_intervals(items, self.config)
        self.assertEqual(counts, dict(bus_arrival=360, bus_position=360, bus_station=720, subway=360))
        self.assertEqual(set(periods.values()), {30})
        self.config['quota_buckets']['bus_station']['daily_limit'] = 500
        periods, counts = c.plan_intervals(items, self.config)
        self.assertEqual(counts['bus_station'], 360)
        self.assertEqual(periods['station_01234'], 60)
        self.assertEqual(periods['cheonggu_arrival'], 30)

    def test_shared_quota_cannot_silently_overrun(self):
        self.config['service_buckets'].update(bus_arrival='bus', bus_position='bus', bus_station='bus')
        self.config['quota_buckets'] = {'bus': {'daily_limit': 1000, 'reserve': 20}, 'subway': {'daily_limit': 1000}}
        with self.assertRaises(ValueError):
            c.plan_intervals(c.targets(self.config, 'collect'), self.config)

    def test_encoding_and_key_reflection(self):
        target = c.targets(self.config, 'collect')[0]
        self.assertIn('serviceKey=abc%2B%2F%3D', c.build_url(target, 'abc+/='))
        self.assertTrue(c.secret_in_body(b'https://host/?key=abc%2B%2F%3D', ['abc+/=']))
        self.assertFalse(c.secret_in_body(b'<body>normal response</body>', ['abc+/=']))

    def test_fetch_preserves_arbitrary_bytes_and_http_error(self):
        raw = b'\xff\x00<xml>\r\n  untouched & invalid</xml>'

        def curl(args, **kwargs):
            self.assertNotIn('fake-key', str(args))
            Path(args[args.index('--output') + 1]).write_bytes(raw)
            from subprocess import CompletedProcess
            return CompletedProcess(args, 0, '503\napplication/xml')

        with patch('collector.subprocess.run', curl):
            row = c.fetch(c.targets(self.config, 'collect')[0], 'fake-key', 'run')
        self.assertEqual(base64.b64decode(row['body_base64']), raw)
        self.assertEqual(row['http_status'], 503)
        self.assertEqual(row['error'], 'http_error')

    def test_skip_missed_intervals(self):
        anchor = Clock(9)()
        self.assertEqual(c.next_slot(anchor, anchor + timedelta(seconds=75), 30), anchor + timedelta(seconds=90))

    def test_auth_check_uses_approved_endpoints_without_guessing_route(self):
        items = c.targets({}, 'auth')
        self.assertCountEqual([t.service for t in items], ['bus_arrival', 'bus_position'])
        self.assertTrue(all(t.params == {} for t in items))

    def test_bus_discovery_does_not_need_subway_key(self):
        seen = []
        def request(target, key, run_id, timeout):
            seen.append(target.service)
            return dict(record_type='response', collected_at_kst=c.stamp(c.now()),
                        body_base64='', error=None)
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {
            'DATA_GO_KR_SERVICE_KEY': 'fake-bus-secret', 'SEOUL_SUBWAY_API_KEY': ''
        }), patch('collector.os.fsync'):
            cfg = copy.deepcopy(self.config)
            cfg['route_id'] = None
            self.assertEqual(c.collect(cfg, 'discover', directory, request=request, bus_only=True), 0)
            self.assertCountEqual(seen, ['bus_route', 'bus_station'])
            with self.assertRaises(ValueError):
                c.collect(cfg, 'collect', directory, bus_only=True)

    def run_simulation(self, clock, fail=False, reflected=False):
        timestamps = []

        def request(target, key, run_id, timeout):
            timestamps.append(clock())
            raw = key.encode() if reflected else b'{"api_error":"intentionally not parsed"}'
            return dict(record_type='response', collected_at_kst=c.stamp(clock()),
                        api_kind=target.name, http_status=500 if fail else 200,
                        body_base64=base64.b64encode(raw).decode(),
                        error='http_error' if fail else None)

        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {
            'DATA_GO_KR_SERVICE_KEY': 'fake-bus-secret', 'SEOUL_SUBWAY_API_KEY': 'fake-subway-secret'
        }), patch('collector.os.fsync'), patch('collector.now', clock):
            result = c.collect(self.config, 'collect', directory, clock, clock.sleep, request)
            rows = [json.loads(line) for file in Path(directory).glob('*.jsonl') for line in file.read_text().splitlines()]
        return result, rows, timestamps

    def test_early_start_waits_and_full_window_stops(self):
        result, rows, calls = self.run_simulation(Clock(8, 20))
        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 1800)
        self.assertEqual(min(calls), Clock(9)())
        self.assertLess(max(calls), Clock(12)())
        self.assertEqual(rows[-1]['reason'], 'completed')
        # HTTP 200 with API-level error remains opaque, as required.
        self.assertEqual(rows[-1]['transport_errors'], 0)

    def test_late_start_is_immediate_and_after_noon_is_empty(self):
        result, rows, calls = self.run_simulation(Clock(11, 59))
        self.assertEqual(len(calls), 10)
        self.assertEqual(min(calls), Clock(11, 59)())
        self.assertEqual(rows[1]['start_delay_seconds'], 10740)
        _, rows, calls = self.run_simulation(Clock(12, 1))
        self.assertFalse(calls)
        self.assertEqual(rows[-1]['reason'], 'started_after_window')

    def test_ten_failures_terminate_with_records(self):
        result, rows, calls = self.run_simulation(Clock(9), fail=True)
        self.assertEqual(result, 1)
        self.assertEqual(len(calls), 10)
        self.assertEqual(rows[-1]['reason'], 'ten_consecutive_failures')

    def test_reflected_keys_are_never_stored(self):
        result, rows, calls = self.run_simulation(Clock(9), reflected=True)
        self.assertEqual(result, 1)
        self.assertNotIn('fake-bus-secret', json.dumps(rows))
        self.assertTrue(all(r['body_base64'] is None for r in rows if r['record_type'] == 'response'))

    def test_monthly_append_and_invalid_ids(self):
        with tempfile.TemporaryDirectory() as directory, patch('collector.os.fsync'):
            writer = c.Writer(directory, 'test')
            for stamp in ('2026-12-31T23:59:59+09:00', '2027-01-01T00:00:00+09:00', '2027-01-02T00:00:00+09:00'):
                writer.write(dict(collected_at_kst=stamp, body_base64=''))
            self.assertEqual(len((Path(directory) / '2027-01.jsonl').read_text().splitlines()), 2)
        self.config['station_ars_ids'] = ['1234', '56789']
        with self.assertRaises(ValueError):
            c.targets(self.config, 'probe')


if __name__ == '__main__':
    unittest.main()
