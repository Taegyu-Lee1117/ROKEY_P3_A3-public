"""기동 조합. 뼈대 launch. orchestration 담당 소유.

뼈대 노드다. 기동해서 로그 한 줄을 남기고 spin 한다. 실제 동작은 아직 없다.
"""

import rclpy
from rclpy.node import Node


class BringupCheck(Node):
    """bringup_check 노드."""

    def __init__(self):
        super().__init__('bringup_check')
        self.get_logger().info('bringup_check up. 기동 조합 확인 로직은 아직 없다.')


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = BringupCheck()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
