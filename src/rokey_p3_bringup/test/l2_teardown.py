"""L2 fixture 가 노드를 내리는 순서와, 앞 테스트가 남긴 액션 엔티티 확인.

rclpy 의 destroy_node 는 액션 서버·클라이언트(waitable)를 없애지 않는다. 그 파이썬 객체가 살아 있는 동안
노드와 participant 가 살아서 그래프에 남고 서버도 계속 보인다(순환 참조라 gc 가 돌 때까지).
9/18 #168 CI 에서 test_stub_arm_m0609 가 앞 테스트들이 남긴 /m0609/refill 서버 9개와 겹쳐 실패했다
(status pub 10, /dev/shm 세그먼트가 L2 테스트마다 8 씩 늘어 80).

- teardown_nodes: executor 멈춤 → 스레드 join → 노드마다 액션 서버·클라이언트 destroy → destroy_node
  → try_shutdown → gc.
- assert_no_leftovers: fixture 가 rclpy.init 전에 부른다. 이 프로세스에 아직 살아 있는(handle 이 안 없어진) 액션 서버·
  클라이언트가 있으면 목록을 싣고 바로 실패한다. 그래프가 아니라 이 프로세스의 객체를 보므로 같은 도메인의 다른 프로세스
  (colcon 이 동시에 돌리는 다른 패키지 테스트, 띄워 둔 launch)와 헷갈리지 않는다.
"""

import gc

import rclpy
from rclpy.action import ActionClient, ActionServer
from rclpy.exceptions import InvalidHandle


def teardown_nodes(executor, thread, nodes):
    """nodes 는 executor 에 붙은 노드 전부(순서대로 내린다).

    이름을 teardown 으로 하면 import 한 테스트 파일마다 pytest 가 모듈 teardown 으로 불러 버린다.
    """
    executor.shutdown()
    if thread is not None:
        thread.join(timeout=5.0)
    for node in nodes:
        for waitable in list(node.waitables):          # destroy 가 node.waitables 에서 자기를 뺀다
            if isinstance(waitable, (ActionServer, ActionClient)):
                waitable.destroy()
        node.destroy_node()
    rclpy.try_shutdown()
    gc.collect()


def _alive(entity):
    handle = entity._handle if isinstance(entity, ActionServer) else entity._client_handle
    try:
        with handle:
            return True
    except InvalidHandle:
        return False


def leftover_action_entities():
    """이 프로세스에서 handle 이 아직 살아 있는 액션 서버·클라이언트: ['노드 클래스: 종류 이름', ...]."""
    gc.collect()
    found = []
    for obj in gc.get_objects():
        if isinstance(obj, (ActionServer, ActionClient)) and _alive(obj):
            name = getattr(obj, '_action_name', None) or getattr(obj._action_type, '__name__', '?')
            found.append(f'{type(obj._node).__name__}: {type(obj).__name__} {name}')
    return sorted(found)


def assert_no_leftovers():
    leftovers = leftover_action_entities()
    assert not leftovers, ('앞 테스트가 내리지 않은 액션 서버·클라이언트가 이 프로세스에 남아 있다. '
                           '그 노드·participant 가 그래프에 남아 같은 이름의 서버가 겹친다. '
                           f'그 fixture 가 l2_teardown.teardown_nodes 를 쓰는지 본다: {leftovers}')
