# 계약: QR·약 DB·카메라 한 장·흡착 압력 v1

- 상태: proposed. **(제안·미확정)** 표시가 붙은 줄은 아직 정하지 않은 것이다.
- 작성: Claude Code / 데이터비전(Opus)-P3A3/0923. 2026-09-23. 기준 main `09d349c`.
- 갱신: 비전(MAC)-P3A3/0923. 2026-09-23 이다. 기준은 `feat/hospital-full-2` `ae8b0b9` 다. 고친 곳은 2.3 판독 절차, 5절 자산 표, 6절 현황이다. QR 이 어디에 붙고 카메라가 어떻게 달렸는지는 [QR 배치와 카메라 구성](qr-camera-layout.md)에 있다.
- 담당 / 소비자 / 이슈: QR·DB·카메라 레인 / orchestration·manipulation·perception·simulation / 결정 [#520](https://github.com/jaebeom/ROKEY_P3_A3/issues/520)
- 버전 / 대체 계약: v1 / 없음. [배송 계약 v1](delivery-contract-v1.md)에 **이름을 더한다**(그 문서 9절상 호환). 기존 이름·타입·QoS 는 바꾸지 않는다.
- 요구사항 / 완료 조건: #520 결정 1–5. 이 PR 은 문서만 바꾼다. 메시지·코드는 아래 "단계"의 PR 에서 생산자·소비자를 같이 바꾼다.

**이 문서가 정하는 것**: QR 접두와 ID 형식, 약 DB 의 표와 소유자, 카메라 한 장 찍기 요청, 흡착 압력 토픽.
**정하지 않는 것**: 판독률 합격선(6단계 PR 에서 결과 전에 고정), 압력 모사의 수치(시뮬 설정값).

접두 해석(작전 확인, 9/23): `cn-` 는 지금 코드의 캐니스터다. `md-` 는 사각 알약통이다.
재범은 "약통 및 모듈의 QR"을 따로 말했다. 모듈은 "사각형 알약통"이라고 답했다.
#520 의 "cn- 약통(= 모듈은 사각형 알약통)" 문구를 이렇게 읽는다. 재범 확인은 작전이 받는다.

## 1. QR 접두와 ID

QR 에는 **ID 만** 담는다. 약 이름·유통기한 같은 정보는 DB 에서 찾는다(#520 결정 2). GS1 은 범위 밖이다.

| 접두 | 대상 | ID 형식 | `TagRead.kind` | `tag_id` |
| --- | --- | --- | --- | --- |
| `ord-` | 봉투 | `ord-[0-9]{4}` (기존) | `KIND_POUCH=2` (기존) | QR 내용 전체 (기존) |
| `pt-` | 환자 | `pt-<환자 ID>` (기존) | `KIND_PATIENT=0` (기존) | 접두 뗀 것 (기존) |
| `st-` | 스테이션 | `st-<zone id>` (기존) | `KIND_STATION=1` (기존) | 접두 뗀 것 (기존) |
| `cn-` | 약통(지금 코드의 캐니스터) | `cn-[0-9]{4}` | `KIND_CONTAINER=3` (신설) | QR 내용 전체 |
| `md-` | 모듈(사각 알약통) | `md-[0-9]{4}` | `KIND_MODULE=4` (신설) | QR 내용 전체 |

- 새 접두도 봉투처럼 **QR 내용 전체가 ID** 다. DB 의 기본 키와 같은 문자열이다.
- 형식 판정의 원본은 `rokey_p3_perception/qr_payload.py` 정규식이다(배송 계약 7절과 같다). 모르는 접두는 지금처럼 버린다.
- `TagRead` 에는 상수만 더한다. 필드는 바꾸지 않는다. 기존 소비자는 모르는 `kind` 를 무시해야 한다.
  - 상수와 소비자 처리는 3단계 PR 에서 같이 넣는다.

QR 이미지는 **DB 시드**의 ID 로 만든다. 봉투는 지금처럼 `order_pool.yaml` 에서, 약통·모듈은 새 시드에서 만든다.
생성 스크립트는 simulation 소유 그대로다(`sim/standalone/make_qr_textures.py`). 접두 확장 PR 은 이 레인이 내고 simulation 담당이 검토한다.

## 2. 약 DB

### 2.1 소유와 수명

| 항목 | 규칙 |
| --- | --- |
| 저장 | sqlite 파일 하나. 경로는 orchestrator 파라미터 `pharmacy_db_path`(비우면 메모리). 열 때 모든 표를 비우고 다시 채운다(run 마다 새로) |
| 쓰는 쪽 | **orchestrator 프로세스 하나.** 다른 노드는 파일을 열지 않는다. 필요한 값은 토픽·액션 결과로 받는다 |
| 시드 | 기존 `dispenser.yaml`·`order_pool.yaml` 은 그대로 시드로 남는다(#520 결정 5). 약 마스터·약통·모듈은 새 시드 yaml 에 둔다 |
| 기동 | orchestrator 파라미터 `pharmacy_db`(기본 false)가 켜졌을 때만 연다. 시드 세 파일을 읽어 표를 채운다. `pharmacy_catalog_file` 을 비우면 share 의 `pharmacy_catalog.yaml` 이다. 시드 검증 실패면 기동을 거부한다. 예외는 `CatalogError` 다 |
| 현장 재고 파일 | 노드는 재고 파일과 카탈로그의 로트가 어긋나도 기동한다(현장 `dispenser_refill.yaml` 등). 재고 파일의 로트에 cn- ID 가 없으면 그 로트는 약통 표에 없다. 카탈로그가 재고 파일에 없는 로트를 **이름만** 가리키는 줄은 건너뛴다. 둘 다 경고 한 줄로 남는다. 선반 약통(제 값을 다 적은 줄)은 그대로 들어간다 |
| 리셋 | 약통·모듈·봉투 표는 시드로 되돌린다. **스캔 기록은 지우지 않는다**(epoch 열로 구분한다). 배송 계약 6절 3 의 "파일 값으로 되돌림"은 이 표들에 해당한다. 스캔 표는 그 되돌림 밖이다 |
| 오늘 날짜 | 만료 판정의 기준일은 run 설정값이다(orchestrator 파라미터 `pharmacy_today`, 비우면 카탈로그의 `today`). 벽시계를 쓰지 않는다. 같은 시드·같은 `today` 면 같은 판정이 나와야 한다 |
| 재고 모듈 | `dispenser_inventory.py`(2슬롯·FEFO·임계값)와 그 시험은 **바꾸지 않는다**(#520 결정 5). DB 는 조회·기록을 더하고 FEFO 판단은 기존 모듈이 한다 |

### 2.2 표

열 이름은 `rokey_p3_orchestrator/pharmacy_db.py` 의 `SCHEMA` 가 원본이다. 여기서는 무엇이 들어가는지와 키만 정한다.

| 표 | 키 | 담는 것 |
| --- | --- | --- |
| `drug` (약 마스터) | `item_id` (기존 `drug-amox` 형식) | 이름, 성분·함량, 제형, 보관 조건, 고위험 여부 |
| `container` (약통 `cn-`) | `container_id` | `item_id`, 유통기한, 로트, 잔량, 위치(선반·슬롯 a/b), 상태, 입고일 |
| `module` (모듈 `md-`) | `module_id` | 사각 알약통. 든 약(약·수량), 출처 약통(`source_container`, 로트는 그 약통에서 찾는다), 위치, 상태 **(제안·미확정: 모듈이 어느 흐름에서 쓰이는지는 아직 정하지 않았다)** |
| `pouch` (봉투 `ord-`) | `order_id` | 든 약(약·수량·약통·로트), 집는 로봇, 수령 확인, 목적지(환자·병상), 발행 시각, 처방 ID, 긴급, 복용 시점, 전달 기한 |
| `pouch_status` | (`order_id`, 순번) | 봉투 상태 이력. 시각은 sim time, epoch 포함 |
| `scan` (스캔 기록) | 순번 | 누가(로봇·노드), 어디서(zone, 약통 확인이면 선반 칸), 언제(stamp, epoch), 무엇(QR 내용), 결과(아래) |

약통 상태: `in_use`(슬롯 장착), `standby`(선반 대기), `expired`, `recalled`.

선반 약통은 스테이지 scene v2 의 16칸과 1:1 이다(`cn-0101..0116`, 위치 `shelf:<칸>`, 작전 결정 9/23). 카탈로그 시험이 스테이지 칸과 대조한다.
병원 M0609 워크셀 18칸도 1:1 이다(`cn-0201..0218`, 위치 `shelf:<칸>`). 만료 칸은 빈월드 `floor_right/r0c1`(cn-0106), 병원 `shelf_72/r0c0`(cn-0211)이다.

스캔 결과 값: `ok`(DB 에 있음), `unknown_id`(형식은 맞지만 DB 에 없음), `bad_format`(접두·형식 틀림), `expired`(약통이 만료),
`recalled`(약통이 회수), `mismatch`(기대한 ID 와 다름), `stale_epoch`(약통 확인 요청이 다른 epoch). 기록은 판정을 바꾸지 않는다. 판정은 기존 규칙(배송 계약 2.3 `qr_mismatch` 등)이 한다.

### 2.3 장착 거부

- 보충 때 장착할 약통이 **만료(`유통기한 < today`)거나 `recalled`** 면 장착하지 않는다.
- 판정은 DB 모듈의 순수 함수다. ROS 를 import 하지 않고 L1 로 시험한다.
- 부르는 자리(작전 결정 9/23, 재범 전결): **M0609 가 잡기 직전에 약통 QR 을 읽고 orchestrator 에 묻는다.**

| 인터페이스 | 생산자 → 소비자 | 타입 | 시한 | 실패 |
| --- | --- | --- | --- | --- |
| `/orchestrator/check_container` | m0609/arm → orchestrator | srv `CheckContainer` (신설) | 2 s wall(팔 쪽) | 시한 초과·서버 없음 = 거부 |

```
string container_id      # QR 내용 cn-NNNN
string robot_id          # m0609
string cell_id           # 스테이지 선반 칸(기록용)
uint32 epoch             # 팔이 본 마지막 RESET_DONE 의 epoch. 0 = 아직 못 봄(현재 epoch 로 받는다)
---
bool allowed
string reason            # ok, expired, recalled, unknown_id, bad_format, stale_epoch
```

- orchestrator 는 `pharmacy_db` 파라미터가 켜졌을 때만 이 서비스를 낸다. 스캔 한 줄을 결과와 함께 남긴다.
- 서비스는 자기 콜백 그룹에서 돈다. orchestrator 는 Refill 결과를 콜백으로 받으므로 Refill 도중의 질문에 막히지 않는다(L2 로 고정).
- 거부면 팔은 **잡기 전에** Refill 을 `success=false` 로 닫고, 그 칸은 같은 epoch 에서 다시 고르지 않는다. orchestrator 의 보충 재시도(최대 3회)는 그대로이므로 다음 시도는 다른 칸이다.
- `Refill` 액션 필드와 `REFILL_*` 이벤트는 바꾸지 않는다. 결과의 `lot_id` 에 읽은 약통 ID 를 싣는다(기록용, 계약 2.1 끝과 같은 뜻).
- 팔 쪽(m0609/arm, 파라미터 `container_check`, 기본 false):
  - 판독은 `/m0609/hand_camera/tag_reads` 의 약통 판독 중 `grasp_pose` 도착 뒤 stamp 인 것만 쓴다. `container_read_timeout_s`(2 s sim) 동안 기다린다.
  - `tag_reads` 는 `pouch_detector` 인스턴스 `m0609_detector` 가 `/m0609/hand_camera/image_raw` 에서 읽어 낸다. 자리만 찾고 못 읽은 QR 은 네 점으로 펴서 한 번 더 읽는다([QR 배치와 카메라 구성](qr-camera-layout.md) 3절).
  - 약통 QR 은 몸통 앞(통로 쪽) 스티커이고, 높이는 `grasp_pose` 에서 손 카메라 축에 맞춘다(재범 9/23). 그래서 이 자세에서 스티커를 정면으로 본다.
  - `demo_v2.sh` 는 `P3_CONTAINER_QR=1` 일 때 `container_check:=true` 를 준다. 병원 기본은 1, 그 밖은 0 이다.
  - 서비스 시한은 `container_check_timeout_s`(2 s wall)다.
  - DB 가 아닌 팔 쪽 거부 이유: `unreadable`(판독 없음, 서비스를 부르지 않는다), `check_timeout`(서비스 없음·무응답). 거부 detail 은 `container_refused <ID> cell=<칸> reason=<이유>` 다.
  - 가드 모듈 경로(`v2_guarded_module_path` 의 module 칸)는 아직 이 확인을 거치지 않는다.

## 3. 카메라 한 장 찍기

**구현 현황(9/23)**: 이 절의 `capture`·`CaptureFrame`·`camera_mode` 는 **미구현**이다. 지금 손 카메라는 연속 발행(`--camera-max-hz`, 기본 10 Hz)이다.
카메라를 하나 켜면 빈월드 rtf 가 약 0.2 떨어졌다([실습41](../practice/emptyworld/practice-41.md)). 이 절을 구현하는 근거로 남긴다.

QR 을 읽어야 할 때 **로봇이 선 것을 확인한 뒤 한 장만** 찍는다(#520 결정 1). 카메라는 평소 끈다. 컬러만 쓰고 깊이는 끈다.

| 인터페이스 | 생산자 → 소비자 | 타입 | 시한 | 실패 |
| --- | --- | --- | --- | --- |
| `/<robot>/hand_camera/capture` | 요청자(arm, m0609/arm) → isaac(adapter 경유) | srv `CaptureFrame` (신설) | 2 s wall **(제안·미확정)** | 아래 `message` |
| `/<robot>/hand_camera/image_raw`, `camera_info` | isaac → pouch_detector | 기존 그대로 | 요청마다 **한 장** | — |

`<robot>` 은 `amr_1`, `m0609` 다. `amr_1` 은 배송 계약 2.1 의 손 카메라 이름 그대로이고, `/m0609/hand_camera/*` 는 새 이름이다(같은 타입·QoS).

시한 2 s 는 `Dispense` 에서 빌린 값이다. 꺼 둔 렌더 프로덕트를 켜면 첫 프레임이 늦을 수 있다(Isaac 에서 미측정). 6단계 판독률 실측에서 같이 재고 정한다.

새 프레임(배송 계약 3절 TF 표에 더한다):

| 항목 | 값 |
| --- | --- |
| 이름 | `m0609/hand_camera_optical` |
| 부모 | `link_6`(M0609) |
| 작성자 | isaac TF 발행기 (simulation). **지금은 내지 않는다**(9/23, #550): 부모 `link_6` 을 포함한 M0609 링크 TF 가 아직 없어서, 내면 트리에서 끊긴 프레임이 된다. 약통 QR 판독은 이미지만 쓰고 TF 를 조회하지 않는다. M0609 링크 TF 를 내는 PR 에서 같이 낸다 |
| 비고 | `/m0609/hand_camera/*` 의 `image_raw`·`camera_info`·`tag_reads` header 프레임. 장착값은 5절 자산 표(M0617 에서 추출, **M0609 미확인**). optical 축 규약은 `amr_1/hand_camera_optical` 과 같다 |

`CaptureFrame` (4단계 PR 에서 생산자·소비자와 같이 넣는다)

```
uint32 epoch          # 요청자가 본 마지막 RESET_DONE 의 epoch
string request_id     # 캡처 ID. 요청자가 만든다. 같은 ID 재요청은 같은 응답(재전송 멱등)
---
bool accepted
string message        # accepted=false: not_stopped, busy, stale_epoch, camera_unavailable
builtin_interfaces/Time stamp   # 찍은 이미지의 header.stamp(sim time). accepted=false 면 0
```

- `CaptureFrame.request_id` 는 배송 계약 7절의 `request_id`(`Deliver` 요청, 재수신 거부)와 **다른 ID** 다. 캡처 재전송을 멱등으로 만드는 용도이고 형식은 요청자가 정한다.
- **정지 확인은 두 번 한다.**
  - 요청자는 요청 전에 자기 쪽 정지를 확인한다. AMR 은 `base/stopped=true`, 팔은 관절 속도가 문턱 아래로 정착한 뒤다. 문턱은 파라미터다.
  - isaac 은 찍기 직전에 해당 로봇의 관절·베이스 속도를 다시 본다. 움직이면 `not_stopped` 로 거절하고 찍지 않는다.
- `accepted=true` 이면 isaac 은 그 한 장을 `image_raw`·`camera_info` 로 **정확히 한 번** 내고, 응답의 `stamp` 는 그 이미지의 stamp 다.
- 요청자는 `tag_reads` 중 `header.stamp == 응답 stamp` 인 판독만 쓴다. 배송 계약 2.4 의 "1.0 s 이상 오래된 판독은 버린다"는 그대로다.
- 판독이 없으면 빈 결과다. 재촬영은 요청자의 기존 재시도 한도 안에서 한다(`ScanTag` 1회 등). 새 재시도 횟수를 만들지 않는다.
- 리셋 barrier 동안은 `stale_epoch` 로 거절한다.
- 해상도는 **판독률 실측으로 정한다**(#520 결정 3). 640×480·20 cm·한 변 4 cm 는 어림이고 합격선이 아니다.

**이행**: 지금 `pouch_detector` 와 arm 은 연속 이미지에 기댄다.
isaac 쪽에 `camera_mode` 파라미터(`continuous` 기본, `on_request`)를 두고, 소비자가 `capture` 를 부르게 된 PR 에서 기본값을 바꾼다.
`continuous` 일 때 `capture` 는 다음 한 장의 stamp 를 돌려준다. 그래서 요청자 코드는 두 모드에서 같다.
기본값을 `on_request` 로 바꾸는 PR 은 배송 계약 2.1 손 카메라의 rate 규칙("10 Hz 이하")도 같이 고친다.

## 4. 흡착 압력

| 인터페이스 | 생산자 → 소비자 | 타입·단위 | QoS·rate | 실패 |
| --- | --- | --- | --- | --- |
| `/amr_1/gripper/pressure` | isaac(adapter 경유) → arm, GUI, event_logger | `std_msgs/Float32`, **kPa 게이지압**. 대기 = 0, 진공은 음수 | H, 10 Hz(`GripperState` 와 같다) | 모르면 NaN |

- 범위는 AMR 흡착 그리퍼 하나다. M0609 는 RG2 손가락 그리퍼(`m0609_refill_stage` 의 `finger_joint`)라 압력 토픽이 없다.
- **파지는 압력으로 안다.** 압력을 추적해 판정하는 것은 **생산자**(isaac, 실물이면 그리퍼 드라이버)다. 판정 결과를 싣는 곳은 기존 `GripperState` 하나다(#520 결정 4, 상태 표시를 둘로 나누지 않는다).
  - 실물 규칙: 압력이 문턱(파라미터, kPa) 아래로 내려가 정착 시간(파라미터) 동안 유지되면 `state=HELD`, 대기압 쪽으로 올라오면 `RELEASED` 다.
  - 소비자(arm 등)는 `GripperState` 만 본다. `/amr_1/gripper/pressure` 를 직접 판정에 쓰지 않는다. `Float32` 에는 stamp·epoch·seq 가 없어서다. 압력 토픽은 표시·기록용이다.
  - `GripperState` 필드는 바꾸지 않는다.
- 시뮬에서 압력은 **모사값**이다. isaac 은 SurfaceGripper 상태에서 둘(`GripperState`·압력)을 같은 step 에 만든다.
  - `GripperState.state`: 닫힘·붙음 → `HELD`, 열림 → `RELEASED`, 그 밖 → `UNKNOWN`. 이때 `mode=PHYSICAL` 이다.
  - 파지·해제 확인 조건은 배송 계약 11.6 그대로다. `HELD` 라도 `last_applied_command_seq` 가 닫기 명령의 `command_seq` 이상일 때만 파지다. `epoch`·`seq` 규칙도 11.6 공통 규칙을 따른다.
  - 압력: 상태별 설정값. 수치는 시뮬 설정 파일에 두고 "모사"라고 적는다. 현장 수치가 아니다.
- 가상 attach(`mode=VIRTUAL`)일 때 압력은 NaN 이다. 가상 흡착을 압력으로 꾸미지 않는다.

## 5. 단계와 PR

| 단계 | 바뀌는 것 | 검증 |
| --- | --- | --- |
| 1 (이 PR) | 이 문서, 배송 계약 2.4·7절의 가리킴, 계약 목록 | 문서 검사 |
| 2 | orchestrator DB 모듈·시드, 장착 거부 순수 함수 | L1 unittest. 재고 모듈 시험은 그대로 통과해야 한다 |
| 3 | `qr_payload` 정규식, `TagRead` 상수, QR 이미지 생성 | L1, 생성 이미지 되읽기 |
| 4 | D455 부착(AMR·M0609), `camera_mode`, `CaptureFrame` | 오프라인 기하 대조, 마스터 L3 |
| 5 | 압력 모사, `GripperState` PHYSICAL 경로 | 마스터 L3 |
| 6 | 판독률 실측 | 판정선을 PR 에 먼저 고정한 뒤 master02 슬롯 |

`sim/scenes/*.usda` 는 바꾸지 않는다. D455 는 런타임에 reference 로 붙인다.

4단계 자산:

| 로봇 | 자산 | 장착값 | 상태 |
| --- | --- | --- | --- |
| AMR | #506 `gripper-only.usd`(흡착 그리퍼+D455) → `sim/assets/amr_gripper/short_gripper.usd` 로 승격(#538) | 자산에 들어 있다. 흡착점 손목 +Z 0.1555 m, 컬러 카메라 (−0.0115, 0.07, 0.0355) m(오프라인 측정) | `--amr-hand-camera` 가 합본 손목에 reference 한다. 강체·조인트·흡착 프림·충돌은 끈다. `AssemblerFixedJoint` 는 다시 잇지 않고 끈다. D455 의 좌·우 IR·가짜 깊이 카메라와 렌더 프로덕트 틀도 끈다(컬러만) |
| M0609 | D455 컬러 내부값의 USD Camera 를 따로 두고 매 스텝 `link_6` 을 따라가게 한다(링크가 인스턴스 프림일 수 있어 자식으로 못 단다). 보이는 몸체로 AMR 자산의 D455 서브트리를 그 카메라 아래에 reference 하고, 그 안의 카메라 넷은 끈다. #550 | `link_6` 기준 t=(0, 0.0483, 0.0185) m, 컬러 q(wxyz)=(0, 0, 1, 0), HFOV 90.5° | **M0617 에서 추출, M0609 미확인**(#134 조립에서 뽑음) |

## 6. 구현 현황 (2026-09-23, `ae8b0b9` 기준)

| 항목 | PR | 상태 |
| --- | --- | --- |
| 1절 접두 `cn-`·`md-`, `TagRead` 상수 | #545 | main. L1 |
| 2절 약 DB·시드·선반 16칸 | #522·#545·#546 | main. L1 |
| 2.3 `CheckContainer`·orchestrator 서비스 | #546 | main. L1·L2(Refill 도중 거부 뒤 허용 응답) |
| 2.3 M0609 잡기 직전 판독·거부·칸 제외 | #548 | main. L1 |
| 약통 QR 면·M0609 손 카메라·`P3_CONTAINER_QR` | #550 | main. L3 `957347a` 불통과(첫 거부까지) |
| 약통 QR 을 몸통 앞 스티커로, D455 컬러만 | `2276027`(#553 브랜치) | L1. L3 미실행 |
| QR 펴서 다시 읽기(`qr_rectify`) | `429ac27`(#553 브랜치) | L1(오프라인 합성 영상). L3 미실행 |
| 병원 v0 약통 확인 | — | L3 `232931c` 는 마클1 이다. `container_refused … reason=unreadable` 이 두 칸이다. shelf_68/r0c1 과 shelf_69/r0c1 이다. 스티커와 다시 읽기 전 SHA 다. L3 `35fb28a` 는 마클2 다. `ae8b0b9` 는 마클1 이다. 원통 `cn-0208` 은 판독되어 장착이 허용됐다. 모듈 칸은 3/3 `unreadable` 이다. 원인은 미확인이다 |
| 거울상 QR 뒤집어 다시 읽기 | `87394bb`(#553 브랜치) | L1. master colcon 재확인 미실행 |
| 병원 AMR 팔 params 두 판(`pouch_source` sim·camera) | `ae8b0b9` | 기본 params 를 `P3_CAMERA_POUCHES` 로 고른다. [QR 배치와 카메라 구성](qr-camera-layout.md) 4절 |
| AMR 흡착 그리퍼+D455, 카메라 재관측·평면 투영 | #538·#539 | main. 카메라 인식 L3 `311b1fc` 불통과 |
| 병원 카메라 봉투 집기 | `289a384`(#553 브랜치) | L3 `289a384`(마클1, 1280×800) 불통과: `QR 을 못 읽었다. 한 변 83 px`, `PickPouch ord-0001: not_detected` ×2. 다시 읽기 뒤 재회차 미실행 |
| 3절 한 장 찍기 | — | 미구현 |
| 4절 흡착 압력 | — | 미구현 |
| 6단계 판독률 실측 | — | 미실행 |

L3 기록은 [실습41](../practice/emptyworld/practice-41.md)이다.

## 7. 검증

이 PR 시점의 검증: 문서 검사만 한다. **L1·L2·L3 는 전부 미실행**이다(코드 변경 없음).

## 8. 변경·롤백

- 모든 항목이 이름 추가다. 되돌리면 이 문서와 가리킴만 지운다.
- `camera_mode=continuous` 가 기본인 동안은 기존 연속 이미지 경로가 그대로 돈다.
