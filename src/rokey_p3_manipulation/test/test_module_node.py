"""Opt-in module failures must not fall through the node's legacy homing path."""

from types import SimpleNamespace

import test_reset_fence as rf

from rokey_p3_manipulation.module_execution import Feedback

nodes = rf.nodes


def test_module_fault_blocks_goal_home_and_at_home(nodes, monkeypatch):
    node, module = rf.m0609_harness(nodes, monkeypatch, start=(0.,) * 6)
    try:
        node._module_feedback = Feedback()
        node._module_feedback.fault = 'rail drift'
        count = len(node.joints.sent)
        assert node._accept_refill(SimpleNamespace(item_id='drug-ibu', slot=0)) == module.GoalResponse.REJECT
        assert node.at_home() is False
        assert node._go_home(node.joint_positions(), lambda: False) is False
        node.start_homing()
        assert len(node.joints.sent) == count and not node._homing
    finally:
        node.stop_homing()
        node.plant.stop()


def test_module_planning_failure_cannot_request_legacy_recovery(nodes, monkeypatch):
    node, _ = rf.m0609_harness(nodes, monkeypatch, start=(0.,) * 6)
    try:
        node._module_request = True
        node._module_feedback = Feedback()
        count = len(node.joints.sent)
        assert node._go_home(node.joint_positions(), lambda: False) is False
        assert len(node.joints.sent) == count
    finally:
        node.stop_homing()
        node.plant.stop()
