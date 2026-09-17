# rokey_p3_manipulation

M0609 캐니스터 보충, UR5 의 벨트 끝 픽과 침상·스테이션 플레이스. **manipulation 담당**의 단독 영역이다.
같은 담당이 `rokey_p3_perception` 도 소유한다.

- 노드: `ros2 run rokey_p3_manipulation arm`
  - 내는 것: `/<robot>/arm/joint_command` (UR5 6개만 position), `/<robot>/gripper/command`,
    `/<robot>/arm/at_home` (5 Hz, 홈 0.05 rad 이내 + 활성 goal 없음), `/events`
  - 받는 것: `/<robot>/joint_states`, `/<robot>/gripper/holding`, `/<robot>/base/stopped`,
    `/<robot>/hand_camera/pouches`, `/<robot>/hand_camera/tag_reads`, `/pharmacy/belt`, `/events`
  - 파라미터(기본값). 프레임 이름·오프셋·거리는 **마스터에서 확인**하고 덮는다.
    - `robot_id`(`amr_1`), `joint_names`(`shoulder_pan_joint` 등 UR5 표준 6개), `home_joint_positions`(0 × 6), `home_tolerance_rad`(`0.05`)
    - `joint_limits_low/high`(±2π × 6), `command_rate_hz`(`20.0`), `max_joint_speed`(`0.5`)
    - `arm_base_frame`, `deck_slot_frame_prefix`, `cabinet_frame`, `tool_frame`, `hand_camera_frame`(모두 빈 값)
    - `pick_timeout_s`(`60.0`, 계약 7절), `detection_timeout_s`(`5.0`), `detection_max_age_s`(`1.0`, 계약 2.4절), `approach_height_m`(`0.10`)
    - `grasp_z_offset_m`·`place_z_offset_m`(`0.0`), `grasp_settle_s`(`0.5`), `release_settle_s`(`0.3`)
    - `scan_timeout_s`(`30.0`, 계약 7절), `tag_standoff_m`(`0.0`. 0 이면 `ScanTag` 를 시도하지 않고 `UNREADABLE`)
- 순수 로직: `pick_permission.py` — 벨트 정지, 봉투 정지, AMR 도킹 완료 셋이 모두 참일 때만 픽.
- 순수 로직: `reset_fence.py` — 리셋 barrier 울타리(`ResetFence`)와 sim 정지 감시(`ClockWatch`). 두 팔 노드가 같이 쓴다.
- **리셋 barrier 울타리(계약 6절 0):** `RESET_BEGIN`(새 epoch)부터 같은 epoch 의 `RESET_DONE` 까지 관절·그리퍼 명령을 내지 않는다.
  실행 중 goal 은 멈추고(abort), 홈 복귀는 접고, finally 의 복귀도 시작하지 않고, 새 goal 은 거부한다. 초기 자세는 isaac 리셋이 되돌린다.
  `RESET_DONE` 에서 캐시를 버리고 `ClockWatch` 기준을 다시 잡는다(sim time 이 작아져도 멈춤으로 안 본다). 중복·이전 epoch 신호는 무시한다.
  명시적 cancel 이면 원래부터 홈 복귀를 시작하지 않는다(M0609 는 시작한다). `RESET_BEGIN` 없이 `RESET_DONE` 만 오면 기존 동작 그대로다.
- 순수 로직: `ur5_kinematics.py` — UR5 표준 DH 정기구학, 감쇠 최소자승 수치 역기구학, 관절 한계·해 선택 규칙.
  DH·관절 이름·관절 한계는 표준값이고 USD 자산과 다를 수 있다. **마스터에서 확인**하고 노드 파라미터로 덮는다.
- 서버: `/<robot>/pick_pouch` (`PickPouch`, 60 s sim)
  - guard 는 계약 5절: `base/stopped` true 이고 1.0 s 이내, `source=BELT` 면 `belt.at_end` true 이고
    `belt.order_id == goal.order_id`. unknown 은 허가가 아니다
  - `hand_camera/pouches` 에서 QR 이 `order_id` 인 봉투를 고르고, optical frame → 팔 베이스 프레임
    변환은 `header.stamp` 의 TF 로 한다(계약 3절)
  - `outcome` 은 계약 2.3절의 일곱 값 중 하나. 인터락 위반은 수락 후 abort + `rejected_interlock` 이다
    (거부한 goal 에는 result 를 못 싣는다. 스텁 팔도 같다)
  - **결과를 돌려준 뒤에** 홈으로 간다. 콜백 안에서 복귀를 끝내면 `ARM_HOME` 이 `LOAD_DONE`·
    `ORDER_DONE` 을 앞질러 계약 2.6절 순서가 어긋난다. 복귀가 끝날 때까지 `at_home` 은 false 다
  - 내는 이벤트: `PICK_ATTEMPT`, `POUCH_PICKED`, `POUCH_LOADED`(상판) 또는 `POUCH_PLACED`(보관함), `ARM_HOME`
