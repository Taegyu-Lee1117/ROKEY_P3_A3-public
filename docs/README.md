# 문서

프로젝트 소개와 팀 구성은 [루트 README](../README.md)에 있다. 정리 전 자료는 [`inbox/`](../inbox/README.md).

## 처음 읽는 순서

1. [우리 셋업](setup/README.md) — PC 구성, 세 개의 네트워크, 왜 이렇게 생겼나
2. [장비 목록과 IP](setup/host-inventory.md) — 내 주소가 뭔지
3. [시나리오](planning/scenario.md) — 무엇을 만드는가. **확정 문서.** [일정](planning/schedule.md)은 그 항목을 날짜에 넣는 문서. [첫날 확인 항목](planning/first-day-checks.md)은 D1 스파이크. [기획서](planning/p3-project-plan.md)는 제안이며 시나리오와 충돌하면 시나리오가 우선
4. [Git 시작 가이드](process/git-start-guide.md) — 브랜치 만들고 PR 올리는 법. Git 이 처음이면 여기
5. [개발 프로세스](process/development-process.md) — 이슈 → PR → 배포 → 측정의 한 바퀴

## 목적별

| 목적 | 문서 |
| --- | --- |
| 셋업 | [셋업 설명](setup/README.md), [장비 목록](setup/host-inventory.md), [유선망 절차](setup/ros2-wired-network.md), [Tailscale](setup/tailscale.md), [워크스페이스](process/workspace-layout.md) |
| 기획 | [시나리오](planning/scenario.md), [제안·P0 M0609 레일·팔 최적화와 안정성 개선 계획](planning/m0609-rail-arm-optimization-plan.md), [기획서](planning/p3-project-plan.md), [기획 검토 의견](planning/plan-review.md), [일정](planning/schedule.md), [첫날](planning/first-day-checks.md), [조제실 장면 변경 계획](planning/pharmacy-scene-v2-plan.md), [비전 데이터·이상 탐지 계획](planning/vision-data-and-anomaly-plan.md), [P7 마스터 PC 운영: 안정형 A / 고도화형 B](planning/two-master-final-stage-plan.md), [UR5 약포지 피킹·병원 배송 구현 계획](planning/ur5-hospital-delivery-implementation-plan.md), [기능 통합·리소스 최적화 2단계 계획](planning/integration-resource-two-phase-plan.md), [빈월드·병원 씬 통합 상세](planning/mock-hospital-world-integration-plan.md), [컨베이어 감지·정지·피킹 CPS 계획](planning/conveyor-cps-integration-plan.md), [P3-STAT 응급 물품 항공 배송 계획 — S0/S1 우선·후속 확장](planning/p3-stat-implementation-plan.md) |
| 작업 방식 | [무엇이 어디에](process/README.md), [Git 시작 가이드](process/git-start-guide.md), [개발 프로세스](process/development-process.md), [에이전트 역할](process/agent-workflow.md), [이름 규칙](process/naming.md), [저장소 구조](process/repository-layout.md), [inbox](process/inbox.md) |
| 설계 계약 | [architecture](architecture/README.md) — 토픽·프레임·시간·실패 동작. [배송 한 바퀴 v1](architecture/delivery-contract-v1.md) |
| 측정 | [지표 정책](policy/metrics.md), [실험 protocol](../experiments/README.md), [실행 기록](../evidence/README.md) |
| 운영 | [마스터 배포·롤백](runbooks/deployment.md), [병원 월드 데모(초안)](runbooks/hospital-demo.md), [master02 M0609 보충 장면(고정 받침)](runbooks/master02-m0609-refill-stage.md), [master02 스텁 없는 조제실](runbooks/master02-pharmacy-stack.md), [실습 기록](practice/README.md), [조제기·병원 정합 진단](analysis/2026-09-22-dispenser-hospital-alignment.md) |
| 결정 | [ADR](adr/README.md) — 되돌리기 어려운 결정, [RFC](rfc/README.md) — 결정 전 제안, [분석](analysis/README.md)([노드 구성](analysis/node-topology-v1.md), [통신 경로·상태 소유권](analysis/communication-state-inventory-v1.md), [A1-A4 기술 검토](analysis/2026-09-18-jaebeom-a1-a4-codex-review.md)) |
| 참고 | [강사 평가 기준](reference/tutor/evaluation.md), [외부 자료](reference/README.md), [구조 조사 근거](process/foundation-research.md), [GitHub 설정](process/github-governance.md) |
| 작성 틀 | [계약](templates/contract.md), [진단](templates/diagnostic.md), [증거 검토](templates/evidence-review.md), [배포 기록](templates/deployment.md), [inbox 메모](templates/inbox-note.md) |

