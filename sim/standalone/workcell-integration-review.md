# 병원 월드 연결 로직 — 교차검토 후보

상태: Draft, 현장 배치 미확정. #488의 정지/수납 시각 데모와 별개로 기존 `pharmacy_stage`와 `m0609_arm` 사이에 측정 배치를 전달하는 연결 코드다. 기존 IK, 레일 후보 탐색, 속도 프로파일, 파지 알고리즘은 수정하지 않는다.

## 공용 코드와 로컬 입력

| 공용 Git 변경 | 현장 전용, Git 제외 |
| --- | --- |
| JSON 입력 검사와 기존 inventory 형식 변환 | 레일 원점·행정, 선반·투입구 좌표, 장애물 실측 |
| 기존 ROS runtime의 선택형 `--workcell-layout` 연결 | 자산 절대 경로, 도메인, 설치 경로 |
| 기존 planner의 오프라인 계산 호출 | 투입구 보정량, 카메라, AMR 시작점 |
| 순차 3회 action 요청·관측·결과 대조 | 준비된 USD, 현장 생성기, 로그·영상·실제 계획 결과 |

설정은 `config/local/workcell.local.json` 또는 저장소 밖에 둔다. 기존 `.gitignore`가 `config/local/**`, `*.local.json`을 제외한다. 이 PR에는 실제 현장 설정이나 이를 하드코딩한 준비기를 포함하지 않는다. 테스트의 좌표는 합성값이며 배포 설정으로 쓰지 않는다.

`workcell_layout.load` 입력 필드는 다음과 같다. 실행 전에 현장 준비기와 검토자가 USD와 JSON이 같은 배치를 가리키는지 대조해야 한다.

- `version=1`, `frame=hospital_world_m_z_up`: m, Z-up, 현재 연결은 평행한 XYZ 축만 지원한다. 회전된 레일을 지원한다고 주장하지 않는다.
- `cells`: 9개 선반 각각 원통·모듈 하나. ID별 `shelf`, `row`, `col`, `type`, `access=front`, `surface`, `size`, `height`.
- `targets`: `round`의 `center`, `axis`, `inner_diameter`, `floor_z`, `depth`; `module`의 `entry_center`, `axis`, `opening`, `depth`.
- `obstacles`: `name`, `center`, `size`의 월드 AABB 목록. 팔과 레일의 중간 이동 구간까지 충돌 모델이 포괄하는지 별도 검토한다.
- `rail`: `origin`은 바닥의 레일 원점. `x_stroke`, `y_limits`, `z_limits`, `carriage_height`. ROS 베이스 원점은 `origin.z + carriage_height`, 각 레일 관절값은 해당 원점 기준 변위다.
- `belt`: `start`, `length`, `yaw`; `amr_start`; `camera`: `eye`, `target`, `focal_mm`; `source_sha256`: 입력 자산 식별용 해시.

현장 배치 입력만으로 팔/레일 도달·충돌·제동이 검증되는 것은 아니다. 입력 검사도 JSON 전체 스키마의 완전한 검증은 아니다. 현재 adapter는 병원 주행을 켜지 않는다.

## 검토 순서와 담당

1. manipulation 담당 전제환: 빈월드 실습의 베이스/레일 좌표 관계, 기존 planner 호출과 이송 중 충돌 검사, 속도 설정 소유권을 검토한다.
2. simulation 담당 박세준: #484의 월드 축·단위와 선반/조제기 형상, USD와 inventory의 좌표 일치, 장애물 모델 누락 여부를 검토한다.
3. 리뷰 지적을 코드로 반영한 뒤 지정 SHA로 현장 배치를 준비한다. 레일 원점/행정을 비교하고 선반 접근→파지→이탈→접힘→레일 이송→투입→복귀를 다시 계산한다. 빈월드의 월드 절대좌표를 그대로 복사하지 않는다.
4. 사전 계획을 확인한 뒤 같은 SHA와 설정 해시로 무작위 원통 3회 L3를 실행한다. 검토 요청은 수락이나 승인으로 간주하지 않는다.

계획 호출은 `check_workcell_plans.py --layout <local-json> --seed <recorded-seed> --output <external-jsonl>`이다. 기본 `preferred_first`는 기존 planner의 선택지이며 새 알고리즘이 아니다. 실행에는 `PYTHONPATH=sim/standalone:src/rokey_p3_manipulation`과 PyYAML이 필요하다. 이 도구의 기본 범위는 원통 3개이고 전체 선반·모듈 검증을 대신하지 않는다.

