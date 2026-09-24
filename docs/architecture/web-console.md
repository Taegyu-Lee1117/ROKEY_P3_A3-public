# 관제 웹 서비스

- 상태: **proposed** (2026-09-17 작성, 2026-09-18 갱신).
- `web/` 코드는 `main` 에 있다. 프론트는 PR #112, 백엔드는 PR #117(실물 브리지 포함)로 들어왔다. `check_repository` 의 `web/` 영역 허용은 PR #114 다. API 정본은 [`web/api.md`](../../web/api.md)다.
- 이 문서는 [계약 v1](delivery-contract-v1.md)을 바꾸지 않는다. 계약이 이미 적어 둔 "GUI" 소비자 자리를 웹으로 채운다: `/orders/status`·`/events` 의 방향, `/deliver` 의 클라이언트.
- 출처 표시:
  - "#112" 는 기록 세션이 PR #112 의 `web/frontend/README.md`·`js/api.js` 에서 읽은 것이다.
  - 그 밖은 작전 세션 전달이고 기록 세션은 확인하지 않았다.
  - `web/api.md` 가 들어오면 그것을 기준으로 이 문서를 맞춘다.

## 목적

| 단계 | 하는 일 |
| --- | --- |
| 1단계(보기) | 전체 상황, 배송 모드, 알람, 에러 로그를 브라우저 한 화면으로 본다 |
| 2단계(명령) | 리셋 요청, 배송 요청 넣기. 켜는 인자가 있을 때만 |

