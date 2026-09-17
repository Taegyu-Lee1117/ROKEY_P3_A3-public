# master02 스텁 없는 조제실 한 바퀴

- 대상: `master02` 에서 Isaac 조제실 스테이지(`sim/standalone/pharmacy_stage.py` ros 모드), `isaac_adapter`, 오케스트레이터, `status_monitor` 를 띄워 조제실 구간(A)을 stub_sim 없이 돈다. 팔 픽과 주행은 스텁이다.
- 상태: **초안.**
  - 두 코드 모두 머지 전이다: 스테이지는 PR #100(`feat/sim-pharmacy-stage`), 어댑터는 PR #108(`feat/bringup-isaac-adapter`).
  - 명령은 마클2 가 9/17 저녁에 친 형태를 작전 세션이 전달한 것이다. 받지 못한 부분은 "마클2 전달 대기" 로 비워 둔다.
- 출처:
  - #108 PR 본문의 master02 절(정비 세션)
  - 9/17 저녁 관측([일정](../planning/schedule.md)의 "9/17 저녁 현재", 마클2)
- 공통 절차는 [M0609 보충 장면 runbook](master02-m0609-refill-stage.md)을 따른다. 기동 전 확인과 내리기는 거기 것을 쓰고 여기서 반복하지 않는다.

## 9/17 관측 요약

마클2 관측, 작전 전달, 기록 세션 미확인. 도메인 117 개발 확인이고 protocol 밖이라 evidence 가 아니다.

