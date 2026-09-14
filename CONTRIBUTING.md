# Contributing

## 작업 흐름

1. `main`을 최신화하고 목적이 하나인 브랜치를 만듭니다.
2. **구현 전에 합격 판정 조건을 정합니다** — [개발 프로세스](docs/process/development-process.md),
   지표 정의는 [정량 지표](docs/policy/metrics.md).
3. 테스트를 먼저 만들고, 구현하고, `colcon test` 로 L1·L2 를 통과시킵니다.
4. 시나리오가 걸린 변경이면 로컬에서 L3(`sim/tests/`)를 돌립니다.
5. PR 템플릿의 V-Left / V-Right 를 채웁니다 — 체크만 하지 말고 결과 수치를 적습니다.
6. 리뷰를 반영한 뒤 병합합니다.

권장 브랜치 접두사는 `feat/`, `fix/`, `docs/`, `test/`, `refactor/`, `chore/`, `ci/`입니다.

L1·L2 는 PR 마다 GitHub Actions 에서 자동으로 돕니다 (`.github/workflows/ci.yml`).
L3 는 GPU 가 필요해 CI 에서 돌지 않으므로 각자 로컬에서 돌리고 결과를 PR 에 적습니다.

## 최소 변경 원칙

- 기존 코드·표준 라이브러리·현재 의존성을 먼저 재사용합니다.
- 현재 요구사항과 무관한 범용화·정리·의존성 추가는 별도 PR로 분리합니다.
- 안전장치와 계약 테스트를 코드량 감축 대상으로 보지 않습니다.

## 기여 기록 원칙

- 기여의 1차 기록은 Markdown 명단이 아니라 Git 커밋의 author 정보와 GitHub PR 이력입니다.
- 각자 GitHub 계정에 연결된 이메일로 커밋하고, 가능하면 본인 브랜치에서 본인 PR을 엽니다.
- 실제 공동 작성은 커밋 메시지 끝에 `Co-authored-by: 이름 <GitHub 연결 이메일>`을 추가합니다.
- PR의 `기여자·역할`에는 이번 변경의 작성자, 리뷰어, 실제 담당 범위를 적습니다.
- README는 팀 소개를 위한 보조 기록이며 커밋·PR 이력을 대신하지 않습니다.

## 의존성 추가 기준

- 표준 라이브러리나 기존 의존성으로 해결할 수 있는지 먼저 확인합니다.
- provider SDK는 해당 adapter를 구현할 때만 추가하고 optional dependency로 분리합니다.
- 새 의존성의 목적, 버전 범위, 라이선스, 제거 가능성을 PR에 기록합니다.

## 문서와 자료

- 아직 정리되지 않은 자료는 [`inbox/`](inbox/README.md)에 둡니다. 사용법은 [inbox 사용법](docs/process/inbox.md)을 따릅니다.
- 결론이 난 내용은 [`docs/`](docs/README.md)의 알맞은 위치로 옮기고 색인 표에 추가합니다.
- 되돌리기 어려운 결정은 [ADR](docs/adr/README.md), 결정 전 제안은 [RFC](docs/rfc/README.md)로 남깁니다.

## 완료 조건

- 정상 경로와 주요 실패 경로를 확인함
- 로그·기록에서 민감 데이터가 제외됨
- 관련 문서가 함께 갱신됨
