# 실습13 — master01, 시연 경로 보강(거부 세 가지, 대본 5바퀴)

| 항목 | 값 |
| --- | --- |
| 번호 | 실습13(작전 계획표) |
| 날짜·시각 | 2026-09-20 08:54:52 기동, 09:02:56 orchestrator 크래시, 09:13 무렵 내림(KST) |
| 장소 | `master01`(IsaacSim14), 도메인 117(9/20 슬롯 배정: `master01` 117·`master02` 118), **headless** |
| 돌린 사람 | 맥마클1(기동·중지·집계), 기록(마1보조)-0920(읽기 전용 관측, 둘째 기록) |
| 출처 | 두 세션의 보고(기록 세션이 직접 받음) |
| 기록 세션 | `master01` 을 직접 보지 않았다 |

## 목적

시연 경로를 보강한다. 확정 대본 1회에 더해 거부 세 가지(보충 중 묶음, 리셋 직후 barrier, 쓴 주문)를 일부러 만들고, 대본을 5바퀴 돌리며 자원을 1분 간격으로 적는다.

**결과: 3바퀴째에 orchestrator 가 크래시로 죽어(exit 1) 5바퀴를 마치지 못했다(P28).**

## 구성

| 부분 | 값 |
| --- | --- |
| 관측 첫 줄 | 트리 `2c68b73cd0f1`, 커밋 안 한 변경 0. 커밋 2026-09-20 03:07:01, `install/setup.bash` 03:10:36. 기동 stage 08:54:52·arm 08:55:01. 계획 캐시 새로 풂(16/16, 59.7 s, 08:56:01). 이후 트립은 `(캐시, 고르기까지 0.00 s)` |
| 모드 | headless(`"headless":true`, `--screen-size 2048 1152 --window-half left`) |
| 인자 | `--preset demo-ros-refill-v2`, scene v2, `v2_seed:=7`, `v2_guarded_module_path:=false`, `ROS_DOMAIN_ID=117`. `"ur5":false` 는 **의도된 구성**이다(시연 경로는 UR5 가 스텁, P27 확인은 [실습12](practice-12.md)) |
| 웹 백엔드 | 코드·정적 파일·설정은 `2c68b73`, 파이썬 인터프리터와 venv 패키지만 `release/20260920-419b20b` 것을 썼다 |
| 대본 | 맥마클1 `lap.sh`(요청 ID `p13-e<N>-single` 등) |

## 관측

### 트립과 거부

- 웹 `POST /api/requests`: 200 OK 5회, **409 Conflict 10회**. `POST /api/reset`: 202 Accepted 3회.
- 스택의 `Deliver goal 거부`(WARN): `진행 중 트립이 있다(상태 DISPATCHING/WAIT_BELT, 트립 p13-c-5)` 3회, `ord-0001 는 이미 쓴 주문이다` 1회.
- 거부마다 `order_generator` 가 ERROR 로 `Deliver goal 이 거부됐다. 다음 요청으로 넘어간다.` 를 찍는다. **대본대로 난 거부의 알림이고 고장이 아니다.**

### 보충과 이벤트

epoch 5(`20260920T000116Z-master01-d8e9ce3c`), sim s:

| 이름 | stamp | 주문·detail |
| --- | --- | --- |
| `DISPENSER_PAUSED`·`REFILL_REQUESTED` | 380.083 | `ord-0002` |
| `DISPENSER_PAUSED`·`REFILL_REQUESTED` | 393.617 | `ord-0001` |
| `REFILL_DONE` | 402.650 | drug-ibu, module, `upper_left/r0c0`, `clearance` 0.02 |
| `DISPENSER_RESUMED` | 406.450 | |
| `REFILL_DONE` | 425.167 | drug-amox, cylinder, `floor_left/r1c1`, `clearance` 0.0108 |
| `DISPENSER_RESUMED` | 428.050 | |

- `REFILL_REQUESTED` → `REFILL_DONE` 22.567·31.550 s, `REFILL_DONE` → `DISPENSER_RESUMED` 3.800·2.883 s.
- epoch 6(마지막)은 `DISPENSER_PAUSED`·`REFILL_REQUESTED` 만 있고 `REFILL_DONE`·`DISPENSER_RESUMED` 가 없다. **조제기는 PAUSED 인 채로 끝났다.**

### 보충 실패(sim 465.217) — 크래시의 방아쇠

