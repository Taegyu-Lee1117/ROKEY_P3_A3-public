#!/usr/bin/env python3
"""기동 직후 자동 점검: 주문을 넣기 전에 화면·시계·녹화가 제대로인지 본다. 하나라도 걸리면 0 이 아닌 값으로 끝난다.

마클1 제안, 작전 카드(9/24). 회차가 끝난 뒤에야 "녹화가 0 B", "콘솔이 잠겨 검은 화면", "창이 겹침"을
알게 된 일이 여러 번 있었다(실습40 8·9회차, 5a10c79 master02). 주문을 넣기 **전에** 멈추게 한다.

    source /opt/ros/jazzy/setup.bash && export ROS_DOMAIN_ID=<도메인>
    python3 tools/boot_check.py --stage-log <stage 로그> --record <녹화 파일> [--skip window]

점검 다섯(순서대로, 하나가 걸려도 나머지는 본다):

- window   `tools/demo_window_layout.py --check-only` 가 0 인가(Isaac 왼쪽 반·웹 오른쪽 반).
- lock     화면이 잠겨 있지 않은가. `loginctl` 의 LockedHint(seat0 세션, 없으면 `XDG_SESSION_ID`), 그다음 GNOME
           ScreenSaver GetActive.
           둘 다 못 읽으면 **걸린 것으로 친다**(잠금을 못 본 채 녹화를 시작하지 않는다). `--lock-unknown-ok` 로 푼다.
- viewport stage 로그에 `viewport camera resolution=(W, H)` 가 있고 W·H 가 0 보다 큰가.
- clock    `/clock` 발행자가 정확히 1 이고, `--clock-wait-s` 사이에 sim 시각이 흐르는가.
- record   녹화 파일이 있고, `--record-wait-s` 사이에 크기가 늘었는가.

끝나는 값: 0 다 통과, 5 하나라도 걸림, 2 인자 잘못. 걸리면 마지막 줄이 `[boot_check] FAIL <점검> — 회차 중단` 이고
(stderr 에도 낸다), 결과 한 줄을 `--summary`(기본: stage 로그 옆 SUMMARY.txt)에 덧붙인다.
설치는 하지 않는다(표준 라이브러리, ros2·loginctl·gdbus 는 있으면 쓴다).
"""

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

TAG = '[boot_check]'
CHECKS = ('window', 'lock', 'viewport', 'clock', 'record')
WINDOW_TOOL = Path(__file__).resolve().with_name('demo_window_layout.py')
VIEWPORT_RE = re.compile(r'viewport camera resolution=\((\d+),\s*(\d+)\)')


def run(cmd, timeout):
    """(돌았나, 끝난 값, stdout+stderr). 명령이 없거나 시한이면 (False, None, 이유)."""
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return False, None, f'{cmd[0]} 없음'
    except subprocess.TimeoutExpired:
        return False, None, f'{cmd[0]} {timeout} s 시한'
    return True, done.returncode, (done.stdout or '') + (done.stderr or '')


def parse_locked_hint(text):
    """`loginctl show-session … -p LockedHint` 출력 → True/False/None(모름)."""
    match = re.search(r'LockedHint=(yes|no)', text or '')
    return None if match is None else match.group(1) == 'yes'


def parse_screensaver(text):
    """`gdbus call … GetActive` 출력 `(true,)`/`(false,)` → True/False/None."""
    match = re.search(r'\((true|false),?\)', text or '')
    return None if match is None else match.group(1) == 'true'


def parse_seat_session(text, uid):
    """`loginctl list-sessions` 표 → 이 사용자의 seat0 세션 번호, 없으면 None.

    tmux·ssh 셸에는 `XDG_SESSION_ID` 가 없다(이 PC 9/24 관측). 화면 잠금은 seat0(그래픽) 세션의 것이다."""
    for line in (text or '').splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[1] == str(uid) and parts[3] == 'seat0':
            return parts[0]
    return None


def parse_viewport(text):
    """stage 로그 → 마지막 `viewport camera resolution=(W, H)` 의 (W, H), 없으면 None."""
    found = VIEWPORT_RE.findall(text or '')
    return None if not found else (int(found[-1][0]), int(found[-1][1]))


