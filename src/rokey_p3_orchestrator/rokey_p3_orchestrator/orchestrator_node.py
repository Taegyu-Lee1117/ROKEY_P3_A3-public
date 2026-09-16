"""요청 수락·배차·조제기 재고 로직·종료 상태·메트릭. orchestration 담당.

뼈대 노드다. 기동해서 로그 한 줄을 남기고 spin 한다. 실제 동작은 아직 없다.
"""

import rclpy
from rclpy.node import Node


class OrchestratorNode(Node):
    """orchestrator 노드."""

    def __init__(self):
        super().__init__('orchestrator')
        self.get_logger().info('orchestrator skeleton up. 요청 처리 로직은 아직 없다.')


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = OrchestratorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