## 용어

문서에 반복해서 나오는 말. 처음 보면 여기서 찾는다.

| 용어 | 뜻 |
| --- | --- |
| **D1-D8** | 작업일 번호. D1 = 9/15, D5 = 9/21 1차 시연, D8 = 9/29 최종 시연, 9/30 최종 발표. 9/24-9/28 추석은 원격 작업. [일정](planning/schedule.md) |
| **Phase / 릴리즈 태그** | 일정의 단계. Phase 가 끝나면 `main` 에 `v0.x.0` 태그를 찍고 시연·배포는 태그로만 한다. [릴리즈 규칙](planning/schedule.md#릴리즈-규칙) |
| **G0-G3** | 기획서의 단계. G0 스파이크, G1 최소 사이클, G2 확장, G3 평가. D 와의 대응은 일정 문서 |
| **스파이크** | "되는지 안 되는지"만 빠르게 찔러보는 실험. 코드는 버려도 된다 |
| **L1 / L2 / L3** | 테스트 계층. L1 순수 로직(`colcon test`), L2 ROS 인터페이스(`colcon test`), L3 Isaac Sim 시나리오(마스터에서 수동) |
| **harness** | GPU 없이 저장소 규칙만 검사하는 자동 검사. `python3 tools/check_repository.py` 등. 모든 PR 에서 돈다 |
| **pilot** | 측정 방법과 목표가 말이 되는지 보는 탐색 실행. 결과는 최종 평가에 안 들어간다 |
| **acceptance** | 사전에 고정한 기준으로 하는 최종 평가 실행. D7 (9/23), 추석 중 원격 반복은 선택 |
| **protocol** | 실험 설계 파일 (`experiments/protocols/*.json`). 무엇을 어떻게 몇 번 재고 합격선이 뭔지 |
| **frozen** | protocol 을 더 이상 안 바꾸기로 하고 머지한 상태. 이후 바꾸려면 새 파일 |
| **run** | 실행 한 번의 기록 (`evidence/runs/*.json`). 어떤 커밋·씬·설정으로 돌려서 무슨 결과가 났는지 |
| **artifact / raw** | 로그·rosbag·영상 원본. Git 에 안 넣고 외부 저장소에 두고 해시로 연결 |
| **manifest** | run 파일을 가리키는 다른 말. 원본이 어디 있고 해시가 뭔지 적은 목록 |
| **supersedes** | 잘못 적힌 run 을 고칠 때 옛 파일을 지우지 않고 새 파일에서 "이걸 대체함"이라고 가리키는 것 |
| **master01 / dev01** | 장비 별칭. 기록에서 사람 이름 대신 쓴다. [장비 목록](setup/host-inventory.md) |
| **observer** | 마스터 PC 에 붙은 에이전트의 역할. 배포·실행·수치 수집만 하고 코드를 안 고친다 |
| **ADR / RFC** | ADR = 되돌리기 어려운 결정의 기록. RFC = 아직 결정 안 된 제안 |
| **RTF** | Real-Time Factor. 시뮬레이션 시간 ÷ 실제 시간. 1.0 이면 실시간 |

## 디렉토리

| 디렉토리 | 내용 |
| --- | --- |
| `setup/` | 장비·네트워크 구성과 설정 절차 |
| `planning/` | 시나리오, 기획, 일정, 첫날 체크 |
| [`process/`](process/README.md) | 작업 방식, 역할, 이름 규칙 |
| `policy/` | 측정과 합격 판정 규칙 |
| `architecture/` | 인터페이스 계약 |
| `runbooks/` | 마스터에서 반복하는 운영 절차 |
| [`practice/`](practice/README.md) | `master02` 에서 사람이 돌린 실습 기록(9/18 부터). evidence 가 아니다 |
| `images/` | 문서에 넣는 이미지(`images/practice/` 는 실습 캡처) |
| `analysis/` | 실행 기록에서 끌어낸 해석 |
| `adr/`, `rfc/` | 결정 이력, 제안 |
| `templates/` | 문서 작성 틀 |
| `reference/` | 강사·외부 자료. Markdown 만 추적 |
| [`presentation/`](presentation/README.md) | 9/30 최종 발표 자료 — 점수표 대응표, 챌린지 리포트. 결정이 아니다 |
| [`reha/`](reha/README.md) | 리하(리얼 하스피탈) 회차 기록. 병원 운영을 실제처럼 돌린 회차다. 회차 하나에 파일 하나다(#576). evidence 가 아니다 |

문서를 추가하면 이 표에 같이 추가한다.
