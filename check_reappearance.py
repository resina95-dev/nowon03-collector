"""One-time evidence check requested by owner; never modifies raw observations."""
import argparse
from datetime import datetime, timedelta
import gzip
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET

from collector import KST, raw_body, response_health


def read_rows(path):
    with gzip.open(path, 'rt', encoding='utf-8') as source:
        for line in source:
            yield json.loads(line)


def inspect(rows):
    pending, previous_position, matched_ids = {}, {}, set()
    all_terminal_ids, matches = set(), []
    counts = dict(arrival=0, position=0, skipped=0)
    # Requests in one slot may finish in a different order. Preserve their source timestamps.
    observations = sorted((r for r in rows if r.get('record_type') == 'response'),
                          key=lambda r: (r['collected_at_kst'], r.get('api_kind', '')))
    for row in observations:
        kind = row.get('api_kind')
        if kind not in ('nowon03_arrival', 'nowon03_position'):
            continue
        if response_health(row) != 'ok':
            counts['skipped'] += 1
            continue
        root = ET.fromstring(raw_body(row))
        observed = datetime.fromisoformat(row['collected_at_kst'])
        if kind == 'nowon03_arrival':
            counts['arrival'] += 1
            for item in root.findall('./msgBody/itemList'):
                if item.findtext('staOrd') != '42' or item.findtext('arsId') != '11283':
                    continue
                for suffix in ('1', '2'):
                    vehicle = item.findtext('vehId' + suffix)
                    if not vehicle or vehicle.strip() in ('', '0'):
                        continue
                    value = item.findtext('traTime' + suffix, '')
                    seconds = int(value) if value.isdigit() else None
                    pending[vehicle] = dict(observed_at_kst=observed.isoformat(),
                        api_provided_at=item.findtext('mkTm'),
                        predicted_travel_seconds=seconds,
                        predicted_arrival_at_kst=(observed + timedelta(seconds=seconds)).isoformat() if seconds is not None else None,
                        arrival_message=item.findtext('arrmsg' + suffix),
                        source_body_sha256=row.get('body_sha256'))
                    all_terminal_ids.add(vehicle)
        else:
            counts['position'] += 1
            for item in root.findall('./msgBody/itemList'):
                vehicle, section = item.findtext('vehId'), item.findtext('sectOrd')
                if not vehicle or vehicle == '0':
                    continue
                previous = previous_position.get(vehicle)
                candidate = pending.get(vehicle)
                is_first_in_origin = section in ('1', '2') and (previous is None or previous['section'] not in ('1', '2'))
                if is_first_in_origin and candidate and observed > datetime.fromisoformat(candidate['observed_at_kst']):
                    predicted = candidate['predicted_arrival_at_kst']
                    matches.append(dict(veh_id=vehicle, terminal_observation=candidate,
                        first_origin_observed_at_kst=observed.isoformat(), sect_ord=int(section),
                        position_api_data_tm=item.findtext('dataTm'), stop_flag=item.findtext('stopFlag'),
                        previous_position=previous,
                        seconds_since_terminal_observation=(observed-datetime.fromisoformat(candidate['observed_at_kst'])).total_seconds(),
                        seconds_since_predicted_arrival=(observed-datetime.fromisoformat(predicted)).total_seconds() if predicted else None,
                        source_body_sha256=row.get('body_sha256')))
                    matched_ids.add(vehicle)
                    del pending[vehicle]
                previous_position[vehicle] = dict(section=section, observed_at_kst=observed.isoformat())
    return dict(schema_version=1, status='checked' if counts['arrival'] and counts['position'] else 'insufficient_data',
                response_counts=counts, terminal_vehicle_ids=sorted(all_terminal_ids),
                matched_vehicle_ids=sorted(matched_ids), unmatched_vehicle_ids=sorted(all_terminal_ids-matched_ids),
                matches=matches,
                interpretation='Observation matches only. Forecast arrival is not actual arrival; gaps and API latency remain. These differences are not measured waiting times. No match does not prove absence.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--first-only', action='store_true')
    parser.add_argument('--window-id', default='morning')
    parser.add_argument('--date', default=datetime.now(KST).date().isoformat())
    args = parser.parse_args()
    source = Path('data') / f'{args.date}.jsonl.gz'
    if not source.exists():
        print('No daily collection file yet.')
        return
    rows = [row for row in read_rows(source) if row.get('window_id', 'morning') == args.window_id]
    summaries = [r['api_response_counts'] for r in rows if r.get('record_type') == 'run_end']
    message = 'API response counts: ' + json.dumps(summaries, ensure_ascii=False)
    print(message)
    summary_path = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary_path:
        with open(summary_path, 'a') as output:
            output.write(message + '\n\n')
    folder = Path('checks')
    if args.first_only and folder.exists():
        if any((r := json.loads(p.read_text())).get('status') == 'checked' and r.get('window_id', 'morning') == args.window_id for p in folder.glob('*.json')):
            print('First collection evidence check is already saved.')
            return
    report = inspect(rows)
    report['source_file'] = str(source)
    report['window_id'] = args.window_id
    folder.mkdir(exist_ok=True)
    destination = folder / f'{args.date}-{args.window_id}.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(f'Evidence check saved: {destination}; matches={len(report["matches"])}')


if __name__ == '__main__':
    main()
