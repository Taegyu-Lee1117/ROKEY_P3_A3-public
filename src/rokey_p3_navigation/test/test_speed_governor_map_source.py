"""실제 ROS 구독이 namespace·map_topic·remap을 따르는가. ROS가 없으면 미실행이다."""

import importlib.util
import time

import pytest

MISSING = any(importlib.util.find_spec(name) is None for name in ('rclpy', 'tf2_ros', 'nav2_msgs'))
pytestmark = pytest.mark.skipif(MISSING, reason='ROS 없음 — map 입력 연결 L2 미실행')

if not MISSING:
    import rclpy
    from nav_msgs.msg import OccupancyGrid
    from rclpy.qos import DurabilityPolicy, QoSProfile

    from rokey_p3_navigation.speed_governor_node import SpeedGovernor


@pytest.mark.parametrize(('extra_args', 'suffix'), [
    ([], 'map'),
    (['-p', 'map_topic:=global_costmap/costmap'], 'global_costmap/costmap'),
    (['-r', 'map:=/governor_source_test/global_costmap/costmap'], 'global_costmap/costmap'),
])
def test_filter_receives_only_the_resolved_input_topic(extra_args, suffix):
    """잘못된 소스를 지정하면 실제로 그 격자를 받는다는 반례까지 확인한다. 필터가 소스를 교정하지는 않는다."""
    rclpy.init(args=['--ros-args', '-r', '__ns:=/governor_source_test', *extra_args])
    node = probe = None
    try:
        node = SpeedGovernor()
        # 전역 map remap은 감속기에만 적용한다. 시험 발행자까지 적용하면 decoy/source가 합쳐진다.
        probe = rclpy.create_node('map_source_probe', use_global_arguments=False)
        expected = '/governor_source_test/' + suffix
        assert node._map_topic == expected
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        other = 'global_costmap/costmap' if suffix == 'map' else 'map'
        decoy = probe.create_publisher(OccupancyGrid, '/governor_source_test/' + other, qos)
        source = probe.create_publisher(OccupancyGrid, expected, qos)
        assert source.topic_name == expected
        assert decoy.topic_name != source.topic_name
        message = OccupancyGrid()
        message.header.frame_id = 'map'
        message.info.width = message.info.height = 1
        message.info.resolution = 0.05
        message.info.origin.orientation.w = 1.0
        message.data = [100]
        decoy.publish(message)
        until = time.monotonic() + 0.3
        while time.monotonic() < until:
            rclpy.spin_once(node, timeout_sec=0.05)
        assert node._static is None
        message.data = [0]
        source.publish(message)
        until = time.monotonic() + 3.0
        while node._static is None and time.monotonic() < until:
            rclpy.spin_once(node, timeout_sec=0.05)
        assert node._static is not None, f'정적 입력 {expected}를 받지 못함'
        assert node._static[0] == [0]
    finally:
        if probe is not None:
            probe.destroy_node()
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()
