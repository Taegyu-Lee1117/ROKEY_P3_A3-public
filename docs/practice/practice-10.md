# 실습10 — master01, L3-1 시연 경로 회귀(`demo_v2.sh`, headless 1회차·창 모드 2회차)

| 항목 | 값 |
| --- | --- |
| 번호 | 실습10(작전 확정) |
| 날짜·시각 | 2026-09-20(KST). 1회차 02:17:46-02:27:29, 2회차 02:31:04-02:36:00 |
| 장소 | `master01`(IsaacSim14), 도메인 117. 1회차 **headless**, 2회차 **창 모드** |
| 돌린 사람 | 맥마클1(사용자 원격 승인) |
| 출처 | 맥마클1 보고 원문(기록 세션이 직접 받음). 원본은 `master01` `$HOME/markle_tmp/l31/`·`l32/`(저장소 밖). 기록 세션은 `master01` 을 직접 보지 않았다 |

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

### 2회차 — 창 모드 (맥마클1)

| 항목 | 값 |
| --- | --- |
| 관측 첫 줄 | 트리 `419b20b453c6`(1회차와 같음, 커밋 안 한 변경 0), 기동 02:31:04, 계획 캐시 새로 풂(16/16), 창 모드(`DISPLAY=:1`, 1920×1080, 왼쪽 Isaac·오른쪽 firefox `?demo=1`). 종료 02:36:00 |
| 1회차와 다른 환경 | `P3_STAGE_ARGS` 없음, `P3_SESSION_PREFIX=p3v2-l32`, `P3_LOG_DIR=$HOME/markle_tmp/l32`, `P3_SCREEN_SIZE="1920 1080"`, `P3_BROWSER=firefox`, `DISPLAY=:1`, `XAUTHORITY=/run/user/1000/gdm/Xauthority` |
| run | `20260919T173221Z-master01-56c83728`(epoch 1), `20260919T173352Z-master01-e8d0a920`(epoch 2) |
| 사람 조작 | 원격 잠금 해제는 사용자가 `loginctl unlock-session 2` 로 직접 했다(에이전트 권한에서는 막힘). firefox 가 x=116 에 떠서 Isaac 을 가렸고, 새 프로필이라 번역 팝업과 Privacy Notice 탭이 떴다. 시스템 python3 `gi` Wnck 로 창 위치만 옮기고(Isaac 66,32 894×1048, firefox 1026,32 894×1048), XTest 로 Escape 를 한 번 눌러 팝업을 닫았다 |
| 녹화 | `$HOME/markle_tmp/l32/rec-023036.mp4`, 248.8 s, 13,708,997 B, 1920×1080 15 fps x264(ffmpeg x11grab). 깃에 넣지 않는다. `gnome-session-inhibit` 은 동작했고 끝난 뒤 풀렸다 |

트립(sim s, 모두 `HOLD_RETURN`/`pharmacy_only`, pick 1회):

| 순서 | 요청 | 한 바퀴 |
| --- | --- | --- |
| 1 | `r001-0001`(발행기, `ord-0002` ibu 긴급) | 12.72 |
| 2 | `web-l32-0002` `ord-0001` amox | 12.47 |
| 3 | `web-l32-0003` `ord-0004` ibu | 12.83 |
| — | 리셋 02:33:52(수락까지 3 s) | |
| 4 | `r002-0001`(발행기, 또 `ord-0002`) | 12.52 |
| 5 | `web-l32-0005` `ord-0003` amox **수락** | 13.15 |

| 보충 | `REFILL_REQUESTED` → `REFILL_DONE` | 재개까지 더 | 팔 단계 합 |
| --- | --- | --- | --- |
| ibu | 19.92 s | 3.80 s | 23.67 s |
| amox | 18.60 s | 2.85 s | 21.38 s |
| ibu | 21.27 s | 3.80 s | 25.00 s |
| amox | 29.70 s(앞 ibu 보충이 끝나길 기다린 시간 포함) | 2.88 s | 21.72 s |

- grasp miss 없음.
- `aggregate_runs.py`: epoch 1 은 not a trial, epoch 2 는 트립이 2개라 "2 counted trips in one run directory" 로 지표를 내지 않았다.
- Isaac: `stop reason=sigint wall_s=283.160 loop_hz=59.57 sim_s=281.150 rtf=0.993 dispensed=2 render_products=0`, `exit 0`. STOP 1(내릴 때 closing), PAUSE 0, `app_stopped` 0. rtf 는 녹화 켬 0.990, 끔 0.993. VRAM 최대 2598 MiB. RSS(kit python3 1개) 5.28 GiB 는 멈춘 값이고, 1회차와 세는 방식이 달라 절대값을 비교하지 않는다.
- WARN: 팔 8줄(4쌍, `joint_states` 공백 0.20-0.23 s), 스택 1줄(종료 ctrl-c 줄), 그 밖 0. `down` 은 모두 `exit 0`(browser 130 = C-c).

캡처: 맥마클1 이 한 장씩 보내는 중(기록 세션 대조 대기).

## 문제

| P | 내용 | 출처 | 담당 | PR |
| --- | --- | --- | --- | --- |
| P24 | 발행기(`order_generator`)가 epoch 마다 주문 풀의 요청을 자동으로 보낸다(두 회차 모두 `ord-0002`). 그래서 리셋 뒤 웹이 같은 주문을 보내면 `unknown_or_used_order` 로 거부된다. 발행기가 쓰지 않는 주문(2회차 `ord-0003`)은 리셋 뒤에도 받아졌다. runbook 대본에 이 동작이 없다 | 맥마클1 실습10 1·2회차 | 기록(runbook), 설정은 작전 판단 | 아직 없음 |
| P25 | 창 모드에서 firefox 가 Isaac 을 가리는 자리(x=116)에 뜨고, 새 프로필의 첫 실행 팝업(번역, Privacy Notice)이 뜬다. `demo_v2.sh` 는 창 위치를 못 정한다(스크립트 주석). 2회차는 시스템 python3 `gi` Wnck 와 XTest 로 손으로 옮기고 닫았다 | 맥마클1 실습10 2회차 | 작전 판단(정비 `demo_v2.sh` 또는 운영 절차) | 아직 없음 |

기록 세션이 코드에서 본 것: `stub_loop.launch.py` 의 `max_requests` 기본값은 1 이고("스텁 한 바퀴는 1건이다. 0 이면 주문 풀 전부"), 발행기는 epoch 마다 그만큼 보낸다(`order_generator_node.py`). 발행기를 끄는 launch 인자는 없다.

참고(문제 아님):

- RSS 는 기동 직후 올라간 뒤 실행 중에는 늘지 않았다(10분, 샘플 10개).

## 다음 실습에서 확인할 것

- P24: 시연 대본에서 발행기 요청과 웹 요청이 주문을 나눠 쓰는 방법(작전 판단).
- 보충 시간이 실습8·9 보다 짧아진 원인(트리 차이).
- 더 긴 실행에서도 RSS 가 평평한지.
