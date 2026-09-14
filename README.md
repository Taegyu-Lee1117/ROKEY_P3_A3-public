# ROKEY P3 A3

## 팀

| 이름 | 역할 |
| --- | --- |
| 임재범 | 미정 |
| 전재환 | 팀장 |
| 이태규 | 미정 |
| 박세준 | 미정 |

## 저장소 구조

| 디렉토리 | 내용 |
| --- | --- |
| [`src/`](src/README.md) | ROS 2 패키지. 루트에서 `colcon build` 로 빌드합니다 |
| [`assets/`](assets/README.md) | Isaac Sim USD 씬과 자산. 빌드 대상이 아닙니다 |
| [`sim/`](sim/README.md) | Isaac Sim standalone 스크립트. `python.sh` 로 실행합니다 |
| [`docs/`](docs/README.md) | 문서. `images/` 에 문서용 그림을 둡니다 |
| [`inbox/`](inbox/README.md) | 정리 전 메모·초안 |

## 작업 규칙

- 개인 작업은 **폴더가 아니라 브랜치**로 나눕니다 — `feat/<패키지명>`, `fix/...`, `docs/...`
- ROS 2 코드는 전부 `src/` 아래 패키지로 만듭니다
- USD 씬은 `assets/stages/`, 참조 자산은 `assets/models/`
- 자세한 절차는 [CONTRIBUTING.md](CONTRIBUTING.md)

## 문서

| 문서 | 내용 |
| --- | --- |
| [평가 기준](docs/reference/tutor/evaluation.md) | 과제 평가 항목과 저장소 매핑 |
| [ROS 2 유선 폐쇄망 구성](docs/network/ros2-wired-network-setup.md) | 스위치·고정 IP·FastDDS 화이트리스트 설정과 그 배경 |
| [inbox 사용법](docs/process/inbox.md) | 자료를 올리는 위치, 허용 형식, 보안 원칙 |
| [기여 방법](CONTRIBUTING.md) | 브랜치·PR·문서 규약 |
