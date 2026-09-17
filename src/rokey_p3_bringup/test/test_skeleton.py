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


# stub_loop.launch.py 의 인자 전부와 기본값. 인자를 더하거나 기본값을 바꾸면 여기와 README 인자 표를 같이 고친다.
STUB_LOOP_ARGUMENTS = {
    'use_stub_arm': 'true',
    'use_stub_fleet': 'true',
    'use_stub_sim': 'true',
    'use_stub_detector': 'true',
    'use_stub_m0609': 'true',
    'max_requests': '1',
    'log_dir': '',
    'publish_clock': 'true',
    'run_host': '',
    'emulate_m0609': 'true',
    'pharmacy_only': 'false',
    'dispenser_file': '',
    'order_pool_file': '',
    'use_isaac_adapter': 'false',
}


def test_stub_loop_launch_declares_every_argument_with_its_default():
    pytest.importorskip('launch_ros')
    launch = pytest.importorskip('launch')
    description = load('stub_loop.launch.py')
    context = launch.LaunchContext()
    declared = {e.name: launch.utilities.perform_substitutions(context, e.default_value)
                for e in description.entities
                if isinstance(e, launch.actions.DeclareLaunchArgument)}
    assert declared == STUB_LOOP_ARGUMENTS


def test_stub_loop_launch_runs_the_three_orchestration_nodes_four_stubs_and_the_isaac_adapter():
    launch_ros = pytest.importorskip('launch_ros')
    description = load('stub_loop.launch.py')
    nodes = [e for e in description.entities if isinstance(e, launch_ros.actions.Node)]
    # 오케스트레이션 셋, 스텁 넷, use_isaac_adapter 로 켜는 isaac_adapter 하나
    assert len(nodes) == 8