- 스테이지: `refill_ros grasp miss distance=0.0875 limit=0.08 tcp=[-1.1500, 0.8700, 1.2400] nearest=upper_left/r0c0 canister=[-1.1339, 0.9559, 1.2439]`. `attached` 줄은 없다. 부착이 거부됐다.
- 약통 홈은 `[-1.1500, 0.9100, 1.2400]` 이다. 실패 때 약통은 홈에서 0.0487 m 떨어져 있었다.
- 약통이 선반 널에 얹힌 접촉점 `at=` 는 401.217-463.217 sim s 의 표본 31개에서 `[-1.180, 0.960, 1.170]` 로 소수점 세 자리까지 같았다. 465.217(=`grasp miss` 틱)에 `[-1.170, 1.005, 1.170]` 로 처음 바뀌었다. 리셋(epoch 6, sim 453.2-454.0 추정) 앞뒤 표본도 같은 값이다.
- 같은 틱에 약통이 널을 누르는 힘만 달라졌다: 표본 31개 내내 impulse 0.0163-0.0164 였다가 465.217 에 0.0121 이다.
- 팔↔약통 접촉은 464.700-465.117 에만 있다. 401-463 구간에는 한 줄도 없다.
- 직전 465.117 에 `right_inner_finger` 가 `sep=0.0086` 까지 붙었다. 성공한 387 회차의 같은 손가락은 `sep=0.0987` 이었다. 다른 부위(0.0998-0.1044)는 성공 회차 범위와 같다.
- 이번 접근의 팔↔약통 접촉 7줄은 **전부 `near`, `impulse=0.0000`** 이다. "밀었다" 를 힘으로 보이지는 못했다.
- 뒤 추출(기록(마1보조), 9/20): 약통은 sim 0-463.217 의 표본 226개에서 좌표가 같았고 465.217 에 옮겨진 뒤 끝까지 그 자리다. 같은 틱의 널 impulse 0.0121 은 표본 492개 가운데 유일하게 다른 값이다. 실패 접근에서 `right_inner_finger` 만 y 로 6.7 cm 더 깊이 들어갔고 나머지 여섯 부위는 성공 회차와 같다. 실패 뒤 재시도는 없다(orchestrator 가 죽었다).
- **외부 `/clock` 혼입은 배제됐다**(같은 추출). 9/20 09:28 에 두 마스터가 도메인 117 을 함께 써서 `master01` 의 기동 전 확인이 `master02` 의 `/clock` 을 본 일이 있었지만, 이 실습 구간의 교란 원인은 아니다.
- 이웃 약통은 아니다. 412.617-422.267 에 `floor_left/r1c1` 을 쥐고 있었지만 r0c0 의 접촉 쌍에 그 칸이 없다. 접촉한 이웃은 `upper_left/r1c0` 뿐이고 33줄 모두 `near`·impulse 0 이다.
- 같은 칸을 앞서 성공했을 때(`draw=8`)와 실패했을 때(`draw=10`)의 팔 계획 줄은 한 글자도 다르지 않다.
- 성공 grasp 의 판정 거리는 0.0400 7회, 0.0401 1회, 0.0373 1회다.
- 팔: 계획 15단계, 여유 0.020 m 로 다른 `upper_*` 회차와 같다(성공 회차와 같은 줄). 단계 시간은 `plan 0.00, rail_to_shelf_z 1.67, rail_to_shelf_xy 2.05, shelf_front 2.32, grasp_pose 1.07, grasp 9.60`(합 16.70). **`grasp` 만 평소 0.50 에서 9.60 으로 튀었다.** 그 뒤 WARN `Refill drug-ibu: 실패. grasp: holding 이 2.0 s 안에 true 가 되지 않았다`. arm 로그의 `실패` 는 이 한 줄뿐이다.

기록 세션이 코드에서 확인한 것(`2c68b73`·`origin/main` 동일):

- `limit=0.08` 은 스테이지 인자 `--hold-distance` 기본값이다(`pharmacy_stage.py` 275행). 그리퍼를 닫은 틱의 TCP-약통 거리로 부착을 판정한다(1251-1260행).
- 리셋의 `restore_canisters` 와 respawn 은 둘 다 약통을 `canister_home` 으로 순간이동시키고 선속도·각속도를 0 으로 만든다(1037-1042행, 1199-1208행). 위 시계열과 합치면 **둘 다 이번 이탈의 원인이 아니다.**
- 단계 시간 줄은 sim s 다. `hold_timeout_s` 기본값이 2.0 이고, `grasp` 단계에는 그리퍼 닫기·`grasp_settle` 대기·holding 대기가 함께 들어간다. "2.0 s 시한" 과 "단계 9.60" 은 모순이 아니다.

