# 노원03 원본 데이터 수집기

서울 마을버스 노원03과 청구역 지하철의 API 응답을 수집·저장합니다.
출발 판정, 통계 분석, 화면은 구현하지 않습니다.

## 현재 상태

- 수집 코드와 GitHub Actions 설정 작성, 로컬 자동 테스트 12개 통과.
- **예약 수집은 아직 비활성 상태입니다.** `COLLECTION_ENABLED=true`만으로는 부족하며,
  `config.json`의 공식 ID와 호출 한도 검증도 완료해야 합니다.
- GitHub 호스팅 러너에서 노원03 도착·위치 데이터의 HTTP 200 및 본문 정상 처리 코드 `0`을 확인하고 원본을 저장했습니다.
- 노원03 기점 대기 차량의 실제 표시와 출발 전후 변화: **미확인**.
- 노원03 노선 ID와 석계역 두 정류장의 ARS 번호: 서울시 공식 2026-11-02 기준 파일에서 확인하고 설정에 반영했습니다.
- API별 계정 승인과 실제 인증 성공은 다릅니다. HTTP 200도 정상 데이터라는 뜻으로 해석하지 않습니다.

## 먼저 설정할 것

저장소 → Settings → Secrets and variables → Actions → Secrets에 다음을 등록합니다.

| Secret | 값 |
| --- | --- |
| `DATA_GO_KR_SERVICE_KEY` | 공공데이터포털 인증키. 디코딩 키 권장, 인코딩 키도 지원 |
| `SEOUL_SUBWAY_API_KEY` | 서울 열린데이터광장 **지하철 실시간 전용** 인증키 |

키를 코드, README, 이슈, 채팅에 붙여 넣지 않습니다. 요청 URL과 curl 오류 원문도 로그에 출력하지 않습니다.
버스 도착·위치 외에 **정류소정보조회 서비스** 승인이 필요합니다.
공식 ID를 API로 조회하는 `discover`에는 **노선정보조회 서비스** 승인도 필요합니다.
키가 같아도 서비스별 이용 승인은 별개로 확인합니다.

버스 키만 준비된 경우 `discover-bus` / `probe-bus`를 선택하면 지하철 호출 없이
버스 사전 시험을 실행할 수 있습니다. 예약 수집의 대상은 그대로 유지합니다.
`auth-bus`는 승인된 도착·위치 API에 노선 ID 없이 각 1회 호출해 인증 오류 응답을 점검합니다.
필수 노선 ID가 없으므로 정상 노원03 데이터 수집을 검증하는 모드가 아닙니다.
2026-12-08 Safari의 공공데이터포털 승인 상세 화면에서
`getArrInfoByRouteAllList`의 일일 트래픽 1,000회를 확인하고 설정에 반영했습니다.
같은 날 버스 위치 승인 상세 화면에서 `getBusPosByRtidList`의 일일 트래픽 1,000회도 확인했습니다.
정류소 한도 및 서비스 간 합산 범위는 아직 미확인입니다.

1. Actions → Transit collector → Run workflow → `discover`를 실행합니다.
   노선명 `노원03`, 정류소명 `석계역`, 지하철역명 `청구`를 각 1회 조회합니다.
   `samples/YYYY-MM.jsonl`과 실행 artifact에 원본을 남깁니다.
2. 공식 응답에서 노선명과 노선 ID를 확인해 `config.json`에 넣습니다.
   다시 `discover`하면 `getStaionByRoute`로 정류장 순서도 조회합니다.
   기점/두 번째 정류장, 방향, 명칭을 대조해 **5자리 ARS 번호** 두 개를 입력합니다.
   `stId`/`station` 같은 내부 정류소 ID를 ARS 번호 대신 쓰지 않습니다. 앞자리 0을 보존합니다.
3. 각 개발계정 화면에서 일일 허용량과 합산 범위를 확인합니다. `quota_buckets`에 한도,
   `service_buckets`에 합산 관계를 입력하고 검증 근거를 `verification_notes`에 남깁니다.
4. `probe`를 실행합니다. 설정된 5개 대상에 각 1회 호출하고 종료합니다. 데이터 본문은 해석하지 않습니다.
   따라서 실행 성공은 HTTP/통신 성공만 뜻합니다. 인증 오류 코드, 실제 항목 유무, 청구역의 5·6호선 포함 여부는 원본에서 확인합니다.
