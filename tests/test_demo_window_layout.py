"""tools/demo_window_layout.py 의 순수 계산(반반 나누기)·창 고르기·X 가 없을 때. X 서버 없이 돈다.

실제 배치(창을 옮기는 것)는 L3 이고 이 테스트에 없다.
"""

import importlib.util
import os
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/demo_window_layout.py'
spec = importlib.util.spec_from_file_location('demo_window_layout', SCRIPT)
place = importlib.util.module_from_spec(spec)
spec.loader.exec_module(place)

MASTER01 = (0, 32, 1920, 1048)        # 1920x1080, GNOME 위 막대 32(관측 세션 9/20 새벽)
MASTER02 = (0, 32, 2048, 1120)        # 2048x1152, 같은 막대 가정(마클2 9/18)


class HalvesTests(unittest.TestCase):
    def test_left_and_right_fill_the_work_area(self):
        for area in (MASTER01, MASTER02):
            left, right = place.halves(area)
            self.assertEqual(area[0], left[0])
            self.assertEqual(left[0] + left[2], right[0])              # 사이가 벌어지지 않는다
            self.assertEqual(area[0] + area[2], right[0] + right[2])   # 오른쪽 끝이 화면 끝
            for rect in (left, right):
                self.assertEqual(area[1], rect[1])                     # 위 막대 아래에서 시작
                self.assertEqual(area[3], rect[3])

    def test_master01_and_master02_halves(self):
        self.assertEqual(((0, 32, 960, 1048), (960, 32, 960, 1048)), place.halves(MASTER01))
        self.assertEqual(((0, 32, 1024, 1120), (1024, 32, 1024, 1120)), place.halves(MASTER02))

    def test_odd_width_gives_the_extra_pixel_to_the_right(self):
        left, right = place.halves((0, 0, 1921, 1000))
        self.assertEqual(960, left[2])
        self.assertEqual((960, 961), (right[0], right[2]))


class PickTests(unittest.TestCase):
    """master02 실측 WM_CLASS·제목(마클2 9/18)."""

    ISAAC = (0x2a00009, 'Isaac Sim Python 5.1.0', 'IsaacSim Isaac Sim Python 5.1.0')
    FIREFOX = (0x4c00017, 'ROKEY P3 관제 — Mozilla Firefox', 'Navigator firefox_firefox')
    DIALOG = (0x4c00100, 'Firefox', 'Firefox firefox_firefox')        # 번역 팝업 같은 대화상자
    TERMINAL = (0x1000001, 'rokey@master02: ~', 'gnome-terminal-server Gnome-terminal')

    def test_isaac_and_browser_are_found_among_other_windows(self):
        windows = [self.TERMINAL, self.DIALOG, self.ISAAC, self.FIREFOX]
        self.assertEqual(self.ISAAC[0], place.pick(windows, place.ISAAC_DEFAULT))
        self.assertEqual(self.FIREFOX[0], place.pick(windows, place.WEB_DEFAULT))

    def test_browser_dialog_alone_is_not_taken(self):
        self.assertIsNone(place.pick([self.TERMINAL, self.DIALOG], place.WEB_DEFAULT))

    def test_nothing_matches_gives_none(self):
        self.assertIsNone(place.pick([], place.ISAAC_DEFAULT))
        self.assertIsNone(place.pick([self.TERMINAL], place.ISAAC_DEFAULT))


class WithoutXTests(unittest.TestCase):
    def test_no_display_says_why_and_how_to_do_it_by_hand(self):
        env = {k: v for k, v in os.environ.items() if k not in ('DISPLAY', 'XAUTHORITY')}
        result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(3, result.returncode, result.stdout + result.stderr)
        self.assertIn('창을 옮기지 못한다', result.stdout)
        self.assertIn('Super+', result.stdout)                         # 손으로 하는 법


if __name__ == '__main__':
    unittest.main()
