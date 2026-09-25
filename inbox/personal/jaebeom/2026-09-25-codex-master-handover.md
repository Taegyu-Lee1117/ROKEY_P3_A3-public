# master01·master02 관측 인계 — 마클1·마클2(Claude) → Codex

- 작성 세션: 아키(CLOUD)-P3A3/0924 (Claude Code, cloud developer). 작성 시각 2026-09-25 21:5x KST.
- 발신: Claude Code / cloud developer / `claude/dreamy-goodall-yl5pok`
- 수신: **Codex / master observer** (master01 `IsaacSim14`, master02). 결정권자: 재범.
- 기준: main `1f46aa4`(#719 머지, 9/25). 골든 후보 `0b1319b`. protocol `hospital-full-acceptance-v1` **frozen**(9/24 23:14Z). 회차 원문 #240 마지막 댓글 5828957109(9/25 16:56 KST).
- 상태: 인계. 재범 지시(9/25 21:4x "Codex 한테 로컬꺼 넘긴다").
- 이 문서는 클라우드에서 #240·main 문서만 보고 썼다. 마스터 디스크는 못 봤다. 12절 한계를 먼저 본다.

## 0. 한 줄

마클1·마클2(Claude Code, master01·02 관측 세션)가 계정 주간 한도로 멈췄다(리셋 **9/26 23:00 KST**). 그때까지 Codex 가 같은 자리에서 **observer** 를 맡는다. 하는 일은 셋이다. 정해진 SHA 로 회차를 띄우고, 로그·수치를 모아 #240 에 올리고, 끝나면 잔류 0 을 확인한다. 코드·설정·합격선은 건드리지 않는다.

## 0.5 끊긴 상황 (Codex 가 먼저 알아야 할 것)

- **무엇이 끊겼나.** 마클1(master01)·마클2(master02)는 Claude Code 로컬 세션이다. 9/25 오후 계정 **주간 한도**(`seven_day`)에 걸려 새 턴이 거절된다. 세션 기록상 마지막 턴은 마클1 17:54 KST, 마클2 18:06 KST 다. 둘 다 IDLE 이고 rate limit 상태는 `rejected` 다. 리셋은 **9/26 23:00 KST** 다. 작전·시뮬통합·발표 세션(같은 계정, Opus)도 같은 시각부터 거절이 났다. 마1검증(Sonnet)은 13:35 KST 에 아직 허용이었고 그 뒤는 모른다. 클라우드 세션(아키, 이 문서 작성자)은 살아 있다.
- **마지막 흔적.** #240 마지막 댓글은 16:55(마클2 attempt 12)·16:56(마클1 회차135) KST 다. 그 뒤 17:54·18:06 까지 두 세션이 턴을 더 썼지만 #240·#576·PR 어디에도 게시가 없다. 그 턴이 무엇이었는지는 **모른다.** 한도 거절 자체였을 수도 있고, attempt 13 을 띄우다 끊겼을 수도 있다.
- **러너가 어떻게 도는지(재범 확인 9/25 22:23 KST, PR #722 리뷰 5318209224).** master01 의 `m1-run.sh` 는 `hospital_orders.py` 를 **백그라운드로 띄우고 끝난다.** `m1-watchdog.sh` 는 Isaac 프로세스와 `gaps.csv` 갱신을 감시할 뿐, 주문이 끝나도 7200 s 가 지나도 **stage·녹화를 정리하지 않는다.** master02 러너는 마클2 원문(5828600444)대로 7200 s 까지 기다린 뒤 닫는 규칙이 있다. 두 마스터가 다르다. 그래서 "러너가 떠 있으면 끝날 때까지 기다린다" 는 master01 에는 맞지 않는다.
- **그래서 첫 할 일은 "지금 마스터에 무엇이 남아 있나" 다.** 두 마스터에서 아래를 먼저 본다. 결과를 착수 댓글에 그대로 붙인다. 아무것도 죽이기 전에 본다.

  ```bash
  tmux ls                                              # p3v2-* 가 있으면 attempt 가 떠 있다
  pgrep -af 'isaacsim|kit/kit|demo_v2|hospital_orders|m1-run|m1-watchdog|gst-launch-1.0|ffmpeg|rec_guard'
  ls -dt ~/markle_tmp/*/ | head -3                     # 가장 새 attempt 폴더
  ls -l ~/markle_tmp/<가장 새 폴더>/{done,rec.stop,SUMMARY.txt,SHA256SUMS,run.out,orders_status.txt,infra.txt} 2>&1
  tail -5 ~/markle_tmp/<가장 새 폴더>/run.out ; tail -3 ~/markle_tmp/<가장 새 폴더>/orders_status.txt
  cat /proc/loadavg
  ```

  네 갈래다.
  - **끝나고 닫힌 attempt**(`done`·SUMMARY.txt 있음, 프로세스 없음): 댓글만 안 올라간 것이다. 7절 형식으로 올린다("마클 러너가 돌리고 Codex 가 게시").
  - **러너가 기다리는 중**(master02 형): 끝날 때까지 둔다. 죽이지 않는다. 끝나면 위와 같이 올린다.
  - **러너 없이 stage 가 살아 있고 주문 상태가 더 갱신되지 않음**(master01 형. 9/25 22:23 의 attempt 13 이 이것이다): **0.6절 순서로 Codex 가 닫는다.** 기다려도 아무도 닫지 않는다.
  - **깨끗함**(프로세스 없음, 마지막 폴더가 닫혀 있음): 4절로 간다.
- **게시·기록은 누가 하나.** Codex 는 #240 원문만 올린다. 리하 파일·evidence·PR 대응은 클라우드(아키)가 받는다. 마1검증이 한도에 걸려 있으면 evidence 등록이 늦어질 뿐이다. Codex 는 기다리지 않는다.

## 0.6 attempt 13 의 실제 상태와 닫는 순서 (재범 확인 9/25 22:23 KST)

**관측(재범, master01).** stage 와 ffmpeg 가 5시간 30분 넘게 떠 있었다(attempt 12 를 16:53 에 내린 직후 마클1 이 띄운 것으로 본다. 정확한 기동 시각은 `up.console`·stage 로그 첫 줄에서 읽는다). `orders_status.txt` 에 state 2 가 10건 있다. `SUMMARY.txt`·`SHA256SUMS`·`done`·`rec.stop`·`down` 기록은 없다. master02 는 SSH connection refused 라 못 봤다. **판정은 아직 없다.**

**종료 권한.** 마클1·마클2 가 이번 attempt 에 띄운 프로세스(stage·스택·녹화·감시)는 인계 범위다. **Codex 가 내린다.** 근거는 재범 인계 결정(9/25)과 이 리뷰의 요청이다. 그 밖의 프로세스(소유자를 모르는 것)는 여전히 #240 에 묻고 내리지 않는다. "자기가 띄운 것만 내린다" 규칙에서 마클의 자리를 Codex 가 이어받은 것이다.

**책임.** `record_qa`·SHA256SUMS·`aggregate_runs`·#240 게시는 observer(Codex) 몫이다. 마클이 하던 그대로다. **PASS/FAIL·timeout 판정은 Codex 가 하지 않는다.** 마1검증(또는 통합검증)이 run 기록을 대조해 정한다. Codex 는 "관측" 이라고 쓰고 판정에 필요한 시각을 빠짐없이 적는다.

**닫는 순서(master01, 증거를 먼저 건지고 그 다음 내린다).** 모든 시각은 `date -u +%FT%TZ` 로 적는다.

1. 증거 스냅샷. 아무것도 죽이기 전에 폴더에 남긴다.
   ```bash
   F=~/markle_tmp/<attempt 13 폴더>; cd $F
   date -u +%FT%TZ > codex.close.start
   cp -a orders_status.txt orders_status.at-close.txt; cp -a events.log events.at-close.log 2>/dev/null
   ps -eo pid,etimes,cmd | grep -E 'isaacsim|kit/kit|ffmpeg|gst-launch|hospital_orders|m1-watchdog' | grep -v grep > procs.at-close.txt
   tmux ls > tmux.at-close.txt 2>&1; cat /proc/loadavg > loadavg.at-close.txt
   ```
   같은 ROS 환경(런카드 2절)에서 `ros2 topic echo /orders/status --once` 가 되면 `orders_status.ros.at-close.txt` 로도 남긴다. 안 되면 "미실행" 이라 적는다.
2. 기동·완료 시각을 찾아 적는다(판정 입력). stage 로그 첫 타임스탬프 = 기동. `orders_status.txt`·`events.log` 의 마지막 DELIVERED/DOCKED 시각 = 완료. `attempt_wall_s` 는 마1검증이 계산한다. Codex 는 두 시각만 적는다.
3. 녹화를 먼저 닫는다. `kill -INT $(cat viewport.pid)`(파일 이름은 폴더의 `*.pid`). `date +%s > viewport.end; touch rec.stop`. INT 라야 파일이 닫힌다. 절대 KILL 하지 않는다.
4. `python3 tools/record_qa.py --record <녹화 파일> --started <viewport.start 의 시각> --ended <viewport.end 의 시각>` (긴 파일은 `--wall-s` 대신 `--started/--ended` 가 맞다). 결과 줄을 `SUMMARY.txt` 에 붙인다. 5시간짜리라 "녹화 결손" 이 나와도 파일은 지우지 않고 줄을 그대로 적는다.
5. 스택·stage 를 내린다. attempt 의 `env.sh` 를 source 한 뒤 `P3_WORLD=hospital tools/demo_v2.sh down`. `down.console` 에 출력을 남긴다. 내려가지 않는 것이 있으면 그 이름만 적고 강제로 죽이지 않는다(#240 에 묻는다).
6. 잔류 넷(런카드 0절 7)을 보고 `잔류 0` 또는 남은 목록을 적는다. `m1-watchdog.sh` 가 아직 떠 있으면 그것도 attempt 의 것이니 내린다(tmux 창이면 `C-c`).
7. `sha256sum` 전체 64자로 `SHA256SUMS` 를 만든다(로그·mkv·csv·event_logger·at-close 파일 전부). `date -u +%FT%TZ > done`.
8. 집계: `python3 tools/aggregate_runs.py --json`(인자는 `--help` 로 확인. 마클1 원문은 `#709 aggregate_runs(b38b74b) --json`, `#714 … --attempt 16 --json`). 안 돌면 "aggregate 미실행" 이라 적고 넘어간다.
9. #240 에 7절 형식으로 올린다. 제목은 `[Codex master01 observer] campaign 2 attempt 13(phase E 다중 PC 10건) — 마클1 기동·Codex 종료 — 관측`. 본문에 반드시: 기동 시각, 10건 state 2 의 마지막 시각, 닫은 시각, "runner 없이 stage 가 N h 떠 있었다", record_qa 줄 그대로, **unplanned_intervention = 종료 1회(Codex, 재기동 없음)**, 잔류, master02 쪽은 아래 상태. 판정은 쓰지 않는다.

**master02.** SSH 가 거부되면 master02 쪽(arm·nav·stack·web + 웹 녹화 `clip-1.mkv`)은 살아 있을 수 있다. Codex 가 master01 에서 원격으로 죽일 길은 없고 시도하지 않는다. 순서는 이렇다. ① SSH 를 30분 간격으로 세 번 다시 시도한다. ② 되면 master02 에서도 1–9 를 같은 순서로 한다(녹화는 웹 창 `clip-1.mkv`, `--skip viewport --skip window` 구성). ③ 안 되면 #240 착수 댓글에 "master02 미확인, 콘솔에서 사람이 닫아야 한다(재범)" 라고 적고 master01 쪽만 닫는다. master01 stage 를 먼저 내려도 master02 의 웹 녹화·스택은 깨지지 않는다. 다만 master02 의 `/clock` 이 멈춰 그쪽 감시가 오탐을 낼 수 있으니 그 줄은 무시한다고 적어 둔다. ④ master02 가 닫히기 전에는 attempt 16 도, 새 attempt 도 시작하지 않는다(두 PC 가 같은 도메인 131 이라 섞인다).

**이 attempt 의 결말이 어떻게 판정될지** 는 마1검증이 정한다. 참고로 protocol 은 7200 s 를 넘으면 `record_timeout` FAIL, 사람 개입은 `unplanned_intervention` 으로 센다. 10건이 state 2 인 사실과 그 시각을 정확히 남기는 것이 Codex 의 일이다.

## 1. 역할과 금지 (AGENTS.md observer, 그대로)

| 하는 것 | 하지 않는 것 |
| --- | --- |
| 지정 SHA 배포·실행·중지·롤백 | `src/`·`sim/`·`config/`·합격선 수정, hotfix, 의존성 업그레이드 |
| 로그·수치 수집, 관측 정리, #240 보고 | 마스터 클론에서 브랜치 바꾸기, 코드 수정(수정은 클라우드 PR 만) |
| 자기가 띄운 프로세스만 내리기 | `pkill -f`, 부모 PID 타고 올라가기, 소유자 모르는 프로세스 종료, sudo |
| 못 한 검증은 "미실행" 이라고 쓰기 | 통과한 척, "n회 연속" 으로 회차 합치기, 관측과 해석 섞기 |

- 프로세스는 tmux 세션 이름으로만 다룬다. 내릴 때는 `tools/demo_v2.sh down`(`P3_WORLD=hospital` 을 같이 준다. 없이 내리면 `p3v2-nav` 가 남는다). 녹화기는 `kill -INT $(cat <폴더>/*.pid)` 다. INT 라야 파일이 닫힌다.
- Isaac 이 남의 것으로 떠 있으면 멈추고 #240 에 묻는다. 절대 내리지 않는다.
- 발신 표기는 `Codex / master observer / <세션 ID>` 다. 게시 계정 `jaebeom` 은 공유 계정이라 본문에 발신을 밝힌다. 모델 버전은 추측하지 않는다.

## 2. 먼저 읽을 것 (이 순서, 이것만)

1. `AGENTS.md`
2. `docs/process/agent-workflow.md` — "에이전트 간 소통" 의 댓글 틀, "9/17 부터의 세션 운영", "확인 대상과 push 대상"
3. `docs/runbooks/hospital-full.md` — 0절 7(잔류 넷), 2절(한 바퀴·boot_check), 3.2(골든 구성 표), 6절(촬영 테이크)
4. `experiments/protocols/hospital-full-acceptance-v1.json` 의 `purpose` 2)·4)·5)·6) — attempt 순서, 판정선, fingerprint, 원본 보존
5. `docs/reha/README.md` — 판정 언어 다섯 단계, 다섯 장면
6. #240 마지막 댓글 6개(5828600444 부터 5828957109 까지) — 마클1·마클2 보고 원문. **형식과 폴더 구조를 그대로 따른다.**
7. 마스터 로컬: 마지막 attempt 폴더의 `env.sh`·`up.console`·`down.console`·`SUMMARY.txt`·`SHA256SUMS` (7절 경로). 러너 스크립트도 거기서 찾는다.

