# ROKEY P3 A3

Isaac Sim 기반 병원 약제 물류 시뮬레이션. 마스터 PC 2대 + 개인 노트북 4대, ROS 2 Jazzy.
시나리오는 [시나리오 문서](docs/planning/scenario.md)에서 확정했다(9/16). 기획서의 나머지는 [제안 상태](docs/planning/p3-project-plan.md)다.

## 팀

| 이름 | 역할 | PC |
| --- | --- | --- |
| 임재범 | orchestration 주, manipulation 부, 저장소 관리 | `dev01` |
| 전제환 | 팀장, manipulation 주 | `dev02` |
| 이태규 | navigation 주, simulation 부 | `dev03` |
| 박세준 | simulation 주 | `dev04` |

역할별로 맡는 일은 [일정의 담당 표](docs/planning/schedule.md#담당), 단독 영역 규칙은 [Git 가이드](docs/process/git-start-guide.md#담당-다섯-자리--내-폴더만-고친다). PC 별칭과 IP 는 [장비 목록](docs/setup/host-inventory.md).

## 처음 읽을 것

1. [우리 셋업](docs/setup/README.md) — PC 구성, 세 개의 네트워크, 왜 이렇게 생겼나
2. [시나리오](docs/planning/scenario.md) — 무엇을 만드는가. 물품 단위, 배송 유형, 종료 상태
3. [첫날 확인 항목](docs/planning/first-day-checks.md) — 오늘 할 것
4. [일정](docs/planning/schedule.md) — 날짜별 목표와 완료 판정
5. [Git 시작 가이드](docs/process/git-start-guide.md) — 브랜치 만들고 PR 올리는 법
6. [개발 프로세스](docs/process/development-process.md) — 이슈 → PR → 배포 → 측정
7. [용어](docs/README.md#용어) — 모르는 말이 나오면

## 빠른 시작

Ubuntu 24.04 + ROS 2 Jazzy. 저장소 자체가 colcon 워크스페이스다.

```bash
git clone https://github.com/jaebeom/ROKEY_P3_A3.git
cd ROKEY_P3_A3
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
```

여러 PC 로 통신하려면 [ROS 2 유선 폐쇄망 구성](docs/setup/ros2-wired-network.md)을 먼저 마친다.
**저장소 상위 폴더에서 빌드하면 설치본이 두 벌 생긴다** — [워크스페이스 배치](docs/process/workspace-layout.md).
Isaac Sim 은 ROS 를 source 하지 않은 별도 터미널에서 띄운다 — [`sim/README.md`](sim/README.md).

PR 을 올리기 전에 저장소 검사를 돌린다. GPU·ROS 없이 Python 만 있으면 된다.

```bash
python3 tools/check_repository.py
python3 tools/evidence.py validate --base origin/main
python3 -m unittest discover -s tests
ruff check .          # pipx install ruff==0.15.8
```

## 저장소 구조

| 디렉토리 | 내용 | 언제 쓰나 |
| --- | --- | --- |
| [`src/`](src/README.md) | ROS 2 패키지, USD 씬 | 코드 작성. 지금부터 |
| [`sim/`](sim/README.md) | Isaac Sim 실행 스크립트, L3 테스트 | 마스터 1 에서 실행 |
| [`docs/`](docs/README.md) | 셋업, 기획, 프로세스, 계약, 결정 | 지금부터 |
| [`config/`](config/README.md) | 배포 설정. `local/` 은 커밋 안 함 | D2 배포부터 |
| [`experiments/`](experiments/README.md) | 실험 설계(protocol) | D4 pilot 부터 |
| [`evidence/`](evidence/README.md) | 실행 기록, 검토, 배포 이력 | D4 pilot 부터. **D7 acceptance 는 필수** |
| [`tools/`](tools/README.md), [`tests/`](tests/README.md), [`schemas/`](schemas/README.md) | 저장소 자동 검사와 기록 형식 | 건드릴 일 거의 없음 |
| [`inbox/`](inbox/README.md) | 정리 전 메모·받은 자료 | 아무 때나 |

원본 로그·rosbag·영상·가중치는 Git 에 넣지 않는다. 외부 저장소에 두고 `evidence/` 에 위치와 해시만 적는다.

## 작업 규칙

- 개인 작업은 **폴더가 아니라 브랜치**로 나눈다 — `feat/<주제>`, `fix/...`, `docs/...`
- ROS 2 코드는 전부 `src/rokey_p3_*` 패키지로. USD 는 `src/rokey_p3_description/`
- **구현 전에 합격 조건을 먼저 정한다** — [개발 프로세스](docs/process/development-process.md)
- 마스터 PC 의 Claude Code 는 배포 지원과 수치 확인만 한다. 코드 수정은 클라우드 세션의 PR 로 — [에이전트 역할](docs/process/agent-workflow.md)
- 자세한 절차는 [CONTRIBUTING.md](CONTRIBUTING.md). 에이전트 규칙은 [AGENTS.md](AGENTS.md)
