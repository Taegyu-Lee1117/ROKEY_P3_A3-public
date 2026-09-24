# ROS2 연동 표 (병원 시연, as-built)

상태: **현황 기록 (9/25)**. main `e9fa2e8` 의 코드를 읽어 적었다. 계약을 바꾸지 않는다.
코드와 [계약 v1](delivery-contract-v1.md)이 다르면 비고에 적는다. 어느 쪽이 맞는지는 이 문서가 정하지 않는다.

- 기준 기동은 병원 시연이다(`tools/demo_v2.sh`, `P3_WORLD=hospital`, [hospital-demo 런북](../runbooks/hospital-demo.md)). 로봇 네임스페이스는 `amr_1` 이다.
- QoS 약어는 계약 2절이다. 코드의 함수는 `rokey_p3_orchestrator/ros_qos.py` 17–34행이다. 모두 KEEP_LAST 다.

| 약어 | 함수 | reliability | durability | depth |
| --- | --- | --- | --- | --- |
| S | `sensor_qos` | best effort | volatile | 5 |
| R | `reliable_qos` | reliable | volatile | 10 |
| H | `heartbeat_qos` | reliable | volatile | 1. 5 Hz 로 낸다. 1.0 s wall 동안 안 오면 unknown 이다 |
| L | `latched_qos` | reliable | transient local | 인자 |

- "wall" 주기는 스테이지 루프의 `time.monotonic()` 기준이다(`pharmacy_stage.py` 3234행). sim 시간 기준이 아니다.
- "미측정"은 코드에서 계산한 값이라는 뜻이다. 회차에서 잰 적이 없다.

## 1. `/clock` 과 `use_sim_time`

