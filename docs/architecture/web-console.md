# 관제 웹 서비스

- 상태: **proposed** (2026-09-17). `web/` 코드는 아직 `main` 에 없다. 프론트·백엔드 세션이 삼성 PC 에서 작업 중이다.
- 이 문서는 [계약 v1](delivery-contract-v1.md)을 바꾸지 않는다. 계약이 이미 적어 둔 "GUI" 소비자 자리(`/orders/status`, `/events` 의 방향, `/deliver` 의 클라이언트)를 웹으로 채운다.
- 아래 내용은 작전 세션이 전달한 설계다. 코드와 대조하지 않았다(기록 미확인). 코드가 들어오면 코드에 맞춘다.

## 목적

| 단계 | 하는 일 |
| --- | --- |
| 1단계(보기) | 전체 상황, 배송 모드, 알람, 에러 로그를 브라우저 한 화면으로 본다 |
| 2단계(명령) | 리셋 요청, 배송 요청 넣기. 켜는 인자가 있을 때만 |

시나리오의 "마스터 2 상태 GUI"([시나리오 1절 호스트](../planning/scenario.md#호스트))와 터미널용 `status_monitor`(#92) 자리를 브라우저로 넓힌 것이다. 판정에는 쓰지 않는다. 판정은 `event_logger` run 기록이다.

## 구성

| 부분 | 내용 |
| --- | --- |
| 백엔드 | rclpy 구독 + FastAPI(HTTP·WebSocket). 받은 메시지는 `rokey_p3_orchestrator` 의 `status_view.StatusModel` 을 재사용해 모은다(ROS 를 import 하지 않는 모듈이다) |
| 프론트 | 빌드 단계가 없는 정적 페이지. 백엔드가 서빙하고 WebSocket 으로 갱신을 받는다 |
| 구독(기록 세션 제안, 백엔드 코드와 미대조) | `StatusModel` 을 채우는 `status_monitor` 의 구독 토픽: `/clock`, `/events`, `/orders/status`, `/pharmacy/dispenser/status`, 인터락 신호(`at_home`·`base/stopped`·`gripper/holding`), `/pharmacy/belt`, `/evaluator/cabinet`. QoS 는 계약 v1 표대로 |
| 명령(2단계) | `/orchestrator/reset` 서비스, `/deliver` 액션 클라이언트. `--allow-commands` 없이 띄우면 명령 경로가 없다 |

API 문서는 `web/API.md`, 실행 방법은 `web/README.md` 에 둔다(백엔드 세션 몫).

## 띄우는 단계

| 단계 | 어디서 | 조건 |
| --- | --- | --- |
| ① 개발 | 삼성 PC | `--mock`(ROS 없이 가짜 데이터), `127.0.0.1` 에만 bind |
| ② ROS 연결 확인 | 삼성 PC 로컬 | `stub_loop` 와 백엔드를 같은 PC, 자기 도메인에서 띄운다. `master02` 가 필요 없다 |
| ③ 시연 | `master02`, tmux 세션 `m2-web` | 스택과 같은 도메인. 유선 `10.10.0.2` 에 bind, 다른 PC 의 브라우저로 접속. 명령은 `--allow-commands` 일 때만 |

- ③ 은 [장비 목록](../setup/host-inventory.md)의 `master02` 에서 돈다. 도메인 규칙은 [9/17 실측의 도메인 규칙](../setup/ros2-wired-network.md#도메인-규칙-제안-미결정)을 따른다.
- 내릴 때는 `tmux send-keys -t m2-web C-c` 로 내린다([세션 운영](../process/agent-workflow.md#917-부터의-세션-운영)).

## 계약과의 관계

- 새 토픽·서비스·액션·타입은 없다.
- 트립 상태는 `status_view` 처럼 최근 이벤트로 **추정**한다. orchestrator FSM 상태를 읽지 않는다.
- 2단계 명령은 계약에 이미 있는 입구(`/orchestrator/reset`, `/deliver`)만 쓴다. 수락 조건은 계약 [`/deliver`](delivery-contract-v1.md#deliver) 그대로다.

## 미결정

| 항목 | 내용 |
| --- | --- |
| `master02` 에 pip 패키지 설치 | FastAPI 등. 재범 동의가 필요하다 |
| 포트 | 정하지 않았다 |
| 배송 모드를 어디서 얻는가 | 모드(`single`·`urgent`·`batch_room`·`batch_ward`)는 `/deliver` 액션 goal 에만 있다. 액션 goal 은 토픽으로 구독되지 않아 웹이 볼 수 없다. 이벤트·주문 상태에서 추정할지, 계약에 싣을지 |