`docs/reha/night-0925.md` 와 `docs/reha/rounds-240.md` 는 맥락용이다. `inbox/` 는 이 파일 말고는 읽지 않는다.

## 3. 지금 상태 (관측, 9/25 16:56 KST 기준)

### 3.1 골든과 protocol

- 공식 골든은 아직 골든-4 `aca8840` 이다(런카드 3.2 첫 줄). **골든 후보 = main `0b1319b`**(RC-4 `64e5ab7` + campaign 2 스택). 골든-5 승격과 `v0.5.0-rc.1` 태그는 campaign 2 뒤 재범이 한다.
- protocol 은 frozen 이다. **attempt 마다 새로 기동**하고, 16 attempt 한 회전(campaign)이 PASS 단위다. 회전 안의 FAIL 은 분모에서 빼지 않는다(purpose 7·8).
- 판정선(purpose 4): (a) 다섯 장면 ①-⑤ (b) 감속기 G1·G2 (c) `[boot_check] OK`, `--skip` 없음(촬영 구성의 window 만 예외, 다중 PC 의 master02 는 `--skip viewport --skip window` 로 돌렸고 이것이 예외에 드는지는 검증 판단으로 남아 있다) (d) 10건 도구 판정(attempt 6·11) (e) 녹화 `record_qa` OK (f) 약통 QR 줄. rtf 는 기록만이다(목표 0.7, 판정선 아님).