| 항목 | 값 |
| --- | --- |
| 코드 | sim `ed91f0b`(실행 때 #100 브랜치 HEAD), ROS `9eaf573`(#108) |
| 작성자 | `/clock` 은 Isaac 하나. `/pharmacy/dispense`·`/sim/reset` 서버는 `isaac_adapter` 하나. stub_sim 은 서버 없음 |
| 결과 | epoch 1-13. 리셋 11회. 집계 `lap_success` 10/11(실패 1 은 아래 주의 1 의 개입). 닫힌 run 12개 모두 파일 다섯 개 |
| 수치(sim s) | `REQUEST_ACCEPTED`→`DOCKED` 8.92-9.82, `DISPENSED`→`POUCH_AT_END` 5.83-6.20. RTF 0.98 |

## 규칙

| 규칙 | 내용 |
| --- | --- |
| 도메인 | `117`(개발 확인용). [보충 장면 runbook 규칙](master02-m0609-refill-stage.md#규칙)과 같다 |
| 기동 전 확인 | 다른 Isaac 이 떠 있으면 띄우지 않는다. 명령과 출력은 [보충 장면 runbook 1](master02-m0609-refill-stage.md#1-기동-전-확인-isaac-을-띄우기-직전마다) |
| 주문 풀 | 같은 `order_pool.yaml` 을 Isaac `--order-pool` 과 launch `order_pool_file` 에 같이 준다(#108 본문) |
| 작성자 하나 | Isaac ros 모드가 `/clock` 과 `/m0609/*` 도 내므로 launch 에 `publish_clock:=false emulate_m0609:=false` 를 같이 준다. 안 주면 작성자가 둘이다(#108 본문) |
| 내리기 | tmux 세션 이름으로 `C-c`(SIGINT)만. 순서와 확인은 [보충 장면 runbook 4](master02-m0609-refill-stage.md#4-내리기)와 같이 ROS 쪽을 먼저, Isaac 을 나중에 |

## 변수

| 변수 | 뜻 | 값 |
| --- | --- | --- |
| `W` | #100 스테이지 커밋의 worktree | 마클2 전달 대기 |
| `I` | #108 커밋으로 빌드한 install | 마클2 전달 대기 |
| `POOL` | 주문 풀 파일. 9/17 은 `$W/src/rokey_p3_orchestrator/config/order_pool.yaml` | 위와 같음 |

## tmux 세션과 순서

| 순서 | 세션 | 무엇 | 볼 것 |
| --- | --- | --- | --- |
| 1 | `m2-stage` | Isaac 조제실 스테이지 ros 모드 | 스테이지 준비 줄: 마클2 전달 대기. `ros2 topic info /clock -v` 가 Publisher count 1 |
| 2 | `m2-stack` | `stub_loop.launch.py` + `isaac_adapter` | `isaac_adapter up` 줄과 stub_sim 의 "맡지 않는다" 줄(#108 본문) |
| 3 | `m2-monitor` | `status_monitor` | 명령은 [보충 장면 runbook 2.4](master02-m0609-refill-stage.md#24-m2-monitor) 와 같은 형태 |
| 4 | `m2-loop` | 리셋 반복 스크립트(저장소 밖) | 명령 마클2 전달 대기 |

### `m2-stage`

Isaac 셸 환경의 정본은 Simu README 의 `P3_ISAAC_ENV` 배열 방식이다. 9/17 에 풀어 쓴 `env -i …` 형태는 [보충 장면 runbook 2.1](master02-m0609-refill-stage.md#21-m2-stage)에 있다.

**정본: `--preset demo-ros`.**
- 출처: #100 브랜치 `9d0a441` 의 `sim/README.md` 0.7단계 "시연 때 띄우는 명령 (`--preset`)" 절이다. #100 머지 전이라 링크 대신 경로만 적는다.
- 그 절이 기준이다. 아래는 옮긴 것이다(홈 줄임은 `$HOME` 으로 바꿈). Isaac 에서는 아직 실행하지 않았다(커밋 본문 "Isaac 미실행(인자 처리만)").

```bash
"${P3_ISAAC_ENV[@]}" $HOME/isaacsim/python.sh sim/standalone/pharmacy_stage.py --preset demo-ros \
  --order-pool "$P3_REPO/src/rokey_p3_orchestrator/config/order_pool.yaml" "${P3_ASSETS[@]}" \
  2>&1 | tee -i /tmp/p3-demo-ros.log
grep -m1 'preset=' /tmp/p3-demo-ros.log
```

- `demo-ros` 가 바꾸는 기본값: `--mode ros --ros-refill-selfdemo --ros-pick-stand-in-s 5 --refill-loop 0`, `--rail-drive 1e5 1e4 5e4`. 명령줄에 적은 인자가 preset 보다 이긴다.
- 첫 로그 줄 `[pharmacy_stage] preset=demo-ros resolved_args={…}` 로 띄운 값을 확인한다.
- 자산 경로·주문 풀·도메인은 preset 에 없다. `P3_ASSETS`·`P3_REPO` 와 도메인 117 은 현장 값으로 준다.

**9/17 실제로 친 형태**(작전 전달, preset 이전):

```bash
$HOME/isaacsim/python.sh sim/standalone/pharmacy_stage.py --mode ros --ros-refill-selfdemo --ros-pick-stand-in-s 3 --order-pool $POOL <자산 인자>
```

- 9/17 은 `--ros-pick-stand-in-s 3` 이었다. preset 은 5 다.
- `<자산 인자>` 와 tmux `send-keys` 로 감싼 전체 줄은 마클2 전달 대기다.
- `--ros-refill-selfdemo` 의 보충은 오케스트레이터와 무관한 화면용이다. 9/17 에는 리셋 간격이 짧아 한 바퀴도 끝내지 못했다.

### `m2-stack`

launch 인자(작전 전달):

```bash
ros2 launch rokey_p3_bringup stub_loop.launch.py use_isaac_adapter:=true pharmacy_only:=true publish_clock:=false emulate_m0609:=false order_pool_file:=$POOL run_host:=master02
```

`source $I/setup.bash`, `ROS_DOMAIN_ID=117`, `tee` 로 감싼 tmux 줄은 [보충 장면 runbook 2.3](master02-m0609-refill-stage.md#23-m2-stack) 형태를 따른다. 9/17 의 정확한 줄은 마클2 전달 대기.

볼 것(#108 본문):
- 첫 `Deliver` 결과가 `HOLD_RETURN`(`pharmacy_only`)이다.
- run 의 `DISPENSED`·`POUCH_AT_END` 가 `robot_id` `dispenser` 이고 stale 0 이다.
- 리셋 뒤 `RESET_DONE` 과 다음 결과가 나온다.
- 어댑터 로그에 "형식 오류"·"응답이 없다" 줄이 없다.

### 리셋

[보충 장면 runbook 3](master02-m0609-refill-stage.md#3-리셋)과 같다. 요청의 `epoch` 값은 무시되고 항상 +1 이다.

## 주의

1. **반복 스크립트는 최신 run 을 mtime 으로 고르지 않는다. run 디렉토리 이름순으로 고른다.**
   - 9/17 에 mtime 으로 고르다 `DOCKED` 전에 리셋을 한 번 더 불렀다. 그래서 epoch 3 이 `ABORT`(`reset_interrupted`)로 끝났다(개입 이력).
   - run ID 는 UTC 시각으로 시작하므로 이름순이 시작 순서다.
2. **창 모드 Isaac 은 같은 PC 에서 다른 Isaac GUI 가 뜰 때 꺼진 적이 있다(원인 미확인). headless 는 꺼지지 않았다**(마클2, 작전 전달).
   - `master02` 는 다른 사용자와 같이 쓴다([장비 목록](../setup/host-inventory.md#master02-공유-사용-관측-917)).
3. 이 구성에서 M0609 보충은 오케스트레이터와 연동되지 않는다. 오케스트레이터 보충은 [보충 장면 runbook](master02-m0609-refill-stage.md)의 고정 받침 구성이다.
