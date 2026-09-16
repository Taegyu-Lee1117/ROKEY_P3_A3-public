# rokey_p3_navigation

occupancy map, AMCL, Nav2, 복도 keepout 마스크, 적재 위치·도크 도킹, 대기 열 이동. **navigation 담당**의 단독 영역이다.
사람 인식 노드는 `rokey_p3_perception` 에 작은 PR 로 넣고 manipulation 담당이 리뷰한다.

이름·QoS·프레임·인터락은 [배송 한 바퀴 계약 v1](../../docs/architecture/delivery-contract-v1.md) 이 정한다.
이 패키지는 그 이름을 바꾸지 않는다.

## 노드

| 노드 | 하는 것 |
| --- | --- |
| `base_driver` | `cmd_vel` → dummy 조인트 속도, `joint_states` → `odom` 과 TF |

```bash
ros2 run rokey_p3_navigation base_driver
ros2 run rokey_p3_navigation fleet        # 아직 뼈대다
```

## 순수 로직 (L1, ROS import 없음)

| 모듈 | 무엇 |
| --- | --- |
| `zones.py` | 구역 ID 규칙 |
| `base_kinematics.py` | 베이스 변환 두 개(`cmd_vel` → 조인트 속도, 조인트 → `odom`) |

## base_driver

Ridgeback 베이스는 바퀴 물리가 아니라 **world 축** dummy 조인트 셋(prismatic x, prismatic y, revolute z)의
속도 제어다([시나리오 1절 자산 표](../../docs/planning/scenario.md#시뮬-자산-후보)).
`cmd_vel` 은 `amr_1/base_link` 기준이므로 현재 yaw 로 돌려서 내보낸다.

| 방향 | 이름 | 타입 | QoS |
| --- | --- | --- | --- |
| 받음 | `/amr_1/cmd_vel` | `geometry_msgs/Twist` (`amr_1/base_link` 기준) | R |
| 받음 | `/amr_1/joint_states` | `sensor_msgs/JointState` (dummy 3개 + UR5 6개) | S |
| 냄 | `/amr_1/base/joint_command` | `sensor_msgs/JointState` (dummy 3개, `velocity`) | R, 20 Hz |
| 냄 | `/amr_1/odom` | `nav_msgs/Odometry` (`amr_1/odom` → `amr_1/base_link`) | R |
| 냄 | `/tf` | `amr_1/odom` → `amr_1/base_link` | |

- `odom` 은 dummy 조인트 위치 그대로다. **노이즈 없음, 공분산 0.** run 기록에 그 사실을 적는다.
- `odom` 의 `twist` 는 `child_frame_id` 기준이라 world 속도를 yaw 만큼 반대로 돌린 값이다.
- `joint_states` 의 `velocity` 가 비어 있으면 위치 차이로 속도를 만든다. 0 으로 두면
  `fleet` 의 `base/stopped` 가 항상 참이 되어 팔 인터락이 무너진다.
- stale 판정과 명령 주기는 계약 4절대로 **steady clock(wall)** 이다. `cmd_vel` 0.5 s, `joint_states` 1.0 s.
  둘 중 하나라도 끊기면 0 속도를 계속 낸다. 정지를 Isaac 의 watchdog 에만 맡기지 않는다(계약 5절 "정지 보장").
  메시지 `stamp` 는 sim time 이다.

| 파라미터 | 기본값 | 비고 |
| --- | --- | --- |
| `robot_namespace` | `amr_1` | 토픽 이름 앞부분 |
| `joint_x`, `joint_y`, `joint_yaw` | `dummy_base_x`, `dummy_base_y`, `dummy_base_yaw` | **자리표시자. USD 조인트 이름은 마스터에서 확인한다** |
| `command_rate_hz` | `20.0` | |
| `cmd_vel_timeout_s` | `0.5` | wall |
| `joint_states_timeout_s` | `1.0` | wall |

이름이 틀리면 노드가 `joint_states 에 dummy 조인트 ... 가 없다` 를 5 s 마다 찍고 0 만 낸다.

## 마스터에서 확인할 것

- dummy 조인트 3개의 USD 이름. `ros2 topic echo /amr_1/joint_states --once` 의 `name` 배열.