### orchestrator 크래시(09:02:56)

```text
[WARN] [m0609_arm]: Refill drug-ibu: 실패. grasp: holding 이 2.0 s 안에 true 가 되지 않았다
[INFO] [orchestrator]: p13-e3-single: 노드 종료(shutdown). 트립을 끝내지 않고 Deliver goal 을 abort 한다.
ValueError: Logger severity cannot be changed between calls.
[ERROR] [orchestrator-1]: process has died [pid 385954, exit code 1, …]
```

- Traceback: `orchestrator_node.py:808 main → executor.spin()` → `:725 _on_result` → `:773 _feed` → `:540 _run` → `rclpy/impl/rcutils_logger.py:313`.
- **죽은 것은 orchestrator(pid 385954) 하나뿐이다.** `event_logger`·스텁들·`isaac_adapter`·`order_generator`·stage·arm·web 은 살아 있다가 09:11 `down` 때 SIGINT 로 `process has finished cleanly` 로 끝났다. 관측 세션이 처음 "스택이 반만 죽었다" 고 보고했다가 정정했다(자기 `pgrep … | head -12` 가 목록을 잘랐다). 자원 기록도 이것과 맞는다: 팔을 뺀 `rokey_p3_*` RSS 합이 579 MB → 503 MB 로 76 MB(= orchestrator 한 몫)만 줄었다.
- 그래서 상태는 "orchestrator 가 없어 트립·보충이 더 진행되지 않고, 나머지 노드와 웹은 살아 있는" 것이다. 웹은 계속 200 을 준다. 마지막 run 은 조제기가 PAUSED 인 채로 끝났다.
- 기록 세션 확인: `orchestrator_node.py` 540행이 `{'info': log.info, 'error': log.error}.get(command.level, log.warning)(command.text)` 다. `origin/main` 도 같다. rclpy 의 `rcutils_logger` 는 호출 지점마다 severity 를 캐시하므로, 같은 줄에서 수준이 바뀌면 `ValueError` 가 난다. 이 형태는 `7e6f85b`(2026-09-17)에서 들어왔다.

### run

| run | epoch | 주문 | events | 비고 |
| --- | --- | --- | --- | --- |
| `20260919T235603Z-master01-09edfa52` | 1 | 4 | 51 | |
| `20260919T235724Z-master01-37c2034d` | 2 | 4 | 53 | |
| `20260919T235850Z-master01-570d6f8c` | 3 | 1 | 18 | 리셋 직후 409 구간과 시각이 맞는다 |
| `20260919T235946Z-master01-01ae8e47` | 4 | 4 | 53 | |
| `20260920T000116Z-master01-d8e9ce3c` | 5 | 4 | 53 | |
| `20260920T000235Z-master01-6f161c92` | 6 | 2 | 22 | 크래시 뒤에도 `event_logger` 가 닫았다 |

- 모든 run 이 파일 5개이고 `stale`·`late`·`pre_reset` 은 0 이다. `$HOME/.ros/rokey_p3/runs` 는 16개(기동 전 10 + 이번 6)다.
- `aggregate_runs.py` 결과는 맥마클1 몫이다(보고 대기).

### 접촉·이상·자원

