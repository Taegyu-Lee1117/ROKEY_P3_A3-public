# 실습12 — master02, UR5 받침대 수정(#324) 뒤 RC-2 재실행

| 항목 | 값 |
| --- | --- |
| 번호 | 실습12(작전 계획표) |
| 날짜·시각 | 2026-09-20 09:05 시작, 09:11:06 종료(KST) |
| 장소 | `master02`(IsaacSim07), **headless** |
| 돌린 사람 | 맥마클2(기동·중지), 기록(마2보조)-0920(읽기 전용 관측) |
| 출처 | master02 관측 세션(기록(마2보조)-0920) 보고. 원문은 `master02` `$HOME/markle_tmp/m2-rc2/rc2_obs_20260920T0911.md`(저장소 밖) |
| 기록 세션 | `master02` 를 직접 보지 않았다 |

## 목적

[실습11](practice-11.md) ④ 에서 드러난 P27(UR5 가 받침대가 아니라 원점에 선다)을 시뮬 수정 #324(SIM-9 2단계) 뒤에 다시 본다. 절차는 [L3 팔·인식 runbook](../runbooks/l3-arm-perception.md) 의 RC-2 이고 "먼저 볼 것" 네 줄은 #326 이 적은 것이다.

## 구성

| 부분 | 값 |
| --- | --- |
| 트리 | `/home/rokey/Dev/cobot3_ws/release/20260920-644ec0a`, sha `644ec0aa1e4d1404da05b54e2b15bfd3bc45b73f`. 커밋 안 한 변경 0(porcelain 0줄). #324(`55bae2f`)·#322(`13a2dfd`)·#326 포함. 기록 세션이 `644ec0a` 가 `main` 에 있는 것을 확인했다(#330 머지 커밋, 2026-09-19T23:48:34Z) |
| 빌드 | exit 0, 7 packages, 12.1 s |
| 자산 | M0609 `m0609_gripper.usd` sha256 `b4879c8319851a23828c562dc9dc4f5018ddfcbfde9b082c6ce5547eff19ebeb` |
| 원본 | `master02` `$HOME/markle_tmp/m2-rc2/`: `rc2.log`(1.2 MB), `rc2.typescript`+`rc2.timing`(`scriptreplay` 재생 가능), `build.log`, 관측 기록 `rc2_obs_20260920T0911.md` |
| 명령 | `pharmacy_stage.py --mode selfdemo --ur5 --loop 3 --duration 300 "${P3_ASSETS[@]}" --headless`. 런카드 원문에서 바꾼 인자는 없다(`--headless` 만 더했다) |
| 끝 | `[rc2] exit=0`. 종료 줄 `stop reason=duration updates=17690 wall_s=300.007 loop_hz=58.97 sim_s=294.833 rtf=0.983 dispensed=1 render_products=1 ur5=on`. 종료 뒤 프로세스 0개, VRAM 183 MiB(실행 전 182) |

## 관측 (기록(마2보조), master02)

### P27 은 해소됐다 — runbook "먼저 볼 것" 네 줄 모두 통과

| 볼 것 | 값 |
| --- | --- |
| prim 위치 쓰기 | `prim_translate set_ok=True composed_world=[3.2500, 0.5500, 0.4500]` |
| `pin_check` | readback = written |
| `ur5 ready` | `base_pose=[3.2500, 0.5500, 0.4500]` |
| `tcp_source` | `difference_m=0.0000`, `tool0_from_pedestal_m=0.839`(기준 1.2 m 아래) |
| `base_frame_mismatch`·`pin_failed` | **0줄** |
| 준비 단계 | `step=… ok` 10개 모두 ok. `FAILED`·`ERROR`·`Traceback`·`physics_view` 0줄 |

9/20 1·2회차(실습11 ④)의 원점 결함과 `ik_failed` 195줄은 재현되지 않았다.

### 집기는 여전히 실패 — 실패 모양이 바뀌었다

| 항목 | 값 |
| --- | --- |
| `suction on` | 0 |
| `suction miss` | 22 |
| `TIMEOUT` | 29 |
| `ik_failed` | 1(실습11 ④ 는 195·278) |
| `placed` | 5회 모두 `in_slot=False` |
| `off_belt` | 0줄 |
| `placed` pouch 좌표 | 매회 벨트 위 그대로(z 0.7550 고정) |
| `off_belt` | 0줄. `belt note=` 는 `stop_belt` 1줄뿐, `dispensed=1`. 벨트 점유가 안 풀려 `ur5 deck full slots=5; parking carried pouches []` |
| 접촉 | `contact` 4133줄 가운데 UR5·Belt·Pouch 가 든 줄 **0개**. UR5 가 봉투에 닿은 적이 없다 |

