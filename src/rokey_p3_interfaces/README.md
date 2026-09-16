# rokey_p3_interfaces

P3 메시지·서비스·액션의 **초안**이다. [시나리오 7절](../../docs/planning/scenario.md#7-이-시나리오가-요구하는-계약-항목)의
후보 이름을 파일로 옮겼다. 계약 문서(`docs/architecture/`)에서 확정하기 전까지 바뀔 수 있다.

이 패키지는 **orchestration 담당이 소유**한다. 필드를 바꾸려면
[Git 가이드의 공용 파일 절차](../../docs/process/git-start-guide.md#공용-파일을-바꿔야-할-때)를 따른다.
바꾼 메시지를 쓰는 생산자·소비자를 같은 PR에서 고친다.

인터페이스 파일 안의 주석은 영어다. `rosidl` 이 `.idl` 을 ISO-8859-1 로 쓰기 때문에 한글 주석은 빌드를 깨뜨릴 수 있다.
설명은 이 README 와 시나리오 문서에 한글로 둔다.

## 목록

| 파일 | 무엇 | 만드는 쪽 → 쓰는 쪽 |
| --- | --- | --- |
| `msg/Order.msg` | 주문 = 봉투 1개 | 발행기 → 오케스트레이터 |
| `msg/DeliveryRequest.msg` | 배송 요청. `mode` 상수 4개 | 발행기 → 오케스트레이터 |
| `msg/OrderStatus.msg` | 주문 상태. 종료 상태 4개 | 오케스트레이터 → 메트릭·GUI |
| `msg/Event.msg` | 실행 이벤트 한 줄. 이름 상수 21개 | 모든 노드 → 메트릭 |
| `msg/DispenserSlot.msg`, `msg/DispenserStatus.msg` | 조제기 슬롯·상태 | 조제기 → 오케스트레이터 |
| `msg/TagRead.msg` | QR 판독 결과 | perception → manipulation·오케스트레이터 |
| `msg/PouchDetection.msg`, `msg/PouchDetectionArray.msg` | 봉투 검출 + QR | perception → manipulation |
| `srv/Dispense.srv` | 봉투 1개 배출 | 오케스트레이터 → 조제기 |
| `srv/Reset.srv` | 실행 사이 리셋 | 오케스트레이터 → sim |
| `action/Deliver.action` | 요청 하나를 끝까지 | 발행기·GUI → 오케스트레이터 |
| `action/PickPouch.action` | 봉투 픽·플레이스 | 오케스트레이터 → manipulation |
| `action/Refill.action` | 캐니스터 장착 | 오케스트레이터 → manipulation |
| `action/GoToZone.action` | 구역으로 이동 | 오케스트레이터 → navigation |

## 정하지 않은 것

아래 셋은 [계약 v1](../../docs/architecture/delivery-contract-v1.md)이 정한다(proposed). 계약이 accepted 되면 이 절을 지운다.

- QR 내용 형식. 계약 7절: `ord-`, `pt-`, `st-` 접두로 `TagRead.kind` 를 정한다.
- 좌표 프레임 이름과 시간 기준. 계약 3절·4절.
- 토픽 이름과 QoS. 계약 2절. 이름 규칙은 [naming.md](../../docs/process/naming.md).

계약 10절의 v1.1 변경(이벤트 상수 4개, `BeltState`, `CabinetObservation`, `ScanTag`, `STATE_DELIVERED`)은 아직 이 패키지에 없다. 9/17 오전 PR 로 들어온다.

## 빌드 확인

```bash
source /opt/ros/jazzy/setup.bash
colcon build --packages-select rokey_p3_interfaces
source install/setup.bash
ros2 interface show rokey_p3_interfaces/msg/DeliveryRequest
```
