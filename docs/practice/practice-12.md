# 실습12 — master02, UR5 받침대 수정(#324) 뒤 RC-2 재실행

| 항목 | 값 |
| --- | --- |
| 번호 | 실습12(작전 계획표). 아래 12c 는 같은 목적의 재실행이다 |
| 날짜·시각 | 2026-09-20. 3회차 09:05-09:11:06, 12c 09:27-09:32:21(KST) |
| 장소 | `master02`(IsaacSim07), **headless** |
| 돌린 사람 | 맥마클2(기동·중지), 기록(마2보조)-0920(읽기 전용 관측) |
| 출처 | master02 관측 세션(기록(마2보조)-0920) 보고. 원문은 `master02` `$HOME/markle_tmp/m2-rc2/rc2_obs_20260920T0911.md`(저장소 밖) |
| 기록 세션 | `master02` 를 직접 보지 않았다 |

## 목적

P27 을 수정 #324(SIM-9 2단계) 뒤에 다시 본다. UR5 가 받침대가 아니라 원점에 서는 문제이고, [실습11](practice-11.md) ④ 에서 드러났다.

절차는 [L3 팔·인식 runbook](../runbooks/l3-arm-perception.md) 의 RC-2 다. "먼저 볼 것" 네 줄은 #326 이 적었다.

## 구성

| 부분 | 값 |
| --- | --- |
| 트리 | HEAD `644ec0a`. 커밋 안 한 변경 0. #324 가 들어 있다 |
| 트리 확인 | 워크트리 `/home/rokey/Dev/cobot3_ws/release/20260920-644ec0a`, sha `644ec0aa1e4d1404da05b54e2b15bfd3bc45b73f`. #322(`13a2dfd`)·#326 도 포함. `644ec0a` 는 `main` 에 있다(#330 머지 커밋, 2026-09-19T23:48:34Z) |
| 빌드 | exit 0, 7 packages, 12.1 s |
| 자산 | M0609 `m0609_gripper.usd` sha256 `b4879c8319851a23828c562dc9dc4f5018ddfcbfde9b082c6ce5547eff19ebeb` |
| 원본 | `master02` `$HOME/markle_tmp/m2-rc2/`: `rc2.log`(1.2 MB), `rc2.typescript`+`rc2.timing`(`scriptreplay` 재생 가능), `build.log`, 관측 기록 `rc2_obs_20260920T0911.md` |
| 명령 | `pharmacy_stage.py --mode selfdemo --ur5 --loop 3 --duration 300 "${P3_ASSETS[@]}" --headless`. 런카드 원문에서 바꾼 인자는 없다(`--headless` 만 더했다) |
| 끝 | `exit=0`, `dispensed=1`, `rtf=0.983` |
| 종료 줄 | `stop reason=duration updates=17690 wall_s=300.007 loop_hz=58.97 sim_s=294.833 rtf=0.983 dispensed=1 render_products=1 ur5=on`. 종료 뒤 프로세스 0개, VRAM 183 MiB(실행 전 182) |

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

캡처·녹화: 없다. **왜 없는가**: `--headless` 로 돌아 화면이 없다. 실행 세션의 Isaac 셸이 `env -i` 라 `DISPLAY` 가 없어 창을 띄울 수 없었다. 관측 세션은 읽기 전용이라 별도 뷰포트를 띄우지 않았다. 대신 `rc2.typescript`+`rc2.timing` 이 있어 `scriptreplay` 로 터미널을 재생할 수 있다(`master02` 로컬).

## 12c — 진단 인자(#346)로 재실행