- 서버: `/<robot>/scan_tag` (`ScanTag`, 30 s sim)
  - 손 카메라를 `<zone>/tag` 에 대고 `tag_reads` 를 기다린다. 시한 안에 못 읽으면 `STATUS_UNREADABLE`
  - 인터락 위반은 abort + `UNREADABLE`, 못 읽은 것은 succeed + `UNREADABLE`. 스텁 팔과 같은 규칙이다
  - **끝나고 홈으로 가지 않는다.** 계약 2.6절에서 `AUTH_OK` 와 `POUCH_DETECTED` 사이에 `ARM_HOME` 이 없다

## m0609_arm

M0609 보충 팔. `ros2 run rokey_p3_manipulation m0609_arm`. 계약 2.1절 M0609 항목과 2.3절 `/m0609/refill`.

- 내는 것: `/m0609/arm/joint_command` (6개 position), `/m0609/gripper/command`, `/m0609/arm/at_home` (5 Hz), `/events` (`REFILL_DONE`)
- 받는 것: `/m0609/joint_states`, `/m0609/gripper/holding`, `/events` (`RESET_BEGIN` 이면 울타리를 닫고, `RESET_DONE` 이면 캐시를 버리고 goal 로 홈을 떠났으면 다시 복귀한다)
- 리셋 barrier 울타리는 UR5 와 같다(`RESET_BEGIN` 부터 같은 epoch 의 `RESET_DONE` 까지 명령 0건). 다른 점: barrier 를 지난 goal 은 finally 에서
  복귀하지 않고, `RESET_DONE` 뒤 새 `joint_states` 로 홈 밖이면 기존대로 스스로 복귀한다.
- 서버: `/m0609/refill` (`Refill`, 90 s sim). 인터락은 없다. M0609 는 고정이라 베이스가 없다.
- 순수 로직: `refill_sequence.py` — 슬롯별 waypoint 순서(선반 접근 → 잡기 → 들기 → 슬롯 접근 → 삽입 → 후퇴), 보간, 도착 판정, 로트 ID. `test/test_refill_sequence.py` 가 L1 이다.
- v0 는 **관절 waypoint 티칭**이다. 선반·슬롯은 시나리오 2절대로 고정 좌표라 비전이 없고, M0609 DH 는 아직 확인하지 못해 IK 를 두지 않았다.
  파라미터 `shelf_approach_joints`, `shelf_grasp_joints`, `slot_a_approach_joints`, `slot_a_insert_joints`, `slot_b_approach_joints`, `slot_b_insert_joints`, `home_joint_positions` (각 6개, 기본 0 = 아직 안 쟀다).
- 나머지 파라미터(기본값): `robot_id`(`m0609`), `joint_names`(`joint_1` 에서 `joint_6`), `home_tolerance_rad`(`0.05`), `waypoint_tolerance_rad`(`0.05`),
  `waypoint_timeout_s`(`10.0`), `joint_limits_low/high`(M0609 자산 한계: `joint_3` ±2.618 rad(±150°), 나머지 ±2π(±360°). sim README·마클2 master02 자산), `command_rate_hz`(`20.0`), `max_joint_speed`(`0.5`), `refill_timeout_s`(`90.0`, 계약 7절),
  `grasp_settle_s`(`0.5`), `release_settle_s`(`0.3`), `hold_timeout_s`(`2.0`), `open_loop`(`false`).
- 결과 `lot_id` 는 지어내지 않는다. goal 에 lot 이 있으면 그대로 되돌리고, 없으면(지금 `Refill` goal 에는 없다) 빈 값이다. `REFILL_DONE` detail 도 lot 없이 `<item_id> slot <a|b>` 다.
  로트·유통기한 데이터는 orchestrator 재고 모듈 것이다(계약 2.1절 끝, 재고는 `dispenser.yaml` 선반 값). 그래서 orchestrator 의 "다르다" 경고가 정상 경로에서 나오지 않는다.
