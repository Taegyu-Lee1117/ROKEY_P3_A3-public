"""Deliver 서버와 트립 FSM 배선. 계약 1절·2.5절·5절·6절, ADR 0001.

이 파일에는 판단이 없다. 입력을 FSM 에 넣고 FSM 이 돌려준 명령을 ROS 로 옮긴다.
상태·전이·guard·이벤트 순서는 trip_fsm.py 에, 재고 규칙은 dispenser_inventory.py 에,
보충(Refill) 판단은 refill_planner.py 에 있다. 보충은 트립 FSM 밖에서 트립과 병렬로 돈다.

- 인터락 사전 확인은 FSM 의 guard 다. 실행하는 쪽(fleet, arm)도 같은 조건을 본다(계약 5절, 이중).
- epoch 는 이 노드만 발급한다(계약 4절). 이전 epoch 의 액션 결과는 버린다.
- SUCCESS 는 내지 않는다. 주장은 DELIVERED 까지이고 판정은 event_logger 가 한다(계약 8절).
"""

import os
import threading
import time
from functools import partial

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from rclpy.action import ActionClient, ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import Bool

from rokey_p3_interfaces.action import Deliver, GoToZone, PickPouch, Refill, ScanTag
from rokey_p3_interfaces.msg import (BeltState, DeliveryRequest, DispenserSlot, DispenserStatus,
                                     Event, OrderStatus, TagRead)
from rokey_p3_interfaces.srv import Dispense, Reset
from rokey_p3_navigation.zones import is_zone_id
from rokey_p3_orchestrator import order_pool, refill_planner, trip_fsm
from rokey_p3_orchestrator.dispenser_inventory import load_inventory
from rokey_p3_orchestrator.ros_qos import heartbeat_qos, latched_qos, reliable_qos

DEFAULT_ROBOT_ID = 'amr_1'
STATE_FRESH_S = 1.0          # 계약 4절: 상태 토픽(H)의 신선도는 wall 로 잰다
RESET_SETTLE_S = 3.0         # 계약 6절 5: RESET_DONE 뒤 3 s wall

MODE_NAMES = {
    DeliveryRequest.MODE_SINGLE: trip_fsm.MODE_SINGLE,
    DeliveryRequest.MODE_URGENT: trip_fsm.MODE_URGENT,
    DeliveryRequest.MODE_BATCH_ROOM: trip_fsm.MODE_BATCH_ROOM,
    DeliveryRequest.MODE_BATCH_WARD: trip_fsm.MODE_BATCH_WARD,
}

# OrderStatus.msg 의 값. STATE_SUCCESS(10) 는 없다. 오케스트레이터는 그것을 발행하지 않는다.
ORDER_STATE_VALUES = {
    trip_fsm.ORDER_ACCEPTED: OrderStatus.STATE_ACCEPTED,
    trip_fsm.ORDER_DISPENSED: OrderStatus.STATE_IN_PROGRESS,
    trip_fsm.ORDER_LOADED: OrderStatus.STATE_IN_PROGRESS,
    trip_fsm.ORDER_DELIVERED: OrderStatus.STATE_DELIVERED,
    'HOLD_RETURN': OrderStatus.STATE_HOLD_RETURN,
    'ABORT': OrderStatus.STATE_ABORT,
    'TIMEOUT': OrderStatus.STATE_TIMEOUT,
}

TAG_KINDS = {trip_fsm.KIND_PATIENT: TagRead.KIND_PATIENT,
             trip_fsm.KIND_STATION: TagRead.KIND_STATION}

PICK_SOURCES = {trip_fsm.SOURCE_BELT: PickPouch.Goal.SOURCE_BELT,
                trip_fsm.SOURCE_DECK: PickPouch.Goal.SOURCE_DECK}


def share_config(name):
    """설치된 패키지 share 의 설정 파일. 경로를 하드코딩하지 않는다."""
    return os.path.join(get_package_share_directory('rokey_p3_orchestrator'), 'config', name)


def read_yaml(path):
    """YAML 한 파일."""
    with open(path, encoding='utf-8') as handle:
        return yaml.safe_load(handle)


