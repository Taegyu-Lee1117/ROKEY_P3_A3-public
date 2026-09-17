"""스텁 시뮬레이터. isaac_standalone 을 계약과 같은 이름으로 대신한다(계약 8절).

내는 것: /clock, /pharmacy/belt, /amr_1/gripper/holding, /evaluator/cabinet, DISPENSED, POUCH_AT_END.
받는 것: /pharmacy/dispense, /sim/reset.

/clock 작성자는 하나다(계약 4절). 브릿지가 /clock 을 내는 구성에서는 publish_clock=false 로
/clock 을 내지 않고, use_sim_time=true 로 브릿지 시계를 따라 stamp 를 찍는다.
publish_clock 과 use_sim_time 은 서로 반대여야 한다. launch 가 그렇게 묶는다.

지름길 둘:
- 봉투가 어느 보관함에 들어갔는지는 주문 풀 파일로 안다. 스텁은 볼 수 없다.
- /clock 을 되감지 않는다. 리셋 때 씬 상태만 지운다. sim time 되감기는 Isaac 것이고 L3 에서 본다.
"""

import time

import rclpy
from builtin_interfaces.msg import Time
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from std_msgs.msg import Bool

from rokey_p3_bringup.stubs import common
from rokey_p3_interfaces.msg import BeltState, CabinetObservation
from rokey_p3_interfaces.srv import Dispense, Reset
from rokey_p3_orchestrator.ros_qos import heartbeat_qos, latched_qos, reliable_qos


class StubSim(Node):
    """stub_sim 노드."""

    def __init__(self, **kwargs):
        super().__init__('stub_sim', **kwargs)
        self.declare_parameter('order_pool_file', '')
        self.declare_parameter('belt_travel_s', 1.0)
        self.declare_parameter('clock_rate_hz', 60.0)
        self.declare_parameter('publish_clock', True)
        self._pool = common.load_pool_index(
            self.get_parameter('order_pool_file').value or common.default_pool_path())
        self._travel_s = float(self.get_parameter('belt_travel_s').value)
        self._publishes_clock = bool(self.get_parameter('publish_clock').value)
        use_sim_time = bool(self.get_parameter('use_sim_time').value)
        if self._publishes_clock == use_sim_time:
            # 둘 다 true 면 자기 /clock 을 기다리느라 타이머가 서고, 둘 다 false 면 stamp 가 wall 이 된다.
            self.get_logger().warning(
                f'publish_clock={self._publishes_clock} 인데 use_sim_time={use_sim_time} 이다. '
                '서로 반대여야 한다(계약 4절).')

        self._started = time.monotonic()
        self._belt = BeltState()
        self._holding = False
        self._cabinet = {}
        self._pending_at_end = None
        group = ReentrantCallbackGroup()

        if self._publishes_clock:
            self._clock_pub = self.create_publisher(Clock, '/clock', reliable_qos())
        self._belt_pub = self.create_publisher(BeltState, '/pharmacy/belt', heartbeat_qos())
        self._holding_pub = self.create_publisher(
            Bool, f'/{common.NAMESPACE}/gripper/holding', heartbeat_qos())
        self._cabinet_pub = self.create_publisher(
            CabinetObservation, '/evaluator/cabinet', latched_qos(50))

        self._events = common.EventIo(self, 'dispenser', self._on_event, self._stamp)
        self.create_service(Dispense, '/pharmacy/dispense', self._on_dispense, callback_group=group)
        self.create_service(Reset, '/sim/reset', self._on_reset, callback_group=group)

        if self._publishes_clock:
            rate = float(self.get_parameter('clock_rate_hz').value)
            self.create_timer(1.0 / rate, self._publish_clock)
        self.create_timer(0.2, self._publish_belt)      # H = 5 Hz
        self.create_timer(0.1, self._publish_holding)   # H = 10 Hz
        self.create_timer(1.0, self._publish_cabinet)
        self.create_timer(0.05, self._advance_belt)
        if self._publishes_clock:
            self.get_logger().info('stub_sim up. /clock 을 낸다. use_sim_time 은 쓰지 않는다.')
        else:
            self.get_logger().info('stub_sim up. /clock 은 내지 않고 브릿지 /clock 을 따른다.')

    # 시간 ---------------------------------------------------------------

    def _seconds(self):
        """벨트 이동 판정용 wall 경과. 스텁 내부 타이밍이지 측정값이 아니다."""
        return time.monotonic() - self._started

    def _stamp(self):
        """sim time stamp(계약 4절). /clock 을 내지 않으면 브릿지 /clock 을 따른 노드 시계다."""
        if not self._publishes_clock:
            return self.get_clock().now().to_msg()
        seconds = self._seconds()
        return Time(sec=int(seconds), nanosec=int((seconds % 1.0) * 1e9))

    def _publish_clock(self):
        self._clock_pub.publish(Clock(clock=self._stamp()))

    # 상태 토픽 ------------------------------------------------------------

    def _publish_belt(self):
        self._belt.header.stamp = self._stamp()
        self._belt_pub.publish(self._belt)

    def _publish_holding(self):
        self._holding_pub.publish(Bool(data=self._holding))

    def _publish_cabinet(self):
        for order_id, cabinet in sorted(self._cabinet.items()):
            self._emit_cabinet(order_id, cabinet)

    def _emit_cabinet(self, order_id, cabinet):
        msg = CabinetObservation()
        msg.header.stamp = self._stamp()
        msg.cabinet_id = cabinet
        msg.order_id = order_id
        msg.present = True
        self._cabinet_pub.publish(msg)

    # 벨트 ---------------------------------------------------------------

    def _advance_belt(self):
        if self._pending_at_end is None or self._seconds() < self._pending_at_end:
            return
        self._pending_at_end = None
        self._belt.at_end = True
        self._events.emit('POUCH_AT_END', order_id=self._belt.order_id)

    def _on_dispense(self, request, response):
        if self._belt.occupied:
            response.accepted = False
            response.message = 'belt_occupied'
            return response
        if request.order_id not in self._pool:
            response.accepted = False
            response.message = 'unknown_order'
            return response
        self._belt.occupied = True
        self._belt.at_end = False
        self._belt.order_id = request.order_id
        self._pending_at_end = self._seconds() + self._travel_s
        self._events.emit('DISPENSED', request.request_id, request.order_id)
        response.accepted = True
        response.message = ''
        return response

    def _on_reset(self, request, response):
        """계약 6절 2. 봉투 prim 삭제, 벨트 정지, 그리퍼 열기."""
        self._belt = BeltState()
        self._holding = False
        self._cabinet.clear()
        self._pending_at_end = None
        self.get_logger().info(f'reset epoch={request.epoch}. 벨트와 보관함을 비웠다.')
        response.ok = True
        response.message = ''
        return response

    # 팔이 낸 이벤트로 물리를 흉내 낸다 ------------------------------------

    def _on_event(self, msg):
        if msg.name == 'POUCH_PICKED':
            self._holding = True
            if self._belt.occupied and msg.order_id == self._belt.order_id:
                self._belt = BeltState()
        elif msg.name == 'POUCH_LOADED':
            self._holding = False
        elif msg.name == 'POUCH_PLACED':
            self._holding = False
            cabinet = common.cabinet_id(self._pool, msg.order_id)
            if cabinet:
                self._cabinet[msg.order_id] = cabinet
                self._emit_cabinet(msg.order_id, cabinet)


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = StubSim()
    # 액션 실행 콜백이 스레드를 오래 잡는다. 코어 수가 적은 기계에서도 굶지 않게 고정한다.
    executor = MultiThreadedExecutor(num_threads=8)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
