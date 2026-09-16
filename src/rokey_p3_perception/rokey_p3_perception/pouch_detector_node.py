"""봉투 YOLO 검출, QR 판독, 사람 인식 기록. manipulation 담당 소유.

뼈대 노드다. 기동해서 로그 한 줄을 남기고 spin 한다. 실제 동작은 아직 없다.
"""

import rclpy
from rclpy.node import Node


class PouchDetectorNode(Node):
    """pouch_detector 노드."""

    def __init__(self):
        super().__init__('pouch_detector')
        self.get_logger().info('pouch_detector skeleton up. 검출은 아직 없다.')


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = PouchDetectorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
