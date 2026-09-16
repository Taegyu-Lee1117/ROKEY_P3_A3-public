"""occupancy map, Nav2, keepout 마스크, 도킹, 대기 열 이동. navigation 담당.

뼈대 노드다. 기동해서 로그 한 줄을 남기고 spin 한다. 실제 동작은 아직 없다.
"""

import rclpy
from rclpy.node import Node


class FleetNode(Node):
    """fleet 노드."""

    def __init__(self):
        super().__init__('fleet')
        self.get_logger().info('fleet skeleton up. 구역 이동 액션은 아직 없다.')


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = FleetNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