| 항목 | 값 |
| --- | --- |
| 트리 | `release/20260920-eba5351`(sha `eba53519faad997e36cb0c54ea3a725e5a42ea29`, #346 머지). 위 3회차의 `644ec0a` 와 **다른 트리**다. porcelain 0줄, 재빌드 exit 0, 7 packages 11.8 s |
| 명령 | `--mode selfdemo --ur5 --loop 3 --duration 300 --ur5-contact-log --headless` |
| 런카드에서 바꾼 것 | 둘. `--ur5-contact-log`(#346 진단 인자, 기본 꺼짐, 작전 승인으로 켬. 로그만 늘고 동작은 그대로), `--headless` |
| 시각·도메인 | 09:27:12-09:32:23, `ROS_DOMAIN_ID=117` |
| 끝 | `exit 0`. `stop reason=duration updates=17695 wall_s=300.007 loop_hz=58.98 sim_s=294.917 rtf=0.983 dispensed=1 render_products=1 ur5=on contact_watch=on` |

관측:

- 핀 검사 네 줄은 3회차와 같다(`pin_failed`·`base_frame_mismatch` 0줄, `tcp_source difference_m=0.0000`).
- **결과가 3회차와 똑같이 재현된다.** `suction on` 0, `suction miss` 22, `TIMEOUT` 29, `ik_failed` 1, `placed` 5(모두 `in_slot=False`)로 개수가 같고, `placed` 의 `sim_time` 도 70.783·124.833·179.500·235.117·277.683 으로 소수점까지 같다. pouch 좌표도 같다. #346 은 진단만 더했고 동작은 바꾸지 않았다.
- **`ur5 ik_check` 29줄이 모두 `solved=True`** 다. IK 는 매번 해를 찾는다.
- 남는 것은 명령 관절각과 실제 관절각의 차이(`max_joint_diff_rad`)다. worst 관절은 shoulder_lift 23건, shoulder_pan 6건이고 손목 3축은 한 번도 worst 가 아니다.
- TCP 잔차가 관절 부족분과 맞는다(관측 세션 계산, 받침대에서 목표까지 반지름 0.627 m): `above_pouch` 0.1032 rad × 0.627 = 0.0647 m(보고된 `error_m` 0.0647), `touch` 0.1143 × 0.627 = 0.0717(보고 0.0715), `lift` 0.1034 × 0.627 = 0.0649(보고 0.0648).
- 부족분은 두 크기로 갈린다. 작은 것 0.085-0.114 rad(5 s 를 다 써도 줄지 않는 정상상태 오차), 큰 것 0.92-1.57 rad(`shoulder_pan want 4.0240 have 2.4580` 처럼 90° 넘게 요구. 관절 한계는 넘지 않는다).

- **UR5 링크 접촉이 처음 관측됐다**(`--ur5-contact-log`). touch 183건이다: forearm↔`Belt/Surface` 54(최대 impulse 40.52), upper_arm↔`DeckSlot3WallYPlus` 21, upper_arm↔`DeckSlot4WallYPlus` 18(19.32), upper_arm↔`Room/Wall_belt_before` 15(34.37), forearm↔`Wall_belt_above` 8, upper_arm↔`Pedestal` 3(17.95, sim 11.383 부터 `sep=-0.0000`). UR5↔UR5 는 0건이다.

- **`TIMEOUT` 29개는 전부 접촉이 있다. `reached` 8개는 전부 접촉이 없다.** `kind=tcp` phase 37개, 예외는 없다(기록(마2보조) 대조).
  - 셈: TIMEOUT 쪽은 phase 당 touch 3-13건, reached 8개는 ready 6 + 5바퀴 deck 3 이고 전부 0건이다.
- **`forearm_link` 가 벨트 끝 모서리에 걸린다.** 2-5바퀴 touch phase 의 첫 접촉이 매번 같은 점이다: `at=[2.950, 0.875, 0.714]`, 상대는 `Belt/Surface`.
  - 근거: impulse 39.65·39.47·39.46·40.52. 벨트 기하(`belt_start=(1.35, 1.0, 0.75) length=1.6 width=0.25 thickness=0.1`)로 보면 x 2.95 는 벨트 먼 끝, y 0.875 는 UR5 쪽 가장자리, z 는 슬래브 안이다.
- 1바퀴 deck 쪽은 `Wall_belt_before`(upper_arm·wrist_2·wrist_3, 최대 34.37), 2-4바퀴 deck 쪽은 상판 칸 벽(`DeckSlot2-4 Wall*`), 6바퀴 벨트 쪽은 `Wall_belt_above` 다.
- 접촉 건수는 2 s 스로틀 때문에 하한이다.

해석(미검증): IK 는 풀리는데 관절이 그 해에 못 간다. 같은 회차에 환경 접촉이 관측됐다. 구동력이 모자란 것인지 기하로 막힌 것인지는 아직 갈리지 않았다. 위 phase×접촉 대조는 물리적 막힘 쪽 그림과 맞는다. 실습12d(`--ur5-base 3.25 0.55 0.80` 한 개만 바꾼다, 시뮬·비전 합의)로 가른다. `--phase-timeout-s`·`--ur5-tcp-speed` 변경은 뒤로 미뤘다. 정상상태 오차와 큰 이동의 시한 초과도 원인이 다를 수 있다.

캡처·녹화: 없다. **왜 없는가**: `--headless` 로 돌아 화면이 없다. `master02` 에 계정 `rokey` 가 쓸 수 있는 X 디스플레이가 없기 때문이다(`:0` 은 gdm 소유 로그인 화면, 03:00 부팅 뒤 데스크톱 로그인 이력 없음, GDM 자동 로그인 미설정(12c 시점. `master02` 는 10:23 에 적용됐다), Xvfb·VNC 계열 미설치. 관측 세션 확인). 대체 증거로 `rc2c.log` 와 터미널 녹화 `rc2c.typescript`+`rc2c.timing` 을 남겼다(`scriptreplay -t rc2c.timing rc2c.typescript` 로 재생). 재범이 로그인하면 같은 명령을 창 모드로 한 번 더 돌려 영상을 채우기로 했다(작전·맥마클2).

## 12d·12e — 받침대를 옮기고, ready 까지 올려 본 재실행

기록(마2보조) 관측, `master02`. 기준 로그 `$HOME/markle_tmp/m2-rc2e/rc2e.log`, 자원 표본 60 s 주기.

| 회차 | 바꾼 인자 | 화면 | 시각 |
| --- | --- | --- | --- |
| 12c | (없음, 진단 인자 #346 만) | 헤드리스 | 09:27-09:32 |
| 12d | `--ur5-base 3.25 0.55 0.80` | 헤드리스 | 10:26-10:30 |
| 12d-v | 12d 와 같은 인자 | 창 모드 | 10:34-10:36 |
| 12e | 12d + `--ur5-ready 3.05 0.55 1.35` | 헤드리스 | 11:06:57-11:12, `--duration 300` |

### 12d 단독 기록 — 받침대만 올렸다

- 트리 `$HOME/Dev/cobot3_ws/release/20260920-eba5351`, sha `eba53519faad997e36cb0c54ea3a725e5a42ea29`(#346). 12c 와 같은 트리, 재빌드 없음. `ROS_DOMAIN_ID=118`, M0609 `$HOME/cobot3_ws/isaacpjt/M0609`.
- 명령: `--mode selfdemo --ur5 --loop 3 --duration 300 --ur5-contact-log --ur5-base "3.25 0.55 0.80" --headless`
- **런카드 RC-2 원문에서 바꾼 것 3개**: `--ur5-contact-log`(#346 진단, 작전 승인), `--ur5-base "3.25 0.55 0.80"`(**동작 인자 1개 변경, 작전 승인**. z 0.45 → 0.80), `--headless`. 스크립트 주석에도 같은 문장이 적혀 있다.
- 10:25:31 시작 - 10:30:42 종료. 종료 줄 `stop reason=duration updates=17930 wall_s=300.012 loop_hz=59.76 sim_s=298.833 rtf=0.996 dispensed=1 render_products=1 ur5=on pick_notices_ignored_ur5=0 gripper_bool_ignored=0 contact_watch=on`
- 핀 1-4 통과: `prim_translate set_ok=True composed_world=[3.2500, 0.5500, 0.8000]`, `tcp_source difference_m=0.0000 tool0_from_pedestal_m=0.839`, `base_frame_mismatch` 0줄.
- 개수: `suction on` **0**, `suction miss` 16, `TIMEOUT` 29, `ik_failed` **0**, `placed` 4(`in_slot=True` 0), `off_belt` 0. `ik_check` 29줄 전부 `solved=True`.

**실패 모양이 12c 와 다르다.**

| | 12c | 12d |
| --- | --- | --- |
| `ready` phase | 5회 전부 도달 | **4회 전부 TIMEOUT**(0.0676·0.0677·0.1100·0.1006) |
| `upper_arm`↔`Deck/DeckSlot*` | 80건 | **0건** |
| `upper_arm`↔`Pedestal` | 3건(최대 17.95) | **65건(최대 161.94)** |
| `upper_arm`↔`Wall_belt_before` | 15건(34.37) | **65건(150.45)** |
| touch 합계 / 최대 impulse | 183 / 40.52 | 197 / **161.94**(9배) |
| elbow 부호 뒤집힘 | 0건 | **4건**(deck 쪽 `lower` 3, `above_slot` 1) |
| `max_joint_diff_rad` | 0.0848-1.5666 | 0.3327-3.2772 |
| worst 1위 빈도 | shoulder_lift 23, pan 6 | shoulder_lift 20, pan 6, **elbow 3** |

- `ready` 가 전부 실패한 것은 **인자 교란이다**: `--ur5-ready` 가 월드 절대 좌표라 base 를 올리자 base→ready 거리가 0.585 → 0.283 m 로 같이 줄었다(작전 분석). 12e 가 ready 를 함께 올려 이 교란을 가린다.
- phase × touch: `kind=tcp` 29개가 전부 TIMEOUT 이고 전부 touch>0 이다. **도달한 tcp phase 가 0개라 상관의 한쪽만 확인된다.**

캡처·녹화: 12d 본 회차는 **없다**(`--headless`). 다만 직후 **12d-v**(10:34-10:36)가 실화면 창 모드로 같은 인자를 돌려 `$HOME/markle_tmp/m2-rc2dv/` 에 `rc2dv.mp4` 와 캡처 2장(`p12dv-live-103604.png`, `p12dv-live-103608.png`, 각 1440×900)을 남겼다. 관측 세션이 UR5 영역을 4배 확대해 본 묘사: 상완이 받침대 윗면에 얹힌 것이 아니라, **어깨가 받침대 위에서 뒤로 꺾여 팔꿈치가 뒤편 벽에 거의 닿은 Z 자 자세**이고 상완-어깨 이음부가 받침대 모서리와 벽 사이 틈에 낀 모양이다. **다만 이 뷰로는 "윗면에 닿음" 과 "모서리에 끼임" 을 가르지 못한다**(뷰가 멀고 위에서 비스듬하다). 받침대 옆·수평 근접 캡처를 다음 창 모드 회차에 지시해 뒀다(작전).

산출물(`$HOME/markle_tmp/m2-rc2d/`, sha256 앞 16자): `rc2d.log` 1,477,788 B `dc2c3b509d8b0fa5`, `rc2d.timing` 69,776 B `c52c4bbdb0620eed`, `rc2d.typescript` 1,484,622 B `0a93c04e3c766c35`, `run_rc2d.sh` 1,189 B `79c8f1444bedae75`. 저장소에는 넣지 않는다(크기). 전체 sha256 의 정본은 `master02` 의 `$HOME/markle_tmp/inventory-20260920.txt` 다(회차별 절, 파일 항목 55개, 7,627 B. **2026-09-20T12:46:24+09:00 시점 sha256 `621bca0d…b886`. 오후 회차가 붙으면 갱신된다**). 기록(마2보조)이 12d 네 파일을 따로 계산해 인벤토리 값과 일치함을 확인했다. `master02` 의 `$HOME` 은 `/home/rokey` 이고 심볼릭 링크가 아니다(같은 확인).

**ready 를 같이 올려도 elbow 부호 뒤집힘은 그대로다.** `ik_check` 에서 `want` 와 `have` 의 부호가 반대인 항목이 12d·12e 모두 4건이고, **바퀴·phase 까지 같은 자리**에서 난다.

| 바퀴·phase | 12d want → have (diff) | 12e want → have (diff) |
| --- | --- | --- |
| 1바퀴 `lower` | +0.9177 → -1.7806 (+2.6984) | +0.9177 → -1.7806 (+2.6984) |
| 2바퀴 `lower` | +1.1675 → -1.6408 (+2.8083) | +1.1676 → -1.6138 (+2.7814) |
| 3바퀴 `above_slot` | +1.5468 → -1.7303 (+3.2772) | +1.5467 → -1.7478 (+3.2945) |
| 3바퀴 `lower` | +1.2048 → -1.0119 (+2.2167) | +1.2046 → -1.0155 (+2.2201) |

- `want` 가 소수점 3자리까지 같다. 4건 모두 `want` 양수 · `have` 음수이고 **전부 deck 쪽 phase** 다. **ready 자세 교란을 걷어내도 남는다.**
- 12c 는 elbow 항목 16건 전부 `want` 와 `have` 가 같고(`diff ±0.0000`) 뒤집힘이 0건이다. 받침대를 옮긴 뒤에만 나온다.
- **elbow `have` 가 양수인 경우는 12c·12d·12e 통틀어 0건**이다(12e 범위 -1.9388 에서 -1.0155).
- 셈의 한계: `worst[...]` 는 상위 3개 관절만 찍으므로 elbow 가 4위 이하였던 줄은 빠진다(elbow 등장 12c 16회, 12d 20회, 12e 13회).

### `ready` phase 는 부분 회복했고, 걸리는 관절이 바뀌었다

| 회차 | 바퀴 | `ready` 도달 |
| --- | --- | --- |
| 12c | 5바퀴 완주 + 6바퀴 중단 | 5/5 |
| 12d | 4바퀴 | 0/4 |
| 12e | 3바퀴 완주 + 4바퀴 중단 | 1/3 |

12e 의 시도가 3회인 것은 **바퀴 수 때문**이다. `ur5 pick` 은 4회 있었고 4바퀴째가 `lift` 까지 가다가 `--duration 300` 으로 끊겼다. 중간에 죽거나 건너뛴 것이 아니다.

```
1바퀴 ready TIMEOUT 0.3881  maxΔ=1.4011
  worst[wrist_3_joint: want 0.9937 have 2.3948 diff -1.4011, wrist_1_joint: want 0.7484 have -0.5078 diff +1.2562, shoulder_lift_joint: want -0.6450 have 0.2872 diff -0.9322]
2바퀴 ready TIMEOUT 0.3938  maxΔ=1.5377
  worst[wrist_3_joint: want 0.9933 have 2.5310 diff -1.5377, wrist_1_joint: want 0.7477 have -0.3854 diff +1.1331, shoulder_lift_joint: want -0.6450 have 0.2878 diff -0.9328]
3바퀴 ready reached 0.0005   (도달했으므로 ik_check 줄 없음)
```

실패한 두 번은 1위가 `wrist_3_joint` 다. 12c·12d 에서 worst 1위로 거의 안 나오던 관절이다(12c 빈도 shoulder_lift 23·pan 6, 12d shoulder_lift 20·pan 6·elbow 3). **ready 를 올리자 어깨 대신 손목이 걸린다.**

### phase × 접촉 대조는 세 회차 모두 예외가 없다

| 회차 | 전체 phase | `kind=tcp` (TIMEOUT / reached) | `kind=hold` | 예외 |
| --- | --- | --- | --- | --- |
| 12c | 48 | 37 (29 / 8) | 11 | 0건 |
| 12d | 37 | 29 (29 / 0) | 8 | 0건 |
| 12e | 30 | 23 (22 / 1) | 7 | 0건 |

`kind=tcp` phase 에서 TIMEOUT 이면 touch>0, 도달했으면 touch=0 이다. 다만 **12d 는 도달한 tcp phase 가 0개라 한쪽만 확인됐다.** 12e 의 도달 1건은 3바퀴 `ready`(touch 0건)다. 접촉 건수는 쌍마다 2 s 스로틀이 걸려 있어 하한이다.

### 12e 만 느리다 — 사람이 띄운 GUI 때문은 아니다

| 회차 | 시각 | GPU util | VRAM | Isaac RSS | load1 | rtf / loop_hz |
| --- | --- | --- | --- | --- | --- | --- |
| 12c | 09:27-09:32 | 14-45 % | 2329 MiB | 4.8 GB | 2.5-5.4 | 0.983 / 58.98 |
| 12d | 10:26-10:30 | 45-54 % | 2400 MiB | 4.8 GB | 2.8-5.4 | 0.996 / 59.76 |
| 12e | 11:07-11:11 | 100 %(표본 5개 전부) | 2855 MiB | 4.8 GB | 3.5-4.5 | 0.788 / 47.27 |

- **사람이 띄운 Isaac GUI 와는 겹치지 않는다(확정).** 12e 는 11:06:57 시작(`rc2e.typescript` 첫 줄) - 11:12 종료(`rc2e.log` mtime)이고, 사람의 Isaac 은 12:33:34 에 처음 나타난다(자원 표본에서 `isaac_rss` 0.01 → 5.30 GB). 그 사이 구간은 `isaac_rss 0.01` 로 Isaac 이 하나도 떠 있지 않았다. 두 사건은 1시간 21분 떨어져 있다.
- 남는 관측: **12e 구간에만 GPU 가 100 % 로 포화**됐다. 또 10:23:43 에 자동 로그인으로 `rokey` 데스크톱 세션이 올라온 뒤(적용 경위는 [실습15](practice-15.md)) 유휴 GPU 부하가 0 %(09:26, 183 MiB)에서 25-30 %(11:06, 194 MiB)로 상시 올라갔다. 다만 12d 도 그 뒤에 돌았는데 rtf 0.996 이므로 데스크톱만으로는 설명되지 않는다. **원인은 조사 중이고 맥마클2·작전 몫이다.**

캡처·녹화: **12e 는 없다.** **왜 없는가**: `--headless` 로 돌았고(`"headless": true`, `"view": "none"`, `"livestream": false`) Xvfb 도 걸지 않았다(`run_rc2e.sh` 에 `DISPLAY`·Xvfb 줄 0건). 이 시점에는 실화면 창 모드가 이미 가능했으므로 **기술적 제약이 아니다** — 바로 앞 12d-v(10:34-10:36)가 창 모드로 돌아 `rc2dv.mp4` 와 캡처 2장을 남겼다. 12c·12d 와 `render_products`·`loop_hz`·`rtf` 를 나란히 놓으려고 헤드리스를 유지한 것으로 보이나, 회차 의도는 실행 세션에 확인이 필요하다. 대체 증거는 `rc2e.log` 와 터미널 녹화 `rc2e.typescript`+`rc2e.timing` 이다(`scriptreplay -t rc2e.timing rc2e.typescript`).

## 해석과 그 철회 (관측 세션)

- 받침대 고정(핀) 문제는 해소됐고, 실패 모드가 IK 도달 범위 문제에서 **TCP 수렴 실패**로 바뀌었다. [L3 팔·인식 runbook](../runbooks/l3-arm-perception.md) RC-2 표의 "#324 뒤 재실행 대기" 칸이 채워졌다.
- 관측 세션이 처음 올린 가설 둘(flange 와 tool0 사이 상수 오프셋 누락, `steps > 300` 이면 보간이 시한을 못 넘김)은 **본인이 철회했다.** 반례가 나왔다: 5바퀴째에 deck 쪽 phase 4개가 `error_m` 0.0001-0.0014 로 모두 도달했고(상수 오프셋이면 그럴 수 없다), `steps=359` 성공과 `steps=30` 실패가 함께 있다.
- 철회 뒤 남는 사실: 벨트 쪽 phase 4개는 6바퀴 모두 실패, deck 쪽은 바퀴마다 좋아져 5바퀴째에 모두 성공, `ready` 는 6바퀴 모두 성공이다. 바퀴별 표는 관측 세션이 작전에 보냈다.

## 확인하지 않은 것 (관측 세션)

- `ros json topics pub=` 목록: selfdemo 라 해당 없음.
- `error_m` 허용치 기준: runbook 도 미확정이다.
- UR5 중간 궤적: 스테이지에 주기적 tcp 로그가 없어 못 봤다. UR5 는 phase 시작·종료 줄에서만 tcp 를 찍는다. 시뮬 쪽 개선 요청으로 올렸다.

## 문제

| P | 내용 | 출처 | 담당 | PR |
| --- | --- | --- | --- | --- |
| P27 | UR5 가 받침대가 아니라 원점에 선다 | 실습11 ④ | 시뮬 | 진단 #322(머지), 수정 #324(머지). **실습12 에서 해소 확인** |
| P29 | UR5 가 받침대에 선 뒤에도 벨트 끝 집기가 0/5 다. IK 는 풀리고(`ik_check` 29줄 모두 `solved=True`) 관절이 명령값에 도달하지 못한다(worst 는 shoulder_lift·shoulder_pan). TCP 잔차 0.065-0.072 m 가 관절 부족분과 맞고, 같은 회차에 팔↔환경 접촉 183건이 찍혔다 | 기록(마2보조) 실습12·12c | 시뮬·비전 | 진단 #346(머지). 수정 아직 없음 |

## 다음 실습에서 확인할 것

- P29: `above_pouch` 수렴 실패의 원인(도달 범위인지, 수렴 조건인지, 흡착 위치인지).
- P29: 관절 추종이 왜 모자라는지(정상상태 오차와 큰 이동의 시한 초과가 같은 원인인지). 다음 회차 인자는 시뮬·비전이 정한다.
- 재범 로그인 뒤 창 모드 재실행으로 영상 채우기.
