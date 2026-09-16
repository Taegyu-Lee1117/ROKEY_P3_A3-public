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
- 받는 액션(예정): `rokey_p3_interfaces/action/PickPouch`, `Refill`
