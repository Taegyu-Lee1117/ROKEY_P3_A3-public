#!/usr/bin/env python3
"""CI 가 어떤 무거운 시험을 돌릴지 정한다. 바뀐 경로를 한 줄에 하나씩 stdin 으로 받아
`ros=`·`sim=`·`usd=` 를 true|false 로 낸다.

.github/workflows/ci.yml 의 changes job 과 harness.yml 의 validate 가
`git diff --name-only BASE HEAD | python3 tools/ci_changed_paths.py` 로 부른다.

- ros: colcon L1·L2. 바뀐 파일이 전부 colcon 이 읽지 않는 경로면 false.
- sim: Isaac 없는 `sim/tests/` unittest. `sim/` 또는 harness 워크플로가 바뀌면 true.
- usd: 같은 시험에 usd-core 24.5 를 깔고 USD 4개를 포함. sim 과 같다. 워크플로가
  Draft 에서는 설치를 건너뛰고 일반 python3 한 번만 돌린다.

바뀐 파일이 없으면 셋 다 false. BASE 는 같은 스크립트
`python3 tools/ci_changed_paths.py --base EVENT HEAD PR_BASE PUSH_BEFORE` 로 고른다.
- pull_request: HEAD(GitHub 의 merge ref)가 merge 커밋이면 첫 부모(merge ref 를 만든 시점의 base 브랜치 끝)다.
  `github.event.pull_request.base.sha` 는 PR 을 열거나 push 한 시점의 값이라 그 뒤 main 이 움직이면 옛 커밋이다.
  그것과 merge ref 를 비교하면 그 사이 main 변경이 섞여 sim/ 만 바꾼 PR 도 colcon 을 탔다(9/17 #128).
  merge 커밋이 아니면(부모 1개) PR_BASE 로 돌아간다.
- push: `github.event.before`.
기준이 없으면(빈 값·0 40개) 아무것도 내지 않고, job 은 무거운 시험을 돈다.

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
import subprocess
import sys

NO_COMMIT = {'', '0' * 40}

NOT_COLCON = re.compile(
    r'(^|/)[^/]*\.md$'
    r'|^docs/|^inbox/|^sim/|^web/|^tests/'
    r'|^\.github/ISSUE_TEMPLATE/|^\.github/pull_request_template\.md$|^\.github/CODEOWNERS$')

# sim/tests/ 와 usd-core 단계는 sim 코드나 그 단계를 정의한 워크플로가 바뀔 때만 돈다.
# 문서·src·web 만 바뀐 PR 에서 666개를 두 번 돌리던 비용을 끊는다.
SIM_OR_USD = re.compile(r'^sim/|^\.github/workflows/harness\.yml$')


def needs_colcon(paths):
    """바뀐 경로 목록 중 colcon 이 읽을 수 있는 것이 하나라도 있으면 True."""
    return any(not NOT_COLCON.search(path) for path in (p.strip() for p in paths) if path)


def needs_sim(paths):
    """Isaac 없는 sim/tests unittest 를 돌릴지."""
    return any(SIM_OR_USD.search(path) for path in (p.strip() for p in paths) if path)


def needs_usd(paths):
    """usd-core 를 깔고 같은 시험을 다시 돌릴지. 지금은 sim 과 같다(한 패스로 묶기 위해)."""
    return needs_sim(paths)


def classify(paths):
    """워크플로 GITHUB_OUTPUT 에 넣을 판정."""
    cleaned = [p.strip() for p in paths]
    sim = needs_sim(cleaned)
    return {'ros': needs_colcon(cleaned), 'sim': sim, 'usd': sim}


def format_outputs(flags):
    return ''.join(f'{key}={"true" if flags[key] else "false"}\n' for key in ('ros', 'sim', 'usd'))


def parents(commit, cwd=None):
    """commit 의 부모 sha 목록. 모르는 커밋이면 빈 목록."""
    result = subprocess.run(['git', 'rev-list', '--parents', '-n', '1', commit], cwd=cwd,
                            capture_output=True, text=True)
    return result.stdout.split()[1:] if result.returncode == 0 else []


def choose_base(event, head, pr_base, push_before, cwd=None):
    """diff 기준 커밋(모듈 docstring). 없으면 빈 문자열."""
    if event == 'pull_request':
        merge_parents = parents(head, cwd) if head not in NO_COMMIT else []
        base = merge_parents[0] if len(merge_parents) == 2 else pr_base
    else:
        base = push_before
    return '' if base in NO_COMMIT else base


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--base']:
        if len(argv) != 5:
            print('사용법: ci_changed_paths.py --base EVENT HEAD PR_BASE PUSH_BEFORE', file=sys.stderr)
            return 2
        print(choose_base(*argv[1:]))
        return 0
    sys.stdout.write(format_outputs(classify(sys.stdin.read().splitlines())))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
