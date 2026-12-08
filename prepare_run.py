"""Map a scheduled event to a stable window, independent of runner start delay."""
import json
import os
from collector import daily_plan, has_window_run, now, targets


def scheduled_window(config, cron):
    matches = [key for key, value in config['windows'].items() if value['schedule_utc'] == cron]
    if len(matches) != 1:
        raise ValueError('Scheduled cron must identify exactly one configured window')
    return matches[0]


def main():
    with open('config.json') as source:
        config = json.load(source)
    plan = daily_plan(targets(config, 'collect'), config)
    window_id = scheduled_window(config, os.environ.get('SCHEDULE_CRON')) if os.environ.get('EVENT_NAME') == 'schedule' else 'probe'
    skip = window_id != 'probe' and has_window_run('data', now().date().isoformat(), window_id)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        output.write(f'window_id={window_id}\nskip={str(skip).lower()}\n')
    print(json.dumps(dict(window_id=window_id, skip=skip, daily_plan=plan), ensure_ascii=False))


if __name__ == '__main__':
    main()
