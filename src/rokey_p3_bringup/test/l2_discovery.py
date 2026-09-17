"""L2 한 바퀴 테스트가 트립을 시작하기 전에 발견을 확인한다. 안 되면 그 자리에서 그래프를 싣고 실패한다.

9/17 CI 에서 test_stub_loop 가 두 번 "90.0 s 안에 Deliver 결과가 오지 않았다" 로 실패했다. 로그는 노드가 전부 up 인데
order_generator 가 같은 프로세스의 orchestrator /deliver 를 90 s 동안 못 봤다(발견 실패). 트립 시한 실패와 구별되게
발견만 따로, 짧게 기다린다. 발견이 늦을 뿐이면 기다리는 동안 붙고 테스트는 그대로 돈다.

클라이언트의 server_is_ready() 를 직접 본다(그 노드가 실제로 서버를 봤는지). 노드 내부 속성 이름
(order_generator._client, orchestrator._action_clients·_dispense·_sim_reset)에 기대므로 이름이 바뀌면 여기서 실패한다.
"""

import time

from rclpy.action import get_action_names_and_types

DISCOVERY_TIMEOUT_S = 20.0


def client_checks(nodes):
    """(설명, server_is_ready 함수) 목록. 있는 노드만."""
    checks = []
    generator, orchestrator = nodes.get('generator'), nodes.get('orchestrator')
    if generator is not None:
        checks.append(('order_generator → /deliver', generator._client.server_is_ready))
    if orchestrator is not None:
        for name, client in orchestrator._action_clients.items():
            checks.append((f'orchestrator → {name} 액션', client.server_is_ready))
        checks.append(('orchestrator → /pharmacy/dispense', orchestrator._dispense.service_is_ready))
        checks.append(('orchestrator → /sim/reset', orchestrator._sim_reset.service_is_ready))
    return checks


def graph_snapshot(node):
    names = sorted(f'{namespace.rstrip("/")}/{name}' for name, namespace in node.get_node_names_and_namespaces())
    actions = sorted(name for name, _ in get_action_names_and_types(node))
    services = sorted(name for name, _ in node.get_service_names_and_types()
                      if not name.split('/')[-1].startswith(('describe_parameters', 'get_parameter', 'list_parameters',
                                                             'set_parameters', 'get_type_description', '_action')))
    return f'노드 {names}\n액션 {actions}\n서비스 {services}'


def wait_for_discovery(nodes, timeout_s=DISCOVERY_TIMEOUT_S, checks=None):
    """모든 클라이언트가 서버를 볼 때까지 기다린다. 걸린 시간(s)을 돌려준다. 시한을 넘으면 AssertionError."""
    checks = client_checks(nodes) if checks is None else checks
    started = time.monotonic()
    while True:
        missing = [label for label, ready in checks if not ready()]
        if not missing:
            return time.monotonic() - started
        if time.monotonic() - started >= timeout_s:
            node = next(iter(nodes.values()))
            raise AssertionError(f'{timeout_s:g} s 안에 발견되지 않았다(트립 전, DDS 발견 실패): {missing}\n'
                                 f'{graph_snapshot(node)}')
        time.sleep(0.05)
