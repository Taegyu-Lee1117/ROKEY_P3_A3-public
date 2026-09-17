"""Isaac 어댑터. Isaac 의 JSON 토픽(std_msgs/String)을 계약 v1 이름·타입으로 바꾼다.

Isaac Sim 5.1 내부 Python(3.11)은 rokey_p3_interfaces 를 import 하지 못한다. 그래서 Isaac 은 JSON 토픽만 내고
이 노드가 계약 타입으로 옮긴다. 켜면 orchestrator 입장에서 stub_sim 의 같은 기능과 구별이 안 돼야 한다.
형식은 sim/README.md "Isaac ↔ ROS 어댑터 인터페이스 (JSON, v1)" 표를 따른다(isaac_json.py).

내는 것: /pharmacy/dispense(srv Dispense), /sim/reset(srv Reset), /pharmacy/belt(BeltState, H), /events(Event, L 500).
Isaac 과 주고받는 것: /isaac/pharmacy/dispense_request·dispense_response, /isaac/sim/reset_request·reset_response,
/isaac/pharmacy/belt, /isaac/events.

- 서비스 응답 시한은 이 노드가 wall 로 잰다(계약 7절: Dispense 2 s, Reset 30 s). Isaac 구독자가 안 보이는 시간도
  시한 안에 든다. 넘으면 Dispense 는 accepted=false(message not_ready), Reset 은 ok=false 로 답하고 로그 한 줄.
- 응답은 Dispense 는 request_id, Reset 은 epoch 로 기다리는 요청에 맞춘다. 기다리는 요청이 없는 응답(늦은 응답 포함)은
  버리고 로그 한 줄. request_id 는 맞는데 order_id 가 다르면 거부로 돌린다.
- JSON 형식 오류는 버리고 로그 한 줄. 응답이면 그 요청은 시한으로 실패한다.
- stamp 는 JSON 의 sim time 을 header.stamp 로 옮긴다.
- 이벤트 epoch: Isaac 은 첫 리셋 전에 0 을 싣는다. 계약 4절의 epoch 는 1 부터라서, 0 이면 이 노드가 /events 에서 본
  가장 큰 epoch(시작 1)로 바꾼다. stub_sim 이 이벤트에 싣는 값과 같다.
- /isaac/events 는 transient local 이다. 이 노드가 늦게 뜨면 Isaac 의 지난 이벤트도 /events 로 다시 나간다.
"""

import threading
import time

import rclpy
from builtin_interfaces.msg import Time
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup, ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import String

from rokey_p3_bringup import isaac_json
from rokey_p3_interfaces.msg import BeltState, Event
from rokey_p3_interfaces.srv import Dispense, Reset
from rokey_p3_orchestrator.ros_qos import heartbeat_qos, latched_qos, reliable_qos

DISPENSE_REQUEST = '/isaac/pharmacy/dispense_request'
DISPENSE_RESPONSE = '/isaac/pharmacy/dispense_response'
RESET_REQUEST = '/isaac/sim/reset_request'
RESET_RESPONSE = '/isaac/sim/reset_response'
BELT = '/isaac/pharmacy/belt'
EVENTS = '/isaac/events'
POLL_S = 0.01


class Waiter:
    """응답 하나를 기다린다. 응답 콜백 스레드가 채운다."""

    def __init__(self):
        self.done = threading.Event()
        self.response = None

    def fill(self, response):
        self.response = response
        self.done.set()