5. 기점 차량이 실제 대기 중인 시점과 출발 직후의 관찰 시각을 원본과 대조하고 아래 검증 기록에 추가합니다.
   문서의 `출발대기` 예시나 `stopFlag=1`만으로 실제 기점 대기 차량이 제공된다고 확정하지 않습니다.
6. 검증을 마친 뒤 `targets_verified`, `quotas_verified`를 `true`로 바꾸고,
   Actions **Variables**에 `COLLECTION_ENABLED=true`를 등록하면 예약 수집이 켜집니다.

수동 `discover`/`probe`도 호출량을 사용합니다. 테스트용 여유는 기본 20회지만
다른 프로그램의 사용량이나 반복 시험은 자동으로 추적하지 않으므로 여유량에 반영해야 합니다.

## 공식 API 문서와 엔드포인트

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

## 호출량과 수집 시간

매일 UTC `23:20` = 다음 날 KST `08:20`에 예약합니다. 평일·주말 모두 실행합니다.
스크립트는 당일 KST 09:00까지 대기하고, 늦게 시작하면 즉시 수집합니다.
실제 시작 시각과 지연 초를 기록합니다. 12:00 이후 시작하면 수집 없이 종료 사실만 저장합니다.
12:00부터 새 요청을 보내지 않으며, 직전 요청은 제한 시간 내 마무리합니다.
일반 요청 제한 시간은 10초이고 종료 직전에는 줄입니다.
동시에 대상별 요청을 보내고 지난 슬롯을 몰아서 재호출하지 않습니다. 지연으로 빠진 시점은 복원하지 않습니다.

| 서비스 | 30초 간격, 3시간 계획 호출 수 |
| --- | ---: |
| 버스 도착 | 360 |
| 버스 위치 | 360 |
| 정류소 정보, 두 곳 합계 | 720 |
| 지하철 도착, 청구역 1회씩 | 360 |
| 전체 | 1,800 |

