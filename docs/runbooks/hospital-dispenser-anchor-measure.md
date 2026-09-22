# 조제기와 hospital-v2 조제실의 간격 측정

이 문서는 마스터 관측 요청이다. 배치를 바꾸지 않는다.

- 기준 커밋: `321c069e6eb7d842c0d8dee031e62e95297c378e` (#480). `/World` translate 는 `(0, 0, 0)` 이고 `HOSPITAL_ORIGIN_A` 는 `(0.25, 10.52854210179955, 0, 0)` 이다.
- 상태: 측정 전. 아래 표의 숫자는 코드·문서 대조이며 실측이 아니다.
- 결과를 이 런카드에 덮어쓰지 않는다. 진단 packet 은 이 절차를 연 PR 댓글에 남긴다. 원본 로그는 저장소 밖에 두고, 기록은 `evidence/runs/` 에 둔다.

## 이미 된 것과 아직 아닌 것

#480 은 병원 씬 원점을 0 으로 맞추고, 예전 동쪽 끝 원점 A 가 같은 물리 자리에 남도록 Y 만 환산했다. 조제기 prim 의 로컬 translate 는 옮기지 않았다.

`hospital-v2` 는 그 원점 A 에 기존 조제실 기하를 얹는다. 조제기 `(1.0, 1.0, 0.0)`, 레일 `(0.0, 0.30, 0.0)`, 선반 `(-1.3, 0.75, 0.0)` 은 그대로다. [scenes README 6.2](../../sim/scenes/README.md) 의 보충구 점 `(-3.4575, 9.6707, 1.3302)` 와 레일 측 `y < 9.0399` 를 읽는 실행 설정은 없다. `zones.yaml` 의 배송 좌표는 0 이다.

그래서 문서의 조립 기준과 지금 프리셋은 다른 자리이다. 얼마나 떨어지는지는 합성 stage 에서 재야 한다.

## 관측자가 하지 않는 것

- `src/`, `sim/`, `config/`, 합격선을 수정하지 않는다. hotfix 하지 않는다.
- README 의 환산 좌표를 실측값으로 베끼지 않는다. `zones.yaml` 을 채우지 않는다.
- `HOSPITAL_ORIGIN_A` 나 `--dispenser-origin` 을 현장 추정으로 바꾸지 않는다.
- `hospital_navigationv1.usda` 를 `hospital-v2` 의 `--base-usd` 로 쓰지 않는다. 그 파일은 이 프리셋에 연결되어 있지 않다.
- [RC-4](l3-sim-conveyor.md) 의 기대값 표를 이 측정으로 고치지 않는다. RC-4 통과 판정은 이 요청의 범위가 아니다.

## 잴 것

두 프레임을 섞지 않는다.

| 프레임 | 무엇 |
| --- | --- |
| 병원 USD | `hospital_layout.usda` 를 단독으로 연 stage. `/World` 가 루트 |
| 계약 `map` | `pharmacy_stage.py --preset hospital-v2` 합성 stage 의 world |

합성 stage 안에서는 조제기와 조제실 prim 의 world 변환을 각각 읽는다. 병원 USD 좌표에 원점 A 를 사람이 다시 빼거나 더하지 않는다.

1. 병원 USD 단독. `/World/machine` 의 world bound min, max, `+X` 면 중앙. 선반 `SM_MedShelf_01d_67`, `SM_MedShelf_01d_68`, `SM_MedShelf_01d_69` 의 world translate.
2. 합성 stage. 기동 로그의 `pharmacy_origin`. 절차 조제실의 보충구 중심과 레일 원점 world 좌표. 병원 조제기 `+X` 면 중앙의 world 좌표. 보충구 중심에서 그 면 중앙까지의 벡터(m). 레일 원점에서 조제기 bound `-Y` 면까지의 거리(m).
3. 한 화면에 병원 조제기와 절차 조제실이 같이 보이게 캡처한다. 파일 이름, 크기, sha256 을 적는다. 창을 못 띄우면 그 이유와 로그로 대신한 항목을 적는다.

슬롯 prim 과 collision 이 없으면 보충구 중심은 "없는 prim" 이라고 적고, 면 중앙만 잰다. 없는 값을 0 으로 채우지 않는다.

## 순서

자산 준비와 `prepare_hospital_scene.py` 는 [RC-4 1절](l3-sim-conveyor.md) 과 같다. 점검은 같은 문서 2절 명령을 쓰되, 그 표의 개수 일치는 이 요청의 합격선이 아니다. 점검이 실패하면 Isaac 을 띄우지 않고 실패 내용만 보고한다.

합성 기동은 RC-4 3절과 같은 `pharmacy_stage.py --preset hospital-v2 --base-usd` 이다. 팔 단발 2회는 이 요청에 포함하지 않는다. 장면이 올라와 좌표를 읽을 수 있으면 좌표를 읽고 멈춘다.

시작 전에 `git rev-parse HEAD` 를 적는다. HEAD 가 `321c069` 가 아니면, 그 SHA 가 #480 을 포함하는지와 `/World` translate, `HOSPITAL_ORIGIN_A` 가 기준 커밋과 같은지만 확인한다. 하나라도 다르면 재지 않고 그 차이만 보고한다.

## 댓글에 남길 것

[진단 packet](../templates/diagnostic.md) 형식으로 이 PR 에 댓글을 단다.

- 호스트, HEAD, 자작 자산 경로와 sha256, Isaac 판.
- 위 두 프레임의 좌표와 단위. 각 숫자가 실측인지 로그 인용인지.
- 보충구와 조제기 `+X` 면의 벡터, 레일과 `-Y` 면의 거리.
- 캡처 파일의 이름·크기·sha256. 원본 경로는 호스트 안의 위치만.
- 미실행 항목. 창 모드, collision, `zones.yaml` 작성은 이번 요청에서 미실행이 정상이다.

좌표를 코드에 반영하는 변경은 이 측정 댓글이 있는 뒤의 별도 PR 이다.