def parse_publisher_count(text):
    """`ros2 topic info /clock` → 발행자 수. 토픽이 없으면 0, 못 읽으면 None."""
    match = re.search(r'Publisher count:\s*(\d+)', text or '')
    if match:
        return int(match.group(1))
    if not text or 'Unknown topic' in text:
        return 0
    return None


def parse_clock_csv(text):
    """`ros2 topic echo /clock --once --csv --field clock` 의 `sec,nanosec` → 초(float), 못 읽으면 None."""
    match = re.search(r'^(\d+),(\d+)', (text or '').strip())
    return None if match is None else int(match.group(1)) + int(match.group(2)) * 1e-9


def check_window(args):
    if not WINDOW_TOOL.is_file():
        return False, (f'{WINDOW_TOOL.name} 가 {WINDOW_TOOL.parent} 에 없다 — '
                       'boot_check.py 만 떼어 쓰지 말고 tools/ 째 쓴다')
    ok, code, out = run([sys.executable, str(WINDOW_TOOL), '--check-only'], timeout=30)
    tail = (out.strip().splitlines() or ['-'])[-1]
    if not ok:
        return False, out
    return code == 0, f'demo_window_layout --check-only 끝난 값 {code}: {tail}'


def locked_state():
    """(True/False/None, 어디서 읽었나)."""
    # 화면 잠금은 seat0(그래픽) 세션의 것이다. 셸의 `XDG_SESSION_ID` 는 pts 세션일 수 있어(마클1 9/24 master01:
    # Claude 셸이 세션 11, 화면은 세션 2) seat0 세션을 먼저 찾고, 없을 때만 셸의 세션을 본다.
    ok, code, out = run(['loginctl', 'list-sessions', '--no-legend'], timeout=10)
    session = parse_seat_session(out, os.getuid()) if ok and code == 0 else None
    session = session or os.environ.get('XDG_SESSION_ID')
    if session:
        ok, code, out = run(['loginctl', 'show-session', session, '-p', 'LockedHint'], timeout=10)
        if ok and code == 0:
            state = parse_locked_hint(out)
            if state is not None:
                return state, f'loginctl session {session}'
    ok, code, out = run(['gdbus', 'call', '--session', '--dest', 'org.gnome.ScreenSaver', '--object-path',
                         '/org/gnome/ScreenSaver', '--method', 'org.gnome.ScreenSaver.GetActive'], timeout=10)
    if ok and code == 0:
        state = parse_screensaver(out)
        if state is not None:
            return state, 'gnome ScreenSaver'
    return None, 'loginctl·gdbus 둘 다 못 읽음'


def check_lock(args):
    state, source = locked_state()
    if state is None:
        return bool(args.lock_unknown_ok), f'잠금 모름({source})' + (' — --lock-unknown-ok 로 통과' if
                                                                 args.lock_unknown_ok else '')
    return not state, f'{"잠김" if state else "안 잠김"}({source})'


def check_viewport(args):
    if not args.stage_log:
        return False, '--stage-log 가 없다'
    path = Path(args.stage_log).expanduser()
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError as error:
        return False, f'{path} 를 못 읽음: {error}'
    size = parse_viewport(text)
    if size is None:
        return False, f'{path} 에 `viewport camera resolution=` 줄이 없다(아직 ready 전이거나 뷰포트가 없다)'
    return size[0] > 0 and size[1] > 0, f'viewport {size[0]}x{size[1]}'


def clock_now():
    ok, code, out = run(['ros2', 'topic', 'echo', '/clock', '--once', '--no-daemon', '--csv', '--field', 'clock'],
                        timeout=10)
    return parse_clock_csv(out) if ok and code == 0 else None


def check_clock(args):
    ok, code, out = run(['ros2', 'topic', 'info', '/clock', '--no-daemon'], timeout=20)
    if not ok:
        return False, out
    count = parse_publisher_count(out)
    first = clock_now()
    time.sleep(args.clock_wait_s)
    second = clock_now()
    moving = first is not None and second is not None and second > first
    shown = f'발행자 {count if count is not None else "?"}, sim {first} → {second}'
    return count == 1 and moving, shown + ('' if moving else ' — 흐르지 않는다')


