#!/usr/bin/env python3
"""CI 의 colcon(L1·L2)을 돌릴지 정한다. 바뀐 경로를 한 줄에 하나씩 stdin 으로 받아 `ros=true|false` 를 낸다.

.github/workflows/ci.yml 의 changes job 이
`git diff --name-only BASE HEAD | python3 tools/ci_changed_paths.py` 로 부른다.
바뀐 파일이 전부 colcon 이 읽지 않는 경로면 false, 하나라도 아니면 true 다. 바뀐 파일이 없으면 false 다.

colcon 이 읽지 않는 경로:
- 어디든 `*.md`, `docs/`, `inbox/`: 코드가 아니다.
- `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md`, `.github/CODEOWNERS`: 이슈·PR 틀과 소유자 표.
- `sim/`: COLCON_IGNORE. `sim/tests/` 는 Evidence harness 가 ROS 없이 돈다.
- `web/`: 관제 웹. COLCON_IGNORE. colcon 패키지도 테스트도 이 아래를 읽지 않는다.
- `tests/`: 저장소 하네스 unittest. COLCON_IGNORE. Evidence harness 가 돈다.

일부러 colcon 을 태우는 경로(COLCON_IGNORE 여도):
- `tools/`: bringup L2(test_reset_barrier_loop)가 `tools/aggregate_runs.py` 를 읽는다.
- `experiments/`: 같은 테스트가 `experiments/protocols/pharmacy-lap-pilot-v1.json` 을 읽는다.
- `schemas/`: `aggregate_runs.py` 가 `tools/evidence.py` 로 run schema 를 읽는다.
- 그 밖(`src/`, `config/`, `evidence/`, `.github/workflows/`, `ruff.toml`, 루트 파일)은 판단 없이 태운다.
"""

import re
import sys

NOT_COLCON = re.compile(
    r'(^|/)[^/]*\.md$'
    r'|^docs/|^inbox/|^sim/|^web/|^tests/'
    r'|^\.github/ISSUE_TEMPLATE/|^\.github/pull_request_template\.md$|^\.github/CODEOWNERS$')


def needs_colcon(paths):
    """바뀐 경로 목록 중 colcon 이 읽을 수 있는 것이 하나라도 있으면 True."""
    return any(not NOT_COLCON.search(path) for path in (p.strip() for p in paths) if path)


def main():
    print(f'ros={"true" if needs_colcon(sys.stdin.read().splitlines()) else "false"}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
