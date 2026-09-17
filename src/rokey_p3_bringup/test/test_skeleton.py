import importlib.util
import pathlib

import pytest

LAUNCH = pathlib.Path(__file__).resolve().parents[1] / 'launch'


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace('.', '_'), LAUNCH / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.generate_launch_description()


def test_skeleton_launch_lists_four_nodes():
    launch_ros = pytest.importorskip('launch_ros')
    description = load('skeleton.launch.py')
    nodes = [e for e in description.entities if isinstance(e, launch_ros.actions.Node)]
    assert len(nodes) == 4


def test_stub_loop_launch_has_the_four_contract_arguments():
    pytest.importorskip('launch_ros')
    launch = pytest.importorskip('launch')
    description = load('stub_loop.launch.py')
    declared = [e.name for e in description.entities
                if isinstance(e, launch.actions.DeclareLaunchArgument)]
    for name in ('use_stub_arm', 'use_stub_fleet', 'use_stub_sim', 'use_stub_detector'):
        assert name in declared
    assert 'publish_clock' in declared
    assert 'run_host' in declared
    assert 'emulate_m0609' in declared
    for name in ('pharmacy_only', 'dispenser_file', 'order_pool_file'):
        assert name in declared


def test_stub_loop_launch_runs_the_three_orchestration_nodes_and_four_stubs():
    launch_ros = pytest.importorskip('launch_ros')
    description = load('stub_loop.launch.py')
    nodes = [e for e in description.entities if isinstance(e, launch_ros.actions.Node)]
    assert len(nodes) == 7
