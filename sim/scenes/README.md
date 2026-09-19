# scenes — 장면 식별·앵커·팔 통로 상자

이 폴더의 병원 씬 파일(`hospital_layout.usda`, `hospital_assets.sha256`)의 사용법은 [sim README 병원 배치 씬](../README.md#병원-배치-씬-별도-자산)에 있다. 이 문서는 씬 파일을 고치지 않는다.

이 문서는 합성 장면을 **무엇으로 식별하고, 어떤 앵커를 누가 재야 하는지** 정리한다.
- 상태: 2026-09-20, `origin/main` `69ea802` 기준.
- **실측 값은 하나도 없다.** 표의 값은 스테이지 기본 인자이거나 0 이다. 정해지지 않은 값은 "결정 대기"로 두고 추측해서 채우지 않는다.

## 1. 좌표계

- 합성 장면은 두 층이다. 아래는 세준 병원 씬(이 폴더 + 저장소 밖 자산), 위는 조제실 스테이지(`../standalone/pharmacy_stage.py`)다.
  - `--preset hospital-v2` 가 원점 A 에 둘을 합친다.
  - 합성 기동은 **Isaac 미실행**이다.
- **world = 조제실 스테이지 좌표 = 계약 `map`**([계약 3절](../../docs/architecture/delivery-contract-v1.md#3-프레임과-단위)). 원점은 레일 중심 바닥이고 +x 는 벨트 진행 방향이다.
- 병원 씬은 조제실 자세의 역변환으로 아래에 깔린다(`../standalone/p3sim/base_scene.py`). 그래서 **병원 USD 안의 좌표는 world 좌표가 아니다.** 병원 USD 에서 읽은 값을 `zones.yaml` 에 그대로 옮기면 틀린다.
- 원점 A: `HOSPITAL_ORIGIN_A = (0.25, 13.3, 0.0, 0°)`. 조제실 원점과 +x 방향을 병원 씬 world 좌표로 적은 값이다(씬 `/World` 의 translate (0, 2.771, 0) 포함).

## 2. 장면 식별 (기동 로그)

장면 식별은 별도 파일로 두지 않는다. **기동 로그 첫 줄(`startup_line`)과 run 기록**에 남긴다. 파일을 따로 두면 실제 실행과 어긋날 수 있기 때문이다.

| 키 | 지금 남는 곳 | 비고 |
| --- | --- | --- |
| `preset`, `resolved_args` | 첫 로그 줄 `[pharmacy_stage] preset=… resolved_args={…}` | 기하·속도·원점·끈 prim 목록 전부 포함 |
| 코드 커밋 | run 기록 | |
| Isaac 판 | 기동 로그 `start … isaac=` | |
| 원본 병원 씬 | git(`hospital_layout.usda`) | |
| 자작 자산 ZIP | `hospital_assets.sha256` | `hospital-custom-assets-20260918.zip` |
| 준비된 씬 해시 (`base_usd_sha256`) | 둘째 로그 줄 `scene base_usd=… base_usd_sha256=…` | `--base-usd` 가 없으면 `-`, 파일을 못 읽으면 `unknown` |
| USD 단위 (`metersPerUnit`, `upAxis`) | 둘째 로그 줄 `… meters_per_unit=… up_axis=…` | 준비된 씬의 **루트 레이어 헤더만** 읽는다. 헤더에 없으면 `unset`, 텍스트 USD 가 아니면 `unknown`. 참조 자산의 단위는 알 수 없다(예: `machine` 은 자산 안에서 `scale:unitsResolve` 0.02 로 맞춘다) |
| Isaac 자산 revision | **없음** | 자산 루트 경로만 인자로 남는다. 같은 이름의 자산이 바뀌면 구분하지 못한다 |

설계 기준 로봇은 M0609 다(재범 결정 9/18). 씬의 M0617 은 `b9ba0d6`(#233)에서 레이어에서 빠졌다.

## 3. 앵커 입력 목록

값은 `origin/main` 기본 인자에서 계산했다(장면 v1·v2 같음). 단위 m.

| 앵커 | 현재 값 | 출처 | 누가 무엇을 재야 하나 |
| --- | --- | --- | --- |
| 벨트 시작(상판 표면) | (1.35, 1.0, 0.75) | 배출구 위치 + `--belt-top` | 스테이지 파생값 |
| 벨트 끝 | x 2.95 (길이 1.6, yaw 0), 폭 0.25 | `--belt-length`, `--belt-width` | 스테이지 파생값 |
| 종단 구역 | 마지막 0.15 (x 2.80–2.95) | `--end-zone` | 정지 거리 예산은 L3 측정 뒤 재검토 |
| 벽 | x 2.7 | `--wall-x` | — |
| UR5 받침대 윗면 | (3.25, 0.55, 0.45) | `--ur5-base` | 도킹한 AMR 팔의 대역이다. 도킹 자세가 정해지면 대체 |
| 상판 중심·칸 | (3.30, 0.05, 0.45), 5칸, 칸 0.14×0.11×0.04 | `--deck-center` 등 | 실제는 AMR 상판 `deck_slot_*`(isaac TF). AMR 상판 기하 필요 |
| UR5 대기 TCP | (3.05, 0.55, 1.00) | `--ur5-ready` | 이 자세가 통로 밖인지는 4절 상자와 FK 로 판정(미판정) |
| `pharmacy/belt_end` | 0 | `../../src/rokey_p3_description/config/zones.yaml` | 정의(기준점·높이·축) **결정 대기** |
| `pharmacy/shelf`, `dispenser_slot_a/b` | 0 | 같음 | 정의 결정 뒤 장면 v2 값에서 파생 |
| `load` 자세·공차 | 0, 공차 0 | 같음 | 주행 레인이 도킹 오차 측정 뒤 채움 |
| 병동·병실·병상·독 | 0 | 같음 | 병원 씬 합성 뒤 map 추출. 1절의 world 좌표로 |

TF 작성자는 계약 3절 그대로다. `map` 은 map_server, `pharmacy/*`·구역 프레임은 `zones_tf`, 로봇 링크·`deck_slot_*` 는 isaac TF 발행기가 낸다.

### 3.1 프레임 기준점 — 결정 대기

검출 결과를 지지 평면에 투영하려면 프레임 원점이 **어느 면**인지 알아야 한다. 지금 확인되는 것과 정해지지 않은 것을 나눈다.

| 프레임 | 지금 | 근거 | 결정 대기 |
| --- | --- | --- | --- |
| `pharmacy/belt_end` | 미정. `zones.yaml` 값 0 | 계약 3절은 작성자(`zones_tf`)와 이름만 정한다 | 원점이 벨트 끝단 중심인가 종단 구역 중심인가, z 가 상판 표면(봉투가 놓이는 면)인가, x 축이 벨트 진행 방향인가 |
| `<zone>/cabinet` | 미정. `zones.yaml` 값 0 | 계약 2.3·3절은 "위가 열려 있고 놓기는 −z 접근"까지만 | z 가 보관함 칸의 바닥면인가 입구 높이인가 |
| `deck_slot_N` | 스테이지(`--ur5` 대역): **칸 바닥판 상자의 중심** | `../standalone/p3sim/ur5_cell.py` 가 `Deck/DeckSlot{N}Floor` prim 에 이 이름을 붙여 TF 로 낸다. 그 prim 은 `../standalone/p3sim/layout.py` `open_box_boxes` 의 Floor 상자이고, `../standalone/p3sim/scene.py` `build_boxes` 가 상자 중심에 둔다 | 계약상 정의(칸 바닥 윗면인가, 칸 중심인가). 실제 AMR 상판 모델은 없다 |

- 스테이지 값으로 보면 `deck_slot_N` 원점은 칸 바닥 윗면보다 `deck_wall/2` = 0.004 m 아래, 칸 바깥 상자 중심보다 0.016 m 아래다.
- 같은 스테이지의 놓기 목표(`layout.deck_boxes` 의 `slot_centers`)는 **칸 바깥 상자 중심**이다. TF 원점과 약 2 cm 다르다. 정의가 정해지면 둘 중 하나를 맞춘다.
- 결정은 `pharmacy/belt_end` 정의(재범 결정 대기)와 한 묶음이다.

## 4. 팔 통로 상자

계약 11.6 의 `/amr_1/arm/clear_of_belt` 는 팔이 "링크·파지물 vs 통로 상자"로 판정한다. 상자 치수는 simulation 이 준다.
벨트 좌표계(원점 = 벨트 시작 상판 표면, x = 진행 방향, `../standalone/p3sim/belt.py` 의 `belt_frame`)로 정의한다.

```text
along   : [L - end_zone - m_along,  L + m_end]
lateral : [-(W/2 + m_side),  +(W/2 + m_side)]
up      : [0,  h_clear]
```

- `L`·`W`·`end_zone` 은 스테이지 인자다(현재 1.6, 0.25, 0.15).
- 여유 `m_along`, `m_end`, `m_side`, `h_clear` 는 **결정 대기**다.
- 치수를 둘 파일은 `zones.yaml` 이 아니라 별도 파일로 한다(예: `rokey_p3_description/config/belt_aisle.yaml`). `zones.yaml` 은 `zones_tf` 가 읽는 형식이라 구역이 아닌 항목을 섞지 않는다. 값이 정해진 뒤 만든다.

## 5. 미실행·미확인

- `hospital-v2` 합성 기동. 병원 씬·자작 자산의 단위, 준비된 씬 해시, `WARN base_scene … not found` 유무를 봐야 한다(마스터 슬롯, 미실행).
- 씬 안 OmniGraph 가 경로 이동 뒤에도 도는지(미실행).
- UR5 대기 자세가 통로 밖인지(4절 값과 FK 필요, 미판정).
