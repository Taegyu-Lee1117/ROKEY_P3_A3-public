# 실습10 — master01, L3-1 headless 1회차(시연 경로 회귀, `demo_v2.sh`)

| 항목 | 값 |
| --- | --- |
| 번호 | 실습10(작전 확정) |
| 날짜·시각 | 2026-09-20 02:17:46-02:27:29(KST) |
| 장소 | `master01`(IsaacSim14), 도메인 117, **headless** |
| 돌린 사람 | 맥마클1(사용자 원격 승인) |
| 출처 | 맥마클1 보고 원문(기록 세션이 직접 받음). 원본은 `master01` `$HOME/markle_tmp/l31/`(저장소 밖). 기록 세션은 `master01` 을 직접 보지 않았다 |

## 목적

`master01` 에서 9/21 시연 경로(`tools/demo_v2.sh`)가 그대로 도는지 본다(L3-1 회귀). 창 모드 녹화 회차는 작전 슬롯을 기다리는 중이다.

## 구성

| 부분 | 값 |
| --- | --- |
| 관측 첫 줄 | 트리 `419b20b453c6`(`release/20260920-419b20b`, 커밋 안 한 변경 0, install 02:10:56), 기동 02:17:46, 계획 캐시 새로 풂(16/16, 58.2 s), headless |
| 기록 세션 확인 | `419b20b` 는 `main` 에 있다(#288 머지 커밋, 2026-09-19 17:08:32 UTC) |
| 명령 | `tools/demo_v2.sh up` |
| 환경 | `P3_DOMAIN=117`, `P3_M0609=$HOME/cobot3_ws/isaacpjt/M0609`, `P3_DISPENSER_FILE=$HOME/markle_tmp/dispenser_refill.yaml`(sha256 `b12bd67f…`, 9/17 파일과 같음), `P3_STAGE_ARGS=--headless`, `P3_RUN_HOST=master01`, `P3_SESSION_PREFIX=p3v2-l31`, `P3_LOG_DIR=$HOME/markle_tmp/l31` |
| 웹 venv | release 폴더 안, `--system-site-packages` |
| run | `20260919T171937Z-master01-60bbdb40`(epoch 1), `20260919T172450Z-master01-f6d064c9`(epoch 2). 원본 sha256 목록은 `$HOME/markle_tmp/l31/runs.sha256` |

## 관측

### 사람이 본 것

없음(headless, 캡처 없음).

### 로그로 본 것 (맥마클1)

트립(sim s). 모두 `HOLD_RETURN`(`pharmacy_only`)이고 pick 은 1회씩이었다.

| 순서 | 요청 | 한 바퀴 |
| --- | --- | --- |
| 1 | `r001-0001` ibu 긴급(발행기) | 12.43 |
| 2 | `web-l31-0002` amox 1인 | 12.53 |
| 3 | `web-l31-0003` ibu 1인 | 12.35 |
| — | 리셋 | |
| 4 | `r002-0001` ibu 긴급(발행기) | 12.52 |

| 보충 | `REFILL_REQUESTED` → `REFILL_DONE` | 재개까지 더 |
| --- | --- | --- |
| ibu | 19.95 s | 3.81 s |
| amox | 18.69 s | 2.85 s |
| ibu | 21.27 s | 3.84 s |

- 보충이 실습8(46.4-52.4 s)·실습9(45.5 s)보다 짧다. 트리가 다르다(실습9 `10c8e83` → 이번 `419b20b`). 무엇이 줄였는지는 이 보고에 없다.
- `aggregate_runs.py`(epoch 2): `lap_success` 1, `lap_s` 12.517, `dispense_to_end_s` 9.117, `refill_s` 21.267. epoch 1 은 not a trial.
- Isaac: STOP 0, PAUSE 0, `app_stopped` 0, rtf 0.990, loop_hz 59.42, 벨트 ratio 1.000(4회), VRAM 2319 → 2354 MiB. RSS 는 기동 1분 뒤(02:18:47)부터 끝까지 10.06 GiB(= 10.55 GB) 그대로였다(1분 간격 샘플 10개, 맥마클1 보정). `down` 은 모두 `exit 0`.
- WARN: 팔 2줄(`joint_states` 공백 0.22 s), 그 밖 0.

## 문제

| P | 내용 | 출처 | 담당 | PR |
| --- | --- | --- | --- | --- |
| P24 | 발행기(`order_generator`)가 epoch 마다 주문 풀의 요청을 자동으로 보낸다. 그래서 리셋 뒤 웹이 같은 주문(`ord-0002`)을 보내면 `unknown_or_used_order` 로 거부된다. runbook 대본에 이 동작이 없다 | 맥마클1 실습10 | 기록(runbook), 설정은 작전 판단 | 아직 없음 |

기록 세션이 코드에서 본 것: `stub_loop.launch.py` 의 `max_requests` 기본값은 1 이고("스텁 한 바퀴는 1건이다. 0 이면 주문 풀 전부"), 발행기는 epoch 마다 그만큼 보낸다(`order_generator_node.py`). 발행기를 끄는 launch 인자는 없다.

참고(문제 아님):

- RSS 는 기동 직후 올라간 뒤 실행 중에는 늘지 않았다(10분, 샘플 10개).

## 다음 실습에서 확인할 것

- 창 모드 녹화 회차(작전 슬롯 대기).
- P24: 시연 대본에서 발행기 요청과 웹 요청이 주문을 나눠 쓰는 방법(작전 판단).
- 보충 시간이 실습8·9 보다 짧아진 원인(트리 차이).
- 더 긴 실행에서도 RSS 가 평평한지.