def check_record(args):
    if not args.record:
        return False, '--record 가 없다(녹화 없이 도는 회차면 --skip record)'
    path = Path(args.record).expanduser()
    try:
        first = path.stat().st_size
    except OSError as error:
        return False, f'{path} 없음: {error}'
    time.sleep(args.record_wait_s)
    second = path.stat().st_size
    hint = '' if second > first else (' — 멈춘 화면이면 녹화기가 버퍼를 안 비웠을 수 있다. '
                                      'ffmpeg 는 -flush_packets 1 을 준다(256 KiB 단위로 쓴다, 마클1 9/24)')
    return second > first, f'{path.name} {first} → {second} B({args.record_wait_s:g} s){hint}'


RUNNERS = {'window': check_window, 'lock': check_lock, 'viewport': check_viewport, 'clock': check_clock,
           'record': check_record}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--stage-log', help='stage 로그(viewport 줄을 찾는다)')
    parser.add_argument('--record', help='녹화 파일(크기가 느는지 본다)')
    parser.add_argument('--skip', action='append', default=[], choices=CHECKS, help='건너뛸 점검(여러 번 줄 수 있다)')
    parser.add_argument('--clock-wait-s', type=float, default=2.0)
    # x264 mp4 는 화면이 거의 멈춰 있으면 5 s 동안 크기가 그대로였다(마클1 9/24, 524336 B). 그래서 15 s 다.
    parser.add_argument('--record-wait-s', type=float, default=15.0)
    parser.add_argument('--lock-unknown-ok', action='store_true', help='잠금 상태를 못 읽어도 통과로 친다')
    parser.add_argument('--summary', help='결과 한 줄을 덧붙일 파일(기본: --stage-log 옆 SUMMARY.txt, 없으면 안 쓴다)')
    args = parser.parse_args(argv)
    failed = []
    for name in CHECKS:
        if name in args.skip:
            print(f'{TAG} {name} SKIP')
            continue
        try:
            passed, detail = RUNNERS[name](args)
        except Exception as error:  # 점검 하나가 터져도 나머지는 본다
            passed, detail = False, f'{type(error).__name__}: {error}'
        print(f'{TAG} {name} {"PASS" if passed else "FAIL"} {detail}', flush=True)
        if not passed:
            failed.append(name)
    if failed:
        # 회차27(마클1 9/24): FAIL 줄이 다른 줄에 묻혀 35 분 동안 아무도 몰랐다. 마지막 줄을 눈에 띄게 하고
        # stderr 에도 내고, 회차 폴더의 SUMMARY.txt 에 남긴다.
        final = f'{TAG} FAIL {",".join(failed)} — 회차 중단'
        bar = '#' * 72
        print(f'{bar}\n{final}\n{bar}', flush=True)
        print(final, file=sys.stderr, flush=True)
        write_summary(args, final)
        return 5
    print(f'{TAG} OK')
    write_summary(args, f'{TAG} OK')
    return 0


def summary_path(args):
    """--summary, 없으면 --stage-log 옆 SUMMARY.txt, 둘 다 없으면 None."""
    if args.summary:
        return Path(args.summary).expanduser()
    if args.stage_log:
        return Path(args.stage_log).expanduser().parent / 'SUMMARY.txt'
    return None


def write_summary(args, line):
    """한 줄을 덧붙인다. 못 쓰면 그 사실만 찍는다 — 점검 결과(끝나는 값)는 바꾸지 않는다."""
    path = summary_path(args)
    if path is None:
        return
    try:
        with path.open('a', encoding='utf-8') as handle:
            handle.write(f'{time.strftime("%Y-%m-%dT%H:%M:%S%z")} {line}\n')
    except OSError as error:
        print(f'{TAG} SUMMARY 를 못 씀 {path}: {error}', flush=True)


if __name__ == '__main__':
    sys.exit(main())
