# 기여 방법

1. main에서 목적이 하나인 브랜치를 만든다. [명명 규칙](docs/process/naming.md)을 따른다.
   Git 명령이 처음이면 [Git 시작 가이드](docs/process/git-start-guide.md)를 먼저 본다.
2. issue에 요구사항·재현·완료 조건·담당과 필요한 [계약](docs/architecture/README.md)을 정한다.
3. 분석·구현은 개발 환경에서 한다. 마스터는 [측정·배포 지원](docs/process/agent-workflow.md)에 집중한다.
4. 저장소 검사와 해당 L1/L2를 실행하고, 동작 변경은 예약된 master L3 run으로 검증한다.
5. PR에 요구사항·변경·검사 결과·run·한계를 연결한다.
6. 병합은 merge commit이다. 작성자 외 검토가 있어야 한다. 사람이 하거나, [봇 머지 조건](docs/process/github-governance.md#봇-머지-조건)을 다 채운 cursor[bot] 검토다.
   보호 경로(`.github/CODEOWNERS`)는 담당 사람의 승인이 필수다. GitHub에서 강제할 설정은 [별도 안내](docs/process/github-governance.md).

```bash
python3 tools/check_repository.py
python3 tools/evidence.py validate --base origin/main
python3 -m unittest discover -s tests -v
ruff check .          # pipx install ruff==0.15.8
```

ROS 변경은 colcon build/test, Isaac 변경은 [sim 안내](sim/README.md)에 따른다.
CI와 실제 장비 검증은 구분해 보고한다.
[측정 정책](docs/policy/metrics.md)에 따라 pilot/acceptance와 실패·누락을 분리한다.
큰 원본은 [evidence](evidence/README.md)의 외부 저장소로 보낸다.

## 변경 범위와 기록
기존 코드·표준 라이브러리·현재 의존성을 먼저 사용한다.
새 추상화·서비스·SDK는 실제 필요와 제거 비용을 PR에 적는다.
단순 구현 선택은 PR, 비용이 큰 결정은 [ADR](docs/adr/README.md)에 이유를 남긴다.
[inbox](docs/process/inbox.md)의 미검토 주장을 승인 사실로 인용하지 않는다.

기여의 1차 기록은 Git author와 PR 이력이다. 공동 작성은 실제 기여에 맞춰
Co-authored-by를 사용한다. 에이전트가 사람의 기여·검토·승인을 만들어 적지 않는다.
완료는 정상/주요 실패 경로, 관련 문서, 증거 범위와 미실행 검증을 함께 설명할 수 있는 상태다.