class OrchestratorNode(Node):
    """orchestrator 노드. Deliver 서버 하나, 트립 FSM 하나."""

    def __init__(self, **kwargs):
        super().__init__('orchestrator', **kwargs)
        self.declare_parameter('robot_id', DEFAULT_ROBOT_ID)
        self.declare_parameter('order_pool_file', '')
        self.declare_parameter('dispenser_file', '')
        self.declare_parameter('load_zone', 'load')
        self.declare_parameter('dock_zone', 'dock_1')
        self.declare_parameter('arriving_distance_m', 3.0)
        self.declare_parameter('trip_limit_s', 600.0)
        # true 면 조제실 구간만 돈다. 적재 뒤 도크로 복귀하고 실은 주문은 HOLD_RETURN 이다.
        self.declare_parameter('pharmacy_only', False)
        self._robot_id = str(self.get_parameter('robot_id').value or DEFAULT_ROBOT_ID)

        self._pool_path = self.get_parameter('order_pool_file').value or share_config('order_pool.yaml')
        self._dispenser_path = (self.get_parameter('dispenser_file').value
                                or share_config('dispenser.yaml'))
        self._pool = {order.order_id: order
                      for order in order_pool.load_pool(read_yaml(self._pool_path))}

        self._lock = threading.RLock()
        self._epoch = 1
        self._accept_after = 0.0
        self._used_requests = set()
        self._used_orders = set()
        self._states = {}
        self._pushed = {}
        self._goals = {}
        self._status = {}
        self._deliver_done = threading.Event()
        self._deliver_result = None

        self._fsm = trip_fsm.TripFsm(
            config=trip_fsm.TripConfig(
                load_zone=str(self.get_parameter('load_zone').value),
                dock_zone=str(self.get_parameter('dock_zone').value),
                arriving_distance_m=float(self.get_parameter('arriving_distance_m').value),
                trip_limit_s=float(self.get_parameter('trip_limit_s').value),
                pharmacy_only=bool(self.get_parameter('pharmacy_only').value)),
            inventory=load_inventory(read_yaml(self._dispenser_path)),
            patient_beds={order.patient_id: order.bed for order in self._pool.values()})

        # 보충 클라이언트. 트립 FSM 밖에서 트립과 병렬로 돈다(refill_planner.py).
        self.declare_parameter('refill_retry_delay_s', 5.0)
        self.declare_parameter('refill_max_attempts', 3)
        # 장착한 캐니스터의 로트·유통기한·수량은 재고 파일의 선반에서 꺼낸다(A 안, 계약 2.1절 끝).
        # 리셋은 _fsm.inventory 를 파일에서 다시 읽으므로 선반도 함께 돌아간다.
        self._refill = refill_planner.RefillPlanner(
            self._fsm.inventory, source=refill_planner.ShelfSource(lambda: self._fsm.inventory),
            retry_delay_s=float(self.get_parameter('refill_retry_delay_s').value),
            max_attempts=int(self.get_parameter('refill_max_attempts').value),
            epoch=self._epoch)

        group = ReentrantCallbackGroup()
        namespace = f'/{self._robot_id}'
        self._event_pub = self.create_publisher(Event, '/events', latched_qos(500))
        self._status_pub = self.create_publisher(OrderStatus, '/orders/status', latched_qos(50))
        self._dispenser_pub = self.create_publisher(
            DispenserStatus, '/pharmacy/dispenser/status', latched_qos(1))

        # 이름을 rclpy Node 의 내부 속성과 겹치게 두면 안 된다. 아래 액션 클라이언트 표를
        # `_clients` 로 두면 Node 가 create_client 에서 append 하는 목록을 덮어써서 깨진다.
        self._action_clients = {
            trip_fsm.GO_TO_ZONE: ActionClient(self, GoToZone, f'{namespace}/go_to_zone',
                                              callback_group=group),
            trip_fsm.PICK_POUCH: ActionClient(self, PickPouch, f'{namespace}/pick_pouch',
                                              callback_group=group),
            refill_planner.REFILL: ActionClient(self, Refill, '/m0609/refill', callback_group=group),
            trip_fsm.SCAN_TAG: ActionClient(self, ScanTag, f'{namespace}/scan_tag',
                                            callback_group=group),
        }
        self._dispense = self.create_client(Dispense, '/pharmacy/dispense', callback_group=group)
        self._sim_reset = self.create_client(Reset, '/sim/reset', callback_group=group)

        self.create_subscription(Bool, f'{namespace}/arm/at_home',
                                 partial(self._on_bool, trip_fsm.AT_HOME), heartbeat_qos())
        self.create_subscription(Bool, f'{namespace}/base/stopped',
                                 partial(self._on_bool, trip_fsm.BASE_STOPPED), heartbeat_qos())
        self.create_subscription(Bool, f'{namespace}/gripper/holding',
                                 partial(self._on_bool, trip_fsm.HOLDING), heartbeat_qos())
        self.create_subscription(BeltState, '/pharmacy/belt', self._on_belt, heartbeat_qos())
        self.create_subscription(TagRead, f'{namespace}/hand_camera/tag_reads',
                                 self._on_tag, reliable_qos())

        ActionServer(self, Deliver, '/deliver', goal_callback=self._on_deliver_goal,
                     cancel_callback=lambda _: CancelResponse.REJECT,
                     execute_callback=self._execute_deliver, callback_group=group)
        self.create_service(Reset, '~/reset', self._on_reset, callback_group=group)

        self.create_timer(0.1, self._tick, callback_group=group)
        self.create_timer(1.0, self._publish_dispenser, callback_group=group)
        self.get_logger().info(f'orchestrator up. 주문 풀 {len(self._pool)}건, epoch={self._epoch}, '
                               f'pharmacy_only={self._fsm.config.pharmacy_only}')

    # 입력 ---------------------------------------------------------------

    def _on_bool(self, name, msg):
        with self._lock:
            self._states[name] = (bool(msg.data), time.monotonic())
            self._push(name)

    def _on_belt(self, msg):
        value = {'occupied': msg.occupied, 'at_end': msg.at_end, 'order_id': msg.order_id}
        with self._lock:
            self._states[trip_fsm.BELT] = (value, time.monotonic())
            self._push(trip_fsm.BELT)

    def _on_tag(self, msg):
        if msg.status != TagRead.STATUS_OK:
            return
        with self._lock:
            self._run(self._fsm.tag(msg.tag_id))

    def _push(self, name):
        value, seen = self._states[name]
        fresh = (time.monotonic() - seen) <= STATE_FRESH_S
        if self._pushed.get(name) == (repr(value), fresh):
            return
        self._pushed[name] = (repr(value), fresh)
        self._run(self._fsm.state_update(name, value, fresh))

    def _tick(self):
        with self._lock:
            for name in list(self._states):
                self._push(name)
            now = self.get_clock().now().nanoseconds * 1e-9
            self._run(self._fsm.tick(now, time.monotonic()))
            self._run(self._refill.tick(now))

    # Deliver 서버 ---------------------------------------------------------

    def _to_fsm_request(self, request):
        return {
            'request_id': request.request_id,
            'mode': MODE_NAMES.get(request.mode, trip_fsm.MODE_SINGLE),
            'destination_id': request.destination_id,
            'orders': [{'order_id': o.order_id, 'patient_id': o.patient_id, 'item_id': o.item_id}
                       for o in request.orders],
        }

    def _refuse(self, reason):
        # 계약 2.5절: 거부는 goal 거부로 끝난다. 이벤트도 지표 분모도 없다.
        self.get_logger().warning(f'Deliver goal 거부: {reason}')
        return GoalResponse.REJECT

    def _on_deliver_goal(self, goal):
        request = goal.request
        with self._lock:
            if time.monotonic() < self._accept_after:
                return self._refuse('리셋 barrier 가 아직 안 끝났다')
            if not request.orders:
                return self._refuse('orders 가 비었다')
            if request.request_id in self._used_requests:
                return self._refuse(f'{request.request_id} 는 이미 받은 ID 다')
            if not is_zone_id(request.destination_id):
                return self._refuse(f'{request.destination_id} 는 구역 ID 가 아니다')
            for order in request.orders:
                if order.order_id not in self._pool:
                    return self._refuse(f'{order.order_id} 가 주문 풀에 없다')
                if order.order_id in self._used_orders:
                    return self._refuse(f'{order.order_id} 는 이미 쓴 주문이다')
            if not self._fsm.accepts(self._to_fsm_request(request)):
                return self._refuse('진행 중 트립이 있거나 정거장을 만들 수 없다')
            self._used_requests.add(request.request_id)
            self._used_orders.update(order.order_id for order in request.orders)
        return GoalResponse.ACCEPT

    def _execute_deliver(self, goal_handle):
        request = goal_handle.request.request
        self._deliver_done.clear()
        with self._lock:
            self._deliver_result = None
            self._status.clear()
            commands = self._fsm.request(self._to_fsm_request(request))
            self._run(commands)
        if not commands:
            goal_handle.abort()
            return Deliver.Result(success=False)
        self._deliver_done.wait()
        with self._lock:
            result, aborted = self._deliver_result
        if aborted:
            goal_handle.abort()
        else:
            goal_handle.succeed()
        return result

    # 리셋 barrier ---------------------------------------------------------

    def _on_reset(self, request, response):
        """계약 6절 1-3. 새 goal 거부, 활성 goal cancel, /sim/reset, 재고·큐 초기화."""
        with self._lock:
            self._epoch = max(int(request.epoch), self._epoch + 1)
            self._accept_after = time.monotonic() + RESET_SETTLE_S
            inventory = load_inventory(read_yaml(self._dispenser_path))
            # 활성 Refill cancel 이 FSM 의 /sim/reset 호출보다 앞에 나간다(계약 6절 1-2).
            commands = self._refill.reset(self._epoch, inventory) + self._fsm.reset(self._epoch)
            self._fsm.inventory = inventory
            self._used_requests.clear()
            self._used_orders.clear()
            self._run(commands)
        response.ok = True
        response.message = f'epoch={self._epoch}'
        return response

    # 명령 실행 ------------------------------------------------------------

    def _run(self, commands):
        for command in commands:
            if isinstance(command, trip_fsm.SendGoal):
                self._send_goal(command)
            elif isinstance(command, trip_fsm.Cancel):
                self._cancel(command)
            elif isinstance(command, trip_fsm.Call):
                self._call(command)
            elif isinstance(command, trip_fsm.Emit):
                self._emit(command)
            elif isinstance(command, trip_fsm.OrderState):
                self._publish_order(command)
            elif isinstance(command, trip_fsm.Finish):
                self._finish(command)
            elif isinstance(command, refill_planner.Note):
                log = self.get_logger()
                (log.info if command.level == 'info' else log.warning)(command.text)

    def _emit(self, command):
        msg = Event()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = command.event
        msg.request_id = command.request_id
        msg.order_id = command.order_id
        msg.robot_id = command.robot_id or self._robot_id
        msg.epoch = self._epoch
        self._event_pub.publish(msg)
        if command.event == trip_fsm.EVENT_RESET_DONE:
            # 계약 6절 5: RESET_DONE 뒤 3 s wall 지나야 새 요청을 받는다.
            self._accept_after = time.monotonic() + RESET_SETTLE_S

    def _publish_order(self, command):
        msg = OrderStatus()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.request_id = self._fsm.request_id
        msg.order_id = command.order_id
        msg.state = ORDER_STATE_VALUES[command.state]
        msg.reason = command.reason
        self._status[command.order_id] = msg
        self._status_pub.publish(msg)

    def _finish(self, command):
        result = Deliver.Result()
        result.orders = list(self._status.values())
        result.success = command.success
        self._deliver_result = (result, command.aborted)
        self._deliver_done.set()

    def _send_goal(self, command):
        client = self._action_clients[command.action]
        if not client.server_is_ready():
            self.get_logger().error(f'{command.action} 서버가 없다. 거부로 본다.')
            self._feed(command.action, trip_fsm.REJECTED, {}, self._epoch)
            return
        epoch = self._epoch
        goal = self._build_goal(command)
        future = client.send_goal_async(
            goal, feedback_callback=partial(self._on_feedback, command.action, epoch))
        future.add_done_callback(partial(self._on_goal_response, command.action, epoch))

    def _build_goal(self, command):
        if command.action == trip_fsm.GO_TO_ZONE:
            return GoToZone.Goal(zone_id=command.goal['zone_id'])
        if command.action == trip_fsm.PICK_POUCH:
            return PickPouch.Goal(order_id=command.goal['order_id'],
                                  source=PICK_SOURCES[command.goal['source']],
                                  target_slot=command.goal['target_slot'])
        if command.action == refill_planner.REFILL:
            return Refill.Goal(item_id=command.goal['item_id'], slot=command.goal['slot'])
        return ScanTag.Goal(kind=TAG_KINDS[command.goal['kind']], zone_id=command.goal['zone_id'])

    def _cancel(self, command):
        handle = self._goals.pop(command.action, None)
        if handle is not None:
            handle.cancel_goal_async()

    def _call(self, command):
        epoch = self._epoch
        if command.service == trip_fsm.DISPENSE:
            client, request = self._dispense, Dispense.Request(**command.request)
        else:
            client, request = self._sim_reset, Reset.Request(epoch=command.request['epoch'])
        if not client.service_is_ready():
            self.get_logger().error(f'{command.service} 서비스가 없다.')
            outcome = trip_fsm.REJECTED if command.service == trip_fsm.DISPENSE else 'failed'
            self._feed(command.service, outcome, {'message': 'no_server'}, epoch)
            return
        client.call_async(request).add_done_callback(
            partial(self._on_service, command.service, epoch))

    # 액션·서비스 응답 ------------------------------------------------------

    def _on_goal_response(self, action, epoch, future):
        handle = future.result()
        if not handle.accepted:
            self._feed(action, trip_fsm.REJECTED, {}, epoch)
            return
        with self._lock:
            self._goals[action] = handle
        handle.get_result_async().add_done_callback(partial(self._on_result, action, epoch))
        self._feed(action, trip_fsm.ACCEPTED, {}, epoch)

    def _on_feedback(self, action, epoch, message):
        if action != trip_fsm.GO_TO_ZONE:
            return
        with self._lock:
            if epoch != self._epoch:
                return
            self._run(self._fsm.feedback(action, message.feedback.distance_remaining))

    def _on_result(self, action, epoch, future):
        outcome, detail = self._read_result(action, future.result().result)
        with self._lock:
            self._goals.pop(action, None)
        self._feed(action, outcome, detail, epoch)

    def _read_result(self, action, result):
        if action == trip_fsm.GO_TO_ZONE:
            return (trip_fsm.ARRIVED if result.arrived else trip_fsm.NOT_ARRIVED,
                    {'message': result.message})
        if action == trip_fsm.PICK_POUCH:
            outcome = result.outcome or (trip_fsm.OK if result.success else trip_fsm.TIMED_OUT)
            return outcome, {}
        if action == refill_planner.REFILL:
            return (trip_fsm.OK if result.success else refill_planner.FAILED), {'lot_id': result.lot_id}
        status = trip_fsm.OK if result.status == TagRead.STATUS_OK else trip_fsm.UNREADABLE
        return status, {'tag_id': result.tag_id}

    def _on_service(self, service, epoch, future):
        response = future.result()
        if service == trip_fsm.DISPENSE:
            outcome = trip_fsm.ACCEPTED if response.accepted else trip_fsm.REJECTED
        else:
            outcome = trip_fsm.OK if response.ok else 'failed'
        self._feed(service, outcome, {'message': response.message}, epoch)

    def _feed(self, name, outcome, detail, epoch):
        with self._lock:
            if epoch != self._epoch:
                # 계약 4절: 이전 epoch 의 결과는 버린다.
                self.get_logger().info(f'{name} 결과를 버린다. epoch {epoch} != {self._epoch}')
                return
            if name == refill_planner.REFILL:
                # 보충 결과는 트립 FSM 이 아니라 보충 클라이언트로 간다.
                now = self.get_clock().now().nanoseconds * 1e-9
                self._run(self._refill.result(outcome, now, detail, epoch))
                return
            self._run(self._fsm.result(name, outcome, detail))

    # 조제기 상태 ----------------------------------------------------------

    def _publish_dispenser(self):
        with self._lock:
            inventory = self._fsm.inventory
            if inventory is None:
                return
            msg = DispenserStatus()
            msg.header.stamp = self.get_clock().now().to_msg()
            active = {item_id: inventory.active_slot(item_id) for item_id in inventory.items()}
            msg.slots = [
                DispenserSlot(item_id=slot.item_id, slot=slot.slot, lot_id=slot.lot_id,
                              expiry=slot.expiry, count=slot.count,
                              active=bool(active[slot.item_id])
                              and active[slot.item_id].slot == slot.slot)
                for slot in inventory.slots()]
            msg.paused_item_ids = list(inventory.paused_items())
            msg.queue_length = 0
            belt = self._states.get(trip_fsm.BELT, ({}, 0.0))[0]
            msg.belt_occupied = bool(belt.get('occupied')) if isinstance(belt, dict) else False
        self._dispenser_pub.publish(msg)


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = OrchestratorNode()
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
