# 예약 수집 점검 기록

2026-12-09 KST. 이 파일에 사실 확인·결함 재현·수동 수집·설계 선택지 결과를 계속 갱신한다.

## 확인된 사실

- [REST 실행 목록](https://api.github.com/repos/resina95-dev/nowon03-collector/actions/runs?per_page=100) 최초 점검: 총 20건, schedule 1건. 12/9 08:20 KST 오전 예약 실행은 조회되지 않았다.
- [저녁 예약 실행](https://github.com/resina95-dev/nowon03-collector/actions/runs/48144200097): 12/9 04:37:12 KST 시작, cancelled. 로그의 `SCHEDULE_CRON`은 `20 7 * * *`.
- 저장 파일 `data/2026-12-09.jsonl.gz`는 358 B, `run_start` 1개, API 응답 0개. 기록된 계획은 12/9 17:00–21:00이다.
- [활성화 변경](https://github.com/resina95-dev/nowon03-collector/commit/f6bad642ba0634d3de77dde2e068ee7bcab4496f)은 `COLLECTION_ENABLED` 값을 켠 것이 아니라 실행 조건을 `COLLECTION_DISABLED != 'true'`로 교체했다.
- 코드 `3913b5971f51d83a94824f73ed6940057ae6cfc9`를 수정하기 전에 기존 테스트 27개가 통과했다. 별도 추가한 회귀 테스트 5개 중 4개가 실패했다: 종료 후 run_start 생성, 다음날 새벽 저녁 작업의 장기 대기, 빈 run_start 재시도 차단, 응답 0건 종료 후 재시도 차단. 창 도중 시작하여 남은 슬롯만 수집하는 테스트는 통과했다. 추가 테스트는 아직 로컬에 있으며 최종 수정과 함께 공개한다.

## 추정

- 저녁 cron의 직전 예정 시각을 12/8 16:20 KST로 대응시키면 실행 생성까지 12시간 17분 12초다. REST 실행 객체와 로그에는 원래 이벤트의 예정 날짜 필드가 없어 이 대응을 직접 입증하지 못했다.

## 미확인 / 진행 중

- GitHub의 지연·누락 원인, COLLECTION_ENABLED 변수의 과거 변경 시각은 확인하지 못했다.
- 5분 수동 시험을 위해 `smoke` 모드를 추가했다. 기존 `collector.py`의 수집·gzip 경로를 그대로 호출하고 다음 분부터 정확히 5분 동안 두 API를 60초 간격으로 조회한다. 정상 하루 계획 840회 + 시험 10회 + 여유 20회를 실행 전에 검사한다. 실제 실행·저장·커밋 결과는 아직 미확인이다.
- 전체 실행 표, PushEvent 근거, 수정 전후 테스트 결과와 설계 선택지 비교는 후속 확인 후 이 파일에 보완한다.
