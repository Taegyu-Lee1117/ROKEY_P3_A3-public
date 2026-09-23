"""L1. `refill_overlap` 줄 자체를 잠근다. 이 줄이 카드의 산출물이라 문구가 계약이다.

보충은 트립 FSM 밖에서 트립과 병렬로 돈다. "보충이 배송과 겹쳤나" 를 보려면 전에는 REFILL 줄과
DEPARTED→ARRIVED 줄의 시각을 사람이 맞춰 봐야 했다. 그래서 이 한 줄을 만들었다.

여기서 잠그는 것:
- 겹침 판정을 **로그가 직접 말한다**(`overlap=yes|no`). 읽는 사람이 상태 이름을 해석하지 않는다.
- 조제실에 서 있는 상태(`DOCKED_LOAD` 등)는 겹침이 아니다. `IDLE` 이 아닌 것과 같지 않다.
- `send` 는 실제로 나간 goal 하나에 한 줄이다(서버를 기다린 횟수만큼 찍히지 않는다).
- `done` 이 어느 품목의 결과인지 말한다.
"""
import threading
import types

import pytest
import test_server_wait as sw

from rokey_p3_orchestrator import refill_planner
from rokey_p3_orchestrator import trip_fsm as fsm

orch = sw.orch          # rclpy 가 없는 곳에서도 돌게 같은 대역 fixture 를 쓴다

ITEM = 'drug-amox'


class _Lines:
    """찍힌 줄을 그대로 모은다. `get_logger()` 자리에 그대로 놓는다."""

    def __init__(self):
        self.said = []
        self.warned = []

    def __call__(self):
        return self

    def info(self, text):
        self.said.append(text)

    def debug(self, text):
        self.said.append(text)

    def warn(self, text):
        self.warned.append(text)

    warning = warn

    def error(self, text):
        self.warned.append(text)


class _Client:
    def __init__(self, ready=True):
        self.ready = ready
        self.sent = []

    def server_is_ready(self):
        return self.ready

    def send_goal_async(self, goal, feedback_callback=None):
        self.sent.append(goal)
        return types.SimpleNamespace(add_done_callback=lambda _cb: None)


class _Fsm:
    def __init__(self, state=fsm.IDLE, stops_left=0):
        self.state = state
        self._left = stops_left

    def stops_left(self):
        return self._left


@pytest.fixture
def node(orch):
    borrowed = ('_send_goal', '_build_goal', '_log_refill_overlap', '_on_feedback', '_on_goal_response')
    harness = type('Harness', (), {n: getattr(orch.OrchestratorNode, n) for n in borrowed})()
    harness._lock = threading.RLock()
    harness._goals = {}
    harness._action_clients = {refill_planner.REFILL: _Client()}
    harness._fsm = _Fsm()
    harness.lines = _Lines()
    harness.get_logger = harness.lines
    harness._waiting = []
    harness._hold = lambda action, command: harness._waiting.append(command)
    return harness


def send(node, slot=1):
    command = refill_planner.SendGoal(refill_planner.REFILL, {'item_id': ITEM, 'slot': slot},
                                      token=fsm.Token(epoch=1, owner='refill', seq=1))
    node._send_goal(command)
    return command


def test_the_line_says_whether_it_overlapped(node):
    node._fsm = _Fsm(fsm.TRANSIT, stops_left=2)
    send(node)
    assert node.lines.said == [
        f'refill_overlap send item={ITEM} overlap=yes trip=TRANSIT stops_left=2 slot=1']


def test_standing_in_the_pharmacy_is_not_an_overlap(node):
    """트립이 있어도 AMR 이 조제실에 있으면 보충이 배송을 늦추지 않는다 — `IDLE` 이 아닌 것과 다르다."""
    for state in (fsm.DOCKED_LOAD, fsm.WAIT_BELT, fsm.PICKING_BELT, fsm.RETURNING, fsm.RESETTING, fsm.IDLE):
        node.lines.said.clear()
        node._fsm = _Fsm(state)
        send(node)
        assert node.lines.said[0].split(' overlap=')[1].split()[0] == 'no', state


def test_every_delivery_state_counts_as_an_overlap(node):
    for state in fsm.DELIVERY_STATES:
        node.lines.said.clear()
        node._fsm = _Fsm(state)
        send(node)
        assert node.lines.said[0].split(' overlap=')[1].split()[0] == 'yes', state


def test_waiting_for_the_server_does_not_write_a_send_line(node):
    """`_hold` 로 돌아간 횟수만큼 찍히면 한 번 보충한 것이 여러 번으로 읽힌다."""
    node._action_clients[refill_planner.REFILL].ready = False
    send(node)
    send(node)
    assert node.lines.said == []
    assert len(node._waiting) == 2
    node._action_clients[refill_planner.REFILL].ready = True
    send(node)
    assert len(node.lines.said) == 1


def test_done_names_the_item_it_finished(node):
    send(node)
    node.lines.said.clear()
    node._fsm = _Fsm(fsm.DELIVERING, stops_left=1)
    node._log_refill_overlap('done', node._refill_item, detail='outcome=ok')
    assert node.lines.said == [
        f'refill_overlap done item={ITEM} overlap=yes trip=DELIVERING stops_left=1 outcome=ok']


def test_a_broken_diagnostic_never_blocks_the_goal(node):
    """관측이 동작을 바꾸면 그것은 관측이 아니다. #604 CI 가 그 자리였다."""
    class Broken:
        state = fsm.TRANSIT

        def stops_left(self):
            raise RuntimeError('boom')

    node._fsm = Broken()
    send(node)
    assert len(node._action_clients[refill_planner.REFILL].sent) == 1   # goal 은 나갔다
    assert node.lines.said == []
    assert len(node.lines.warned) == 1 and 'boom' in node.lines.warned[0]