- 관절 한계: 보충을 시작하기 전에 이 슬롯이 갈 자세 넷(`shelf_approach`, `shelf_grasp`, `slot_<a|b>_approach`, `slot_<a|b>_insert`)과 `home_joint_positions` 를 한계와 비교한다.
  하나라도 밖이면 한 관절도 움직이지 않고 `success=false` 다. 로그 한 줄에 파라미터·관절·값·한계를 적는다(예: `slot_a_insert_joints joint_3=2.8000 가 한계 [-2.6180, 2.6180] 밖이다`).
  홈 복귀 목표가 한계 밖이어도 보내지 않는다. 경계값은 안이다. teach 값의 `joint_6` 이 실행마다 2π 갈리는 것(3.7457, -2.5352, -3.7749)은 모두 ±2π 안이라 통과한다.
  다른 자산이면 `joint_limits_low/high` 로 덮는다.
- 실패: 잡은 뒤 `hold_timeout_s` 안에 `holding` 이 true 가 안 되면, 이송 중(들기·슬롯 접근·삽입 자세에서 열기 전) `holding` 이 false 가 되면(낙하), waypoint 에 `waypoint_timeout_s` 안에 못 가면, 90 s 를 넘기면 `success=false`. 취소는 `canceled`.
- 홈 복귀: **성공·실패는 홈에 돌아온 뒤 결과를 낸다.** 결과 직후 `at_home` 이 true 라 orchestrator 의 다음 goal 은 홈에서 시작한다.
  돌아오는 동안은 goal 이 활성이라 `at_home` 이 false 다. 복귀가 시한 안에 안 끝나도 보충 결과는 바꾸지 않고(장착은 끝났다) 결과 뒤 다시 복귀한다.
  **취소는 결과를 곧바로 낸 뒤 간다.** orchestrator 의 drain·대체 goal 이 종결을 `cancel_wait_s`(10 s wall)까지만 기다리기 때문이다.
  복귀 시간은 대략 (후퇴 자세와 홈의 관절 차 최댓값) ÷ `max_joint_speed` 다. 계약 6절 2 가 M0609 홈·그리퍼·캐니스터를 isaac 리셋 범위에 넣지만,
  이 노드는 그와 별개로 리셋 중 끊긴 복귀를 되살리고 취소 뒤 리셋 전까지 홈 밖에 머물지 않으려고 스스로 홈으로 간다.
  goal 로 홈을 떠난 뒤 `RESET_DONE` 이 오면 새 `joint_states` 로 복귀를 다시 시작한다. 이미 홈이면 명령을 내지 않는다. `ARM_HOME` 은 내지 않는다(계약 2.6절에서 m0609/arm 은 `REFILL_DONE` 만).
- 닫힌 루프(기본 `open_loop:=false`)는 `/m0609/joint_states` 가 1.0 s 안에 없으면 관절 명령을 내지 않는다. 그래서 **joint_states 없이 띄우면 모든 `Refill` 이 `success=false`** 로 끝난다.
- `open_loop:=true` 면 `joint_states`·`holding` 없이 시퀀스를 낸다. 도착·낙하 판정을 건너뛴다. stub_sim 의 M0609 흉내도 브릿지도 없을 때만 쓴다.
- 마스터에서 확인할 것(9/17 기준 **모두 미확인**): USD 조인트 이름 6개(기본 `joint_1`-`joint_6`), 관절 한계, waypoint 7개 티칭, 그리퍼 `holding` 이 M0609 에도 오는지.
- **기종 관측(미결정):** 9/17 master01 Isaac 씬의 매니퓰레이터 prim 경로가 `/World/manipulator/m0617/…` 였다(재범 사진. 이 세션은 씬을 직접 보지 않았다).
  계약·코드·이 README 는 M0609 다. M0609 와 M0617 중 무엇으로 갈지는 정하지 않았다(스크럼에서 결정할 것). 정해질 때까지 이름·토픽은 `m0609` 그대로다.
- 스텁 한 바퀴에서 이 노드로 바꾸려면 `stub_loop.launch.py use_stub_m0609:=false` 로 stub_arm 의 `/m0609/refill` 을 끄고 이 노드를 따로 띄운다. launch 는 이 노드를 띄우지 않는다.
  stub_sim 이 `emulate_m0609`(기본 true)로 `/m0609/joint_states`·`/m0609/gripper/holding` 을 흉내 내므로 `open_loop` 없이 닫힌 루프로 돈다:
  `ros2 run rokey_p3_manipulation m0609_arm --ros-args -p use_sim_time:=true`
- 검증: L1 은 `test/test_refill_sequence.py`. L2 는 `rokey_p3_bringup/test/test_m0609_loop.py` 다. stub_sim 흉내와 이 노드(`open_loop=false`)를 띄워
  `Refill` 성공과 `REFILL_DONE` 1건을 보고, 흉내를 끄면 같은 goal 이 실패하는지도 본다.
  orchestrator 의 `Refill` 클라이언트(#58)는 재고에 보충 요청이 있으면 `/m0609/refill` 을 부른다(orchestrator README 보충 절).
