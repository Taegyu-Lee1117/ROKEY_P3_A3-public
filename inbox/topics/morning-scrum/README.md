# 모닝 스크럼

- 상태: unreviewed
- 담당: 임재범(진행). 각자 자기 준비 메모를 고친다
- 기한: 매일 아침. 이 파일은 **9/17 (목)** 회차
- 관련 이슈: 없음
- 질문: 오늘 판정을 저녁까지 통과하려면 누가 무엇을 먼저 해야 하는가

매일 아침 10분 스크럼의 안건이다. 회차마다 이 README 를 갱신한다.
개인 준비 메모는 `inbox/notes/YYYY-MM-DD-<handle>-morning-scrum.md` 에 둔다.
여기 적힌 것은 검토용이다. 결정은 이슈·PR·ADR 에만 있다.

## 9/17 (목) 회차

### 오늘의 판정

**"Isaac 브릿지가 뜨고 실물 노드 하나가 스텁 하나를 대신한다."**
([일정 9/17](../../../docs/planning/schedule.md#917-목-p2-준비))

어젯밤 상태:

| 항목 | 상태 |
| --- | --- |
| `v0.1.0` (P0 뼈대) | 702bc2a 에 태그. [Release](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.1.0) 있음 |
| `v0.2.0` (P1 스텁 한 바퀴) | 1ce5a02 에 태그. [Release](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0) 있음. CI 에서만 통과, 사람이 돌린 적 없음 |
| 실제 ROS·Isaac 실행 | 0회 |
| `zones.yaml` | 값 전부 0 |

### 진행 (10분)

| 순서 | 누가 | 무엇 | 시간 |
| --- | --- | --- | --- |
| 1 | 재범 | "v0.2.0 은 어제 저녁 CI 통과. 오늘 판정은 위 문장." 노트북 스텁 한 바퀴 결과 | 1분 |
| 2 | 세준 → 태규 → 제환 → 재범 | 어제 한 것 / 오늘 할 것 / 막힌 것. 자기 메모의 "스크럼에서 말할 것" | 각 2분 |
| 3 | 전원 | 아래 결정 3개 | 1분 |

### 결정 3개

| # | 결정할 것 | 제안 |
| --- | --- | --- |
| 1 | 계약 v1·ADR 0001 을 proposed → accepted 로 바꾸는 시점 | 스텁 한 바퀴를 사람이 한 번 돌린 뒤. 오늘 아침 재범 |
| 2 | 봇 머지 금지, 보호 규칙 | 오늘 오전 재범이 켠다: 사람 리뷰 1명, up-to-date 필수, 봇 머지 금지 |
| 3 | 유선망 포트 3·4 교대 순서 | 오전 세준 + 태규(브릿지 → 베이스), 오후 제환 + 재범 |

### 전원이 스크럼 전에 볼 것 (5분)

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [일정](../../../docs/planning/schedule.md#917-목-p2-준비) | "9/17 (목) P2 준비" 표 | 내 행. 오늘 판정 문장 |
| [Git 가이드](../../../docs/process/git-start-guide.md#매일-아침-3분) | "매일 아침 3분" | 오늘은 interfaces 가 v1.1 이라 `rm -rf build install log` 뒤 재빌드 |
| [Release v0.2.0](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0) | "알려진 문제" | 실제 실행 0회, zones.yaml 값 전부 0, [ADR 0001](../../../docs/adr/0001-orchestrator-trip-fsm.md) 이 코드와 다른 점 |
| [bringup README](../../../src/rokey_p3_bringup/README.md#스텁-한-바퀴) | "스텁 한 바퀴" 인자 표 | 저녁에 내 스텁을 뺄 때 쓰는 인자 `use_stub_arm/fleet/sim/detector` |
| [유선망](../../../docs/setup/ros2-wired-network.md#1-고정-ip-설정) | 1절 고정 IP, 7절 통신 테스트 | 아직 `.3`/`.4` 면 [장비 목록](../../../docs/setup/host-inventory.md) 표의 내 주소로 |

### 담당별 준비 메모

| 담당 | 메모 | 오늘 받을 것 → 넘길 것 |
| --- | --- | --- |
| 세준 (simulation) | [메모](../../notes/2026-09-17-parksejun12-morning-scrum.md) | → USD 조인트 이름 9개(베이스 3 태규, UR5 6 제환), Surface Gripper 명령 경로(제환과) |
| 태규 (navigation) | [메모](../../notes/2026-09-17-taegyu-lee1117-morning-scrum.md) | 베이스 조인트 이름 3개 ← 세준 → `zones.yaml` PR(세준 리뷰) |
| 제환 (manipulation + perception) | [메모](../../notes/2026-09-17-jeonjehwan-morning-scrum.md) | UR5 조인트 이름 6개, 그리퍼 경로 ← 세준 → QR 실측값 |
| 재범 (orchestration + 저장소) | [메모](../../notes/2026-09-17-jaebeom-morning-scrum.md) | → 스텁 한 바퀴 결과, 보호 규칙, ADR 정정 PR |

### 저녁 교체 전에 풀 것

브릿지와 stub_sim 을 같이 띄우면 `/clock` 발행자가 둘이다(계약 4절은 하나). stub_sim 은 오늘 못 끈다.
브릿지 v0 에 `Dispense`·`gripper/holding`·`/evaluator/cabinet` 이 없어서다.
재범이 낮에 stub_sim 에 `publish_clock` 파라미터를 붙이는 bringup PR 을 올리고, 저녁 교체는 그 뒤에 한다.

### 판정 미달이면

[일정의 "판정이 미달일 때"](../../../docs/planning/schedule.md#판정이-미달일-때) 9/17 행대로 한다.
브릿지가 안 뜨면 실물 노드는 노트북에서 스텁 sim 에 붙여 인터페이스만 맞춘다(`use_stub_sim:=true` 유지).
브릿지는 9/18 오전까지 세준 + 재범 둘이 붙는다.
