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
    'observation_guard': 'false',
    'use_isaac_adapter': 'false',
    'pick_notice': 'true',
    'belt_observation': 'false',
    'gripper_command_seq': 'false',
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


@pytest.mark.parametrize('overrides,warns', [
    ({}, False),
    ({'use_isaac_adapter': 'true'}, True),
    ({'use_isaac_adapter': 'true', 'publish_clock': 'false'}, True),
    ({'use_isaac_adapter': 'true', 'publish_clock': 'false', 'emulate_m0609': 'false'}, False),
    ({'publish_clock': 'true', 'emulate_m0609': 'true'}, False),
])
def test_stub_loop_warns_when_the_isaac_adapter_runs_with_stub_clock_or_m0609(overrides, warns):
    """/clock·/m0609/* 작성자가 둘이 될 수 있는 조합에만 경고한다. 자동으로 끄지는 않는다."""
    pytest.importorskip('launch_ros')
    launch = pytest.importorskip('launch')
    description = load('stub_loop.launch.py')
    context = launch.LaunchContext()
    context.launch_configurations.update({**STUB_LOOP_ARGUMENTS, **overrides})
    logs = [e for e in description.entities if isinstance(e, launch.actions.LogInfo)]
    assert len(logs) == 1
    assert logs[0].condition.evaluate(context) is warns
