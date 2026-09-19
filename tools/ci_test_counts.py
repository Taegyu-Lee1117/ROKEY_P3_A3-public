#!/usr/bin/env python3
"""colcon test 뒤 패키지별 실행된 시험 수를 한 줄씩 찍고, "시험 파일은 있는데 실행 0개"면 실패한다.

.github/workflows/ci.yml 의 build-and-test job 이 colcon test 다음에 `python3 tools/ci_test_counts.py` 로 부른다.
9/20 주행 #258 의 첫 CI 는 초록이었지만 navigation 은 "collected 0 items / 1 skipped" 였다. 모듈 수준
importorskip 하나가 패키지 수집 전체를 skip 으로 만들었고, colcon test-result 는 skip 을 실패로 보지 않는다.

판정(패키지 = src/<이름>/package.xml 이 있는 디렉터리):
- `test/` 아래(하위 포함) `test_*.py` 가 없으면 볼 것이 없다(`no python tests`).
- 있으면 `build/<이름>/pytest.xml`(colcon 의 pytest junit 결과)을 읽는다. 없거나, 실행된 시험
  (tests − skipped)이 0 이면 실패다.
- skip 은 아래 `ALLOWED_SKIPS` 표의 수와 **같아야** 한다. 표에 없는 패키지는 0 이다.
  더 많으면 새 skip 이 생긴 것이고, 더 적으면 고친 PR 이 표를 내리지 않은 것이다(strict xfail 과 같은 뜻).
- "평소보다 급감"은 보지 않는다. 기준 수를 따로 관리해야 해서 범위 밖이다.
"""

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


# 패키지 -> (허용 skip 수, 사유). 고치는 PR 이 같은 PR 에서 수를 내린다.
ALLOWED_SKIPS = {
    'rokey_p3_orchestrator': (6, 'opt-in guard 미구현 계약 벡터 N06–N10·K07 '
                                 '(통합·정비가 guard 를 구현하는 PR 에서 0 으로)'),
}


def skip_problem(name, skipped):
    """'' when the package skipped exactly the allowed number of tests, else why not."""
    allowed, reason = ALLOWED_SKIPS.get(name, (0, ''))
    if skipped > allowed:
        return f'skipped {skipped} > allowed {allowed}'
    if skipped < allowed:
        return f'skipped {skipped} < allowed {allowed}: lower ALLOWED_SKIPS in the PR that fixed it ({reason})'
    return ''


def junit_counts(path):
    """(tests, skipped, failures, errors) summed over the testsuite elements of a junit xml."""
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == 'testsuite' else root.iter('testsuite')
    totals = [0, 0, 0, 0]
    for suite in suites:
        for i, key in enumerate(('tests', 'skipped', 'failures', 'errors')):
            totals[i] += int(suite.get(key, 0))
    return tuple(totals)


def package_report(src, build):
    """[(name, test_files, counts or None, problem or '')] for every package under src."""
    rows = []
    for package_xml in sorted(Path(src).glob('*/package.xml')):
        package = package_xml.parent
        files = sorted((package / 'test').rglob('test_*.py')) if (package / 'test').is_dir() else []
        if not files:
            rows.append((package.name, 0, None, ''))
            continue
        result = Path(build) / package.name / 'pytest.xml'
        if not result.is_file():
            rows.append((package.name, len(files), None, f'no {result}'))
            continue
        counts = junit_counts(result)
        executed = counts[0] - counts[1]
        problem = 'no test executed' if executed <= 0 else skip_problem(package.name, counts[1])
        rows.append((package.name, len(files), counts, problem))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--src', default='src')
    parser.add_argument('--build', default='build')
    args = parser.parse_args(argv)
    rows = package_report(args.src, args.build)
    failed = []
    for name, files, counts, problem in rows:
        if not files:
            print(f'{name}: no python tests')
            continue
        if counts is None:
            print(f'{name}: test_files={files} FAIL {problem}')
        else:
            tests, skipped, failures, errors = counts
            status = f'FAIL {problem}' if problem else 'ok'
            print(f'{name}: test_files={files} tests={tests} skipped={skipped} failures={failures} errors={errors} '
                  f'executed={tests - skipped} {status}')
        if problem:
            failed.append(name)
    if not rows:
        print(f'no package.xml under {args.src}')
        return 1
    if failed:
        print(f'시험 파일이 있는데 실행된 시험이 없는 패키지: {failed}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
