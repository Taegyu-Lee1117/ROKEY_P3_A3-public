# ROKEY P3 A3

Isaac Sim 기반 병원 약제 물류 시뮬레이션 프로젝트.
**기획은 제안 상태이며 현장 성능은 아직 검증되지 않았다.**
마스터 PC 2대 + 팀원 PC 4대, 동시 유선 연결 4대라는 사용자 설명을 기준으로 설계한다.

## 처음 읽기
1. [기획과 검토 의견](docs/planning/plan-review.md): 최소 전체 동작부터 확장하는 제안.
2. [저장소 구조](docs/process/repository-layout.md): 코드·초안·관측·결정의 위치.
3. [에이전트 역할](docs/process/agent-workflow.md): 마스터의 측정·배포 지원과 클라우드의 수정 PR.
4. [우리 셋업](docs/setup/README.md)과 [호스트 목록](docs/setup/host-inventory.md).
5. [개발 흐름](CONTRIBUTING.md)과 [증거 기록](evidence/README.md).

## 팀
기존 P3 저장소 명단이다. 담당 역할은 이슈에서 배정하고 현장 확인 후 갱신한다.

| 이름 | 기존 기록 |
| --- | --- |
| 임재범 | 역할 미정 |
| 전재환 | 팀장 |
| 이태규 | 역할 미정 |
| 박세준 | 역할 미정 |

P2 팀·메모리·설계 결론은 P3에 자동 승계하지 않는다.

## 빠른 시작
GPU 없이 저장소 규칙을 검사할 수 있다. Python 3.10 이상:

```bash
git clone https://github.com/jaebeom/ROKEY_P3_A3.git
cd ROKEY_P3_A3
python3 tools/check_repository.py
python3 tools/evidence.py validate
python3 -m unittest discover -s tests -v
```

Ubuntu 24.04 + ROS 2 Jazzy 외부 노드용 셸에서만:

```bash
source /opt/ros/jazzy/setup.bash
colcon build --base-paths src --symlink-install
source install/setup.bash
colcon test
colcon test-result --verbose
```

Isaac Sim 실행 환경은 [별도 안내](sim/README.md)를 따른다.
현재 GPU 테스트는 씬 로드 smoke이며 물리·배송·ROS 통합 검증은 별도다.
상위 폴더에서 중복 빌드하지 않는다: [워크스페이스 배치](docs/process/workspace-layout.md).

## 디렉토리
| 위치 | 책임 |
| --- | --- |
| [src](src/README.md) / [sim](sim/README.md) | ROS 패키지·USD / Isaac 런타임 |
| [config](config/README.md) | 배포 설정·현장값 경계 |
| [experiments](experiments/README.md) | 사전에 고정할 측정 protocol |
| [evidence](evidence/README.md) | 실행·원본 참조·독립 검토·배포 기록 |
| [schemas](schemas/README.md) / [tools](tools/README.md) | 기록 계약·자동 검사 |
| [docs](docs/README.md) | 계약·계획·정책·설치·운영·분석·결정 |
| [inbox](inbox/README.md) | 출처와 상태가 있는 미검토 입력 |

원본 로그·대량 데이터·가중치는 외부 저장소에 보존한다. Git에는 식별자와 검토 기록을 남긴다.
새 에이전트는 [AGENTS.md](AGENTS.md), Claude Code는 [CLAUDE.md](CLAUDE.md)에서 시작한다.
