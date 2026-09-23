"""speed_governor: 지역 코스트맵의 여유로 Nav2 속도 제한을 낸다.

재범 9/23: 넓은 복도에서 0.8–1.0 m/s, 장애물·문 근처에서만 0.5. 최고 속도를 올리고(`nav2_params.yaml`)
가까울 때만 다시 줄이는 방식이다 — 9/23 낮의 단순 두 배(#526)가 고정물 touch 로 되돌아간 것이 그 이유다(#547).

- 받는 것: `local_costmap/costmap` (`nav_msgs/OccupancyGrid`, rolling window라 한가운데가 로봇이다)
- 내는 것: `speed_limit` (`nav2_msgs/SpeedLimit`, `percentage=true`) — `controller_server` 의 `speed_limit_topic`

판단은 `speed_governor.py` 에 있다(ROS 없이 시험한다). 이 노드는 구독·계산·발행만 한다.
코스트맵이 아직 안 왔으면 **느린 쪽**을 먼저 보낸다 — 모르는 채로 빨라지지 않는다.
"""

import rclpy
from nav2_msgs.msg import SpeedLimit
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy

from rokey_p3_navigation import speed_governor as governor


class SpeedGovernor(Node):
    """여유를 재서 속도 제한을 낸다."""

    def __init__(self):
        super().__init__('speed_governor')
        self._near = float(self.declare_parameter('near_m', governor.NEAR_M).value)
        self._far = float(self.declare_parameter('far_m', governor.FAR_M).value)
        self._slow = float(self.declare_parameter('slow_percent', governor.SLOW_PERCENT).value)
        self._lethal = int(self.declare_parameter('lethal_cost', governor.LETHAL).value)
        self._step = float(self.declare_parameter('report_step_percent', 5.0).value)
        costmap_topic = str(self.declare_parameter('costmap_topic', 'local_costmap/costmap').value)
        limit_topic = str(self.declare_parameter('speed_limit_topic', 'speed_limit').value)
        if self._far <= self._near:
            raise ValueError(f'far_m({self._far}) 은 near_m({self._near}) 보다 커야 한다')

        self._sent = None
        # 코스트맵은 latched 로 온다(Nav2 기본). 제한은 최신 하나만 의미가 있다.
        self._limit_pub = self.create_publisher(SpeedLimit, limit_topic, QoSProfile(
            depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL,
            history=HistoryPolicy.KEEP_LAST))
        self.create_subscription(OccupancyGrid, costmap_topic, self._on_costmap, QoSProfile(
            depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL,
            history=HistoryPolicy.KEEP_LAST))
        self._seen = 0
        self.get_logger().info(
            f'speed_governor up. {self.resolve_topic_name(costmap_topic)} → '
            f'{self.resolve_topic_name(limit_topic)}. '
            f'여유 {self._near:g} m 이하 {self._slow:g}%, {self._far:g} m 이상 100%. '
            f'(고른 값이다. 잰 값이 아니다)')
        self._publish(None)          # 첫 코스트맵 전에는 느린 쪽으로 둔다
        # 코스트맵이 안 오면 제한이 `여유 모름`(=느린 쪽)에 붙은 채 회차가 끝난다. 9/23 이 그랬다 —
        # 조용히 느리게 가는 대신 무엇을 못 받고 있는지 주기적으로 말한다.
        self._warn_topic = self.resolve_topic_name(costmap_topic)
        self.create_timer(float(self.declare_parameter('warn_period_s', 10.0).value), self._warn_if_silent)

    def _warn_if_silent(self):
        if self._seen:
            return
        self.get_logger().warn(
            f'{self._warn_topic} 를 아직 한 번도 못 받았다. 속도 제한이 {self._slow:g}% 에 머문다 — '
            f'local_costmap 의 always_send_full_costmap 과 네임스페이스를 본다')

    def _on_costmap(self, msg):
        self._seen += 1
        free = governor.clearance(msg.data, msg.info.width, msg.info.height, msg.info.resolution,
                                  lethal=self._lethal, radius_m=self._far)
        self._publish(free)

    def _publish(self, free_m):
        percent = governor.limit_percent(free_m, self._near, self._far, self._slow)
        if not governor.changed(self._sent, percent, self._step):
            return
        message = SpeedLimit()
        message.header.stamp = self.get_clock().now().to_msg()
        message.percentage = True
        message.speed_limit = percent
        self._limit_pub.publish(message)
        self.get_logger().info(
            f'speed limit {percent:.0f}% '
            f'(여유 {"모름" if free_m is None else f"{free_m:.2f} m"})')
        self._sent = percent


def main(args=None):
    rclpy.init(args=args)
    node = SpeedGovernor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
