# ADR 0001 — 트립 순서는 오케스트레이터의 명시적 FSM 이 민다

- 상태: proposed
- 날짜: 2026-09-16
- 결정자: 임재범(orchestration). accepted 는 9/17 저녁 `v0.2.0` 스텁 한 바퀴가 이 FSM 으로 돈 뒤 팀이 바꾼다
- 승인 PR: (이 문서를 넣는 PR)
- 관련 issue / RFC / evidence review: [계약 v1](../architecture/delivery-contract-v1.md), [시나리오 4-5절](../planning/scenario.md#4-단계별-흐름), [일정 P1](../planning/schedule.md#phase-와-릴리즈)
- 대체 관계: 없음. [ADR README](README.md)의 후보 "BT vs FSM 선택"이 이것이다

## 맥락

요청 하나(트립)는 배차 → 도킹 → 봉투마다 배출·픽·적재 → 출발 → 도착 → 인증 → 봉투마다 검출·픽·놓기 → 복귀의 순서다.
그 사이에 [계약 5절](../architecture/delivery-contract-v1.md#5-인터락)의 인터락(팔이 홈일 때만 출발, 베이스가 서 있을 때만 팔 동작)과
[6절](../architecture/delivery-contract-v1.md#6-리셋-barrier)의 리셋 barrier, 주문마다 따로 남는 종료 상태가 있다.

제약과 관측:

- 작업일이 5일이고 오케스트레이션 담당은 한 명이다([일정](../planning/schedule.md)). 9/17 하루에 스텁 한 바퀴가 돌아야 9/18 통합을 시작한다.
- 지표는 전부 이벤트 stamp 의 차이다([시나리오 6절](../planning/scenario.md#6-측정-연결)). 순서기가 어느 순간 무슨 이벤트를 내는지가 곧 측정 정의다.
- `SUCCESS` 는 오케스트레이터가 판정하지 않는다. 평가 전용 경로(`/evaluator/cabinet`)가 판정한다([시나리오 5절](../planning/scenario.md#5-종료-상태)). 순서기는 "놓았다"까지만 주장한다.
- Nav2 는 안에 자기 BT 를 가지고 있다. 우리 순서기는 Nav2 밖에서 `GoToZone` 한 번을 호출할 뿐이다.
- 뼈대 규칙: 순수 전이 로직은 ROS import 없이 테스트한다([계약 안내](../architecture/README.md)). 이미 `terminal_states.py`, `pick_permission.py` 가 그 방식이다.
- 팀에 BehaviorTree.CPP 나 py_trees 경험이 있다는 기록은 없다(추정. 있으면 이 줄을 고친다).

## 대안

| 대안 | 비용 | 한계 | 반증 조건 |
| --- | --- | --- | --- |
| **A. 행동 트리** (py_trees 또는 BehaviorTree.CPP + Groot) | 새 의존성, 트리 설계 학습, 블랙보드 규약 | 병렬·재시도 표현은 좋지만 "지금 어느 이벤트를 냈는가"가 트리 틱 안에 숨는다. 순수 테스트가 어렵다 | 9/21 회고에서 병렬 분기(픽 중 다음 배출 등)가 꼭 필요해지면 |
| **B. SMACH / FlexBE** | ROS 1 유산, Jazzy 지원이 불안정 | 상태 클래스가 ROS 에 묶여 L1 테스트가 안 된다 | 없음 |
| **C. 순차 스크립트** (async 코루틴 한 줄씩) | 가장 빠름 | 취소·리셋·타임아웃이 스크립트 곳곳에 흩어진다. 상태가 무엇인지 로그로만 안다 | 없음 |
| **D. 명시적 FSM** (표 기반, 순수 Python, 입력 → 명령 목록) | 상태·전이 표를 우리가 유지 | 병렬 분기가 없다. 한 AMR 에 한 인스턴스 | 아래 결과 절의 재검토 조건 |

## 결정과 이유

**D.** `rokey_p3_orchestrator/trip_fsm.py` 에 트립 FSM 을 순수 Python 으로 둔다. 노드(`orchestrator_node.py`)는 액션 결과·상태 토픽·타이머 tick 을
FSM 에 입력으로 넣고, FSM 이 돌려주는 **명령 목록**(액션 goal 보내기, 서비스 호출, Event 발행, OrderStatus 갱신)을 실행한다.
FSM 은 ROS 를 import 하지 않는다.

이유:

1. 전이 하나 = 이벤트 하나. [계약 2.6](../architecture/delivery-contract-v1.md#26-이벤트-누가-무엇을-내는가)의 순서가 곧 전이 표라서 지표 정의와 코드가 같은 표를 본다.
2. guard = 인터락. 전이 조건에 `at_home`, `base_stopped`, `belt` 가 그대로 들어가고 L1 에서 "조건이 없으면 전이 안 함"을 검사한다.
3. 의존성 없음, 담당 한 명이 하루에 쓴다. 9/17 스텁 한 바퀴는 이 표를 코드로 옮기는 일이다.
4. Nav2 의 BT 는 그대로 쓴다. 우리가 BT 를 안 쓴다는 결정이지 BT 를 빼는 결정이 아니다.

적용 환경: ROS 2 Jazzy, rclpy, Python 3.12. Isaac Sim 5.1 은 FSM 과 무관하다.

## FSM 명세 v1

### 트립 상태

한 AMR 에 인스턴스 하나. `Deliver` goal 하나가 트립 하나다. 타임아웃은 sim time, 값은 [계약 7절](../architecture/delivery-contract-v1.md#7-id타임아웃재시도).
GitHub 미리보기는 5열 표를 세로로 접는다. 상태마다 제목과 `항목 | 값` 두 열만 둔다.

#### `IDLE`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 없음 |
| 나가는 조건 | `Deliver` 수락 → `DISPATCHING` |
| 이벤트 | `REQUEST_ACCEPTED` |

#### `DISPATCHING`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | guard `at_home` 확인 후 `GoToZone(load)` |
| 나가는 조건 | `arrived` → `DOCKED_LOAD` |
| 이벤트 | `AMR_DOCKED_LOAD` |
| 실패 | 거부 2회·타임아웃 → 전 주문 `HOLD_RETURN`, `RETURNING` |

#### `DOCKED_LOAD`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 미배출 주문이 있고 배출 조건이 맞으면 `Dispense(order)` |
| 나가는 조건 | 수락 → `WAIT_BELT`. 미배출 주문 없음 → `DEPARTING` |
| 이벤트 | `LOAD_DONE`(출발 쪽으로 나갈 때) |
| 실패 | `Dispense` 3회 실패 → 그 주문 `ABORT`, 다음 주문 |

#### `WAIT_BELT`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 없음 |
| 나가는 조건 | `belt.at_end` 이고 `belt.order_id` 일치 → `PICKING_BELT` |
| 이벤트 | (`DISPENSED`, `POUCH_AT_END` 는 isaac 이 낸다) |
| 실패 | 20 s → 주문 `ABORT`, 벨트 막힘이면 남은 미배출 주문 전부 `ABORT`(reason `belt_blocked`), `DEPARTING` |

#### `PICKING_BELT`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | guard `base_stopped` 확인 후 `PickPouch(BELT, order, slot k)` |
| 나가는 조건 | `ok` → 주문 `LOADED`, `DOCKED_LOAD` |
| 이벤트 | (`PICK_ATTEMPT`, `POUCH_PICKED`, `POUCH_LOADED` 는 arm 이 낸다) |
| 실패 | 재시도 1회 뒤 실패 → 주문 `ABORT`. `dropped` → `ABORT`. 벨트에 봉투가 남으면 `WAIT_BELT` 의 막힘 규칙 |

#### `DEPARTING`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 실은 주문이 없으면 `RETURNING`. 있으면 guard `at_home` 확인 후 `GoToZone(다음 정거장)` |
| 나가는 조건 | goal 수락 → `TRANSIT` |
| 이벤트 | `DEPARTED` |
| 실패 | 거부 2회 → 남은 주문 `HOLD_RETURN`, `RETURNING` |

#### `TRANSIT`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 없음 |
| 나가는 조건 | `arrived` → `AUTHENTICATING` |
| 이벤트 | 긴급이고 `distance_remaining <= arriving_distance_m` 이면 `ARRIVING` 1회. 도착 시 `ARRIVED` |
| 실패 | 타임아웃·`arrived=false` → 이 정거장과 이후 정거장 주문 `HOLD_RETURN`, `RETURNING` |

#### `AUTHENTICATING`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | `ScanTag(kind, zone)` |
| 나가는 조건 | `tag_id` 가 이 정거장의 환자 ID 또는 스테이션 ID 와 같음 → `DELIVERING` |
| 이벤트 | `AUTH_OK` / `AUTH_FAIL` |
| 실패 | 불일치·`UNREADABLE`(재시도 1회 뒤) → 이 정거장 주문 `HOLD_RETURN`, `NEXT_STOP` |

#### `DELIVERING`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 이 정거장의 다음 주문에 guard `base_stopped` 확인 후 `PickPouch(DECK, order, -1)` |
| 나가는 조건 | `ok` → 주문 `DELIVERED`, 남은 주문 있으면 반복, 없으면 `NEXT_STOP` |
| 이벤트 | `CABINET_LOCKED`, `ORDER_DONE` (`POUCH_DETECTED`, `POUCH_PLACED` 는 각각 detector·arm) |
| 실패 | `not_detected`·`qr_mismatch`·`grasp_failed`(재시도 1회 뒤) → 주문 `HOLD_RETURN`. `dropped` → `ABORT`. 다음 주문 계속 |

#### `NEXT_STOP`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 없음 |
| 나가는 조건 | 남은 정거장 있음 → `DEPARTING`. 없음 → `RETURNING` |
| 이벤트 | `RETURNED`(복귀로 갈 때) |

#### `RETURNING`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | guard `at_home` 확인 후 `GoToZone(dock_k)` |
| 나가는 조건 | `arrived` → `IDLE`, `Deliver` 결과 반환 |
| 이벤트 | `DOCKED` |
| 실패 | 타임아웃 → `IDLE` 로 가되 `DOCKED` 없음. trip_time 은 null 로 기록, 리셋 대상 |

#### `RESETTING`

| 항목 | 값 |
| --- | --- |
| 들어갈 때 | 어느 상태에서든 리셋 요청. 활성 goal cancel, `Deliver` goal abort |
| 나가는 조건 | barrier 완료 → `IDLE` |
| 이벤트 | `RESET_DONE` |
| 실패 | 10 s 안에 cancel 이 안 끝나도 진행, run 기록에 남긴다 |

트립 제한 시간(protocol)이 어느 상태에서든 넘으면 종료 안 된 주문을 `TIMEOUT` 으로 닫고 `RETURNING` 으로 간다. `RETURNING` 중이면 그대로 둔다.

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> DISPATCHING: Deliver 수락 / REQUEST_ACCEPTED
    DISPATCHING --> DOCKED_LOAD: GoToZone(load) arrived / AMR_DOCKED_LOAD
    DOCKED_LOAD --> WAIT_BELT: Dispense 수락
    WAIT_BELT --> PICKING_BELT: belt.at_end 이고 order 일치
    PICKING_BELT --> DOCKED_LOAD: PickPouch ok
    DOCKED_LOAD --> DEPARTING: 미배출 주문 없음 / LOAD_DONE
    DEPARTING --> TRANSIT: GoToZone(정거장) 수락 / DEPARTED
    TRANSIT --> AUTHENTICATING: arrived / ARRIVED
    AUTHENTICATING --> DELIVERING: 태그 일치 / AUTH_OK
    AUTHENTICATING --> NEXT_STOP: 불일치 / AUTH_FAIL
    DELIVERING --> DELIVERING: PickPouch(DECK) ok / ORDER_DONE
    DELIVERING --> NEXT_STOP: 이 정거장 주문 끝
    NEXT_STOP --> DEPARTING: 남은 정거장
    NEXT_STOP --> RETURNING: 없음 / RETURNED
    RETURNING --> IDLE: GoToZone(dock) arrived / DOCKED
    state "어느 상태든" as ANY
    ANY --> RESETTING: Reset
    RESETTING --> IDLE: RESET_DONE
```

### 주문 상태

트립 상태와 별개로 주문(봉투)마다 하나씩 간다. `/orders/status` 로 나간다.

```text
ACCEPTED → DISPENSED → LOADED → DELIVERED        (오케스트레이터의 주장)
                 ↘ ABORT      ↘ HOLD_RETURN / ABORT / TIMEOUT
```

- `DELIVERED` 는 "놓고 잠금 이벤트를 냈다"는 주장이다. `SUCCESS` 는 `event_logger` 가 `/evaluator/cabinet` 에서 그 봉투를 그 보관함에서 본 경우에만 run 기록에 쓴다.
  주장은 `DELIVERED` 인데 관측이 없으면 run 기록은 `ABORT`(reason `eval_not_observed`)다. 오케스트레이터는 평가 토픽을 구독하지 않는다.
- `HOLD_RETURN` 은 봉투가 상판 칸에 남아 있는 경우만이다. 봉투가 손을 떠났으면(`dropped`) `ABORT` 다.
- `Deliver` 결과의 `success` = 모든 주문이 `DELIVERED`. 이것도 주장이다.
- 인터페이스 v1.1 에 `OrderStatus.STATE_DELIVERED=2` 를 추가한다([계약 10절](../architecture/delivery-contract-v1.md#10-인터페이스-v11-변경-목록)).

### 정거장

| 유형 | 정거장 목록 | 인증 태그 |
| --- | --- | --- |
| 1인·긴급 | 주문의 환자 침상 1개 | `pt-<환자 ID>` |
| 묶음(병실) | `destination_id` 병실 안에서 주문들의 환자 침상, 주문 풀 순서 | 침상마다 `pt-` |
| 묶음(병동) | `destination_id` 스테이션 1개 | `st-<스테이션 ID>` 1회, 이후 봉투마다 놓기 |

환자 → 침상은 `order_pool.yaml` 이 준다. 긴급은 정거장 논리에 아무 차이가 없다. 차이는 발행기 큐의 순서와 `ARRIVING` 이벤트뿐이다.

### 입력과 명령

FSM 은 아래 입력만 받고 아래 명령만 낸다. 노드는 이 둘을 ROS 로 옮기기만 한다.

| 입력 | 출처 |
| --- | --- |
| `request(goal)` | `Deliver` goal |
| `result(action, goal_id, outcome)` | 액션 결과 |
| `feedback(action, distance_remaining)` | `GoToZone` 피드백 |
| `state(name, value, fresh)` | `at_home`, `base_stopped`, `belt`, `holding` 의 최신값과 신선도 |
| `tag(tag_id, kind, stamp)` | `tag_reads` |
| `tick(now_sim, now_wall)` | 타이머. 타임아웃 판정 |
| `reset(epoch)` | 리셋 요청 |

| 명령 | 뜻 |
| --- | --- |
| `send_goal(action, goal)` / `cancel(action)` | 액션 |
| `call(service, request)` | `Dispense`, `Reset` |
| `emit(event_name, request_id, order_id)` | `Event` 발행 |
| `order_state(order_id, state, reason)` | `OrderStatus` 발행 |
| `finish(success)` | `Deliver` 결과 |

L1 테스트는 "입력 순서 → 명령 순서"를 표로 검사한다. 1인 배송 정상 한 바퀴, guard 미충족 시 무전이, 각 실패 → 종료 상태, 리셋 중간 진입, 이전 epoch 결과 무시.

## 결과

- 만들 것(9/17): `trip_fsm.py`, `dispenser_inventory.py`(2슬롯·FEFO·임계값·정지·재개, 순수), `orchestrator_node.py` 배선, `test_trip_fsm.py`, `test_dispenser_inventory.py`.
- 감수하는 부채: 병렬이 없다. 픽하는 동안 다음 봉투를 배출하지 않는다(시나리오가 벨트 위 1개라 v1 에서는 손해가 없다). AMR 2대는 인스턴스 둘 + 배차기 한 조각이다. 배차기는 FSM 을 바꾸지 않는다.
- 예외 문서(9/22)가 실패 → 종료 상태 표를 확정하면 위 표의 "타임아웃·실패" 열이 그것을 따른다. 상태·명령 집합은 안 바뀐다.
- 재검토 조건: 9/21 회고에서 B+ 항목이 병렬 분기를 요구할 때(예: 적재와 보충을 동시에), 또는 정거장 3개 이상 묶음에서 표가 읽기 어려워질 때. 그때 A 를 다시 본다.

## 롤백

- 조건: 9/18 저녁까지 스텁 한 바퀴가 이 FSM 으로 안 돌거나, 실물 통합에서 상태가 표로 설명되지 않는 경우가 둘 이상.
- 방법: 순서기만 바꾼다. 계약의 이름·이벤트·guard 는 그대로라서 영향 범위는 `rokey_p3_orchestrator` 안이다. 대안 C 로 하루 안에 돌리고, A 는 시연 뒤에만 검토한다.
