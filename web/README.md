# 관제 웹 서비스

사람이 브라우저로 배송 전체 상황을 보고 조율하는 화면. 지금까지 상태 화면은 터미널용
`status_monitor` 뿐이었다.

| 경로 | 무엇 | 주인 |
|---|---|---|
| [`API.md`](API.md) | **계약.** 서버와 화면 사이의 유일한 기준 | backend |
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

## 이 디렉터리의 규칙

- **`web/` 은 colcon 패키지가 아니다.** `COLCON_IGNORE` 가 있다.
- **계약을 먼저 고친다.** 서버에 필드를 더하면 `API.md` 도 같이 고친다 — 프론트는 문서만 본다.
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
