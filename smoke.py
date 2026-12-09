"""Five-minute manual diagnostic using the unchanged collection/storage engine."""
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
from datetime import timedelta

import collector as c


def smoke_config(config, launched):
    # Reserve the full normal day as well as this diagnostic before any request.
    items = c.targets(config, 'collect')
    plan = c.daily_plan(items, config)
    extra = {}
    for target in items:
        bucket = config['service_buckets'][target.service]
        extra[bucket] = extra.get(bucket, 0) + 5
    for bucket, calls in extra.items():
        quota = config['quota_buckets'][bucket]
        if plan['bucket_calls'][bucket] + calls + quota.get('reserve', 0) > quota['daily_limit']:
            raise ValueError('Normal daily plan plus five-minute diagnostic exceeds quota')
    start = launched.replace(second=0, microsecond=0) + timedelta(minutes=1)
    end = start + timedelta(minutes=5)
    if end.date() != launched.date():
        raise ValueError('Five-minute diagnostic must fit within one KST date')
    cfg = copy.deepcopy(config)
    cfg['windows'] = {'smoke': dict(start_kst=start.strftime('%H:%M'), end_kst=end.strftime('%H:%M'),
        intervals_seconds={t.service: 60 for t in items})}
    return cfg, start, end, extra


def main():
    config = json.loads(Path('config.json').read_text())
    cfg, start, end, extra = smoke_config(config, c.now())
    print(json.dumps(dict(diagnostic='five_minutes', start_kst=c.stamp(start), end_kst=c.stamp(end),
                          additional_planned_calls=extra)), flush=True)
    result = c.collect(cfg, 'collect', 'samples', window_id='smoke')
    path = Path('samples') / (start.date().isoformat() + '.jsonl.gz')
    rows = [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
    run_prefix = os.environ.get('GITHUB_RUN_ID', 'local') + '-'
    selected = [r for r in rows if r.get('window_id') == 'smoke' and r.get('run_id', '').startswith(run_prefix)]
    responses = [r for r in selected if r['record_type'] == 'response']
    ends = [r for r in selected if r['record_type'] == 'run_end']
    hashes_ok = all(r.get('body') is not None and hashlib.sha256(c.raw_body(r)).hexdigest() == r['body_sha256'] for r in responses)
    print(json.dumps(dict(file=str(path), file_bytes=path.stat().st_size,
        file_records=len(rows), diagnostic_records=len(selected), response_records=len(responses),
        body_hashes_ok=hashes_ok, run_end=ends[-1] if ends else None), ensure_ascii=False), flush=True)
    expected = sum(extra.values())
    if (result or len(responses) != expected or not hashes_ok or not ends
            or any(c.response_health(r) != 'ok' for r in responses)):
        raise SystemExit('Five-minute verification failed; raw records are retained')


if __name__ == '__main__':
    main()
