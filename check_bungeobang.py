"""Sampled occupancy episodes; no stopFlag or physical-stop inference."""
from collections import Counter, defaultdict
from datetime import datetime
import xml.etree.ElementTree as ET

from collector import KST, raw_body, response_health


def source_time(value):
    try:
        return datetime.strptime(value, '%Y%m%d%H%M%S').replace(tzinfo=KST)
    except (ValueError, TypeError):
        return None


def adjacent(a, b, interval):
    gap = (datetime.fromisoformat(b['observed_at_kst']) -
           datetime.fromisoformat(a['observed_at_kst'])).total_seconds()
    return (b['frame_index'] == a['frame_index'] + 1 and a['run_id'] == b['run_id']
            and 0 < gap <= interval * 1.5)


def inspect(rows, target, interval=60):
    orders = {str(x) for x in target['sect_ords']}
    timelines = defaultdict(list)
    frames = sorted((r for r in rows if r.get('record_type') == 'response'
        and r.get('window_id') == 'evening' and r.get('api_kind') == 'nowon03_position'),
        key=lambda r: r['collected_at_kst'])
    for index, row in enumerate(frames):
        if response_health(row) != 'ok':
            continue  # The skipped frame index breaks continuity for all vehicles.
        try:
            items = ET.fromstring(raw_body(row)).findall('./msgBody/itemList')
        except ET.ParseError:
            continue
        seen, duplicates = {}, set()
        for item in items:
            vehicle = item.findtext('vehId', '').strip()
            order = item.findtext('sectOrd', '').strip()
            if not vehicle or vehicle == '0' or not order.isdigit() or int(order) <= 0:
                continue
            if vehicle in seen:
                duplicates.add(vehicle)
            seen[vehicle] = dict(veh_id=vehicle, sect_ord=order,
                section_id=item.findtext('sectionId'), data_tm=item.findtext('dataTm'),
                observed_at_kst=row['collected_at_kst'], frame_index=index,
                run_id=row.get('run_id'), source_body_sha256=row.get('body_sha256'))
        for vehicle, point in seen.items():
            if vehicle not in duplicates:
                timelines[vehicle].append(point)

    episodes = []
    for vehicle, timeline in sorted(timelines.items()):
        active, previous = None, None
        for index, point in enumerate(timeline):
            connected = previous is not None and adjacent(previous, point, interval)
            # A conflicting section ID prevents joining even if sectOrd repeats.
            same_section = previous is not None and (previous['sect_ord'] == point['sect_ord']
                and previous['section_id'] == point['section_id'])
            if active and not (connected and same_section):
                active['end_reason'] = 'section_changed' if connected else 'observation_interrupted'
                active['exit_observation'] = point if connected and previous['sect_ord'] != point['sect_ord'] else None
                episodes.append(active)
                active = None
            if point['sect_ord'] in orders:
                if active is None:
                    active = dict(veh_id=vehicle, sect_ord=point['sect_ord'], observations=[],
                        previous_observation=previous if connected else None,
                        entry_observed=bool(connected and previous['sect_ord'] != point['sect_ord']))
                active['observations'].append(point)
                active['_last_index'] = index
            previous = point
        if active:
            active.update(end_reason='no_later_vehicle_observation', exit_observation=None)
            episodes.append(active)

    grouped = {order: {} for order in sorted(orders, key=int)}
    for episode in episodes:
        points = episode['observations']
        first, last = points[0], points[-1]
        episode.update(first_observed_at_kst=first['observed_at_kst'],
            last_observed_at_kst=last['observed_at_kst'], sample_count=len(points),
            observed_span_seconds=(datetime.fromisoformat(last['observed_at_kst']) -
                                   datetime.fromisoformat(first['observed_at_kst'])).total_seconds(),
            left_censored=not episode['entry_observed'], right_censored=episode['exit_observation'] is None)
        changes = []
        for a, b in zip(points, points[1:]):
            ta, tb = source_time(a['data_tm']), source_time(b['data_tm'])
            delta = (tb-ta).total_seconds() if ta is not None and tb is not None else None
            changes.append(dict(previous_data_tm=a['data_tm'], current_data_tm=b['data_tm'],
                delta_seconds=delta, state='invalid' if delta is None else
                ('advanced' if delta > 0 else ('unchanged' if delta == 0 else 'regressed'))))
        states = Counter(x['state'] for x in changes)
        episode.update(data_tm_changes=changes, data_tm_states=dict(states),
                       data_tm_advanced_observed=states['advanced'] > 0)

        # Keep the next three distinct observed orders. Missing frames, vehicles,
        # run boundaries and long gaps are explicit, never silently bridged.
        path, before, interrupted = [], last, False
        timeline = timelines[episode['veh_id']]
        for point in timeline[episode.pop('_last_index')+1:]:
            interrupted = interrupted or not adjacent(before, point, interval)
            if point['sect_ord'] != before['sect_ord']:
                path.append(dict(observation=point, continuity_from_previous=not interrupted))
                interrupted = False
                if len(path) == 3 or point['sect_ord'] == episode['sect_ord']:
                    break
            before = point
        direction = 'unobserved'
        if path:
            try:
                delta = int(path[0]['observation']['sect_ord']) - int(episode['sect_ord'])
                direction = 'increasing_sect_ord' if delta > 0 else 'decreasing_sect_ord'
            except ValueError:
                direction = 'unknown_order'
        episode.update(subsequent_path=path, next_observed_direction=direction,
            direction_is_contiguous=bool(path and path[0]['continuity_from_previous']),
            observed_order_sequence=[episode['sect_ord']] + [x['observation']['sect_ord'] for x in path])
        summaries = grouped[episode['sect_ord']]
        summary = summaries.setdefault(episode['veh_id'], dict(episode_count=0,
            multi_sample_episode_count=0, total_observed_span_seconds=0, maximum_observed_span_seconds=0,
            episodes_with_data_tm_advance=0, left_censored_count=0, right_censored_count=0,
            data_tm_states={}, observed_paths=[]))
        summary['episode_count'] += 1
        summary['multi_sample_episode_count'] += len(points) >= 2
        summary['total_observed_span_seconds'] += episode['observed_span_seconds']
        summary['maximum_observed_span_seconds'] = max(summary['maximum_observed_span_seconds'], episode['observed_span_seconds'])
        summary['episodes_with_data_tm_advance'] += episode['data_tm_advanced_observed']
        summary['left_censored_count'] += episode['left_censored']
        summary['right_censored_count'] += episode['right_censored']
        summary['data_tm_states'] = dict(Counter(summary['data_tm_states']) + states)
        summary['observed_paths'].append(dict(orders=episode['observed_order_sequence'],
            first_transition_contiguous=episode['direction_is_contiguous']))
    episodes.sort(key=lambda e: (e['first_observed_at_kst'], e['veh_id']))
    return dict(station_id=target['station_id'], name=target['name'], sect_ords=sorted(orders,key=int),
        mapping_source=target['mapping_source'], station_evidence=target.get('station_evidence'),
        status='observed' if episodes else 'no_target_observations',
        by_sect_ord=grouped, episodes=episodes,
        interpretation='Observed span is last minus first sampled sighting, not measured physical dwell time. Single samples have zero observed span. Censoring, dataTm states and gaps remain explicit. Numeric order direction is not geographic direction; decreases may include route wrap. stopFlag is not used.')
