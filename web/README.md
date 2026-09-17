# 관제 웹 서비스

사람이 브라우저로 배송 전체 상황을 보고 조율하는 화면. 지금까지 상태 화면은 터미널용
`status_monitor` 뿐이었다.

| 경로 | 무엇 | 주인 |
|---|---|---|
| [`api.md`](api.md) | **계약.** 서버와 화면 사이의 유일한 기준 | backend |
| [`backend/`](backend/) | ROS 2 상태를 HTTP/WebSocket 으로 내보내는 게이트웨이 | backend |
| [`frontend/`](frontend/) | 브라우저 화면 | frontend |

## 빨리 띄워 보기 (ROS 없이)

```bash
cd web/backend
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m app.main --mock --loop --static ../frontend
# http://127.0.0.1:8000
```

녹화 fixture(조제실 한 바퀴 + 보충 + 리셋, 85 sim s)를 재생해 **실물과 똑같은 API** 를 낸다.
ROS 도 Isaac 도 colcon 도 필요 없다. `--static` 을 주면 화면과 API 가 같은 출처가 된다.

자세한 것은 [`backend/README.md`](backend/README.md) — 설치·3단계 띄우기·시연 점검표.

## master02 시연 절차

> **전제 1 — Ubuntu 24.04 에서는 `python3.12-venv` 가 있어야 한다.**
> 없으면 `python3 -m venv` 가 `ensurepip` 오류로 실패한다(시스템 pip 도 없다).
> `sudo apt install python3.12-venv` 가 필요하고, **이건 시스템 변경이라 재범의 결정이다.**
>
> **전제 2 — pip 설치 동의.** `requirements.txt` 를 venv 안에
> 설치하는 것뿐이고 시스템에는 손대지 않지만, **동의 전에는 이 절차를 시작하지 않는다.**

master02 관측값: Python 3.12.3 · firefox·google-chrome 있음 · pypi 접속 됨 · 8000-8010 비어 있음.

### 1. 설치 (한 번)

```bash
cd <저장소>
python3 -m venv --system-site-packages web/backend/.venv
web/backend/.venv/bin/pip install -r web/backend/requirements.txt
```

`--system-site-packages` 가 **필수**다. 없으면 venv 안에서 `rclpy` 가 안 보여 실물 모드가 죽는다.

pip 가 실제로 가져오는 것은 `fastapi`·`uvicorn`·`websockets`(+ 개발용 `pytest`·`httpx`)뿐이다.
`pyyaml` 은 ROS 가 이미 들고 있어 `Requirement already satisfied` 로 넘어간다.
**시스템에는 아무것도 설치하지 않는다.**

### 2. ROS 환경

```bash
source /opt/ros/jazzy/setup.bash
source <워크스페이스>/install/setup.bash
```

**확인**(이게 되어야 게이트웨이가 뜬다):

```bash
web/backend/.venv/bin/python -c   "from rokey_p3_interfaces.msg import Event; from rokey_p3_orchestrator import status_view; print('OK')"
```

`ROS_DOMAIN_ID` 는 **스택과 같은 값**이어야 한다. 다르면 토픽이 하나도 안 온다 —
화면은 뜨는데 전부 `unknown` 으로 보인다.

### 3. 띄우기

tmux 세션 이름은 **`m2-web`** 이다.

```bash
tmux new-session -d -s m2-web   "cd <저장소>/web/backend && ROS_DOMAIN_ID=<스택과 같은 값>    .venv/bin/python -m app.main --host 10.10.0.2 --port 8000 --static ../frontend"
```

**먼저 보기 전용으로 한 번 띄워 보는 것이 안전하다** — 같은 기계에서만 열고 명령은 닫아 둔다:

```bash
ROS_DOMAIN_ID=<스택과 같은 값> .venv/bin/python -m app.main   --host 127.0.0.1 --port 8000 --static <프론트 경로>/web/frontend
```

**명령 API 는 기본으로 꺼져 있다.** 시연 운영자가 웹에서 리셋·요청을 넣기로 정했으면
`--allow-commands` 를 붙인다. 붙이지 않으면 화면의 그 버튼들이 403 을 받는다.

`--host` 를 `127.0.0.1` 밖으로 열면 기동 로그에 경고가 찍힌다. **이 서버에는 인증이 없다** —
교육장 유선망 안에서 쓰는 전제다. 그 밖에서는 리버스 프록시나 방화벽이 앞에 있어야 한다.

### 4. 시연 전 점검표

| 확인 | 명령 | 기대 |
|---|---|---|
| 화면이 뜬다 | `curl -s -o /dev/null -w '%{http_code}' http://10.10.0.2:8000/` | `200` |
| API 가 산다 | `curl -s http://10.10.0.2:8000/api/snapshot \| head -c 80` | JSON |
| `/clock` 이 산다 | snapshot 의 `clock.alive` | `true` |
| 신호가 신선하다 | snapshot 의 `signals.*.stale` | 전부 `false` |
| 고장 흉내가 꺼져 있다 | snapshot 의 `mock_faults` | `[]` |
| 명령 상태가 뜻대로다 | `curl -X POST .../api/reset` | 열었으면 `202`, 아니면 `403` |

`mock_faults` 가 비어 있지 않으면 **개발용 스위치가 켜진 채 떴다는 뜻이다.** 내리고 다시 띄운다.

### 5. 내리기

```bash
tmux send-keys -t m2-web C-c     # SIGINT. PID 로 kill 하지 않는다
tmux kill-session -t m2-web
```

## 이 디렉터리의 규칙

- **`web/` 은 colcon 패키지가 아니다.** `COLCON_IGNORE` 가 있다.
- **계약을 먼저 고친다.** 서버에 필드를 더하면 `api.md` 도 같이 고친다 — 프론트는 문서만 본다.
  `backend/tests/test_contract_doc.py` 가 둘이 갈라지면 실패시킨다.
- **원문을 베끼지 않는다.** 단계표·신호 목록·신선도 임계·이벤트 순서 키는
  `rokey_p3_orchestrator/status_view.py` 를 `import` 해서 쓴다(그 파일은 ROS 를 import 하지 않는다).
  베껴 두면 터미널 모니터와 웹이 서로 다른 말을 하게 된다.
- **새 msg/srv 를 만들지 않는다.** 메시지는 `rokey_p3_interfaces` 만 쓴다.
- **`src/` 를 웹 때문에 고치지 않는다.** 필요하면 작전에 올린다.

## 안전 기본값

- bind 는 `127.0.0.1`. 외부 노출은 `--host` 를 **명시해야만** 된다.
- 명령 API(`POST /api/reset`·`/api/requests`)는 기본 **403**. `--allow-commands` 로만 열린다.
- `/evaluator/cabinet` 은 평가 전용이라 기본으로 구독·표시하지 않는다.
- 환자 식별자(`patient_id`)는 **서버 로그에 남기지 않는다.**
