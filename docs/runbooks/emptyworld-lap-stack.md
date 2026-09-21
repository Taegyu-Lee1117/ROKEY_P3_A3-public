# 빈월드 한 바퀴 — 기동 조합 한 장

작성: Claude Code / 통합·정비 / 통합&정비(Opus-Mac)-P3A3/0919, 2026-09-21. 기준 `2e6e9a1`.
카드 K6-prep 1번. **아직 한 번도 이 조합으로 띄운 적이 없다(L3 미실행).**

이 문서가 막으려는 것은 하나다. K1-K5 가 각자 초록인데 **한 바퀴를 띄우는 명령이 없어서**
K6 날 아침에 인자를 손으로 맞추다 하루가 가는 것이다.

**값은 여기 베끼지 않는다.** 구역·경로 값은 장면 기하에 묶여 있고 아직 움직인다(박세준 #408 실측으로
Ridgeback 이 0.93 x 0.79 m 라 시뮬이 장면 치수를 고치는 중이다). 그래서 **파일 경로만** 적는다.

전 구간에서 누가 무엇을 하는지는 [단계별 목록](../planning/empty-world-lap-inventory.md),
작전의 전제와 카드는 [2단계 계획 0절](../planning/integration-resource-two-phase-plan.md)에 있다.

---

## 1. 뜨는 것과 인자

`<repo>` 는 저장소 절대 경로, `<zones>`·`<routes>` 는 아래 2절의 두 파일이다.

| # | 프로세스 | 인자 | 어디서 왔나 | 상태 |
| --- | --- | --- | --- | --- |
| 1 | Isaac 스테이지 `sim/standalone/pharmacy_stage.py` | `--preset emptyworld-loop --amr` **+ M0609 자산 인자**(`--robot-usd`·`--urdf`·`--robot-description`. `demo_v2.sh` 의 `stage_cmd` 가 `P3_M0609` 로 주는 것과 같다) (+ `--amr-start X Y` 는 기본값이 빈월드 `dock_1` 이라 보통 생략) | preset·`--full-loop` #401, `--amr`·`--amr-start` #410 | **둘 다 열린 PR** |
| 2 | 주행 `ros2 launch rokey_p3_navigation navigation.launch.py` | `motion_backend:=waypoints zones_file:=<zones> routes_file:=<routes>` (`use_nav2` 는 건드리지 않는다 — `waypoints` 모드에서는 Nav2 를 안 띄운다) | #407 | **열린 PR** |
| 3 | 스택 `ros2 launch rokey_p3_bringup stub_loop.launch.py` | `use_isaac_adapter:=true pharmacy_only:=false` · `publish_clock:=false emulate_m0609:=false use_stub_m0609:=false` · **`use_stub_fleet:=false`**(실물 주행) · **`use_stub_arm:=false pick_notice:=false use_ur5_arm:=true ur5_arm_params_file:=<파일>`** · `dispenser_file:=` `order_pool_file:=` `run_host:=master02` | `use_ur5_arm`·`ur5_arm_params_file` #403(머지), 나머지는 기존 | **머지됨** |
| 4 | 보충 팔 `ros2 run rokey_p3_manipulation m0609_arm` | `-p use_sim_time:=true -p scene_version:=2 -p v2_seed:=7` | 기존(v0.3.0 시연과 같다) | 머지됨 |
| 5 | 관제 웹 `python -m app.main` | `--allow-commands --order-pool <풀> --zones-file <zones>` | 기존 | 머지됨 |