첫 실패와 그 앞(`rc2.log` 줄 번호):

```text
651 ur5 pick order_id=ord-0001 pick=[2.8055, 0.9926, 0.7550] deck_slot=1
652 ur5 phase=above_pouch target=[2.8055, 0.9926, 0.8200] steps=447 tcp=[4.0672, 0.7415, 0.4439]
923 ur5 TIMEOUT phase=above_pouch error_m=0.0647
925 ur5 phase=touch target=[2.8055, 0.9926, 0.7600] steps=30 tcp=[2.8535, 1.0359, 0.8202]
973 ur5 TIMEOUT phase=touch error_m=0.0715
982 ur5 phase=suck  target=[2.8055, 0.9926, 0.7600] suction=on steps=60 tcp=[2.8602, 1.0379, 0.7678]
983 ur5 suction miss distance=0.0717 limit=0.04
```

- 축 분해(뺄셈): `above_pouch` Δ=[+0.0480, +0.0433, +0.0002], `touch` Δ=[+0.0547, +0.0453, +0.0078]. **z 는 사실상 0 이고 오차가 x·y 평면에만 있다.**
- 2바퀴째부터 `above_pouch` 는 시작 tcp 가 `ur5_ready=[3.05, 0.55, 1.0]` 와 같고 `steps=179`, `error_m` 0.2906·0.2923·0.2925·0.2941·0.2307 로 반복한다.
- `reached` 로 끝난 phase 는 suck·drop·ready 셋인데 suck·drop 은 `kind=hold` 라 제자리에서 시한을 채운 것이고, 진짜 도달은 `ready`(`error_m=0.0005`) 하나다.

캡처·녹화: 없다. **왜 없는가**: headless 로 돌려 화면이 없고, 관측 세션은 읽기 전용이라 뷰포트를 띄우지 않는다. 대신 `rc2.typescript`+`rc2.timing` 이 있어 `scriptreplay` 로 터미널을 재생할 수 있다(`master02` 로컬).

## 해석 (관측 세션, 미검증)

- 받침대 고정(핀) 문제는 해소됐고, 실패 모드가 IK 도달 범위 문제에서 **TCP 수렴 실패**로 바뀌었다. [L3 팔·인식 runbook](../runbooks/l3-arm-perception.md) RC-2 표의 "#324 뒤 재실행 대기" 칸이 채워졌다.
- 가설 1: `ur5_tcp_offset=[0, 0, 0]` 인데 `end_link=flange`·`ik_frame=tool0(lula)`·`end_to_tool=known` 이다. flange 와 tool0 사이 상수 오프셋이 안 들어갔다면 IK 목표와 실제 TCP 가 일정한 상수만큼 어긋난다. 잔차가 phase·바퀴와 무관하게 0.065-0.072 m 로 일정하고 z 가 0 인 것이 이것과 맞는다.
- 가설 2: 이와 별개로 `steps > 300`(= `phase_timeout_s` 5.0 × 60 Hz)인 phase 는 보간이 구조적으로 시한 안에 못 끝난다(`above_pouch` 447·`above_slot` 332 는 TIMEOUT, `ready` 129 는 성공).
- 가설 3: 둘은 원인이 다르다. 1 을 고쳐도 큰 이동 phase 는 여전히 시한에 걸릴 것으로 본다.

## 확인하지 않은 것 (관측 세션)

- `ros json topics pub=` 목록: selfdemo 라 해당 없음.
- `error_m` 허용치 기준: runbook 도 미확정이다.
- UR5 중간 궤적: 스테이지에 주기적 tcp 로그가 없어 못 봤다. UR5 는 phase 시작·종료 줄에서만 tcp 를 찍는다. 시뮬 쪽 개선 요청으로 올렸다.

## 문제

| P | 내용 | 출처 | 담당 | PR |
| --- | --- | --- | --- | --- |
| P27 | UR5 가 받침대가 아니라 원점에 선다 | 실습11 ④ | 시뮬 | 진단 #322(머지), 수정 #324(머지). **실습12 에서 해소 확인** |
| P29 | UR5 가 받침대에 선 뒤에도 벨트 끝 집기가 0/5 다. `above_pouch` 에서 TCP 가 수렴하지 않는다(`TIMEOUT` 29, `error_m` 0.0647, `suction miss` 22) | 기록(마2보조) 실습12 | 시뮬·비전 | 아직 없음 |

## 다음 실습에서 확인할 것

- P29: `above_pouch` 수렴 실패의 원인(도달 범위인지, 수렴 조건인지, 흡착 위치인지).
- P29 가설 1·2 를 가르는 값(시뮬·비전이 다음 회차 인자를 정한다).