현장 배포 때 `pharmacy_stage.py --workcell-layout <local-json>`는 `--base-usd`, `--amr-combined`도 요구한다. 나머지 자산·ROS 환경은 기존 runbook을 따른다. 실제 ROS 노드가 난수 선택과 움직임을 소유한다. `run_workcell_refill_trials.py --arm-log <current-launch-log> --output <external-directory>`는 현재 노드의 계획 캐시 완료를 기다리고, 단일/단조 증가 clock을 확인한 후 goal을 순차 요청한다. 첫 실패나 홈 복귀 미확인에서 후속 goal을 중단한다. 재사용한 과거 로그를 `--arm-log`에 넣으면 안 된다.

## 검증 상태와 한계

기존 실험 브랜치에서는 파지 후 이동 중 충돌과 시간초과가 발생했다. 원통 3회 연속 완료는 확인되지 않았다. 최신 대기 회차는 좌표/로직 교차검토를 먼저 하라는 사용자 지시에 따라 goal 전송 전에 중지했다. 이 문서는 실패를 성공으로 대체하지 않는다.

이 검토용 브랜치의 Isaac L3는 **미실행**이다. ROS 제품 소스 변경은 없으며 새 `colcon build/test`도 **미실행**이다. L1과 저장소 검사 결과는 PR에 정확히 기록한다. 시뮬레이터의 파지는 기존 거리 기반 attach이고 실물 마찰 파지 검증이 아니다.

레일의 설정 속도와 관측 속도는 별개다. 결과 도구는 실제 JointState 속도 최고값을 보존한다. action 성공만으로 통과하지 않고 같은 셀의 attach, round release, 홈 복귀를 함께 확인한다. 결과 요약 도구는 별도 [PR #489](https://github.com/jaebeom/ROKEY_P3_A3/pull/489)로 분리했다. 한 실행의 원통 전용, 셀당 1회인 로그를 입력으로 가정하므로 재시도/여러 실행 로그를 합치면 안 된다.

이전 `feat/hospital-random-pick-practice` 브랜치의 `8bfd61e`는 검토용 PR의 부모가 아니다. 그 브랜치에는 현장값과 임시 소스가 섞여 있어 병합 대상으로 사용하지 않는다. 기존 원격 커밋 기록은 남아 있으며 이 PR로 기록을 삭제했다고 주장하지 않는다.

## 기존 현상에 대한 교차검증 요청

이하 관측은 기존 실험 브랜치의 기록이며 이 Draft head의 L3 결과가 아니다. 실행별 원본과 해시는 기존 실패 기록 커밋 `8bfd61e`에 연결되어 있다. 좌표를 소스에 승격하지 않기 위해 현장 생성기/실측 JSON은 이 PR에 넣지 않는다. 정확한 현장 재현은 해당 외부 아티팩트와 설정 해시가 필요하며, 저장소만으로 완전 재현 가능하다고 주장하지 않는다.

| 조건 | 관측 | 미확정 원인·검토 질문 |
| --- | --- | --- |
| run07, 기존 `first_feasible`, 병원 inventory | 파지·들기·꺼내기 뒤 link_2와 PillSupport 접촉, 이송/복귀 실패 | 정적 팔 자세 검사와 접힌 팔의 레일 이송 검사 범위 차이인지, USD·계획 장애물 불일치가 있는지 |
| run08, 기존 `preferred_first`, 캐시 계산 중 goal 전송 | `preferred_first HOLD: rail transfer interrupted; reset required (gripper unchanged)`, `timeout 90.0 s sim`, `rail_to_inlet_cross_xy` 실패. action status 6, success false, last_release null, home false | 계획 계산과 실행이 같은 90 sim s 제한을 소비하는 영향. 제한을 늘리지 않고 준비 완료를 어떤 인터페이스로 확인할지 |
| run09, goal 전송 전 | 캐시 완료 대기 중 좌표/로직 검토 요청에 따라 중단 | 재계획·배치 검토 후 새 SHA/설정으로 재시험 필요 |

`scene_v2.py`의 `plan_refill`, `_place_leg`, `checked_rail_moves`가 검토 시작점이다. 이 PR은 이 함수나 IK·속도·timeout을 수정하지 않는다. 빈월드의 상대 배치를 기준으로 원점·행정 후보를 정하고, 선반 파지부터 조제기 투입 및 빈손 복귀까지 다시 계산해야 한다. 특히 정적 목표 도달과 이송 중 충돌을 구분한다.

검토자가 확인할 미완료 항목: 현재 캐시 준비 판단은 로그 문자열에 의존한다. inventory 변경 뒤 재계산 준비 상태까지 보장하지 않는다. 모듈을 포함한 모든 셀 계획, 충돌 모델 완전성, 실제 속도 상한, 재시작/복구 L3는 미완료다. 본문에 실패가 적혀 있다는 이유로 해결 완료·머지 가능으로 해석하지 않는다.
