# 리하02 — 병원 전 구간 v0, `232931c` · `35fb28a` · `5cb6542` · `94f19fb`

> 원문은 아직 #240 에 없다. 이 기록은 작전 세션의 요약(2026-09-23 21:04 KST 수신)만 옮겼다. 원문이 올라오면 그 줄로 채우고 댓글 ID 를 적는다.
> 요약에 없는 칸은 **보고되지 않았다**. 칸 규칙은 [README](README.md)에 있다.

| 항목 | A — master02(마클2) | B — master01(마클1) |
| --- | --- | --- |
| 회차 폴더 | 보고되지 않았다 | 보고되지 않았다 |
| 단계 · SHA | v0 · `232931c`(선반 충돌체를 잰 판 두께 상자 + 모서리 기둥으로) | v0 · `232931c` |
| 구성 | 보고되지 않았다 | 보고되지 않았다 |
| 도메인 | 보고되지 않았다 | 보고되지 않았다 |
| 판정선 | 보고되지 않았다 | 보고되지 않았다 |
| 결과 | **불통과** — 조제 시한 초과 | **불통과** — 검출 0, QR 판독 불가. 선반 안정은 OK |
| rtf · GPU | 보고되지 않았다 | 보고되지 않았다 |
| 녹화 · SHA256SUMS | 보고되지 않았다 | 보고되지 않았다 |

## 다섯 장면 도달표

| 장면 | A — master02 | B — master01 |
| --- | --- | --- |
| ② 보충·약통 QR | 보고되지 않았다 | 보고되지 않았다(선반 위 약통이 안정했다는 요약만 있다) |
| ③ A1 적재 | **아니오** — 조제 시한 초과(작전 요약) | **아니오** — 검출 0, QR 판독 불가(작전 요약) |
| ④ 이동 | 미실행 | 미실행 |
| ⑤ 내려놓기 | 미실행 | 미실행 |
| ⑥ 복귀 | 보고되지 않았다 | 보고되지 않았다 |

"조제 시한 초과"가 ②(보충 대기) 쪽인지 ③(조제·벨트) 쪽인지는 원문 전이라 **미확인**이다. 위 표는 ③ 에 두었다.

## 회차 전체

| 항목 | A | B |
| --- | --- | --- |
| 한 바퀴 sim 시간 | 보고되지 않았다 | 보고되지 않았다 |
| `/Amr/` touch · Traceback · `[ERROR]` | 보고되지 않았다 | 보고되지 않았다 |

## 문제

| 번호 | 문제 | 장면 | 상태 |
| --- | --- | --- | --- |
| r02-P1 | 조제 시한 초과 | ③(또는 ②) | 원인 보고되지 않았다 |
| r02-P2 | A1 봉투 검출 0 · QR 판독 불가 | ③ | #553 `429ac27`(못 읽은 QR 을 네 점으로 펴서 다시 읽기)은 이 회차 뒤 커밋이다 |
| — | 선반 약통이 기울어 떨어지던 것(reha-01) | ② | B 에서 안정 OK(`232931c`) |

## C — `35fb28a` master02: 다섯 장면 중 넷

원문: #240 [5794528230](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5794528230)(작전 대리 게시, 2026-09-23 21:09 KST). `35fb28a` 는 waypoint 시한이 `joint_states` 공백을 빼고 세게 고친 커밋이다(아래 원인 ②).

| 항목 | 값 |
| --- | --- |
| 회차 폴더 | `~/markle_tmp/m2-hf-full-35fb28a/`, SHA256SUMS `32476b67b3ed` |
| rtf | 0.367 |
| 판정선 · touch · `/orders/status` · 녹화 | 보고되지 않았다 |
| 결과 | **v0 판정 보류.** 모듈 보충이 실패했다. DELIVERED·touch 0·녹화 여부가 원문에 없다 |

| 장면 | 도달 | 원문 |
| --- | --- | --- |
| ② 보충·약통 QR | **부분** — 원통 예, 모듈 아니오 | 원통: `약통 확인 'cn-0208' cell=shelf_70/r0c1 → 장착 허용`, released target=round, `REFILL_DONE` 43.30. 모듈 3/3 실패: `container_refused - cell=shelf_68/r0c1 reason=unreadable` |
| ③ A1 적재 | **예** | `POUCH_PICKED` 63.53 |
| ④ 이동 | **예** | bed_a1 도착(`ARRIVED` 시각 보고되지 않았다) |
| ⑤ 내려놓기 | **예** | `AUTH_OK` · `POUCH_PLACED` 172.32 · `CABINET_LOCKED` |
| ⑥ 복귀 | **예** | `DOCKED` 253.22 |

원문의 번호(① 모듈 보충, ② 원통 보충 …)는 다섯 장면 번호와 다르다. 위 표는 [README](README.md) 번호로 옮겼다.
**원통 보충(약통 QR 확인 포함)부터 복귀까지 한 회차에서 처음 이어졌다**(게시자). ⑤ 가 통과한 것은 원인 ③(참값 센서 세계 속도)의 수정 없이다 — 이 회차에서 왜 보류되지 않았는지는 원문에 없다(**미확인**).