서울시 [인증키 안내](https://data.seoul.go.kr/together/mypage/actkeyMain.do)는 실시간 지하철을 하루 최대 1,000회로 안내합니다.
버스 도착·위치 기능의 이 계정 한도는 위와 같이 확인했습니다. 정류소의 일일 한도와 합산 범위는 아직 확인하지 못했습니다.
모든 서비스를 합쳐 1,000회라고 가정하지 않으며, 각각 독립적인 1,000회라는 가정도 확정하지 않았습니다.
확인한 한도에 기본 여유 20회를 남겨 계획합니다. 초과하는 묶음에 포함된 정류소/지하철만 60초로 조정합니다.
그래도 초과하면 수집 전에 설정 오류로 종료합니다. 버스 도착·위치 간격은 임의로 바꾸지 않습니다.

예약 실행은 지연되거나 누락될 수 있습니다. 40분 앞당기는 것은 완화책이며 정시 수집 보장이 아닙니다.
자세한 내용은 [GitHub schedule 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)를 참조하세요.
하루 중 중복 예약 재실행은 저장된 `run_start`를 보고 건너뜁니다. 중도 실패한 날을 자동 재수집하지 않습니다.
러너 강제 종료로 파일 저장/업로드 자체가 불가능했다면 이 중복 방지도 보장되지 않습니다.

## 저장 형식과 실패 처리

`data/YYYY-MM.jsonl`에 월별로 이어 씁니다. 사전 시험은 별도 `samples/YYYY-MM.jsonl`입니다.
응답 레코드에는 요청 시작·응답 완료 KST 시각(초 단위), API 종류, HTTP 상태, 지연 시간,
본문 크기, SHA-256, 원본 본문을 기록합니다. 시간은 `+09:00` 오프셋을 포함합니다.
본문은 바이트를 그대로 복원할 수 있도록 **Base64 문자열**로 넣습니다.
XML/JSON 필드 파싱, 공백 정리, 필드 추출, 도착/출발 판정은 하지 않습니다.
JSONL 저장용 인코딩은 가역적이며 원래 응답 본문의 바이트를 변경하지 않습니다.

`run_start`, `collection_start`, `run_end`는 수집 실행 자체의 기록입니다.
통신 실패는 `http_status=null`일 수 있고, 받은 오류 본문·부분 본문도 보존합니다.
본문을 바이트로 복원하는 예(분석 아님):

```python
import base64, json
from pathlib import Path

with open('samples/2026-12.jsonl') as source:
    for line in source:
        row = json.loads(line)  # 저장 봉투만 읽음
        if row.get('record_type') == 'response' and row.get('body_base64') is not None:
            Path('response.bin').write_bytes(base64.b64decode(row['body_base64']))
            break
```

실패의 정의는 네트워크/시간 초과/HTTP 비-2xx입니다. **HTTP 200 본문의 API 오류는 판정하지 않습니다.**
여러 API를 합쳐 응답 완료 순서대로 연속 실패를 세며, HTTP/통신 성공이 오면 0으로 초기화합니다.
연속 10회가 되면 새 호출을 중단하고 이미 진행 중인 응답은 저장합니다.
한 API만 계속 실패하고 다른 API가 성공하면 전체 수집은 계속될 수 있습니다.
요청마다 즉시 재시도하지 않고 다음 슬롯을 기다립니다.
12:00 종료, 사용자 취소, 설정 오류, 파일 시스템 오류는 이 10회 조건과 별개입니다.

보안 예외: 서버가 인증키를 본문에 그대로 되돌려 준 경우 그 본문은 공개 저장하지 않고
`secret_reflected_body_withheld`를 기록합니다. 일반 원본은 수정하지 않습니다.
curl에 키를 명령줄 인자로 넘기지 않고 stdin으로 전달하며 요청/응답 내용을 콘솔에 출력하지 않습니다.

## 커밋과 저장 용량

일반 종료·수집 실패 후에도 보존 및 커밋 단계를 실행합니다. 취소/러너 장애/강제 종료에서는 실행을 보장할 수 없습니다.
커밋 전에 Actions artifact를 남기며 기본 보존 기간은 7일입니다. 커밋이 실패하면 해당 실행에서 내려받을 수 있습니다.
GitHub는 [일반 Git 파일 100MiB 초과를 차단](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)합니다.
2026-12-08 15:17:50 KST 실제 표본은 도착 91,619바이트, 위치 4,546바이트였습니다.
이 두 응답의 JSONL 레코드 크기(Base64와 메타데이터 포함)를 360회/일 × 31일로 단순 외삽하면
약 **1,376.6MiB(1.34GiB)/월**입니다. 정류소·지하철은 제외한 값이며 실제 크기는 시점마다 달라집니다.
따라서 현재 표본 규모로는 월별 단일 JSONL을 일반 Git 파일로 계속 저장할 수 없습니다.
현재는 요청한 월별 JSONL을 유지합니다. 100MiB에 도달하면 artifact를 보존하고 커밋 단계를 실패 처리합니다.
이 경우 계속 운영하려면 저장 방식 결정이 필요합니다. LFS, 유료 저장소, 파일 분할을 임의로 도입하지 않았습니다.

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
이는 사전 검증을 위한 원본 검토 기록이며, 수집 코드에는 본문 파싱이나 출발 판정을 넣지 않았습니다.

| 확인할 사항 | 상태 |
| --- | --- |
| GitHub 러너 → 버스 도착 API 인증·정상 본문 | 실제 노원03 항목 확인 |
| GitHub 러너 → 버스 위치 API 인증·정상 본문 | 실제 노원03 차량 항목 7개 확인 |
| GitHub 러너 → 석계역 정류소 2곳 정상 본문 | HTTP 401, 별도 서비스 신청 필요 |
| GitHub 러너 → 청구역 5·6호선 정상 본문 | 미확인 |
| 실제 기점 대기 차량과 응답상 차량 대조 | 미확인 |
| 같은 차량의 대기→출발 전후 응답 | 미확인 |
| 월별 파일 예상 크기 | 버스 2종만 표본 외삽 약 1.34GiB, 저장 방식 변경 필요 |

시험 후 이 절에 실행 링크, KST 수집 시각, 공식 노선/정류소 식별 근거,
기점 대기 여부를 확인한 방법과 실제 원본 발췌를 기록합니다. 문서 예시와 실제 관찰을 구분합니다.

## 로컬 검증

Python 3.12 이상과 curl을 사용합니다. 별도 Python 패키지 설치가 필요 없습니다.

```sh
python3 -m unittest discover -s tests -v
python3 collector.py discover
python3 collector.py probe
python3 collector.py collect
```

실제 호출에는 위 Secrets와 같은 이름의 환경변수가 필요합니다.
테스트는 가짜 응답·가상 시계를 사용합니다. 성공이 실제 API 연결 또는 기점 차량 제공을 입증하지 않습니다.
