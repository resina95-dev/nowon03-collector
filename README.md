# 노원03 원본 데이터 수집기

노원03 도착·차량 위치 응답을 수집·저장합니다. 화면이나 출발 추정 모델은 만들지 않습니다.
사용자가 요청한 최초 수집 검증(차량 ID 재관측 대조)은 별도 후처리로 실행합니다.

## 현재 운영 설정

2026-12-08 소유자 요청에 따라 **노원03 도착·위치 두 API의 예약 수집을 활성화**했습니다.
오전·저녁 모든 활성 API의 간격은 **60초**입니다. 평일·주말 매일 실행합니다.

| window_id | 예약(KST) | 수집(KST) | 도착 / 위치 호출 수 |
| --- | --- | --- | ---: |
| morning | 08:20 | 09:00–12:00 | 각 180회 |
| evening | 16:20 | 17:00–21:00 | 각 240회 |

운영 점검·실제 실행 이력·결함 재현·예약 방식 비교는 [docs/STATUS.md](docs/STATUS.md)에 기록합니다.
`config.json.windows`에서 창별 시작·종료 시각과 서비스별 간격을 설정합니다.
예약 cron을 바꾸면 workflow와 `windows.*.schedule_utc`를 함께 바꿔야 합니다. 알 수 없는 cron은 실행을 거부합니다.
예약 지연 시 즉시 시작하고 실제 시작 시각을 기록합니다. GitHub 예약은 지연·누락될 수 있어 정시 실행 보장은 아닙니다.
[GitHub 예약 실행 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

- `config.json`의 `enabled_services`: `bus_arrival`, `bus_position`만 활성.
- 정류소·지하철은 비활성. 이 서비스의 승인·키·한도가 없어도 핵심 두 API 수집은 실행됩니다.
- 키는 GitHub Actions Secret `DATA_GO_KR_SERVICE_KEY`에 등록됨. 코드·로그에 키를 쓰지 않습니다.
- 일별 파일: `data/YYYY-MM-DD.jsonl.gz`. 사전 시험: `samples/YYYY-MM-DD.jsonl.gz`.
- 기존 `samples/2026-12.jsonl`은 이전 schema 1 증거로 그대로 보존합니다.
- 새 저장 방식 [실제 러너 시험](https://github.com/resina95-dev/nowon03-collector/actions/runs/48003881741)은 2026-12-08 15:38:29 KST 실행해 성공했습니다. 도착·위치 각각 `ok=1`, API/통신 오류·미확인 각 0이며, 원본 SHA-256 복원과 gzip 파일 커밋을 확인했습니다.
- 이전 버전 자동 테스트 18개가 로컬 및 [GitHub CI](https://github.com/resina95-dev/nowon03-collector/actions/runs/48003688165)에서 통과했습니다. 워크플로 `active`, Repository/Environment 변수 없음도 확인했습니다.
- 두 창 버전은 테스트 **27개**가 로컬 및 [CI](https://github.com/resina95-dev/nowon03-collector/actions/runs/48006332773)에서 통과했습니다. [실제 두 API 시험](https://github.com/resina95-dev/nowon03-collector/actions/runs/48006604391)도 성공했고, schema 3의 `window_id=probe`, 일일 계획 840회, 원본 해시 복원과 gzip 커밋을 확인했습니다. 오전·저녁 전체 시간 창은 가상 시계로 검증했으며 실제 첫 저녁 관측 결과는 아직 없습니다.
- 일시 중지는 Actions Variable `COLLECTION_DISABLED=true`; 재개는 제거 또는 `false`.
- 수동 시험은 Actions → Transit collector → Run workflow → `probe` (활성 서비스 각 1회), `smoke` (5분, 각 5회).
- 정규 창 수동 실행은 `collect`, `window_id`, `window_date=YYYY-MM-DD`를 지정합니다. 창 종료 후 또는 시작보다 40분 넘게 이르면 수집하지 않습니다.
- `discover`는 별도 승인된 노선·정류소 검색 API와 지하철 키가 필요합니다. 일상 운영에는 사용하지 않습니다.

## 호출 한도와 실패 기록

도착 420회 + 위치 420회 = 하루 **840회**입니다. 계정 상세 화면에서 각 기능 1,000회/일을 확인했으나,
서비스 간 합산 여부를 확정하지 않고 **두 API를 합쳐 1,000회 버킷, 여유 20회**로 보수적으로 제한합니다.
다른 프로그램이나 수동 시험이 같은 키를 사용한 횟수는 알 수 없으므로 별도로 고려해야 합니다.
비활성 서비스의 미확인 한도는 시작을 막지 않습니다. 서비스를 추가하면 `verified_services`와 해당 버킷 한도를 함께 검증해야 합니다.
실행 전에 **오전·저녁 전체 설정**을 합산해 한도와 여유를 검사합니다. 현재는 840 + 20 = 860 ≤ 1,000입니다.
지연으로 실제 호출 수가 줄어들더라도 계획은 전체 창 기준으로 계산합니다. 창 길이가 간격으로 나누어떨어지지 않으면 올림합니다.
한도 초과, 잘못된 간격, 겹치는 창은 요청 전 거부하며 간격을 임의로 변경하지 않습니다.

`run_end.api_response_counts`에 API별 `ok`, `api_error`, `transport_error`, `unknown`을 기록합니다.
버스는 `msgHeader/headerCd`가 0이면 정상, 그 외 코드는 API 오류입니다. 코드가 없거나 읽을 수 없으면 `unknown`입니다.
HTTP 오류/통신 실패/키 반사로 본문 보류한 경우는 `transport_error`입니다. 분류는 원본 본문을 수정하지 않습니다.
향후 지하철을 켜면 `errorMessage.code=INFO-000`을 정상으로 셉니다.
정상 처리 코드는 차량이나 항목이 반드시 존재한다는 뜻이 아닙니다.

연속 10회 **통신/HTTP 실패**면 종료합니다. HTTP 200 내부의 API 오류는 집계하되 이 종료 조건에는 합산하지 않습니다.
API 오류를 발견했다고 원본을 버리거나 요청을 즉시 재시도하지 않습니다.
예약 실행 종료 후 Actions 요약에도 응답 건수를 표시합니다.
종료·취소·파일 시스템 오류는 연속 실패 조건과 별개입니다.

## 원본 보존 및 일별 gzip 저장

schema 3 레코드는 KST 초 단위 수집·수신 시각, API 종류, 요청의 비밀값 아닌 인자, HTTP 상태,
원본 크기·SHA-256, `body` 문자열, `body_encoding`, **`window_id`**를 담습니다.
시작·응답·종료 등 모든 레코드에 창 구분이 있으며 사전 시험은 `probe`입니다.
UTF-8 본문은 공백·줄바꿈·태그를 유지한 문자열입니다. UTF-8이 아닌 예외 응답은 `latin-1`로 가역 저장합니다.
Base64는 사용하지 않습니다. JSON 문자열 이스케이프와 gzip은 가역적이며 본문을 정규화하지 않습니다.
키가 서버 본문에 반사되면 공개하지 않고 `body=null`, `secret_reflected_body_withheld`를 남깁니다.

각 JSONL 레코드를 gzip level 6으로 압축해 같은 날짜 파일에 이어 씁니다(연결된 gzip 멤버).
매번 완결된 멤버를 쓰고 fsync하여 중간 저장을 보존합니다. Python gzip 등 표준 리더는 연결된 멤버 전체를 읽습니다.
오전·저녁은 같은 날짜 파일에 이어 씁니다. 날짜가 바뀌면 파일도 바뀝니다. 런의 시작·수집 시작·종료 사건은 같은 형식에 기록합니다.
본문 복원 및 해시 검증:

```python
import gzip, hashlib, json
with gzip.open('data/2026-12-09.jsonl.gz', 'rt', encoding='utf-8') as source:
    for line in source:
        row = json.loads(line)
        if row.get('record_type') == 'response' and row.get('body') is not None:
            raw = row['body'].encode(row['body_encoding'])
            assert hashlib.sha256(raw).hexdigest() == row['body_sha256']
```

## 실제 표본 압축 측정

변경 전 저장한 2026-12-08 15:17:50 KST 표본(실행 `48001043428`)을 새 저장 방식으로 실측했습니다.
`python measure_storage.py`로 재현할 수 있으며, 압축 해제 후 원본 바이트 일치도 검사합니다.

| 범위 | 원본 본문 | 문자열 JSONL·메타데이터 포함 | gzip 저장 |
| --- | ---: | ---: | ---: |
| 도착 표본 1개 | 91,619 B | 92,199 B | 5,569 B |
| 위치 표본 1개 | 4,546 B | 5,126 B | 1,347 B |
| 하루 420쌍으로 외삽 | 40,389,300 B | 40,876,500 B | 2,904,720 B (약 2.90 MB) |
| 31일로 외삽 | 1,252,068,300 B | 1,267,171,500 B | 90,046,320 B (약 90.05 MB) |

압축 저장 크기는 이 표본의 원본 대비 약 7.19%입니다. **하루/월 전체를 실제 수집한 크기가 아니라 표본 한 쌍의 외삽**입니다.
런 사건·향후 추가 서비스·Git 이력 비용은 제외했으며 시간대별 값과 차량 수에 따라 달라집니다.
동일 응답을 하루치 복제해 과도한 중복 압축 효과를 계산하지 않고, 실제 구현과 같은 레코드별 압축 크기를 합산했습니다.

GitHub의 [저장소 크기 권장](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)은
가능하면 1GB 미만, 5GB 미만을 강하게 권장한다는 내용이며, 1GB가 업로드 차단선이라는 뜻은 아닙니다.
분할만으로 누적 용량 문제는 해결되지 않습니다. 일별 압축으로 월별 파일을 매일 다시 커밋하는 문제도 피합니다.
누적 저장량은 계속 늘어나므로 장기 운영 시 별도 보관 정책을 검토해야 합니다.
100MiB 이상 파일은 커밋 전에 막고 artifact로 보존합니다. 현재 표본에서 일별 파일이 작다는 것이 모든 미래 응답의 크기를 보장하지는 않습니다.

## 실행·보존

cron `20 23 * * *`(UTC)은 08:20 KST, `20 7 * * *`는 16:20 KST입니다.
실행이 늦어져도 발생시킨 cron으로 창을 결정합니다. 오전 실행이 저녁 시간에 도착해도 저녁 창으로 바꾸지 않습니다.
각 창 시작까지 기다리고, 창 종료부터 새 요청을 보내지 않습니다. 종료 이후 시작하면 조회·run_start 저장 없이 종료하며 사유는 Actions 로그에 남깁니다. 예약 날짜는 실행 시점 이전의 가장 최근 해당 일일 cron으로 계산합니다. 원래 이벤트 날짜를 복원한 값은 아닙니다. 사전 대기는 최대 40분입니다.
러너 제한 시간은 **310분**으로, 저녁 대기 40분 + 수집 240분 + 저장 여유를 포함합니다.
대상별 병렬 요청, 요청 제한 10초(종료 직전 단축), 누락 슬롯을 몰아서 재호출하지 않는 방식입니다.
**같은 KST 날짜＋같은 window_id**의 요청 결과(`response`) 또는 `run_end.calls>0`가 있으면 재실행을 건너뜁니다. 대기·응답 0건으로 끝난 실행은 같은 창 재시도를 막지 않습니다.
오전이 끝나도 저녁은 실행되며, 중도 실패한 같은 창을 자동 재수집하지 않습니다. 이전 버전의 창 구분 없는 수집 기록은 오전으로 취급합니다.
파일 보존·커밋은 수집 단계 실패 후에도 실행하지만 러너 강제 종료에서는 보장하지 못합니다.
커밋 전에 Actions artifact를 남기며 보존 기간은 7일입니다. rebase 충돌이나 push 실패 시 artifact를 확인해야 합니다.

## 첫 수집 후 차량 ID 검증

첫 실제 **오전** 수집 뒤 `check_reappearance.py --first-only --window-id morning`을 실행해 `checks/YYYY-MM-DD-morning.json`에 남깁니다. 저녁 기록은 섞지 않습니다.
원본 수집은 종료된 상태이고, 이 검증은 원본 파일을 수정하지 않습니다. 추가 API 호출도 없습니다.

1. 도착 응답의 `arsId=11283`, `staOrd=42`에서 0이 아닌 `vehId1/2`를 기록합니다. 순번 1은 제외합니다.
2. 그 뒤 같은 차량 ID가 위치 응답의 `sectOrd=1 또는 2`에서 처음 관측되는 기록을 찾습니다.
3. 가장 최근 종점 도착정보 관측 시각부터의 차이, 그 관측 시각에 `traTime1/2`를 더한 예측 시각부터의 차이를 초로 남깁니다.
4. 직전 위치 관측·API 제공시각·원본 SHA-256도 함께 남겨 추적할 수 있게 합니다.

이는 관측 사이의 차이입니다. **실제 기점 도착·출발 시각이나 대기 시간으로 확정하지 않습니다.**
첫 관측 전에 이미 기점 구간에 있었는지 모르는 경우, 관측 공백, 60초 해상도와 API 지연도 고려해야 합니다.
미일치 차량도 목록으로 남기며, 재관측이 없다고 차량이 없었다고 단정하지 않습니다.
첫 검사에 자료가 부족하면 다음 예약일 다시 검사합니다. 두 종류 응답이 있는 첫 검사 결과가 저장되면 자동 대조는 반복하지 않습니다.
실제 첫 3시간 수집과 그 결과는 아직 미래이며, 현재는 코드와 합성 검증만 준비했습니다.

## 매일 저녁 수집의 붕어방 관측·dataTm 검증

매일 저녁 종료 후 `check_evening.py --date YYYY-MM-DD`가 `checks/YYYY-MM-DD-evening.json`과 아래 README 영역을 작성합니다.
추가 API 호출 없이 **저녁 원본만** 읽습니다. 오전의 첫 검사 완료 여부와 별도로 실행합니다.

- 같은 `vehId`가 인접한 위치 응답에서 보이는지 확인하고, `sectionId`와 `sectOrd`가 모두 같은 쌍을 별도로 기록합니다.
- `dataTm`이 증가·반복·역행·판독 불가인지 구분하고, 앞뒤 원천 시각과 수집 시각, 좌표, 원본 해시를 보존합니다.
- 중간 호출 실패, 차량 누락, 수집 간격의 1.5배(현재 90초)를 넘는 관측 공백은 연속 관측으로 잇지 않습니다.
- 양의 `dataTm` 간격의 최솟값·중앙값·분포를 **관측 기반 갱신 간격 추정**으로 남깁니다.
  60초마다 조회하므로 그 사이의 여러 갱신을 놓칠 수 있습니다. 이 통계로 실제 원천 갱신 주기를 단정하지 않습니다.
- 같은 구간에서도 움직일 수 있으므로 정차·체류는 판정하지 않습니다. `stopFlag`는 원본에만 보존하고 판정에 사용하지 않습니다.
- 붕어방: 사용자 지정 `stId=110900138`, 위치 `sectOrd=13·29`를 별도로 집계합니다. [저장된 도착 응답](https://github.com/resina95-dev/nowon03-collector/blob/e04154bb5fb756e6998c8877cf13fc1e8892135d/samples/2026-12-09.jsonl.gz)의 14:23:00 표본에서도 stId·이름·staOrd 13/29·ARS 11935를 확인했습니다. 도착의 staOrd와 위치의 sectOrd를 같은 필드로 부르지 않습니다.
- 구간별·차량별 사례 수, 2회 이상 표본 사례 수, 관측 시간 합계·최대값, dataTm 증가 사례 수를 집계합니다. 시간은 첫 관측부터 마지막 관측까지이며 실제 정차 시간을 뜻하지 않습니다.
- 사례마다 dataTm 증가/동일/역행/판독 불가, 입장·퇴장 관측 여부, 이후 최대 3개 다른 구간 순번과 해당 시각·해시를 보존합니다. 13→14→15 같은 순번 경로와 증감 방향을 기록하며 지리적 방향이나 회차를 단정하지 않습니다.
- 요청 실패, 차량 누락, 중복 차량 항목, 서로 다른 실행, 90초 초과 공백은 관측을 이어 붙이지 않습니다. 공백 이후의 재관측 경로에는 연속성이 없음을 표시합니다. stopFlag는 사용하지 않습니다.
- 이 검사는 매일 저녁 반복하며 날짜별 JSON을 보존합니다. README에는 최근 검사 결과를 표시합니다. 표본이 없으면 관측 없음으로 기록하며 실제 차량 체류가 없었다고 단정하지 않습니다.

<!-- evening-observation:start -->
붕어방 stId 110900138 / 위치 sectOrd 13·29의 매일 저녁 집계를 설정했습니다.
오늘 저녁 결과는 아직 없습니다. 앞선 새벽 실행은 API 응답 0건이었으므로 실제 체류 사례로 집계하지 않습니다.
저녁 종료 후 차량별 관측 시간, dataTm 상태, 이후 구간 순서가 이 영역에 기록됩니다.
<!-- evening-observation:end -->

## 부가 API와 출처

정류소(다른 버스 비교)와 청구역 지하철(검증)은 선택 수집 대상입니다. 현재 둘 다 꺼져 있습니다.
정류소 신청서는 준비했으나 제출·승인은 아직 완료되지 않았습니다. 지하철은 서울시 로그인 및 전용 인증키가 필요합니다.
추가하려면 서비스 승인/키/표본/한도를 확인한 뒤 `enabled_services`와 `verified_services`에 넣습니다.
지하철 Secret 이름은 `SEOUL_SUBWAY_API_KEY`입니다. 이 준비는 핵심 수집을 막지 않습니다.

본 저장소는 서울특별시가 제공한 2026년 실시간 버스 도착·위치 공공데이터를 이용합니다.
제공처와 서비스 링크는 아래 표에 표시합니다. 서울특별시의 공식 서비스 또는 후원 사업이 아닙니다.
[정류소 서비스](https://www.data.go.kr/data/15000303/openapi.do)의 공공누리 제1유형 링크와
[이용약관 본문](https://www.kogl.or.kr/info/licenseType1.do)을 2026-12-08 확인했습니다.
출처와 가능한 원문 링크 표시, 후원관계 오인 금지, 저작인격권 존중, 정확성·지속 제공에 대한 면책,
조건 위반 시 이용허락 종료가 명시돼 있습니다. 제3자 권리의 별도 ‘저작자표시’ 안내 링크는 접근 오류로 본문을 확인하지 못했습니다.

## 공식 API 및 수집 대상

### 공식 파일에서 확인한 수집 대상

[서울시 버스 노선 정보 조회](https://data.seoul.go.kr/dataList/OA-1095/F/1/datasetView.do)의
`서울시버스노선별정류소정보(20261102).xlsx` (게시 2026-11-24, 다운로드 2026-12-08)를 읽었습니다.
파일의 `Data` 시트에서 확인한 값은 다음과 같습니다. 기준일 이후 변경 가능성은 실시간 표본으로 대조합니다.

| 파일 행 | 노선 ID | 노선명 | 순번 | 내부 정류소 ID | ARS 번호 | 정류소명 |
| --- | --- | --- | ---: | --- | --- | --- |
| 284 | 110900005 | 노원03 | 1 | 110000183 | 11283 | 석계역1번출구.A |
| 894 | 110900005 | 노원03 | 2 | 107000057 | 08147 | 석계역4번출구 |

같은 파일의 24825행은 첫 정류장이 마지막 42번 순번으로 다시 등장하는 것도 보여줍니다.
도착 응답을 보관할 때 이 두 순번을 합치거나 출발로 자동 판정하지 않습니다.

### 엔드포인트

공식 문서를 확인한 날짜: 2026-12-08. 문서의 URL은 HTTP로 표기되어 있습니다.
현재 인증키를 사용하는 수집 코드는 버스는 공식 **HTTP**, 지하철은 **HTTPS**를 사용합니다.
최초 GitHub 러너 시험에서 버스 HTTPS 연결은 5초 후 시간 초과됐습니다.
이는 HTTPS 미지원이나 해외 IP 차단을 확정하는 증거는 아닙니다.
공식 버스 HTTP 주소에서는 인증키가 전송 구간에서 암호화되지 않으며, GitHub Secrets 보관 암호화와는 별개입니다.
2026-12-08 저장소 소유자가 전송 구간이 암호화되지 않음을 확인하고 공식 HTTP를 통한 버스 조회를 명시적으로 승인했습니다.
연결 진단은 키 없이 두 프로토콜을 비교합니다.
프로토콜을 자동 전환하거나 TLS 인증서 검증을 끄지는 않습니다.

| 수집 대상 | 공식 서비스·경로 | 비밀값 외 요청 인자 |
| --- | --- | --- |
| 노원03 전체 정류소 도착정보 | [버스도착정보조회](https://www.data.go.kr/data/15000314/openapi.do), `ws.bus.go.kr/api/rest/arrive/getArrInfoByRouteAll` | `busRouteId` |
| 노원03 차량 위치 | [버스위치정보조회](https://www.data.go.kr/data/15000332/openapi.do), `ws.bus.go.kr/api/rest/buspos/getBusPosByRtid` | `busRouteId` |
| 석계역 두 정류장 전체 도착정보 | [정류소정보조회](https://www.data.go.kr/data/15000303/openapi.do), `ws.bus.go.kr/api/rest/stationinfo/getStationByUid` | 정류장마다 `arsId` |
| 청구역 실시간 도착정보 | [서울시 지하철 실시간 도착정보](https://data.seoul.go.kr/dataList/OA-12764/A/1/datasetView.do), `swopenapi.seoul.go.kr/api/subway/{key}/json/realtimeStationArrival/0/100/청구` | 역명 `청구`, 응답 전체 보존 |

공식 ID 확인용 [노선정보조회](https://www.data.go.kr/data/15000193/openapi.do):
`busRouteInfo/getBusRouteList?strSrch=노원03`,
`busRouteInfo/getStaionByRoute?busRouteId=...` (경로의 `Staion`은 공식 표기입니다).
정류소 검색은 `stationinfo/getStationByName?stSrch=석계역`입니다.
공식 API 응답을 사람이 검토해 설정값을 확정하며 수집기가 응답을 파싱해 ID를 자동 선택하지 않습니다.

청구역은 역명으로 한 번에 요청합니다. 본문에서 5호선(1005)·6호선(1006)을 분리하거나 필터링하지 않습니다.
요청 범위 0–100이 실제 전체 결과를 포함하는지도 시험 응답에서 확인합니다.


## 실제 샘플과 기점 대기 검증 기록

2026-12-08 14:55:17 KST [최초 러너 시험](https://github.com/resina95-dev/nowon03-collector/actions/runs/47997978397):
노선·정류소 검색의 HTTPS 연결이 각각 약 5초 후 시간 초과했습니다. HTTP 상태와 응답 본문은 받지 못했습니다.
실패 원본 기록은 `samples/2026-12.jsonl`에 커밋됐고 artifact도 저장됐습니다.
이 시험으로 도착·위치 API의 정상 동작 또는 인증 성공을 주장하지 않습니다.

2026-12-08 14:58:47 KST [인증키 없는 연결 진단](https://github.com/resina95-dev/nowon03-collector/actions/runs/47998438371):
GitHub 호스팅 러너 `westus3`에서 도착·위치·정류소·노선 검색의 공식 HTTP 경로 4개가
약 1초 안에 아래 HTTP 401 본문을 반환했습니다. HTTPS 경로 4개는 10초 연결 제한으로 시간 초과했습니다.
HTTP 경로 접근은 확인됐지만, 인증 성공이나 노원03 데이터 제공은 아직 검증하지 못했습니다.
아래는 이 무인증 시험의 실제 본문이며 인증키를 포함하지 않습니다.

```json
{"error":"Unauthorized","message":"serviceKey 파라미터가 필요합니다.","status":401}
```

인증키는 `DATA_GO_KR_SERVICE_KEY` Secret에 등록 완료했습니다. HTTP로 인증키를 전송하는 수집 변경은
자동 승인 검토에서 암호화되지 않은 자격증명 전송이라는 이유로 거부되어 적용되지 않았습니다.
이후 2026-12-08 사용자가 실제 키를 사용한 공식 HTTP 버스 조회를 명시적으로 승인하여 적용했습니다.

2026-12-08 15:04:33 KST [노선·정류소 검색 시험](https://github.com/resina95-dev/nowon03-collector/actions/runs/47999198376)은
두 요청 모두 HTTP 401과 `등록되지 않은 서비스키`라는 응답을 받았습니다.
이 결과를 도착·위치 서비스의 키도 사용할 수 없다는 뜻으로 일반화하지 않습니다.

2026-12-08 15:10:05 KST [도착·위치 인증 시험](https://github.com/resina95-dev/nowon03-collector/actions/runs/47999959891)은
두 API에 각 1회 요청했고 각각 HTTP 200과 같은 226바이트 XML 본문을 받았습니다.
노선 ID를 생략한 `auth-bus` 시험이므로 정상 노원03 데이터 또는 기점 대기 차량 제공을 입증하지 않습니다.
아래는 두 응답의 실제 원본 전체이며, 원본 바이트와 메타데이터는 `samples/2026-12.jsonl`에 보존했습니다.

```xml
<?xml version="1.0" encoding="UTF-8" standalone="yes"?><ServiceResult><comMsgHeader/><msgHeader><headerCd>4</headerCd><headerMsg>결과가 없습니다.</headerMsg><itemCount>0</itemCount></msgHeader><msgBody/></ServiceResult>
```

2026-12-08 15:17:50 KST [실제 노원03 표본 시험](https://github.com/resina95-dev/nowon03-collector/actions/runs/48001043428):
노선 ID `110900005`로 도착·위치 API를 호출해 각각 HTTP 200, `headerCd=0`,
`headerMsg=정상적으로 처리되었습니다.`와 실제 항목을 받았습니다.
정류소 `11283`, `08147`은 각각 HTTP 401과 `등록되지 않은 서비스키` 응답이었습니다.
정류소 요청 실패로 실행 전체에는 실패 표시가 붙었지만, 정상 버스 응답과 오류 응답 모두 커밋됐습니다.

기점의 첫 번째 항목에서 직접 확인한 원본 발췌입니다. 아래 조각들은 비연속 발췌이며, 전체 원본은 JSONL에 있습니다.

```xml
<arrmsg1>출발대기</arrmsg1><arrmsg2>출발대기</arrmsg2><arsId>11283</arsId>
<stId>110000183</stId><stNm>석계역1번출구.A</stNm><staOrd>1</staOrd>
<vehId1>0</vehId1><vehId2>0</vehId2>
```

두 번째 정류장 `08147`도 이 표본에서는 `출발대기`, 차량 ID `0`이었습니다.
같은 `11283` 정류장의 마지막 순번 `42`에는 `1분26초후[1번째 전]`과 차량 ID가 별도로 있었습니다.
정류소 번호만으로 순번 1과 42를 합치면 기점 출발과 종점 도착을 혼동할 수 있습니다.
위치 응답에는 차량 항목 7개가 있었고, 아래는 그중 한 차량의 원본 발췌입니다.

```xml
<lastStnId>107000057</lastStnId>
<sectOrd>2</sectOrd><sectionId>107602482</sectionId><stopFlag>0</stopFlag>
<vehId>110058541</vehId>
```

이 위치 표본에는 `sectOrd=1` 항목이 없었습니다. **도착 API의 ‘출발대기’ 문구는 확인했지만,
실제로 기점에서 대기 중인 특정 차량이 위치 API에 표시되는지는 확인하지 못했습니다.**
도착 응답의 차량 ID가 0이므로 이 표본에서 대기 차량을 위치 응답의 특정 차량과 연결할 수 없습니다.
이는 사전 검증을 위한 원본 검토 기록입니다. 현재 수집기는 응답 상태 코드만 집계하며,
차량 ID 대조는 수집 종료 후 별도 검증 파일에서 수행합니다. 출발 판정은 하지 않습니다.


## 로컬 검증

Python 3.12 이상과 curl만 필요합니다.

```sh
python3 -m unittest discover -s tests -v
python3 measure_storage.py
python3 collector.py probe
```

테스트는 시간 창·한도·비활성 서비스 독립성·오류 집계·원본 해시 복원·gzip 날짜별 이어 쓰기·차량 재관측을 검증합니다.
합성 테스트 통과는 미래 예약 실행이나 실제 차량 재관측을 보장하지 않습니다.