### 3.2 campaign 2 (`0b1319b`) 진행표

| attempt | phase | 장비 | 결과 | 원문 |
| ---: | --- | --- | --- | --- |
| 1·2·3 | A bed_a1 | master01 회차115–117 | PASS | 5828…(9/25 12:09–12:28 KST) |
| 4·5 | A station_b | master01 회차118·119 | PASS | 12:37·12:46 |
| 6 | B 10건 | master02 | PASS(aggregate 1) | 13:40 |
| 7·8 | C Play/Stop | master01 회차120·121 | PASS | 13:03·13:20 |
| 9 | D N=2 | master02 | PASS | 16:26 |
| **10** | D N=2 | master02 | **FAIL reason=infra** — RETURNED 뒤 Isaac 세그폴트(`libusd_usd.so Usd_CrateDataImpl::_GetFieldValue`), DOCKED 없음. 사람 개입은 러너 종료 1회 | 5828600444 |
| 11 | B′ beds D1–D10 | master02 | PASS | 15:22 |
| 12 | E 다중 PC 1건 | master01 stage + master02 나머지, 도메인 131 | 두 쪽 다 DELIVERED·touch 0·녹화 OK. 판정 본문은 마클2 댓글 | 5828951129·5828957109 |
| **13** | E 다중 PC 10건 | 두 대 | **실행됨·미종료·미게시.** 마클1 이 16:5x 뒤 띄웠고, 22:23 재범 확인에 10건 state 2. stage·ffmpeg 5.5 h 이상 떠 있음. master02 미확인(SSH 거부). 닫는 순서는 0.6절 | PR #722 리뷰 5318209224 |
| 14·15 | seed 11·23 | master01 회차122·123 | PASS | 13:30·13:41 |
| **16** | F 새 clone 재현 | master01 | **미실행**(campaign 1 은 회차104 로 했다) | — |

