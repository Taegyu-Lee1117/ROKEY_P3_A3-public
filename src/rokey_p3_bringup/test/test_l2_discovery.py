"""L2 발견 확인 도우미(l2_discovery)가 서버가 없을 때 시한 안에 원인을 싣고 실패하는지.

colcon test 는 패키지 테스트를 동시에 돌려 같은 DDS 도메인에 다른 패키지의 /deliver 서버가 있을 수 있다.
그래서 이 테스트는 아무도 만들지 않는 이름의 액션으로 본다.
"""

import threading
import uuid

import pytest
import rclpy
from rclpy.action import ActionClient
from rclpy.executors import MultiThreadedExecutor

from l2_discovery import client_checks, wait_for_discovery
from rokey_p3_interfaces.action import Deliver


def test_missing_server_fails_fast_with_the_graph():
    rclpy.init()
    executor = MultiThreadedExecutor(num_threads=4)
    node = rclpy.create_node('l2_discovery_probe')
    name = f'/l2_discovery_missing_{uuid.uuid4().hex[:8]}'
    client = ActionClient(node, Deliver, name)
    executor.add_node(node)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    try:
        with pytest.raises(AssertionError) as failure:
            wait_for_discovery({'probe': node}, timeout_s=1.0, checks=[(f'probe → {name}', client.server_is_ready)])
    finally:
        executor.shutdown()
        thread.join(timeout=5.0)
        node.destroy_node()
        rclpy.try_shutdown()
    message = str(failure.value)
    assert '1 s 안에 발견되지 않았다' in message and name in message
    assert '노드 [' in message and '/l2_discovery_probe' in message


def test_ready_clients_return_immediately():
    assert wait_for_discovery({}, timeout_s=1.0, checks=[('항상 준비', lambda: True)]) < 0.5


def test_client_checks_cover_generator_and_orchestrator_clients():
    """노드 내부 속성 이름이 바뀌면 여기서 먼저 깨진다(ROS 그래프 없이 이름만 본다)."""
    class Stub:
        def __init__(self, **attrs):
            self.__dict__.update(attrs)

    ready = Stub(server_is_ready=lambda: True, service_is_ready=lambda: True)
    nodes = {'generator': Stub(_client=ready),
             'orchestrator': Stub(_action_clients={'go_to_zone': ready, 'pick_pouch': ready}, _dispense=ready,
                                  _sim_reset=ready)}
    labels = [label for label, _ in client_checks(nodes)]
    assert labels == ['order_generator → /deliver', 'orchestrator → go_to_zone 액션', 'orchestrator → pick_pouch 액션',
                      'orchestrator → /pharmacy/dispense', 'orchestrator → /sim/reset']
