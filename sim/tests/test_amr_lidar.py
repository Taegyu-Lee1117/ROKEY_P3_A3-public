"""AMR 합본 라이다(Nav2 트랙, 9/23)가 Nav2 설정과 같은 이름·자리인가. Isaac·ROS 없이 돈다.

`add_lidar` 자체는 Isaac 이 있어야 돈다(L3 미실행). 여기서는 **말로 맞춘 값**을 코드끼리 맞댄다(#435):
토픽·프레임 이름은 nav2_params.yaml 이 읽는 것과 같아야 하고, 라이다는 몸체 밖·지도 높이 띠 안에 있어야 한다.
"""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
REPO = STANDALONE.parents[1]
sys.path.insert(0, str(STANDALONE))
from p3sim import amr_base  # noqa: E402

NAV2 = (REPO / "src" / "rokey_p3_navigation" / "config" / "nav2_params.yaml").read_text(encoding="utf-8")
MAP_YAML = (REPO / "src" / "rokey_p3_navigation" / "config" / "maps" / "hospital.yaml").read_text(encoding="utf-8")


def _stage():
    spec = importlib.util.spec_from_file_location("pharmacy_stage_lidar", STANDALONE / "pharmacy_stage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LidarMatchesNav2(unittest.TestCase):
    def test_topic_is_what_amcl_and_the_costmaps_read(self):
        self.assertIn(f"scan_topic: {amr_base.LIDAR_TOPIC}", NAV2)
        topics = re.findall(r"^\s+topic:\s*(\S+)", NAV2, re.M)
        self.assertTrue(topics)
        self.assertEqual({amr_base.LIDAR_TOPIC}, set(topics), "costmap 관측 토픽이 라이다 토픽과 다르다")

    def test_frame_sits_under_the_namespace_like_base_link(self):
        self.assertIn('base_frame_id: "amr_1/base_link"', NAV2)
        self.assertEqual("lidar_link", amr_base.LIDAR_FRAME)

    def test_mount_is_outside_the_body_and_below_its_top(self):
        x, y, z = amr_base.LIDAR_MOUNT_LOCAL
        self.assertGreater(x, 0.9325 / 2, "라이다가 몸체 안에 묻힌다(#408 bbox 0.93251)")
        self.assertLess(z, amr_base.ASSET_BASE_TOP_Z, "윗면 위면 트레이·받침에 가린다")
        self.assertEqual(0.0, y)

    def test_scan_height_is_inside_the_map_band(self):
        band = re.search(r"z_band: \[([\d.]+), ([\d.]+)\]", MAP_YAML)
        self.assertIsNotNone(band)
        scan_z = amr_base.LIDAR_MOUNT_LOCAL[2] + amr_base.asset_lift()
        self.assertTrue(float(band.group(1)) < scan_z < float(band.group(2)), scan_z)

    def test_config_is_the_2d_one(self):
        # LaserScan 은 2D 설정에서만 나온다(Isaac 5.1 tutorial_ros2_rtx_lidar).
        self.assertTrue(amr_base.LIDAR_CONFIG.endswith("_2D"))


class LidarStageWiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = _stage()
        cls.source = (STANDALONE / "pharmacy_stage.py").read_text(encoding="utf-8")

    def test_needs_the_combined_asset(self):
        args = self.stage.parse_args(["--amr-lidar"])
        self.assertIn("--amr-lidar needs --amr --amr-combined", " ".join(self.stage.validate(args)))

    def test_off_by_default(self):
        self.assertFalse(self.stage.parse_args([]).amr_lidar)

    def test_the_lidar_frame_goes_out_with_the_robot_tf(self):
        self.assertIn("extra_static=(amr_lidar_path,) if amr_lidar_path else ()", self.source)


if __name__ == "__main__":
    unittest.main()