- **UR5 팔 노드는 3번 안에서 뜬다**(`use_ur5_arm:=true`). 따로 띄우지 않는다.
- 1번의 preset 이 `ur5=True` 와 `ros_pick_stand_in_s=0.0` 을 같이 켠다. 그래서 `--ur5` 와 stand-in 이
  부딪히는 거부(#244)에 걸리지 않는다. preset 에 `--amr` 은 **들어 있지 않다.** 손으로 준다.
- **preset 에 M0609 자산 인자도 없다.** preset 만 주면 M0609 가 얹히지 않은 장면이 뜬다(맥마클2, 9/21).
  그 인자들이 preset 과 겹치거나 부딪히는지는 **실습23b 결과 대기**다.
- 3번의 네 인자(`use_stub_arm`·`pick_notice`·`use_ur5_arm`·`ur5_arm_params_file`)는 한 묶음이다.
  어긋나면 launch 가 노드를 하나도 띄우지 않고 멈춘다([bringup README](../../src/rokey_p3_bringup/README.md) 조합 ④).
- 2번의 `waypoints` 모드는 `map → <namespace>/odom` 을 항등 static TF 로 띄운다. AMCL 이 없기 때문이다.
  odom 과 `odom → amr_1/base_link` 의 작성자는 `base_driver` 하나다(계약 3절).

### UR5 를 세우는 방식 둘 (용어, 재범 9/21)

| 구성 | 스테이지 | 팔 params |
| --- | --- | --- |
| **받침대 UR5** | preset 이 만드는 고정 받침대 위의 UR5 | 받침대용 |
| **AMR 합본** | `--amr-combined <ridgeback_ur5.usd 절대경로>`. 합본이 **자기 팔을 들고 온다** | `joint_names` 가 `ur_arm_*`, `arm_base_frame_convention: base_link` |

- 같은 노드·같은 액션으로 집는다. 달라지는 것은 **스테이지가 팔을 어디에 세우느냐**와 팔 params 다.
- 합본을 켜면 받침대 UR5 는 **안 만들어진다**. 스테이지가 `ur5 pedestal disabled reason=--amr-combined` 를
  찍는다 — **그 줄이 없으면 팔이 둘인 채로 도는 것**이다(시뮬).
- 합본에서는 `/amr_1/joint_states` 가 **9관절 한 메시지**다(베이스 3 + UR5 6). 상자 구성에서는 따로 나갔다.
- 프로필은 `P3_AMR_COMBINED` 로 받는다. **경로가 기계마다 다르다.**
- 자산 파일 이름 `ridgeback_ur5.usd` 는 그대로 둔다(외부 자산명, [naming.md](../process/naming.md)).
  `amr_1` 은 네임스페이스·프레임 이름이라 자산 이름으로 쓰지 않는다.

## 2. 구역·경로 파일 — 같은 절대 경로를 세 곳에

| 파일 | 자리 | 읽는 곳 |
| --- | --- | --- |
| `<zones>` | `src/rokey_p3_description/config/zones.emptyworld.yaml` | 주행 launch `zones_file:=`(fleet·zones_tf 둘을 한 번에), 웹 `--zones-file` |
| `<routes>` | `src/rokey_p3_description/config/routes.emptyworld.yaml` | 주행 launch `routes_file:=` |

- `orchestrator` 는 구역 파일을 **읽지 않는다.** 구역 ID 형식만 본다.
- **세 자리에 같은 값이 들어갔는지 기동 요약에서 확인한다.** 다르면 웹 목록과 실물 주행이 갈린다.
- 빈 쌍도 `waypoints: []` 로 적는다(빠뜨린 것과 비어 있는 것을 구별한다).
- 두 파일의 값은 장면 생성기가 찍고 시험이 "파일 본문 == 생성기 출력" 으로 묶는다(#401·#410).

## 3. 아직 스텁이거나 비어 있는 것

**이 목록이 K6 까지 남은 일이다.**

| 구간 | 지금 | 없는 것 |
| --- | --- | --- |
| 조제·벨트·리셋 | Isaac(실물 경로) | — |
| 보충 | Isaac + `m0609_arm` | — |
| 적재 픽 | **UR5 `arm` 노드로 바뀐다**(#403) | **⑦ 인증보다 먼저 선다.** 팔이 봉투 검출(`hand_camera/pouches`)을 기다리는데 이 조합에서 줄 주체가 없다 — `not_detected` 3 회 뒤 ABORT(#417). 시뮬 봉투 센서 → `isaac_adapter` → `/{ns}/sim/pouches` 로 푼다. **L3 회차도 0 이다** |
| 주행 | **실물 fleet + `waypoints`** (#407) | 회차 0. `--amr` 베이스(#410)도 회차 0 |
| 인증 | K5 v0 | **`scan_tag` 가 OK 를 낼 주체가 없다 — 이 표대로 띄우면 한 바퀴가 ⑦ 에서 `AUTH_FAIL` 로 끝난다.** 시뮬 인식표 센서 → `isaac_adapter` → `/{ns}/sim/tag_reads`, 팔은 `scan_tag_source: sim` 일 때만 구독(카드 K5-auth) |
| 전달·수령 | K5 v0 = 기존 `PickPouch`(`SOURCE_DECK`, `target_slot=-1` → `<zone>/cabinet`), opt-in `deck_pick_from_frame` | **결정 44(`source_slot` 필드) 재범 대기.** v0 은 칸 0 으로 간다 |
| 검출기 | `use_stub_detector` 기본값(스텁) | v0 에서 실물로 바꿀지 **미정** |
| 기동 묶음 | 없음 — 사람이 다섯 줄을 손으로 친다 | **`tools/demo_v2.sh` 빈월드 프로필**(K6-prep 2번, 오늘 밤 Draft) |
| `arm/at_home` 과 UR5 0 자세 | 스폰 자세 `226fdb3` 으로 정리 중 | #419·#417 후속 |
| **`amr_1/base_link` 작성자가 둘** | 스테이지의 UR5 밑동 vs `base_driver`(계약 3절) | **결정 47 대기.** K3 는 `--no-hand-camera` 로 피해 간다 |
| `/evaluator/cabinet` | 지금은 **`stub_sim` 하나**가 낸다. v0.3.0 run 기록의 `SUCCESS` 도 그것이 세웠다 | K5 에서 스테이지가 참값을 내면 **작성자가 둘**이 된다. `stub_sim` 쪽만 끄는 스위치가 필요하다(K5 선행) |
| 지도·위상 | 없음 | `waypoints` 모드는 지도를 쓰지 않는다. Nav2 로 돌아갈 때 필요하다 |

### 인증이 왜 막히나 (코드에서 확인)

1. orchestrator 는 트립마다 반드시 `{namespace}/scan_tag` 를 부르고, OK 가 아니면 `UNREADABLE` →
   `AUTH_FAIL` 이다(`orchestrator_node.py`).
2. 1절 3번 조합은 `use_stub_arm:=false` 라 **`scan_tag` 서버가 UR5 `arm` 노드 하나뿐**이다.
3. `arm` 의 `ScanTag` 는 **판독을 읽기 전에** `tag_view_pose` 를 만든다. `tag_standoff_m` 이 0 이거나
   `tool_frame` 이 비면 거기서 `UNREADABLE` 로 닫는다. 둘 다 v0 의 값이다.
4. `stub_detector` 는 `use_stub_detector` 로만 갈린다(`use_stub_arm` 과 무관). 그래서 그 조합에서도
   `/amr_1/hand_camera/tag_reads` 에 `STATUS_OK` 가 계속 나오고 `arm` 도 그 토픽을 **구독한다.**
   그런데 3번에서 먼저 닫히므로 **그 판독에 닿지 못한다.** 값을 채워 닿게 하더라도 그것은 센서가
   아니라 스텁이다.

## 4. Isaac 없이 먼저 보는 것 (Mac·L2)

K2·K4 회차 전에는 **스테이지를 뺀 나머지가 서로 붙는지**까지만 본다.

- 2·3·5 번만 띄운다. 1번 자리에는 아무것도 넣지 않는다(`/clock` 작성자가 없으므로 `publish_clock` 을
  기본값 `true` 로 두어 `stub_sim` 이 시계를 내게 한다 — 그 한 줄만 표와 다르다).
- 볼 것: `go_to_zone` 서버가 뜨는가, `zones_file`·`routes_file` 을 읽었는가, 웹 `/api/destinations` 의
  `source` 가 `file` 인가, 스택 로그에 `pharmacy_only=False` 가 찍히는가.
- **이것은 붙는지 보는 것이지 한 바퀴가 도는지 보는 것이 아니다.** 조제·픽은 Isaac 없이는 돌지 않는다.

## 4.5 ⑤ 픽이 최종 실패하면 — 운영자가 리셋한다 (재범 결정 50)

**픽에 실패한 봉투는 아무도 치우지 않는다.** 벨트 끝에 그대로 남고, **다음 조제가 막힌다.**

- orchestrator 가 기다리며 남기는 줄: `<request_id>: 배출 대기 N s: 벨트에 봉투가 있다(order_id=…).
  치워지거나 픽될 때까지`. 실습29 에서 36 줄(167 s)이 쌓였다.
- `/pharmacy/belt` 는 `occupied=true at_end=true` 이고 `order_id` 가 그 실패한 주문이다.
  스테이지가 `Dispense` 를 거부하면 그 message 는 `belt_occupied` 다(계약 2.1절의 세 값 중 하나).
- **어댑터가 치울 수 없다.** 실물 UR5 구성은 `pick_notice:=false` 다 — 그것을 켜면 팔이 집기 전에
  Isaac 이 봉투를 치운다(#244). 그래서 그 길은 막혀 있는 것이 맞다.
- **복구는 리셋 하나다.** `POST /api/reset` 이면 새 epoch 에서 벨트가 비고 다음 트립이 나간다.

**기다리지 않는다.** ⑤ 가 최종 실패(`grasp_failed` 재시도까지)로 닫혔으면 그 회차의 그 트립은 끝난 것이고,
배출 대기 줄이 쌓이기 시작하면 바로 리셋한다. 실습29 에서 167 s 를 기다린 것은 회차 시간을 버린 것이다.

## 5. 남은 결정·확인

- 결정 44(`source_slot` 필드) — 재범 대기.
- `use_stub_detector` 를 v0 에서 끌지.
- `ur5_arm_params_file` 의 `home_joint_positions` — **유일한 미측정 값.** 첫 회차에서 잰다.
  그 회차는 홈 이동을 시키지 않는다([bringup README](../../src/rokey_p3_bringup/README.md) 조합 ④).
- 1·2번 PR(#401·#410·#407)이 머지되기 전에는 이 표대로 띄울 수 없다.
