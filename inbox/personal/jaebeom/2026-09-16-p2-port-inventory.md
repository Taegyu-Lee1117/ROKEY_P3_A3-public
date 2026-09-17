# P2 자산 선별 목록

- 상태: unreviewed
- 작성자: Codex (재범 요청으로 조사·작성)
- 작성일: 2026-09-16
- 출처: https://github.com/jaebeom/ROKEY_P2_B2 · main `56d8246035e7116e99da347839457f03b66573de`
- 검토 기한: 2026-09-17
- 관련 이슈: 없음
- 승격 위치: 미정

1단계 조사 의견이다. P2 정책·임계값·과거 승인을 P3 결정으로 채택하지 않는다.
대조 기준은 P3 `9d2d0e17e2f4c507bdf19bb5e1a12329583f9b7d`의 [계약 v1](../../../docs/architecture/delivery-contract-v1.md)·[ADR 0001](../../../docs/adr/0001-orchestrator-trip-fsm.md)이며, 두 문서의 상태는 proposed다.
문서 충돌 시 AGENTS.md > CONTRIBUTING.md > docs/process > 나머지를 적용했다. 코드·interfaces·에이전트 설정은 변경하지 않는다.
조사 중 병합된 [P3 PR #35](https://github.com/jaebeom/ROKEY_P3_A3/pull/35)의 기존 event_logger·run_log도 대조했다. E2는 단위 변환 호출부가 실제 필요할 때만 후보이며 로거를 새로 만들거나 대체하지 않는다.

## 1. P2 개요

- 전체 트리는 파일 1,232개다. `ros2/`는 robot·vision·task·interfaces, `src/`는 API·application·adapter로 구성된다.
- `scripts/`는 학습·측정·운영, `config/`는 장비·보정, `web/`·`services/`·`docker/`는 웹·서비스 실행, `shared/`는 계약, `tests/`는 검증 코드다.
- `docs/`·`inbox/`·`models/MANIFEST.md`에 설계·작업 기록·모델 식별 정보가 있고, `.cursor/`·`.github/` 및 루트 규칙 파일이 있다.
- README가 설명하는 시연은 M0609·RG2·D435i·YOLO와 웹/음성 입력을 연결한 물체 인식·pick & place다.
- 마지막 커밋은 2026-09-14 23:52:08 UTC, `56d8246`(PR #888 병합)이다.
- 실제 실행 기록 위치: `inbox/주제/마스터PC-작업기록/`, `docs/operations/master-pc-status.md`, `docs/validation/`.
- 시연·영상·이슈 위치: README의 실기 게이트·발표 항목과 연결된 PR/이슈. 영상 항목은 링크 자리이며 파일·해시는 없다고 적혀 있다.
- CI 위치: [run 34910759218][ci]. `evidence/`·`results/` 디렉토리는 전체 트리에서 찾지 못했다.
- 최근 커밋 50개·브랜치 181개·태그 참조 56개(버전 13개, submit 43개)를 조회했다. 직접 git 접근 실패로 `git log --oneline -50` 명령은 미실행이고 동일 범위 GitHub 커밋 목록을 읽었다.

## 2. 선별 표

각 경로의 `@56d8246`은 출처의 전체 SHA를 가리킨다. 합계 38항목: 그대로 2, 이름만 0, 참고 19, 제외 17.
'그대로' 두 항목도 명시한 순수 함수만 후보이며 파일 전체를 복사하지 않는다. 근거가 없는 것은 참고 이하로 제한했다.
[CI][ci]는 해당 SHA의 5개 job 성공을 확인한 기록으로 ROS·실기 성공을 뜻하지 않는다. 과거 장비 run은 당시 코드 근거이며 현 SHA 재현으로 격상하지 않는다.
M16의 jog 성공/실패 표현은 `docs/planning/milestones.md` 114행의 오타 정정과 시간대별 기록으로 구분된다. README도 전달 완료와 실제 집힘을 구분하므로 둘을 같은 성공으로 합치지 않았다.

### A. Isaac 런타임

없음

main 전체 경로와 ROS·scripts·src 소스를 검색했으나 Isaac standalone·OmniGraph·USD·Surface Gripper·Replicator·occupancy 추출 구현을 찾지 못했다. 계약 2.1·3·6의 `sim/standalone/`·`src/rokey_p3_description/`(simulation, 박세준)에 꽂을 후보 없음.

### B. 주행

없음

main에서 Nav2·AMCL·주행 맵·도킹·cmd_vel·keepout·speed 필터·Nova Carter 자산을 찾지 못했다. P2의 작업대 3D 스캔은 주행 맵이 아니다. 계약 2.2의 `src/rokey_p3_navigation/`(navigation, 이태규) 대상 없음. P3 dummy 조인트 구동은 별도 구현 대상이다.

### C. 팔

| P2 경로(커밋 SHA 포함) | 무엇을 하나(한 문장) | P3 목표(패키지 또는 디렉토리와 담당 레인) | 이식 방식 | P2 검증 근거 | 위험·주의 |
| --- | --- | --- | --- | --- | --- |
| C1 [`ros2/rokey_p2_robot/rokey_p2_robot/dsr.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_robot/rokey_p2_robot/dsr.py) | DSR ROS 2 API로 M0609 명령과 상태를 중계한다. | `src/rokey_p3_manipulation/` · manipulation(전제환) | 참고 | run 기록 [M16][m16] (당시 커밋) | 계약 2.3의 역할은 Refill뿐. 실기 DSR과 Isaac 제어는 다르며 현 SHA 전체의 실기 성공 근거가 아님. |
| C2 [`ros2/rokey_p2_robot/rokey_p2_robot/posx.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_robot/rokey_p2_robot/posx.py) | `rotation_matrix()`만 xyzw 쿼터니언을 정규화해 회전행렬로 바꾼다. | `src/rokey_p3_manipulation/` · manipulation(전제환) | 그대로 | run 기록 [CI 34910759218][ci] · `tests/test_posx_degenerate_split.py` | 선별 단위는 이 함수뿐. ZYZ·손목 임계값·나머지 파일 제외. 유한 입력은 호출부 책임이며 실제 호출 지점이 있을 때만 채택. |
| C3 [`ros2/rokey_p2_task/rokey_p2_task/worker.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_task/rokey_p2_task/worker.py) | 검출 자세를 받아 단계별 pick & place 요청을 실행한다. | `src/rokey_p3_manipulation/` · manipulation(전제환) | 참고 | README 에 동작 기술 · pick & place 구성 | ExecuteMotionStage·MoveLine·RobotSnapshot 등 계약에 없는 이름. 노드 이식 중단 대상이며 Refill 설계 참고만. |
| C4 [`ros2/rokey_p2_robot/rokey_p2_robot/onrobot.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_robot/rokey_p2_robot/onrobot.py) | RG2 명령·폭·파지 상태를 해석한다. | `src/rokey_p3_manipulation/` · manipulation(전제환) | 제외 | run 기록 [M17][m17] §2c 이후 (당시 구성) | P3 Surface Gripper와 장치·피드백이 다름. 과거 RG2 기록을 현 파일 또는 P3 파지 성공으로 보지 않음. |
| C5 [`ros2/rokey_p2_robot/rokey_p2_robot/tcp_handeye.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_robot/rokey_p2_robot/tcp_handeye.py) | 촬영 시각의 TCP 자세와 hand-eye 변환을 합성한다. | `src/rokey_p3_manipulation/` · manipulation(전제환) | 참고 | 근거 없음 · 구현·주석만 확인 | 계약 2.3·3은 이미지 stamp의 TF 사용. P2 보정행렬·허용 오차·M0609 프레임은 재사용 불가. |
| C6 [`ros2/rokey_p2_task/rokey_p2_task/motion/smooth_trajectory.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_task/rokey_p2_task/motion/smooth_trajectory.py) | M0609 명목 모델의 IK·FK와 궤적 검사를 계산한다. | `src/rokey_p3_manipulation/` · manipulation(전제환) | 참고 | run 기록 [CI 34910759218][ci] · `tests/test_smooth_trajectory.py` | 순수 모델 회귀검사이며 실기 보충 검증 아님. P2 동작 순서·한계값·URDF 상수와 UR5 제어는 이식하지 않음. |

### D. 인식

| P2 경로(커밋 SHA 포함) | 무엇을 하나(한 문장) | P3 목표(패키지 또는 디렉토리와 담당 레인) | 이식 방식 | P2 검증 근거 | 위험·주의 |
| --- | --- | --- | --- | --- | --- |
| D1 [`ros2/rokey_p2_vision/rokey_p2_vision/detection_node.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_vision/rokey_p2_vision/detection_node.py) | YOLO와 RGB-D로 검출 결과 및 자세 조회를 제공한다. | `src/rokey_p3_perception/` · manipulation(전제환) | 참고 | README 에 동작 기술 · YOLO 검출 노드 | 계약 2.4의 PouchDetectionArray와 구조가 다르고 depth·조회 서비스·파라미터가 미정. 노드 직접 이식 중단. |
| D2 [`ros2/rokey_p2_vision/rokey_p2_vision/letterbox.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_vision/rokey_p2_vision/letterbox.py) | 영상을 비율 유지 패딩하고 좌표를 역변환한다. | `src/rokey_p3_perception/` · manipulation(전제환) | 참고 | run 기록 [CI 34910759218][ci] · `tests/test_vision_letterbox.py` | P2 입력 크기와 호출 규약을 포함. P3 모델·영상 규격이 정해진 뒤 로직만 다시 작성. |
| D3 [`ros2/rokey_p2_vision/rokey_p2_vision/mapper.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_vision/rokey_p2_vision/mapper.py) | 추론 결과를 P2 Detection 필드로 변환한다. | `src/rokey_p3_perception/` · manipulation(전제환) | 참고 | 근거 없음 · 해당 변환의 run 연결 미확인 | ID·박스·position 스키마가 P3 optical pose·slot_index와 달라 이름 변경만으로 불가. |
| D4 [`scripts/train/train_tools_yolo.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/train/train_tools_yolo.py) | YOLO 학습과 데이터·모델 식별 기록을 생성한다. | `src/rokey_p3_perception/` · manipulation(전제환) · YOLO 학습 재범 | 참고 | run 기록 [M7-R1][m7] (당시 커밋) | 학습 식별자·해시 기록 방식만 참고. 공구 클래스·하이퍼파라미터·경로·가중치 제외. 새 의존성은 별도 심사. |
| D5 [`scripts/train/label_from_color.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/train/label_from_color.py) | 색 마스크로 공구 이미지의 YOLO 라벨 초안을 만든다. | `src/rokey_p3_perception/` · manipulation(전제환) | 참고 | 근거 없음 · 학습 run과 이 스크립트의 연결 미확인 | Replicator가 아니며 P3 봉투 검출기도 아님. HSV·면적 기준은 옮기지 않고 P3 색 검출 설계만 참고. |
| D6 [`scripts/handeye_npy_to_yaml.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/handeye_npy_to_yaml.py) | 보정행렬을 단위 표기가 있는 YAML로 변환한다. | `src/rokey_p3_perception/` · manipulation(전제환) | 참고 | run 기록 [CI 34910759218][ci] · `tests/test_handeye_units.py` | P3는 USD·TF 기준. P2 보정 프로파일·단위 추정 경계값은 제외하고 단위 명시 방법만 참고. |
| D7 [`config/calibration/handeye_gripper2camera.yaml@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/config/calibration/handeye_gripper2camera.yaml) | P2 그리퍼와 카메라의 실측 외부 보정을 담는다. | `src/rokey_p3_perception/` · manipulation(전제환) | 제외 | 근거 없음 · 보정 파일의 독립 run 연결 미확인 | 장치·장착 위치가 달라 수치 이식 불가. 파일 내용·보정값을 복사하지 않음. |
| D8 [`ros2/rokey_p2_vision/rokey_p2_vision/person_detection_node.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_vision/rokey_p2_vision/person_detection_node.py) | 사람 인식 결과를 물체 전달 대상 추정에 사용한다. | `src/rokey_p3_perception/` · manipulation(전제환) | 제외 | 근거 없음 · 해당 노드의 실기 run 연결 미확인 | P2 사람 전달과 P3 조제실 역할이 다름. 사람 인식은 계약 2.4에서 C 등급이며 v1 토픽 없음. |

### E. 오케스트레이션·측정

| P2 경로(커밋 SHA 포함) | 무엇을 하나(한 문장) | P3 목표(패키지 또는 디렉토리와 담당 레인) | 이식 방식 | P2 검증 근거 | 위험·주의 |
| --- | --- | --- | --- | --- | --- |
| E1 [`src/rokey_p2/application/delivery.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/src/rokey_p2/application/delivery.py) | 물체 전달 요청의 단계와 실패 처리를 진행한다. | `src/rokey_p3_orchestrator/` · orchestration(재범) | 참고 | run 기록 [CI 34910759218][ci] · offline dry-run | ADR 0001의 trip FSM이 우선. P2 상태·단계·BT·시나리오 논리를 복사하지 않음. |
| E2 [`ros2/rokey_p2_vision/rokey_p2_vision/latency.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/ros2/rokey_p2_vision/rokey_p2_vision/latency.py) | `processing_ms()`만 두 정수 나노초 시각의 차이를 밀리초로 계산한다. | `src/rokey_p3_orchestrator/` · orchestration(재범) | 그대로 | run 기록 [CI 34910759218][ci] · `tests/test_vision_latency.py` | 선별 단위는 이 함수뿐. P2 로그 형식·표본 제외·합격선 제외. 계약 6의 sim 시각·epoch 경계를 지키고 처리 지연을 배달 cycle_time으로 대체하지 않음. |
| E3 [`scripts/measure/processing_p95.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/measure/processing_p95.py) | P2 검출 로그에서 처리 지연 표본과 분위수를 읽는다. | `tools/` · orchestration(재범) | 참고 | run 기록 [M4pp·M5 재측정][m5] (당시 커밋) | 정규식·워밍업·분위수 규칙은 P2 정책. P3 protocol을 새로 정하지 않으며 이벤트 기반 측정 방식만 참고. |
| E4 [`scripts/dump_golden.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/dump_golden.py) | 재생 검증 입력과 식별 메타데이터를 저장한다. | `tools/` · orchestration(재범) | 참고 | run 기록 [M4pp·M5 재측정][m5] (기존 dump 사용) | 기존 입력을 쓴 기록이며 현 생성기 전체 검증은 아님. P3에는 tools/evidence.py·run manifest가 이미 있어 해시 추적 방식만 참고. |
| E5 [`scripts/compare_detections.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/compare_detections.py) | P2 검출 결과를 golden 결과와 비교한다. | `tools/` · orchestration(재범) | 제외 | run 기록 [M4pp·M5 재측정][m5] (당시 커밋) | P2 Detection·IoU·confidence 판정은 P3 전달 성공·평가자 판정이 아니므로 합격 기준 이식 불가. |

### F. 에이전트 설정

| P2 경로(커밋 SHA 포함) | 무엇을 하나(한 문장) | P3 목표(패키지 또는 디렉토리와 담당 레인) | 이식 방식 | P2 검증 근거 | 위험·주의 |
| --- | --- | --- | --- | --- | --- |
| F1 [`AGENTS.md@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/AGENTS.md) | 에이전트 역할·판단 순서·검증 및 병합 규칙을 지시한다. | 루트 `AGENTS.md` · 저장소 관리(재범) | 참고 | 근거 없음 · 규칙 텍스트 확인 | Ponytail 판단 순서만 참고. 로그 저장·승인 경계 충돌. P3 문장 변경은 재범이 직접. |
| F2 [`CLAUDE.md@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/CLAUDE.md) | Claude가 P2 규칙과 현황 문서를 읽도록 지시한다. | 루트 `CLAUDE.md` · 저장소 관리(재범) | 제외 | 근거 없음 · 규칙 텍스트 확인 | P3는 이미 @AGENTS.md와 observer 규칙이 있고 P2 inbox 증거 경로와 충돌. |
| F3 [`TASK.md@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/TASK.md) | 아키·백엔·프론·QA 세션 시작 문구와 경계를 제공한다. | `docs/process/` · 저장소 관리(재범) | 제외 | 근거 없음 · 안내 텍스트 확인 | P2 웹 역할·폴더는 P3 다섯 레인과 다름. P3 Git 가이드와 agent-workflow가 담당 경계를 이미 정의. |
| F4 [`.cursor/rules/architect-session.mdc@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.cursor/rules/architect-session.mdc) | 규격 파일을 다루는 Cursor 세션의 수정 범위를 제한한다. | `docs/process/` · 저장소 관리(재범) | 참고 | 근거 없음 · 설정 구문 확인 | glob에 따른 경계 안내 방식만 참고. 새 .cursor 디렉토리와 P2 폴더 규칙은 가져오지 않음. |
| F5 [`.cursor/rules/backend-session.mdc@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.cursor/rules/backend-session.mdc) | 백엔드 Cursor 세션의 수정 범위를 제한한다. | `docs/process/` · 저장소 관리(재범) | 참고 | 근거 없음 · 설정 구문 확인 | P2 src·services·FastAPI 규칙을 P3 ROS 패키지 레인에 적용할 수 없음. |
| F6 [`.cursor/rules/contract-first.mdc@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.cursor/rules/contract-first.mdc) | 모든 Cursor 세션에 P2 계약 우선 규칙을 포함시킨다. | `docs/process/` · 저장소 관리(재범) | 참고 | 근거 없음 · 설정 구문 확인 | P3 계약 v1·interfaces 변경 금지가 우선. P2 HTTP SSOT와 규격 PR 지시를 옮기지 않음. |
| F7 [`.cursor/rules/frontend-session.mdc@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.cursor/rules/frontend-session.mdc) | 프론트엔드 Cursor 세션을 웹 폴더에 제한한다. | `docs/process/` · 저장소 관리(재범) | 참고 | 근거 없음 · 설정 구문 확인 | P3 대응 웹 레인이 없음. 범위 안내 방식만 참고. |
| F8 [`.cursor/rules/qa-session.mdc@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.cursor/rules/qa-session.mdc) | QA Cursor 세션을 테스트 폴더에 제한한다. | `docs/process/` · 저장소 관리(재범) | 참고 | 근거 없음 · 설정 구문 확인 | P3 각 레인의 L1-L3 책임을 P2 별도 QA 폴더로 재편하지 않음. |
| F9 [`.github/CODEOWNERS@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.github/CODEOWNERS) | 특정 P2 파일의 리뷰 소유자를 지정한다. | `.github/` · 저장소 관리(재범) | 제외 | 근거 없음 · 자동 리뷰 요청 이력 미확인 | P2 사람·geometry.py 경로를 복사하지 않음. P3 레인 배정은 재범 소관. |
| F10 [`.github/pull_request_template.md@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.github/pull_request_template.md) | P2 PR 작성 시 검증·Ponytail 질문을 보여 준다. | `.github/` · 저장소 관리(재범) | 제외 | 근거 없음 · 템플릿 표시 동작 재실행 안 함 | P3 기존 V-Left·V-Right 템플릿과 중복이며 P2 역할·검사 명령은 다름. |
| F11 [`.github/workflows/ci.yml@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/.github/workflows/ci.yml) | PR과 main push에 P2 테스트·웹·Compose 검사를 실행한다. | `.github/` · 저장소 관리(재범) | 제외 | run 기록 [CI 34910759218][ci] · 5개 job 성공 | P3 저장소·evidence·ROS CI와 별개인 웹·Docker 의존성. 자동 실행 명령은 3절. |
| F12 [`docs/process/ponytail-audit-2026-08-28.md@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/docs/process/ponytail-audit-2026-08-28.md) | Ponytail 판단 순서로 수행한 P2 코드 감사 결과를 기록한다. | `docs/process/` · 저장소 관리(재범) | 제외 | 근거 없음 · 회고 문서이며 실행 도구 아님 | P2 과거 판단·수치를 P3 결정으로 옮기지 않음. 구성 설명의 출처로만 사용. |

### G. 셋업·운영

| P2 경로(커밋 SHA 포함) | 무엇을 하나(한 문장) | P3 목표(패키지 또는 디렉토리와 담당 레인) | 이식 방식 | P2 검증 근거 | 위험·주의 |
| --- | --- | --- | --- | --- | --- |
| G1 [`scripts/host-setup.sh@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/host-setup.sh) | 호스트의 장치·ROS 네트워크 설정을 준비한다. | `docs/setup/`, `tools/` · 저장소 관리(재범) | 제외 | 근거 없음 · 현 SHA 실행 기록 미확인 | P3 docs/setup/README.md·ros2-wired-network.md와 주제 중복. P2 CycloneDDS·장치 규칙과 P3 FastDDS 구성이 다름. |
| G2 [`scripts/compose-up.sh@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/compose-up.sh) | P2 Docker Compose 구성을 확인하고 기동한다. | `docs/runbooks/`, `tools/` · 저장소 관리(재범) | 제외 | 근거 없음 · 현 SHA 실행 기록 미확인 | P3 docs/runbooks/deployment.md가 배포를 정의. P2 Docker 자동 선택과 P3 승인 SHA·태그 배포가 다름. |
| G3 [`scripts/preflight.sh@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/preflight.sh) | 실행 전 상태를 검사하고 선택적으로 환경을 고친다. | `docs/runbooks/`, `tools/` · 저장소 관리(재범) | 제외 | 근거 없음 · 현 SHA 실행 기록 미확인 | P3 deployment.md와 점검 주제 중복. --fix의 프로세스 정리·웹 재시작·브랜치 갱신은 observer의 지정 배포를 대체할 수 없음. |
| G4 [`scripts/ros_orphans.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/ros_orphans.py) | 프로세스를 분류하고 명시적 옵션에서 잔여 프로세스를 종료한다. | `tools/` · 저장소 관리(재범) | 제외 | 근거 없음 · 현 SHA 실행 기록 미확인 | P3 deployment.md의 중지·재기동과 주제 중복. 실행 파일 이름 중심 분류는 다중 AMR 정상 인스턴스를 오판할 수 있고 --kill은 SIGTERM 뒤 SIGKILL도 사용. |
| G5 [`scripts/organize_env_backups.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/organize_env_backups.py) | 환경 파일 백업을 정리하고 선택적으로 이동한다. | `tools/` · 저장소 관리(재범) | 제외 | 근거 없음 · 현 SHA 실행 기록 미확인 | P3 config/local 운영과 불일치. P2 백업 디렉토리를 새 최상위에 만들지 않음. |
| G6 [`docs/operations/master-pc-runbook.md@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/docs/operations/master-pc-runbook.md) | P2 장비 기동·점검·복구 절차를 안내한다. | `docs/runbooks/` · 저장소 관리(재범) | 제외 | 근거 없음 · 문서 절차 전체의 현 SHA 재현 미확인 | P3 docs/runbooks/deployment.md와 중복. P2 웹·실기 드라이버·현장 수정 문맥은 observer 운영과 다름. |
| G7 [`scripts/inspect_offline_environment.py@56d8246`](https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/scripts/inspect_offline_environment.py) | Python 의존성과 GPU·모델 파일 메타데이터를 조회한다. | `docs/setup/`, `tools/` · 저장소 관리(재범) | 제외 | 근거 없음 · 실행 결과 미확인 | P3 docs/setup/host-inventory.md와 주제 중복. P2 pyproject·웹·모델 경로는 P3 Isaac/ROS 분리 환경과 다름. |

## 3. 에이전트 설정 상세

### 포니테일

설치된 스킬·도구가 아니라 AGENTS.md의 '필요성 → 기존 코드 → 표준 라이브러리 → 플랫폼 기본 기능 → 기존 의존성 → 국소 변경 → 최소 구현' 판단 순서다.
구성은 F1의 Ponytail full, F2의 Ponytail 검토, F10의 PR 질문, F12의 감사 기록이다. 실행 파일·hook·skill 디렉토리는 찾지 못했다.
P3에서는 기존 CONTRIBUTING.md·PR 템플릿의 재사용·의존성 점검과 비교하는 참고 자료다. 새 .claude·.cursor 디렉토리를 만들지 않으며 AGENTS.md·CLAUDE.md 문장은 재범만 바꾼다.
main에 .claude/·.codex/·별도 이슈 템플릿은 없다. 자동 프로세스 실행은 F11 GitHub Actions에 있으며 규칙 파일의 컨텍스트 포함과 구분한다.

### F1. AGENTS.md — 561줄

- 역할·판단 순서·검증·병합 규칙을 에이전트에 전달한다. 지침을 읽는 시점에 적용되며 별도 자동 실행 hook은 없다.
- 충돌 인용: P2 “긴 출력은 `inbox/주제/마스터PC-작업기록/`에 `.txt` 로 커밋하고” ↔ P3 AGENTS.md “원본 로그는 외부 저장소, 기록은 `evidence/runs/`. 증거를 `inbox/`에 넣지 않는다.”
- 추가 충돌: P2 “1 은 사람 검증을 거치지 않아도 됩니다.” ↔ P3 CONTRIBUTING.md “작성자 외 팀원 1명이 검토한 뒤 병합한다.”
- 판정: 참고. 판단 순서만 검토하며 P2 승인·실기 운영·수치 규칙은 제외한다.

### F2. CLAUDE.md — 165줄

- Claude의 시작 규칙으로 AGENTS.md·계획·현황을 읽게 하고 Ponytail 리뷰를 요구한다. 셸 명령을 실행시키는 hook 설정은 없다.
- 충돌 인용: P2는 `inbox/주제/마스터PC-작업기록/`를 “개별 작업의 명령과 출력 원문”의 근거로 안내한다 ↔ P3 AGENTS.md “증거를 `inbox/`에 넣지 않는다.”
- 판정: 제외. P3 CLAUDE.md의 “공통 규칙은 AGENTS.md 한 곳에서 관리한다.”와 observer 시작 규칙을 유지한다.

### F3. TASK.md — 322줄

- 사람이 역할별 세션 시작 문구를 복사하는 안내다. 파일 자체의 자동 hook·명령 실행은 없다.
- 세 기준 문서와 직접 충돌하는 문장보다는 P2 아키·백엔·프론·QA 및 웹 경로에 종속된 역할 배정이 문제다.
- 판정: 제외. P3의 패키지 레인·공용 파일 절차를 기존 Git 가이드에서 사용한다.

### F4. .cursor/rules/architect-session.mdc — 15줄

- `alwaysApply: false`, glob `shared/**/*,TASK.md,.cursor/rules/**`에 해당하는 Cursor 문맥에 규격 역할·허용 경로를 제공한다. 셸 자동 실행 없음.
- P3 세 기준 문서와 직접 충돌 문장 없음. 다만 P2 shared·TASK 경로 잠금은 P3 담당 경계를 구현하지 못한다.
- 판정: 참고. 파일별 범위 안내 방식만 참고하고 규칙 파일은 복사하지 않는다.

### F5. .cursor/rules/backend-session.mdc — 17줄

- `alwaysApply: false`, glob `src/**/*.py,tests/test_*.py,tests/ci/**/*.py,services/**/*.py`에 백엔드 범위를 제공한다. 완료 뒤 단위 검사·cURL 문서화를 지시하지만 hook 실행은 아니다.
- 충돌 인용: P2 “허용: `src/rokey_p2/`” ↔ P3 AGENTS.md “ROS 코드는 `src/rokey_p3_*/`, Isaac 런타임은 `sim/`.” P2 전체 백엔드 허용은 P3 한 레인 권한도 보장하지 못한다.
- 판정: 참고. FastAPI·HTTP·P2 폴더 규칙은 들여오지 않는다.

### F6. .cursor/rules/contract-first.mdc — 21줄

- `alwaysApply: true`라 모든 Cursor 문맥에 계약 지침을 포함한다. shared HTTP 계약·P2 IDL 선행 및 네 역할 경계를 지시하며 자동 프로세스 실행은 없다.
- 충돌 인용: P2 “HTTP DTO·경로의 단일 진실은 `shared/types.ts` 와 `shared/openapi.yaml` 이다.” ↔ P3 CLAUDE.md “자동 메모리에 남은 P2 판단이나 승인 전 가설은 P3 정책이 아니다.” P3에는 계약 v1·ADR 0001을 적용한다.
- 판정: 참고. 계약 우선 원칙만 참고하고 P2 규격 PR·새 이름·interfaces 변경 지시를 가져오지 않는다.

### F7. .cursor/rules/frontend-session.mdc — 15줄

- `alwaysApply: false`, glob `web/frontend/**/*`에 웹 폴더 수정과 P2 DTO 사용 지침을 제공한다. 자동 명령·hook 없음.
- P3 세 기준 문서와 직접 충돌 문장 없음. 해당 웹 패키지·역할이 P3 범위에 없다.
- 판정: 참고. 역할별 경계 표현 방식만 참고한다.

### F8. .cursor/rules/qa-session.mdc — 15줄

- `alwaysApply: false`, glob `tests/qa/**`에 QA 전용 수정·실기 접속 금지 지침을 제공한다. 자동 명령·hook 없음.
- P3 세 기준 문서와 직접 충돌 문장 없음. QA만 별도 폴더에 가두는 P2 분업은 P3 레인별 L1-L3 책임과 다르다.
- 판정: 참고. 범위 안내 방식만 참고한다.

### F9. .github/CODEOWNERS — 8줄

- P2 geometry.py의 소유자를 지정한다. GitHub가 해당 base의 CODEOWNERS를 적용하는 리뷰 요청 시 소유자 선택에 쓰며 셸 실행은 없다. 실제 요청 이력은 미확인이다.
- P3 세 기준 문서와 직접 충돌 문장 없음. P2 개인 계정·파일 책임은 P3 배정 근거가 아니다.
- 판정: 제외. 사람의 리뷰·승인을 대신 지정하거나 기록하지 않는다.

### F10. .github/pull_request_template.md — 38줄

- PR 생성 화면에 목적·규격·검증·Ponytail 질문을 채운다. 작성 안내이며 자동 명령·hook 없음.
- P3 세 기준 문서와 직접 충돌 문장 없음. P2의 검사·역할 문맥 대신 P3의 기존 V-Left·V-Right 틀을 사용해야 한다.
- 판정: 제외. 기존 P3 PR 템플릿과 중복이다.

### F11. .github/workflows/ci.yml — 276줄

- 모든 pull_request와 main push에서 자동 실행된다. changes·test·offline은 실행하고 frontend·compose-render는 취소되지 않았고 changes의 code가 false가 아닐 때 실행한다.
- changes: checkout 뒤 `git diff --name-only --no-renames` 결과를 `python3 scripts/ci/classify_ci_changes.py --github-output`에 전달한다. push·판별 불능은 전체 검사 쪽으로 처리한다.
- test: Python 준비 → `python -m pip install -e ".[dev]"` → `ruff format --check .` → `ruff check .` → `python scripts/ci/check_architecture_invariants.py` → `python scripts/ci/check_doc_links.py` → `pytest`.
- offline: `docker compose --env-file /dev/null -f compose.offline.yaml config --format json` 및 inline Python 검사 → `up --build -d --wait` → `python -S scripts/grasp_from_dump.py tests/fixtures/offline/slab.json` → `python scripts/run_delivery_standalone.py --dry-run --target-item screwdriver` → curl·Python으로 health/profile/home 검사. EXIT trap에서 logs·down을 실행한다.
- frontend: `npm ci` → `npm test` → `docker build` → 격리된 `docker run` → `docker exec ... node -e` 페이지 fetch 검사. EXIT trap에서 logs·rm -f를 실행한다.
- compose-render: `docker compose config`를 기본·compose-worker·compose-scan-worker·camera·real 프로파일별로 실행하고 Python·jq·grep으로 라벨·환경·서비스·릴레이 명령을 검사한다. 실제 로봇을 켜는 job은 아니다.
- P3 세 기준 문서와 직접 충돌하는 서술 문장은 없다. 실행 대상은 P2 웹·Compose·pytest이며 P3 저장소/evidence/ROS 검사 대체물이 아니다.
- 판정: 제외. 새 의존성·자동 기동을 가져오지 않는다.

### F12. docs/process/ponytail-audit-2026-08-28.md — 31줄

- P2 과거 감사의 범위·판단·후속 측정을 기록한다. 자동 로딩 설정·hook·명령 실행은 없다.
- P3 세 기준 문서와 직접 충돌 문장 없음. 과거 P2 판단은 P3 승인이나 수치가 아니다.
- 판정: 제외. Ponytail이 무엇이었는지를 확인하는 출처로만 둔다.

## 4. 이식 우선순위 제안

실물 연동 참고를 먼저 두되, 실제 코드 이식 가능 판정은 C2·E2의 명시한 함수뿐이다. A·B의 일정은 P2 자산으로 앞당길 근거가 없다.

1. C1·C2·C5·C6 — M0609 제어·좌표·궤적 API를 참고하고 C2만 호출부가 필요할 때 이식한다. 9/18 manipulation의 M0609 제어 확인, 9/19 보충 궤적·실물 칸을 앞당기는 후보.
2. D1·D2·D3·D5 — 전처리·색 마스크 방식을 참고해 기존 pouch_detector 안을 P3 계약으로 작성한다. 9/18 벨트 끝 픽과 9/20 픽 안정화 칸의 인식 연결 준비.
3. E2·E3 — 기존 event_logger·run_log를 사용하며 나노초 차이의 단위 변환이 필요할 때만 E2 함수를 이식한다. 9/17 v0.2.0 스텁 Event 연결, 9/20 v0.3.0 지표 수집 칸 준비. 로거 구현 완료분을 이식 효과로 세지 않는다.
4. D4 — 학습 입력·모델 해시를 남기는 방식을 참고한다. 9/19 Replicator 봉투 데이터 이후 YOLO 학습 시작 칸을 지원하며 P2 공구 모델은 가져오지 않는다.
5. F1·F4-F8 — 기존 P3 규칙과 범위 안내를 비교하는 문서 검토만 마지막에 둔다. 9/20 릴리즈 리뷰·9/21 시연 준비의 혼선 감소 후보이며 일정 단축은 미검증이다.

## 5. 계약에 없는 이름

직접 이식 검토에서 확인한 미대응 식별자는 **31개**다. 아래는 추가 승인안이 아니라 해당 P2 노드를 그대로 옮길 수 없는 이유다. C3·D1 등은 v1.1 여부가 정해지기 전 이식하지 않는다.

| 출처·종류 | P2 이름 | 처리 |
| --- | --- | --- |
| C3 서비스·토픽 | `/rokey/task/execute_motion_stage`, `/robot_control_node/move_line`, `/rokey/robot/snapshot` | Refill 내부 설계 참고만. P2 서비스·구독 노드는 이식 보류. |
| C3 타입 | `ExecuteMotionStage`, `MoveLine`, `RobotSnapshot` | 기존 Refill 경계 밖의 P2 전용 타입을 interfaces에 추가하지 않음. |
| D1 입력·조회 | `/camera/camera/aligned_depth_to_color/image_raw`, `/rokey/vision/get_detection_pose`, `/rokey/vision/get_grasp_candidates` | v1 손 카메라는 RGB·CameraInfo. depth·동기 조회 서비스는 채택 보류. |
| D1 타입 | `Detection`, `DetectionArray`, `GraspCandidate`, `GetDetectionPose`, `GetGraspCandidates` | PouchDetectionArray로 다시 작성하며 P2 IDL은 이식하지 않음. |
| D1 파라미터 | `camera_topic`, `model_path`, `min_confidence`, `class_allowlist`, `source_model`, `model_version`, `aligned_depth_topic`, `color_camera_info_topic`, `depth_scale`, `table_config_path`, `snap_solve`, `geometry_blobs` | 필요 항목만 재범의 v1.1 판단 대상. 기본값·임계값 제안 없음. |
| C3 파라미터 | `handeye_yaml`, `pnp_yaml` | P3 고정 보충 자세·TF 설계가 우선이며 P2 파일 설정을 끌어오지 않음. |
| C3·C5 M0609 프레임 | `base_link`, `tcp`, `link_6` | M0609 베이스·TCP를 AMR/UR5 프레임으로 단순 치환할 수 없음. |

이미 대응 경계가 있는 RGB·CameraInfo·검출 발행은 각각 `/amr_1/hand_camera/image_raw`·`/amr_1/hand_camera/camera_info`·`/amr_1/hand_camera/pouches`를 사용해야 하며, 구조·역할까지 일치한다는 뜻은 아니다.
계약에 이미 적힌 Refill·ScanTag·BeltState 등의 구현/IDL 보완 문제는 이 목록의 '새 이름'으로 중복 집계하지 않았다. 제외 자산의 RG2·웹·음성 API 전체는 열거하지 않았다.

## 6. 결정할 질문

1. 2단계에서 어느 항목·순서를 승인할 것인가? **추천: C2(함수만, manipulation) → E2(함수만, orchestration)** 두 PR로 한정하고 실제 호출부 필요성이 확인된 항목만 시작한다.
2. P2 서비스·depth·M0609 프레임을 요구하는 C3·C5·D1도 코드 이식 대상으로 삼을 것인가? **추천: 이번 이식에서는 보류**하고 P3 Refill·TF·RGB 계약 안의 신규 구현 참고로만 사용한다. 새 이름이 필요하면 재범의 별도 v1.1 결정 뒤 재검토한다.

## 7. 제외 목록

- C4 onrobot.py: RG2 구동·상태는 P3 Surface Gripper와 다르다.
- D7 handeye_gripper2camera.yaml: P2 실측 보정 수치를 P3 장착에 사용할 수 없다.
- D8 person_detection_node.py: P3 조제실 범위와 다르고 v1 사람 인식 토픽이 없다.
- E5 compare_detections.py: P2 검출 비교 합격 기준을 P3 배달 판정으로 옮길 수 없다.
- F2 CLAUDE.md: P3의 단일 AGENTS·observer 규칙과 inbox 증거 분리가 우선이다.
- F3 TASK.md: P2 웹 중심 네 역할은 P3 다섯 레인과 맞지 않는다.
- F9 CODEOWNERS: P2 개인 계정·파일 책임을 P3 리뷰 담당으로 이전할 수 없다.
- F10 pull_request_template.md: P3 기존 검증 계층 템플릿과 중복이다.
- F11 ci.yml: P2 웹·Compose 자동 실행 및 의존성이 P3 검사 체계와 다르다.
- F12 ponytail-audit-2026-08-28.md: P2 과거 감사 결과·수치는 P3 결정이 아니다.
- G1 host-setup.sh: P3 네트워크 문서와 중복이며 DDS·장치 구성이 다르다.
- G2 compose-up.sh: P3 지정 SHA·태그 배포 절차와 다르다.
- G3 preflight.sh: P3 점검 절차와 중복이며 자동 수정·갱신 동작이 있다.
- G4 ros_orphans.py: P3 중지·재기동 절차와 중복이며 다중 AMR 프로세스 오분류 위험이 있다.
- G5 organize_env_backups.py: P2 환경 백업 구조와 새 최상위 폴더를 들여오지 않는다.
- G6 master-pc-runbook.md: P3 배포·진단·롤백 문서와 중복이고 현장 수정 문맥이 다르다.
- G7 inspect_offline_environment.py: P3 장비 목록과 중복이며 P2 의존성·모델 경로에 묶인다.

## 8. 미조사

- main 외 180개 브랜치의 본문·태그별 소스 트리. `chore/ponytail-devops@997bcc158ae71dd6f2a393d19431f11174ee344e`는 설정 경로 트리만 대조했다.
- `docs/reference/` 원본 교재·노트북·바이너리, `inbox/` 전체 원문, 외부 로그·rosbag·영상·가중치·데이터셋 및 연결 이슈 전체 대화.
- `web/`·`services/`·`shared/`·`docker/`의 개별 동작과 음성 경로. main 전체 경로는 확인했고 ROS·scripts·src 소스 검색과 표의 후보를 우선 읽었다.
- P2 실기 run 재실행, P3 ROS·colcon·Isaac L2/L3는 미실행이다. 이 환경에는 해당 런타임이 없다.
- 경로 `scripts/handeye_check.py`, `scripts/measure/estop_entry.py`, `scripts/start_practice.sh`, `scripts/verify_iface_bridge.md`, `src/rokey_p2/api/dialog_http.py`에 비밀값 있음, 확인 필요.

[ci]: https://github.com/jaebeom/ROKEY_P2_B2/actions/runs/34910759218
[m16]: https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/inbox/%EC%A3%BC%EC%A0%9C/%EB%A7%88%EC%8A%A4%ED%84%B0PC-%EC%9E%91%EC%97%85%EA%B8%B0%EB%A1%9D/2026-09-06_1633_M16-%EC%8B%A4%EB%AA%A8%EC%85%98-home-jog-stop-estop.md
[m17]: https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/inbox/%EC%A3%BC%EC%A0%9C/%EB%A7%88%EC%8A%A4%ED%84%B0PC-%EC%9E%91%EC%97%85%EA%B8%B0%EB%A1%9D/2026-09-07_1638_M17-RG2-open-close-%EC%8B%A4%ED%96%89.md
[m5]: https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/inbox/%EC%A3%BC%EC%A0%9C/%EB%A7%88%EC%8A%A4%ED%84%B0PC-%EC%9E%91%EC%97%85%EA%B8%B0%EB%A1%9D/2026-09-04_1602_M4pp-%ED%9A%8C%EA%B7%80-M5-%EC%9E%AC%EC%B8%A1%EC%A0%95.md
[m7]: https://github.com/jaebeom/ROKEY_P2_B2/blob/56d8246035e7116e99da347839457f03b66573de/inbox/%EC%A3%BC%EC%A0%9C/%EB%A7%88%EC%8A%A4%ED%84%B0PC-%EC%9E%91%EC%97%85%EA%B8%B0%EB%A1%9D/2026-09-04_1509_M7-R1-1%EC%B0%A8%EA%B2%B0%EA%B3%BC.md
