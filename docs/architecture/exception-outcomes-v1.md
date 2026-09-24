# 예외 → 종료 상태 표 v1 (as-built)

상태: **현황 기록 (9/25)**. 코드 main `874b0a3` 를 읽어 적었다. 새 설계가 아니다. 코드와 이 표가 다르면 코드가 맞다. 이 표를 고친다.

[계약 v1](delivery-contract-v1.md) 12행·7절 끝, [`OrderStatus.msg`](../../src/rokey_p3_interfaces/msg/OrderStatus.msg) `reason`, [`PickPouch.action`](../../src/rokey_p3_interfaces/action/PickPouch.action) `outcome` 이 가리키는 "예외 문서"가 이 파일이다.
상태별 전이는 [ADR 0001](../adr/0001-orchestrator-trip-fsm.md)에 있다. 이 문서는 조건마다 끝을 한 표로 모은다. 계약 [5절](delivery-contract-v1.md#5-인터락)의 `HOLD_RETURN`·`redock_*`(도크 복귀 우선)도 이 표에 들어 있다.

## 1. 읽는 법

- **근거**는 `src/rokey_p3_orchestrator/rokey_p3_orchestrator/trip_fsm.py` 의 줄 번호다(`874b0a3`). 다른 파일은 경로를 적는다.
- **종료 상태**는 `OrderStatus` 의 네 가지(`DELIVERED`·`HOLD_RETURN`·`ABORT`·`TIMEOUT`)다. `SUCCESS` 는 evaluator 관측이라 오케스트레이터가 내지 않는다.
- 주문 하나를 닫을 때마다 `OrderState(state, reason)` 와 `ORDER_DONE` 이 함께 나간다(1210).
- **`_close_all` 변환**(1226): `HOLD_RETURN` 으로 닫으려 해도 봉투가 아직 상판에 없는 주문(`ACCEPTED`·`DISPENSED`)은 `ABORT` 가 된다. reason 은 같다. 표에서 "실은 주문 `HOLD_RETURN` / 나머지 `ABORT`" 로 적은 줄이 이것이다.
- **재시도 횟수**(`TripConfig`, 158–162): `GoToZone` 거부는 2회까지다. 간격은 5 s 다. `Dispense` 호출은 3회다. 간격은 2 s 다. `PickPouch` 는 2회다. `ScanTag` 는 2회다. "N회째"는 이 한도에 닿은 때다.
- **시한**(`TripConfig`, 152–163, 모두 sim s): `GoToZone` 120(load·dock)·180(병동), `PickPouch` 60, `ScanTag` 30, 벨트 20, 트립 600. 액션 시한이 지나면 FSM 이 goal 을 cancel 한다. 그 goal 은 outcome `timeout` 으로 처리한다(475–478). 그 goal 의 늦은 결과는 token 으로 버린다(542–548).

## 2. 재배차

| 항목 | as-built |
| --- | --- |
| 뜻(인터페이스) | `OrderStatus.msg` 13–14행: `HOLD_RETURN` 재배차 가능, `ABORT` 불가. `TIMEOUT` 은 적혀 있지 않다 |
| 자동 재배차 | **없다.** 오케스트레이터·도구 어디에도 닫힌 주문을 다시 보내는 경로가 없다 |
| 손으로 다시 보내기 | 같은 `order_id` 는 리셋 전까지 `Deliver` 가 거부한다(`orchestrator_node.py:403` "이미 쓴 주문이다"). 리셋(`orchestrator_node.py:577`)이 사용 표시를 비운다 |
| 상판에 남은 봉투 | 리셋이 상판 봉투 prim 을 지운다(계약 6절 2). 리셋 없이 다음 트립이 오면 FSM 은 남은 봉투를 모른다. 칸 번호는 트립마다 0 부터다(`_clear_trip`, 639) |

그래서 아래 표의 **재배차** 열은 이렇게 쓴다.

- "가능(뜻)": 봉투가 상판 칸에 남는다. 인터페이스 뜻으로는 재배차 대상이다. 지금은 리셋 뒤에야 같은 `order_id` 를 다시 보낼 수 있다. 리셋이 봉투를 지우므로 새로 배출한다. 상판 봉투를 **다시 쓰는** 재배차는 없다.
- "불가": 봉투가 없거나 어디 있는지 모른다. 새로 배출해야 한다.

## 3. 표

### 3.1 적재 (도크·벨트·상판)

| 조건 | FSM 상태 | 종료 상태 | reason | 재배차 | 근거 | 비고 |
| --- | --- | --- | --- | --- | --- | --- |
| 재고 없음 | `DOCKED_LOAD` | `ABORT` | `out_of_stock` | 불가 | 865, `dispenser_inventory.py:17` | `Dispense` 를 부르지 않는다 |
| 약품 ID 모름 | `DOCKED_LOAD` | `ABORT` | `unknown_item` | 불가 | 865, `dispenser_inventory.py:18` | 같음 |
| `Dispense` 3회째 거부 | `DOCKED_LOAD` | `ABORT` | 응답 `message`, 비면 `dispense_failed` | 불가 | 1033–1039 | reason 이 자유 문자열이다. 관측된 값: `pool_exhausted`(계약 10.2). 노드가 넣는 값: `no_server`(서버 10 s 안 보임, `orchestrator_node.py:799`)·`exception`(`:869`) |
| 벨트 20 s 안에 `at_end` 없음 | `WAIT_BELT` | `ABORT` | `belt_timeout` | 불가 | 880 → 1190 | 그때 `belt.occupied` 면 다음 줄(막힘)로 이어진다(1192) |
| 벨트 막힘 | `DOCKED_LOAD`·`WAIT_BELT` | 남은 미배출 주문 `ABORT` | `belt_blocked` | 불가 | 850·1192 → 1200 | 이미 닫힌 주문의 봉투가 벨트에 남은 경우도 막힘이다(846–850). `LOAD_DONE` 을 내고 실은 것만 싣고 떠난다 |
| 상판 칸 없음 | `PICKING_BELT` | `ABORT` | `deck_full` | 불가 | 895 | goal 을 보내지 않는다. 봉투는 벨트에 남아 다음 주문이 벨트 막힘이 된다 |
| 벨트 픽 `PickPouch` `ok` | `PICKING_BELT` | (닫지 않음) `LOADED` | — | — | 1045–1050 | |
| 벨트 픽 `dropped` | `PICKING_BELT` | `ABORT` | `dropped` | 불가 | 1052·1057 | 재시도 없음 |
| 벨트 픽 `not_detected`·`qr_mismatch`·`grasp_failed`·`timeout`·`rejected_interlock` 2회째 | `PICKING_BELT` | `ABORT` | outcome 그대로 | 불가 | 1052·1057 | 아직 실리지 않은 봉투라 `HOLD_RETURN` 이 아니다 |
| 벨트 픽 goal 거부·wrapper 취소 2회째 | `PICKING_BELT` | `ABORT` | `rejected`·`canceled` | 불가 | 1052·1057 | 7종 밖 값이다. 거부는 `orchestrator_node.py:794·808`, 취소는 `:846` 이 넣는다 |

### 3.2 출발·주행

| 조건 | FSM 상태 | 종료 상태 | reason | 재배차 | 근거 | 비고 |
| --- | --- | --- | --- | --- | --- | --- |
| 적재 이동 `GoToZone(load)` 2회째 거부 | `DISPATCHING` | `ABORT`(실은 주문 없음) | `goto_rejected` | 불가 | 1004 → 1170 → 1175 | 서버 10 s 안 보임도 거부로 센다(`orchestrator_node.py:794`) |
| 적재 이동 시한 120 s | `DISPATCHING` | `ABORT` | `goto_timeout` | 불가 | 1006 | |
| 적재 이동 `arrived=false` | `DISPATCHING` | `ABORT` | `goto_not_arrived` | 불가 | 1006 | 재시도 없음(Nav2 recovery 에 맡긴다) |
| 재도킹 `GoToZone(dock)` 2회째 거부 | `DISPATCHING`(재도킹) | `ABORT` | `goto_rejected` | 불가 | 1004 → 1170 | 재도킹 중이어도 `redock_` 이 붙지 않는다(계약 5절) |
| 재도킹 시한 120 s | `DISPATCHING`(재도킹) | `ABORT` | `redock_timeout` | 불가 | 1006 | 지난 트립이 `DOCKED` 없이 끝났을 때만(834) |
| 재도킹 `arrived=false` | `DISPATCHING`(재도킹) | `ABORT` | `redock_not_arrived` | 불가 | 1006 | 같음 |
| `pharmacy_only` 적재 끝 | `DEPARTING` 진입 | 실은 주문 `HOLD_RETURN` | `pharmacy_only` | 해당 없음(정상 완주) | 911 | 이상이 아니다. 웹은 `pharmacy_done` 으로 따로 보인다 |
| 출발 `GoToZone(정거장)` 2회째 거부 | `DEPARTING` | 실은 주문 `HOLD_RETURN` / 나머지 `ABORT` | `goto_rejected` | 가능(뜻) | 1062 → 1170 | |
| 출발 goal 이 수락 전에 시한(180 s) | `DEPARTING` | 실은 주문 `HOLD_RETURN` / 나머지 `ABORT` | `goto_timeout` | 가능(뜻) | 1064 | 적재 이동과 **같은 문자열**이다(3.6) |
| 주행 시한 180 s | `TRANSIT` | 남은 주문 `HOLD_RETURN` / 나머지 `ABORT` | `transit_timeout` | 가능(뜻) | 1071 | 시한은 goal 을 보낸 순간부터다(1132) |
| 주행 `arrived=false` | `TRANSIT` | 같음 | `transit_not_arrived` | 가능(뜻) | 1071 | |
| 주행 goal wrapper 취소 | `TRANSIT` | 같음 | `transit_canceled` | 가능(뜻) | 1071 | FSM 이 스스로 cancel 한 goal 은 여기로 오지 않는다. 밖에서 취소된 때만이다 |

`GoToZone` 의 outcome 은 `arrived`·`not_arrived`·`timeout`·`rejected`·`canceled` 다(`orchestrator_node.py:846–851`, FSM 시한). 위의 `goto_`·`redock_`·`transit_` reason 은 모두 접두 + outcome 이다. 그래서 적재 이동·재도킹의 `goto_canceled`·`redock_canceled` 도 코드상 나올 수 있다.

### 3.3 인증

| 조건 | FSM 상태 | 종료 상태 | reason | 재배차 | 근거 | 비고 |
| --- | --- | --- | --- | --- | --- | --- |
| 읽었는데 정거장 인식표와 다름 | `AUTHENTICATING` | 이 정거장 주문 `HOLD_RETURN` | `auth_mismatch` | 가능(뜻) | 1081 → 1180 | 재시도 없음. `AUTH_FAIL`. 다음 정거장으로 간다 |
| 못 읽음(`unreadable`·시한 30 s·거부·취소) 2회째 | `AUTHENTICATING` | 이 정거장 주문 `HOLD_RETURN` | `tag_unreadable` | 가능(뜻) | 1082–1085 → 1180 | `AUTH_FAIL`. 다음 정거장. 스텁 L2 가 고정한다(`test_stub_station_scan.py`) |

### 3.4 놓기 (상판 → 보관함)

| 조건 | FSM 상태 | 종료 상태 | reason | 재배차 | 근거 | 비고 |
| --- | --- | --- | --- | --- | --- | --- |
| `PickPouch` `ok` | `DELIVERING` | `DELIVERED` | (빈 값) | — | 1092 | `CABINET_LOCKED` 뒤 |
| `dropped` | `DELIVERING` | `ABORT` | `dropped` | 불가 | 1095–1100 | 재시도 없음 |
| `not_detected` 2회째 | `DELIVERING` | `HOLD_RETURN` | `not_detected` | 가능(뜻) | 1095–1100 | |
| `qr_mismatch` 2회째 | `DELIVERING` | `HOLD_RETURN` | `qr_mismatch` | 가능(뜻) | 같음 | |
| `grasp_failed` 2회째 | `DELIVERING` | `HOLD_RETURN` | `grasp_failed` | 가능(뜻) | 같음 | |
| `timeout` 2회째 | `DELIVERING` | `HOLD_RETURN` | `timeout` | 가능(뜻) | 같음 | 봉투가 칸에 남았는지는 FSM 이 확인하지 않는다(3.6) |
| `rejected_interlock` 2회째 | `DELIVERING` | `HOLD_RETURN` | `rejected_interlock` | 가능(뜻) | 같음 | |
| goal 거부·wrapper 취소 2회째 | `DELIVERING` | `HOLD_RETURN` | `rejected`·`canceled` | 가능(뜻) | 같음 | 7종 밖 값 |

놓기 실패는 그 주문만 닫는다. 같은 정거장의 다음 주문은 이어서 놓는다.

### 3.5 트립 전체·복귀·리셋

| 조건 | FSM 상태 | 종료 상태 | reason | 재배차 | 근거 | 비고 |
| --- | --- | --- | --- | --- | --- | --- |
| 트립 600 s sim 초과 | `IDLE`·`RESETTING`·`RETURNING` 밖 | 닫히지 않은 주문 전부 `TIMEOUT` | `trip_limit` | 적혀 있지 않음 | 469–474 | `_close_all` 변환이 없다. 실은 주문도 `TIMEOUT` 이다. 진행 중 goal 을 cancel 하고 `RETURNING` |
| 복귀 `GoToZone(dock)` 2회째 거부 | `RETURNING` | (주문은 이미 닫힘) | — | — | 1107–1114 | `DOCKED` 없이 끝, `success=false`. 다음 트립이 재도킹부터 한다 |
| 복귀 시한 120 s·`arrived=false` | `RETURNING` | 같음 | — | — | 1114 | 재시도 없음. 다음 트립 재도킹 |
| 복귀 도착 | `RETURNING` | 같음 | — | — | 1106 | `success` 는 모든 주문 `DELIVERED` 이고 도착했을 때만(1230–1236) |
| 리셋 요청 | 어느 상태든 | 닫히지 않은 주문 `ABORT` | `reset_interrupted` | 불가 | 497–503 | 이전 epoch·이전 `request_id` 로 낸다. 이미 닫힌 주문은 덮지 않는다 |

### 3.6 알려진 모호함 (코드 그대로)

- `goto_timeout`·`goto_rejected` 는 적재 이동(`DISPATCHING`, `ABORT`)과 출발(`DEPARTING`, 실은 주문 `HOLD_RETURN`) 둘 다에서 나온다. reason 만으로 어느 쪽인지 모른다. 종료 상태와 이벤트 순서(`LOAD_DONE` 앞뒤)로 가른다.
- PickPouch reason `timeout` 은 세 곳에서 온다. 하나는 FSM 시한 60 s 다. 하나는 팔이 보낸 `timeout` 이다. 하나는 결과가 SUCCEEDED 가 아니거나 outcome 이 비고 `success=false` 인 경우다(`orchestrator_node.py:852–856`). reason 만으로는 가를 수 없다.
- 팔이 보낸 모르는 outcome(계약 11.4 의 `placement_unconfirmed`·`cancelled` 등)은 `dropped` 가 아니므로 1회 재시도한 뒤 그 문자열 그대로 닫힌다.

## 4. 소비자 대조 (코드 수정 없음)

| 소비자 | 쓰는 reason | 대조 결과 |
| --- | --- | --- |
| `web/backend/app/alarms.py` | `pharmacy_only`(74)만 이름으로 안다. 나머지는 알람 문구에 그대로 싣는다(197–200·303–319) | 문자열 불일치 없음. 주석이 가리키는 `trip_fsm.py:733` 은 지금 911 이다(줄 번호만 낡음) |
| `tools/aggregate_runs.py` | `SUCCESS_STATE`/`SUCCESS_REASON` = `HOLD_RETURN`/`pharmacy_only`(26–27). `trip_limit_s` 600 기본(24) | 문자열 불일치 없음. 성공 판정이 `pharmacy_only` 한 가지라 병원 배송(`DELIVERED`)은 이 도구의 성공으로 세지 않는다. protocol `pharmacy-lap-pilot-v1` 만 지원한다(23) |

## 5. 바꿀 때

- reason 을 새로 만들거나 이름을 바꾸면 이 표와 4절 소비자를 같은 PR 에서 고친다.
- 재배차를 구현하면 2절의 "가능(뜻)" 을 실제 경로로 바꾼다.
