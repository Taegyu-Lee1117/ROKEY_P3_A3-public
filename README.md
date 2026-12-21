# 병원 약제 물류 자동화 시스템

간호사가 약을 요청하면, Isaac Sim 병원 디지털 트윈 안에서 레일 위 M0609가 약통을 보충하고 이동 매니퓰레이터(Ridgeback + UR5)가 약 봉투를 싣고 Nav2로 병상까지 주행해 환자 확인 후 보관함에 전달하는 ROS 2 기반 약제 물류 시뮬레이션

<!-- 시연 영상: 유튜브 업로드 후 VIDEO_ID 두 곳을 실제 영상 ID로 바꾸고 이 주석을 풀면 됩니다.
## 시연 영상

<div align="center">

[![병원 약제 물류 시연 영상](https://img.youtube.com/vi/VIDEO_ID/hqdefault.jpg)](https://www.youtube.com/watch?v=VIDEO_ID)

</div>
-->

## 프로젝트 개요

- **목표**: 조제실 약통 보충부터 약 봉투 출고 · 적재, 병동 주행, 환자 확인 · 보관함 인계, 도크 복귀까지를 하나의 배송 임무로 연결하고, 로봇 간 인계 조건과 실패 · 복귀 조건을 디지털 트윈에서 반복 검증
- **주요 기능**: 웹 주문 · 관제, 긴급 우선 처리, M0609 레일 약통 보충, 약통 · 봉투 · 환자 QR 확인, UR5 흡착 적재 · 인계, Nav2 병동 주행과 병상 앞 정밀 정차, 리셋 후 다음 임무
- **팀 구성**: 4명
- **사용 로봇 · 센서**: Doosan M0609 (3축 레일), Clearpath Ridgeback + UR5 합본 AMR, 흡착 그리퍼, RealSense D455 손 카메라, Isaac Sim RTX 2D LiDAR
- **개발 환경**: Ubuntu 24.04, ROS 2 Jazzy (Python 3.12), Isaac Sim 5.1.0 (Python 3.11), RTX 5080 Laptop
- **주요 기술 스택**: Isaac Sim · OmniGraph, ROS 2 Action · Service, Nav2 (AMCL · NavFn · 전방향 DWB · Costmap), 수치 IK, OpenCV QR, FastAPI · WebSocket, SQLite

<div align="center">
<img src="docs/readme/demo_strip.png" alt="약통 보충, 봉투 적재, 복도 주행, 병상 인계 장면" width="900">
</div>

## 담당 역할

이동 로봇이 **시뮬레이터 안에서 실제로 움직이고, Nav2가 그 로봇을 병상 옆 좁은 정차 자리까지 데려가도록** 만드는 주행 전 과정을 담당했습니다. 로봇 자산 구성부터 베이스 구동 · 센서 · 좌표 연결, Nav2 튜닝과 병상 앞 정밀 접근 제어, 리셋 · 예외 처리, 시뮬레이션 성능 개선까지 이어서 맡았습니다.

<div align="center">
<img src="docs/readme/role_pipeline.png" alt="로봇 자산부터 시뮬레이션 성능까지의 주행 담당 흐름" width="900">
</div>

- **로봇 자산 구성** — Ridgeback + UR5 합본 AMR USD에 2D LiDAR · D455 손 카메라 · 흡착 그리퍼 · 트레이를 붙이고, 차체 Collider가 바닥에 박혀 속도 명령에도 움직이지 않던 문제를 초기 높이 조정으로 해결했습니다.
- **전방향 베이스 구동** — Nav2의 `cmd_vel`(로봇 기준)을 현재 yaw로 회전해 월드 축 가상 관절(X · Y · yaw) 속도로 바꾸고, 관절 상태로 `odom` · TF를 냅니다. ([base_driver_node.py](src/rokey_p3_navigation/rokey_p3_navigation/base_driver_node.py), [base_kinematics.py](src/rokey_p3_navigation/rokey_p3_navigation/base_kinematics.py))
- **센서 · 좌표 정합** — `/scan` · `/odom` · TF를 Nav2와 연결하고, 자산 교체 뒤 Nav2 Goal이 중단되던 원인을 LiDAR 장착 위치 불일치로 좁혀 해결했습니다.
- **Nav2 주행 설정** — 전방향 DWB(`vy_samples` 20), AMCL `OmniMotionModel`, footprint 1.10 × 0.90m, 목표 허용오차 0.2m, 사람 감지를 위한 `max_obstacle_height` 2.0m 등 실습에서 찾은 값이 팀 Nav2 설정의 기준이 됐습니다. ([nav2_params.yaml](src/rokey_p3_navigation/config/nav2_params.yaml))
- **병상 앞 정밀 정차** — Nav2는 회전 여유가 있는 접근점까지, 0.5m 안에서 추종기로 넘겨 방향을 고정한 채 옆걸음으로 정차합니다. 병상 도착 0/6 → 6/6. ([fleet_node.py](src/rokey_p3_navigation/rokey_p3_navigation/fleet_node.py), [waypoint_follower.py](src/rokey_p3_navigation/rokey_p3_navigation/waypoint_follower.py), [routes.py](src/rokey_p3_navigation/rokey_p3_navigation/routes.py))
- **리셋 · 예외 처리 · 감속** — 리셋 뒤 초기 위치 발행과 costmap 초기화, 지도 서버 감시(`map_activation_guard`), 지역 costmap 여유에 따른 Nav2 속도 제한(`speed_governor`)을 넣었습니다.
- **시뮬레이션 성능** — py-spy로 한 틱을 측정하고 한 번에 한 변수씩 바꿔 rtf 0.34 → 0.69, 기동 1분 52초 → 38초로 줄였습니다.

## 시스템 구성

### 문제 정의

- 약제 배송은 조제실 보충 · 출고, 로봇 간 적재, 병동 주행, 환자 확인, 보관함 인계가 **순서와 확인 조건으로 묶인 일**이라, 한 단계의 지연이나 실패가 전체 임무를 망칩니다.
- 병상 정차 자리는 팔이 보관함에 닿아야 해서 **고정물에서 0.05m 옆**인데, 차체 제자리 회전 반경은 0.64m입니다. Nav2 footprint로는 그 자리까지 들어가는 궤적이 만들어지지 않습니다.
- 병실 문 유효 폭은 약 1.19m, 차체는 1.10 × 0.90m에 팔 받침까지 있어 문틀 · 문짝 · 벽 몰딩 접촉이 잦습니다.
- Ridgeback 자산은 바퀴가 아니라 **월드 축 가상 관절**로 움직여, Nav2의 로봇 기준 속도를 그대로 넣으면 회전한 뒤 엉뚱한 방향으로 갑니다.
- 병원 전 구간 한 바퀴가 벽시계 10분 이상(rtf 0.3~0.4)이라 반복 시험과 촬영이 어렵습니다.

### 해결 방안

- 오케스트레이터가 배송을 **상태기계(trip FSM)** 로 관리하고, 출발은 팔 홈, 팔 작업은 AMR 정차, 집기는 봉투 주문 ID 일치를 확인한 뒤에만 허가합니다.
- Nav2는 복도 주행과 접근점까지만 맡고, **마지막 구간은 직접 추종기**로 방향 고정 옆걸음 정차 · 이탈합니다.
- `cmd_vel`을 현재 yaw로 회전시켜 월드 축 관절 속도로 바꾸는 베이스 드라이버를 둡니다.
- Isaac Sim(Python 3.11)과 ROS 2(Python 3.12)는 **JSON 문자열 토픽 + ROS 어댑터**로 연결합니다.
- 성능은 측정 → 한 변수 변경 → 같은 장비 비교 순으로 개선합니다.

<div align="center">

### 시스템 아키텍처

<img src="docs/images/presentation/system-architecture.png" alt="시스템 아키텍처 — 메인 PC(웹 백엔드·ROS 2 제어·Isaac Sim·약품 DB·event_logger)와 보조 PC 의 간호사·개발자 UI" width="820">

### 전체 흐름도

<img src="docs/images/presentation/system-flowchart.png" alt="전체 시스템 플로우 차트 — 주문과 조제실, 복도 주행, 병실 인계와 종료" width="820">

</div>

노드 · 토픽 · 역할 배치는 [시스템 그림](docs/architecture/system-overview.md)과 [배송 계약 v1](docs/architecture/delivery-contract-v1.md)에 있습니다. 배송 성공은 오케스트레이터가 아니라 시뮬 평가기가 본 보관함 상태로 판정합니다([시스템 그림](docs/architecture/system-overview.md) 4절).

| 기능 | 내용 |
| --- | --- |
| 웹 주문·관제 | 간호사 화면(`nurse.html`)에서 병상별 약 배송을 요청한다. 개발자 화면(`index.html`)에서 단계·알람·카메라·재고를 본다. FastAPI·WebSocket |
| 긴급 우선 | 긴급 요청은 대기 중인 일반 요청보다 먼저 나간다. 진행 중인 배송은 끊지 않는다. 도착 전 `URGENT_ARRIVING` 알람 |
| 조제실 자동 보충 | 조제기 재고가 모자라면 레일 위 M0609 가 선반 약통을 집어 조제기에 채운다. 약통 QR 로 약품·유효기간을 확인하고, 만료 약통은 거부한다. 레일 자세는 `preferred_first` |
| 조제·이송 | 조제기가 약 봉투를 내고, 컨베이어가 창구 A1 까지 옮긴다 |
| 카메라 QR 확인 집기 | AMR 손 카메라(D455)가 봉투 QR 을 읽어 주문과 맞을 때만 UR5 가 흡착으로 집어 트레이에 싣는다. 트레이 클립이 주행 중 봉투를 고정한다 |
| 병동 주행 | Nav2 로 병상 접근점까지 간다. 라이다 costmap, 사람·다른 로봇 근처 감속 |
| 환자 확인·인계 | 환자 인식표 QR 을 읽어 주문 환자와 대조한 뒤 협탁 보관함에 봉투를 놓는다. 배송 성공은 시뮬 평가기가 보관함에서 판정한다 |
| 기록·재고 DB | SQLite 약품 DB(약품·약통·봉투·QR 조회), `event_logger` 가 실행 이벤트·주문 결과를 JSONL 로 남긴다 |
| 리셋·복귀 | 배송 뒤 도크 복귀. 단계형 리셋(epoch)으로 다음 임무를 받는다 |
| 두 PC 분리 | `P3_ROLES`·`P3_PEER` 로 Isaac 과 나머지 역할을 두 PC 에 나눠 띄운다(기본은 한 PC) |

## 핵심 기술 상세

### 1. 전방향 베이스 구동과 센서 · 좌표 연결

Ridgeback 자산은 바퀴 물리가 아니라 **월드 축 가상 관절 3개**(prismatic x, prismatic y, revolute z)의 속도 제어로 움직입니다. Nav2의 `cmd_vel`은 `base_link` 기준이라, 로봇이 90° 돌아 있으면 "앞으로" 명령이 로봇 입장에서는 옆으로 가게 됩니다. `base_driver`가 현재 yaw로 속도를 회전시켜 관절에 넣습니다.

```text
vx_world = vx · cos(yaw) − vy · sin(yaw)
vy_world = vx · sin(yaw) + vy · cos(yaw)      ωz 는 그대로
```

자산을 새 USD로 바꾼 뒤 지도와 로봇은 정상으로 보이는데 Nav2 Goal이 `ABORTED` 되는 문제가 있었습니다. Nav2 노드 상태 → `/clock` `/scan` `/odom` `/cmd_vel` 발행 → 관절 그래프 → **직접 0.1m/s 전진 명령(약 12cm 이동 확인)** 순서로 구동부를 배제하고 지도 · 센서 쪽으로 범위를 좁혔고, 원인은 **LiDAR 장착 위치 · 방향 불일치**였습니다.

| 단계 | 내용 |
| --- | --- |
| 증상 | 수동 명령으로는 움직이는데 Nav2 목표만 중단 |
| 원인 사슬 | LiDAR 위치 불일치 → 스캔과 지도 어긋남 → AMCL 추정 저하 → costmap에 잘못된 장애물 → 진행 불가 판단 |
| 수정 | LiDAR 위치 · 회전을 기존 정상 자산과 일치, `lidar_link`와 LiDAR prim의 변환 중복 확인 |
| 재발 방지 | 자산 교체 시 LiDAR 경로 · 부모 · 위치 · 회전 · 전방축 · TF · `frame_id` · 지도 정합 점검표 |

같은 맥락에서 사람이 LiDAR 포인트클라우드에는 보이는데 costmap에 안 잡히던 문제는 센서 한계가 아니라 VoxelLayer의 `max_obstacle_height` 누락이었고, 2.0m로 설정해 해결했습니다.

### 2. 병상 앞 정밀 정차 — Nav2 0/6 → 6/6

<div align="center">
<img src="docs/readme/nav_rounds.png" alt="회차별 Nav2 도착 수와 Nav2 · 정밀 접근 제어의 분담 구조" width="900">
</div>

병원 씬에서 AMR 한 대가 목표 6곳(로비 데스크 → 도크 → 병상 → 도크 → 병상 → 복귀)을 한 회차에 이어서 돌아야 했습니다. **판정 기준(도착 6/6 · 몸체 접촉 0 · 정상 종료)을 회차 시작 전에 고정**하고, 3/6을 "거의 됨"으로 올려 적지 않았습니다. 회차마다 한 원인씩 고쳐 7회차에 처음 6/6을 넘었고, 장면을 새로 띄운 3바퀴 모두 6/6 · 접촉 0 · 정차 오차 0.02m 이하였습니다. 자세한 기록은 [챌린지 리포트](docs/presentation/challenge-hospital-nav2.md)에 있습니다.

| 회차 | 막힌 곳 | 다음 고침 |
| --- | --- | --- |
| 1 | 팔 받침이 병실 문틀에 접촉 | 경로 계획 반경 0.50 → 0.56m |
| 2 | 목표 0.56m 앞 `Failed to make progress` (0.05m 정차 자리에 들어갈 궤적 없음) | Nav2는 접근점까지, 마지막은 직접 추종기 |
| 3 | 접근점 0.25m 앞(허용오차 0.2 밖)에서 멈춰 추종기로 못 넘어감 | 넘김 반경 0.5m + odom 기반 위치 |
| 4 | 벽 하단 몰딩(높이 0.157m)에 몸체 접촉 | 지도만 전 높이로 (한 변수만 변경) |
| 5 | 트레이가 열린 문짝 끝에 접촉 (LiDAR 옆 · 뒤 사각) | 지역 costmap에 static layer |
| 6 | 병실을 나올 때 트레이 바닥이 문짝 끝에 접촉 | 씬에서 문 제거, 개구부 1.97m, 지도 · 경로 재생성 |
| 7 | 없음 — **6/6 · 접촉 0 · 정상 종료** | — |

이후 10건 연속 배송에서 병상 옆 회전 중 팔 받침이 협탁에 **57회** 닿는 문제가 나왔습니다. 정차점에서는 회전 반경 0.612m 대비 여유가 −0.152 · −0.101m로 모자랐기 때문입니다. 회전은 **여유 0.655m 이상인 접근점에서만** 하고, 정차점까지는 방향을 고정한 채 옆으로 이동하며, 떠날 때도 접근점까지 옆걸음으로 물러난 뒤 Nav2로 넘기도록 바꿨습니다([ADR 0003](docs/adr/0003-ward-driving-approach-point.md)).

| 항목 | 개선 전 | 개선 후 |
| --- | --- | --- |
| 마지막 구간 | Nav2가 정차점까지 직접 | Nav2는 접근점까지, 0.5m 안에서 추종기로 인계 |
| 회전 위치 | 이동 중 아무 데서나 | 회전 여유 0.655m 이상인 접근점에서만 |
| 정차 · 이탈 | 병상 옆에서 방향 전환 | 방향 고정 옆걸음 진입 · 이탈 |
| 도착 판정 | Nav2 결과만 | 자세 공차 + 0.5s 연속 정지 → `ARRIVED` · `base/stopped` |
| 병상 6곳 도착 | 0/6 | **6/6** (3회 반복, 접촉 0, 정차 오차 ≤ 0.02m) |
| A3 병상 방향 정렬 | 4분 이상 지연, 협탁 접촉 57회 | **5.2초, 접촉 0** |

> 한계: odom 기반 위치는 Isaac odom이 참값을 따르는 시뮬 전용 우회이며, AMCL 오차(0.18~0.31m)는 풀지 않았습니다. 병상 앞 추종 구간에는 Nav2의 장애물 회피 · 재계획이 적용되지 않습니다.

### 3. 리셋 · 예외 처리와 근접 감속

- **리셋 후 costmap 초기화** — 배송이 끝나면 시뮬레이터가 로봇을 도크로 순간이동시키는데, costmap에 리셋 전 위치에서 본 장애물이 남습니다. `fleet`가 `RESET_DONE`을 받으면 `initialpose`를 도크 자세로 내고 global · local costmap 초기화 서비스를 비동기로 한 번씩 부릅니다. 같은 · 이전 epoch는 중복 호출하지 않고, 서비스가 늦거나 없어도 10초 시한 뒤 경고만 남기며 5Hz 상태 발행은 멈추지 않습니다. 가짜 서비스로 4가지 경우를 테스트합니다.
- **지도 서버 감시** — `map_server`가 20초 안에 active가 아니면 `map_activation_guard`가 직접 configure · activate하고, 개입 · 포기를 관제 웹 알림으로 보냅니다.
- **근접 감속(`speed_governor`)** — 지역 costmap의 장애물 여유로 Nav2 속도 제한을 냅니다(장애물 1.0m 이내 0.7m/s, 1.8m 이상 1.0m/s). 감속기가 동작하지 않던 문제를 QoS(래치) 불일치 → 팽창 띠(99)를 장애물로 셈 → 아무도 내지 않는 scan 토픽 구독 순으로 한 층씩 고쳤습니다.

| 항목 | 수정 전 | LiDAR 연결 후 | 거리 처리 후 |
| --- | --- | --- | --- |
| 속도 제한 | 거리를 못 읽어 50% 고정 | 장애물 거리에 따라 50~100% | 넓은 구역과 센서 오류 구분 |
| 복도 이동 시간 (시뮬 초) | 113s | 99s | **72s** (중앙 속도 0.74m/s) |

최고 속도를 2배로 올린 설정은 7회 배송 중 6회 차체 접촉이 나와 기존 속도(1.0m/s)로 되돌렸고, 되돌린 뒤 7회 중 0회였습니다.

### 4. 시뮬레이션 성능 — rtf 0.34 → 0.69

<div align="center">
<img src="docs/readme/rtf_levers.png" alt="장비별 rtf 변화와 시도한 변수별 채택 여부" width="900">
</div>

짐작으로 고치지 않고 **py-spy로 한 틱(물리 · 렌더 · Kit · Python)을 먼저 측정**한 뒤, 한 번에 한 변수만 바꾸고 같은 장비끼리만 비교했습니다. 물리는 60Hz 그대로 두고 렌더만 2틱에 한 번 갱신하는 것이 가장 큰 효과였고, 물리 스텝을 줄이는 방법은 rtf는 오르지만 집기 · 레일 동역학이 깨져 금지했습니다. 0.34 → 0.69는 두 장비의 숫자를 이은 값이라 발표 때 함께 밝혔습니다. 자세한 기록은 [챌린지 리포트 ②](docs/presentation/challenge-report-0925.md)에 있습니다.

### 통합 결과

| 시험 | 결과 |
| --- | --- |
| 최종 인수 · 기본 주문 10건 연속 | **10/10 배송 · AMR 접촉 0** (보충 · 출고 · 적재 · 인계 후 도크 복귀) |
| 최종 인수 · 병상 10곳 각 1건 | **10/10 배송 · AMR 접촉 0** |
| 병원 전 구간 acceptance 회전 7 | attempt 14/14 PASS (두 PC 시험 2건은 미실행) |
| 병원 Nav2 6목표 주행 | 0/6 → 6/6, 3회 반복 접촉 0 |
| 빈 월드 연속 배송 | 9/9, UR5 첫 집기 18/18, 트레이 적재 9/9 |
| 카메라 QR 배송 | `bed_a1` 1건: 봉투 QR 확인 집기 → 환자 인증 → 인계 → 도크 복귀 |
| 빌드 · 시험 | 7 packages, 1,691 tests, 0 failures |

> 결과는 모두 Isaac Sim 시뮬레이션 환경 기준입니다.

근거 링크가 있는 상세 수치는 아래 표에 있습니다.

| 무엇 | 결과 | 코드 | 근거 |
| --- | --- | --- | --- |
| 병원 전 구간 acceptance 회전 7(protocol v4, 참값 센서 집기) | attempt 14/14 PASS. 두 PC attempt 12·13 은 미실행 | `9760d9d`. 태그 [`v1.0.0`](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v1.0.0) `a5d1107` 과 프론트 파일 5개 차이 | [v1.0.0 배포 기록](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/evidence/deployments/2026-09-28-jaebeom-v1-0-0.md), [리하10](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/reha/reha-10.md) |
| 병원 acceptance 회전 1–4(protocol v1·v2) | 61 run. PASS 51, FAIL 10(infra 6, robot 1, operator 3). 무실패 회전은 없다 | `64e5ab7`·`0b1319b`·`a4b1a4e`. 태그 [`v0.5.0`](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.5.0) = `a4b1a4e` | [리하09](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/reha/reha-09.md), [회전 장부](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/reha/campaigns.md) |
| M0609 보충, 레일 선택 `preferred_first`(#391) | 79회 중 ok 78(모듈 40, 원통 38). 실패 1건은 Isaac 창이 닫힌 뒤에 났다. rtf 0.974 | #391 `6246bde`. master01 빈월드 조제실(실습21) | [#240 댓글 5754620387](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5754620387) |
| 두 PC 분리 기동 | 회차19 계약 합격. rtf 0.711. 같은 날 한 PC 는 0.686 | `4d01333` | [시스템 그림](docs/architecture/system-overview.md) 1절, [리하05](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/reha/reha-05.md), [#240 댓글 5797973069](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5797973069) |
| 두 PC 분리 기동(밤 회차) | 회차 64–66 모두 두 PC 통과. N=4, 10건 10/10, N=2. touch 0 | `fcec7a8` | [밤 일지 9/24–9/25](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/reha/night-0925.md) |
| 카메라 배송(`v1.1.0` 카메라 기본 설정) | `bed_a1` 1건. 봉투 카메라 파지, 환자 인식표 카메라 판독 → `AUTH_OK`, `DELIVERED`, 도크 복귀 | 후보 `05b8e28`(master02) | [실습45](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/practice/simworld/practice-45.md) |
| 카메라 QR 판독 | 봉투 `ord-0001` 한 변 49–65 px, 약통 `cn-0204` 59–74 px 판독 성공. 판독률은 미측정 | `4d01333` 회차17 | [QR 판독 회차 표](docs/presentation/qr-reading-rounds.md) |
| 빌드·L1·L2 시험 | 7 packages. 1691 tests, 0 failures, 2 skipped | `f316197`(`v1.1.0`) | main push CI Actions run 36583524338 |


### 릴리스와 남은 과제

최신 릴리스는 [`v1.1.3`](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v1.1.3)이다.
병원 동작은 [`v1.1.0`](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v1.1.0)(`f316197`, #797)과 같다. D455 몸체 재질만 다르다(#823).

#### v1.1.0 에서 바뀐 것

릴리스 본문의 목록이다.

- 병원 기본이 카메라 집기다(#796, #797). 봉투 QR 이 주문과 맞아야 집는다.
- A1 도크가 적재 자리다. AMR 은 도크에서 바로 집는다(#790). dock_2–4 도 모듈 왼쪽으로 옮겼다(#795).
- 감속기 근접 속도는 0.7 m/s 다(#788).
- 병원 컨베이어는 2배 빠르다(#789).
- 손 카메라가 QR 을 읽는다(#784). 추적 영상과 판독 내용이 웹에 나온다(#785, #786, #787).
- 조제실 재고가 쓴 만큼 줄고 웹에 나온다(#791).
- 도크 벽이 반투명이다. 천장·로비 안내를 더했다(#792, #781).

`tools/demo_v2.sh` 에서 확인한 기본값이다.

- 병원(`P3_WORLD=hospital`)의 `P3_CAMERA_POUCHES` 기본은 `1` 이다.
- `P3_CAMERA_TAGS` 는 병원에서 `P3_CAMERA_POUCHES` 를 따른다. 그래서 환자 인식표도 손 카메라로 읽는다.
- `P3_V2_RAIL_SELECT` 기본은 `preferred_first` 다(#797). `m0609_arm` 에 그 값을 넘긴다.
- `m0609_arm` 노드 자체의 기본값은 `first_feasible` 그대로다(`m0609_arm_node.py`). 9/21 #391 은 이 선택을 opt-in 으로 열었다.
- `v1.0.0`(`a5d1107`)의 `tools/demo_v2.sh` 는 레일 선택 값을 넘기지 않았다. 그래서 노드 기본 `first_feasible` 로 돌았다.

#### 표 밖의 사실

수치는 위 [통합 결과](#통합-결과) 표에 있다.

- 회전 7 은 참값 센서로 집는 구성이다(`P3_CAMERA_POUCHES=0`). protocol v4 가 참값 집기 구성이다([병원 런카드](docs/runbooks/hospital-full.md) 2절 표). `v1.1.0` 병원 기본(카메라 집기)과 다르다.
- `v1.1.0` 의 카메라 기본값은 실습45 회차 설정이다(#796, #797).
- L2 스텁 한 바퀴 시험(`test_stub_loop`)은 CI 의 `colcon test` 에 들어 있다.

#### 안 된 것·확인 안 된 것

- `v1.1.0` 커밋으로 돌린 acceptance 회전은 없다(릴리스 본문).
- 카메라 집기의 근거는 `bed_a1` 한 건이다. 다른 병실과 반복 신뢰성은 미실행이다(실습45, #797 본문).
- 도크에서 이동 없이 집는 장면은 #797 에서 L3 미실행이었다. 그 뒤 회차 기록은 미확인이다.
- 감속기 긴급정지는 #752 진단만 있다. `v1.1.0` 에도 수정은 없다(v1.0.0 배포 기록, v1.1.0 릴리스 본문).
- 두 PC 로 나눠 도는 attempt 12·13 은 v1.0.0 SHA 에서 미실행이다. 두 PC 증거는 회전 1–3 을 인용한다(v1.0.0 배포 기록).

새 실습 카드는 [#806](https://github.com/jaebeom/ROKEY_P3_A3/issues/806)이다.
`v1.1.0` 두 마스터 분리와 휴대폰 관제를 대상으로 한다.
M0609 자기 충돌 gate 후보 [#805](https://github.com/jaebeom/ROKEY_P3_A3/pull/805)는 **병합 없이 닫혔다**.
`preferred_first` 기본 설정과 자기 충돌 gate 구현·검증은 별개다.
문서별 점검 범위와 진행 중 PR은 [문서 점검표](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/analysis/2026-09-30-jaebeom-documentation-audit.md)에 있다.


## 트러블슈팅

| 문제 | Before | After |
| --- | --- | --- |
| ⭐ 1. 병상 6곳에 도착하지 못함 | 도착 0/6 | 6/6 (3회 반복, 접촉 0) |
| ⭐ 2. 병상 옆에서 돌다 협탁에 부딪힘 | 접촉 57회, 정렬 4분 이상 | 접촉 0, 정렬 5.2초 |
| 3. 사람이 LiDAR엔 보이는데 회피 못 함 | costmap에 사람 없음 → 충돌 | 2.0m 높이까지 장애물로 반영 |
| 4. 리셋 뒤 옛 장애물이 남음 | 이전 주행 흔적이 경로를 막음 | 리셋마다 costmap 초기화 |
| 5. 감속기가 실제로 안 걸림 | 항상 50% 고정 | 거리에 따라 50~100%, 복도 113초 → 72초 |

### ⭐ 1. 병상 6곳 중 한 곳도 도착하지 못하던 문제

- 🔍 **상황** AMR 한 대가 로비 → 도크 → 병상 → 도크 → 병상 → 복귀, 6곳을 한 번에 이어서 돌아야 했습니다. 병상 정차 자리는 팔이 보관함에 닿아야 해서 가구에서 5cm 옆인데, 로봇이 제자리에서 돌 때 차지하는 반경은 0.64m입니다.
- 🔴 **문제** Nav2만으로는 그 자리까지 들어가는 경로가 만들어지지 않아 **0/6**이었습니다. 고칠 때마다 문틀, 벽 몰딩, 열린 문짝 등 다른 곳에 부딪혔습니다.
- 🟡 **원인** 한 가지가 아니라 회차마다 다른 병목이 숨어 있었습니다. Nav2가 정차 자리까지 직접 가려 한 것이 가장 큰 원인이었습니다.
- 🔵 **수정** 회차 시작 전에 판정 기준(도착 6/6 · 접촉 0 · 정상 종료)을 먼저 정하고, **한 번에 한 가지씩만** 바꿨습니다.

  | 회차 | 막힌 곳 | 다음 수정 |
  | --- | --- | --- |
  | 1 | 팔 받침이 문틀에 닿음 | 경로 여유 0.50 → 0.56m |
  | 2 | 정차 자리 앞에서 "진행 불가" | Nav2는 접근점까지, 마지막은 직접 추종기 |
  | 3 | 접근점 0.25m 앞에서 멈춤 | 0.5m 안이면 추종기로 넘김 |
  | 4 | 벽 아래 몰딩에 닿음 | 지도를 전 높이로 다시 만듦 |
  | 5 | 열린 문짝에 트레이가 닿음 | 지역 costmap에 지도 층 추가 |
  | 6 | 병실을 나올 때 문짝에 닿음 | 씬에서 문 제거, 지도·경로 재생성 |
  | 7 | 없음 | — |

- 🟢 **결과** 7회차에 처음 **6/6**, 장면을 새로 띄운 3바퀴 모두 6/6 · 접촉 0 · 정차 오차 2cm 이하.
- 🔗 [routes.py](src/rokey_p3_navigation/rokey_p3_navigation/routes.py) · [회차 기록](docs/presentation/challenge-hospital-nav2.md)

### ⭐ 2. 병상 옆에서 방향을 돌다 협탁에 부딪히던 문제

- 🔴 **문제** 6/6을 넘긴 뒤 10건 연속 배송을 돌리자, 병상 옆에서 방향을 맞추던 AMR의 팔 받침이 협탁에 **57번** 닿았고 정렬에 4분 넘게 걸렸습니다. 병상을 떠날 때도 협탁 모서리를 스쳤습니다.
- 🟡 **원인** 추종기가 마지막 구간을 **이동하면서 동시에 회전**했습니다. 접근점도 지도 칸의 중심 거리로 골라서 여유가 있어 보였지만, 실제 협탁까지는 회전 반경보다 가까웠습니다.
- 🔵 **수정**
  - 회전은 **주변이 트인 접근점에서만** 제자리로 하고, 접근점은 장애물 가장자리 기준으로 회전 여유가 충분한 곳만 고르도록 바꿨습니다.
  - 접근점에서 정차 자리까지는 **방향을 고정한 채 옆으로** 들어갑니다 (전방향 베이스라 가능).
  - 떠날 때도 똑같이 접근점까지 옆으로 물러난 뒤 Nav2로 넘깁니다.
- 🟢 **결과** 협탁 접촉 **57회 → 0회**, 병상 방향 정렬 **4분 이상 → 5.2초**.
- 🔗 [waypoint_follower.py](src/rokey_p3_navigation/rokey_p3_navigation/waypoint_follower.py) · [fleet_node.py](src/rokey_p3_navigation/rokey_p3_navigation/fleet_node.py)

### 3. 사람이 LiDAR엔 보이는데 피하지 못하던 문제

- 🔴 **문제** AMR 경로에 사람을 세워 두면 LiDAR 포인트클라우드에는 사람 모양이 보이는데, Nav2 local costmap에는 장애물이 생기지 않아 그대로 부딪혔습니다.
- 🟡 **원인** 센서 문제가 아니라 설정 문제였습니다. 토픽 형식, TF, 높이 범위 순으로 가설을 세워 하나씩 확인했고, costmap 장애물 층의 **최대 높이(max_obstacle_height)**가 빠져 있어 사람 높이의 점이 걸러지고 있었습니다.
- 🔵 **수정** local · global costmap 모두 `max_obstacle_height`를 **2.0m**로 넣었습니다.
- 🟢 **결과** 서 있는 사람이 costmap에 장애물로 잡혀 경로가 사람을 피해 계획됩니다.
- 🔗 [nav2_params.yaml](src/rokey_p3_navigation/config/nav2_params.yaml)

### 4. 리셋 뒤 이전 주행의 장애물이 남던 문제

- 🔴 **문제** 배송이 끝나면 시뮬레이터가 로봇을 도크로 순간이동시키는데, costmap에는 **리셋 전 위치에서 본 장애물**이 그대로 남아 다음 경로를 막을 수 있었습니다.
- 🟡 **원인** 리셋 뒤 로봇 위치(initialpose)만 다시 알려 주고 costmap은 비우지 않았습니다.
- 🔵 **수정**
  - 리셋 완료 신호를 받으면 위치를 도크로 다시 알려 주고, global · local costmap 초기화 서비스를 한 번씩 부릅니다.
  - 서비스가 없거나 늦어도 **10초 뒤 경고만 남기고** 로봇 상태 발행은 멈추지 않게 했습니다. 같은 리셋에 중복 호출도 막았습니다.
- 🟢 **결과** 가짜 서비스로 정상 · 지연 · 서비스 없음 · 중복 4가지 경우를 시험해 통과했습니다.
- 🔗 [fleet_node.py](src/rokey_p3_navigation/rokey_p3_navigation/fleet_node.py)

### 5. 근접 감속기가 실제로는 동작하지 않던 문제

- 🔍 **상황** 복도에서는 빠르게, 문 · 장애물 근처에서는 느리게 가도록 주변 여유 거리에 따라 Nav2 최고 속도를 50~100%로 바꾸는 감속기를 넣었습니다. (최고 속도를 그냥 2배로 올렸을 때는 7번 중 6번 부딪혀 되돌렸습니다.)
- 🔴 **문제** 감속기를 넣었는데도 로봇은 **항상 50% 속도**로만 달렸고, 로그에는 여유 거리가 계속 "모름"으로 찍혔습니다.
- 🟡 **원인** 한 겹이 아니라 세 겹이었습니다.
  1. 속도 제한 메시지가 Nav2 컨트롤러에 닿지 않음 (메시지 설정 불일치)
  2. 장애물 주변의 완충 영역까지 장애물로 세어 여유를 작게 계산
  3. costmap이 아무도 내지 않는 LiDAR 토픽을 듣고 있어, 넓은 바닥을 "모름"으로 판단
- 🔵 **수정** 한 겹씩 고치고, 고칠 때마다 같은 조건으로 다시 돌려 확인했습니다.
- 🟢 **결과** 장애물 거리에 따라 속도가 50~100%로 바뀌고, 복도 이동 시간 **113초 → 72초**, 접촉 0회.
- 🔗 [speed_governor.py](src/rokey_p3_navigation/rokey_p3_navigation/speed_governor.py)

## ROS 2 인터페이스 · 설정

| 종류 | 이름 | 요청 · 발행 → 수신 | 역할 |
| --- | --- | --- | --- |
| Action | `/deliver` | web → orchestrator | 배송 주문 시작 |
| Action | `/m0609/refill` | orchestrator → m0609_arm | 재고 부족 시 약통 보충 |
| Service | `/pharmacy/dispense` | orchestrator → adapter → stage | 약 봉투 출고 |
| Action | `/amr_1/pick_pouch` | orchestrator → UR5 arm | 벨트에서 AMR 트레이로 적재 |
| Action | `/amr_1/go_to_zone` | orchestrator → fleet → Nav2 | 목표 구역 주행 · 정밀 정차 |
| Action | `/amr_1/scan_tag` | orchestrator → UR5 arm | 병상 환자 인식표 확인 |
| Service | `/sim/reset` | orchestrator → adapter → stage | 다음 임무 준비 (epoch 리셋) |
| Topic | `/amr_1/cmd_vel` | Nav2 · 추종기 → base_driver | 로봇 기준 속도 → 월드 축 관절 속도 |
| Topic | `/amr_1/scan`, `/amr_1/odom`, `/tf` | Isaac · base_driver → Nav2 | LiDAR, 오도메트리, 좌표 변환 |
| Topic | `/amr_1/arm/at_home` | UR5 arm → fleet | 출발 인터락 (팔 홈일 때만 주행) |
| Topic | `/amr_1/base/stopped` | fleet → UR5 arm · orchestrator | 팔 작업 인터락 (정차일 때만 집기 · 인계) |
| Topic | `/orders/status`, `/events` | 작업 노드 → event_logger | 주문 상태 · 이벤트 기록 |
| Topic | `/p3/alerts` | map_activation_guard 등 → web | 관제 웹 알림 |

| 노드 (rokey_p3_navigation) | 하는 것 |
| --- | --- |
| `base_driver` | `cmd_vel` → dummy 관절 속도, `joint_states` → `odom` 과 TF |
| `fleet` | `GoToZone` 서버. Nav2를 감싸고 접근점 인계 · 정밀 정차 · 도착 판정, 리셋 뒤 `initialpose` 와 costmap 초기화 |
| `zones_tf` · `dock_origin_tf` | 구역 고정 프레임, `map` → `amr_1/odom` (AMCL 없이 `localization:=odom` 일 때) |
| `speed_governor` | 지역 costmap 여유 → `controller_server` 속도 제한 |
| `map_activation_guard` | `map_server` lifecycle 감시 · 복구 |

| 설정 파일 | 내용 |
| --- | --- |
| [`nav2_params.yaml`](src/rokey_p3_navigation/config/nav2_params.yaml) | AMCL `OmniMotionModel`, NavFn, DWB(`vx/vy/vθ` 샘플 10 × 20 × 20, 1.7s 예측), footprint 1.10 × 0.90m, `max_obstacle_height` 2.0, 근접 속도 0.7m/s |
| [`navigation_params.yaml`](src/rokey_p3_navigation/config/navigation_params.yaml) | fleet · base_driver · 추종기 파라미터 |
| [`zones.hospital-receiver.yaml`](src/rokey_p3_description/config/zones.hospital-receiver.yaml) | 병상 · 도크 · 스테이션 정차 자세와 공차 |
| [`routes.hospital-receiver.yaml`](src/rokey_p3_description/config/routes.hospital-receiver.yaml) | 구역 쌍별 경유점과 접근점 |
| [`maps/`](src/rokey_p3_navigation/config/maps/) | 병원 occupancy map |

- 네임스페이스: `amr_1`, 프레임: `map` → `amr_1/odom` → `amr_1/base_link`
- 이름 · QoS · 프레임 · 인터락은 [배송 계약 v1](docs/architecture/delivery-contract-v1.md), 전체 연동 표는 [ROS2 연동 표](docs/architecture/ros2-integration-table.md)에 있습니다.

## 실행 방법

### 실행 환경

#### 운영체제 환경 (Environment)

| 항목 | 값 |
| --- | --- |
| OS | Ubuntu 24.04.4 LTS, 커널 6.14 |
| ROS | ROS 2 Jazzy(`/opt/ros/jazzy`), RMW `rmw_fastrtps_cpp` |
| 시뮬레이터 | Isaac Sim 5.1.0(Python 3.11) |
| GPU 드라이버 | NVIDIA 580.173.02 |
| 빌드 | `colcon`, Python 3.12(ROS 쪽) |
| 웹 | Python venv(`web/backend`), FastAPI·uvicorn |

#### 사용한 장비 목록 (Hardware Setup)

| 장비 | 사양 | 역할 |
| --- | --- | --- |
| master01(`IsaacSim14`) | 24 코어, 62 GB RAM, RTX 5080 Laptop 16 GB(80 W) | 시뮬 실행. 두 PC 분리 때는 Isaac(stage) |
| master02(`IsaacSim07`) | 24 코어, 62 GB RAM, NVMe 937 GB, RTX 5080 Laptop 16 GB(80 W) | 시뮬 실행. 두 PC 분리 때는 팔·주행·스택·웹 |
| 개발 PC 4대(dev01–dev04) | 개인 노트북 | 코드 작성·시험 |
| 유선망 | 2.5G 스위치, `10.10.0.x` 고정 IP | 두 PC 사이 ROS 2 통신 |
| Tailscale | `100.x` 주소 | 원격 접속, 폰에서 관제 웹 |

자세한 사양은 [장비 목록](docs/setup/host-inventory.md)에 있다.

#### 의존성 (requirements.txt)

- Python 패키지: 저장소 루트의 [`requirements.txt`](requirements.txt). `pip install -r requirements.txt`
- ROS 패키지: `rosdep install --from-paths src --ignore-src -y`(각 `package.xml` 기준).
- 웹 백엔드만: [`web/backend/requirements.txt`](web/backend/requirements.txt).
- Isaac Sim 5.1 과 로봇 자산(합본 AMR `ridgeback_ur5.usd`, M0609)은 저장소에 없다. 받는 곳은 [병원 전 구간 런카드](docs/runbooks/hospital-full.md) 0절에 있다.


### 실행 순서 (launch 순서 및 스크립트)


1. **빌드**: `source /opt/ros/jazzy/setup.bash && colcon build && source install/setup.bash`
2. **자산 준비**(새 PC 한 번): [병원 전 구간 런카드](docs/runbooks/hospital-full.md) 0절(웹 venv, 로봇 자산) → 1절(조제실 입력 `base.usda`·`workcell.json`).
3. **환경 변수**: 아래 [병원 데모 실행](#병원-데모-실행) 4번의 `export` 를 한 셸에서 한다.
4. **기동**: `tools/demo_v2.sh up`. 한 PC 가 다섯 역할을 이 순서로 띄운다.

   | 순서 | 역할 | 띄우는 것 |
   | --- | --- | --- |
   | 1 | stage | Isaac Sim `sim/standalone/pharmacy_stage.py --preset hospital`(병원 씬·로봇·센서·`/clock`). PLAY 대기 |
   | 2 | arm | `m0609_arm`(보충 팔). 계획 캐시 16/16 대기 |
   | 3 | nav | `ros2 launch rokey_p3_navigation navigation.launch.py`(Nav2) |
   | 4 | stack | `ros2 launch rokey_p3_bringup stub_loop.launch.py use_isaac_adapter:=true pharmacy_only:=false`(오케스트레이터·Isaac 어댑터·UR5 팔·QR 인식·약품 DB·event_logger) |
   | 5 | web | 웹 백엔드 `web/backend` `app.main`(`:8000`)과 브라우저 |

5. **점검**: `tools/demo_window_layout.py` → `tools/boot_check.py`. 5 로 끝나면 주문하지 않는다.
6. **주문**: 웹 `http://127.0.0.1:8000/nurse.html` 에서 요청하거나 `python3 tools/hospital_orders.py --out <폴더>`.
7. **종료**: `tools/demo_v2.sh down`.

- 두 PC: master01 에서 `P3_ROLES=stage P3_PEER=10.10.0.2 tools/demo_v2.sh up` 을 먼저 하고, 준비가 끝나면 master02 에서 `P3_ROLES="arm nav stack web" P3_PEER=10.10.0.1 tools/demo_v2.sh up`([병원 월드 데모](docs/runbooks/hospital-demo.md) 10절).
- Isaac 없이: `ros2 launch rokey_p3_bringup stub_loop.launch.py`([Isaac 없이 스텁 한 바퀴](#isaac-없이-스텁-한-바퀴)).
- 기동 명령 전체는 `tools/demo_v2.sh cmds` 로 본다.


### 병원 데모 실행

병원 전 구간은 아래 런북을 따른다. 실제 기본값과 조합은 `tools/demo_v2.sh env`·`cmds` 및 스크립트의 실행 코드로 확인한다. 머리 주석에는 과거 값이 남아 있을 수 있다.

| 문서 | 무엇 |
| --- | --- |
| [병원 전 구간 런카드](docs/runbooks/hospital-full.md) | 새 PC 준비(0절), 조제실 입력 만들기(1절), 한 바퀴 명령과 점검(2절), 판정 다섯 장면(3절), 카메라 배송 설정(7절) |
| [병원 월드 데모](docs/runbooks/hospital-demo.md) | 환경 변수 표, 웹 요청 순서, 관찰 지점, 종료, 두 마스터로 나눠 띄우기(10절) |
| [마스터 배포·롤백](docs/runbooks/deployment.md) | 개발 clone 을 덮지 않고 후보 SHA 를 따로 받는 법 |

순서만 적는다. 값과 주의는 런카드에 있다.

1. 마스터에서는 릴리스 태그를 따로 받는다. `git worktree add ../release/v1.1.3 v1.1.3` 이다. 개발 clone 에 덮지 않는다. 만든 worktree 로 `cd ../release/v1.1.3` 한 뒤 빌드·실행한다.
2. 새 PC 면 런카드 0절을 한다. 빌드, 웹 백엔드 venv, 조제기 자산, 합본 AMR·M0609 자산, 화면·브라우저 순이다. 자산 파일은 저장소 트리에 없다.
3. 런카드 1절로 조제실 입력(`base.usda`, `workcell.json`)을 만든다. 씬이나 조제기가 바뀌면 다시 만든다.
4. 띄운다. 아래는 런카드 2절의 명령이다. `<...>` 는 그 PC 의 값이다.

   ```bash
   export P3_REPO="$PWD" P3_WORLD=hospital P3_SIM_SENSORS=1
   export P3_AMR_COMBINED="<ridgeback_ur5.usd 절대 경로>" P3_M0609="<M0609 자산 루트>"
   export P3_HOSPITAL_SCENE="<준비한 base.usda 절대 경로>"
   export P3_WORKCELL_LAYOUT="<같이 만든 workcell.json 절대 경로>"
   export P3_DISPENSER_FILE="$P3_REPO/src/rokey_p3_orchestrator/config/dispenser.hospital-v0.yaml"
   export P3_BROWSER=firefox P3_SCREEN_SIZE="<W H>" P3_DOMAIN="<배정 도메인>"
   export P3_RUN_HOST=master02  # 실행 장비에 따라 master01 또는 master02
   tools/demo_v2.sh env
   tools/demo_v2.sh cmds
   tools/demo_v2.sh up
   ```

   - `<...>` 는 현장 값으로 바꾼다. `export` 한 같은 셸에서 점검·기동·종료를 실행한다. 명령 하나 앞에만 변수를 붙이면 다음 `env`·`cmds` 에는 전달되지 않는다.
   - `P3_SIM_SENSORS=1` 은 카메라 모드에서도 평가용 보관함 관측을 켠다. 스크립트 자체 기본값은 `0` 이다. 생략하지 않는다.
   - protocol v4 는 참값 집기(`P3_CAMERA_POUCHES=0`)용이다. 이 값만 바꿔도 회전 7이 재현되는 것은 아니다. 코드 SHA·zones·속도·설정까지 [회전 7 기록](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/reha/reha-10.md)의 실행 조건과 맞춰야 한다.
5. 주문 전에 `tools/demo_window_layout.py` 와 `tools/boot_check.py` 를 돌린다(런카드 2절). `boot_check` 가 5 로 끝나면 주문을 넣지 않는다.
6. 웹 창에서 주문을 넣는다. 런카드 2절의 예는 `ord-0001`(`bed_a1`) 한 건이다.
7. 끝나면 같은 셸에서 `tools/demo_v2.sh down`으로 내린다. 현재 `down`은 월드·`P3_ROLES`와 무관하게 이 PC의 자체 세션(nav 포함)을 정리한다. 두 PC 실행은 각 PC에서 내린다. 잔류 0을 확인한다(런카드 0절 7).

기본은 한 PC 가 다섯 역할(stage → arm → nav → stack → web)을 다 띄운다.
두 PC 로 나누려면 `P3_ROLES` 와 `P3_PEER` 를 준다([병원 월드 데모](docs/runbooks/hospital-demo.md) 10절).

<a id="실행-절차--isaac-없이-스텁-한-바퀴"></a>

### Isaac 없이 스텁 한 바퀴

Isaac Sim 없이 ROS 2 노드만으로 배송 한 바퀴를 돌린다.
시뮬레이터·주행·팔·인식 자리는 스텁 노드가 같은 토픽·서비스·액션 이름으로 대신한다([`rokey_p3_bringup`](src/rokey_p3_bringup/README.md)).
GPU 가 없는 개발 PC 에서 오케스트레이터와 계약을 확인할 때 쓴다.

#### 전제

- Ubuntu 24.04 + ROS 2 Jazzy(`/opt/ros/jazzy`), `colcon`, `git`, Python 3.
- 시험에는 apt 패키지 셋이 더 든다. CI 가 설치하는 것과 같다(`.github/workflows/ci.yml`).

  ```bash
  sudo apt-get install -y --no-install-recommends ros-jazzy-nav2-msgs python3-opencv ros-jazzy-cv-bridge
  ```

- 저장소는 private 다. 접근 권한이 있는 GitHub 계정으로 받는다.

```bash
git clone https://github.com/jaebeom/ROKEY_P3_A3.git
cd ROKEY_P3_A3
```

docker 를 쓰면 CI 와 같은 이미지 `ros:jazzy-ros-base-noble` 에 들어간다.
컨테이너 안에서는 위 apt 명령을 `sudo` 없이 친다.

```bash
docker run --rm -it -v "$PWD":/work -w /work ros:jazzy-ros-base-noble bash
```

#### 빌드와 시험

저장소 폴더 자체가 colcon 워크스페이스다.
**저장소 상위 폴더에서 빌드하면 설치본이 두 벌 생긴다**([워크스페이스 배치](docs/process/workspace-layout.md)).

```bash
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --event-handlers console_direct+
source install/setup.bash
colcon test --executor sequential --event-handlers console_direct+
colcon test-result --verbose
```

- 빌드 끝에 `Summary: 7 packages finished` 가 나온다.
- 시험 끝에 `0 errors, 0 failures` 가 나오면 된다. 시험 수는 커밋마다 다르다.
- `--executor sequential` 은 CI 와 같다. 패키지 시험을 동시에 돌리면 같은 ROS 도메인에서 노드가 섞인다(`ci.yml` 주석).

#### 한 바퀴

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch rokey_p3_bringup stub_loop.launch.py
```

1. `order_generator` 로그에 `Deliver 결과 success=True [ord-0002=DELIVERED]` 가 찍힌다. 기본 주문 풀의 첫 요청이 `ord-0002`(긴급)다.
2. 요청은 한 건이다(`max_requests` 기본 1). launch 는 스스로 끝나지 않는다. **Ctrl+C(SIGINT)로 멈춘다.**
3. `docker stop`, `kill -TERM`, tmux 창 닫기로 내리면 `orders.jsonl`·`meta.json` 이 남지 않았다(9/17 확인, #65, #73). tmux 에서 멈추는 법은 [배포 runbook 의 중지](docs/runbooks/deployment.md#중지)에 있다.
4. run 기록은 `$HOME/.ros/rokey_p3/runs/<run-id>/` 에 생긴다. 이 파일은 실행 확인용 기록이다. 로봇 상태를 관리하는 DB 가 아니다([orchestrator 설명](src/rokey_p3_orchestrator/README.md#실행-상태와-json의-역할-현재-구현)).

멈춘 뒤 판정을 본다.

```bash
cat "$HOME"/.ros/rokey_p3/runs/*/orders.jsonl
```

`"state": "SUCCESS"` 와 `"cabinet_id": "bed_a2/cabinet"` 이 보이면 성공이다.
이 `SUCCESS` 는 스텁 시뮬레이터의 보관함 관측으로 `event_logger` 가 쓴 것이다([계약 8절](docs/architecture/delivery-contract-v1.md#8-검증)).
run 을 여러 번 돌렸으면 `runs/` 아래 가장 최근 디렉토리를 본다.

자주 주는 인자는 `run_host:=master01`, `pharmacy_only:=true`, `dispenser_file:=<yaml>`, `order_pool_file:=<yaml>` 이다.
전체 인자 표는 [`rokey_p3_bringup`](src/rokey_p3_bringup/README.md)에 있다.

#### 확인 근거

- 빌드와 시험은 main push CI 가 `f316197` 에서 통과했다(Actions run 36583524338). 이미지는 `ros:jazzy-ros-base-noble` 이다.
- `ros2 launch rokey_p3_bringup stub_loop.launch.py` 를 손으로 돌린 기록은 main `7ac85b7`(docker)이 마지막이다. 지금 main 에서 손으로 돌린 기록은 미확인이다.
- 이 README 를 고친 PR 에서는 위 명령을 돌리지 않았다(미실행). launch 인자 이름과 로그 문구는 `stub_loop.launch.py` 와 `order_generator_node.py` 에서 대조했다.


## 프로젝트 구조


| 디렉토리 | 내용 |
| --- | --- |
| [`src/`](src/README.md) | ROS 2 패키지 일곱(`rokey_p3_bringup`·`description`·`interfaces`·`manipulation`·`navigation`·`orchestrator`·`perception`) |
| [`sim/`](sim/README.md) | Isaac Sim 실행 코드(`standalone/`), 씬(`scenes/`), 작은 자산(`assets/`: 그리퍼 USD, 바닥 표시 그림), 시험(`tests/`). colcon 이 보지 않는다 |
| [`web/`](web/README.md) | 관제 웹. 프론트 정적 페이지와 백엔드 게이트웨이. API 정본은 [`web/api.md`](web/api.md) |
| [`config/`](config/README.md) | 배포 profile. `local/` 은 커밋하지 않는다. [카메라 배송 프로필](config/hospital-camera-delivery.sh)이 있다 |
| [`tools/`](tools/README.md) | 기동(`demo_v2.sh`), 기동 점검(`boot_check.py`), 녹화 점검, 집계, 저장소 검사 |
| [`experiments/`](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/experiments/README.md) | 실험 설계(protocol). 병원 acceptance v1–v4 와 성공 회차 입력 fixture |
| [`evidence/`](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/evidence/README.md) | run 기록, 배포 기록, 증거 검토 |
| [`tests/`](tests/README.md), [`schemas/`](schemas/README.md) | 도구 시험과 기록 형식 |
| [`docs/`](docs/README.md) | 셋업, 계약, ADR, 런북, 회차 기록, 발표 자료 |

원본 로그·rosbag·영상·가중치는 Git 에 넣지 않는다.
외부 저장소에 두고 `evidence/` 에 위치와 해시만 적는다.


## 팀

| 이름 | GitHub | 역할 | PC |
| --- | --- | --- | --- |
| 임재범 | [@jaebeom](https://github.com/jaebeom) | orchestration 주, manipulation 부, 저장소 관리 | `dev01` |
| 전제환 | [@JeonJehwan](https://github.com/JeonJehwan) | 팀장, manipulation 주 | `dev02` |
| 이태규 | [@Taegyu-Lee1117](https://github.com/Taegyu-Lee1117) | navigation 주, simulation 부 | `dev03` |
| 박세준 | [@parksejun12](https://github.com/parksejun12) | simulation 주 | `dev04` |

- 역할별로 맡는 일은 [일정의 담당 표](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/planning/schedule.md#담당)에 있다.
- 마스터 PC 는 두 대다. `master01` 은 `IsaacSim14`, `master02` 는 `IsaacSim07` 이다. 둘 다 RTX 5080 Laptop 이다([장비 목록](docs/setup/host-inventory.md)).
- PC 별칭과 IP 도 [장비 목록](docs/setup/host-inventory.md)에 있다.

## 회고

- **판정 기준을 먼저 정하고, 한 번에 한 가지만 바꾼다.** 결과를 보고 기준을 맞추지 않았기 때문에 매 회차 다음 병목이 드러났고, 0/6에서 6/6까지 7번 만에 도달했습니다.
- **한 가지 제어로 끝까지 가지 않는다.** 복도는 Nav2, 병상 앞 마지막 구간은 방향 고정 옆걸음으로 나누자 협탁 접촉이 57회에서 0회가 됐습니다.

## 문서 · 참고

| 알고 싶은 것 | 문서 |
| --- | --- |
| 무엇을 만드나 | [시나리오](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/planning/scenario.md)(팀 확정) |
| 시스템이 어떻게 생겼나 | [시스템 그림](docs/architecture/system-overview.md), [배송 계약 v1](docs/architecture/delivery-contract-v1.md), [ROS2 연동 표](docs/architecture/ros2-integration-table.md), [ADR](docs/adr/README.md) |
| 병원 데모를 어떻게 띄우나 | [병원 전 구간 런카드](docs/runbooks/hospital-full.md), [병원 월드 데모](docs/runbooks/hospital-demo.md), [스테이지 인자](docs/architecture/stage-arguments.md) |
| 무엇으로 합격을 판정하나 | [지표 정책](docs/policy/metrics.md), [실험 protocol](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/experiments/README.md), [증거](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/evidence/README.md) |
| 어떤 회차가 돌았나 | [리하 회차 기록](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/reha/README.md), [실습 기록](https://github.com/jaebeom/ROKEY_P3_A3/blob/v1.1.3/docs/practice/README.md) |
| 장비·네트워크 | [우리 셋업](docs/setup/README.md), [장비 목록](docs/setup/host-inventory.md) |
| 어떻게 일하나 | [작업 절차](docs/process/README.md), [Git 시작 가이드](docs/process/git-start-guide.md) |
| 최종 발표 | [발표 자료](docs/presentation/README.md) |
| 전체 목차와 용어 | [문서 목차](docs/README.md) |

### 작업 규칙

- 공통 규칙은 [repository-rules.md](docs/process/repository-rules.md) 한 곳이다. 사람도 같은 규칙을 따른다.
- 절차는 [CONTRIBUTING.md](CONTRIBUTING.md)에 있다.
- 작업은 폴더가 아니라 브랜치로 나눈다(`feat/`, `fix/`, `docs/`). 이름은 [이름 규칙](docs/process/naming.md)을 따른다.
- ROS 2 코드는 `src/rokey_p3_*/`, Isaac 런타임은 `sim/` 에 둔다.
- 구현 전에 합격 조건을 먼저 정한다([개발 프로세스](docs/process/development-process.md)).
- PR 은 Draft 로 연다. 검토를 반영한 뒤 Ready 로 한 번 바꾼다([GitHub 적용 상태](docs/process/github-governance.md), 재범 9/23 결정).
- 마스터 PC 에서는 코드를 고치지 않는다. 지정 커밋의 배포·실행·수치 수집만 한다([역할](docs/process/agent-workflow.md)).
- 이미 기록된 run 과 frozen protocol 은 고치지 않는다. 정정은 새 파일과 `supersedes` 로 한다.

PR 전에 저장소 루트에서 돌린다. GPU·ROS 없이 Python 만 있으면 된다.

```bash
python3 tools/check_repository.py
python3 tools/evidence.py validate --base origin/main
python3 -m unittest discover -s tests
ruff check .          # pipx install ruff==0.15.8
```

### 참고 자료

- [Isaac Sim 5.1 Documentation](https://developer.nvidia.com/isaac/sim)
- [Nav2 Documentation](https://docs.nav2.org/)
- [ROS 2 Jazzy Documentation](https://docs.ros.org/en/jazzy/)
