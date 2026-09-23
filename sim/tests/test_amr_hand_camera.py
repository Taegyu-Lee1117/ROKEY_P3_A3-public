"""AMR 합본 손 카메라(9/23)가 계약·팔 params 와 같은 이름인가. Isaac·ROS 없이 돈다.

`add_hand_camera` 자체는 Isaac 이 있어야 돈다(L3 미실행). 여기서는 이름·규약을 코드끼리 맞댄다.
"""
import importlib.util
import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
sys.path.insert(0, str(STANDALONE))
from p3sim import amr_base, ur5_cell  # noqa: E402


def _stage():
    spec = importlib.util.spec_from_file_location("pharmacy_stage_hand_camera", STANDALONE / "pharmacy_stage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class HandCameraNames(unittest.TestCase):
    def test_frames_are_the_contract_optical_frame_and_the_published_wrist_link(self):
        tool, optical = amr_base.hand_camera_frames()
        self.assertEqual(optical, "amr_1/hand_camera_optical")          # 계약 2.1 손 카메라 frame
        # publish_tf 가 ur_arm_*_link 를 amr_1/<이름> 으로 낸다. 팔 tool_frame 이 이 이름이어야 관측 자세가 풀린다.
        self.assertEqual(tool, f"amr_1/{amr_base.TCP_PARENT_LINK}")
        self.assertEqual(amr_base.TCP_LOCAL_OFFSET, (0.0, 0.0, 0.0))     # 손목 = tool0 이라 IK 끝점과 같은 프레임

    def test_mount_follows_the_pedestal_camera_convention(self):
        """받침대(`ur5_cell`, tool0)와 같은 규약: 시선 = 공구 +Z(x 로 180°), optical 은 다시 x 로 180°."""
        self.assertEqual(ur5_cell.S.END_TO_TOOL["tool0"], (1.0, 0.0, 0.0, 0.0))
        self.assertEqual(amr_base.HAND_CAMERA_QUAT, (0.0, 1.0, 0.0, 0.0))
        self.assertEqual(amr_base.HAND_CAMERA_OPTICAL_QUAT, (0.0, 1.0, 0.0, 0.0))


class HandCameraStageWiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = _stage()
        cls.source = (STANDALONE / "pharmacy_stage.py").read_text(encoding="utf-8")

    def test_needs_the_combined_asset(self):
        args = self.stage.parse_args(["--amr-hand-camera"])
        self.assertIn("--amr-hand-camera needs --amr --amr-combined", " ".join(self.stage.validate(args)))

    def test_off_by_default(self):
        self.assertFalse(self.stage.parse_args([]).amr_hand_camera)

    def test_the_optical_frame_moves_with_the_wrist_tf(self):
        self.assertIn("extra_dynamic=(amr_camera_optical,) if amr_camera_optical else ()", self.source)


if __name__ == "__main__":
    unittest.main()
