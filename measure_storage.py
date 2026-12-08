"""Measure the real legacy sample using the exact current Writer encoding."""
import base64
import gzip
import json
from pathlib import Path
from collector import body_fields, raw_body, daily_plan, targets


def main():
    samples = Path('samples/2026-12.jsonl')
    rows = [json.loads(line) for line in samples.read_text().splitlines()]
    result = dict(source_file=str(samples), source_run='48001043428', compression_level=6,
                  gzip_member_per_record=True, sample={})
    config=json.loads(Path('config.json').read_text())
    plan=daily_plan(targets(config,'collect'),config)
    totals = dict(raw_bytes=0, jsonl_string_bytes=0, gzip_bytes=0)
    for row in rows:
        if not row['run_id'].startswith(result['source_run']) or row.get('api_kind') not in ('nowon03_arrival', 'nowon03_position'):
            continue
        raw = base64.b64decode(row.pop('body_base64'))
        row.update(body_fields(raw), schema_version=3)
        for window_id in config['windows']:
            row['window_id']=window_id
            line = (json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
            compressed = gzip.compress(line, compresslevel=6, mtime=0)
            assert raw_body(json.loads(gzip.decompress(compressed))) == raw
            sizes = dict(raw_bytes=len(raw), jsonl_string_bytes=len(line), gzip_bytes=len(compressed))
            result['sample'][window_id+':'+row['api_kind']] = sizes
            calls=plan['window_calls'][window_id][row['api_kind']]
            for key,value in sizes.items():
                totals[key]+=value*calls
    result['estimated_day_420_pairs']=totals
    result['estimated_31_days']={k:v*31 for k,v in totals.items()}
    result['limitation'] = 'One real response pair extrapolated, not a measured day. Excludes run events, future services and Git history overhead.'
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
