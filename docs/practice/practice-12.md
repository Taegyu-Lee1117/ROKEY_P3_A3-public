# 실습12 — master02, UR5 받침대 수정(#324) 뒤 RC-2 재실행

| 항목 | 값 |
| --- | --- |
| 번호 | 실습12(작전 계획표) |
| 날짜·시각 | 2026-09-20. 3회차 09:11:06 종료(KST). 기동 시각은 보고 대기 |
| 장소 | `master02`(IsaacSim07), **headless** |
| 돌린 사람 | 맥마클2 |
| 출처 | master02 관측 세션(기록(마2보조)-0920) 보고. 원문은 `master02` `$HOME/markle_tmp/m2-rc2/rc2_obs_20260920T0911.md`(저장소 밖) |
| 기록 세션 | `master02` 를 직접 보지 않았다 |

## 목적

[실습11](practice-11.md) ④ 에서 드러난 P27(UR5 가 받침대가 아니라 원점에 선다)을 시뮬 수정 #324(SIM-9 2단계) 뒤에 다시 본다. 절차는 [L3 팔·인식 runbook](../runbooks/l3-arm-perception.md) 의 RC-2 이고 "먼저 볼 것" 네 줄은 #326 이 적은 것이다.

## 구성

| 부분 | 값 |
| --- | --- |
| 트리 | `release/20260920-644ec0a`(HEAD `644ec0a`). #324(`55bae2f`)·#322(`13a2dfd`)·#326 이 들어 있다. 기록 세션이 `644ec0a` 가 `main` 에 있는 것을 확인했다(#330 머지 커밋, 2026-09-19T23:48:34Z) |
| 명령 | `pharmacy_stage.py --mode selfdemo --ur5 --loop 3 --duration 300 --headless`. 인자는 하나도 바꾸지 않았다 |
| 끝 | `exit 0`, 종료 줄 `rtf=0.983 loop_hz=58.97`, `dispensed=1` |

## 관측 (기록(마2보조), master02)

### P27 은 해소됐다 — runbook "먼저 볼 것" 네 줄 모두 통과

| 볼 것 | 값 |
| --- | --- |
| prim 위치 쓰기 | `prim_translate set_ok=True composed_world=[3.2500, 0.5500, 0.4500]` |
| `pin_check` | readback = written |
| `ur5 ready` | `base_pose=[3.2500, 0.5500, 0.4500]` |
| `tcp_source` | `difference_m=0.0000`, `tool0_from_pedestal_m=0.839`(기준 1.2 m 아래) |
| `base_frame_mismatch` | **0줄** |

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
| 첫 실패 | `ur5 TIMEOUT phase=above_pouch error_m=0.0647`. 그 앞 줄 `phase=above_pouch … steps=447 tcp=[4.0672, 0.7415, 0.4439]` |

## 해석 (관측 세션)

- 받침대 고정(핀) 문제는 해소됐고, 실패 모드가 IK 도달 범위 문제에서 **TCP 수렴 실패**로 바뀌었다.
- [L3 팔·인식 runbook](../runbooks/l3-arm-perception.md) RC-2 표의 "#324 뒤 재실행 대기" 칸이 채워졌다.

## 문제

| P | 내용 | 출처 | 담당 | PR |
| --- | --- | --- | --- | --- |
| P27 | UR5 가 받침대가 아니라 원점에 선다 | 실습11 ④ | 시뮬 | 진단 #322(머지), 수정 #324(머지). **실습12 에서 해소 확인** |
| P29 | UR5 가 받침대에 선 뒤에도 벨트 끝 집기가 0/5 다. `above_pouch` 에서 TCP 가 수렴하지 않는다(`TIMEOUT` 29, `error_m` 0.0647, `suction miss` 22) | 기록(마2보조) 실습12 | 시뮬·비전 | 아직 없음 |

## 다음 실습에서 확인할 것

- P29: `above_pouch` 수렴 실패의 원인(도달 범위인지, 수렴 조건인지, 흡착 위치인지).
- 기동 시각과 run 목록(보고 대기).
