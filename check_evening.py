"""Observe same-section sequences and source timestamp changes, never infer stops."""
import argparse
from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import statistics
import xml.etree.ElementTree as ET

from check_reappearance import read_rows
from collector import KST, raw_body, response_health

START = '<!-- evening-observation:start -->'
END = '<!-- evening-observation:end -->'


def source_time(text):
    try:
        return datetime.strptime(text, '%Y%m%d%H%M%S').replace(tzinfo=KST)
    except (ValueError, TypeError):
        return None


def inspect(rows, interval=60):
    previous, timestamp_pairs, same_section_pairs = {}, [], []
    responses, failures, invalid_times, gaps = 0, 0, 0, 0
    observations = sorted((row for row in rows if row.get('record_type') == 'response'
        and row.get('window_id') == 'evening' and row.get('api_kind') == 'nowon03_position'),
        key=lambda row: row['collected_at_kst'])
    for row in observations:
        responses += 1
        if response_health(row) != 'ok':
            failures += 1
            previous = {}  # A failed request breaks consecutive observation evidence.
            continue
        seen = {}
        for item in ET.fromstring(raw_body(row)).findall('./msgBody/itemList'):
            vehicle = item.findtext('vehId', '').strip()
            if not vehicle or vehicle == '0':
                continue
            current = dict(veh_id=vehicle, observed_at_kst=row['collected_at_kst'],
                data_tm=item.findtext('dataTm'), section_id=item.findtext('sectionId'),
                sect_ord=item.findtext('sectOrd'), gps_x=item.findtext('gpsX'), gps_y=item.findtext('gpsY'),
                source_body_sha256=row.get('body_sha256'))
            parsed = source_time(current['data_tm'])
            if parsed is None:
                invalid_times += 1
            before = previous.get(vehicle)
            if before:
                elapsed = (datetime.fromisoformat(current['observed_at_kst']) - datetime.fromisoformat(before['observed_at_kst'])).total_seconds()
                if 0 < elapsed <= interval * 1.5:
                    old_time = source_time(before['data_tm'])
                    delta = (parsed-old_time).total_seconds() if parsed is not None and old_time is not None else None
                    pair = dict(veh_id=vehicle, previous=before, current=current,
                                observation_gap_seconds=elapsed, data_tm_delta_seconds=delta,
                                data_tm_state='invalid' if delta is None else ('advanced' if delta > 0 else ('unchanged' if delta == 0 else 'regressed')))
                    timestamp_pairs.append(pair)
                    if (current['section_id'] not in (None, '', '0') and current['section_id'] == before['section_id']
                            and current['sect_ord'] == before['sect_ord']):
                        same_section_pairs.append(pair)
                else:
                    gaps += 1
            seen[vehicle] = current
        previous = seen  # Vehicle disappearance also breaks the consecutive sequence.
    positive = [p['data_tm_delta_seconds'] for p in timestamp_pairs if p['data_tm_state'] == 'advanced']
    states = Counter(p['data_tm_state'] for p in timestamp_pairs)
    histogram = Counter(positive)
    summary = dict(pairs=len(timestamp_pairs), states=dict(states), positive_delta_count=len(positive),
        minimum_positive_seconds=min(positive) if positive else None,
        median_positive_seconds=statistics.median(positive) if positive else None,
        positive_delta_histogram={str(k):v for k,v in sorted(histogram.items())})
    return dict(schema_version=1, window_id='evening',
        status='checked' if timestamp_pairs else 'insufficient_data',
        scope='All Nowon03 sections; the Bungeobang location has not been mapped to an API section.',
        polling_interval_seconds=interval, position_responses=responses, failed_responses=failures,
        invalid_source_timestamps=invalid_times, observation_gaps=gaps,
        timestamp_summary=summary, timestamp_pairs=timestamp_pairs, same_section_pairs=same_section_pairs,
        interpretation='These are observed dataTm increments under sampled polling, not an identified source refresh period. Same section is not proof of stopping; stopFlag is not used.')


