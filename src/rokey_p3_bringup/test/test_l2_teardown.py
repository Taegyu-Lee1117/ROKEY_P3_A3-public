"""L2 내림 도우미(l2_teardown)가 액션 서버·클라이언트를 없애고, 남은 것을 잡는지.

destroy_node 만 하면 액션 서버가 남는 것(9/18 #168 CI 원인)을 먼저 보이고, 그 테스트가 스스로 치운다.
"""

import threading
import uuid

import pytest
import rclpy
from rclpy.action import ActionClient, ActionServer
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node

from l2_teardown import assert_no_leftovers, leftover_action_entities, teardown_nodes
from rokey_p3_interfaces.action import Deliver


class ActionNode(Node):
    def __init__(self, name):
        super().__init__('l2_teardown_probe')
        self.server = ActionServer(self, Deliver, name, execute_callback=lambda goal: Deliver.Result())
        self.client = ActionClient(self, Deliver, name)


def start():
    assert_no_leftovers()
    rclpy.init()
    executor = MultiThreadedExecutor(num_threads=4)
    node = ActionNode(f'/l2_teardown_{uuid.uuid4().hex[:8]}')
    executor.add_node(node)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    return executor, thread, node


def test_destroy_node_alone_leaves_the_action_entities_and_the_check_names_them():
    executor, thread, node = start()
    server, client = node.server, node.client
    executor.shutdown()
    thread.join(timeout=5.0)
    node.destroy_node()                                       # 전의 fixture 와 같은 내림
    rclpy.try_shutdown()
    try:
        leftovers = leftover_action_entities()
        with pytest.raises(AssertionError) as failure:
            assert_no_leftovers()
    finally:
        server.destroy()                                      # 뒤 테스트를 위해 스스로 치운다
        client.destroy()
    assert leftovers == ['ActionNode: ActionClient /' + client._action_name.lstrip('/'),
                         'ActionNode: ActionServer Deliver'], leftovers
    assert '앞 테스트가 내리지 않은 액션 서버·클라이언트' in str(failure.value)
    assert leftover_action_entities() == []


def test_teardown_leaves_nothing():
    executor, thread, node = start()
    teardown_nodes(executor, thread, [node])
    assert leftover_action_entities() == []
    assert_no_leftovers()
