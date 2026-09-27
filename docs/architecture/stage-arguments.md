# 스테이지 인자·기본값 (병원 preset, 9/24)

- 상태: 현황 기록. 계약을 바꾸지 않는다. 값이 바뀌면 이 표와 근거 회차를 같이 고친다
- 대상: `sim/standalone/pharmacy_stage.py` 의 `--preset hospital`(병원 전 구간)과 그것을 띄우는 `tools/demo_v2.sh`
- 이웃: Isaac 쪽 토픽 형식과 어댑터는 [ADR 0002](../adr/0002-isaac-json-topics-and-ros-adapter.md), 이름·QoS 는 [계약 v1](delivery-contract-v1.md)

스테이지 인자는 계약의 이름이 아니다. 그러나 회차 결과를 바꾸는 값이라 **값·근거 회차·바꾸는 법**을 한곳에 적는다.
근거 열은 실행 조합 SHA 와 #240 댓글 ID 다(main SHA 가 아니다). "고른 값"은 잰 값이 아니라는 뜻이다.

## 1. 값

| 인자 | 병원 값 | 인자 기본(preset 밖) | 근거 | 바꾸는 법 |
| --- | --- | --- | --- | --- |
| `--pouch-pool` | **15**(`HOSPITAL_POUCH_POOL`, 9/25) | 8 | 배달한 봉투는 보관함에 남아 풀로 돌아오지 않는다. QR 라벨은 풀 크기만큼만 주문 id 를 돌려 붙인다(`pouch.pool_labels`). 풀 8 에서 ord-0009·0010 은 라벨 봉투가 없었고 `pool_exhausted` 로 거부됐다(50b658a · 5802751527). 12 = 병원 주문 풀 10 + 여벌 2. 12 뒤 `pool_exhausted` 0(b40e133 · 5804528593). #643. 9/25: 주문 풀에 테이블 주문 셋(ord-0011 B·0012 C1·0013 C2)이 더해져 15 = 13 + 여벌 2 | 주문 풀이 늘면 같이 늘린다. 주차 줄(x −8.5, y 7.0 + 0.15 i)이 빈 자리인지 `sim/tests/test_hospital_full.py` 가 본다 |
| `--seed` | `P3_V2_SEED`(기본 **7**) | 0 | 진열(`workcell_stock`)·봉투 스폰의 랜덤. 전에는 팔 `v2_seed` 에만 가고 스테이지는 0 에 고정이었다(회차38). seed 7 진열에서 빈 칸 4개가 seed 0 과 달랐고 5/5(68dd351 · 5802558111). #642 | `P3_V2_SEED=<n>`. 예전 진열은 `P3_STAGE_ARGS="--seed 0"`(뒤 값이 이긴다) |
| `--render-every` | **2** | 1 | 아래 2절 | `P3_STAGE_ARGS="--render-every 1"`. 촬영처럼 화면이 중요하면 |
| `rail_drive` | **[1e5, 1e4, 5e4]**(`VERIFIED_RAIL_DRIVE`) | [1e7, 1e5, 1e8] | 아래 2절. 병원 preset 이 정한다 | `--rail-drive a b c`. 밀림은 `rail_follow … worst_m` 줄(문턱 `--rail-follow-warn-m` 0.02 m, 판정선 아님) |
| `--canister-contact-threshold-n` | **5.0** N | 5.0 | 0 이면 선반에 얹힌 약통 쌍이 매 스텝 보고돼 PhysX 재질 경고 419,292줄, rtf 0.32(9/23 병원 한 바퀴). 5 N 은 약통 무게 위·밀린 접촉 아래로 **고른 값**이다(396958e). 런카드 4절 | 인자로 준다. 낮추면 경고가 는다 |
| `--tray-clip` | **켬** | 끔 | **실물 트레이 봉투 홀더(칸 클립)의 대응물**이다. 칸에 놓여 멈춘 봉투를 트레이에 붙인다(`tray clip on`). 팔이 그 봉투를 잡으면 푼다(`tray clip off … reason=picked`). 리셋·STOP 이면 모두 푼다. 트레이 고무 매트(μ 1.0)로도 1.0 m/s 곡선에서 3.4 cm 밀렸다(737fee9 Play/Stop). 마찰로 설명이 안 되는 크기다. 그래서 붙인다(재범 9/24 20:5x). 조인트 프림을 실행 중에 만들지 않는다. 흡착과 같은 텔레포트 추종이다 | `--no-tray-clip` |
| `P3_DISPENSE_TIMEOUT_S`(`demo_v2.sh`, 어댑터 `dispense_timeout_s`) | **30** s | 계약 기본 2 | 어댑터가 Isaac 조제 응답을 기다리는 wall 시한이다. 10 에서 ord-0009 가 `not_ready` 로 3회 거부됐다. 30 은 #660(afc1135) 뒤 `tools/demo_v2.sh` 128행 기본값이다 | `P3_DISPENSE_TIMEOUT_S=<s>`. 병원(`P3_WORLD=hospital`)에만 붙는다 |
| `--hospital-decor` | **켬** | 끔 | 바닥 안내선·자리 표시·충전 표시(#669). RC-3 은 M0609 셀 바닥(`0cfdb93`, 재범 9/25)을 더한다. 충돌체가 없어 라이다·접촉에 안 보인다 | `--no-hospital-decor` |
| 병실 테이블 C1·C2 | 씬 실물 | — | 재범 9/25(병실 주문 → C, 오버헤드 컷의 원): 병동 입구 복도 협탁 둘. C1 = `station_c` → `/World/Environment/hospital/SM_SideTable_02a4`(씬 over) translate (20.1414, 5.8722), C2 = `station_d` → `/World/Environment/hospital/SM_SideTable_02a4_02`(씬 def) translate (20.1508, −2.0611). 둘 다 scale 1.185·1.950·0.7, yaw −90 → 상자 0.823(x) × 1.088(y), 윗면 0.568 m. 상자 C1 x 19.730–20.553 y 5.328–6.416, C2 x 19.739–20.562 y −2.605–−1.517 — 지도의 막힌 칸과 맞다(시험). 스테이지가 세우지 않는다. 윗면 색(초록)은 스테이지 경로 `/World/P3Base/Scene/Environment/hospital/…` 에 입힌다 | zone 이름·자리는 `hospital_nav.CORRIDOR_TABLES` 에서 바꾸고 zones·routes 를 다시 만든다 |
| `--traffic-dummies` | **2**(`HOSPITAL_TRAFFIC_DUMMIES`, RC-3) | 0 | 회피 장면(재범 9/25 00:2x, 안전판 v0.5.0). 합본 모양 가짜 AMR 이 로비·복도 고정 루프를 0.5 m/s 로 돌고 진짜 AMR 이 1.5 m 안이면 선다. 판정선이 실패하면 0 으로 되돌린다(작전 결정 규칙). L3 미실행 | `--traffic-dummies 0` |
| `--pedestrians` | **2**(`HOSPITAL_PEDESTRIANS`, RC-3) | 0 | 회피 장면(재범 9/25). 로비(x 5.5)·병동 앞 복도(x 16.5) 왕복 선에 한 명씩, 0.8 m/s 로 멈추지 않는다. 충돌체가 있어 라이다·접촉 로그에 보인다(`63eeb29`). 판정선이 실패하면 0 으로 되돌린다. L3 미실행 | `--pedestrians 0` |
| `--lidar-debug` | 끔 | 끔 | 촬영용이다(재범 9/25). amr_1 라이다 스캔 점을 뷰포트에 그린다. 회피 장면에서 보행자·더미가 스캔에 잡히는 것을 보이려는 것이다. `--amr-lidar` 가 있어야 한다. 렌더 프로덕트를 하나 더 만든다. rtf 를 먹는다. 판정·토픽과 무관하다. 못 그리면 경고만 남긴다(`amr lidar debug draw writer=…` / `WARN … disabled`). writer 이름은 Isaac 버전마다 다르다. 두 이름을 차례로 찾는다. **L3 미달이다.** writer 는 등록된다. 점이 안 보인다(#240 5855007892). NVIDIA 예제도 이 PC 에서 점이 뚜렷하지 않다(#240 5855053269). 촬영에서는 쓰지 않는다. 회피 장면의 스캔은 웹 live-sensors 로 보인다(작전 9/27) | `P3_STAGE_ARGS="--lidar-debug"` |
| `--block-path` | 끔 | 끔 | 정지 규칙(#721) **발동** 시험 소품. 사람 크기 빨간 캡슐이 바닥 아래 숨어 있다가 amr_1 이 1.5 m 안에 들면 load → 병동 공통 구간(로비 (4.54, 4.21)) 에 한 번 올라오고 5 s 뒤 내려간다(고른 값, `p3sim/path_block.py`). 기대 로그 `block_path placed` → `governor stop reason=obstacle` → `block_path lifted` → `governor resume`, 접촉 0. 회차127 은 더미가 1.5 m 밖에서 서서 0.6 m 문턱에 든 적이 없었다. 시험 회차에만 켜고 더미·보행자는 0 으로 둔다. L3 미실행 | `P3_STAGE_ARGS='--block-path --traffic-dummies 0 --pedestrians 0'`, 자리·거리·시간은 `--block-path-at X Y`·`--block-path-trigger M`·`--block-path-hold S` |

## 2. 성능 기본값의 근거

**성능 기본값의 근거.** 병원 preset 은 `--render-every 2` 가 기본이다. 물리는 1/60 s 그대로 매 틱 돌리고, 그리기와 Kit 갱신(OmniGraph·ROS 발행 포함)만 두 틱에 한 번 한다. 같은 장비·같은 인자에서 render 만 바꾼 대조(master01 `5a10c79` 회차 11·12, #240 댓글 5796069792)에서 rtf 0.418 → 0.690, loop_hz 24.8 → 40.9 였다. 다섯 장면은 통과했고 TF·/clock 경고는 0 이었다. 물리 1/30 은 집기·레일 동역학의 전제를 깨서 쓰지 않는다(`--render-dt 1/30` 시험은 rtf 0.273 으로 기각). 레일 드라이브 기본은 `[1e5, 1e4, 5e4]`(VERIFIED_RAIL_DRIVE)다. 1e7 에서는 보충 중 0.6-0.8 s 루프 멈춤이 5 번 났고, 이 값에서 0 번, 보충 성공이었다(master02 `94f19fb`, #240 댓글 5795175482). 모듈 넣기 때 레일 밀림은 `rail_follow … worst_m` 줄로 본다. GPU 는 노트북 RTX 5080 이라 80 W 에 묶여 있다(`nvidia-smi -pl` not supported). 그래서 rtf 목표는 0.7 이다(작전 결정 9/24). 측정 순서와 기각한 것은 #587(docs/analysis/hospital-perf-0923.md)·#622, 10건 연속에서 30분 뒤 rtf 가 0.34-0.35 로 내려앉는 것은 #647 에 있다. 장비마다 기준이 달라(같은 설정에서 master01 0.69, master02 0.45-0.50) 비교는 같은 장비끼리만 한다.

## 3. 화면·브라우저 변수 (`tools/demo_v2.sh`)

스테이지 인자로 바뀌어 들어가거나 기동 모양만 바꾸는 변수다. 판정선에는 영향이 없다.

| 변수 | 기본 | 뜻 |
| --- | --- | --- |
| `P3_SCREEN_SIZE` | `"2048 1152"`(master02 패널) | Isaac 은 `--window-half left --screen-size W H`(스테이지가 그 인자를 알 때만), 브라우저는 오른쪽 반 |
| `P3_BROWSER` | 비움(안 띄움) | 예: `firefox`. **비우면 웹 창이 안 떠 `boot_check` 의 창 점검이 걸린다**([런카드 2절](../runbooks/hospital-full.md#2-한-바퀴)) |
| `P3_BROWSER_WIDTH` / `P3_BROWSER_HEIGHT` | 화면의 W/2, H | firefox `-width/-height`. 창 위치는 스크립트가 못 정한다 |
| `P3_HEADLESS` | 0 | 1 이면 스테이지 `--headless`, 창 인자·브라우저·주기 캡처를 끈다 |
| `P3_STAGE_ARGS` | 비움 | 스테이지에 더 넘길 인자. **골든 회차에서는 비운다**(촬영 뷰 `--view` 만 예외, 런카드 3.2) |

## 4. 한계

- 5 N 접촉 문턱과 `--rail-follow-warn-m` 은 고른 값이다. 잰 값으로 바꾸지 않았다.
- rtf 는 장비마다 절대값이 다르다. 이 문서의 rtf 는 그 장비·그 회차의 값이다.
- 1.0 m/s·감속 1.0 m/s² 에서 제동 거리는 0.5 m 다. 정지 문턱 0.6 m 의 마진은 0.1 m 다. 센서 지연은 이 계산에 없다.
- `--block-path` 는 나타난 뒤 0.4 s 안에 재계획이 진행 방향 띠 밖으로 빠지면 `governor stop` 이 없다. 그 우회는 이 소품이 막지 못한다. L3 는 `governor stop reason=obstacle` 줄이 있는지로 발동을 본다.