class IsaacAdapter(Node):
    """isaac_adapter 노드."""

    def __init__(self, **kwargs):
        super().__init__('isaac_adapter', **kwargs)
        self.declare_parameter('dispense_timeout_s', 2.0)      # 계약 7절
        self.declare_parameter('reset_timeout_s', 30.0)        # 계약 7절
        self._dispense_timeout_s = float(self.get_parameter('dispense_timeout_s').value)
        self._reset_timeout_s = float(self.get_parameter('reset_timeout_s').value)

        self._lock = threading.Lock()
        self._dispense_waiters = {}      # request_id → [Waiter]
        self._reset_waiters = {}         # epoch → [Waiter]
        self._epoch = 1                  # /events 에서 본 가장 큰 epoch
        services = ReentrantCallbackGroup()
        inbound = MutuallyExclusiveCallbackGroup()

        self._dispense_pub = self.create_publisher(String, DISPENSE_REQUEST, reliable_qos(10))
        self._reset_pub = self.create_publisher(String, RESET_REQUEST, reliable_qos(10))
        self._belt_pub = self.create_publisher(BeltState, '/pharmacy/belt', heartbeat_qos())
        self._event_pub = self.create_publisher(Event, '/events', latched_qos(500))

        self.create_subscription(String, DISPENSE_RESPONSE, self._on_dispense_response, reliable_qos(10),
                                 callback_group=inbound)
        self.create_subscription(String, RESET_RESPONSE, self._on_reset_response, reliable_qos(10),
                                 callback_group=inbound)
        self.create_subscription(String, BELT, self._on_belt, heartbeat_qos(), callback_group=inbound)
        self.create_subscription(String, EVENTS, self._on_isaac_event, latched_qos(500), callback_group=inbound)
        self.create_subscription(Event, '/events', self._on_event, latched_qos(500), callback_group=inbound)

        self.create_service(Dispense, '/pharmacy/dispense', self._on_dispense, callback_group=services)
        self.create_service(Reset, '/sim/reset', self._on_reset, callback_group=services)
        self.get_logger().info(
            f'isaac_adapter up. 시한 Dispense {self._dispense_timeout_s:g} s, Reset {self._reset_timeout_s:g} s(wall).')

    # 서비스 ---------------------------------------------------------------

    def _send_and_wait(self, publisher, text, waiters, key, timeout_s):
        """구독자가 보이면 보내고 응답을 기다린다. 시한 안에 못 받으면 (None, 이유)."""
        deadline = time.monotonic() + timeout_s
        waiter = Waiter()
        with self._lock:
            waiters.setdefault(key, []).append(waiter)
        try:
            while publisher.get_subscription_count() == 0:
                if time.monotonic() >= deadline or not rclpy.ok(context=self.context):
                    return None, f'{publisher.topic_name} 구독자(Isaac)가 {timeout_s:g} s 안에 안 보였다'
                time.sleep(POLL_S)
            publisher.publish(String(data=text))
            if waiter.done.wait(max(0.0, deadline - time.monotonic())):
                return waiter.response, ''
            return None, f'{timeout_s:g} s 안에 응답이 없다'
        finally:
            with self._lock:
                pending = waiters.get(key, [])
                if waiter in pending:
                    pending.remove(waiter)
                if not pending:
                    waiters.pop(key, None)

    def _on_dispense(self, request, response):
        try:
            text = isaac_json.dispense_request(request.request_id, request.order_id)
        except isaac_json.IsaacJsonError as error:
            self.get_logger().warning(
                f'Dispense {request.request_id!r} {request.order_id}: 보내지 않고 거부한다. {error}')
            response.accepted, response.message = False, 'not_ready'
            return response
        answer, reason = self._send_and_wait(
            self._dispense_pub, text, self._dispense_waiters, request.request_id, self._dispense_timeout_s)
        if answer is None:
            self.get_logger().warning(f'Dispense {request.request_id} {request.order_id}: 거부로 답한다. {reason}')
            response.accepted, response.message = False, 'not_ready'
        elif answer['order_id'] != request.order_id:
            self.get_logger().warning(
                f'Dispense {request.request_id}: 응답 order_id {answer["order_id"]} 가 '
                f'요청 {request.order_id} 와 다르다. 거부로 답한다.')
            response.accepted, response.message = False, 'not_ready'
        else:
            response.accepted, response.message = answer['accepted'], answer['message']
        return response

    def _on_reset(self, request, response):
        answer, reason = self._send_and_wait(
            self._reset_pub, isaac_json.reset_request(request.epoch), self._reset_waiters, int(request.epoch),
            self._reset_timeout_s)
        if answer is None:
            self.get_logger().warning(f'/sim/reset epoch={request.epoch}: 실패로 답한다. {reason}')
            response.ok, response.message = False, f'isaac_adapter: {reason}'
        else:
            response.ok, response.message = answer['ok'], answer['message']
        return response

    # Isaac → 어댑터 ---------------------------------------------------------------

    def _parse(self, parser, msg, topic):
        try:
            return parser(msg.data)
        except isaac_json.IsaacJsonError as error:
            self.get_logger().warning(f'{topic} 형식 오류로 버린다: {error} | {msg.data[:200]}')
            return None

    def _deliver(self, waiters, key, answer, topic):
        with self._lock:
            pending = list(waiters.get(key, []))
        if not pending:
            self.get_logger().warning(
                f'{topic}: 기다리는 요청이 없는 응답을 버린다({key!r}). 시한 뒤에 왔거나 다른 요청이다.')
            return
        for waiter in pending:
            waiter.fill(answer)

    def _on_dispense_response(self, msg):
        answer = self._parse(isaac_json.parse_dispense_response, msg, DISPENSE_RESPONSE)
        if answer is not None:
            self._deliver(self._dispense_waiters, answer['request_id'], answer, DISPENSE_RESPONSE)

    def _on_reset_response(self, msg):
        answer = self._parse(isaac_json.parse_reset_response, msg, RESET_RESPONSE)
        if answer is not None:
            self._deliver(self._reset_waiters, answer['epoch'], answer, RESET_RESPONSE)

    def _on_belt(self, msg):
        belt = self._parse(isaac_json.parse_belt, msg, BELT)
        if belt is None:
            return
        out = BeltState()
        out.header.stamp = Time(sec=belt['stamp'][0], nanosec=belt['stamp'][1])
        out.occupied = belt['occupied']
        out.at_end = belt['at_end']
        out.order_id = belt['order_id']
        self._belt_pub.publish(out)

    def _on_isaac_event(self, msg):
        event = self._parse(isaac_json.parse_event, msg, EVENTS)
        if event is None:
            return
        out = Event()
        out.header.stamp = Time(sec=event['stamp'][0], nanosec=event['stamp'][1])
        out.name = event['name']
        out.request_id = event['request_id']
        out.order_id = event['order_id']
        out.robot_id = event['robot_id']
        with self._lock:
            out.epoch = event['epoch'] or self._epoch
        out.detail = event['detail']
        self._event_pub.publish(out)

    def _on_event(self, msg):
        with self._lock:
            if msg.epoch > self._epoch:
                self._epoch = msg.epoch


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = IsaacAdapter()
    # 서비스 콜백이 응답을 기다리며 스레드를 잡는다. 응답 구독은 다른 스레드에서 돈다.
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
