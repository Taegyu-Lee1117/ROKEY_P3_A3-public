"""약통 QR 면·M0609 손 카메라(카드 Q1)의 순수 부분. Isaac 없이 돈다. Isaac 쪽은 L3 미실행이다."""
import importlib.util
import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
REPO = STANDALONE.parents[1]
sys.path.insert(0, str(STANDALONE))
from p3sim import amr_base, canister_qr, layout_v2  # noqa: E402

CATALOG = (REPO / "src" / "rokey_p3_orchestrator" / "config" / "pharmacy_catalog.yaml").read_text(encoding="utf-8")


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def _stage():
    spec = importlib.util.spec_from_file_location("pharmacy_stage_canister_qr", STANDALONE / "pharmacy_stage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Faces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _boxes, cls.cells = layout_v2.shelves(layout_v2.default_v2())

    def test_every_stage_cell_gets_its_catalog_id(self):
        containers = canister_qr.shelf_containers(CATALOG)
        self.assertTrue(set(self.cells) <= set(containers))          # 병원 워크셀 칸도 함께 있다
        self.assertEqual(containers["shelf_72/r0c0"], "cn-0211")     # 병원 만료 칸(칸 이름에 숫자)
        self.assertEqual(containers["floor_right/r0c1"], "cn-0106")      # 만료 칸

    def test_faces_sit_on_the_surface_facing_out_and_not_mirrored(self):
        for cell_id, cell in self.cells.items():
            for face, normal_axis in (("front", 1), ("top", 2)):
                points, normal = canister_qr.face_points(cell, face)
                winding = _cross(_sub(points[1], points[0]), _sub(points[2], points[0]))
                # 감긴 방향 = 법선(밖) → 밖에서 보면 st 의 u 가 오른쪽, v 가 위다(거울상 아님).
                self.assertGreater(sum(w * n for w, n in zip(winding, normal, strict=True)), 0.0, cell_id)
                self.assertEqual(_sub(points[1], points[0])[0] > 0, True)         # u = +x (밖에서 본 오른쪽)
                coordinate = {p[normal_axis] for p in points}
                self.assertEqual(len(coordinate), 1)                              # 평면
                surface = coordinate.pop()
                if face == "front":
                    self.assertLess(surface, 0.0)
                else:
                    self.assertAlmostEqual(surface, cell["height"] / 2.0 + canister_qr.FACE_LIFT)

    def test_face_is_narrower_than_the_canister(self):
        for cell in self.cells.values():
            points, _ = canister_qr.face_points(cell, "front")
            self.assertLess(points[1][0] - points[0][0], canister_qr.face_width(cell))


class Camera(unittest.TestCase):
    def test_mount_follows_link_6_and_looks_along_its_z(self):
        position, quat = canister_qr.camera_world_pose((0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0))
        for got, want in zip(position, canister_qr.M0609_CAMERA_T, strict=True):
            self.assertAlmostEqual(got, want)
        look = canister_qr._quat_rotate(quat, (0.0, 0.0, -1.0))     # USD 카메라 시선 = -Z
        for got, want in zip(look, (0.0, 0.0, 1.0), strict=True):
            self.assertAlmostEqual(got, want)

    def test_mount_moves_with_the_link(self):
        yaw90 = (0.7071068, 0.0, 0.0, 0.7071068)
        position, _ = canister_qr.camera_world_pose((1.0, 2.0, 3.0), yaw90)
        for got, want in zip(position, (1.0 - 0.0483, 2.0, 3.0185), strict=True):
            self.assertAlmostEqual(got, want, places=5)

    def test_intrinsics_match_the_d455_colour_camera(self):
        self.assertEqual(canister_qr.M0609_CAMERA_FOCAL_MM, amr_base.GRIPPER_CAMERA_FOCAL_MM)
        self.assertEqual(canister_qr.M0609_CAMERA_H_APERTURE_MM, amr_base.GRIPPER_CAMERA_H_APERTURE_MM)


class QrPixels(unittest.TestCase):
    """잡기 직전 카메라 → 약통 앞면 거리 ≈ link_6→TCP 0.19671 − 카메라 앞섬 0.0185 − 앞 반폭. 계산이고 L3 미확인."""

    def distance(self, cell):
        depth = cell["size"]["diameter"] / 2.0 if cell["type"] == "cylinder" else cell["size"]["y"] / 2.0
        return 0.19671 - canister_qr.M0609_CAMERA_T[2] - depth

    def test_960_wide_reaches_100_px_on_both_kinds(self):
        _boxes, cells = layout_v2.shelves(layout_v2.default_v2())
        for kind in ("cylinder", "module"):
            cell = next(c for c in cells.values() if c["type"] == kind)
            side = canister_qr.FACE_FRACTION * canister_qr.face_width(cell)
            pixels = amr_base.qr_code_pixels(side, self.distance(cell), 960)
            self.assertGreaterEqual(pixels, 100.0, kind)
            self.assertLess(amr_base.qr_code_pixels(side, self.distance(cell), 640), 100.0, kind)


class StageFlags(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = _stage()

    def test_off_by_default(self):
        args = self.stage.parse_args([])
        self.assertIsNone(args.canister_qr_dir)
        self.assertFalse(args.m0609_hand_camera)
        self.assertEqual(args.m0609_camera_resolution, [960, 600])

    def test_qr_dir_needs_the_catalog(self):
        args = self.stage.parse_args(["--canister-qr-dir", "/tmp/qr"])
        self.assertIn("--canister-qr-dir needs --catalog", " ".join(self.stage.validate(args)))

    def test_camera_needs_the_robot(self):
        args = self.stage.parse_args(["--m0609-hand-camera"])
        self.assertIn("--m0609-hand-camera needs --robot-usd", " ".join(self.stage.validate(args)))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(importlib.util.find_spec("pxr"), "requires USD Python (Isaac or usd-core)")
class D455Body(unittest.TestCase):
    """M0609 손 카메라의 보이는 몸체(재범 9/23). 모델의 컬러 카메라가 우리 카메라와 겹치고, 물리가 없어야 한다."""

    @classmethod
    def setUpClass(cls):
        from pxr import Gf, Usd, UsdGeom

        cls.Gf, cls.Usd, cls.UsdGeom = Gf, Usd, UsdGeom
        stage = Usd.Stage.CreateInMemory()
        camera = UsdGeom.Camera.Define(stage, "/Stage/M0609HandCamera")
        # 아무 자세에나 둔다(스테이지는 link_6 × 장착값으로 매 스텝 옮긴다).
        camera.AddTranslateOp().Set(Gf.Vec3d(0.3, -1.2, 0.9))
        camera.AddOrientOp().Set(Gf.Quatf(0.2705981, 0.6532815, -0.2705981, 0.6532815))
        cls.stage = stage
        cls.model = canister_qr.attach_d455_model(stage, "/Stage/M0609HandCamera", amr_base.gripper_usd_path())

    def test_model_colour_camera_coincides_with_ours(self):
        cache = self.UsdGeom.XformCache()
        ours = cache.GetLocalToWorldTransform(self.stage.GetPrimAtPath("/Stage/M0609HandCamera"))
        theirs = cache.GetLocalToWorldTransform(
            self.stage.GetPrimAtPath(f"{self.model}/{canister_qr.D455_COLOR_CAMERA}"))
        delta = theirs * ours.GetInverse()
        for value in delta.ExtractTranslation():
            self.assertAlmostEqual(value, 0.0, places=5)
        self.assertAlmostEqual(abs(delta.ExtractRotationQuat().GetReal()), 1.0, places=5)

    def test_model_is_a_child_so_it_follows_and_has_no_physics(self):
        self.assertTrue(self.model.startswith("/Stage/M0609HandCamera/"))
        for prim in self.Usd.PrimRange(self.stage.GetPrimAtPath(self.model)):
            applied = " ".join(prim.GetAppliedSchemas())
            self.assertNotIn("Collision", applied, prim.GetPath())
            self.assertNotIn("RigidBody", applied, prim.GetPath())

    def test_body_is_d455_sized(self):
        box = self.UsdGeom.BBoxCache(self.Usd.TimeCode.Default(), ["default", "render"]).ComputeLocalBound(
            self.stage.GetPrimAtPath(self.model)).ComputeAlignedRange()
        self.assertEqual(sorted(round(v, 3) for v in box.GetSize())[-1], 0.124)