| 번호 | 문제 | 장면 | 상태 |
| --- | --- | --- | --- |
| r02-P3 | 모듈 약통 QR 판독 불가(`unreadable`) 3/3 | ② | QR 면 위치 수정 `2276027`(feat/hospital-full-2)로 다음 회차에서 본다(게시자) |

다음(원문): 같은 SHA 재현 `-r2`, 그다음 `5cb6542`.

## D — `5cb6542` master01(마클1 회차4, 참값 센서): 다섯 장면 중 넷

원문: #240 [5794764480](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5794764480)(2026-09-23 21:25 KST). 폴더 `~/markle_tmp/m1-hospital-v0-5cb6542-04/`(SHA256SUMS 보고되지 않았다).

| 장면 | 도달 | 원문(벽시계 KST) |
| --- | --- | --- |
| ② 보충·약통 QR | **부분** | drug-amox 슬롯 B 성공(`cn-0216` shelf_74/r0c1). drug-ibu `container_refused unreadable` 3/3 으로 멈춤 |
| ③ A1 적재 | **예** | `POUCH_AT_END` 21:13:28 → 벨트 집기 21:13:52 → deck_slot_1, `in_slot=True` offset 1.1 mm |
| ④ 이동 | **예** | 도착 · `AUTH_OK pt-2001` 21:17:20 |
| ⑤ 내려놓기 | **예** | `POUCH_PLACED` · `CABINET_LOCKED` 21:18:09 |
| ⑥ 복귀 | **예** | `DOCKED` 21:21:17 |

- 한 바퀴: 수락 21:11:57 → `ORDER_DONE` 21:18:09 → `DOCKED` 21:21:17, **9분 20초(벽시계)**. sim 시간 보고되지 않았다.
- rtf 0.45 · 기동 38 s(작전 요약, N=1). 원문에는 없다.
- 뷰포트 Perspective `floor_top`. 녹화·touch·`/orders/status` 보고되지 않았다.
- 같은 날 회차3(`ae8b0b9`)의 검출 0 은 작전 명령에 `P3_SIM_SENSORS=1` 이 빠진 탓이었다(게시자).

## E — `94f19fb` master02(feat/hospital-full-2): 넷 통과, 주행 속도 제어 첫 회차

원문: #240 [5795027810](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5795027810)(2026-09-23 21:43 KST). 폴더 `~/markle_tmp/m2-hf-full-94f19fb/`, SHA256SUMS `5d586b5cfd39`.

| 장면 | 도달 | 원문(sim s) |
| --- | --- | --- |
| ② 보충·약통 QR | **부분** | 원통 `REFILL_DONE` 41.47. 모듈 `container_refused … shelf_68/r0c1 reason=unreadable`, 이어서 shelf_70/r0c0 도 unreadable |
| ③ A1 적재 | **예** | `POUCH_PICKED` 57.43 |
| ④ 이동 | **예** | `DEPARTED`→`ARRIVED` **40.3 s**(35fb28a 70.3 s) |
| ⑤ 내려놓기 | **예** | `AUTH_OK` · `POUCH_PLACED` 134.47 · `CABINET_LOCKED` |
| ⑥ 복귀 | **예** | `DOCKED` 184.77 |

- 주행 속도 제어(최고 1.0 m/s, 근접 시 50%): `speed_governor` 줄은 `speed limit 50% (여유 모름)` 1개, **touch 0**.
- rtf 0.354 · loop_hz 20.96 · loop stall 5.
- 녹화·`/orders/status` 보고되지 않았다.

## 모듈 약통 QR 판독 불가 — 원인과 결정

| 항목 | 값 |
| --- | --- |
| 증상 | 모듈 보충 `container_refused … reason=unreadable` — C(35fb28a)·D(5cb6542)·E(94f19fb) 세 회차 모두 |
| 원인 | 선반 **가로보가 모듈 QR 면을 가린다**(작전 요약). 근거 원문·캡처는 보고되지 않았다 |
| 결정 | 모듈을 잡는 높이를 **+0.03 m**(작전 결정, 9/23). 수정 SHA 대기 |

## 같은 밤 확정 원인(작전)

| 원인 | 근거 |
| --- | --- |
| GPU 전력 80 W 상한 | reha-01 B `gpu.csv` 평균 71 W · 최대 78.5 W / 80 W |
| `joint_states` 수신 공백 0.67–1.13 s(wall) → M0609 waypoint 시한을 공백까지 세어 `grasp_pose` 실패로 적었다 | #553 `35fb28a` 커밋 본문(공백 동안 시한을 세지 않게 고침. 공백 자체는 그대로) |
| 참값 센서가 봉투의 **세계 속도**로 정지를 본다 → AMR 트레이에 실린 채 움직이는 봉투는 병상에서 "아직 움직인다"로 검출에서 빠진다(reha-01 A ⑤ 검출 0) | reha-01 A(`3b76030`) stage 로그, bed_a1 도착 뒤 마지막 줄: `pouch detection held order_id=ord-0001 speed=0.1056 limit=0.02 (아직 움직인다)`(#240 5794286395 회차). 코드: `pharmacy_stage.py` `speed > sensorlib.POUCH_STILL_SPEED`(0.02, `truth_sensors.py` 34행). **수정 SHA 대기**(시뮬통합) |

## 다음

- 원문(#240)을 받아 위 칸을 채운다.