| 항목 | 값 | 근거 | 계약 |
| --- | --- | --- | --- |
| 발행자 | Isaac OmniGraph `OnPlaybackTick → ROS2PublishClock`. 스테이지 PC 하나뿐이다 | `sim/standalone/p3sim/minimal_clock.py` 41·172–192행, `pharmacy_stage.py` 1013행 | [2.1](delivery-contract-v1.md#21-시뮬레이터가-내고-받는-것-simulation) |
| QoS | rmw 기본(reliable·volatile), queue 10 | `minimal_clock.py` 43–46행 | 계약은 R |
| 주기 | 렌더 틱마다. 병원 preset `render_every` 2 라 약 30 Hz 로 계산된다. **미측정** | `pharmacy_stage.py` 172·186·550–551·590행 | 계약 목표 60 Hz(98–105행)와 다르다 |
| 발행자 하나 확인 | 스테이지가 다른 PC 면 `Publisher count` == 1 이어야 하고, 2 s 안에 sim 시간이 흘러야 한다. 같은 PC 면 기동 전 0 이어야 한다. 기동 뒤에는 수만 찍는다 | `tools/demo_v2.sh` 498–527·633–656·793·858행 | [1.1](delivery-contract-v1.md#11-실제-배치-924) |
| 스텁 시계 | `publish_clock:=false` 로 끈다. 스텁 sim 은 `use_sim_time = not publish_clock` | `demo_v2.sh` 425행, `stub_loop.launch.py` 311행 | |
| `use_sim_time` | 전 노드 true | 아래 | [4](delivery-contract-v1.md#4-시간epochstale) |

`use_sim_time: true` 를 넣는 곳:

- `stub_loop.launch.py` 266행: orchestrator, order_generator, event_logger, isaac_adapter, arm, pouch_detector, m0609_detector 등(286–360행).
- `navigation.launch.py` 42·74행: base_driver, fleet, zones_tf, dock_origin_tf.
- `nav2.launch.py` 40·68행: Nav2 전 노드, speed_governor. `nav2_params.yaml` 16행 등에도 있다.
- `demo_v2.sh` 366행: m0609_arm 을 `-p use_sim_time:=true` 로 띄운다. launch 밖이다.
- 팔·m0609 팔·pouch_detector 는 false 면 경고를 남긴다(`arm_node.py` 460행, `m0609_arm_node.py` 305행, `pouch_detector_node.py` 98행).
- 웹(`web_gateway`)은 설정하지 않는다(`ros_bridge.py` 96행, 미확인). 신선도는 wall 로 잰다. 그래서 표시에는 영향이 없다.
- 하트비트·watchdog 타이머는 wall 이다(`base_driver_node.py` 71행, `fleet_node.py` 200행, `isaac_adapter.py` 233행). 계약 4절(608행)과 같다.

## 2. TF 트리

```
map ─(dock_origin_tf, /tf_static)─ amr_1/odom ─(base_driver, /tf)─ amr_1/base_link
 │                                                                   ├─ amr_1/lidar_link          (Isaac, /tf_static)
 │                                                                   ├─ amr_1/hand_camera_optical (Isaac, /tf)
 │                                                                   └─ amr_1/ur_arm_base_link    (Isaac, /tf_static)
 │                                                                        ├─ amr_1/ur_arm_*_link   (Isaac, /tf)
 │                                                                        └─ amr_1/deck_slot_1..N  (Isaac, /tf_static)
 └─ pharmacy/*, <zone>/cabinet, <zone>/tag, pharmacy/belt_end            (zones_tf, /tf_static)
```

| 변환 | 발행자 | 주기 | 근거 | 계약 |
| --- | --- | --- | --- | --- |
| `map → amr_1/odom` | 병원(`localization:=odom`): `dock_origin_tf`. 도크 x·y 만큼 옮긴 정적 TF, yaw 0. 기본(`amcl`)이면 AMCL | 한 번(`/tf_static`) | `navigation.launch.py` 37·63–65·92–93행, `dock_origin_tf_node.py` 50–60행, `demo_v2.sh` 376–378행 | [3](delivery-contract-v1.md#3-프레임과-단위) 451행(시뮬 전용 예외), [ADR 0003](../adr/README.md) 초안(#699) |
| `amr_1/odom → amr_1/base_link` | base_driver | `joint_states` 새 stamp 마다. `/amr_1/odom` 과 짝이다. 같은 stamp 는 건너뛴다 | `base_driver_node.py` 65·120–155행 | 3절 453–459행 |
| `base_link` 아래 센서·팔·상판 칸 | Isaac(`amr_base.publish_tf`). 정적: `ur_arm_base_link`·`deck_slot_*`·`lidar_link`. 동적: `ur_arm_*_link`·`hand_camera_optical` | 동적은 OmniGraph 틱마다(미측정) | `amr_base.py` 802–876행, `pharmacy_stage.py` 1406–1407행 | 3절 461–493행 |
| zone 프레임 | zones_tf(`zones.yaml`) | 한 번(`/tf_static`) | `zones_tf_node.py` 26행 | 3절 495–501행 |

- 규칙: 변환마다 발행자는 하나다. Isaac 은 `map`·`odom` 을 자식으로 내지 않는다(3절 483–484·503–506행).
- Isaac 은 `amr_1/base_link` 자체를 내지 않는다. 쓰는 쪽은 base_driver 다(`amr_base.py` 15·808–810행).
- M0609 손 카메라(`m0609/hand_camera_optical`)의 TF 는 없다([QR 배치와 카메라](qr-camera-layout.md) 42행).

## 3. 이미지·스캔

| 토픽 | 발행자 | 해상도 | 주기 | QoS | 구독자 | 근거 | 계약 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/amr_1/hand_camera/image_raw`·`camera_info` | Isaac `amr_base.add_hand_camera`(합본 AMR, D455 몸체) | 1280×800(`P3_CAMERA_RESOLUTION`. 스테이지 기본은 640×480) | ≤ 10 Hz(`--camera-max-hz` 10, render 30 Hz → 2틱 건너뜀). 미측정 | 스테이지 코드는 best effort, volatile, depth 2 | pouch_detector(`P3_CAMERA_POUCHES=1` 일 때만) | `amr_base.py` 700–800행, `sensors.py` 15–17·42–50행, `demo_v2.sh` 164·313행 | [2.1](delivery-contract-v1.md#21-시뮬레이터가-내고-받는-것-simulation) 125–132행(S depth 2, ≤ 10 Hz) |
| `/m0609/hand_camera/image_raw`·`camera_info` | Isaac `canister_qr.M0609HandCamera` | 960×600 | ≤ 10 Hz | 스테이지 코드는 best effort, volatile, depth 2 | m0609 검출기 → `/m0609/hand_camera/tag_reads` | `canister_qr.py` 255–318행, `pharmacy_stage.py` 464·468·1338–1343행, `demo_v2.sh` 331–332행(`P3_CONTAINER_QR=1`) | [QR·DB·카메라 계약](qr-db-camera-contract-v1.md) |
| `/amr_1/scan` | Isaac RTX 2D 라이다(`ROS2RtxLidarHelper`, frame `amr_1/lidar_link`) | — | 헬퍼 기본값. 코드에 없다. 미측정 | 헬퍼 기본값. 코드에 없다 | Nav2 local·global costmap(`topic: <robot_namespace>/scan`), AMCL(`scan_topic: scan`, odom 모드에서는 안 띄움) | `amr_base.py` 538·597–647행, `demo_v2.sh` 307행, `nav2_params.yaml` 20·174·222행 | 2.1 116–123행(S, 10 Hz) |

- `a1_pick` 은 ROS 토픽이 아니다. 뷰포트 캡처 시점이다(`p3sim/views.py` 67행, [촬영 샷리스트](../presentation/hospital-demo-shotlist.md) 59행).
- `/amr_1/front_camera`(계약 134–141행, 기본 꺼짐)는 Isaac 구현을 찾지 못했다(미확인).
- 원샷 촬영은 구현되지 않았다. 카메라는 계속 낸다([QR 배치와 카메라](qr-camera-layout.md) 32–46행).

## 4. Isaac JSON 브리지 13 토픽

Isaac 은 `std_msgs/String` JSON 을 낸다. `isaac_adapter` 가 계약 이름·타입으로 바꾼다([ADR 0002](../adr/0002-isaac-json-topics-and-ros-adapter.md)).

- 이름과 QoS 는 `sim/standalone/p3sim/bridge.py` 16–37·47–69행에 있다. 어댑터 쪽 거울은 `isaac_adapter.py` 99–113·191–235행이다.
- 스테이지 쪽 노드는 `isaac_pharmacy_stage`(`pharmacy_stage.py` 3348–3373행), 어댑터 노드는 `isaac_adapter` 다.

| # | JSON 토픽 | 방향 | QoS | 주기 | 어댑터 쪽 계약 이름(타입, QoS) | 계약 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `/isaac/pharmacy/dispense_request` | ROS → Isaac | R | 호출마다 | 서비스 `/pharmacy/dispense`(`Dispense`)의 요청 | [2.1](delivery-contract-v1.md#21-시뮬레이터가-내고-받는-것-simulation) |
| 2 | `/isaac/pharmacy/dispense_response` | Isaac → ROS | R | 요청마다 | 같은 서비스의 응답 | 2.1, [7](delivery-contract-v1.md#7-id타임아웃재시도) 시한 |
| 3 | `/isaac/sim/reset_request` | ROS → Isaac | R | 호출마다 | 서비스 `/sim/reset`(`Reset`)의 요청 | 2.1, [6](delivery-contract-v1.md#6-리셋-barrier) |
| 4 | `/isaac/sim/reset_response` | Isaac → ROS | R | 요청마다 | 같은 서비스의 응답 | 2.1, 6 |
| 5 | `/isaac/pharmacy/belt` | Isaac → ROS | H | 5 Hz wall | `/pharmacy/belt`(`BeltState`, H) | 2.1 |
| 6 | `/isaac/events` | Isaac → ROS | L 500 | 바뀔 때(`DISPENSED`·`POUCH_AT_END`) | `/events`(`Event`, L 500) | [2.6](delivery-contract-v1.md#26-이벤트-누가-무엇을-내는가) |
| 7 | `/isaac/pharmacy/pick_notice` | ROS → Isaac | R | `POUCH_PICKED` 마다. 병원 시연은 끈다(`pick_notice:=false`, `demo_v2.sh` 400행) | `/events` 의 `POUCH_PICKED` 에서 | 계약에 없다(`sim/README.md` 606행) |
| 8 | `/isaac/pharmacy/belt_observation` | Isaac → ROS | H | 5 Hz wall(`--belt-observation`) | `/pharmacy/belt/observation`(`BeltObservation`, H) | [11.6](delivery-contract-v1.md#116-병행-관측-토픽) |
| 9 | `/isaac/amr_1/gripper/state` | Isaac → ROS | H | 10 Hz wall(`--gripper-command-seq`) | `/amr_1/gripper/state`(`GripperState`, H) | 11.6 |
| 10 | `/isaac/amr_1/gripper/command_seq` | ROS → Isaac | R | 명령마다 | `/amr_1/gripper/command_seq`(`GripperCommand`, R) | 11.6 |
| 11 | `/isaac/amr_1/pouches` | Isaac → ROS | H | 10 Hz wall(`--sim-sensors`) | `/amr_1/sim/pouches`(`PouchDetectionArray`, H, `sim_pouches`) | 2.x 에 없다. 계약 [2.4](delivery-contract-v1.md#24-인식-perception)의 `hand_camera/pouches` 는 카메라 경로 |
| 12 | `/isaac/amr_1/tag_reads` | Isaac → ROS | H | 5 Hz wall. 인식표가 범위 안일 때만 | `/amr_1/sim/tag_reads`(`TagRead`, H, `sim_tag_reads`) | 2.x 에 없다(11과 같음) |
| 13 | `/isaac/evaluator/cabinet` | Isaac → ROS | L 50 | 5 Hz wall | `/evaluator/cabinet`(`CabinetObservation`, L 50) | 2.1 |

- 11–13 의 주기는 `truth_sensors.py` 38·40·97행이다. 5 는 `pharmacy_stage.py` 3282–3291행, 9 는 3276–3281행이다.
- 브리지 밖 JSON 이 하나 더 있다. `/m0609/shelf/inventory`(`std_msgs/String`, L 1)는 `isaac_m0609_stage` 가 바뀔 때 직접 내고, m0609 팔과 웹이 읽는다(`m0609_refill_stage.py` 936–940행). 넣어서 세면 14 다.

## 5. 이벤트·주문 상태·그 밖 계약 토픽

| 토픽 | 타입 | 발행자 | 구독자 | 주기 | QoS | 계약 |
| --- | --- | --- | --- | --- | --- | --- |
| `/events` | `Event` | orchestrator(`orchestrator_node.py` 241행), arm(`arm_node.py` 509행), m0609_arm(340행), pouch_detector(115행), isaac_adapter(194행). 조제기 이벤트는 orchestrator 가 낸다 | event_logger, status_monitor, web, order_generator, arm·m0609_arm·pouch_detector·isaac_adapter(리셋), fleet | 바뀔 때 | L 500. **fleet 만 R 10** — 다시 떠도 `RESET_DONE` 을 재생하지 않게 일부러 그렇게 했다(`fleet_node.py` 194–197행) | [2.5](delivery-contract-v1.md#25-오케스트레이션), 2.6 |
| `/orders/status` | `OrderStatus` | orchestrator(242행) | event_logger, status_monitor, web | 바뀔 때 | L 50 | 2.5 |
| `/pharmacy/dispenser/status` | `DispenserStatus` | orchestrator(243·289행) | status_monitor, web | 바뀔 때 + 1 Hz | L 1 | 2.5 |
| `/amr_1/arm/at_home` | `Bool` | arm(`arm_node.py` 491·532행) | orchestrator, fleet, status_monitor, web | 5 Hz | H | [2.3](delivery-contract-v1.md#23-팔-manipulation) |
| `/m0609/arm/at_home` | `Bool` | m0609_arm(336·387행) | status_monitor, web | 5 Hz | H | 2.1 214–221행 |
| `/amr_1/base/stopped` | `Bool` | fleet(`fleet_node.py` 176·200행) | orchestrator, arm, status_monitor, web | 5 Hz wall | H | [2.2](delivery-contract-v1.md#22-주행-navigation) |
| `/amr_1/gripper/holding` | `Bool` | Isaac(`joint_states` 와 같은 주기) | arm, orchestrator, status_monitor, web | 20 Hz wall | H | 2.1 152–159행 |
| `/amr_1/joint_states` | `JointState` | Isaac(`isaac_amr_1_*`) | base_driver, arm | 20 Hz wall(`amr_base.COMMAND_HZ`) | best effort 5 | 2.1 107–114행 |
| `/amr_1/cmd_vel` | `Twist` | Nav2 controller_server, fleet 추종기(마지막 구간) | base_driver(0.5 s 없으면 0) | 20 Hz | R | 2.2 |
| `/amr_1/odom` | `Odometry` | base_driver(62행) | fleet, Nav2 | `joint_states` 마다 | R | 2.2 |
| `/amr_1/speed_limit` | `nav2_msgs/SpeedLimit` | speed_governor(`speed_governor_node.py` 49–51·74행) | controller_server | 1 Hz 재발행 | reliable, transient local, depth 1 | [10.3](delivery-contract-v1.md#103-amr_1speed_limit-신설-923) |
| `/amr_1/initialpose` | `PoseWithCovarianceStamped` | fleet(178행), `RESET_DONE` 뒤 한 번 | AMCL(odom 모드에서는 안 띄움) | 한 번 | R 10 | 2.2 249–255행 |
| `/amr_1/base/docked` | `DockingState` | fleet, opt-in(`publish_docking_state`, 기본 꺼짐) | 없음 | — | H | 11.6 |

## 6. 액션·서비스

| 이름 | 타입 | 서버 | 클라이언트 | 시한 | 계약 |
| --- | --- | --- | --- | --- | --- |
| `/deliver` | `Deliver` | orchestrator(277행). cancel 거부 | order_generator, web | 트립 600 s sim | 2.5, 7 |
| `/amr_1/go_to_zone` | `GoToZone` | fleet(205행) | orchestrator | 120 s(load·dock)·180 s(병동) sim | 2.2, 7 |
| `/amr_1/pick_pouch` | `PickPouch` | arm(534행) | orchestrator | 60 s sim | 2.3, 7 |
| `/amr_1/scan_tag` | `ScanTag` | arm(541행) | orchestrator | 30 s sim | 2.3, 7 |
| `/m0609/refill` | `Refill` | m0609_arm(389행) | orchestrator | 90 s sim, 3회 | 2.1, 7 |
| `/pharmacy/dispense` | `Dispense` | isaac_adapter(234행) | orchestrator | 2 s wall(기본). 병원은 `P3_DISPENSE_TIMEOUT_S` 30 s | 2.1, 7 |
| `/sim/reset` | `Reset` | isaac_adapter(235행) | orchestrator | 30 s wall | 2.1, 6 |
| `/orchestrator/reset` | `Reset` | orchestrator(280행). 응답은 곧바로 ok 다. barrier 완료가 아니다 | web | — | 6 |
| `/orchestrator/check_container` | `CheckContainer` | orchestrator(`pharmacy_db:=true` 일 때, 285행) | m0609_arm(`container_check` 일 때, 368행) | 팔 쪽 2 s wall | [QR·DB·카메라 계약](qr-db-camera-contract-v1.md) 2.3 |

## 7. 코드와 계약이 다른 곳

| 곳 | 계약 | 코드 |
| --- | --- | --- |
| `/clock` 주기 | 60 Hz(2.1) | 렌더 틱마다, 병원 약 30 Hz(계산값, 미측정) |
| `/amr_1/joint_states` 주기 | 30 Hz(2.1) | 20 Hz wall(`amr_base.py` 30행) |
| `/amr_1/gripper/holding` 주기 | 10 Hz(2.1) | `joint_states` 와 같은 20 Hz wall |
| `/evaluator/cabinet` 주기 | 바뀔 때 + 1 Hz(2.1) | 5 Hz wall(`truth_sensors.py` 97행) |
| `/amr_1/speed_limit` QoS | R(10.3) | reliable + transient local, depth 1 |
| `/amr_1/initialpose` depth | R depth 1(2.2) | depth 10 |
| `/pharmacy/dispense` 병원 시한 | 10 s(7) | `P3_DISPENSE_TIMEOUT_S` 기본 30 s(`demo_v2.sh` 128행. 10 s 에서 `not_ready` 거부 3회) |
| `/m0609/arm/at_home` 구독 | orchestrator 가 구독(2.1) | orchestrator 구독을 찾지 못했다(`orchestrator_node.py` 260–275행) |
| 여벌 AMR 카메라 주기 | — | `P3_AMR_COUNT` > 1 의 여벌은 `1/render_dt` 로 계산해 약 5 Hz 다(`pharmacy_stage.py` 1285–1287행). 첫 대는 10 Hz |
| JSON 토픽 목록 | [ADR 0002](../adr/0002-isaac-json-topics-and-ros-adapter.md) 41행·`sim/README.md` 600–606행은 앞 6–7개만 적는다 | 13개(8–13 은 나중에 더했다) |

## 8. 확인하지 않은 것

- `/clock`, 동적 TF, `/amr_1/scan` 의 실제 주기. 회차에서 `ros2 topic hz` 로 잰 기록이 없다.
- `/amr_1/scan` 의 QoS 와 Nav2 costmap 구독 QoS. 둘 다 저장소에 설정이 없다(헬퍼·Nav2 기본값).
- `/amr_1/front_camera` 의 Isaac 구현.
- 웹과 status_monitor 의 `use_sim_time`.
