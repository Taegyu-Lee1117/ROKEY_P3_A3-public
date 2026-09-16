"""run 기록기. /events, /orders/status, /evaluator/cabinet 을 run 별 JSONL 로. 계약 1절·8절.

SUCCESS 는 /evaluator/cabinet 관측으로만 쓴다. 오케스트레이터의 DELIVERED 는 주장이라
관측이 없으면 ABORT(eval_not_observed)로 닫는다. 판정 규칙은 run_log.py 에 있다.

원본 로그는 저장소 밖에 쓴다(AGENTS.md). 기본 위치는 $ROS_HOME/rokey_p3/runs 다.
evidence/runs/ 의 증거 기록은 사람이 이 파일들을 보고 따로 만든다.
"""

import datetime
import os
import re
import socket

import rclpy
from rclpy.node import Node

from rokey_p3_interfaces.msg import Event, OrderStatus
from rokey_p3_orchestrator import run_log
from rokey_p3_orchestrator.ros_qos import latched_qos

# 인터페이스 v1.1 이 들어오면 아래 두 줄을 주석 안의 import 한 줄로 바꾼다(계약 10절).
#     from rokey_p3_interfaces.msg import CabinetObservation
CabinetObservation = None

EVENTS_TOPIC = '/events'
ORDER_STATUS_TOPIC = '/orders/status'
CABINET_TOPIC = '/evaluator/cabinet'

_HOST_BAD = re.compile(r'[^a-z0-9-]+')


def default_log_dir():
    """원본 로그 위치. 저장소 안에 쓰지 않는다."""
    ros_home = os.environ.get('ROS_HOME') or os.path.join(os.path.expanduser('~'), '.ros')
    return os.path.join(ros_home, 'rokey_p3', 'runs')


def sanitize_host(name):
    """naming.md 의 host 부분으로 쓸 수 있게 다듬는다."""
    cleaned = _HOST_BAD.sub('-', (name or '').lower()).strip('-')[:32]
    return cleaned or 'unknown'


def stamp_seconds(stamp):
    """header.stamp 를 초 단위 실수로. 지표는 이 값의 차이다(계약 4절)."""
    return stamp.sec + stamp.nanosec * 1e-9


class EventLoggerNode(Node):
    """event_logger 노드. run 하나가 디렉토리 하나다."""

    def __init__(self):
        super().__init__('event_logger')
        self.declare_parameter('log_dir', '')
        self.declare_parameter('run_host', '')

        self._root = self.get_parameter('log_dir').value or default_log_dir()
        self._host = sanitize_host(self.get_parameter('run_host').value or socket.gethostname())
        self._files = {}
        self._ledger = None
        self._run_id = None
        self._run_dir = None
        self._epoch = 0
        self._counts = {}
        self._open_run(epoch=1)

        self.create_subscription(Event, EVENTS_TOPIC, self._on_event, latched_qos(500))
        self.create_subscription(OrderStatus, ORDER_STATUS_TOPIC, self._on_order_status, latched_qos(50))
        if CabinetObservation is not None:
            self.create_subscription(CabinetObservation, CABINET_TOPIC, self._on_cabinet, latched_qos(50))
        else:
            self.get_logger().warning(
                f'{CABINET_TOPIC} 구독은 꺼져 있다. CabinetObservation 은 인터페이스 v1.1 에서 온다. '
                'run 기록의 SUCCESS 는 그때부터 쓰인다(계약 8절).')

    # run 경계 -----------------------------------------------------------

    def _open_run(self, epoch):
        started = datetime.datetime.now(datetime.timezone.utc)
        self._run_id = run_log.run_id(started, self._host, os.urandom(4).hex())
        self._run_dir = os.path.join(self._root, self._run_id)
        os.makedirs(self._run_dir, exist_ok=True)
        # run 하나가 끝날 때까지 콜백마다 append 하므로 with 로 감쌀 수 없다. _close_run 이 닫는다.
        self._files = {name: open(os.path.join(self._run_dir, f'{name}.jsonl'), 'w', encoding='utf-8')  # noqa: SIM115
                       for name in ('events', 'order_status', 'cabinet')}
        self._ledger = run_log.OrderLedger()
        self._counts = {'events': 0, 'order_status': 0, 'cabinet': 0, 'stale': 0}
        self._epoch = epoch
        self._started = started
        self.get_logger().info(f'run {self._run_id} 시작. epoch={epoch} 위치 {self._run_dir}')

    def close(self):
        """열려 있는 run 을 닫는다. 종료 경로에서 부른다."""
        self._close_run()

    def _close_run(self):
        if self._run_dir is None:
            return
        orders = self._ledger.records()
        with open(os.path.join(self._run_dir, 'orders.jsonl'), 'w', encoding='utf-8') as handle:
            for record in orders:
                handle.write(run_log.jsonl(record))
        meta = {
            'run_id': self._run_id,
            'host': self._host,
            'epoch': self._epoch,
            'started_utc': self._started.strftime('%Y-%m-%dT%H:%M:%SZ'),
            'ended_utc': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'counts': dict(self._counts),
            'orders': len(orders),
            'cabinet_subscribed': CabinetObservation is not None,
        }
        with open(os.path.join(self._run_dir, 'meta.json'), 'w', encoding='utf-8') as handle:
            handle.write(run_log.jsonl(meta))
        for handle in self._files.values():
            handle.close()
        self._files = {}
        self.get_logger().info(f'run {self._run_id} 끝. 주문 {len(orders)}건 {self._counts}')

    def _rotate(self, epoch):
        """리셋으로 epoch 가 오르면 새 run 이다(계약 6절)."""
        self.get_logger().info(f'epoch {self._epoch} -> {epoch}. 새 run 을 연다.')
        self._close_run()
        self._open_run(epoch)

    def _write(self, name, record):
        handle = self._files.get(name)
        if handle is None:
            return
        handle.write(run_log.jsonl(record))
        handle.flush()
        self._counts[name] += 1

    # 구독 ---------------------------------------------------------------

    def _on_event(self, msg):
        if msg.epoch > self._epoch:
            self._rotate(msg.epoch)
        stale = msg.epoch < self._epoch
        if stale:
            self._counts['stale'] += 1
        self._write('events', {
            'stamp': stamp_seconds(msg.header.stamp),
            'epoch': msg.epoch,
            'name': msg.name,
            'request_id': msg.request_id,
            'order_id': msg.order_id,
            'robot_id': msg.robot_id,
            'detail': msg.detail,
            'stale': stale,
        })

    def _on_order_status(self, msg):
        state = run_log.state_name(msg.state)
        self._write('order_status', {
            'stamp': stamp_seconds(msg.header.stamp),
            'request_id': msg.request_id,
            'order_id': msg.order_id,
            'state': state,
            'reason': msg.reason,
        })
        self._ledger.note_status(msg.order_id, state, msg.reason, msg.request_id)

    def _on_cabinet(self, msg):
        """평가 전용 경로. run 기록의 SUCCESS 는 여기서만 나온다(계약 2.1절·8절)."""
        self._write('cabinet', {
            'stamp': stamp_seconds(msg.header.stamp),
            'cabinet_id': msg.cabinet_id,
            'order_id': msg.order_id,
            'present': msg.present,
        })
        self._ledger.note_observation(msg.order_id, msg.cabinet_id, msg.present)


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = EventLoggerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.close()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