def readme_section(report):
    stats = report['timestamp_summary']
    lines = [START, '### 첫 저녁 수집의 연속 관측 확인', '',
        f"- 원본: `{report['source_file']}` / 상세: `{report['report_file']}`",
        f"- 상태: `{report['status']}`. 위치 응답 {report['position_responses']}개, 실패 {report['failed_responses']}개.",
        '- 범위: 노원03 전체 구간. 붕어방의 API 구간은 아직 특정하지 못했습니다.',
        f"- 같은 차량의 인접 표본 {stats['pairs']}쌍 중 같은 구간 연속 관측은 {len(report['same_section_pairs'])}쌍입니다.",
        f"- dataTm 상태 건수: `{json.dumps(stats['states'], ensure_ascii=False)}`.",
        f"- 양의 dataTm 간격 최솟값: {stats['minimum_positive_seconds']}초, 중앙값: {stats['median_positive_seconds']}초.",
        '- 위 숫자는 60초 표본에서 보이는 원천 시각 증가 간격입니다. 중간 갱신을 놓칠 수 있으므로 실제 원천 갱신 주기는 이 값만으로 식별할 수 없습니다.',
        '- 같은 구간에서 좌표가 변할 수도 있습니다. 정차·체류를 판정하지 않으며 stopFlag를 판정에 사용하지 않았습니다.', '',
        '| 차량 ID | 구간 ID / 순번 | 앞 관측(KST) | 뒤 관측(KST) | 앞 dataTm | 뒤 dataTm | 차이(초) |',
        '| --- | --- | --- | --- | --- | --- | ---: |']
    for pair in report['same_section_pairs'][:5]:
        a,b=pair['previous'],pair['current']
        values=[pair['veh_id'], f"{b['section_id']} / {b['sect_ord']}", a['observed_at_kst'], b['observed_at_kst'], a['data_tm'], b['data_tm'],pair['data_tm_delta_seconds']]
        # Treat server-originated values as plain text in Markdown.
        safe=[str(v).replace('|','\\|').replace('<','&lt;').replace('>','&gt;').replace('\n',' ') for v in values]
        lines.append('| '+' | '.join(safe)+' |')
    if not report['same_section_pairs']:
        lines += ['', '이 표본에서 같은 구간 연속 관측을 확인하지 못했습니다. 실제 차량이 머물지 않았다는 뜻은 아닙니다.']
    return '\n'.join(lines + [END])


def update_readme(path, section):
    text=path.read_text()
    if START in text and END in text:
        start,end=text.index(START),text.index(END)+len(END)
        text=text[:start]+section+text[end:]
    else:
        text=text.rstrip()+'\n\n'+section+'\n'
    path.write_text(text)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--first-only', action='store_true')
    parser.add_argument('--date', default=datetime.now(KST).date().isoformat())
    args=parser.parse_args()
    source=Path('data') / f'{args.date}.jsonl.gz'
    if not source.exists():
        print('No daily file yet.'); return
    rows=[r for r in read_rows(source) if r.get('window_id') == 'evening']
    counts=[r['api_response_counts'] for r in rows if r.get('record_type') == 'run_end']
    message='Evening API response counts: '+json.dumps(counts)
    print(message)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as output:
            output.write(message+'\n\n')
    folder=Path('checks')
    if args.first_only and any(json.loads(p.read_text()).get('status') == 'checked' for p in folder.glob('*-evening.json')):
        print('First usable evening evidence is already saved.'); return
    config=json.loads(Path('config.json').read_text())
    report=inspect(rows, config['windows']['evening']['intervals_seconds']['bus_position'])
    folder.mkdir(exist_ok=True)
    destination=folder / f'{args.date}-evening.json'
    report.update(source_file=str(source), report_file=str(destination))
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    update_readme(Path('README.md'), readme_section(report))
    print('Evening evidence and README updated: '+str(destination))


if __name__ == '__main__':
    main()
