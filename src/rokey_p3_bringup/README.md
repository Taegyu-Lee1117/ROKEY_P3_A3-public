# rokey_p3_bringup

기동 조합과 스텁 서버 넷. **orchestration 담당**이 소유한다.

## 스텁 한 바퀴

```bash
ros2 launch rokey_p3_bringup stub_loop.launch.py
```

오케스트레이션 노드 셋(`orchestrator`, `order_generator`, `event_logger`)과 스텁 넷을 띄운다.
요청 1건이 `Deliver` 결과 `success=true` 로 끝나고 `/events` 가 계약 2.6절의 순서로 찍힌다.

실물이 되는 대로 인자를 하나씩 끈다. 인터페이스 이름은 그대로다.

```bash
ros2 launch rokey_p3_bringup stub_loop.launch.py use_stub_fleet:=false
```

| 인자 | 기본값 | 무엇 |
| --- | --- | --- |
| `use_stub_arm` | `true` | `PickPouch`, `ScanTag`, `/m0609/refill` 서버와 `arm/at_home` |
| `use_stub_fleet` | `true` | `GoToZone` 서버와 `base/stopped` |
| `use_stub_sim` | `true` | `/clock`, `Dispense`, `Reset`, `/pharmacy/belt`, `gripper/holding`, `/evaluator/cabinet`, `/m0609/joint_states`, `/m0609/gripper/holding` |
| `use_stub_detector` | `true` | `tag_reads`, `pouches` |
| `use_stub_m0609` | `true` | stub_arm 의 `/m0609/refill` 서버. `false` 면 `ros2 run rokey_p3_manipulation m0609_arm` 을 따로 띄운다 |
| `max_requests` | `1` | 발행기가 보낼 요청 수. 0 이면 주문 풀 전부 |
| `log_dir` | 빈 값 | run 기록 위치. 비우면 `$ROS_HOME/rokey_p3/runs` |
| `publish_clock` | `true` | `stub_sim` 이 `/clock` 을 낸다. 브릿지가 `/clock` 을 낼 때 `false` |
| `run_host` | 빈 값 | `event_logger` 의 run ID 호스트 칸. 마스터에서는 `master01` 또는 `master02`. 비우면 hostname |
| `emulate_m0609` | `true` | `stub_sim` 이 `/m0609/joint_states`·`/m0609/gripper/holding` 을 낸다. 브릿지가 M0609 를 낼 때 `false` |
| `pharmacy_only` | `false` | `orchestrator` 가 조제실 구간만 돈다. 적재 뒤 도크로 복귀하고 실은 주문은 `HOLD_RETURN`(reason `pharmacy_only`) |
| `dispenser_file` | 빈 값 | `orchestrator` 재고 파일. 비우면 `rokey_p3_orchestrator` share 의 `config/dispenser.yaml` |
| `order_pool_file` | 빈 값 | 주문 풀 파일. `orchestrator`·`order_generator`·`stub_sim`·`stub_arm`·`stub_detector` 가 같은 파일을 읽는다. 비우면 share 의 `config/order_pool.yaml` |

`/clock` 작성자는 하나다(계약 4절). 기본값에서는 `stub_sim` 이 `/clock` 을 만들고, 그래서 `stub_sim` 만 `use_sim_time` 을 쓰지 않는다.
브릿지가 `/clock` 을 내는 구성에서는 `publish_clock:=false` 를 준다. `stub_sim` 은 `/clock` 을 내지 않고
`use_sim_time=true` 로 브릿지 시계를 따라 `belt`·`cabinet`·이벤트 stamp 를 찍는다. 벨트 이동 시간은 그대로 wall 이다.

```bash
ros2 launch rokey_p3_bringup stub_loop.launch.py publish_clock:=false
```

마스터에서 run 을 남길 때는 `run_host` 로 호스트 칸을 정한다. run 디렉토리 이름이 `<UTC>-master02-<hex>` 가 된다([evidence](../../evidence/README.md) run ID 규칙).

```bash
ros2 launch rokey_p3_bringup stub_loop.launch.py run_host:=master02
```

protocol `pharmacy-lap-pilot-v1`(조제실 구간 한 바퀴)은 `pharmacy_only:=true` 로 띄운다. 보충을 관측하려면 활성 슬롯 count 1, 다른 슬롯 0 같은 재고 파일을
`dispenser_file` 로 준다(파일은 run 의 config fingerprint 로 남긴다). 시행마다 `/orchestrator/reset` 을 부르고 새 epoch 의 트립을 센다.

```bash
ros2 launch rokey_p3_bringup stub_loop.launch.py pharmacy_only:=true dispenser_file:=/path/dispenser_refill.yaml run_host:=master02
ros2 service call /orchestrator/reset rokey_p3_interfaces/srv/Reset "{epoch: 2}"
```

## 스텁이 지키는 것과 흉내 내는 것

지키는 것은 계약이다. 이름·타입·QoS·인터락이 실물과 같다.

- `stub_fleet` 은 `arm/at_home` 이 true 가 아니거나 1.0 s 보다 오래됐으면 `GoToZone` goal 을 거부한다.
  `GoToZone` result 에는 실패 이유 칸이 없어서 거부가 유일한 신호다.
