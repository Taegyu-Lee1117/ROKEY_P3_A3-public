# ROKEY P3 A3

## 팀

| 이름 | 역할 |
| --- | --- |
| 임재범 | 미정 |
| 전재환 | 팀장 |
| 이태규 | 미정 |
| 박세준 | 미정 |

## 빠른 시작

Ubuntu 24.04 + ROS 2 Jazzy 기준입니다. 저장소 자체가 colcon 워크스페이스입니다.

```bash
git clone https://github.com/jaebeom/ROKEY_P3_A3.git
cd ROKEY_P3_A3
colcon build --symlink-install
source install/setup.bash
```

여러 PC 로 통신하려면 [ROS 2 유선 폐쇄망 구성](docs/setup/ros2-wired-network.md)을
먼저 마쳐야 합니다. 빌드를 어디서 해야 하는지는
[워크스페이스 배치](docs/process/workspace-layout.md)를 보세요 —
**저장소 상위 폴더에서 빌드하면 설치본이 두 벌 생깁니다.**

## 저장소 구조

| 디렉토리 | 내용 |
| --- | --- |
| [`src/`](src/README.md) | ROS 2 패키지. 저장소 루트에서 `colcon build` 로 빌드합니다 |
| [`sim/`](sim/README.md) | Isaac Sim standalone 스크립트와 L3 테스트. `python.sh` 로 실행합니다 |
| [`docs/`](docs/README.md) | 문서. `images/` 에 문서용 그림을 둡니다 |
| [`inbox/`](inbox/README.md) | 정리 전 메모·초안 |

## 작업 규칙

- 개인 작업은 **폴더가 아니라 브랜치**로 나눕니다 — `feat/<패키지명>`, `fix/...`, `docs/...`
- ROS 2 코드는 전부 `src/` 아래 패키지로 만듭니다
- USD 씬과 자산은 [`src/rokey_p3_description/`](src/rokey_p3_description/README.md) 에 두고 share 로 설치합니다
- 구현 전에 합격 조건을 먼저 정합니다 — [개발 프로세스](docs/process/development-process.md)
- 자세한 절차는 [CONTRIBUTING.md](CONTRIBUTING.md)

## 문서

| 문서 | 내용 |
| --- | --- |
| [우리 셋업](docs/setup/README.md) | PC 구성, 세 개의 네트워크, 자원 배분 — **처음 읽을 것** |
| [P3 기획](docs/planning/p3-project-plan.md) | 시나리오, 시스템 구성, 지표, 리스크 |
| [일정](docs/planning/schedule.md) | 날짜별 목표와 완료 판정 |
| [평가 기준](docs/reference/tutor/evaluation.md) | 과제 평가 항목과 저장소 매핑 |
| [ROS 2 유선 폐쇄망 구성](docs/setup/ros2-wired-network.md) | 스위치·고정 IP·FastDDS 화이트리스트 설정과 그 배경 |
| [inbox 사용법](docs/process/inbox.md) | 자료를 올리는 위치, 허용 형식, 보안 원칙 |
| [기여 방법](CONTRIBUTING.md) | 브랜치·PR·문서 규약 |
