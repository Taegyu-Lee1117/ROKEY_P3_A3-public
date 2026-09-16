# rokey_p3_manipulation

M0609 캐니스터 보충, UR5 의 벨트 끝 픽과 침상·스테이션 플레이스. **manipulation 담당**의 단독 영역이다.
같은 담당이 `rokey_p3_perception` 도 소유한다.

- 노드: `ros2 run rokey_p3_manipulation arm`
  - 내는 것: `/<robot>/arm/joint_command` (UR5 6개만 position), `/<robot>/gripper/command`,
    `/<robot>/arm/at_home` (5 Hz, 홈 0.05 rad 이내 + 활성 goal 없음), `/events`
  - 받는 것: `/<robot>/joint_states`, `/<robot>/gripper/holding`, `/<robot>/base/stopped`, `/events`
  - 파라미터: `robot_id`, `joint_names`, `home_joint_positions`, `home_tolerance_rad`,
    `joint_limits_low/high`, `command_rate_hz`, `max_joint_speed`, `arm_base_frame`
- 순수 로직: `pick_permission.py` — 벨트 정지, 봉투 정지, AMR 도킹 완료 셋이 모두 참일 때만 픽.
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
- 받는 액션(예정): `rokey_p3_interfaces/action/Refill`
