# 실습15 — master02, 벨트 관측 opt-in 토픽 확인(RC-3a)

| 항목 | 값 |
| --- | --- |
| 번호 | 실습15(작전 계획표). 실습14(재범 화면 버튼 리허설)는 아직 하지 않았다 |
| 날짜·시각 | 2026-09-20 09:17:17-09:20(KST) |
| 장소 | `master02`(IsaacSim07), 도메인 117, **headless** |
| 돌린 사람 | 맥마클2(기동·중지), 기록(마2보조)-0920(읽기 전용 관측) |
| 출처 | 기록(마2보조) 보고(기록 세션이 직접 받음) |
| 원본 | `master02` `$HOME/markle_tmp/m2-rc3/`: `rc3a.log`(1.1 MB), `rc3a.typescript`+`rc3a.timing`, 스크립트 `run_rc3a.sh` |
| 기록 세션 | `master02` 를 직접 보지 않았다 |

## 목적

[L3 sim·컨베이어 runbook](../runbooks/l3-sim-conveyor.md) 의 RC-3 3a. 벨트 관측 opt-in 을 켰을 때 Isaac JSON 토픽 목록이 런카드 기대대로 바뀌는지 본다.

## 구성

| 부분 | 값 |
| --- | --- |
| 트리 | `release/20260920-644ec0a`. [실습12](practice-12.md) 3회차와 같은 트리이고 재빌드하지 않았다(12c 의 `eba5351` 과는 다르다) |
| 명령 | `--preset demo-ros-refill-v2 --belt-observation --belt-fail-closed --order-pool <repo>/src/rokey_p3_orchestrator/config/order_pool.yaml "${P3_ASSETS[@]}" --headless` |
| 런카드에서 바꾼 것 | 하나(`--headless`). 그 밖은 원문·기본값이고 `--gripper-command-seq`(3b)·`observation_guard`·ArmClearance 는 켜지 않았다(작전 지시) |
| 설정 확인 | `belt_observation=true`, `belt_fail_closed=true`, `ur5=false`, `mode=ros`, `scene=v2`, `view=overview`, `duration=0.0`, `loop=0`, `belt_presurface=false`, `gripper_command_seq=false` |
| 끝 | `stop reason=sigint updates=11127 wall_s=188.000 loop_hz=59.19 sim_s=185.450 rtf=0.986 dispensed=0 render_products=0 ur5=off contact_watch=on`. 런카드 원문에 `--duration` 이 없어 SIGINT 로 내렸다 |

## 관측 (기록(마2보조))

판정 줄은 **통과**다. 런카드 기대값("`ros json topics pub=` 에 `/isaac/pharmacy/belt_observation` 이 더해진다")과 맞는다.

```text
ros json topics pub=['/isaac/events', '/isaac/pharmacy/belt', '/isaac/pharmacy/belt_observation',
                     '/isaac/pharmacy/dispense_response', '/isaac/sim/reset_response']
sub=['/isaac/pharmacy/dispense_request', '/isaac/pharmacy/pick_notice', '/isaac/sim/reset_request']
```

- RC-1 의 기본 네 개에 `belt_observation` 하나만 더해졌고 새는 토픽은 없다.
- 준비 단계 `step=… ok` 여섯(build_room, build_rail_and_mount_robot, create_conveyor_belt, create_pouch_pool, world_reset, articulation_ready) 모두 ok. `FAILED`·`ERROR`·`Traceback` 0줄.
- 그 밖의 준비 줄: `scene base_usd=-`(병원 씬 없음, 기대대로), `room scene=v2 shelves=4 cells=16 kinds=['cylinder','module']`, `refill_ros on scene=v2 canisters=16`, `refill_ros inventory present=16/16 last_release=None`, `viewport view=overview scene=v2 eye=[0, -2.53, 2.17] target=[0, 0.75, 1.10]`, `belt body=xform presurface=False requested_speed=0.15`.

### 이 회차로는 못 보는 것

1. **`dispensed=0` 이고 `belt note=` 줄이 하나도 없다.** `mode=ros` 라 스테이지는 ROS 로 오는 `dispense_request` 를 기다리는데, 이 회차는 스테이지만 띄우고 스택을 붙이지 않았다. 그래서 배출이 일어나지 않았고 **`belt_observation` 에 실제 관측이 흐르는지는 확인되지 않았다.** 증명된 것은 "토픽이 광고된다" 까지다. 런카드 3a 가 정한 범위("여기서는 Isaac JSON 토픽만 본다")와는 맞는다.
2. **`--belt-fail-closed` 단독 효과가 분리되지 않는다.** 런카드가 두 인자를 한 명령에 두기 때문이다. `belt note=pouch_lost` 는 0줄인데 배출이 없었으므로 "fail-closed 가 정상" 의 근거가 되지 못한다.
3. **대조 회차가 없다.** opt-in 을 끈 같은 구성이 없어 비교 기준이 런카드 기대값뿐이다(실습12 는 `--mode selfdemo` 라 preset 이 달라 대조가 안 된다).

셋은 실습15b 의 A/B 회차가 메운다(A = opt-in 켜고 스택 붙임, B = opt-in 빼고 같은 구성). 15b 회차 A 는 09:40 에 트리 `eba5351`, 도메인 118 로 시작했다.

## 캡처·녹화

없다. **왜 없는가**: `--headless` 로 돌았고, 그 시점 `master02` 에는 계정 `rokey` 가 쓸 수 있는 X 디스플레이가 없었다([실습12](practice-12.md) 12c 의 확인 항목과 같다). preset `demo-ros-refill-v2` 가 `view=overview` 를 설정하므로(로그에 `viewport view=overview` 가 찍혔다) **창 모드였다면 이 뷰로 화면이 남았을 회차**다.

시점 주의: 9/20 09:3x 에 재범이 `Xvfb` 를 설치했다(`/usr/bin/Xvfb`, 맥마클2 보고). 그 뒤 회차부터는 로그인 없이도 가상 디스플레이로 창 모드 녹화가 된다. 실습12·15·12c 의 "영상 없음" 사유는 설치 전 것이라 그대로 유효하다.

대체 증거: `rc3a.log`, `scriptreplay -t rc3a.timing rc3a.typescript`.

## 문제

이 회차에서 새로 생긴 문제는 없다. 위 "못 보는 것" 셋은 실습15b 에서 본다.

## 다음 실습에서 확인할 것

- 15b A/B: `belt_observation` 에 실제 관측이 흐르는지, `--belt-fail-closed` 단독 효과, opt-in 을 끈 기준값.
- 도메인 배정(`master01` 117 / `master02` 118)은 임시다. 영구 여부는 재범 결정 대기.
