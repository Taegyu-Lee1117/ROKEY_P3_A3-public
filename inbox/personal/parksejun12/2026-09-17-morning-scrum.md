# 9/17 모닝 스크럼 준비 — 박세준 (simulation)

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
- 오늘 할 것: 조인트 이름 9개 넘기기, standalone 로드 파일 v0 (아래)
- 막힌 것:

## 스크럼 전에 볼 것 (5분)

전원 공통:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [일정](../../../docs/planning/schedule.md#917-목-p2-준비) | "9/17 (목) P2 준비" 표 | 내 행. 오늘 판정: "Isaac 브릿지가 뜨고 실물 노드 하나가 스텁 하나를 대신한다" |
| [Git 가이드](../../../docs/process/git-start-guide.md#매일-아침-3분) | "매일 아침 3분" | 오늘은 interfaces 가 v1.1 이라 `rm -rf build install log` 뒤 재빌드 |
| [Release v0.2.0](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0) | "알려진 문제" | 실제 실행 0회, zones.yaml 값 전부 0, [ADR 0001](../../../docs/adr/0001-orchestrator-trip-fsm.md) 이 코드와 다른 점 |
| [bringup README](../../../src/rokey_p3_bringup/README.md#스텁-한-바퀴) | "스텁 한 바퀴" 인자 표 | `use_stub_sim` 이 흉내 내는 것 = 내 브릿지가 대신할 것 |
| [유선망](../../../docs/setup/ros2-wired-network.md#1-고정-ip-설정) | 1절, 7절 | `dev04` = `10.10.0.14`. 아직 `.3`/`.4` 면 바꾼다 |

simulation:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [계약 v1 1절](../../../docs/architecture/delivery-contract-v1.md#1-노드와-배치) | 노드와 배치 | 브릿지는 master01. 이미지는 master01 → master02 한 경로만 |
| [계약 v1 2.1절](../../../docs/architecture/delivery-contract-v1.md#21-시뮬레이터가-내고-받는-것-simulation) | 시뮬레이터가 내고 받는 것 | `/clock`, scan, joint_states, joint_command, 손 카메라, `/pharmacy/belt`, `/sim/reset`, `/evaluator/cabinet` 의 이름·QoS. 오늘 만들 토픽이 전부 여기다 |
| [계약 v1 3절](../../../docs/architecture/delivery-contract-v1.md#3-프레임과-단위) | 프레임 | `map` == Isaac world 원점·축. 로봇 링크 TF 는 Isaac 이 낸다 |
| [계약 v1 6절](../../../docs/architecture/delivery-contract-v1.md#6-리셋-barrier) | 리셋 barrier | `/sim/reset` 이 언제 무엇을 돌려줘야 하는지 |
| [bringup README](../../../src/rokey_p3_bringup/README.md#스텁이-지키는-것과-흉내-내는-것) | "스텁이 지키는 것과 흉내 내는 것" | stub_sim 이 흉내 내는 목록 = 실물 브릿지가 대신할 목록 |
| [sim/README](../../../sim/README.md) | 빌드 셸과 Isaac 셸 분리 | `P3_SCENE_PATH`. `sim/standalone/` 은 아직 없다. 오늘 만드는 자리 |
| [zones.yaml](../../../src/rokey_p3_description/config/zones.yaml) | 형식만 | 값 채우는 PR 은 태규가 올리고 내가 리뷰 |

## 오늘 할 일 (일정 9/17 표)

1. **제일 먼저** USD 조인트 이름 9개를 넘긴다. 베이스 3개는 태규, UR5 6개는 제환. 둘 다 이 이름을 기다린다.
2. standalone 로드 파일 v0 을 만든다. 넣을 것은 씬, ROS 브릿지(`/clock`, `/amr_1/scan`, `/amr_1/joint_states`, 손 카메라 10 Hz 이하), `/sim/reset` 스텁, `/pharmacy/belt` 다.
3. master02 와 노트북에서 `/clock` 수신 확인.
4. Surface Gripper 명령 경로를 제환과 정한다.

## 받을 것 → 넘길 것

- 받을 것: 없음. 내가 시작점이다.
- 넘길 것: 조인트 이름 9개(오전 중), `/clock` 수신 확인 결과, `zones.yaml` PR 리뷰(태규 PR 이 오면).

## 판정 미달이면

브릿지가 안 뜨면 재범과 둘이 9/18 오전까지 붙는다. 나머지는 노트북에서 `use_stub_sim:=true` 로 인터페이스만 맞춘다.
([일정의 "판정이 미달일 때"](../../../docs/planning/schedule.md#판정이-미달일-때))
