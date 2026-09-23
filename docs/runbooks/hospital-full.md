# 병원 전 구간 한 바퀴 (P3_WORLD=hospital)

순서는 이렇다. 웹 주문이다. M0609 가 보충한다. 조제한다. 봉투는 씬 컨베이어로 창구 A1 롤러 끝까지 간다. 합본 AMR 의 UR5 가 집어 트레이에 싣는다. Nav2 로 병상까지 간다. 협탁에 내려놓는다. 도크로 복귀한다. 그 다음 `ORDER_DONE` 이다. 재범 결정 #527 이다. preset 은 #553 이다.

마스터에서 도는 병원 회차는 **창 모드 전 구간 한 바퀴 하나**다(재범 9/23). 기동만·보충만 같은 부분 회차는 돌리지
않는다. 확인이 필요하면 오프라인(usd-core·단위 시험)으로 하고 Isaac 은 한 바퀴 안에서 본다.

## 1. 조제실 입력을 먼저 만든다

씬과 조제기에서 base 와 워크셀을 함께 만든다. 한 번만 하면 된다. 씬이 바뀌면 다시 한다. 조제기 에셋이 바뀌면 다시 한다. 준비기가 바뀌면 다시 한다.

```bash
~/isaacsim/python.sh $REPO/sim/standalone/prepare_workcell_integration.py \
  --base-usd $REPO/sim/scenes/hospital_navigationv1.usda \
  --dispenser-usd $REPO/src/rokey_p3_description/models/dispenser/dispenser.usdc \
  --output ~/markle_tmp/m2-hospital-base-<SHA>
```

- stdout 한 줄: `{"cells": 18, "obstacles": …, "round_center": [-8.05, 11.115, 0.98], "collision": {"shelf": "boxes", …}}`
- 같은 폴더의 `dispenser-placement.json` 이 조제기 검사 결과다(`scene_geometry: PASS`).
- `pxr` 이 없으면 준비기가 스스로 Kit 을 headless 로 띄운다. 회차가 아니라 입력 만들기다.
- **실습37 의 `integrated-09/base.usda` 를 그대로 쓰지 않는다.** 그 파일은 원통 투입구를 (+0.30, −0.10, 0) 옮겨 저작했다. 그래서 조제기 검사에서 멈춘다. 재범 9/22 결정 #496 이다. 투입구를 옮기지 않는다.
  그 회차의 입력은 `experiments/fixtures/hospital-integrated-09/` 에 보존돼 있다 — 재현 자료이지 실행 입력이 아니다.

## 2. 한 바퀴

```bash
P3_WORLD=hospital P3_SIM_SENSORS=1 \
  P3_AMR_COMBINED=<ridgeback_ur5.usd> P3_M0609=<M0609 자산 루트> \
  P3_HOSPITAL_SCENE=~/markle_tmp/m2-hospital-base-<SHA>/base.usda \
  P3_WORKCELL_LAYOUT=~/markle_tmp/m2-hospital-base-<SHA>/workcell.json \
  P3_DISPENSER_FILE=$REPO/src/rokey_p3_orchestrator/config/dispenser.hospital-v0.yaml \
  P3_DOMAIN=<도메인> tools/demo_v2.sh up
# 웹에서 ord-0001(bed_a1) 한 건. 끝나면 tools/demo_v2.sh down
```