시나리오의 "마스터 2 상태 GUI"([시나리오 1절 호스트](../planning/scenario.md#호스트))와 터미널용 `status_monitor`(#92) 자리를 브라우저로 넓힌 것이다. 판정에는 쓰지 않는다. 판정은 `event_logger` run 기록이다.

## 구성과 파일 주인

| 경로 | 무엇 | 주인 |
| --- | --- | --- |
| `web/frontend/` | 빌드 단계가 없는 정적 페이지. 데이터는 `web/api.md` 의 API 만 쓰고 ROS 를 모른다(#112) | 프론트 세션 |
| `web/backend/` | 게이트웨이. rclpy 구독 + FastAPI(HTTP·WebSocket). 받은 메시지는 `rokey_p3_orchestrator` 의 `status_view.StatusModel` 을 재사용해 모은다 | 백엔드 세션 |
| `web/api.md` | 프론트와 백엔드 사이의 계약(HTTP·WS 모양, 거부 코드) | 백엔드 세션 |
| `web/README.md` | 실행 방법 | 백엔드 세션 |
| `web/COLCON_IGNORE` | colcon 이 `web/` 을 빌드 대상으로 훑지 않게 한다(#112) | 프론트·백엔드 |

- 명령(2단계)은 `/orchestrator/reset` 서비스와 `/deliver` 액션 클라이언트다. `--allow-commands` 없이 띄우면 명령 경로가 없다.
- 삼성 PC(`rokey-550XBE-350XBE`)는 저장소에 deploy key(쓰기 허용)로 붙는다.

## 동작 규칙

| 항목 | 규칙 |
| --- | --- |
| WebSocket 주기 | 변화가 없어도 1 s 에 한 번 `snapshot` 을 push 한다(keepalive, #112) |
| 연결 끊김 판정 | 마지막 WS 프레임 뒤 3 s(`PUSH_GRACE_S`). 신호가 낡았는지(`age_wall_s`·`stale`, 토픽 1.0 s·`/clock` 2.0 s)와는 다른 판정이다(#112) |
| 거부 코드 | 명령 거부는 코드 7종으로 돌려준다. 목록은 [`web/api.md`](../../web/api.md) |
| `--mock-fault` | 개발 전용 고장 흉내. `--mock` 없이 주면 기동을 거부한다(#112) |
| 배송 모드 출처 | `REQUEST_ACCEPTED` 이벤트의 `detail` compact JSON(#104). `detail` 이 비면 모드는 `null` 이고 화면은 "모드 불명" 으로 뜬다. 오류가 아니라 정상 경로다(#112) |
| 트립 상태 | `status_view` 처럼 최근 이벤트로 **추정**한다. orchestrator FSM 상태를 읽지 않는다 |

## 띄우는 단계

| 단계 | 어디서 | 조건 |
| --- | --- | --- |
| ① 개발 | 삼성 PC | `--mock`(fixture 재생), `127.0.0.1` 에만 bind |
| ② ROS 연결 확인 | 개발 PC 로컬 | `stub_loop` 와 실물 모드 백엔드를 같은 PC 에서, 남과 겹치지 않는 `ROS_DOMAIN_ID` + `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`. `master02` 가 필요 없다 |
| ③ 시연 | 스택과 같은 PC(`tools/demo_v2.sh` 의 `web` 역할, 두 PC 면 `P3_ROLES` 로 고른 쪽) | 도메인은 **`P3_DOMAIN`** 이다. `demo_v2.sh` 가 스테이지·팔·스택·웹에 같은 값을 넘긴다. 도메인은 고정값이 아니다. 회차의 기동 명령이 정한다. 9/23–24 회차는 131·141 이다([9/24 설계 점검](../analysis/2026-09-24-design-gap-plan.md) G6). 명령은 `--allow-commands` 일 때만 |

- **재범 결정(9/24)**: 웹의 도메인은 고정값을 두지 않는다 — 시연 웹은 `P3_DOMAIN`(스택과 같은 값)이다. 도메인 규칙은 [9/17 실측의 도메인 규칙](../setup/ros2-wired-network.md#도메인-규칙-제안-미결정)을 따른다.
- 내릴 때는 `tmux send-keys -t m2-web C-c` 로 내린다([세션 운영](../process/agent-workflow.md#917-부터의-세션-운영)).

### `master02` 환경 관측 (9/17, 마클2, 작전 전달·기록 미확인)

| 항목 | 값 |
| --- | --- |
| 브라우저 | `firefox`, `google-chrome` 있음 |
| Python | 3.12.3 |
| fastapi | 없음 |
| PyPI 접속 | HTTP 200 |
| 포트 8000-8010 | 비어 있음 |

## 계약과의 관계

- 새 토픽·서비스·액션·타입은 없다.
- 배송 모드는 계약 메시지를 바꾸지 않고 `REQUEST_ACCEPTED.detail` 문자열(#104)에서 읽는다. 계약 2.6 에 이 한 줄을 적을지는 재범 결정 뒤다(보호 경로).
- 2단계 명령은 계약에 이미 있는 입구(`/orchestrator/reset`, `/deliver`)만 쓴다. 수락 조건은 계약 [`/deliver`](delivery-contract-v1.md#deliver) 그대로다.

## 미결정

| 항목 | 내용 |
| --- | --- |
| `master02` venv 에 pip 설치 | **정함: 허용(9/17 저녁, 재범, 작전 세션 전달).** 관제 웹 백엔드 requirements 를 venv 안에 설치한다. sudo 없음 |
| 9/21 범위 | 보기 + 리셋 버튼까지인지, 요청 넣기까지인지 |
| 포트 | 정하지 않았다. 9/17 관측으로는 8000-8010 이 비어 있다 |
| **저장소 (이력 조회)** | **재범 결정(9/24): 메모리로 두고 한계를 명시한다**(아래). **지금 백엔드에는 저장소가 없다** — `state.py` 가 메모리에만 이벤트를 모으고, 재시작하면 화면이 빈다(`grep -riE 'sqlite\|postgres\|database' web/backend/app/` 0건). 화면이 "어제 run" 이나 주문 이력을 보여 주려면 무언가 필요하다. 옛 제안(9/24 결정으로 지금은 두지 않는다): run 별 JSONL 이 계속 원본(authoritative)이고, 웹 백엔드가 조회용 SQLite 하나를 둔다. JSONL 에서 읽어 채우며 판정을 다시 내리지 않는다 — 두 곳이 다르면 JSONL 이 맞다. [orchestrator 설명](../../src/rokey_p3_orchestrator/README.md)의 구분이 그대로 유지된다. 로봇 제어 경로에는 여전히 DB 가 없다(FSM 은 메모리). **지금의 한계(9/24, `web/backend/app/state.py`)**: 이벤트 버퍼 500건(`event_buffer`)·로그 500줄(`log_buffer`)·스냅숏 `recent_events` 12건, 넘으면 오래된 것부터 버린다. 판정·큐(`/api/queue`)는 현재 epoch 만 본다 — 리셋하면 지난 epoch 주문은 대기로 돌아간다. 웹을 재시작하면 latched 토픽(`/events` depth 500, `/orders/status` depth 50)으로 다시 받는 만큼만 돌아온다. 회차 기록의 원본은 event_logger 의 run 디렉토리다 |
