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
from check_bungeobang import inspect as inspect_bungeobang

START = '<!-- evening-observation:start -->'
END = '<!-- evening-observation:end -->'


def source_time(text):
    try:
        return datetime.strptime(text, '%Y%m%d%H%M%S').replace(tzinfo=KST)
    except (ValueError, TypeError):
        return None


def inspect(rows, interval=60, target=None):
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
    report = dict(schema_version=2, window_id='evening',
        status='checked' if timestamp_pairs else 'insufficient_data',
        scope='All Nowon03 sections, with a separate user-specified Bungeobang section report when configured.',
        polling_interval_seconds=interval, position_responses=responses, failed_responses=failures,
        invalid_source_timestamps=invalid_times, observation_gaps=gaps,
        timestamp_summary=summary, timestamp_pairs=timestamp_pairs, same_section_pairs=same_section_pairs,
        interpretation='These are observed dataTm increments under sampled polling, not an identified source refresh period. Same section is not proof of stopping; stopFlag is not used.')
    if target:
        report['bungeobang'] = inspect_bungeobang(observations, target, interval)
    return report


def table_row(values):
    safe = [str(v).replace('|','\\|').replace('<','&lt;').replace('>','&gt;').replace('\n',' ') for v in values]
    return '| '+' | '.join(safe)+' |'


def readme_section(report):
    stats = report['timestamp_summary']
    lines = [START, '### 최근 저녁 수집의 연속 관측 확인', '',
        f"- 원본: `{report['source_file']}` / 상세: `{report['report_file']}`",
        f"- 상태: `{report['status']}`. 위치 응답 {report['position_responses']}개, 실패 {report['failed_responses']}개.",
        '- 전체 노선의 dataTm 통계와 아래 지정 구간 집계를 구분합니다.',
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
        lines.append(table_row(values))
    if not report['same_section_pairs']:
        lines += ['', '이 표본에서 같은 구간 연속 관측을 확인하지 못했습니다. 실제 차량이 머물지 않았다는 뜻은 아닙니다.']
    target = report.get('bungeobang')
    if target:
        lines += ['', '### 붕어방 구간별·차량별 관측 시간', '',
            f"사용자 지정: stId `{target['station_id']}`, 위치 sectOrd `{' / '.join(target['sect_ords'])}`. 저장된 도착 응답에서도 붕어방 stId와 staOrd 13·29를 확인했습니다. 위치 구간 관측을 정류장 내 정차로 확정하지 않습니다.",
            '관측 시간은 같은 구간의 마지막 관측−첫 관측입니다. 실제 정차 시간으로 확정하지 않습니다. 1회 표본은 0초이며 체류 증거로 세지 않습니다.',
            'dataTm 갱신은 증가·동일·역행·판독 불가로 구분합니다. 공백 뒤 재등장은 연속 이동으로 단정하지 않습니다. 순번 증감은 지리적 방향이 아니며 회차가 섞일 수 있습니다.', '',
            '| sectOrd | 차량 ID | 사례 수 / 2회 이상 표본 | 관측 시간 합계(초) | 최대(초) | dataTm 증가 사례 | 입장 / 퇴장 미관측 사례 |',
            '| --- | --- | --- | ---: | ---: | ---: | --- |']
        for order, vehicles in target['by_sect_ord'].items():
            for vehicle, stats in vehicles.items():
                lines.append(table_row([order, vehicle,
                    f"{stats['episode_count']} / {stats['multi_sample_episode_count']}",
                    stats['total_observed_span_seconds'], stats['maximum_observed_span_seconds'],
                    stats['episodes_with_data_tm_advance'],
                    f"{stats['left_censored_count']} / {stats['right_censored_count']}"]))
            if not vehicles:
                lines.append(table_row([order, '관측 없음', '0 / 0', 0, 0, 0, '해당 없음']))
        lines += ['', '| sectOrd | 차량 ID | 첫 관측 → 마지막 관측(KST) | 관측 시간(초) | dataTm 상태 횟수 | 이후 관측 순서 | 첫 진행 연속 관측 |',
            '| --- | --- | --- | ---: | --- | --- | --- |']
        for episode in target['episodes']:
            lines.append(table_row([episode['sect_ord'],episode['veh_id'],
                f"{episode['first_observed_at_kst']} → {episode['last_observed_at_kst']}",
                episode['observed_span_seconds'], json.dumps(episode['data_tm_states'],ensure_ascii=False),
                ' → '.join(episode['observed_order_sequence']),
                '예' if episode['direction_is_contiguous'] else '아니오 / 이후 관측 없음']))
        if not target['episodes']:
            lines += ['', '이번 저녁 파일에는 지정 구간 관측이 없습니다. 실제 차량 체류가 없었다는 뜻은 아닙니다.']
    return '\n'.join(lines + [END])


def update_readme(path, section, start_marker=START, end_marker=END):
    text=path.read_text()
    if start_marker in text and end_marker in text:
        start,end=text.index(start_marker),text.index(end_marker)+len(end_marker)
        text=text[:start]+section+text[end:]
    else:
        text=text.rstrip()+'\n\n'+section+'\n'
    path.write_text(text)


def update_status(path, report):
    target = report.get('bungeobang')
    if not target or not path.exists():
        return
    start, end = '<!-- bungeobang-status:start -->', '<!-- bungeobang-status:end -->'
    lines = [start, '**확인된 저녁 관측 결과:**', '',
        f"원본: [{report['source_file']}](../{report['source_file']}), 상세 사례·이후 진행: [{report['report_file']}](../{report['report_file']}).",
        f"위치 응답 {report['position_responses']}건, 실패 {report['failed_responses']}건. 붕어방 구간 관측 사례 {len(target['episodes'])}개.", '',
        '| sectOrd | 차량 ID | 사례 수 | 관측 시간 합계(초) | 최대(초) | dataTm 증가 사례 |',
        '| --- | --- | ---: | ---: | ---: | ---: |']
    for order, vehicles in target['by_sect_ord'].items():
        for vehicle, stats in vehicles.items():
            lines.append(table_row([order, vehicle, stats['episode_count'],
                stats['total_observed_span_seconds'],stats['maximum_observed_span_seconds'],stats['episodes_with_data_tm_advance']]))
        if not vehicles:
            lines.append(table_row([order,'관측 없음',0,0,0,0]))
    lines += ['', '**추정 / 해석 범위:** 시간은 같은 구간의 마지막−첫 표본 시각이다. 실제 정차 시간과 다르며 공백을 이어 붙이지 않는다.',
        '**미확인:** 표본 사이의 실제 이동·정차와 지리적 진행 방향. 각 사례의 관측된 이후 순번·연속성·dataTm 값은 위 상세 JSON과 README에 기록한다.', end]
    update_readme(path, '\n'.join(lines), start, end)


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
    report=inspect(rows, config['windows']['evening']['intervals_seconds']['bus_position'], config.get('bungeobang_observation'))
    folder.mkdir(exist_ok=True)
    destination=folder / f'{args.date}-evening.json'
    report.update(source_file=str(source), report_file=str(destination))
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    update_readme(Path('README.md'), readme_section(report))
    update_status(Path('docs/STATUS.md'), report)
    print('Evening evidence, README and STATUS updated: '+str(destination))


if __name__ == '__main__':
    main()
