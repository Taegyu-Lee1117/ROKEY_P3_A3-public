# 9/17 모닝 스크럼 준비 — 이태규 (navigation + 로봇 자산)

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
- 오늘 할 것: 베이스가 `cmd_vel` 로 움직이는지, 맵, `zones.yaml` PR (아래)
- 막힌 것:

## 스크럼 전에 볼 것 (5분)

전원 공통:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [일정](../../../docs/planning/schedule.md#917-목-p2-준비) | "9/17 (목) P2 준비" 표 | 내 행. 오늘 판정: "Isaac 브릿지가 뜨고 실물 노드 하나가 스텁 하나를 대신한다" |
| [Git 가이드](../../../docs/process/git-start-guide.md#매일-아침-3분) | "매일 아침 3분" | 오늘은 interfaces 가 v1.1 이라 `rm -rf build install log` 뒤 재빌드 |
| [Release v0.2.0](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0) | "알려진 문제" | 실제 실행 0회, zones.yaml 값 전부 0, [ADR 0001](../../../docs/adr/0001-orchestrator-trip-fsm.md) 이 코드와 다른 점 |
| [bringup README](../../../src/rokey_p3_bringup/README.md#스텁-한-바퀴) | "스텁 한 바퀴" 인자 표 | 저녁 첫 교체가 `use_stub_fleet:=false` 다. 내 노드가 첫 실물이다 |
| [유선망](../../../docs/setup/ros2-wired-network.md#1-고정-ip-설정) | 1절, 7절 | `dev03` = `10.10.0.13`. 아직 `.3`/`.4` 면 바꾼다 |

navigation:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [계약 v1 2.2절](../../../docs/architecture/delivery-contract-v1.md#22-주행-navigation) | 주행 | `cmd_vel`, `odom`, fleet state 의 `at_home`·`stopped`, `GoToZone` |
| [계약 v1 3절](../../../docs/architecture/delivery-contract-v1.md#3-프레임과-단위) | 프레임 | `amr_1/odom` 은 AMCL 이, `amr_1/base_link` 는 base_driver 가 낸다 |
| [계약 v1 5절](../../../docs/architecture/delivery-contract-v1.md#5-인터락) | 인터락 | 출발(`GoToZone` 수락)은 `arm/at_home`, 팔 동작은 `base/stopped`. 내가 내는 `base/stopped` 가 팔을 막는다 |
| [navigation README](../../../src/rokey_p3_navigation/README.md) | base_driver, fleet, zones.yaml, launch 와 파라미터, 마스터에서 확인할 것 | 오늘 마스터에서 할 확인 순서 |
| [base_driver_node.py](../../../src/rokey_p3_navigation/rokey_p3_navigation/base_driver_node.py) | 파라미터 | `joint_x/joint_y/joint_yaw` 기본값이 `dummy_base_*` 다. 세준한테 받은 이름으로 바꾼다 |
| [nav2_params.yaml](../../../src/rokey_p3_navigation/config/nav2_params.yaml) | 프레임·토픽 이름 | 계약 3절과 같은지 |
| [zones.yaml](../../../src/rokey_p3_description/config/zones.yaml) | 값 전부 0 | 맵 뽑은 뒤 x/y/yaw 채우는 PR. tol 은 9/19 도킹 측정 뒤. tol 이 0 인 동안 fleet 는 `arrived` 를 안 낸다 |

## 오늘 할 일 (일정 9/17 표)

1. 세준한테 베이스 조인트 이름 3개를 받아 `base_driver` 파라미터에 넣는다.
2. 브릿지가 뜨면 `cmd_vel` 로 베이스가 움직이는지 확인한다.
3. 맵 yaml·png 를 만들고 `zones.yaml` 의 0 을 좌표로 채우는 PR 을 올린다. 리뷰는 세준.
4. AMCL + Nav2 기동.
5. 저녁: `use_stub_fleet:=false` 로 내 노드가 스텁을 대신한다. 오늘 판정의 "실물 노드 하나"가 이것이다.

## 받을 것 → 넘길 것

- 받을 것: 세준 → 베이스 조인트 이름 3개, 브릿지 `/clock`·`joint_states`.
- 넘길 것: `zones.yaml` PR → 세준 리뷰. 맵 파일 위치 → 재범(hosts·배포 기록).

## 판정 미달이면

브릿지가 안 뜨면 노트북에서 `use_stub_sim:=true` 로 두고 `use_stub_fleet:=false` 만 꺼서 인터페이스를 맞춘다.
([일정의 "판정이 미달일 때"](../../../docs/planning/schedule.md#판정이-미달일-때))
