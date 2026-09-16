import importlib.util
import pathlib

import pytest


def test_skeleton_launch_lists_four_nodes():
    launch_ros = pytest.importorskip('launch_ros')
    path = pathlib.Path(__file__).resolve().parents[1] / 'launch' / 'skeleton.launch.py'
    spec = importlib.util.spec_from_file_location('skeleton_launch', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    description = module.generate_launch_description()
    nodes = [e for e in description.entities if isinstance(e, launch_ros.actions.Node)]
    assert len(nodes) == 4
