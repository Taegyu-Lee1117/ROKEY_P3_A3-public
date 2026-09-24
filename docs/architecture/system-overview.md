# 시스템 그림 — PC ↔ 역할 ↔ 노드 ↔ 토픽 (2026-09-24)

상태: **현황 기록**. 계약을 바꾸지 않는다. 기준은 main `66450ae5cb40d1216504bf11fb37f047c6939fca` 의 코드다.
작성 세션: 발표(LOQ)-P3A3/0923. 설계 갭 계획 G4([계획](../analysis/2026-09-24-design-gap-plan.md)).
발표 슬라이드 4장은 이 문서의 그림 파일 [system-overview.svg](system-overview.svg) 를 그대로 쓴다. 그림을 고치면 두 곳이 같이 바뀐다.

![P3 시스템 그림](system-overview.svg)

계약 1절의 **계획 배치**(master01 Isaac, master02 orchestrator, 노트북 fleet·arm)는 [배송 계약 v1](delivery-contract-v1.md)에 있다.
이 문서는 지금 **실제로 띄우는 배치**다. 둘이 다르면 이 문서는 관측이고, 계약은 그대로 둔다.

## 1. PC 와 역할

기동은 `tools/demo_v2.sh up` 하나다. 역할 다섯을 순서대로 띄운다: stage → arm → nav → stack → web.

| 배치 | 무엇을 띄우나 | 근거 |
| --- | --- | --- |
| **기본: 한 PC** | 다섯 역할 전부. `P3_ROLES` 를 비운다 | 골든 회차 전부(`docs/runbooks/hospital-full.md` 3.1절 표, [리하](../reha/README.md)) |
| 두 대 | master01 `P3_ROLES=stage` 먼저. master02 `P3_ROLES="arm nav stack web"` 은 스테이지가 준비된 뒤. 둘 다 `P3_PEER=<상대 IP>` | `tools/demo_v2.sh` 20–22행, [병원 데모 런북](../runbooks/hospital-demo.md) 10절 |

- 두 대 회차는 **한 번**이다. 회차19(`4d01333`, 리하05 B, #240 [5797973069](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5797973069)·[5797973429](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5797973429))다. 계약 합격이다. rtf 0.711 이다. 같은 날 한 PC 골든은 0.686 이다(`bfc8c38` 회차18).
- 해석: 이득이 +0.025 라서 촬영과 기본 실행은 한 PC 로 한다. 두 대 회차를 더 돌린 기록은 없다.

## 2. 역할별 노드

| 역할 | 띄우는 것 | 노드 | 주 인터페이스 |
| --- | --- | --- | --- |
| stage | Isaac Sim 5.1 standalone(Python 3.11, `env -i`) | 씬 · 물리 · 조제기 · 벨트 · M0609 · AMR 합본 · 2D 라이다 · D455 · 참값 센서 · 평가기 · 단계형 리셋 | ROS 타입: `/clock`, `/amr_1/scan`, 관절 상태. JSON(String): `/isaac/pharmacy/*`, `/isaac/amr_1/*`, `/isaac/evaluator/cabinet`, `/isaac/sim/reset_*`, `/isaac/events` |
| arm | `ros2 run rokey_p3_manipulation m0609_arm` | m0609_arm | action `/m0609/refill`, `/m0609/shelf/inventory`, `/m0609/hand_camera/tag_reads`(약통 QR), `/m0609/arm/at_home` |
| nav | `ros2 launch rokey_p3_navigation navigation.launch.py` | fleet · base_driver · zones_tf · dock_origin_tf · Nav2(map_server · controller_server · planner_server · behavior_server · bt_navigator · speed_governor) | action `/amr_1/go_to_zone`, `/amr_1/cmd_vel` → `/amr_1/odom`, map→odom(`localization:=odom`) |
| stack | `ros2 launch rokey_p3_bringup stub_loop.launch.py use_isaac_adapter:=true` | isaac_adapter · orchestrator · event_logger · arm(UR5) · 선택: pouch_detector | action `/deliver`, `/amr_1/pick_pouch`, `/amr_1/scan_tag`. service `/pharmacy/dispense`, `/sim/reset`, `/orchestrator/reset`, `/orchestrator/check_container`. topic `/events`, `/pharmacy/belt`, `/evaluator/cabinet` |
| web | `web/backend` `app.main` + 브라우저 | 관제 백엔드 | action 클라이언트 `/deliver`, service 클라이언트 `/orchestrator/reset`, 토픽 구독(상태 표시) |

- 어댑터를 두는 까닭: Isaac 5.1 의 Python 3.11 은 ROS 2 Jazzy(3.12) 인터페이스 패키지를 import 하지 못한다. Isaac 은 JSON 토픽을 내고, `isaac_adapter` 가 계약 타입으로 옮긴다([ADR 0002](../adr/0002-isaac-json-topics-and-ros-adapter.md)).
- pouch_detector 는 `P3_CAMERA_POUCHES=1` 일 때만 뜬다. 기본은 0 이다. 기본 실행의 봉투 집기는 시뮬 참값 센서 좌표다. 카메라 집기는 v1 옵션이다.

## 3. 누가 누구를 부르나

| 부르는 쪽 | 받는 쪽 | 이름 | 종류 |
| --- | --- | --- | --- |
| web | orchestrator | `/deliver` · `/orchestrator/reset` | action · service |
| orchestrator | isaac_adapter | `/pharmacy/dispense` · `/sim/reset` | service |
| orchestrator | fleet | `/amr_1/go_to_zone` | action |
| orchestrator | arm(UR5) | `/amr_1/pick_pouch` · `/amr_1/scan_tag` | action |
| orchestrator | m0609_arm | `/m0609/refill` | action |
| m0609_arm | orchestrator | `/orchestrator/check_container` | service |
| fleet | Nav2 | `/amr_1/navigate_to_pose`(접근점까지) | action |
| 모든 노드 | event_logger | `/events` | topic |

## 4. 주장 범위(고정)

1. Nav2 는 **접근점까지** 간다. 마지막 0.5 m 는 fleet 안의 **직접 추종기**다. 장애물 회피와 감속기는 거기에 적용하지 않는다.
2. 위치 추정은 **시뮬 도크 기준 TF(odom)** 다. AMCL 은 쓰지 않는다(`localization:=odom`, `dock_origin_tf`).
3. 배송 성공은 orchestrator 의 주장이 아니다. **평가기가 본 보관함**으로 event_logger 가 적는다.

## 5. 확인한 것과 안 한 것

- 확인: 노드 이름·토픽·액션·서비스는 main `66450ae` 의 launch 파일과 노드 코드에서 옮겼다(`src/rokey_p3_*`, `tools/demo_v2.sh`, `web/backend`).
- 미실행: 살아 있는 그래프(`ros2 node list`·`ros2 topic info`)와의 대조. 마스터 슬롯이 필요하다.
- 그림에 없는 것: TF 트리 전체, QoS, `/amr_1/gripper/*`·`/amr_1/arm/*` 같은 보조 토픽. 정적 목록은 [통신 경로와 상태 소유권 점검](../analysis/communication-state-inventory-v1.md)(9/17)에 있다.