| 값 | 기본 | 뜻 |
| --- | --- | --- |
| `P3_WORKCELL_LAYOUT` | 없음 (**필수**) | 1절이 만든 `workcell.json`. 비우면 기동이 멈춘다 — 빈월드 조제실로 되돌아가는 길은 없다(재범 9/23) |
| `P3_HOSPITAL_SCENE` | `sim/scenes/hospital_navigationv1.usda` | 1절이 만든 `base.usda` 를 준다. 기본값(씬 원본)은 조제실이 없다 |
| `P3_AMR_COMBINED` | 없음 (**필수**) | 합본 ridgeback_ur5. 병원에서 봉투를 집는 팔이 이것이다 |
| `P3_DISPENSER_FILE` | 없음 (**필수**) | `dispenser.hospital-v0.yaml` 이면 한 바퀴에 모듈 보충(기동 직후)과 원통 보충(첫 봉투 뒤)이 각각 난다 |
| `P3_AMR_START` | `-8.238 4.169` | `zones.hospital.yaml` 의 `dock_1` |
| `P3_ZONES`·`P3_ROUTES`·`P3_ORDER_POOL` | `*.hospital.yaml` | 주행·웹·스테이지가 같은 파일을 받는다(`up` 이 대조하고 다르면 멈춘다) |
| `P3_BELT_TIMEOUT_S` | `60` | 잰 운반 34.58 s(#240)보다 넉넉히 |
| `P3_DISPENSE_TIMEOUT_S` | `10` | 어댑터가 Isaac 조제 응답을 기다리는 wall 시한. 계약 기본 2 s 로는 병원 틱이 길어 거부된다 |
| `P3_STAGE_TIMEOUT_S` | `900` | 병원은 충돌체를 굽느라 기동이 길다 |
| `P3_ARM_READY` | `완료 종류: .*cylinder` | 팔이 종류별 집계 뒤 찍는 줄. 18칸이라 빈월드의 `16/16칸` 을 기다리면 안 된다 |
| `P3_CAMERA_POUCHES` | `0` | v0 는 참값 센서 집기. 1 이면 카메라 집기이고 팔 params 기본이 camera 판으로 바뀐다 |
| `P3_STAGE_ARGS` | 없음 | 스테이지에 더 줄 인자. 예 `--seed 7 --workcell-empty-cells 6` (약통 시드 배치) |

## 3. 판정 다섯 장면

앞 장면을 못 넘으면 뒤는 보지 않는다.

| # | 장면 | 보는 줄 | 기준 |
| --- | --- | --- | --- |
| ① | 조제실이 섰다 | `workcell_stock seed=… present=…/18`, `canister_settle … max_move_m=`, `v2 계획 캐시 종류별: cylinder=9/9 module=9/9. 완료 종류: cylinder, module` | 약통이 판 위에 서 있고(움직임 5 mm 미만) 18칸이 다 풀린다 |
| ② | M0609 보충 두 번 | `refill_ros released … target=round` 와 `… target=module`, `REFILL_DONE` | 종류마다 한 번씩. 병원 prim 과의 touch 0 |
| ③ | 봉투가 A1 끝까지 | `hospital_conveyor … "bodies":19,"node_targets":19`, `hospital pouch_at_end … in_sensor_zone=True` | `sim_s_since_dispense` ≤ 60(잰 값 34.58), `pouch_left_belt` 0줄 |
| ④ | 합본이 집어 싣는다 | `pouch placed … in_slot=True offset_xy=`, `PickPouch … ok` | 트레이 칸 안. 놓기 오차는 기록만 한다 |
| ⑤ | 병상·복귀·주문 | `GoToZone bed_a1` SUCCEEDED, `bed_a1/cabinet present=true`, `ORDER_DONE`, AMR 이 도크 | 주행 touch 0, 주문 1건 완료 |

### 3.1 골든 회차

같은 골든 SHA 로 돈 회차를 한 줄씩 적는다. 기록은 `docs/reha/`, 원문은 #240 이다.

| 날짜 | SHA · 장비 · 구성 | 다섯 장면 | DELIVERED · touch · rtf | 원문 · 기록 |
| --- | --- | --- | --- | --- |
| 9/23 23:23 | `4d01333` · master02 · 합본 **N=2**(`amr_2` dock 대기) | 5/5 | **state 는 2 다. DELIVERED 다.** /Amr/ touch 는 0 이다. rtf 는 0.429 다. stall 은 1 이다 | #240 5796814149 다. [리하04](../reha/reha-04.md) 다. 촬영 2대 판정을 충족한다. 감속기는 `여유 모름` 이다. 50 % 로 고정이다. #620 이다 |

## 4. 알려진 실패와 원인 (2026-09-23)

같은 자리를 두 번 밟지 않게 남긴다. "고침" 은 그 SHA 부터 안 난다는 뜻이다.

| 원문 | 원인 | 고침 |
| --- | --- | --- |
| `add_base_scene: ValueError: Inlets/PillSupport geometry/anchor transform override` | 실습37 base.usda 가 원통 투입구를 (+0.30, −0.10, 0) 옮겨 저작했다. 기동 검사가 #496 결정대로 막는다 | 준비기로 base·workcell 을 다시 만든다 (`3cf412c`) |
| `ModuleNotFoundError: No module named 'pxr'` | master02 는 Kit 앱 없이 `pxr` 을 내놓지 않는다 | 준비기가 스스로 headless Kit 을 띄운다 (`c66c882`) |
| `hospital_conveyor: 컨베이어 노드가 가리키지 않는 몸체다` | 준비기가 씬 컨베이어 그래프를 꺼서 노드가 안 보였다(비활성 프림은 `Usd.PrimRange` 가 건너뛴다) | `/World/Conveyor` 아래는 건드리지 않는다 (`39d1ce5`) |
| `getMaterialFromInternalFaceIndex … returning NULL` 419,292줄, rtf 0.32 | 약통 18개가 선반 삼각 메시 위에 늘 닿아 매 스텝 접촉 보고 | 약통 접촉 문턱 5 N + 선반을 상자 충돌체로 (`396958e`·`232931c`) |
| 선반 위 모듈이 기울어 떨어지고 위층이 떠 보인다 | `convexDecomposition` 껍질이 판을 두껍게·기울게 만들었다 | 층 판마다 잰 두께의 얇은 상자 + 모서리 기둥 넷 (`232931c`) |
| 봉투가 출발점에 그대로, `belt note=at_end_timeout` | Play 뒤 첫 스텝에서 잰 표면 속도가 0 으로 돌아갔다 | 매 틱 맞춰 둔다(`4ef1cb4`) + 끝 롤러 처리(`41725ff`) |
| `v2 계획 캐시: 9/18칸`, 원통 아홉이 `넣기(round) — 후보 1/2곳` | 기준 투입구가 실습37 자리보다 안쪽이라 레일 후보 둘이 다 떨어졌다 | `rail_round` 에 yaw 0 후보 넷 추가 → 18/18 (`3b76030`) |
| `waypoint 도착 못 함 (10.0 s sim)` → `grasp_pose: 이동 실패` | `joint_states` 공백 0.67–1.13 s 동안 시한만 갔다 | 상태 공백은 시한에서 뺀다 + 남은 관절 차를 남긴다 (`35fb28a`) |
| `PickPouch … not_detected (검출 0건)` | 트레이 칸에 든 봉투를 **세계 속도**로 막았다. 차체와 같이 움직이니 0 이 아니다 | 칸 안 봉투는 정지 조건을 보지 않는다 (`5cb6542`) |
| `Dispense …: 거부로 답한다. 2 s 안에 응답이 없다` | 계약 기본 2 s(wall)가 병원 틱(0.67–1.13 s) 두세 개다 | 병원만 10 s (`5cb6542`) |
| `up 중단(arm)`, `완료 종류:` 줄이 안 나온다 | 파일 계획 캐시가 모든 칸을 채우면 precompute 가 안 돌아 요약이 안 나갔다 | 요약이 밀려 있으면 풀 것이 없어도 돌린다 (`fe12f5d`) |

아직 안 고친 것: **틱이 긴 것 자체**(rtf 0.375, `joint_states` 공백). 틱이 0.25 s 를 넘으면
`loop stall wall_s=… recent_calls=…` 가 그 틱의 호출을 남긴다 — 그 줄로 원인을 가린다.
약통 QR `container_refused … reason=unreadable` 은 QR·카메라 담당 몫이다.

## 5. 같이 볼 것

- [컨베이어 L3 런카드](l3-sim-conveyor.md) RC-6 — I1·I2 와 명령 원문
- [병원 주행 L3](hospital-nav-l3.md) — Nav2 구성과 지도
- [실습38 인계](practice38-handoff.md) — 1350개 진열과 18칸의 차이
- `experiments/fixtures/hospital-integrated-09/` — 9/22 성공 회차의 입력 사본(재현 자료)
