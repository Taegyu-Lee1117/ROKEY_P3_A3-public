# 병원 조제실 ROS 실습과 투입구 시각 데모

#484 병원 배치와 #485 조제기 에셋을 사용한다. 실제 로봇 실습은 `pharmacy_stage.py --workcell-layout`와 기존 `m0609_arm`을 연결한다. 아래의 `hospital_workcell_demo.py`는 별도의 키네마틱 시각 데모다. 색상·데코는 후속 작업이다.

## 기존 알고리즘으로 실행

`prepare_workcell_integration.py`는 선반 67-75의 판 높이·측면·뒷면, 조제기 메시와 투입구를 측정하고 새 외부 폴더에 `base.usda`, `workcell.json`, `measurements.json`을 만든다. 소스 USD는 수정하지 않는다. 9개 선반 각각 원통·모듈 1개, 총 18개다. 기본 물품 치수는 아래 시각 데모와 같다.

```bash
python3 sim/standalone/prepare_workcell_integration.py \
  --base-usd /absolute/path/to/resolved-hospital-navigationv1.usda \
  --dispenser-usd src/rokey_p3_description/models/dispenser/dispenser.usdc \
  --output /absolute/path/to/new-layout --pill-offset .30 -.10 0
```

이 준비 명령에는 `pxr`이 필요하다(Isaac Python 또는 usd-core 환경). `--pill-offset`은 원통 투입구의 월드 X/Y/Z 이동량이다. 위 후보는 오른쪽 30 cm/앞쪽 10 cm 이동하며 조제기 고정판과 연결 받침을 유지한다. 준비 파일과 계획 로그를 같이 보존한다. 기본 offset은 0이므로 생략한 배치는 동일 후보가 아니다.

ROS를 source하지 않은 Isaac 셸에서 실행한다. `ROS_DOMAIN_ID`는 다른 실습과 겹치지 않는 값으로 고정하고 Isaac·노드·기록기에 똑같이 준다.

```bash
~/isaacsim/python.sh sim/standalone/pharmacy_stage.py \
  --preset demo-ros-refill-v2 \
  --base-usd /absolute/path/to/new-layout/base.usda \
  --workcell-layout /absolute/path/to/new-layout/workcell.json \
  --amr-combined /absolute/path/to/practice-ridgeback_ur5.usd \
  --robot-usd /absolute/path/to/m0609_gripper.usd \
  --urdf /absolute/path/to/m0609_isaac_sim.urdf \
  --robot-description /absolute/path/to/m0609_description.yaml \
  --respawn-delay-s 600
```

환경 격리와 내부 ROS 라이브러리는 [sim 실행 환경](../README.md)의 절차를 따른다. 이 실습의 정확한 현장 명령은 외부 run의 `launch-stage.sh`, `launch-arm.sh`에 남긴다. 합본은 실습30/31과 같은 `amr_base` 함수로 팔 뒤쪽 이동·받침·트레이를 조립한다. 병원 주행 경로는 이번 adapter에 포함하지 않는다.

별도 시스템 ROS 셸에서 동일 소스의 설치본을 source한 뒤:

```bash
ros2 run rokey_p3_manipulation m0609_arm --ros-args \
  -p use_sim_time:=true -p scene_version:=2 -p v2_seed:=835258728 \
  -p v2_guarded_module_path:=false -p v2_rail_select:=preferred_first
```

`preferred_first`는 저장소에 있는 기존 경로 검사 모드다. 팔을 접은 상태의 레일 이송 경로도 검사하고 필요하면 먼저 올려서 이동한다. `first_feasible`의 고정 레일 팔 경로 검사만으로는 조제기까지 이동하는 중간 간섭을 검출하지 못했던 실패 기록을 보존한다. 관절별 80% 속도, TCP 0.8 m/s, 레일 3축 0.8 m/s 및 가속도 1.0 m/s²는 노드 설정을 사용한다. 레일의 1.0 m/s 기준은 기존 실습의 제안값이며 실물 레일 제조사 사양이 아니다. 값을 확인하려면 `ros2 param dump /m0609_arm`을 저장한다.

현재 실행의 arm 로그를 지정해 캐시 완료까지 기다린 뒤 같은 ROS 셸에서:

```bash
python3 sim/standalone/run_workcell_refill_trials.py \
  --arm-log /absolute/path/to/current-arm.log --output /absolute/path/to/new-trials
```

캐시 대기는 최대 1200 wall s이며 실제 goal을 보낸 뒤의 240 wall s 제한과 구분한다. 기존 노드가 난수로 고른 셀에 `Refill` goal을 최대 3회 순차 요청한다. 첫 실패에서는 후속 goal을 보내지 않는다. `/clock` 단일 발행자 확인, action 결과·feedback·inventory·실제/명령 레일 값·팔 관절·holding을 기록한다. `--observe-only-seconds 60`은 goal 없이 관측만 한다. 원본 `events.jsonl`, `results.json`은 외부 폴더에 유지하고 run manifest에서 해시로 연결한다.

사전 계획만 확인하려면(Isaac/ROS 실행 아님):

```bash
PYTHONPATH=sim/standalone:src/rokey_p3_manipulation \
  python3 sim/standalone/check_workcell_plans.py \
  --layout /absolute/path/to/new-layout/workcell.json \
  --seed 835258728 --rail-select preferred_first --output /absolute/path/to/new-plan.jsonl
```

파지는 기존 시뮬레이터의 **거리 기반 attach**다. 마찰 파지 성능이 아니며, 아래 흡입 애니메이션을 실제 보충 성공으로 대체하지 않는다. 원통 3회 실습과 모듈/AMR 전체 배송 검증도 구분한다.

## 별도 시각 데모

```bash
~/isaacsim/python.sh sim/standalone/hospital_workcell_demo.py \
  --base-usd /absolute/path/to/prepared-hospital-navigationv1.usda \
  --robot-usd /absolute/path/to/m0609_gripper.usd \
  --amr-combined /absolute/path/to/practice-ridgeback_ur5.usd \
  --output /absolute/path/to/new-trial-directory --intake-demo
```

`--base-usd`는 #484 `hospital_navigationv1.usda`의 외부 자산 경로가 해석된 파일이다. `prepare_hospital_scene.py`는 아직 다른 템플릿을 대상으로 하므로 그대로 사용하면 이 장면을 만들지 않는다. 삭제 payload 목록의 경로 두 개를 동일 경로로 치환하면 USD 파싱에 실패한다. 원본 삭제 목록을 보존하고 살아 있는 참조만 해석한다. 로컬 자산 경로·준비 파일·런타임 결과를 git에 넣지 않는다.

`--intake-demo`를 빼면 조제기·레일·M0609 배치만 연다. 넣으면 선반 메시의 수평 윗면 면적을 측정해 0.9 m에 가장 가까운 판을 선택하고, 선반 9개에 원통 약통과 모듈을 하나씩 배치한다. 원통은 지름 0.07/높이 0.12 m, 모듈은 0.06×0.10×0.14 m의 시험용 도형이다. 실제 병원 약통 자산의 크기를 검증한 것이 아니다.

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
