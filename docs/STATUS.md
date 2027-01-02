# 예약 수집 점검 기록

갱신: 2026-12-09 14:33 KST (아래 실행 목록의 조회 기준). 최초 점검 대상 코드: `3913b5971f51d83a94824f73ed6940057ae6cfc9`.
요청한 1–11번의 결과를 이 파일에 모은다. **실행 성공, API 정상 응답, 저장 성공, 정시 수집 성공은 별도로 판단한다.**
아래 시각은 별도 표시가 없으면 KST(UTC+09:00)이다.

## 1. 예약 활성화 이후 모든 워크플로 실행

**확인된 사실(근거):** [REST 실행 목록](https://api.github.com/repos/resina95-dev/nowon03-collector/actions/runs?per_page=100)을 필터 없이 조회했다. 최초 조회 `total_count=20`, 반환 20개로 첫 페이지에 전체가 들어왔다. 활성화 조건 변경의 저장소 activity timestamp(12/8 15:36:56) 이후 기존 실행은 7개다. 수집기뿐 아니라 push로 실행된 CI도 포함했다. 각 실행의 job 시작 시각은 `GET /repos/resina95-dev/nowon03-collector/actions/runs/{run_id}/jobs`로 추가 조회했다.

| 실행 (근거) | 워크플로 | 트리거 | 대응 cron (UTC) | 예약 시각 KST | REST run 시작 KST | 러너 job 시작 KST | 지연 | 결과 |
|---|---|---|---|---|---|---|---|---|
| [48003688165](https://github.com/resina95-dev/nowon03-collector/actions/runs/48003688165) | Collector tests | push | 해당 없음 | 해당 없음 | 2026-12-08 15:36:59 | 2026-12-08 15:37:01 | 예약 지연 해당 없음 | success |
| [48003881741](https://github.com/resina95-dev/nowon03-collector/actions/runs/48003881741) | Transit collector | workflow_dispatch | 해당 없음 | 해당 없음 | 2026-12-08 15:38:24 | 2026-12-08 15:38:27 | 예약 지연 해당 없음 | success |
| [48004160640](https://github.com/resina95-dev/nowon03-collector/actions/runs/48004160640) | Collector tests | push | 해당 없음 | 해당 없음 | 2026-12-08 15:40:27 | 2026-12-08 15:40:30 | 예약 지연 해당 없음 | success |
| [48006332773](https://github.com/resina95-dev/nowon03-collector/actions/runs/48006332773) | Collector tests | push | 해당 없음 | 해당 없음 | 2026-12-08 15:56:06 | 2026-12-08 15:56:09 | 예약 지연 해당 없음 | success |
| [48006604391](https://github.com/resina95-dev/nowon03-collector/actions/runs/48006604391) | Transit collector | workflow_dispatch | 해당 없음 | 해당 없음 | 2026-12-08 15:58:12 | 2026-12-08 15:58:15 | 예약 지연 해당 없음 | success |
| [48006840939](https://github.com/resina95-dev/nowon03-collector/actions/runs/48006840939) | Collector tests | push | 해당 없음 | 해당 없음 | 2026-12-08 16:00:02 | 2026-12-08 16:00:04 | 예약 지연 해당 없음 | success |
| [48144200097](https://github.com/resina95-dev/nowon03-collector/actions/runs/48144200097) | Transit collector | schedule | `20 7 * * *` | 12/8 16:20:00† | 2026-12-09 04:37:12 | 2026-12-09 04:37:15 | † run +12:17:12 / job +12:17:15 | cancelled |

† **추정과 계산을 구분:** 로그에서 확인한 값은 `SCHEDULE_CRON=20 7 * * *`이고, REST에서 확인한 값은 run/job 시작 시각이다. 이 cron의 직전 예정 시각을 12/8 16:20으로 대응시키면 표의 지연이 계산된다. **원래 예정 날짜가 포함된 이벤트 기록을 직접 확보한 것은 아니다.** 그러므로 “GitHub가 정확히 12시간 17분 지연시켰다”를 별도의 직접 확인 사실로 쓰지 않는다. 수동 실행과 push에는 예약 시각·예약 지연이 없으며 0초로 표기하지 않았다.

**미확인:** GitHub 내부의 예약 이벤트 생성 시점·누락 원인. REST `run_started_at`은 API가 보고하는 workflow run 시작이며 실제 수집 시작은 아니다. 문제 실행의 수집기 실행은 04:37:17이지만 `collection_start` 기록은 없다.

### 이번 점검 중 새로 발생한 실행

| 실행 | 트리거 | 목적 | cron / 예약 시각 / 예약 지연 | REST run 시작 KST | job 시작 KST | 결과 |
|---|---|---|---|---|---|---|
| [48235288838](https://github.com/resina95-dev/nowon03-collector/actions/runs/48235288838) | push | 5분 시험 추가 CI | 해당 없음 | 12/9 14:20:40 | 12/9 14:20:42 | success |
| [48235467031](https://github.com/resina95-dev/nowon03-collector/actions/runs/48235467031) | workflow_dispatch | 5분 수집 실험 | 해당 없음 | 12/9 14:22:03 | 12/9 14:22:08 | success |
| [48236555663](https://github.com/resina95-dev/nowon03-collector/actions/runs/48236555663) | push | 결함 수정 38개 테스트 CI | 해당 없음 | 12/9 14:30:38 | 12/9 14:30:41 | success |

14:33 조회 목록 총 23건 = 최초 20건 + 점검 중 3건이다. 이후 이 보고서를 저장하는 문서 커밋의 CI는 이 조회 기준 이후 실행이다.

### 활성화 전 이력도 누락 없이 보관

아래 13개는 schedule이 처음 들어간 이후이지만, 운영 수집 허용 조건을 바꾸기 전의 실행이다. cron·예약 시각·예약 지연은 모두 해당 없음이다.

| 실행 | 트리거 | 워크플로 | REST run 시작 KST | 결과 |
|---|---|---|---|---|
| [47995669298](https://github.com/resina95-dev/nowon03-collector/actions/runs/47995669298) | push | Collector tests | 2026-12-08 14:37:05 | success |
| [47997869226](https://github.com/resina95-dev/nowon03-collector/actions/runs/47997869226) | push | Collector tests | 2026-12-08 14:54:12 | success |
| [47997978397](https://github.com/resina95-dev/nowon03-collector/actions/runs/47997978397) | workflow_dispatch | Transit collector | 2026-12-08 14:55:04 | failure |
| [47998438371](https://github.com/resina95-dev/nowon03-collector/actions/runs/47998438371) | push | Network check without credentials | 2026-12-08 14:58:43 | success |
| [47998438468](https://github.com/resina95-dev/nowon03-collector/actions/runs/47998438468) | push | Collector tests | 2026-12-08 14:58:43 | success |
| [47998592753](https://github.com/resina95-dev/nowon03-collector/actions/runs/47998592753) | push | Collector tests | 2026-12-08 14:59:58 | success |
| [47998892492](https://github.com/resina95-dev/nowon03-collector/actions/runs/47998892492) | push | Collector tests | 2026-12-08 15:02:04 | success |
| [47999198376](https://github.com/resina95-dev/nowon03-collector/actions/runs/47999198376) | workflow_dispatch | Transit collector | 2026-12-08 15:04:23 | failure |
| [47999438073](https://github.com/resina95-dev/nowon03-collector/actions/runs/47999438073) | push | Collector tests | 2026-12-08 15:06:07 | success |
| [47999959891](https://github.com/resina95-dev/nowon03-collector/actions/runs/47999959891) | workflow_dispatch | Transit collector | 2026-12-08 15:09:59 | success |
| [48000375482](https://github.com/resina95-dev/nowon03-collector/actions/runs/48000375482) | push | Collector tests | 2026-12-08 15:12:57 | success |
| [48001043428](https://github.com/resina95-dev/nowon03-collector/actions/runs/48001043428) | workflow_dispatch | Transit collector | 2026-12-08 15:17:44 | failure |
| [48001668522](https://github.com/resina95-dev/nowon03-collector/actions/runs/48001668522) | push | Collector tests | 2026-12-08 15:22:18 | success |

**추정:** 실행이 목록에 없다는 사실만으로 “큐에서 삭제됨” 또는 “서비스 장애”라고 판정하지 않는다.
**미확인:** 삭제된 과거 실행이 따로 있었는지 여부. 표는 REST가 반환한 실행 전체 범위다.

## 2. 기본 브랜치 푸시 시각과 활성화 방식

**확인된 사실(근거):** [공개 REST PushEvent 목록](https://api.github.com/repos/resina95-dev/nowon03-collector/events?per_page=100)에 더해 [저장소 activity REST](https://api.github.com/repos/resina95-dev/nowon03-collector/activity?ref=main&activity_type=push&per_page=100)의 `ref`, `after`, `timestamp`를 대조했다. 커밋 작성 시각, push activity 시각, 공개 이벤트 생성 시각을 구분한다.

| 변경 | 커밋 시각 | push activity timestamp | 공개 PushEvent created_at | 근거 |
|---|---|---|---|---|
| 오전 schedule 최초 추가 | 12/8 14:36:51 | **12/8 14:37:00** | 12/8 14:37:01 | [7529806](https://github.com/resina95-dev/nowon03-collector/commit/752980633fab6c8a79065bdc65e5b4cd3e074a76), activity/push ID `53658581698`, event ID `29552694068` |
| 운영 수집 허용 조건 변경 | 12/8 15:36:52 | **12/8 15:36:56** | 12/8 15:36:57 | [f6bad64](https://github.com/resina95-dev/nowon03-collector/commit/f6bad642ba0634d3de77dde2e068ee7bcab4496f), activity/push ID `53664658865`, event ID `29561111579` |
| 저녁 schedule 추가 | 12/8 15:56:00 | **12/8 15:56:04** | 현재 이벤트 피드에서 미확인 | [8365944](https://github.com/resina95-dev/nowon03-collector/commit/8365944d4d7a1368cf3f3e7407e44692ed0ed50e), activity ID `53666633726` |

초기 조회에서는 PushEvent 생성 시각까지만 확인했으나 추가 activity 조회로 위 푸시 시각을 확인했다. 두 필드의 1초 차이를 합치거나 같은 값으로 처리하지 않는다.

당시 조건은 `vars.COLLECTION_ENABLED == 'true'`에서 `vars.COLLECTION_DISABLED != 'true'`로 교체되었다.
**“COLLECTION_ENABLED를 켰다”는 설명은 정확하지 않다. 코드 조건 변경으로 활성화한 것이다.**
[워크플로 REST 상태](https://api.github.com/repos/resina95-dev/nowon03-collector/actions/workflows/collect.yml)는 `active`, created_at은 12/8 14:37:01이었다. 워크플로 active와 job의 변수 조건은 서로 다른 검사다.

**추정:** 없음. 위 시각은 각각 명시한 REST 필드의 값이다.
**미확인:** `COLLECTION_ENABLED` 변수 자체의 과거 설정·변경 시각. 확인한 코드 diff와 공개 이벤트는 변수 변경 이력이 아니다. 저녁 추가의 공개 PushEvent created_at은 미확인이지만 push activity timestamp는 위와 같이 확인했다.

## 3. 12/9 08:20 오전 예약 실행 여부

**확인된 사실(근거):** 12/9 14:33까지의 전체 조회 및 [schedule만 조회하는 REST](https://api.github.com/repos/resina95-dev/nowon03-collector/actions/runs?event=schedule&per_page=100)에서 schedule 실행은 `48144200097` 1개뿐이다. 해당 로그의 cron은 저녁 `20 7 * * *`이다. **12/9 08:20 오전 cron에 대응하는 실행은 조회되지 않았다.** 04:37 실행을 오전 예약으로 세면 안 된다.

**추정:** 없음. 미실행 원인을 추정해서 채우지 않는다.
**미확인:** GitHub에서 이벤트를 만들지 않았는지, 지연 중인지, 누락했는지, 다른 내부 사유가 있는지. [공식 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)는 지연·누락 가능성을 설명하지만 이번 사건의 원인을 알려주지는 않는다.

## 4. 5분 수동 수집 → gzip → 커밋 검증

**확인된 사실(근거):** [시험 추가 커밋 cd078f1](https://github.com/resina95-dev/nowon03-collector/commit/cd078f185b151f8ec7e6610397ec22e699fe24d9)의 실행 코드에는 `smoke.py`와 수동 `smoke` 선택지를 추가했다(점검 문서도 함께 추가). **수집 엔진 collector.py와 예약 준비 코드 prepare_run.py는 이 시험 커밋에서 바꾸지 않았다.** Safari에서 main의 `workflow_dispatch`, mode=`smoke`를 실행했고 [48235467031](https://github.com/resina95-dev/nowon03-collector/actions/runs/48235467031)이 12/9 14:22:03 생성되었고 14:28:05에 job이 성공 종료했다.

- 다음 분 정각부터 5분간 두 API를 60초 간격으로 호출한다. 예상은 API별 5회, 총 10회다.
- 평상시 전체 계획 840회 + 시험 10회 + 여유 20회 = 870회를 실행 전에 검사한다.
- 기존 `collect()` → 원본 문자열 → gzip → artifact → git commit/push 경로를 사용한다.
- `window_id=smoke`, `samples/YYYY-MM-DD.jsonl.gz`로 저장하여 정규 오전·저녁 데이터와 구분한다.
- 원본 SHA-256 복원, 응답 수, API별 정상/오류 집계와 압축 파일 바이트 수를 검사한다.

**확인된 실측 결과:**

| 항목 | 실제 결과 |
|---|---|
| 수집 시작 / 종료 | 12/9 14:23:00 / 14:28:00 (300초 창) |
| 첫 / 마지막 요청 | 14:23:00 / 14:27:00 |
| API 응답 | 도착 5건 + 위치 5건 = 10건 |
| API 정상 여부 | 10건 모두 HTTP 200, headerCd=0; API 오류·통신 오류·unknown 각 0 |
| 전체 레코드 | 13개: run_start 1 + collection_start 1 + response 10 + run_end 1 |
| gzip 파일 크기 | **37,249 B** |
| 압축 해제 JSONL 크기 | **486,689 B** |
| 원본 본문 해시 | 10/10개 복원 후 SHA-256 일치 |
| 최종 기록 | run_end.reason=completed, calls=10 |
| 커밋 | [e04154b](https://github.com/resina95-dev/nowon03-collector/commit/e04154bb5fb756e6998c8877cf13fc1e8892135d), 로그에서 14:28:03 push 완료 확인 |
| 저장 파일 | [samples/2026-12-09.jsonl.gz](https://github.com/resina95-dev/nowon03-collector/blob/e04154bb5fb756e6998c8877cf13fc1e8892135d/samples/2026-12-09.jsonl.gz) |

압축 파일 자체 SHA-256: `e1ecd7a9cb88f3faf2cd13ca3f1a37ba6d76863621d46250b7ded6cd1cf5601f`.
Actions의 성공 표시뿐 아니라 `git fetch` 후 위 커밋의 gzip을 독립적으로 풀어 레코드 수·원본 해시·API 상태를 다시 확인했다.

**추정 / 해석:** 이 5분 동안 수집→저장→커밋 경로는 정상 작동했다. 이번 예약 장애를 API 접속 불가나 gzip 실패로 설명할 근거는 없다.
**미확인 / 한계:** 이 결과가 전체 3시간/4시간 운영 또는 미래의 예약 정시 실행을 보장하지는 않는다. 외부에서 같은 키를 사용한 호출 수는 확인하지 못했다.

## 5. 창 종료 후 시작: 수정 전 재현

**확인된 사실(근거):** 수정 전 코드 [3913b59 collector.py](https://github.com/resina95-dev/nowon03-collector/blob/3913b5971f51d83a94824f73ed6940057ae6cfc9/collector.py#L274)로 새 테스트를 먼저 실행했다.

| 상황 / 테스트 | 수정 전 결과 | 문제 |
|---|---|---|
| 오전 12:01 시작 / `test_after_window_exits_without_wait_or_run_start` | FAIL | API 호출·대기는 없지만 `run_start`를 남김 |
| 다음날 04:37에 저녁 작업 시작 / `test_delayed_evening_after_midnight_does_not_wait_for_next_evening` | FAIL | 그날 17:00까지 기다린 뒤 가상 수집 수행 |
| 실제 사건과 같은 빈 run_start / `test_empty_start_from_real_incident_does_not_block_retry` | FAIL | 같은 날 저녁 재시도를 막음 |
| 20:58:30 시작 / `test_mid_window_collects_only_remaining_slots` | PASS | 20:58:30·20:59에 두 API씩, 총 4건만 호출 |
| run_end.calls=0 종료 / `test_zero_response_finished_run_does_not_block_retry` | FAIL | 같은 창 재시도를 막음 |

수정 전 결과: **Ran 5 tests; FAILED (failures=4)**. 네 실패를 확인한 뒤에만 운영 코드를 수정했다.
[회귀 테스트 파일](https://github.com/resina95-dev/nowon03-collector/blob/c176b96462946a8c1a8286432775e61afe426c35/tests/test_schedule_regressions.py)을 수정 커밋에 공개했다. 수정 후에도 이전 collector.py를 git에서 임시 디렉터리로 읽어 위 5개 테스트만 실행하여 4개 실패·오류 0개를 다시 확인했다.

**추정:** 없음. 가상 시계·가짜 응답으로 재현한 결과이며 실제 API 호출은 하지 않았다.
**미확인:** GitHub의 지연 자체를 테스트로 재현한 것은 아니다. 재현 대상은 지연된 시각을 입력받은 프로그램의 동작이다.

## 6. 창 도중 시작: 남은 시간만 수집

**확인된 사실(근거):** 위 테스트는 수정 전후 모두 통과했다. 기존 테스트도 11:59 시작을 확인했었다.
20:58:30에 시작하면 즉시 2건을 호출하고 20:59에 다음 2건을 호출하며, 21:00 이후 새 요청을 하지 않는다.
누락된 이전 슬롯을 몰아서 조회하지 않는다. [수집 루프](https://github.com/resina95-dev/nowon03-collector/blob/main/collector.py)는 창 종료를 검사하고 다음 정규 슬롯으로 이동한다.

**추정:** 없음.
**미확인:** 이 가상 시계 결과가 실제 서버 응답 지연까지 없애는 것은 아니다. HTTP 응답 완료는 요청 시작보다 늦으며 종료 직전 요청 제한 시간을 줄인다.

## 7. API 응답 0건 종료 후 같은 창 재시도

**확인된 사실(근거):** 수정 전에는 `run_start`만으로 차단했다. 수정 후에는 같은 날짜·창에 **요청 결과 레코드(response)** 또는 `run_end.calls>0`가 있을 때만 중복으로 처리한다. `run_start`, `collection_start`, `run_end.calls=0`만 있으면 재시도가 허용된다. 실제 358 B 사건 파일을 그대로 읽어 오늘 저녁 차단이 해제되는지 확인했다. 원본 파일은 지우거나 고치지 않았다.

**추정 / 설계 판단:** HTTP/통신 실패 결과도 요청 결과 1건으로 세어 중복을 막는다. “정상 응답 0건”과 “요청 기록 0건”은 다르며 전자를 무제한 재실행하면 한도를 소모할 수 있다.
**미확인 / 한계:** 요청 직후 저장 전에 러너가 강제 종료된 경우 서버가 호출을 계산했는지 파일만으로 알 수 없다. 다른 프로그램의 동일 키 사용량도 알 수 없다. 자동으로 부분 수집을 재개하는 기능은 이번 변경에 포함하지 않는다.

## 8. 수집 창 날짜를 정하는 기준과 공통 수정

**확인된 사실(근거):** 수정 전 [bounds()](https://github.com/resina95-dev/nowon03-collector/blob/3913b5971f51d83a94824f73ed6940057ae6cfc9/collector.py#L36)는 **실제 실행 시각의 KST 날짜**에 09:00/17:00을 붙였다. [prepare_run.py](https://github.com/resina95-dev/nowon03-collector/blob/3913b5971f51d83a94824f73ed6940057ae6cfc9/prepare_run.py#L18)는 cron으로 오전/저녁만 구분했고 예정 날짜는 계산하지 않았다. 따라서 새벽 04:37 저녁 작업이 같은 날짜 17:00으로 잘못 넘어갔다.

공통 수정은 다음과 같다. 예약 방식 자체는 10번에서 선택지로 분리한다.

1. 예약 실행은 **실행 시점 이전의 가장 최근 해당 일일 cron 시각**을 계산하고 그 KST 날짜의 창을 사용한다. 이는 명시한 운영 규칙이며 GitHub의 원래 이벤트 날짜를 알아낸다는 뜻이 아니다.
2. 수동 `collect`는 `window_id`와 `window_date=YYYY-MM-DD`를 명시한다. 날짜가 없으면 거부한다.
3. 창 종료 시각 이후에는 즉시 skip하고 API·데이터 파일·run_start를 만들지 않는다. 사유와 계획 시각은 Actions 로그에 남긴다.
4. 창 시작까지 40분을 초과하는 대기도 차단한다. 오늘 16:20–17:00 대기는 허용하며, 17:00 이후에는 남은 시간만 수집한다.
5. 중복 검사에서 응답 없는 실행을 제외한다. 실행 중인 동시 작업은 기존 공통 `concurrency`, `cancel-in-progress:false`로 직렬화한다.
6. 전체 일일 계획 한도 검사, 두 API/60초, 일별 gzip, 310분 제한은 유지한다. 매 호출 묶음 뒤 시각·건수·상태 집계만 로그에 남기며 키나 본문은 로그에 출력하지 않는다.

**추정 / 설계 판단:** 가장 최근 cron으로 날짜를 정하는 것은 하루 이상 지연된 원래 이벤트를 완전히 식별하는 방식은 아니다. 현재 허용 창에서만 수집하고 날짜·창 중복을 막는 규칙이다. 외부 dispatch를 쓰면 호출자가 목적 날짜를 명시할 수 있다.
**확인된 배포:** [c176b96](https://github.com/resina95-dev/nowon03-collector/commit/c176b96462946a8c1a8286432775e61afe426c35)을 main에 반영했다. 로컬 38개 및 [GitHub CI 38개](https://github.com/resina95-dev/nowon03-collector/actions/runs/48236555663)가 통과했다. 원격 workflow를 다시 읽어 수동 collect·날짜 인자 전달을 확인했다.
**미확인:** 오늘 실제 17:00 수집 성공 여부. 기존 두 cron은 활성 상태지만 정시 실행을 보장하지 않는다. 16:20 이후 수동 실행할 경우 mode=collect, window_id=evening, window_date=2026-12-09를 지정한다. 21:00 이후에는 수집하지 않는다.

## 9. 기존 테스트가 놓친 이유

**확인된 사실(근거):** “기존 12개”는 [12/8 15:06 CI](https://github.com/resina95-dev/nowon03-collector/actions/runs/47999438073)의 수치다. 사건 당시 최신 버전은 [27개 CI](https://github.com/resina95-dev/nowon03-collector/actions/runs/48006840939)를 통과했고, 이번 수정 전에도 27개가 통과했다.

- [당시 12개 테스트의 129–136행](https://github.com/resina95-dev/nowon03-collector/blob/f2b528be3f84db42365a6833c00f5244a3b7d0bd/tests/test_collector.py#L129)은 종료 후 **호출이 없는지**와 `run_end.reason`만 검사했다. `run_start`가 생기지 않아야 한다는 조건이나 다음 실행의 중복 검사까지 검사하지 않았다.
- 가상 시계는 같은 날 08:20, 09:00, 11:59, 12:01 중심이었다. **날짜가 바뀐 다음날 새벽에 저녁 cron이 도착하는 경우**가 없었다.
- 같은 날짜·창의 `run_start`를 생성한 뒤 **응답 없이 종료하고 재시도**하는 통합 사례가 없었다.
- 최신 27개 중 legacy 검사에는 오히려 `run_start`만 있으면 차단된다고 기대하는 assertion이 있었다. 이번에는 빈 시작은 허용하고 실제 요청 결과가 있으면 차단하도록 기대값도 수정했다.
- 로컬 단위 테스트는 GitHub cron의 배달·큐·누락 여부를 실행하지 않으므로 예약 서비스 자체의 정상 여부를 입증할 수 없다.

**추정 / 판단:** 테스트 개수보다 시나리오와 검증 조건이 빠진 것이 직접적인 문제다.
**미확인:** 미래의 GitHub 예약 지연 분포. 이번 한 건으로 평소 평균 지연을 계산하지 않는다.

## 10. 예약이 수 시간 늦을 때의 선택지

**확인된 사실(근거):** [GitHub schedule 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)는 예약 지연·누락 가능성을 명시한다. 공개 저장소의 표준 GitHub-hosted runner는 [컴퓨팅 사용료가 무료](https://docs.github.com/en/billing/concepts/product-billing/github-actions)이며, 여기서 별도 유료 서비스를 구매하지 않았다.

| 선택지 | 수집 창을 지키는 방법 | 장점 | 한계·단점 | 외부 계정·비용 |
|---|---|---|---|---|
| **A. 여러 GitHub cron + 창 안에서만 시작** | 예: UTC `*/10 0-2,8-11 * * *`로 KST 09–12/17–21 창 중 여러 시작 기회. 실제 러너 시각이 창 밖이면 즉시 종료. 공통 concurrency로 동시 실행을 막고 저장된 날짜·창 기록으로 순차 중복도 막음 | 현재 GitHub만으로 구현 가능. 한 번의 예약 누락을 다른 실행이 보완할 수 있음 | 여러 예약이 함께 늦거나 누락될 수 있음. 늦게 시작하면 앞부분 데이터는 복구 불가. 불필요한 짧은 job과 pending 교체가 생김. 정시 시작 보장 아님 | 새 계정 없음. 공개 저장소 표준 러너 컴퓨팅 $0. 데이터 누적·artifact 보관은 별도 관리 |
| **B. 외부 시계에서 workflow_dispatch 호출** | Cloudflare Workers Cron 등에서 08:20/16:20 KST에 목적 날짜·창을 넣어 GitHub REST dispatch. 허용된 사전 대기 최대 40분 후 수집. 실행 여부를 조회해 중복 없이 재호출하는 설계 가능 | GitHub schedule 이벤트 생성 문제를 우회. 호출 시각·목적 날짜·HTTP 결과를 별도로 기록 가능 | GitHub API/러너 큐 지연은 남음. 토큰 보관·만료·오류 관찰 필요. 외부 cron도 정시 SLA를 이번에 확인한 것은 아님 | Cloudflare 계정 + 해당 저장소 Actions write 권한의 GitHub 토큰 또는 App. Workers Free는 100,000요청/일·호출당 CPU 10ms 한도. 이 작은 dispatcher는 무료 범위가 예상되나 실제 CPU 사용 미측정. 유료 플랜 최소 $5/월, 이번에 가입·결제 안 함 |
| **C. 상시 켜진 PC/서버가 직접 수집** | 로컬/서버 스케줄러가 collector를 실행하고 종료 후 GitHub에 push. Actions는 검증 용도로 남김 | GitHub schedule와 호스팅 러너 대기를 모두 제거 | 장치 수면·전원·인터넷·시계 오류가 새 실패 원인. 비밀키와 업로드 자격증명 보관, 장치 운영 필요 | 기존 PC라면 새 외부 계정·서버 임대료 없음. 전기·네트워크 비용은 미측정. 새 VPS 비용은 공급자 선택 전 미확인 |

A의 concurrency만으로는 **이전 실행이 종료한 뒤 시작하는 중복**을 막지 못하므로 날짜·창 검사도 필요하다. `cancel-in-progress:false`로 진행 중인 수집을 유지한다. 기본 pending 큐는 새 작업이 대기 작업을 대체할 수 있다. [공식 concurrency 문서](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)

B의 근거: [Workers Cron](https://developers.cloudflare.com/workers/configuration/cron-triggers/), [Workers 가격](https://developers.cloudflare.com/workers/platform/pricing/), [GitHub dispatch API](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event). 비용·조건은 2026-12-09 확인했다. Worker에서는 버스 키가 아니라 GitHub dispatch 권한만 필요하며, 버스 키는 기존 GitHub Secret에 유지할 수 있다.

**추정 / 권고:** 계정 추가 없이 빠르게 보완하려면 A, GitHub schedule 의존을 줄이는 것이 목적이면 B, 시작 시각을 직접 관리할 운영 장치가 있으면 C가 적합하다. 어떤 선택지도 이미 놓친 시간의 데이터를 되살리지 못한다. **공통 코드 수정과 예약 신뢰성 선택은 별도 결정**이다.
**미확인:** B/C의 실제 계정 준비·성능·가용성, A/B/C의 이 사용자 환경에서의 실측 정시 성공률. 대안은 아직 설치·배포하지 않았다.

## 11. 갱신·검증 기준

**확인된 사실(근거):** 보고서는 이 `docs/STATUS.md` 한 파일에서 갱신한다. 원본 응답은 기존 저장 위치에 보존하고 분석용 화면은 만들지 않는다. 현재까지 발견한 원인, 테스트, 변경, 실제 실행 결과를 서로 구분한다.

**추정:** “테스트 통과”만으로 “오늘 저녁 정시 수집 확정”이라고 결론 내리지 않는다.
**확인된 완료:** 5분 시험·원격 gzip 검증, 수정 전 4개 실패 재현, 수정 후 38개 로컬/CI 통과, 14:33 기준 REST 23개 실행 목록을 확인했다.
**미확인 / 다음 결정:** 오늘 실제 저녁 수집 결과는 아직 미래다. 10번의 예약 대안은 비교만 했고 아직 적용하지 않았다. 기존 두 cron과 공통 코드 수정만 현재 운영에 반영되어 있다.


## 12. 추가 요청: 붕어방 구간별·차량별 저녁 관측 집계

**확인된 사실(근거):** 사용자가 `stId=110900138`, 위치 `sectOrd=13·29`를 지정했다. [14:23 실제 도착 응답](https://github.com/resina95-dev/nowon03-collector/blob/e04154bb5fb756e6998c8877cf13fc1e8892135d/samples/2026-12-09.jsonl.gz)에서 stNm=붕어방, stId=110900138, staOrd=13 및 29, arsId=11935를 독립 확인했다. 해당 응답의 body SHA-256은 `723fc60b1ef96c6434a2545d0afbd92e6d8c416fa0cb726a76716a282a604edd`다. 도착 API의 staOrd와 위치 API의 sectOrd는 구분한다.

- `config.json.bungeobang_observation`에 대상과 근거 표본을 저장한다.
- 저녁 종료 후 매일 실행하며 `checks/YYYY-MM-DD-evening.json`의 `bungeobang.by_sect_ord`에 13/29별 차량 합계를, `episodes`에 개별 사례를 저장한다. README에는 최신 요약과 사례 표를 기록하고, 이 STATUS 파일의 아래 전용 영역도 매일 갱신한다. 추가 API 호출·원본 변경은 없다.
- 같은 차량·구간의 연속 관측을 묶는다. 각 사례의 첫·마지막 관측, 표본 수, 관측 시간 합계/최대, 입장·퇴장 관측 누락 여부를 보존한다. 1회 표본의 시간은 0초이고 연속 체류 증거가 아니다.
- 사례 안의 dataTm 증가·동일·역행·판독 불가 횟수와 실제 앞뒤 값·증가 간격을 기록한다. dataTm이 갱신되지 않아도 관측 시간을 숨기지 않고 함께 표시한다.
- 이후 최대 3개 다른 sectOrd를 시각·원본 해시와 함께 기록한다. 예: 13→14→15. 순번 증가/감소를 표시하며, 관측 공백을 거친 경로인지 명시한다.
- 호출 실패·차량 누락·중복 차량 항목·다른 실행·90초 초과 공백은 사례를 분리한다. 이후 재관측이 없으면 퇴장 시각·방향 미확인으로 남긴다.

**추정 / 해석 범위:** ‘관측 시간’은 마지막−첫 표본 시각이다. 60초 사이 이탈·재진입, 구간 내 이동, 원천 데이터 정체를 구분할 수 없으므로 실제 정차/연속 체류 시간으로 확정하지 않는다. 순번 감소가 지리적 반대 방향이라는 뜻도 아니며 회차가 포함될 수 있다. stopFlag를 체류 판정에 사용하지 않는다.
**확인된 구현 검증:** 반복 방문, 두 구간·여러 차량 분리, dataTm 정체·역행·오류, 결측·공백, 이후 순번을 합성 표본으로 검증했다. CLI 통합 테스트는 전날 검사가 완료되어 있어도 오늘 검사를 수행하며, 원본을 보존하고 README·STATUS의 지정 영역만 갱신하는지 확인한다. 로컬 총 45개와 [GitHub CI 45개](https://github.com/resina95-dev/nowon03-collector/actions/runs/48240243582)가 통과했다. [2f2d621](https://github.com/resina95-dev/nowon03-collector/commit/2f2d621a6db71c381ea3fcf66a355f2649f2d2a1)을 main에 반영하고 원격 코드·설정·워크플로가 저장본과 일치하는지 확인했다.

<!-- bungeobang-status:start -->
**확인된 저녁 관측 결과:**

원본: [data/2027-01-02.jsonl.gz](../data/2027-01-02.jsonl.gz), 상세 사례·이후 진행: [checks/2027-01-02-evening.json](../checks/2027-01-02-evening.json).
위치 응답 240건, 실패 0건. 붕어방 구간 관측 사례 51개.

| sectOrd | 차량 ID | 사례 수 | 관측 시간 합계(초) | 최대(초) | dataTm 증가 사례 |
| --- | --- | ---: | ---: | ---: | ---: |
| 13 | 110058528 | 3 | 720.0 | 540.0 | 3 |
| 13 | 110058540 | 2 | 300.0 | 300.0 | 1 |
| 13 | 110058541 | 4 | 900.0 | 420.0 | 1 |
| 13 | 110058567 | 5 | 720.0 | 360.0 | 1 |
| 13 | 110058569 | 3 | 960.0 | 780.0 | 3 |
| 13 | 110058570 | 4 | 480.0 | 240.0 | 4 |
| 13 | 110058571 | 2 | 60.0 | 60.0 | 1 |
| 13 | 110058573 | 3 | 600.0 | 420.0 | 2 |
| 29 | 110058528 | 3 | 540.0 | 300.0 | 2 |
| 29 | 110058540 | 2 | 180.0 | 120.0 | 2 |
| 29 | 110058541 | 4 | 780.0 | 300.0 | 3 |
| 29 | 110058567 | 4 | 1380.0 | 540.0 | 4 |
| 29 | 110058569 | 4 | 1380.0 | 900.0 | 3 |
| 29 | 110058570 | 3 | 1260.0 | 900.0 | 3 |
| 29 | 110058571 | 2 | 120.0 | 60.0 | 2 |
| 29 | 110058573 | 3 | 1080.0 | 960.0 | 1 |

**추정 / 해석 범위:** 시간은 같은 구간의 마지막−첫 표본 시각이다. 실제 정차 시간과 다르며 공백을 이어 붙이지 않는다.
**미확인:** 표본 사이의 실제 이동·정차와 지리적 진행 방향. 각 사례의 관측된 이후 순번·연속성·dataTm 값은 위 상세 JSON과 README에 기록한다.
<!-- bungeobang-status:end -->

## 13. 2026-12-10 15:42 KST 수집 상태 재확인

**확인된 사실(근거):** [REST 전체 실행 목록](https://api.github.com/repos/resina95-dev/nowon03-collector/actions/runs?per_page=100)을 다시 조회했다. 문서 갱신 전 총 28건이며, 수집 워크플로에는 아래 두 schedule 실행이 추가되었다. 각 실행의 jobs REST와 원본 job 로그를 읽었다.

| 대상 창 | 실제 workflow run 시작(KST) | 로그의 cron(UTC) | 결과와 실제 동작 |
|---|---|---|---|
| 12/9 오전 09–12 | 12/9 16:45:40 | `20 23 * * *` | [48254740746](https://github.com/resina95-dev/nowon03-collector/actions/runs/48254740746): success, 그러나 guard가 `window_date=2026-12-09`, `skip=true`, `reason=started_after_window`를 출력. 수집·보존·커밋 단계 skipped |
| 12/9 저녁 17–21 | 12/10 07:34:33 | `20 7 * * *` | [48421678167](https://github.com/resina95-dev/nowon03-collector/actions/runs/48421678167): success, 그러나 guard가 `window_date=2026-12-09`, `skip=true`, `reason=started_after_window`를 출력. 수집·붕어방 검사·보존·커밋 단계 skipped |
| 12/10 오전 09–12 | 해당 실행 기록 없음 | 해당 실행의 cron 확인 불가 | 15:42 조회까지 오늘 오전 창에 대응하는 실행·데이터가 없음 |

07:34 실행은 오늘 오전 예약이 아니라 **저녁 cron**이다. 16:45 실행도 저녁 작업이 아니라 **오전 cron**이다. 표의 대상 날짜는 로그의 guard 계산값이며 GitHub가 보관한 원래 예정 날짜를 확인한 값은 아니다.

- [data 목록](https://api.github.com/repos/resina95-dev/nowon03-collector/contents/data): `2026-12-09.jsonl.gz` 358 B 하나뿐이다. Git blob SHA `97c40b3672bf05ae5412470972577c9ae684ee65`를 대조하고 압축을 풀었으며, 12/9 04:37의 run_start 1개·API 응답 0개임을 확인했다. `data/2026-12-10.jsonl.gz`는 없다.
- [samples 목록](https://api.github.com/repos/resina95-dev/nowon03-collector/contents/samples): 기존 단발 표본과 12/9 14:23–14:28의 5분 시험 파일만 있으며 새 표본 파일은 없다.
- [checks 목록](https://api.github.com/repos/resina95-dev/nowon03-collector/contents/checks): 기존 `2026-12-09-evening.json` 868 B만 있다. 새 저녁 원본·붕어방 사례·dataTm 집계는 생성되지 않았다.
- 최근 두 실행의 success는 **예외 없이 skip을 마쳤다는 뜻**이며, 수집 성공을 뜻하지 않는다. 수집기 코드의 시간창 검사 수정은 작동했지만 정규 수집은 아직 0건이다.
- 이번 점검에서는 예약 설정·수집 코드를 변경하거나 수동 수집을 시작하지 않았다. 이 STATUS 기록만 갱신한다.

**추정 / 해석:** cron의 직전 예정 시각을 대응시키면 장시간 지연과 일치하지만, 그 원인이 새 저장소의 우선순위·부하·내부 누락 중 무엇인지는 확인할 수 없다. 현재 예약 방식이 원하는 시간 창을 놓치고 있다는 것은 실행·로그·파일로 확인된다.

**미확인:** 오늘 오전 예약이 나중에 도착할지 또는 누락됐는지, GitHub 내부 지연 원인, 미래 예약의 정시 실행 여부. 실제 저녁 데이터가 없으므로 붕어방 체류·이후 진행 방향은 아직 평가할 수 없다.


## 14. 2026-12-10 외부 예약(B안) 전환 준비

**확인된 사실(근거):** 오늘 저녁 [수동 실행 48500725285](https://github.com/resina95-dev/nowon03-collector/actions/runs/48500725285/job/148994083187)은 17:01:19 생성, 실제 수집 시작 17:01:26이다. 17:07:01 로그에서 도착 7건·위치 7건 정상, API/통신 오류 0건을 확인했다. 아직 실행 중이므로 저장소에 오늘 파일이 없다는 것만으로 수집 중단을 판단할 수 없다. 파일 커밋은 종료 후다.

이전 전달 문구의 ‘12/10 오전 예약이 12/10 16:45 실행’은 위 13번 근거와 다르다. 확인한 16:45:40 실행은 **12/9**이며, 로그의 대상도 12/9 오전이다. 원래 예정 이벤트 날짜는 별도 미확인이다.

### 구현 및 검증

- `external/apps-script/Code.gs`: Google Apps Script의 매분 트리거가 KST 시각을 검사한다. 오전 08:40, 저녁 16:40 이후 최초 기회에 dispatch하고, 예정 재시도 시각(09:10/17:10)과 실제 첫 시도 30분 후를 모두 지난 첫 기회에 1회 재시도한다. 창 종료 뒤에는 호출하지 않는다. `window_date`는 호출 시점 KST 날짜다.
- API 요청 전 이 워크플로의 실행 중/대기 상태를 조회한다. 진행 작업이 있으면 호출하지 않는다. 기존 GitHub concurrency 및 날짜·창별 저장 기록 검사를 유지한다. 재시도는 정상 진행 중인 작업을 취소하지 않는다.
- 12:30/21:30 이후 첫 기회에 **외부에서 직접 공개 저장소의 gzip을 다운로드**해 해당 날짜·창의 각 API를 검사한다. 오전 예상 180건/API, 저녁 240건/API이며 실제 `config.json` 간격으로 다시 계산한다. 응답 또는 정상 응답이 절반 미만이면 이메일을 보낸다. 정확히 절반이면 통과한다. 파일 없음·읽기/압축 오류도 알린다. 정상인 날은 수집 알림을 보내지 않는다. 토큰 만료 7일 전부터는 별도 관리 알림을 보낸다.
- 감시는 토큰 없이 공개 파일을 읽으므로 GitHub 토큰 만료가 파일 확인까지 막지는 않는다. 다만 Google 계정 권한·트리거·메일 서비스 자체의 장애를 이 스크립트가 독립적으로 감시하지는 못한다. 이메일 발송은 휴대전화 푸시 도착을 보장하지 않는다.
- 현재 원본은 레코드별 gzip member를 이어 붙인다. `Utilities.ungzip`의 전체 member 처리를 가정하지 않고 pako 2.1.0 압축 해제 코드를 고정 포함했다. 작은 합성 member에서는 통과했으나, 실제 12/9 5분 표본에서 자동 연결 해제가 `invalid distance too far back`으로 실패함을 추가로 재현했다. 각 member 경계를 raw deflate로 찾고 새 inflater로 CRC32·길이를 검증하는 방식으로 수정했다. 실제 표본 13레코드/응답 10개를 모두 읽고 Node 기본 gzip 결과와 전체 내용 일치, 여러 member·손상 gzip 테스트를 통과했다. 공급원: [공식 npm pako 2.1.0](https://www.npmjs.com/package/pako/v/2.1.0), [소스](https://github.com/nodeca/pako/tree/2.1.0). `Pako.gs` SHA256: `fa226c8e1e3556993260e6a5c1fe94e225da59b3418a06811fdc51d308f8bb43`. 라이선스 동봉.
- 외부 호출 시각·차수는 workflow 입력으로 받고, `record_window_status.py`가 각 창 종료 후 실제 수집 시작·API별 건수를 이 파일에 추가한다. 외부 입력 시각을 GitHub가 검증한 시각으로 취급하지 않는다.
- 로컬 Python 46개, 외부 스케줄러 Node 13개 테스트 통과. 테스트는 날짜 경계, 늦은 최초 실행, 중복/재호출, 종료 후 미호출, 두 API와 창 분리, 절반 경계, HTTP 200 내부 오류, gzip 다중 member, 메일 실패 후 재시도, 원본 보존을 포함한다. **모의 테스트 통과는 운영 설치·실제 이메일 배달 확인이 아니다.**

### 운영 설치 절차와 현재 상태

**확인된 준비:** Safari에서 기존 Google 계정의 Apps Script에 ‘노원03 외부 예약·수집 확인’ 프로젝트를 만들었다. Code.gs·Pako.gs와 최소 권한 매니페스트를 Google 편집기에 저장했다. 아직 토큰 발급·권한 승인·트리거 설치·실제 시험 메일 발송은 하지 않았다. GitHub가 토큰 설정 진입 전에 이메일 본인 확인을 요구하여 인증 코드를 요청한 상태다. 기존 GitHub cron 2개는 전환 검증이 끝나면 제거한다. 현재 실행 중인 저녁 작업은 이전 코드로 계속 진행한다.

1. Apps Script 편집기에 `Code.gs`와 `Pako.gs`를 복사하고, 매니페스트에 `appsscript.json`을 적용한다. 외부 통신, 메일 발송, 자신의 트리거 관리만 요청한다. 메일함 읽기 권한은 요청하지 않는다.
2. GitHub fine-grained PAT: 소유자 저장소 중 `nowon03-collector` 하나만 선택하고 **Actions: Read and write**만 부여한다. Metadata read는 GitHub 기본 권한이다. 버스 API 키는 옮기지 않는다.
3. 비공개 Script Properties에 `GITHUB_TOKEN`, `ALERT_EMAIL`, `TOKEN_EXPIRES_ON`(YYYY-MM-DD)을 넣는다. 토큰/수신 주소를 코드·공개 저장소·실행 로그에 쓰지 않는다. 현재 만료일: **미설정(토큰 미발급)**.
4. 사용자 권한 승인 후 `testFailureEmail`을 한 번 실행하고 실제 수신 확인. 의도적인 빈 표본으로 실패 조건을 만들며 시험 메일임을 제목·본문에 표시한다. 시험 중 실제 원본/수집 상태를 바꾸지 않는다.
5. `install`을 실행한다. 매분 `transitTick` 트리거는 재설치해도 중복 생성하지 않는다. `ENABLED=false`로 중단할 수 있다. Script Properties의 날짜별 영수증은 약 14일 보존한다.
6. 실제 외부 dispatch → GitHub 실행 시작 확인 후 기존 cron 2개 제거. 첫 오전·저녁의 호출/수집 결과는 위 자동 기록으로 검증한다. 토큰 만료일·설치 시각·시험 메일 발송 및 수신 결과를 이 섹션에 추가한다.

**공식 문서 확인:** [Google nearMinute](https://developers.google.com/apps-script/reference/script/clock-trigger-builder#nearMinute(Integer))는 ±15분이며, [everyMinutes](https://developers.google.com/apps-script/reference/script/clock-trigger-builder#everyMinutes(Integer))는 1분 주기를 지원한다. **매분 트리거도 정시 SLA가 아니다.** [MailApp](https://developers.google.com/apps-script/reference/mail/mail-app)은 메일 발송을 지원한다. [일반 계정 할당량](https://developers.google.com/apps-script/guides/services/quotas)은 트리거 총 90분/일, URL fetch 20,000회/일이며 실제 트리거 런타임은 설치 후 확인해야 한다. [GitHub dispatch API](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event)는 Actions write를 요구하며, 최신 API의 200 응답과 구형 204를 처리한다.

**합리적 추정:** 외부 호출은 관측된 GitHub schedule 이벤트 생성 지연을 우회할 가능성이 높다. 수동 실행의 빠른 시작이 근거지만 향후 정시성은 보장하지 않는다. 코드의 짧은 매분 검사와 하루 몇 번의 외부 요청은 무료 할당량 안에 들어갈 것으로 예상하나 Google에서 실측 전이다.
**미확인:** Google 운영 권한 승인, 제한 토큰 발급·만료일, 실제 외부 호출, 강제 실패 시험 메일 발송·수신, 첫 외부 예약 오전/저녁 결과. 이 단계에서는 **B안 전환 완료라고 보고하지 않는다.**

**배포 검증 보완:** 준비 코드 [7bb4718](https://github.com/resina95-dev/nowon03-collector/commit/7bb47183d7e88b00b7dce0259c8147edf96dba52)의 [CI](https://github.com/resina95-dev/nowon03-collector/actions/runs/48502292454)는 Python 46개 + Node 12개 통과했다. 이후 실제 gzip 회귀 테스트 1개를 추가해 먼저 실패를 재현하고 수정 후 Node 13개 통과를 확인했다. 실제 Google 실행·이메일 배달과는 별도 검증이다.


## 15. 2026-12-10 17:32 KST B안 활성화 확인

**확인된 사실(근거):** 사용자가 GitHub fine-grained token을 발급받아 Google Apps Script 비공개 `GITHUB_TOKEN` 속성에 저장했다. 값은 이 문서·코드·로그에 기록하지 않았다. GitHub 설정 화면에서 확인한 범위는 `resina95-dev/nowon03-collector` 한 저장소, Actions 읽기·쓰기, Metadata 기본 읽기이며 만료일은 **2027-03-10**이다. Google Script Properties에 `ALERT_EMAIL`과 `TOKEN_EXPIRES_ON=2027-03-10`을 저장했다.

- [Apps Script 프로젝트](https://script.google.com/home/projects/1Wo-dReB_BosFE-4Dhw-tOdZKrljnqy8i6rp3usIccYxHk4mJMHHuxare/edit)의 외부 요청·메일 발송·자체 트리거 실행 권한이 승인되었다. `install`이 17:29:20에 완료되었고, 트리거 목록에서 **시간 기반 transitTick 1개**를 확인했다. 17:29:28 첫 트리거 실행도 완료되었다.
- `testFailureEmail`은 17:24:32 완료되었다. Gmail 수신함에 `[노원03] [시험] 수집 실패 알림`이 17:24 도착한 것을 확인했다. 첫 트리거는 당일 오전 응답 0건을 판정했고, Gmail에 `[노원03] 2026-12-10 morning 수집 부족`이 17:29 도착한 것을 확인했다. 정상 저녁 수집을 실패로 표기한 알림은 아니다.
- 첫 트리거 로그의 저녁 `first`는 `active_run_skipped`, 실행 ID [48500725285](https://github.com/resina95-dev/nowon03-collector/actions/runs/48500725285)다. 진행 중인 수동 수집을 중복 호출하지 않았다.
- 실제 GitHub POST 검증을 위해 `testExpiredDispatch`를 실행했다. 17:32:19 KST에 **전날 오전 날짜**로 `workflow_dispatch`를 보내 [48505547028](https://github.com/resina95-dev/nowon03-collector/actions/runs/48505547028) ID를 받았다. 17:32 조회 시 concurrency 때문에 pending이었다. 대상 창은 이미 끝났으므로 guard가 버스 API를 호출하지 않아야 한다. **실제 종료 로그는 아직 미확인.**
- 위 검증 후 `.github/workflows/collect.yml`의 GitHub `schedule` 두 개를 제거했다. `workflow_dispatch`는 유지한다. 시험용 Apps Script 함수는 저장소 `external/apps-script/Code.gs`에 반영했다. 진행 중인 오늘 저녁 실행은 기존 커밋으로 계속 수행한다.

**합리적 추정:** Google 예약의 첫 실행과 실제 dispatch POST가 각각 성공했으므로 GitHub `schedule` 이벤트 생성 지연을 우회하는 경로는 작동할 것으로 예상된다. 일별 정시 성공률은 아직 측정하지 않았다.
**미확인:** 첫 정규 외부 오전·저녁 호출의 예정 대비 시각·실제 수집량, 21:30 저녁 파일 검사와 알림 결과, 테스트 dispatch가 종료 후 건너뛰는지, 장기 토큰 만료 알림 및 Google 트리거 가용성.


<!-- window-run:48674632855 -->
### 2026-12-11 morning 실행 기록

**확인된 사실(근거):** [실행 48674632855](https://github.com/resina95-dev/nowon03-collector/actions/runs/48674632855), 원본 `data/2026-12-11.jsonl.gz`, 집계 `checks/2026-12-11-morning-run-48674632855.json`.

- 외부 호출 시각(전달받은 값): 2026-12-11T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-11T08:40:41+09:00; 실제 수집 시작: 2026-12-11T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,226,031 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:48738269156 -->
### 2026-12-11 evening 실행 기록

**확인된 사실(근거):** [실행 48738269156](https://github.com/resina95-dev/nowon03-collector/actions/runs/48738269156), 원본 `data/2026-12-11.jsonl.gz`, 집계 `checks/2026-12-11-evening-run-48738269156.json`.

- 외부 호출 시각(전달받은 값): 2026-12-11T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-11T16:40:39+09:00; 실제 수집 시작: 2026-12-11T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,877,948 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:48899811127 -->
### 2026-12-12 morning 실행 기록

**확인된 사실(근거):** [실행 48899811127](https://github.com/resina95-dev/nowon03-collector/actions/runs/48899811127), 원본 `data/2026-12-12.jsonl.gz`, 집계 `checks/2026-12-12-morning-run-48899811127.json`.

- 외부 호출 시각(전달받은 값): 2026-12-12T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-12T08:40:37+09:00; 실제 수집 시작: 2026-12-12T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 179, "api_error": 0, "transport_error": 1, "unknown": 0}, "nowon03_position": {"ok": 179, "api_error": 0, "transport_error": 1, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,165,193 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:48948188730 -->
### 2026-12-12 evening 실행 기록

**확인된 사실(근거):** [실행 48948188730](https://github.com/resina95-dev/nowon03-collector/actions/runs/48948188730), 원본 `data/2026-12-12.jsonl.gz`, 집계 `checks/2026-12-12-evening-run-48948188730.json`.

- 외부 호출 시각(전달받은 값): 2026-12-12T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-12T16:40:39+09:00; 실제 수집 시작: 2026-12-12T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,683,877 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49041440550 -->
### 2026-12-13 morning 실행 기록

**확인된 사실(근거):** [실행 49041440550](https://github.com/resina95-dev/nowon03-collector/actions/runs/49041440550), 원본 `data/2026-12-13.jsonl.gz`, 집계 `checks/2026-12-13-morning-run-49041440550.json`.

- 외부 호출 시각(전달받은 값): 2026-12-13T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-13T08:40:39+09:00; 실제 수집 시작: 2026-12-13T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,150,734 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49083021944 -->
### 2026-12-13 evening 실행 기록

**확인된 사실(근거):** [실행 49083021944](https://github.com/resina95-dev/nowon03-collector/actions/runs/49083021944), 원본 `data/2026-12-13.jsonl.gz`, 집계 `checks/2026-12-13-evening-run-49083021944.json`.

- 외부 호출 시각(전달받은 값): 2026-12-13T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-13T16:40:45+09:00; 실제 수집 시작: 2026-12-13T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,658,758 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49180150934 -->
### 2026-12-14 morning 실행 기록

**확인된 사실(근거):** [실행 49180150934](https://github.com/resina95-dev/nowon03-collector/actions/runs/49180150934), 원본 `data/2026-12-14.jsonl.gz`, 집계 `checks/2026-12-14-morning-run-49180150934.json`.

- 외부 호출 시각(전달받은 값): 2026-12-14T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-14T08:40:39+09:00; 실제 수집 시작: 2026-12-14T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,256,910 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49237222671 -->
### 2026-12-14 evening 실행 기록

**확인된 사실(근거):** [실행 49237222671](https://github.com/resina95-dev/nowon03-collector/actions/runs/49237222671), 원본 `data/2026-12-14.jsonl.gz`, 집계 `checks/2026-12-14-evening-run-49237222671.json`.

- 외부 호출 시각(전달받은 값): 2026-12-14T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-14T16:40:38+09:00; 실제 수집 시작: 2026-12-14T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,878,368 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49421688092 -->
### 2026-12-15 morning 실행 기록

**확인된 사실(근거):** [실행 49421688092](https://github.com/resina95-dev/nowon03-collector/actions/runs/49421688092), 원본 `data/2026-12-15.jsonl.gz`, 집계 `checks/2026-12-15-morning-run-49421688092.json`.

- 외부 호출 시각(전달받은 값): 2026-12-15T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-15T08:40:42+09:00; 실제 수집 시작: 2026-12-15T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,229,908 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49490092539 -->
### 2026-12-15 evening 실행 기록

**확인된 사실(근거):** [실행 49490092539](https://github.com/resina95-dev/nowon03-collector/actions/runs/49490092539), 원본 `data/2026-12-15.jsonl.gz`, 집계 `checks/2026-12-15-evening-run-49490092539.json`.

- 외부 호출 시각(전달받은 값): 2026-12-15T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-15T16:40:45+09:00; 실제 수집 시작: 2026-12-15T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,809,575 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49676068191 -->
### 2026-12-16 morning 실행 기록

**확인된 사실(근거):** [실행 49676068191](https://github.com/resina95-dev/nowon03-collector/actions/runs/49676068191), 원본 `data/2026-12-16.jsonl.gz`, 집계 `checks/2026-12-16-morning-run-49676068191.json`.

- 외부 호출 시각(전달받은 값): 2026-12-16T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-16T08:40:48+09:00; 실제 수집 시작: 2026-12-16T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,237,712 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49745898819 -->
### 2026-12-16 evening 실행 기록

**확인된 사실(근거):** [실행 49745898819](https://github.com/resina95-dev/nowon03-collector/actions/runs/49745898819), 원본 `data/2026-12-16.jsonl.gz`, 집계 `checks/2026-12-16-evening-run-49745898819.json`.

- 외부 호출 시각(전달받은 값): 2026-12-16T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-16T16:40:50+09:00; 실제 수집 시작: 2026-12-16T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,874,173 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:49933877360 -->
### 2026-12-17 morning 실행 기록

**확인된 사실(근거):** [실행 49933877360](https://github.com/resina95-dev/nowon03-collector/actions/runs/49933877360), 원본 `data/2026-12-17.jsonl.gz`, 집계 `checks/2026-12-17-morning-run-49933877360.json`.

- 외부 호출 시각(전달받은 값): 2026-12-17T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-17T08:40:40+09:00; 실제 수집 시작: 2026-12-17T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,243,582 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50002824549 -->
### 2026-12-17 evening 실행 기록

**확인된 사실(근거):** [실행 50002824549](https://github.com/resina95-dev/nowon03-collector/actions/runs/50002824549), 원본 `data/2026-12-17.jsonl.gz`, 집계 `checks/2026-12-17-evening-run-50002824549.json`.

- 외부 호출 시각(전달받은 값): 2026-12-17T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-17T16:40:49+09:00; 실제 수집 시작: 2026-12-17T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,890,385 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50185285229 -->
### 2026-12-18 morning 실행 기록

**확인된 사실(근거):** [실행 50185285229](https://github.com/resina95-dev/nowon03-collector/actions/runs/50185285229), 원본 `data/2026-12-18.jsonl.gz`, 집계 `checks/2026-12-18-morning-run-50185285229.json`.

- 외부 호출 시각(전달받은 값): 2026-12-18T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-18T08:40:44+09:00; 실제 수집 시작: 2026-12-18T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,239,512 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50250064558 -->
### 2026-12-18 evening 실행 기록

**확인된 사실(근거):** [실행 50250064558](https://github.com/resina95-dev/nowon03-collector/actions/runs/50250064558), 원본 `data/2026-12-18.jsonl.gz`, 집계 `checks/2026-12-18-evening-run-50250064558.json`.

- 외부 호출 시각(전달받은 값): 2026-12-18T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-18T16:40:45+09:00; 실제 수집 시작: 2026-12-18T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,868,484 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50412146264 -->
### 2026-12-19 morning 실행 기록

**확인된 사실(근거):** [실행 50412146264](https://github.com/resina95-dev/nowon03-collector/actions/runs/50412146264), 원본 `data/2026-12-19.jsonl.gz`, 집계 `checks/2026-12-19-morning-run-50412146264.json`.

- 외부 호출 시각(전달받은 값): 2026-12-19T08:40:30+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-19T08:40:52+09:00; 실제 수집 시작: 2026-12-19T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,169,891 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50461018532 -->
### 2026-12-19 evening 실행 기록

**확인된 사실(근거):** [실행 50461018532](https://github.com/resina95-dev/nowon03-collector/actions/runs/50461018532), 원본 `data/2026-12-19.jsonl.gz`, 집계 `checks/2026-12-19-evening-run-50461018532.json`.

- 외부 호출 시각(전달받은 값): 2026-12-19T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-19T16:40:47+09:00; 실제 수집 시작: 2026-12-19T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,685,165 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50554973553 -->
### 2026-12-20 morning 실행 기록

**확인된 사실(근거):** [실행 50554973553](https://github.com/resina95-dev/nowon03-collector/actions/runs/50554973553), 원본 `data/2026-12-20.jsonl.gz`, 집계 `checks/2026-12-20-morning-run-50554973553.json`.

- 외부 호출 시각(전달받은 값): 2026-12-20T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-20T08:40:47+09:00; 실제 수집 시작: 2026-12-20T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,154,418 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50597609115 -->
### 2026-12-20 evening 실행 기록

**확인된 사실(근거):** [실행 50597609115](https://github.com/resina95-dev/nowon03-collector/actions/runs/50597609115), 원본 `data/2026-12-20.jsonl.gz`, 집계 `checks/2026-12-20-evening-run-50597609115.json`.

- 외부 호출 시각(전달받은 값): 2026-12-20T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-20T16:40:47+09:00; 실제 수집 시작: 2026-12-20T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,663,969 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50696032439 -->
### 2026-12-21 morning 실행 기록

**확인된 사실(근거):** [실행 50696032439](https://github.com/resina95-dev/nowon03-collector/actions/runs/50696032439), 원본 `data/2026-12-21.jsonl.gz`, 집계 `checks/2026-12-21-morning-run-50696032439.json`.

- 외부 호출 시각(전달받은 값): 2026-12-21T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-21T08:40:48+09:00; 실제 수집 시작: 2026-12-21T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,230,087 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50753238093 -->
### 2026-12-21 evening 실행 기록

**확인된 사실(근거):** [실행 50753238093](https://github.com/resina95-dev/nowon03-collector/actions/runs/50753238093), 원본 `data/2026-12-21.jsonl.gz`, 집계 `checks/2026-12-21-evening-run-50753238093.json`.

- 외부 호출 시각(전달받은 값): 2026-12-21T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-21T16:40:55+09:00; 실제 수집 시작: 2026-12-21T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,866,361 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:50927426161 -->
### 2026-12-22 morning 실행 기록

**확인된 사실(근거):** [실행 50927426161](https://github.com/resina95-dev/nowon03-collector/actions/runs/50927426161), 원본 `data/2026-12-22.jsonl.gz`, 집계 `checks/2026-12-22-morning-run-50927426161.json`.

- 외부 호출 시각(전달받은 값): 2026-12-22T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-22T08:40:46+09:00; 실제 수집 시작: 2026-12-22T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,235,670 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51002511229 -->
### 2026-12-22 evening 실행 기록

**확인된 사실(근거):** [실행 51002511229](https://github.com/resina95-dev/nowon03-collector/actions/runs/51002511229), 원본 `data/2026-12-22.jsonl.gz`, 집계 `checks/2026-12-22-evening-run-51002511229.json`.

- 외부 호출 시각(전달받은 값): 2026-12-22T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-22T16:40:46+09:00; 실제 수집 시작: 2026-12-22T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,871,627 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51200019253 -->
### 2026-12-23 morning 실행 기록

**확인된 사실(근거):** [실행 51200019253](https://github.com/resina95-dev/nowon03-collector/actions/runs/51200019253), 원본 `data/2026-12-23.jsonl.gz`, 집계 `checks/2026-12-23-morning-run-51200019253.json`.

- 외부 호출 시각(전달받은 값): 2026-12-23T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-23T08:40:46+09:00; 실제 수집 시작: 2026-12-23T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,219,123 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51278294417 -->
### 2026-12-23 evening 실행 기록

**확인된 사실(근거):** [실행 51278294417](https://github.com/resina95-dev/nowon03-collector/actions/runs/51278294417), 원본 `data/2026-12-23.jsonl.gz`, 집계 `checks/2026-12-23-evening-run-51278294417.json`.

- 외부 호출 시각(전달받은 값): 2026-12-23T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-23T16:40:46+09:00; 실제 수집 시작: 2026-12-23T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,862,861 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51465640932 -->
### 2026-12-24 morning 실행 기록

**확인된 사실(근거):** [실행 51465640932](https://github.com/resina95-dev/nowon03-collector/actions/runs/51465640932), 원본 `data/2026-12-24.jsonl.gz`, 집계 `checks/2026-12-24-morning-run-51465640932.json`.

- 외부 호출 시각(전달받은 값): 2026-12-24T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-24T08:41:04+09:00; 실제 수집 시작: 2026-12-24T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,231,502 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51538048363 -->
### 2026-12-24 evening 실행 기록

**확인된 사실(근거):** [실행 51538048363](https://github.com/resina95-dev/nowon03-collector/actions/runs/51538048363), 원본 `data/2026-12-24.jsonl.gz`, 집계 `checks/2026-12-24-evening-run-51538048363.json`.

- 외부 호출 시각(전달받은 값): 2026-12-24T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-24T16:40:44+09:00; 실제 수집 시작: 2026-12-24T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,876,320 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51687954808 -->
### 2026-12-25 morning 실행 기록

**확인된 사실(근거):** [실행 51687954808](https://github.com/resina95-dev/nowon03-collector/actions/runs/51687954808), 원본 `data/2026-12-25.jsonl.gz`, 집계 `checks/2026-12-25-morning-run-51687954808.json`.

- 외부 호출 시각(전달받은 값): 2026-12-25T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-25T08:40:43+09:00; 실제 수집 시작: 2026-12-25T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,149,346 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51749111349 -->
### 2026-12-25 evening 실행 기록

**확인된 사실(근거):** [실행 51749111349](https://github.com/resina95-dev/nowon03-collector/actions/runs/51749111349), 원본 `data/2026-12-25.jsonl.gz`, 집계 `checks/2026-12-25-evening-run-51749111349.json`.

- 외부 호출 시각(전달받은 값): 2026-12-25T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-25T16:40:43+09:00; 실제 수집 시작: 2026-12-25T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,649,462 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51865641557 -->
### 2026-12-26 morning 실행 기록

**확인된 사실(근거):** [실행 51865641557](https://github.com/resina95-dev/nowon03-collector/actions/runs/51865641557), 원본 `data/2026-12-26.jsonl.gz`, 집계 `checks/2026-12-26-morning-run-51865641557.json`.

- 외부 호출 시각(전달받은 값): 2026-12-26T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-26T08:40:42+09:00; 실제 수집 시작: 2026-12-26T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,156,122 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:51916826392 -->
### 2026-12-26 evening 실행 기록

**확인된 사실(근거):** [실행 51916826392](https://github.com/resina95-dev/nowon03-collector/actions/runs/51916826392), 원본 `data/2026-12-26.jsonl.gz`, 집계 `checks/2026-12-26-evening-run-51916826392.json`.

- 외부 호출 시각(전달받은 값): 2026-12-26T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-26T16:40:46+09:00; 실제 수집 시작: 2026-12-26T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,660,624 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52026324754 -->
### 2026-12-27 morning 실행 기록

**확인된 사실(근거):** [실행 52026324754](https://github.com/resina95-dev/nowon03-collector/actions/runs/52026324754), 원본 `data/2026-12-27.jsonl.gz`, 집계 `checks/2026-12-27-morning-run-52026324754.json`.

- 외부 호출 시각(전달받은 값): 2026-12-27T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-27T08:40:45+09:00; 실제 수집 시작: 2026-12-27T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,158,445 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52076401631 -->
### 2026-12-27 evening 실행 기록

**확인된 사실(근거):** [실행 52076401631](https://github.com/resina95-dev/nowon03-collector/actions/runs/52076401631), 원본 `data/2026-12-27.jsonl.gz`, 집계 `checks/2026-12-27-evening-run-52076401631.json`.

- 외부 호출 시각(전달받은 값): 2026-12-27T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-27T16:40:48+09:00; 실제 수집 시작: 2026-12-27T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 5, "nowon03_arrival": 5}`; API 상태: `{"nowon03_arrival": {"ok": 0, "api_error": 0, "transport_error": 5, "unknown": 0}, "nowon03_position": {"ok": 0, "api_error": 0, "transport_error": 5, "unknown": 0}}`
- 종료 이유: ten_consecutive_failures; 당일 파일 크기: 1,162,943 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52189539526 -->
### 2026-12-28 morning 실행 기록

**확인된 사실(근거):** [실행 52189539526](https://github.com/resina95-dev/nowon03-collector/actions/runs/52189539526), 원본 `data/2026-12-28.jsonl.gz`, 집계 `checks/2026-12-28-morning-run-52189539526.json`.

- 외부 호출 시각(전달받은 값): 2026-12-28T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-28T08:40:45+09:00; 실제 수집 시작: 2026-12-28T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,240,645 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52249819994 -->
### 2026-12-28 evening 실행 기록

**확인된 사실(근거):** [실행 52249819994](https://github.com/resina95-dev/nowon03-collector/actions/runs/52249819994), 원본 `data/2026-12-28.jsonl.gz`, 집계 `checks/2026-12-28-evening-run-52249819994.json`.

- 외부 호출 시각(전달받은 값): 2026-12-28T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-28T16:40:46+09:00; 실제 수집 시작: 2026-12-28T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,875,302 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52410281985 -->
### 2026-12-29 morning 실행 기록

**확인된 사실(근거):** [실행 52410281985](https://github.com/resina95-dev/nowon03-collector/actions/runs/52410281985), 원본 `data/2026-12-29.jsonl.gz`, 집계 `checks/2026-12-29-morning-run-52410281985.json`.

- 외부 호출 시각(전달받은 값): 2026-12-29T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-29T08:40:44+09:00; 실제 수집 시작: 2026-12-29T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,215,728 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52474776239 -->
### 2026-12-29 evening 실행 기록

**확인된 사실(근거):** [실행 52474776239](https://github.com/resina95-dev/nowon03-collector/actions/runs/52474776239), 원본 `data/2026-12-29.jsonl.gz`, 집계 `checks/2026-12-29-evening-run-52474776239.json`.

- 외부 호출 시각(전달받은 값): 2026-12-29T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-29T16:40:47+09:00; 실제 수집 시작: 2026-12-29T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,858,198 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52638784274 -->
### 2026-12-30 morning 실행 기록

**확인된 사실(근거):** [실행 52638784274](https://github.com/resina95-dev/nowon03-collector/actions/runs/52638784274), 원본 `data/2026-12-30.jsonl.gz`, 집계 `checks/2026-12-30-morning-run-52638784274.json`.

- 외부 호출 시각(전달받은 값): 2026-12-30T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-30T08:40:45+09:00; 실제 수집 시작: 2026-12-30T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 179, "api_error": 0, "transport_error": 1, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,223,955 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52704940834 -->
### 2026-12-30 evening 실행 기록

**확인된 사실(근거):** [실행 52704940834](https://github.com/resina95-dev/nowon03-collector/actions/runs/52704940834), 원본 `data/2026-12-30.jsonl.gz`, 집계 `checks/2026-12-30-evening-run-52704940834.json`.

- 외부 호출 시각(전달받은 값): 2026-12-30T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-30T16:40:48+09:00; 실제 수집 시작: 2026-12-30T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,860,154 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52863897244 -->
### 2026-12-31 morning 실행 기록

**확인된 사실(근거):** [실행 52863897244](https://github.com/resina95-dev/nowon03-collector/actions/runs/52863897244), 원본 `data/2026-12-31.jsonl.gz`, 집계 `checks/2026-12-31-morning-run-52863897244.json`.

- 외부 호출 시각(전달받은 값): 2026-12-31T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-31T08:40:48+09:00; 실제 수집 시작: 2026-12-31T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,232,854 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:52925197425 -->
### 2026-12-31 evening 실행 기록

**확인된 사실(근거):** [실행 52925197425](https://github.com/resina95-dev/nowon03-collector/actions/runs/52925197425), 원본 `data/2026-12-31.jsonl.gz`, 집계 `checks/2026-12-31-evening-run-52925197425.json`.

- 외부 호출 시각(전달받은 값): 2026-12-31T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2026-12-31T16:40:40+09:00; 실제 수집 시작: 2026-12-31T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,874,551 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:53056851659 -->
### 2027-01-01 morning 실행 기록

**확인된 사실(근거):** [실행 53056851659](https://github.com/resina95-dev/nowon03-collector/actions/runs/53056851659), 원본 `data/2027-01-01.jsonl.gz`, 집계 `checks/2027-01-01-morning-run-53056851659.json`.

- 외부 호출 시각(전달받은 값): 2027-01-01T08:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2027-01-01T08:40:40+09:00; 실제 수집 시작: 2027-01-01T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,190,141 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:53108223858 -->
### 2027-01-01 evening 실행 기록

**확인된 사실(근거):** [실행 53108223858](https://github.com/resina95-dev/nowon03-collector/actions/runs/53108223858), 원본 `data/2027-01-01.jsonl.gz`, 집계 `checks/2027-01-01-evening-run-53108223858.json`.

- 외부 호출 시각(전달받은 값): 2027-01-01T16:40:28+09:00; 호출 차수: first
- 수집기 실행 시각: 2027-01-01T16:40:41+09:00; 실제 수집 시작: 2027-01-01T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,776,632 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:53217710041 -->
### 2027-01-02 morning 실행 기록

**확인된 사실(근거):** [실행 53217710041](https://github.com/resina95-dev/nowon03-collector/actions/runs/53217710041), 원본 `data/2027-01-02.jsonl.gz`, 집계 `checks/2027-01-02-morning-run-53217710041.json`.

- 외부 호출 시각(전달받은 값): 2027-01-02T08:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2027-01-02T08:40:42+09:00; 실제 수집 시작: 2027-01-02T09:00:00+09:00
- 응답 레코드: `{"nowon03_position": 180, "nowon03_arrival": 180}`; API 상태: `{"nowon03_arrival": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 180, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 1,194,486 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.


<!-- window-run:53267467156 -->
### 2027-01-02 evening 실행 기록

**확인된 사실(근거):** [실행 53267467156](https://github.com/resina95-dev/nowon03-collector/actions/runs/53267467156), 원본 `data/2027-01-02.jsonl.gz`, 집계 `checks/2027-01-02-evening-run-53267467156.json`.

- 외부 호출 시각(전달받은 값): 2027-01-02T16:40:29+09:00; 호출 차수: first
- 수집기 실행 시각: 2027-01-02T16:40:42+09:00; 실제 수집 시작: 2027-01-02T17:00:00+09:00
- 응답 레코드: `{"nowon03_position": 240, "nowon03_arrival": 240}`; API 상태: `{"nowon03_arrival": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}, "nowon03_position": {"ok": 240, "api_error": 0, "transport_error": 0, "unknown": 0}}`
- 종료 이유: completed; 당일 파일 크기: 2,787,731 B (해당 창만의 크기가 아님).

**추정:** 없음. 호출 시각은 외부 입력이며 GitHub가 검증한 예약 시각이 아니다.
**미확인:** 이 기록을 생성하는 시점에는 이후 커밋·push 성공과 이메일 배달을 확인하지 않았다. 외부 감시기가 저장소 파일을 별도로 검사한다.
