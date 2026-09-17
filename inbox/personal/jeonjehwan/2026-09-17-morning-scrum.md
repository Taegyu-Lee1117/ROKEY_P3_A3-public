# 9/17 모닝 스크럼 준비 — 전제환 (manipulation + perception)

- 상태: unreviewed
- 작성자: 임재범 초안. 본인이 고쳐 쓴다
- 작성일: 2026-09-17
- 출처: [일정 9/17 표](../../../docs/planning/schedule.md#917-목-p2-준비), [Release v0.2.0](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0), 계약 v1(proposed)
- 검토 기한: 2026-09-17 스크럼
- 관련 이슈: 없음
- 승격 위치: 미정. 스크럼 뒤 버려도 된다

안건은 [모닝 스크럼](../../topics/morning-scrum/README.md).

## 스크럼에서 말할 것 (2분)

- 어제 한 것:
- 오늘 할 것: master02 설치, UR5 관절 확인, QR 실측 (아래)
- 막힌 것:

## 스크럼 전에 볼 것 (5분)

전원 공통:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [일정](../../../docs/planning/schedule.md#917-목-p2-준비) | "9/17 (목) P2 준비" 표 | 내 행. 오늘 판정: "Isaac 브릿지가 뜨고 실물 노드 하나가 스텁 하나를 대신한다" |
| [Git 가이드](../../../docs/process/git-start-guide.md#매일-아침-3분) | "매일 아침 3분" | 오늘은 interfaces 가 v1.1 이라 `rm -rf build install log` 뒤 재빌드 |
| [Release v0.2.0](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0) | "알려진 문제" | 실제 실행 0회, zones.yaml 값 전부 0, [ADR 0001](../../../docs/adr/0001-orchestrator-trip-fsm.md) 이 코드와 다른 점 |
| [bringup README](../../../src/rokey_p3_bringup/README.md#스텁-한-바퀴) | "스텁 한 바퀴" 인자 표 | 내 스텁은 `use_stub_arm`, `use_stub_detector` 둘이다 |
| [유선망](../../../docs/setup/ros2-wired-network.md#1-고정-ip-설정) | 1절, 7절 | `dev02` = `10.10.0.12`. 아직 `.3`/`.4` 면 바꾼다 |

manipulation + perception:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [계약 v1 2.1절](../../../docs/architecture/delivery-contract-v1.md#21-시뮬레이터가-내고-받는-것-simulation) | joint_command, gripper | 팔 관절 명령과 그리퍼 명령이 어느 토픽으로 나가는지 |
| [계약 v1 2.3절](../../../docs/architecture/delivery-contract-v1.md#23-팔-manipulation) | 팔 | `PickPouch`, `ScanTag`, `ARM_HOME` 이벤트 |
| [계약 v1 2.4절](../../../docs/architecture/delivery-contract-v1.md#24-인식-perception) | 인식 | detector 는 yolo 또는 color(폴백). 요청 시각보다 1.0 s 이상 오래된 판독은 쓰지 않는다(`detection_max_age_s`) |
| [계약 v1 5절](../../../docs/architecture/delivery-contract-v1.md#5-인터락) | 인터락 | `PickPouch`·`ScanTag` 는 `base/stopped` 가 true 이고 1.0 s 이내일 때만 수락. 벨트에서 집을 때(`source=BELT`)는 `belt.at_end` 와 `belt.order_id == goal.order_id` 까지 |
| [manipulation README](../../../src/rokey_p3_manipulation/README.md) | 전체 | 마스터에서 확인할 것 |
| [perception README](../../../src/rokey_p3_perception/README.md#마스터에서-확인할-것) | "마스터에서 확인할 것" | 오늘 실측 순서 |
| [arm_node.py](../../../src/rokey_p3_manipulation/rokey_p3_manipulation/arm_node.py) | 파라미터 | `joint_names`(UR5 기본), `home_joint_positions`(전부 0), `arm_base_frame/tool_frame/hand_camera_frame/cabinet_frame`(빈 문자열). 브릿지가 뜨면 채운다 |
| [pouch_detector_node.py](../../../src/rokey_p3_perception/rokey_p3_perception/pouch_detector_node.py) | 파라미터 | `detector`(기본 color), `yolo_weights`, `qr_min_size_px`(0 = 안 거름), `pouch_width_m/pouch_distance_m`(0). 오늘 손 카메라로 실측할 값 |
| [장비 목록](../../../docs/setup/host-inventory.md) | 사양 표 | `master02` 행이 비어 있다. 설치 뒤 채운다 |

## 오늘 할 일 (일정 9/17 표)

1. master02 에 CUDA·ultralytics·OpenCV 설치. 끝나면 [장비 목록](../../../docs/setup/host-inventory.md) master02 사양 행을 채운다.
2. 세준한테 UR5 관절 이름 6개를 받아 `arm` 파라미터에 넣는다. 브릿지가 뜨면 관절이 움직이는지 확인한다.
3. 손 카메라 이미지로 QR 판독 거리·해상도·`qr_min_size_px` 를 실측한다.
4. Surface Gripper 명령 경로는 세준과 정한다.

## 받을 것 → 넘길 것

- 받을 것: 세준 → UR5 조인트 이름 6개, 손 카메라 토픽, 그리퍼 명령 경로.
- 넘길 것: QR 실측값(거리·해상도·`qr_min_size_px`) → 재범(계약 2.4절 파라미터 기본값 정정).

## 판정 미달이면

브릿지가 안 뜨면 노트북에서 `use_stub_sim:=true` 로 두고 `use_stub_arm:=false` 로 인터페이스만 맞춘다. master02 설치는 브릿지와 무관하게 진행한다.
([일정의 "판정이 미달일 때"](../../../docs/planning/schedule.md#판정이-미달일-때))
