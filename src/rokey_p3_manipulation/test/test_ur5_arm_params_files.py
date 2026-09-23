"""저장소로 옮긴 UR5 팔 현장값 파일(lap14–16, 카메라 판). ROS 없이 돈다.

두 파일은 카메라 판이 pouch_source·tool_frame 만 다르다. 나머지가 갈리면 "카메라 때문에 바뀐 것"과
"현장값이 바뀐 것"이 섞인다.
"""

from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[1] / 'config'


def _params(name):
    return yaml.safe_load((CONFIG / name).read_text(encoding='utf-8'))['/**']['ros__parameters']


def test_camera_file_differs_only_in_source_and_tool_frame():
    base = _params('ur5_arm.amr-combined.yaml')
    camera = _params('ur5_arm.amr-combined.camera.yaml')
    changed = {key for key in base.keys() | camera.keys() if base.get(key) != camera.get(key)}
    assert changed == {'pouch_source', 'tool_frame'}
    assert camera['pouch_source'] == 'camera'
    assert camera['tool_frame'] == 'amr_1/ur_arm_wrist_3_link'


def test_files_carry_what_demo_v2_checks_for_the_combined_amr():
    for name in ('ur5_arm.amr-combined.yaml', 'ur5_arm.amr-combined.camera.yaml'):
        params = _params(name)
        assert all(joint.startswith('ur_arm_') for joint in params['joint_names'])
        assert len(params['joint_names']) == len(params['home_joint_positions']) == 6
        assert params['arm_base_frame_convention'] == 'base'
