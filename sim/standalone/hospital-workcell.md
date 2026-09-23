# 병원 조제실 배치와 투입구 자동 수납 데모

#484 병원 배치와 #485 조제기 에셋을 사용한다. 기존 `pharmacy_stage.py`·ROS·재고·REFILL_DONE 경로에는 연결하지 않은 **opt-in 정지/키네마틱 데모**다. 색상·데코는 후속 작업이다.

```bash
~/isaacsim/python.sh sim/standalone/hospital_workcell_demo.py \
  --base-usd /absolute/path/to/prepared-hospital-navigationv1.usda \
  --robot-usd /absolute/path/to/m0609_gripper.usd \
  --output /absolute/path/to/new-trial-directory --intake-demo
```

`--base-usd`는 #484 `hospital_navigationv1.usda`의 외부 자산 경로가 해석된 파일이다. `prepare_hospital_scene.py`는 아직 다른 템플릿을 대상으로 하므로 그대로 사용하면 이 장면을 만들지 않는다. 삭제 payload 목록의 경로 두 개를 동일 경로로 치환하면 USD 파싱에 실패한다. 원본 삭제 목록을 보존하고 살아 있는 참조만 해석한다. 로컬 자산 경로·준비 파일·런타임 결과를 git에 넣지 않는다.

`--intake-demo`를 빼면 조제기·레일·M0609 배치만 연다. 넣으면 선반 메시의 수평 윗면 면적을 측정해 0.9 m에 가장 가까운 판을 선택하고, 선반 9개에 원통 약통과 모듈을 하나씩 배치한다. 원통은 지름 0.07/높이 0.12 m, 모듈은 0.06×0.10×0.14 m의 시험용 도형이다. 실제 병원 약통 자산의 크기를 검증한 것이 아니다.

## 기준 조제기 위치 검사

기준 형상은 [조제기 에셋 README](../../src/rokey_p3_description/models/dispenser/README.md)의 원통 왼쪽·모듈 오른쪽 배치다. 병원에 참조한 뒤 열린 stage의 메시·앵커를 검사한다. 입구별 위치 덮어쓰기가 있으면 데모 준비를 중단한다. 출력 `dispenser-placement.json`의 `asset_sha256`과 `anchors_world`로 실제 합성 결과를 확인한다.

`--view dispenser`를 추가하면 조제기 앞을 보여준다. 기본 `overview`는 기존 작업대 전경이다. 위치 유지 검사는 시작 시점에 실행하며, 실행 중 편집이나 로봇 충돌을 계속 감시하지 않는다.

## 투입구 동작

1. 시험 장치가 물품을 선반에서 투입구 감지 위치로 배치한다. **로봇 파지·운반이 아니다.** 물리와 ROS를 시작하지 않는다.
2. 종류, 중심 위치, 방향 오차(10도), 해제 여부, 속도(0.03 m/s 이하)를 확인한다. 연속 0.25초 만족해야 인수를 시작한다.
3. 1초 동안 중심을 정렬하면서 알약은 −Z, 모듈은 +Y로 0.20 m 이동시키고 숨긴다. 실제 흡입력·충돌·내부 이송기구를 모사하지 않는 시각적 수납이다.
4. 로컬 데모에서 물품 ID당 한 번만 저장 완료를 기록한다. reset은 진행 중 인수를 취소하고 대기 시간을 초기화하지만 이미 저장한 ID는 유지한다.

이 시각 동작은 물리적으로 모델 바닥/내벽을 통과한다. #485 에셋에는 아직 collision/내부 통로의 물리 모델이 없다. 따라서 진공흡입·도킹의 실물 성능이나 보충 성공으로 해석하지 않는다. 실제 그리퍼 신호와 재고를 연결할 때는 해제 관측·센서 확인·타임아웃·복구를 별도로 통합해야 한다.

## 기록과 시험

새 출력 폴더만 허용한다. `items.json`에 측정한 배치 좌표, `intake-events.jsonl`에 순번·경과시간·물품·조건·거절 이유·흡입 중 위치·완료를 저장한다. `summary.json`은 정상 18건과 미해제/오정렬/영역 밖/잘못된 종류 4건을 각각 판정한다. 잡힘·각도 값은 시험 시나리오 입력이고, 속도는 프레임별 USD 위치 차이에서 계산한다. 센서에서 온 값이라고 주장하지 않는다.

`layout-overrides.usda`와 `review.usda`는 외부 로컬 재개방용이다. 원본 병원과 제품 좌표 설정을 수정하지 않는다. 기본 M0609 자세와 긴 레일은 정지 배치이며, 선반 전체의 팔 경로·충돌을 검증하지 않았다.

순수 수납 상태 검사:

```bash
python3 -m unittest discover -s sim/tests -p test_inlet_capture.py
```

## 기존 ROS 연결 검토

공용 연결 코드와 현장 설정의 구분, 담당별 검토 범위는 [병원 월드 연결 로직](workcell-integration-review.md)에 있다. Draft 후보이며 기존 시각 데모의 완료를 실제 파지·이송 검증으로 확대하지 않는다.
