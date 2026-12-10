"""Append evidence from this completed runner to STATUS; never infer external success."""
import gzip
import json
import os
from collections import Counter
from pathlib import Path


def record_status(root, run_id, date, window_id, event):
    path = root / 'data' / f'{date}.jsonl.gz'
    rows = []
    if path.exists():
        with gzip.open(path, 'rt', encoding='utf-8') as source:
            rows = [r for line in source if (r := json.loads(line)).get('window_id') == window_id
                    and str(r.get('run_id', '')).startswith(str(run_id) + '-')]
    start = next((r for r in rows if r.get('record_type') == 'run_start'), {})
    actual = next((r for r in rows if r.get('record_type') == 'collection_start'), {})
    responses = [r for r in rows if r.get('record_type') == 'response']
    counts = dict(Counter(r['api_kind'] for r in responses))
    end = next((r for r in reversed(rows) if r.get('record_type') == 'run_end'), {})
    inputs = event.get('inputs', {})
    # Treat external strings as untrusted. Validated ISO datetime only, fixed slots only.
    from datetime import datetime
    called = inputs.get('dispatcher_call_kst', '')
    try:
        parsed = datetime.fromisoformat(called)
        called = parsed.isoformat() if parsed.utcoffset() is not None else '미확인'
    except (ValueError, TypeError):
        called = '해당 없음 / 미확인'
    slot = inputs.get('scheduler_slot')
    slot = slot if slot in ('first', 'retry') else '수동 / 미확인'
    report = dict(run_id=run_id, window_date=date, window_id=window_id,
                  dispatcher_call_kst=called, scheduler_slot=slot,
                  collector_launched_at_kst=start.get('launched_at_kst'),
                  collection_start_kst=actual.get('actual_start_kst') or actual.get('collected_at_kst'),
                  response_counts=counts, api_response_counts=end.get('api_response_counts'),
                  run_end_reason=end.get('reason'), file_bytes=path.stat().st_size if path.exists() else 0)
    checks = root / 'checks'
    checks.mkdir(exist_ok=True)
    (checks / f'{date}-{window_id}-run-{run_id}.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    status = root / 'docs' / 'STATUS.md'
    marker = f'<!-- window-run:{run_id} -->'
    text = status.read_text()
    if marker not in text:
        text += f'\n\n{marker}\n### {date} {window_id} 실행 기록\n\n'
        text += f'**확인된 사실(근거):** [실행 {run_id}](https://github.com/resina95-dev/nowon03-collector/actions/runs/{run_id}), '
        text += f'원본 `data/{date}.jsonl.gz`, 집계 `checks/{date}-{window_id}-run-{run_id}.json`.\n\n'
        text += f'- 외부 호출 시각(전달받은 값): {called}; 호출 차수: {slot}\n'
        text += f'- 수집기 실행 시각: {report["collector_launched_at_kst"]}; 실제 수집 시작: {report["collection_start_kst"]}\n'
        text += f'- 응답 레코드: `{json.dumps(counts, ensure_ascii=False)}`; API 상태: `{json.dumps(report["api_response_counts"], ensure_ascii=False)}`\n'
        text += f'- 종료 이유: {report["run_end_reason"]}; 당일 파일 크기: {report["file_bytes"]:,} B (해당 창만의 크기가 아님).\n\n'
        text += '**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.\n'
        text += '**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.\n'
        status.write_text(text)
    return report


if __name__ == '__main__':
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    print(json.dumps(record_status(Path('.'), os.environ['GITHUB_RUN_ID'], os.environ['WINDOW_DATE'],
                                   os.environ['WINDOW_ID'], event), ensure_ascii=False))