- 접촉 누계(08:59): `found near` 1293, `found touch` 22, `persist near` 5523, `persist touch` 2249. `touch` 의 대부분은 약통이 선반 널에 얹힌 것이다(관측 세션 해석). 팔 쪽 `touch` 는 잡는 순간이다(`right_inner_finger ↔ Shelf/floor_left_r1c0 impulse=1.2069`).
- 이상: Isaac `[Error]` 0, `[Warning]` 119(대부분 확장 deprecation), `app_stopped` 0, `rail_overlap` 보고 0. orchestrator INFO 12·WARN 5·ERROR 0. `order_generator` ERROR 4(거부 알림). launch ERROR 1(`process has died`, 진짜 고장). arm WARN 1(보충 실패).
- 종료 줄: `stop reason=sigint updates=59809 wall_s=999.224 loop_hz=59.86 sim_s=996.817 rtf=0.998 dispensed=2 render_products=0 ur5=off`. `down` 의 exit 코드는 맥마클1 보고 대기.
- 자원(1분 간격): kit RSS 4857-4858 MB, arm 79 MB, stack 579 MB, web 100 MB, GPU 2335-2339 MiB(util 24-30%), RAM 12Gi. 맥마클1 기록과 맞는다(같은 pid, 8분간 RSS 약 2.8 MB 증가). **자원 때문에 죽은 것이 아니다.**
- 08:56-08:58 의 load1(3.75-8.31)은 관측 세션 샘플러 3개가 겹쳐 돈 구간이라 높게 찍혔을 수 있다. 잘못 계산된 행 4개는 관측 세션이 따로 보관했다.
- `respawn`·`reset` 줄에는 `sim_time` 이 없다. 앞뒤 줄로 추정한 값이다: r0c0 respawn 약 401.2(`respawn_delay_s` 2.0 과 맞고 널 접촉이 401.217 에 새로 생겼다), epoch 6 리셋 약 453.2-454.0. **추정값이다.**
- `refill_ros inventory` 줄에도 `sim_time` 이 없다. 줄 안의 `last_release` 에만 있다.
- `scene base_usd=-` 와 `room scene=v2 source=임시` 는 [실습11](practice-11.md) P26 (a) 재현이다.
- `orchestrator` 보충 줄의 `arm lot_id=-` 는 정상이다. 팔은 로트를 지어내지 않고(`m0609_arm_node.py` 머리 주석) 재고는 orchestrator 선반 값으로 채운다(`refill_planner.py`).
- 스테이지 `seed` 0 과 팔 `v2_seed` 7 은 서로 다른 손잡이다(봉투 생성 seed / v2 칸 뽑기 seed).

캡처·녹화: 없다. **왜 없는가**: headless 로 돌려 화면이 없고(`"headless":true`, 종료 줄 `render_products=0`), 둘째 기록을 맡은 관측 세션은 읽기 전용이라 뷰포트를 띄우지 않는다. 대신 남은 증거는 stage·arm·stack·web·kit 로그 5개, run 디렉토리 6개(각 파일 5개), 1분 간격 자원 표다(해시 목록은 맥마클1 이 작전에 보냈다).

## 문제

| P | 내용 | 출처 | 담당 | PR |
| --- | --- | --- | --- | --- |
| P28 | 보충이 실패하면 orchestrator 가 `ValueError: Logger severity cannot be changed between calls.` 로 죽는다(exit 1). 같은 줄(`orchestrator_node.py:540`)에서 로그 수준이 바뀌기 때문이다. 죽어도 웹은 200 을 주고 화면은 정상으로 보인다 | 기록(마1보조) 실습13, 기록 세션 코드 확인 | 팔·정비(작전 배정 대기) | 아직 없음 |
| P30 | 잡는 순간 약통이 홈에서 0.0487 m 밀려 부착이 거부됐다(`grasp miss`, 0.0875 > 0.08). 지워진 후보: 리셋·respawn, 서서히 흐름, 이웃 약통, 팔 계획 차이. 남는 후보는 이번 접근에서 그리퍼가 건드린 것이다(직전 틱 `right_inner_finger` `sep=0.0086`, 성공 회차 0.0987). 다만 그 구간 접촉 줄의 impulse 가 모두 0 이라 확정하지 못했다 | 기록(마1보조) 실습13 | 시뮬·팔 | 아직 없음 |

## 다음 실습에서 확인할 것

- P28 수정 뒤 같은 대본 5바퀴(9/21 전에).
- P30 운영 대응(재범 결정 34, 9/20): 코드 수정은 시연 뒤다. 시연은 운영으로 막는다 — 본 시연 직전에 팔 노드·스테이지를 다시 띄우고, 샘플러·폴링을 끄고, 보충이 두 번 잇따라 실패하면 리셋한다. `--hold-distance` 는 완화하지 않는다. 지금은 진단용 로그 인자만 더한다.
- P30: 잡는 순간의 약통 이동을 다시 볼 것. `contact persist` 는 2초 간격 표본이라 밀린 순간의 힘을 놓쳤을 수 있다(관측 세션 해석). 그 구간만 `found` 줄이나 더 촘촘한 기록으로 본다.
- `down` exit 코드와 `aggregate_runs.py` 결과(맥마클1 보고 대기).
