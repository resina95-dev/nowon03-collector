"""Map a scheduled event to a stable window, independent of runner start delay."""
import json
import os
from collector import collection_bounds, daily_plan, has_window_run, now, skip_reason, stamp, targets


def scheduled_window(config, cron):
    matches = [key for key, value in config['windows'].items() if value['schedule_utc'] == cron]
    if len(matches) != 1:
        raise ValueError('Scheduled cron must identify exactly one configured window')
    return matches[0]


def main():
    with open('config.json') as source:
        config = json.load(source)
    plan = daily_plan(targets(config, 'collect'), config)
    scheduled = os.environ.get('EVENT_NAME') == 'schedule'
    mode = 'collect' if scheduled else os.environ.get('REQUESTED_MODE', 'probe')
    window_id = scheduled_window(config, os.environ.get('SCHEDULE_CRON')) if scheduled else os.environ.get('REQUESTED_WINDOW', 'evening')
    window_date, reason, start, end = '', None, None, None
    if mode == 'collect':
        if window_id not in config['windows']:
            raise ValueError('Unknown collection window')
        explicit_date = None if scheduled else os.environ.get('REQUESTED_DATE', '')
        launched = now()
        start, end = collection_bounds(launched, config['windows'][window_id], explicit_date)
        window_date = start.date().isoformat()
        reason = skip_reason(launched, start, end)
        if not reason and has_window_run('data', window_date, window_id):
            reason = 'existing_request_records'
    else:
        window_id = 'smoke' if mode == 'smoke' else 'probe'
    skip = reason is not None
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        output.write(f'mode={mode}\nwindow_id={window_id}\nwindow_date={window_date}\nskip={str(skip).lower()}\n')
    print(json.dumps(dict(mode=mode, window_id=window_id, window_date=window_date, skip=skip,
        reason=reason, planned_start_kst=stamp(start) if start else None,
        planned_end_kst=stamp(end) if end else None, daily_plan=plan), ensure_ascii=False))


if __name__ == '__main__':
    main()
