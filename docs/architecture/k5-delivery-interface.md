# K5 인증·전달 v0 — 팔이 필요로 하는 인터페이스

- 작성: Claude Code / 비전·팔 / 비전(Opus-Mac)-P3A3/0919. 2026-09-21.
- 상태: **제안. 결정 44 = A 확정(재범 9/24), 코드 반영 전.** 구현 완료·승인 표시가 아니다. **Isaac L3 미실행.**
- 인증 v0 = **참값 인증**(`scan_tag_source: sim`, `ScanTag`·`CabinetObservation`). 카메라 인증은 v1 옵션이다(재범 결정 9/24, #576). 결정 44(집을 칸 전달, 3절)와는 다른 결정이다.
- 기준: main `5584114`, [배송 계약 v1](delivery-contract-v1.md). 코드는 [PR #414](https://github.com/jaebeom/ROKEY_P3_A3/pull/414)(Draft).
- 범위: **팔(UR5) 쪽 인터페이스만.** orchestrator 의 `Deliver` 상태 머신은 재범 소유라 여기서 정하지 않는다.

**결론부터: 새 액션도 새 메시지도 필요 없다.** 기존 `PickPouch`·`ScanTag`·`TagRead`·`CabinetObservation` 으로 된다.
결정이 필요한 것은 **하나**(집을 칸을 어떻게 전달하는가, 결정 44)이고, 나머지는 opt-in 파라미터로 닫힌다.

---

## 1. 전달 v0 — 기존 `PickPouch` 로 된다

`PickPouch.action` 이 이미 "칸 → 보관함"을 정의하고 있다.

```
string order_id
uint8 source        # SOURCE_BELT=0, SOURCE_DECK=1
int32 target_slot   # 상판 칸 번호. -1 이면 보관함
```

| 무엇 | 값 |
| --- | --- |
| 전달 호출 | `source=SOURCE_DECK`, `target_slot=-1` |
| 놓을 곳 | `cabinet_frame` 파라미터가 가리키는 TF → **`<zone>/cabinet`** |
| 결과 | 기존 `outcome` 그대로(`ok`·`not_detected`·`qr_mismatch`·`grasp_failed`·`dropped`·`timeout`·`rejected_interlock`) |
| 이벤트 | `PICK_ATTEMPT`(detail `deck`) → `POUCH_PICKED` → **`POUCH_PLACED`** |

`POUCH_LOADED` 가 아니라 `POUCH_PLACED` 다 — 지금 코드가 `target_slot < 0` 이면 그렇게 낸다.

### 놓는 높이

`place_z_offset_m = 0.015`. `<zone>/cabinet` 원점이 **"보관함 칸 바닥 윗면의 중심"**(계약 471줄)이고, 상판 칸과
같은 뜻의 면이므로 상판에서 쓰는 값이 그대로 온다: `rest_gap`(0.005) + 봉투 두께(0.010).

봉투 두께가 바뀌면(`--pouch-size` 의 z) 이 값도 같이 바뀐다.

---

## 2. 계약 규칙과의 차이 — v0 은 **QR 없이** 집는다

계약 270줄의 `source=DECK` 규칙은 이렇다.

> 상판에서 **QR 이 `order_id` 인 봉투를 찾아** `<zone>/cabinet` 에 놓는다.

v0 은 YOLO·봉투 QR 을 뒤 카드로 미뤘다. 그러면 검출(`PouchDetection`)을 낼 주체가 없고, `_wait_for_pouch` 가
`source` 와 무관하게 검출을 기다리므로 **전달이 시작조차 못 하고 `not_detected` 로 닫힌다.**

그래서 **`deck_pick_from_frame`(기본 `false`, opt-in)** 을 둔다. 켜면 검출 대신 **칸 TF** 로 파지 자세를 만든다.
봉투가 칸 바닥 윗면(= `deck_slot_*` 원점)에 얹혀 있으므로 흡착면 목표 = **칸 원점 + `pouch_height_m`**(기본 0.01).

**이것은 계약 규칙의 v0 우회다.** 검출을 쓰지 않으므로 **봉투가 실제로 거기 있는지, 그것이 그 주문의 봉투인지
확인하지 않는다.** 그래서 opt-in 이고, 검출이 생기면 끈다. 이 우회가 **결정 44 의 배경**이기도 하다.

---

## 3. 결정 44 — 집을 칸을 어떻게 전달하는가

`source=SOURCE_DECK` 에서 **`target_slot` 은 "놓을 곳"**(보관함이면 −1)이라 **집을 칸을 담을 자리가 없다.**

| 안 | 내용 | 장단 |
| --- | --- | --- |
| **A. `source_slot` 필드 추가** | `PickPouch` 에 `int32 source_slot`(기본 0) | 뜻이 분명하다. **메시지 변경**이라 계약 9절(wire 호환)·백엔드에 알려야 한다 |
| B. `order_id` 로 찾는다 | 팔이 "그 주문을 어느 칸에 넣었는지" 기억해 되쓴다 | 메시지 불변. 다만 **팔이 상태를 갖는다** — 리셋·재기동이 잦은 이 시스템에서 나중에 물린다 |
| C. orchestrator 가 TF 이름을 준다 | 기존 문자열 필드가 없어 사실상 A 와 같다 | — |

**비전·팔 권고는 A. 작전 권고도 A.** → **재범 결정 9/24(#576): A 확정.** `PickPouch` 에 `int32 source_slot` 을 더한다.
코드(`.action`·`_source_slot()`)는 **촬영 뒤 별도 카드**다(작전 9/24). 그때까지 `.action` 은 건드리지 않는다.

그때까지 코드는 **`_source_slot(goal)` 한 함수**가 `0` 을 돌려준다 — v0 한 바퀴는 1인 주문 한 건이라 적재도
전달도 칸 0 이다. **결정이 나면 이 함수 한 줄만 바꾼다.**

---

## 4. 인증 v0 — `scan_tag` 서버는 **팔 노드**다

**재범 결정 9/24(#576)**: 인증 v0 은 아래 `scan_tag_source: sim`(참값 인증)이다. 손 카메라 QR 판독 인증(`camera`)은 v1 옵션이다. 코드 기본값(`camera`)은 이 문서가 바꾸지 않는다 — 한 바퀴 조합은 `demo_v2.sh` 가 `P3_SIM_SENSORS=1` 일 때 `scan_tag_source:=sim` 을 준다.

orchestrator 는 트립마다 `{namespace}/scan_tag`(`ScanTag` 액션)를 부르고, 결과가 OK 가 아니면
`UNREADABLE` → `AUTH_FAIL` 이다. **그 액션의 서버가 UR5 `arm` 노드다.**

v0 은 손 카메라 QR 판독을 뒤로 미뤘는데, 그러면 `tag_standoff_m`(기본 0)·`tool_frame`(기본 빈 값)이 없어
`run_scan_tag` 이 시도하지 않고 `UNREADABLE` 로 닫는다. **즉 그대로 두면 한 바퀴가 인증에서 끊긴다.**

### `scan_tag_source: camera | sim` (기본 `camera` = 지금 동작)

`sim` 이면 **팔을 움직이지 않고** 스테이지가 내는 시뮬 센서값으로 `ScanTag` 결과를 채운다.

| 항목 | 값 |
| --- | --- |
| 토픽 | **`/{ns}/sim/tag_reads`**, 기존 `rokey_p3_interfaces/msg/TagRead` |
| 내용 | `kind=KIND_PATIENT`, `status=STATUS_OK`, `tag_id = "pt-" + patient_id`(계약 7절) |
| 환자 ID 출처 | **주문 풀**(작전 결정). 스테이지가 `--order-pool` 로 `bed → pt-<patient_id>` 표를 만든다 |
| 언제 내나 | **AMR 이 실제로 서 있는 침상**의 인식표. 그것이 스텁이 아니라 센서인 이유다 |

**계약 토픽 `hand_camera/tag_reads` 에 내지 않는다.** 거기는 `perception` 이 쓰는 토픽이라 작성자가 둘이 되고,
이름도 "손 카메라"라 뜻이 맞지 않는다. 토픽을 나누면 **계약 토픽의 단일 작성자가 유지되고**, perception 을
띄우지 않는 조합(빈월드)에서도 된다.

### ⚠️ yaw 가 판정에 들어가야 한다

`bed_a1` 과 `bed_b1` 은 **같은 (x, y) 에 yaw 만 ±π/2 반대**다(통로 하나를 두 줄이 공유한다).
**위치만 보면 못 가른다.** 위치 공차와 yaw 공차 둘 다로 판정한다(zones 의 `tol_xy`·`tol_yaw`).
이것이 빠지면 "다른 침상에서 `AUTH_FAIL`" 이라는 음성 판정이 통과해 버린다.

### fail-closed 둘

- 한 침상에 환자가 둘 이상이면 **스테이지가 기동을 거부**한다(어느 인식표를 낼지 모른다).
- 풀에 없는 침상 앞에서는 **아무것도 내지 않는다** → 팔이 시한까지 기다려 `UNREADABLE`.

### 곁가지 — `sim` 이 함정 하나를 피한다

`camera` 경로는 `tool_frame` 을 쓴다. `/tf` 에 나가는 끝단 프레임은 **`amr_1/flange`** 인데(Isaac 5.1 `ur5.usd` 에
`tool0` prim 이 없다), `flange` 는 `tool0` 과 **원점은 같고 회전이 다르다**(`END_TO_TOOL` = 0.5, 0.5, 0.5, 0.5).
`arm_node` 는 tool0 규약을 가정하므로, 카메라 경로를 켤 때 이 회전을 넣지 않으면 **조용히 돌아간 자세로 간다.**
`sim` 은 팔을 움직이지 않아 이 자리를 통째로 지나간다.

---

## 5. 프레임과 참값

| 무엇 | 이름 | 작성자 | 뜻 |
| --- | --- | --- | --- |
| 보관함 | **`<zone>/cabinet`**(슬래시) | `zones_tf`(주행 launch) | 보관함 칸 바닥 윗면의 중심(계약 471줄) |
| 침상 인식표 | `<zone>/tag` | `zones_tf` | 계약 442줄 |
| 상판 칸 | `<robot>/deck_slot_N` | isaac | 칸 바닥 윗면 중심(결정 23). **N 은 1부터** — `PickPouch.target_slot` 은 0 부터라 `deck_slot_frame_base` 로 맞춘다(결정 28 대기) |

**보관함 참값은 `/evaluator/cabinet`(`CabinetObservation`)이다.** 새 이름을 만들지 않는다.
그 메시지가 **"Operating nodes (orchestrator, arm, fleet) must not subscribe to it; only event_logger does"** 라고
못박고 있으므로 **팔은 구독하지 않는다.** 합격선은 event_logger 가 쓴 run 기록으로 본다.

보관함은 **위가 열린 칸**이어야 한다(작전 결정). 속이 찬 상자 위에 얹으면 `<zone>/cabinet` 이 계약과 다른 것을
가리키고, 참값도 "윗면 위에 있다"는 근사밖에 못 낸다. "월드는 갈아 끼우되 이름·프레임·계약은 같다"가 원칙이다.

---

## 6. 판정 뜻 (결과 전에 고정)

| 무엇 | 뜻 |
| --- | --- |
| 인증했다 | 스테이지가 그 침상의 센서값을 낸 **뒤에** `ScanTag` 가 OK 로 닫히고 `AUTH_OK` 가 찍힌다 |
| 인증 음성 | **AMR 이 다른 침상에 서 있으면 `AUTH_FAIL`.** 통과하면 센서가 아니라 스텁이다 |
| 인증 대기 | 센서값이 오기 전에는 시한까지 기다려 `UNREADABLE` |
| 전달했다 | **`/evaluator/cabinet` 의 `present=true`**(그 침상·그 주문) + `CABINET_LOCKED` → `ORDER_DONE` |

**"놓기 명령 완료"로 세지 않는다.** v0 은 `placement_check` 를 켜지 않으므로 팔의 `ok` 는 "놓기 명령 + 대기"일
뿐이고, 그 구멍이 P32 다. K4 에서 팔의 `ok` 가 아니라 스테이지의 `in_slot=True` 로 판정하기로 한 것과 같은 이유다.

---

## 7. 미확정·미실행

- **결정 44** = A 확정(재범 9/24). 코드 반영(`source_slot` 필드·`_source_slot()`)은 촬영 뒤 별도 카드다. 그때까지 집을 칸은 0 이다.
- **결정 28**(칸 프레임 번호의 기준) 대기. 그때까지 `deck_slot_frame_base` 로 덮는다.
- 인증(`scan_tag_source`)은 **K2 가 main 에 들어간 뒤** 별도 PR 이다 — AMR 이 그 자리에 서 있어야 센서가 성립한다.
- `<zone>/cabinet` 의 TF child 이름 원문을 아직 대조하지 못했다(실습23b 에서 받는다).
- **Isaac L3 미실행.** `--mode ros` 로 UR5 가 돈 적이 한 번도 없다 — K4 가 첫 회차다.
- 이 문서의 어떤 값도 시연 빌드에 들어가지 않았다.
