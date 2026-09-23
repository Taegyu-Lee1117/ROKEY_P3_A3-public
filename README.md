# ROKEY P3 A3

Isaac Sim 기반 병원 약제 물류 시뮬레이션. 마스터 PC 2대 + 개인 노트북 4대, ROS 2 Jazzy.
시나리오는 [시나리오 문서](docs/planning/scenario.md)에서 확정했다(9/16). 기획서의 나머지는 [제안 상태](docs/planning/p3-project-plan.md)다.

## 팀

| 이름 | GitHub | 역할 | PC |
| --- | --- | --- | --- |
| 임재범 | [@jaebeom](https://github.com/jaebeom) | orchestration 주, manipulation 부, 저장소 관리 | `dev01` |
| 전제환 | [@JeonJehwan](https://github.com/JeonJehwan) | 팀장, manipulation 주 | `dev02` |
| 이태규 | [@Taegyu-Lee1117](https://github.com/Taegyu-Lee1117) | navigation 주, simulation 부 | `dev03` |
| 박세준 | [@parksejun12](https://github.com/parksejun12) | simulation 주 | `dev04` |

역할별로 맡는 일은 [일정의 담당 표](docs/planning/schedule.md#담당), 단독 영역 규칙은 [Git 가이드](docs/process/git-start-guide.md#담당-다섯-자리--내-폴더만-고친다). PC 별칭과 IP 는 [장비 목록](docs/setup/host-inventory.md).

## 처음 읽을 것

1. [우리 셋업](docs/setup/README.md) — PC 구성, 세 개의 네트워크, 왜 이렇게 생겼나
2. [시나리오](docs/planning/scenario.md) — 무엇을 만드는가. 물품 단위, 배송 유형, 종료 상태
3. [첫날 확인 항목](docs/planning/first-day-checks.md) — 오늘 할 것
4. [일정](docs/planning/schedule.md) — 날짜별 목표와 완료 판정
5. [Git 시작 가이드](docs/process/git-start-guide.md) — 브랜치 만들고 PR 올리는 법
6. [개발 프로세스](docs/process/development-process.md) — 이슈 → PR → 배포 → 측정
7. [용어](docs/README.md#용어) — 모르는 말이 나오면

## 실행 절차 — Isaac 없이 스텁 한 바퀴

Isaac Sim 없이 ROS 2 노드만으로 배송 한 바퀴를 돌린다.
시뮬레이터·주행·팔·인식 자리는 스텁 서버가 같은 토픽·서비스·액션 이름으로 대신한다([`rokey_p3_bringup`](src/rokey_p3_bringup/README.md)).
명령마다 누가 어디서 돌려 확인했는지는 이 절 끝의 [확인 출처](#확인-출처)에 있다.

### 1. 전제

- Ubuntu 24.04 + ROS 2 Jazzy(`/opt/ros/jazzy`), `colcon`, `git`, Python 3. 또는 docker 이미지 `ros:jazzy-ros-base-noble`.
- 저장소는 익명 HTTPS 로 받을 수 없다(2026-09-17 확인). 접근 권한이 있는 GitHub 계정으로 받는다.

```bash
git clone https://github.com/jaebeom/ROKEY_P3_A3.git
cd ROKEY_P3_A3
```

docker 를 쓰면 받은 폴더에서 컨테이너에 들어간다. 2단계부터는 컨테이너 안에서 한다. Ubuntu 24.04 + Jazzy 에서 바로 하면 이 명령은 건너뛴다.

```bash
docker run --rm -it --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD":/work -w /work ros:jazzy-ros-base-noble bash
```

### 2. 빌드

CI(`.github/workflows/ci.yml`)와 같은 명령이다. 저장소 폴더 자체가 colcon 워크스페이스다.

```bash
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --event-handlers console_direct+
```

끝에 `Summary: 7 packages finished` 가 나오면 된다.
**저장소 상위 폴더에서 빌드하면 설치본이 두 벌 생긴다** — [워크스페이스 배치](docs/process/workspace-layout.md).

### 3. 테스트

```bash
source install/setup.bash
colcon test --event-handlers console_direct+
colcon test-result --verbose
```

끝에 `0 errors, 0 failures` 가 나오면 된다. 테스트 수는 커밋마다 다르다.
L2 스텁 한 바퀴 테스트(`src/rokey_p3_bringup/test/test_stub_loop.py`)도 여기서 돈다.

### 4. 스텁 한 바퀴

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch rokey_p3_bringup stub_loop.launch.py
```

성공이면 아래 순서로 보인다.

1. `order_generator` 로그에 `Deliver 결과 success=True [ord-0002=DELIVERED]` 가 찍힌다. 기본 주문 풀의 첫 요청이 `ord-0002`(긴급)다.
2. 요청은 한 건만 보낸다(`max_requests` 기본 1). launch 는 스스로 끝나지 않는다. **Ctrl+C(SIGINT) 로 멈춘다.**
   `docker stop`, 셸의 `kill -TERM`, tmux 창 닫기로 내린 실행에서는 `orders.jsonl`·`meta.json` 이 남지 않았다([확인 출처](#확인-출처)). tmux·docker 에서 멈추는 법은 [배포 runbook 의 중지](docs/runbooks/deployment.md#중지).
3. run 기록은 `$HOME/.ros/rokey_p3/runs/<run-id>/` 에 생긴다. `ROS_HOME` 을 정했으면 그 아래, `log_dir:=<경로>` 를 주면 그 경로다.
   도는 동안에는 `events.jsonl`, `order_status.jsonl`, `cabinet.jsonl` 이 있다. 멈춘 뒤에 `orders.jsonl`, `meta.json` 이 더 생긴다.
   이 파일은 실행 확인·검증용 기록이며 현재 로봇 상태나 작업명령을 관리하는 DB가 아니다. 메모리 상태, run 기록, JSON 통신 형식의 구분은 [orchestrator 설명](src/rokey_p3_orchestrator/README.md#실행-상태와-json의-역할-현재-구현)에 있다.
4. 멈춘 뒤 판정을 본다.

```bash
cat "$HOME"/.ros/rokey_p3/runs/*/orders.jsonl
```

`"state": "SUCCESS"` 와 `"cabinet_id": "bed_a2/cabinet"` 이 보이면 성공이다.
이 `SUCCESS` 는 오케스트레이터의 주장(`DELIVERED`)이 아니다. 스텁 시뮬레이터의 보관함 관측으로 `event_logger` 가 쓴 것이다([계약 8절](docs/architecture/delivery-contract-v1.md#8-검증)).
`events.jsonl` 의 이벤트는 [계약 2.6절](docs/architecture/delivery-contract-v1.md#26-이벤트-누가-무엇을-내는가)의 한 바퀴에 긴급 요청의 `ARRIVING` 이 더해진 22개다.
run 을 여러 번 돌렸으면 `runs/` 아래 가장 최근 디렉토리를 본다.

상황에 따라 주는 인자. 전체 인자 표는 [`rokey_p3_bringup`](src/rokey_p3_bringup/README.md)에 있다.

- `run_host:=master01` 또는 `run_host:=master02`: evidence 로 남길 run. 비우면 run ID 의 호스트 칸이 hostname 이 되어 [evidence run ID 규칙](schemas/README.md)에 안 맞는다.
- `publish_clock:=false`: Isaac 브릿지가 `/clock` 을 낼 때. 스텁 시뮬레이터가 `/clock` 을 내지 않고 브릿지 시계를 따른다.
- `emulate_m0609:=false`: 브릿지가 `/m0609/joint_states`·`/m0609/gripper/holding` 을 낼 때.
- `pharmacy_only:=true`: 조제실 구간만 돈다. 주문은 `HOLD_RETURN`(reason `pharmacy_only`)으로 끝나고 `Deliver` 결과는 `success=False` 다. 1차 시연 범위에서는 이것이 정상 종료다.
- `dispenser_file:=<yaml>`: 조제기 재고 파일. 비우면 패키지의 `config/dispenser.yaml`. 보충(`REFILL_REQUESTED`)을 보려면 슬롯 a 의 count 1, b 의 count 0 인 파일을 준다([pilot protocol](experiments/protocols/pharmacy-lap-pilot-v1.json) purpose 7).
- `order_pool_file:=<yaml>`: 주문 풀. 비우면 패키지의 `config/order_pool.yaml`. 풀을 읽는 노드 다섯이 같은 파일을 받는다.

조제실 구간 pilot 조건으로 띄우는 예:

```bash
ros2 launch rokey_p3_bringup stub_loop.launch.py pharmacy_only:=true dispenser_file:=<yaml> run_host:=master02
```

### 5. 저장소 검사

PR 을 올리기 전에 저장소 루트에서 돌린다([AGENTS.md](AGENTS.md)). GPU·ROS 없이 Python 만 있으면 된다.

```bash
python3 tools/check_repository.py
python3 tools/evidence.py validate --base origin/main
python3 -m unittest discover -s tests
ruff check .          # pipx install ruff==0.15.8
```

### 6. 아직 없는 것

- **병원 전 구간 한 바퀴는 [병원 한 바퀴 런카드](docs/runbooks/hospital-full.md)를 따른다.** 새 PC 면 그 0절부터 한다. 빌드다. 웹 venv 다. 자산 자리다. 화면이다. 브라우저다. 지금 골든 SHA 는 그 문서 3.2 절에 있다. 판정선도 거기 있다.
- **Isaac Sim 실행 절차는 이 README 에 없다.** 실행 스크립트(`sim/standalone/`)와 preset 은 [`sim/README.md`](sim/README.md), `master02` 에서 실제로 친 명령은 [runbook](docs/runbooks/)과 [실습 기록](docs/practice/README.md)에 있다. Isaac Sim 은 ROS 를 source 하지 않은 별도 터미널에서 띄운다.
- **여러 PC 에 노드를 나눠 띄우는 절차: 아직 없음.** 통신 준비는 [ROS 2 유선 폐쇄망 구성](docs/setup/ros2-wired-network.md), 호스트 배치 초안은 [계약 1절](docs/architecture/delivery-contract-v1.md#1-노드와-배치).

### 확인 출처

아래는 모두 한 PC 안에서 스텁으로 확인한 것이다. `master02` 한 대에서 Isaac Sim 과 함께 돌린 기록은 [실습 기록](docs/practice/README.md)(9/18)에 있다. 여러 PC 로 돌린 기록은 아직 없다.

| 단계 | 누가·어디서·무엇으로 확인했나 |
| --- | --- |
| 1 `git clone` | 기록 세션 미실행. 익명 HTTPS 접근이 인증을 요구하는 것만 `git ls-remote` 로 확인(2026-09-17) |
| 1 `docker run` | 기록 세션, `dev01`, 2026-09-17. `5d16d38` 에서 이 README 의 2-4단계 코드 블록을 추출해 위 옵션(대화형 `-it` 만 빼고)으로 돌렸다. `7ac85b7` 에서는 같은 이미지·같은 명령을 스크립트로 다시 돌렸다. 이미지 `ros:jazzy-ros-base-noble` 은 Ubuntu 24.04.4, `ROS_DISTRO=jazzy` |
| 2 빌드 | 기록 세션, 위 컨테이너, `main` `7ac85b7`: `Summary: 7 packages finished`, exit 0. GitHub CI 의 `main` push 실행도 `7ac85b7` 에서 success(run 35178078916) |
| 3 테스트 | 기록 세션, 같은 컨테이너, `7ac85b7`: `Summary: 225 tests, 0 errors, 0 failures, 0 skipped` |
| 4 스텁 한 바퀴 | 기록 세션, `7ac85b7`, `run_host:=master02`, Ctrl+C 대신 `timeout -s INT 40`: `Deliver 결과 success=True [ord-0002=DELIVERED]`, run 디렉토리 이름에 `master02`, 멈춘 뒤 `orders.jsonl` 에 `"state": "SUCCESS"`·`"cabinet_id": "bed_a2/cabinet"`, `meta.json` 있음. 이벤트 22개, 도는 동안 파일 셋은 `5d16d38` 에서 확인. 사람이 Ctrl+C 를 누른 확인은 아니다 |
| 4 멈추기 | 기록 세션, `7ac85b7`, launch 를 PID 1(`exec ros2 launch`)로 둔 컨테이너 둘. `docker kill -s INT`: exit 0, `orders.jsonl`·`meta.json` 생김. `docker stop`: 10 s 뒤 exit 137, 두 파일 없음. 셸에서 launch 에 `kill -TERM`: 기록 세션, #74 커밋 `2b81b75`(orchestrator 패키지는 main 과 같음). launch exit 143, 5 s 뒤에도 노드 7개가 살아 있고 파일 셋뿐. 남은 노드에 SIGINT 를 보내자 두 파일이 생김. tmux 창 닫기(`kill-window`): 기록 세션 미실행. 정비 세션 실측(`7ac85b7`)에서 `event_logger` 가 20 s 넘게 남고 두 파일이 없었다(#73 본문). launch 가 SIGTERM 을 자식에게 넘기지 않는다는 원인은 #65(jazzy launch 소스 읽기) |
| 4 `publish_clock:=false`, `emulate_m0609:=false` | 기록 세션, `7ac85b7`: 두 인자를 주면 `/stub_sim` 의 두 파라미터가 False, `/clock` 발행자 0, `/m0609/joint_states` 발행자 없음. 인자 없이 띄우면 둘 다 발행자 1. 실제 브릿지와 함께 돈 확인은 없다(#54, #66) |
| 4 `pharmacy_only`, `dispenser_file` | 기록 세션, #74 커밋 `2b81b75`(머지 전), `dev01` docker. 위 한 줄에 `dispenser_file` 로 슬롯 a 1·b 0 파일, `log_dir`, Ctrl+C 대신 `timeout -s INT 40`. 기동 로그 `pharmacy_only=True`, `Deliver 결과 success=False [ord-0002=HOLD_RETURN]`, `orders.jsonl` 에 `"state": "HOLD_RETURN"`·`"reason": "pharmacy_only"`, `events.jsonl` 에 `REFILL_REQUESTED`, `REFILL_DONE`(`m0609`), `DISPENSER_RESUMED` 순서. `order_pool_file` 이 다섯 노드에 가는 것은 #74 PR 본문(정비 세션), 기록 세션 미실행. FSM 규칙은 #57 |
| 5 저장소 검사 | 기록 세션, `dev01` 호스트(Python 3.14.4, ruff 0.15.8 은 가상환경에 설치): 네 명령 모두 통과. `pipx` 설치 명령은 기록 세션 미실행 |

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
| [`web/`](web/README.md) | 관제 웹(프론트 정적 페이지, 백엔드 게이트웨이). colcon 제외 | 시연 화면. 프론트·백엔드 세션 |
| [`inbox/`](inbox/README.md) | 정리 전 메모·받은 자료 | 아무 때나 |

원본 로그·rosbag·영상·가중치는 Git 에 넣지 않는다. 외부 저장소에 두고 `evidence/` 에 위치와 해시만 적는다.

## 작업 규칙

- 개인 작업은 **폴더가 아니라 브랜치**로 나눈다 — `feat/<주제>`, `fix/...`, `docs/...`
- ROS 2 코드는 전부 `src/rokey_p3_*` 패키지로. USD 는 `src/rokey_p3_description/`
- **구현 전에 합격 조건을 먼저 정한다** — [개발 프로세스](docs/process/development-process.md)
- 마스터 PC 의 Claude Code 는 배포 지원과 수치 확인만 한다. 코드 수정은 클라우드 세션의 PR 로 — [에이전트 역할](docs/process/agent-workflow.md)
- 자세한 절차는 [CONTRIBUTING.md](CONTRIBUTING.md). 에이전트 규칙은 [AGENTS.md](AGENTS.md)
