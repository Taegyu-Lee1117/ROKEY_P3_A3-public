# rokey_p3_orchestrator

요청 수락, 배차, 조제기 재고 로직, 주문 종료 상태, 메트릭 이벤트. **orchestration 담당**의 단독 영역이다.
공용 패키지 `rokey_p3_interfaces`, `rokey_p3_bringup`, `config/` 도 이 담당이 소유한다.

이름과 규칙의 기준은 [계약 v1](../../docs/architecture/delivery-contract-v1.md),
트립 순서의 기준은 [ADR 0001](../../docs/adr/0001-orchestrator-trip-fsm.md)이다.

## 노드

| 실행 | 무엇 | 계약 |
| --- | --- | --- |
| `ros2 run rokey_p3_orchestrator orchestrator` | 뼈대. 로그만 남긴다. 트립 FSM 은 아직 없다 | 1절 |
| `ros2 run rokey_p3_orchestrator order_generator` | 주문 풀을 읽어 `Deliver` goal 을 한 건씩 낸다 | 1절, 2.5절 |
| `ros2 run rokey_p3_orchestrator event_logger` | `/events`, `/orders/status`, `/evaluator/cabinet` 을 run 별 JSONL 로 | 1절, 8절 |

## 순수 로직 (ROS 없이 테스트한다)

| 모듈 | 무엇 |
| --- | --- |
| `terminal_states.py` | 시나리오 5절의 종료 상태 네 개 |
| `order_pool.py` | 주문 풀 검사, 요청 큐(긴급 우선), `request_id` 형식, QR 접두 |
| `run_log.py` | run 기록 한 줄 JSON, 주문별 종료 상태 판정 |

`ros_qos.py` 는 계약 2절의 QoS 약어(S·R·H·L)를 함수로 옮긴 것이고 `rclpy` 를 import 한다.

## order_generator

- 주문 풀은 `config/order_pool.yaml` 이다. 계약 7절이 정한 위치이고 봉투 QR 이미지도 이 파일로 만든다.
- 한 주문이 요청 한 건이 되고 목적지는 그 주문의 침상이다. `mode: urgent` 인 주문은 큐 맨 앞으로 간다.
  긴급끼리는 FIFO 이고 진행 중인 트립은 건드리지 않는다.
- `request_id` 는 `r<epoch 3자리>-<seq 4자리>` 다. `epoch` 는 orchestrator 만 발급하므로
  발행기는 `/events` 를 구독해 따라 읽기만 하고, epoch 가 오르면 `seq` 를 1부터 다시 센다.
- goal 이 거부되면 다음 요청으로 넘어간다. 계약 2.5절대로 거부는 이벤트도 지표도 남기지 않는다.
- 파라미터: `order_pool_file`, `max_requests`(0 = 전부), `start_delay_s`, `gap_s`.

묶음 배송(병실·병동)은 주문 여러 개를 한 요청으로 묶어야 해서 이 파일만으로는 못 만든다. 아직 없다.

## event_logger

- run 하나가 디렉토리 하나다. `events.jsonl`, `order_status.jsonl`, `cabinet.jsonl` 은 받은 그대로,
  `orders.jsonl` 은 주문별 판정, `meta.json` 은 run 요약이다.
- **`SUCCESS` 는 `/evaluator/cabinet` 관측으로만 쓴다**(계약 8절). 오케스트레이터의 `DELIVERED` 는 주장이라
  관측이 없으면 `ABORT`(reason `eval_not_observed`)로 닫는다.
- `Event.epoch` 가 오르면 리셋이므로 새 run 을 연다(계약 6절). 이전 epoch 이벤트는 `stale` 로 표시해 둔다.
- 원본 로그는 저장소 밖에 쓴다. 기본 위치는 `$ROS_HOME/rokey_p3/runs` 이고 `log_dir` 로 바꾼다.
  [evidence](../../evidence/README.md) 의 증거 기록은 사람이 이 파일들을 보고 따로 만든다.
- `CabinetObservation` 은 인터페이스 v1.1 에 들어온다(계약 10절). 그때까지 `/evaluator/cabinet`
  구독은 주석으로 막혀 있고 run 기록에 `SUCCESS` 가 나오지 않는다.

## 테스트

```bash
colcon test --packages-select rokey_p3_orchestrator
```
