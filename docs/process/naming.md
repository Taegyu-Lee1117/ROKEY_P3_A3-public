# 이름과 위치

이름은 사람별 코드 복사본이 아니라 책임과 계약을 나타낸다.

| 대상 | 규칙 | 예 |
| --- | --- | --- |
| ROS 패키지·Python 모듈 | snake_case, 프로젝트 패키지 rokey_p3_ 접두사 | rokey_p3_interfaces |
| Markdown·디렉토리 | ASCII kebab-case; 내용은 한국어 가능 | plan-review.md |
| Python 파일·함수 | snake_case | collect_metrics.py |
| ROS 토픽·프레임 | 소문자 snake_case; robot namespace 명시 | carter_a/odom |
| 브랜치 | feat/fix/docs/test/refactor/chore/ci + topic; ROS 코드는 topic 앞에 패키지 이름; 도구 codex/claude 허용 | feat/manipulation-belt-pick |
| ADR·RFC | NNNN-kebab-title.md; 디렉토리 내 증가 | 0001-intersection-lease-policy.md |
| inbox 메모·review·analysis | YYYY-MM-DD-owner-topic.md; owner는 GitHub handle | 2026-09-15-jaebeom-reset.md |
| protocol | scenario-phase-vN.json | delivery-pilot-v1.json |
| run | UTC compact + host + 8자리 hex | 20260915T010203Z-master01-a1b2c3d4.json |

메모 날짜는 작성자 현지 날짜, 측정·배포 시각은 ISO 8601 UTC Z.
host ID와 사람의 담당은 분리한다. 번호 충돌은 PR에서 조정한다.
README.md, AGENTS.md, CLAUDE.md, CMakeLists.txt, COLCON_IGNORE 등 표준명은 예외다.
외부 자료의 원제·자산명은 출처 추적을 위해 유지한다.

latest, final2, new_new를 버전 식별자로 쓰지 않는다.
코드는 Git SHA, 환경과 자산은 SHA-256, 측정 조건은 protocol 버전으로 식별한다.
물리량은 단위를 함께 쓰고 yaw는 rad 기준으로 계약에 명시한다.
clock과 frame의 단일 작성자는 [계약 가이드](../architecture/README.md)에서 확정한다.
