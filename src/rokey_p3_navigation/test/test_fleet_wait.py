"""fleet 의 결과 대기가 cancel 종결 대기 뒤에 끝나는가(결함 후보 F2).

`fleet_node` 는 rclpy·nav2_msgs·tf2_ros 를 import 한다. 그중 하나라도 없는 환경(Mac, ros-base CI 이미지)에서는 건너뛴다.
"""

import threading
from concurrent.futures import Future

import pytest

pytest.importorskip('rclpy')
pytest.importorskip('nav2_msgs')
pytest.importorskip('tf2_ros')

from rokey_p3_navigation.fleet_node import _wait_for  # noqa: E402


def test_done_future_returns_its_result():
    future = Future()
    future.set_result('done')
    assert _wait_for(future, give_up=lambda: True) == 'done'


def test_unanswered_future_gives_up():
    assert _wait_for(Future(), give_up=lambda: True, poll_s=0.01) is None


def test_waits_until_the_result_arrives_when_not_giving_up():
    future = Future()
    threading.Timer(0.05, future.set_result, args=('late',)).start()
    assert _wait_for(future, give_up=lambda: False, poll_s=0.01) == 'late'


def test_gives_up_only_once_the_deadline_passes():
    calls = []

    def give_up():
        calls.append(None)
        return len(calls) >= 3

    assert _wait_for(Future(), give_up=give_up, poll_s=0.01) is None
    assert len(calls) == 3