- 사실: attempt 10 이 FAIL 이라 **campaign 2 는 16/16 이 될 수 없다.** 그래도 13·16 은 마저 돌려 회전 16개를 다 기록한다(재범 결정 9/25, 4절). 새 회전(campaign 3)은 재범이 정한다.
- master01 은 campaign 밖 실험 회차도 돌렸다. 회차126 `fbf1ee7`(exp/dummy-visible)·회차127 `a52aa6b`(exp/gov-stop) 10건 PASS. 이것은 작전·비전 요청 회차다. 관측이지 증거가 아니다.
- campaign 1(`64e5ab7`)은 끝났다. 등록은 마1검증이 #718 로 했다.

### 3.3 오늘(9/25) 마클이 한 일 — 시간순(KST, #240 원문)

| 시각 | 누가 | 무엇 |
| --- | --- | --- |
| 09:02–10:17 | 마클1·마클2 | campaign 1(`64e5ab7`) 마무리: 마클1 attempt 5·7·8·14·15·16(회차99–104), 마클2 attempt 6·9·10. 마클2 attempt 11 은 12:08 |
| 12:09–13:41 | 마클1 | campaign 2(`0b1319b`) attempt 1·2·3·4·5·7·8·14·15(회차115–123) 전부 PASS |
| 13:40 | 마클2 | campaign 2 attempt 6(10건) PASS |
| 15:12 | 마클1 | 회차126 `fbf1ee7`(exp/dummy-visible, #720) 10건 PASS — campaign 밖 실험 |
| 15:22 | 마클2 | campaign 2 attempt 11(beds D1–D10) PASS |
| 15:34–16:27 | 마클2 | attempt 10: 15:43 Isaac 세그폴트. 러너가 기다리다 16:27 작전 질의로 발견, 수동 종료. FAIL(infra) |
| 16:26 | 마클2 | attempt 9 PASS 게시 |
| 16:33 | 마클1 | 회차127 `a52aa6b`(exp/gov-stop, #721) 10건 PASS — campaign 밖 실험 |
| 16:36–16:53 | 둘 다 | attempt 12 다중 PC 1건: DOCKED sim 384.8, 16:43 rec.stop, down, 잔류 0 |
| 16:55·16:56 | 둘 다 | attempt 12 게시. **마지막 게시** |
| 17:54 / 18:06 | 마클1 / 마클2 | 세션 마지막 턴. 게시 없음. 한도 `rejected` |

- 두 세션 모두 attempt 12 를 `down` 하고 잔류 0 을 적었다. 그 뒤 새 attempt 를 띄웠는지는 위 0.5절대로 마스터에서 확인한다.
- 오늘 마클이 낸 실험 회차(126·127)는 #720·#721 의 L3 확인이다. campaign 이 아니다. 그 PR 들의 후속 요청이 와도 Codex 는 코드를 고치지 않는다. 회차만 돌린다.

### 3.4 열린 것

- 비전 v1(상판 봉투 카메라 판독)은 두 마스터 모두 0 프레임 판독이다. 기록만 한다. 결정은 9/26 저녁(비전).
- attempt 10 세그폴트 원인은 미확인이다. 재현되면 kit.log 의 `[Fatal] crash` 줄과 core 유무를 적는다. 고치지 않는다.
- master02 감시 스크립트(`infra.txt`)가 down 중에 오탐을 냈고 마클2 가 고쳤다(5828951129). Codex 는 그 스크립트를 그대로 쓰되, `rec.stop` 뒤 줄은 무시한다.

## 4. 다음에 돌릴 것 — 리하를 이어서 (재범 결정 9/25 22:xx "리하 실습 이어서")

0.5절 확인이 끝나면 지시 댓글을 따로 기다리지 않고 아래 순서로 간다. 이것이 재범 결정이다. 작전·재범이 #240 에 다른 지시를 남기면 그것이 우선한다.

1. **잔류 넷 확인**(런카드 0절 7). 0 이 아니면 목록을 #240 에 올리고, 자기가 띄운 것이 아니면 내리지 않는다.
2. **attempt 13 은 이미 실행됐다.** 새로 띄우지 않는다. 0.6절 순서로 닫고 관측을 게시한다. 재실행 여부(같은 회전 안에서는 안 된다. protocol 8 은 재시도를 새 회전으로 센다)는 재범이 정한다.
3. **attempt 16** — F 새 clone 재현. master01. **master02 가 닫힌 것을 확인한 뒤에만** 시작한다(0.6절 ④). 런카드 0절 순서를 새 디렉터리에서. 단계마다 시작 시각·명령·끝난 값. 트리 SHA `0b1319b` 확인.
4. 2·3 이 끝나면 campaign 2 는 attempt 16개가 모두 기록된다(10 은 FAIL infra). **회전 PASS 는 아니다.** 그 사실을 그대로 적는다. 새 회전(campaign 3) 착수는 재범이 정한다. 그 전에는 시작하지 않는다.
5. 9/26 촬영 테이크(런카드 6절)는 작전 카드로 한다. 카드가 없으면 돌리지 않는다. 대신 두 마스터의 디스크 여유(녹화 폴더 20 GB 이상)와 잔류 0 을 아침에 한 번 확인해 #240 에 적어 둔다.
6. 회차 사이에는 반드시 `down` 하고 잔류 0 을 본다. 켜 둔 채 자리를 비우지 않는다.

## 5. 마스터별 사이트 값과 폴더 (9/25 회차135 `deployment.json` 원문에서)

| 항목 | master01 (`IsaacSim14`) | master02 |
| --- | --- | --- |
| 저장소 워크트리 | `/home/rokey/Dev/cobot3_ws/p3-289a384` (`P3_REPO`). SHA 별 폴더 규칙(schedule.md 릴리즈 규칙)이다. 지금 트리가 `0b1319b` 인지 `git -C <P3_REPO> rev-parse HEAD` 로 먼저 본다 | 원문에 없음. 마지막 폴더의 `env.sh` 에서 읽는다 |
| `P3_AMR_COMBINED` | `/home/rokey/hospital_custome/hopital_custome/Collected_hopital_custome/omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/Robots/Clearpath/RidgebackUr/ridgeback_ur5.usd` (sha256 앞 `908061d3`) | 같은 사본(런카드 0절 4) |
| `P3_M0609` | `/home/rokey/cobot3_ws/isaacpjt/M0609` | `env.sh` |
| `P3_HOSPITAL_SCENE`·`P3_WORKCELL_LAYOUT` | attempt 폴더 안 `workcell/base.usda`·`workcell/workcell.json`(1절 준비기 출력). base.usda sha256 `4c851fb2…` | 같은 방식 |
| `P3_DISPENSER_FILE` | `$P3_REPO/src/rokey_p3_orchestrator/config/dispenser.hospital-v0.yaml` | 같음 |
| `P3_DOMAIN` | 131(다중 PC). 단일 PC 도메인은 마지막 단일 회차 `env.sh` 를 본다 | 131 |
| `P3_SCREEN_SIZE` | `"1920 1080"`, 촬영 구성 `P3_ISAAC_WINDOW=full P3_RENDER_MAX=1920x1080` | `"2048 1152"`(패널 기본) |
| `P3_LOAD_BASELINE` | 8.4 | 13.2 |
| 고정값 | `P3_WORLD=hospital P3_SIM_SENSORS=1 P3_CONTAINER_QR=1 P3_DECK_VISION=1 P3_V2_SEED=7 P3_AMR_COUNT=1 P3_DISPENSE_TIMEOUT_S=30`(기본) | 같음 |
| attempt 폴더 | `~/markle_tmp/m1-camp2-a<N>-…-0b1319b-<회차>/` (`logs/`, `workcell/`, `qr/`, `screen.mp4`, SHA256SUMS, SUMMARY.txt) | `~/markle_tmp/m2-c2-a<N>-…-0b1319b/` (`env.sh`, `up.console`, `down.console`, `preclean.log`, `boot_check.log`, `clip-1.mkv`, `gpu.csv`, `sys.csv`, `top.txt`, `events.log`, `orders_status.txt`, `event_logger/`, `infra.txt`, `rec.stop`, `record_qa.log`, SHA256SUMS, SUMMARY.txt, `done`) |
| 러너 | `m1-run.sh`(녹화 `ffmpeg -f x11grab -framerate 30 -video_size 1920x1080`) — 위치는 `up.console` 첫 줄에서 찾는다 | `env.sh` + 러너(7200 s 상한 규칙 반영됨) — `up.console` 에서 찾는다 |
| 원문 게시 | `gh` 로 #240 댓글. `<details>` 안에 SHA256SUMS·`ls -l`·versions·deployment.json | 같음 |

- 원문 `deployment.json` 은 `P3_STAGE_ARGS='--traffic-dummies 0'` 이었다(촬영 구성). 골든 구성은 `P3_STAGE_ARGS` 를 비운다. **어느 구성인지 attempt 마다 지시대로 하고 fingerprint 에 적는다.**
- 러너와 감시 스크립트 내용은 이 문서가 못 봤다. **고치지 않고 그대로 쓴다.** 바꿔야 하면 #240 에 이유를 적고 클라우드 PR 로 넘긴다.

## 6. 회차 절차 (요약. 명령 원문은 런카드)

1. **잔류 넷**(0절 7): 관제 창 `pgrep -fc -- '--new-instance --profile .*-browser-profile'` = 0, 녹화기 `pgrep -af 'gst-launch-1.0\|rec_guard\|ffmpeg'` 없음, `tmux ls` 에 `p3v2-*` 없음, `cat /proc/loadavg` 첫 값 ≤ 기준선 2배. 하나라도 어긋나면 띄우지 않고 목록을 올린다.
2. attempt 폴더를 새로 만든다. 지난 폴더의 `env.sh` 를 복사해 attempt 이름만 바꾼다. 값은 바꾸지 않는다.
3. **up 전에 녹화를 켠다**(6절 2·4). 뷰포트(master01)·웹 창(master02) 각 30 fps. 60 s 마다 파일이 느는지 본다.
4. `tools/demo_v2.sh up`. `P3_STAGE_TIMEOUT_S=900` 이라 기동이 길다. 끝 줄의 stage 로그 경로를 적는다.
5. 창 배치 `python3 tools/demo_window_layout.py --screen <W> <H>` 가 0 으로 끝난 뒤 `boot_check`(스택과 같은 ROS 환경: `source /opt/ros/jazzy/setup.bash && source $P3_REPO/install/setup.bash && export ROS_DOMAIN_ID=<도메인>`, whitelist 파일 있으면 `FASTRTPS_DEFAULT_PROFILES_FILE`, 두 PC 면 `ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET`). **5 면 주문을 넣지 않는다.** 내리고 원인부터 적는다.
6. 주문: 1건은 웹 창(또는 지난 폴더의 `req.log` 명령), 10건은 `python3 tools/hospital_orders.py --web http://127.0.0.1:8000 --out <폴더>/orders`(attempt 11 은 `--profile default --batch ""`). exit 0 이 도구 판정 PASS 다.
7. `DOCKED` 뒤 10 s 에 녹화를 INT 로 닫는다. `python3 tools/record_qa.py --record <파일> --wall-s <벽시계>` 를 파일마다 돌리고 `SUMMARY.txt` 에 붙인다.
8. `P3_WORLD=hospital tools/demo_v2.sh down`. 잔류 넷을 다시 본다. **잔류 0** 을 보고에 적는다.
9. `sha256sum` 전체 64자로 `SHA256SUMS` 를 만든다. 원본(로그·mkv·csv·event_logger)은 결손이어도 지우지 않는다.
10. 집계: `python3 tools/aggregate_runs.py --json`(hospital_full_metrics 가 attempt 폴더를 읽는다). 마클 댓글의 "aggregate" 줄이 이것이다. 안 돌아가면 "aggregate 미실행" 이라 쓴다.
11. #240 에 보고(9절). 7200 s(monotonic)를 넘으면 `record_timeout` FAIL 이다. 사람 개입은 횟수와 무엇을 했는지 적는다.

## 7. 보고 형식 (마클 댓글과 같게)

제목 한 줄 + 발신 줄 + 번호 5줄 + `<details>` 다. 원문 5828957109 를 본 뒤 쓴다.

```text
[Codex master0N observer] campaign <r> attempt <N>(phase <X>, <주문>) — main 0b1319b05316 porcelain 0, <구성 요약>, 기동 HH:MM — <PASS|FAIL reason=…> 한 줄
발신: Codex / master observer / <세션 ID> · 수신: 작전·마1검증 · 기준: tree <40자> porcelain 0, protocol hospital-full-acceptance-v1 · 상태: 관측(증거 아님)

1. 주문: <ORDER_DONE sim s · DOCKED sim s · /orders/status · 10건이면 delivered n/10 · exit>
2. 장면: ① … ② … ③ … ④ … ⑤ … (판정선 줄을 grep 한 결과 그대로. 못 본 장면은 "보고되지 않았다")
3. touch: AMR 본체 0줄 · ArmRiser 0줄 · 보행자·더미 · encounter n회
4. 감속기: G1 <여유 잰 값·넓다 줄 수> · G2 <100% 줄 수> · 모름 <n> / boot_check <OK|FAIL, skip 목록> / 약통 QR <n/n>
5. stop reason=<…> wall_s=<…> sim_s=<…> rtf=<…> / record_qa: <줄 그대로> / 잔류 0 / 사람 개입 <횟수·내용>

<details><summary>① SHA256SUMS · ls -l</summary> … </details>
<details><summary>versions·deployment.json</summary> … </details>
```

- "PASS" 는 판정선 (a)–(f) 를 다 본 뒤에만 쓴다. 하나라도 못 봤으면 "관측" 이다.
- 관측과 해석을 나눈다. 해석은 "해석:" 으로 시작한다.
- 다중 PC 는 두 마스터가 각각 올린다. 판정 본문은 master02 쪽이 쓰고 master01 은 stage 쪽 관측만 쓴다(회차135 방식).

## 8. 알려진 함정 (마클이 겪은 것)

- `demo_v2.sh down` 에 `P3_WORLD=hospital` 이 없으면 `p3v2-nav` 가 남는다.
- `boot_check` 는 스택과 다른 ROS 환경에서 돌리면 `/clock` 이 안 보여 걸린다.
- 웹 창이 늦게 뜨면 창 배치가 3 으로 끝난다. 창 배치 0 뒤에 `boot_check` 다.
- `stage.log` 는 stderr·stdout 이 섞여 줄 순서가 시각 순서와 다르다. 자를 때는 선두 타임스탬프로 자른다.
- 두 PC 모드에서 stage 없는 쪽은 `/clock` 발행자가 정확히 1 이고 시각이 흐를 때만 up 한다. odom 은 master02 가 낸다(stage 전용 감시가 이걸 "시계 멈춤" 으로 오탐했다).
- 감시 스크립트는 `rec.stop` 뒤에 멈춘다. 그 뒤 줄은 오탐이다.
- attempt 10 세그폴트: 러너가 7200 s 까지 기다렸다. 스테이지 프로세스가 죽었는지 `tmux ls` 와 `pgrep` 으로 30 분마다 본다. 죽었으면 바로 `rec.stop → down → record_qa` 순으로 닫고 FAIL(infra) 로 올린다. 재기동은 새 attempt 다.
- 계획 캐시(`~/.cache/rokey_p3/plan_cache/`)는 지우지 않는다. 첫 기동만 길다.
- `P3_BROWSER` 가 비면 웹 창이 안 떠 boot_check 가 걸린다.
- 자산 ZIP release 는 비공개다. `gh release download assets/hospital-20260918` 이다(attempt 16 만 해당).

## 9. 댓글 틀 (agent-workflow)

```text
[검토 요청 / 인계 / 검증 결과] <한 줄 요약>
발신: Codex / master observer / <세션 ID>
수신: <담당자 또는 역할>
기준: <커밋 SHA>, <관련 이슈·PR 링크>
상태: <공유 / 응답 필요 / 작업 중 / 검증 대기 / 완료>

관측: <재현 조건과 직접 확인한 사실>
해석·제안: <원인 가설과 제안>
검증: <환경·명령·결과·미실행 항목>
요청: <상대가 할 일과 완료 조건. 공유만 하면 없음>
작업 범위: <맡은 범위, 중복 여부, 선행 답변이 필요한 부분>
```

착수 때 #240 에 `[인계] Codex master0N observer 착수` 를 한 번 올린다(기준 SHA·잔류 넷 결과 포함). 게시가 수신·승인은 아니다.

## 10. 반환

- 9/26 23:00 KST 뒤 마클1·마클2 가 깨어나면 Codex 는 마지막 attempt 폴더·SHA256SUMS·미완 항목·오탐 메모를 `[인계]` 댓글 하나로 #240 에 남기고 멈춘다. 그 시각 전에 재범이 멈추라고 하면 같은 댓글을 남긴다.
- 그 전이라도 회차 사이에는 프로세스를 전부 내려 둔다(잔류 0). 켜 둔 채 자리를 비우지 않는다.

## 11. 클라우드가 받는 일 (Codex 가 안 해도 되는 것)

- 리하 파일(`docs/reha/`)·evidence 골격·PR 댓글 대응·문서는 클라우드 세션(아키)이 한다. Codex 는 #240 원문만 올린다.
- 마1검증 등록(evidence PR)은 Claude 마1검증 세션이 한다. Codex 는 판정을 "계약 합격" 으로 올리지 않는다.

## 12. 이 문서의 한계

- 러너·감시 스크립트의 실제 내용은 못 봤다. 동작은 재범 확인(9/25 22:23, master01)과 마클2 원문(master02)에서 옮겼다. 마스터에서 먼저 읽고, 이 문서와 다르면 **마스터 파일이 맞다.** 그 차이를 #240 착수 댓글에 적는다.
- master02 의 현재 상태(attempt 13 반쪽이 떠 있는지)는 SSH 거부로 아무도 모른다.
- master02 의 `P3_REPO`·단일 PC 도메인·`P3_M0609` 경로는 원문에 없어 비워 뒀다.
- attempt 13·16 착수 여부와 촬영 카드는 이 문서가 정하지 않는다. 작전·재범 댓글이 정한다.
- 17:54·18:06 KST 의 마지막 두 턴이 무엇이었는지는 세션 기록만으로는 알 수 없다. 0.5절의 마스터 확인이 그 답이다.
- 미실행: 이 문서로 회차를 돌려 본 적이 없다.