- `stub_arm` 은 `base/stopped` 가 true 가 아니면, `source=BELT` 인데 벨트 끝에 그 주문의 봉투가
  없으면 픽을 하지 않는다. 다만 **goal 을 받은 뒤 abort 하고 `outcome=rejected_interlock`** 을 낸다.
  계약 5절은 "REJECT" 라고 쓰지만 ROS 2 는 거부한 goal 에 result 를 못 싣고, 계약 2.3절이
  `rejected_interlock` 을 outcome 목록에 두고 있다. 실물 arm 도 같은 선택이다.
  `ScanTag` 는 result 에 outcome 이 없어서 `status=UNREADABLE` 로 닫는다.
  goal 거부는 실물 `arm`·`m0609_arm` 과 같은 순서다. 형식 오류(`order_id`·`zone_id` 없음, 모르는 `source`, Refill 의 item_id·slot),
  이미 활성 goal 이 있음(UR5 는 `PickPouch`·`ScanTag` 가 하나를 나눠 쓰고 M0609 `Refill` 은 따로),
  리셋 barrier 중(`RESET_BEGIN` 뒤 같은 epoch 의 `RESET_DONE` 전, 계약 6절 0). barrier 판정은 실물과 같은 `ResetFence` 다.
- `stub_arm` 은 액션 결과를 먼저 돌려주고 홈 복귀를 그 뒤에 끝낸다. 그래서 `ARM_HOME` 이
  `LOAD_DONE`·`ORDER_DONE` 뒤에 온다. 계약 2.6절의 순서가 그것이다.

흉내 내는 것은 물리와 시각이다. 스텁은 볼 수 없어서 주문 풀 파일과 `/events` 로 대신한다.

- `stub_sim` 은 `POUCH_PLACED` 를 보고 그 주문의 침상 보관함에서 봉투를 관측한 것으로
  `/evaluator/cabinet` 을 낸다. 어느 보관함인지는 주문 풀의 `bed` 로 안다.
- `stub_detector` 는 `POUCH_LOADED` 로 상판 봉투를 세고, `ARRIVED` 로 인식표를 보고,
  `AUTH_OK` 뒤부터 봉투를 검출한 것으로 본다.
- `stub_sim` 은 `/clock` 을 되감지 않는다. 리셋 때 씬 상태만 지운다. sim time 되감기는 Isaac 것이고 L3 에서 본다.
- `stub_sim` 은 브릿지가 M0609 를 아직 안 낼 때 `m0609_arm` 의 닫힌 루프를 닫는다(노드 파라미터 `emulate_m0609`, 기본 `true`).
  - `/m0609/joint_states` 를 S 30 Hz 로 낸다. 시작은 전부 0(홈)이고, `/m0609/arm/joint_command` 의 position 을 다음 발행부터 그대로 되돌린다. 보간·지연·관절 한계가 없다.
  - `/m0609/gripper/holding` 을 H 10 Hz 로 낸다. `/m0609/gripper/command` 가 true 면 `m0609_settle_s`(기본 0.2 s) 뒤 true, false 면 바로 false 다. 캐니스터가 그 자리에 있는지는 보지 않는다.
  - 관절 이름은 `m0609_joint_names`(기본 `joint_1`-`joint_6`, `m0609_arm` 기본값과 같다). USD 의 실제 이름은 마스터에서 확인한다. 모르는 이름이 섞인 명령은 통째로 버린다.
  - `/sim/reset` 이면 관절 0, 그리퍼 열림(`holding` false). 계약 6절 2 가 M0609 홈·그리퍼·캐니스터를 isaac 리셋 범위에 둔다(PR `docs/contract-v1-reset-m0609-dispense` 기준).
    `m0609_reset_homes:=false`(기본 `true`)면 관절은 그대로 두고 그리퍼만 연다. `m0609_arm` 이 `RESET_DONE` 뒤 스스로 홈으로 가는 경로를 L2 에서 보기 위한 것이다.
  - 브릿지가 M0609 를 내면 `emulate_m0609:=false`. 안 그러면 `/m0609/joint_states` 작성자가 둘이 된다.

## 테스트

```bash
colcon test --packages-select rokey_p3_bringup
```

- `test_skeleton.py` — launch 파일이 노드와 인자를 나열하는지.
- `test_stub_loop.py` — **L2**. 한 프로세스에서 노드 일곱을 띄워 한 바퀴를 돌리고,
  `Deliver` 결과 `success=true`, `/events` 순서, run 기록의 `SUCCESS` 를 확인한다.
  `rclpy` 가 없으면 건너뛴다.
- `test_m0609_loop.py` — **L2**. `stub_sim` 의 M0609 흉내와 실물 `m0609_arm`(`open_loop=false`)을 한 프로세스에서 띄운다.
  0 이 아닌 waypoint 로 `Refill` 이 `success=true` 로 끝나고 `REFILL_DONE` 이 1건인지 본다.
  대조로 `emulate_m0609=false` 면 같은 goal 이 실패하는지도 본다. 건너뛰지 않는다.
  `m0609_reset_homes=false` 로 goal 도중 cancel 하고 복귀가 끊긴 채(홈 밖) 리셋(`/sim/reset`, `RESET_DONE`)을 보내,
  `m0609_arm` 이 스스로 홈으로 가 `at_home` 이 true 가 되는지도 본다.
  울타리(계약 6절 0): goal 도중 cancel 해 홈 복귀 명령이 나가는 중에 `RESET_BEGIN`(e2) → `/sim/reset`(e2) → `RESET_DONE`(e2) 를 내고,
  울타리 구간의 `/m0609/arm/joint_command`·`/m0609/gripper/command` 가 0건인지, `RESET_DONE` 뒤 스스로 홈으로 가는지 본다.
  joint_command 는 `header.stamp`(sim time)로 울타리가 닫힌 뒤 보낸 것만 센다.
