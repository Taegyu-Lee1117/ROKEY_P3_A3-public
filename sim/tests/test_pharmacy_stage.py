"""Plain-Python checks for sim/standalone/pharmacy_stage.py and sim/standalone/p3sim; Isaac is not started.

    python3 -m unittest discover -s sim/tests -p 'test_*stage*.py'
"""

import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
sys.path.insert(0, str(STANDALONE))

from p3sim import belt, bridge, common, pouch, reset  # noqa: E402

ISAAC_MODULES = ("isaacsim", "omni", "pxr", "carb", "rclpy")


def load_stage():
    spec = importlib.util.spec_from_file_location("pharmacy_stage", STANDALONE / "pharmacy_stage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


STAGE = load_stage()


class ImportAndArgumentTests(unittest.TestCase):
    def test_import_does_not_touch_isaac(self):
        before = {name for name in sys.modules if name.split(".")[0] in ISAAC_MODULES}
        load_stage()
        self.assertEqual(before, {name for name in sys.modules if name.split(".")[0] in ISAAC_MODULES})

    def test_defaults_are_consistent(self):
        args = STAGE.parse_args([])
        self.assertEqual("selfdemo", args.mode)
        self.assertEqual([], STAGE.validate(args))
        self.assertEqual((0.35, -0.25, 0.15), args.slot_xyz)  # refill props come from m0609_refill_stage

    def test_bad_spawn_ranges_are_reported(self):
        problems = STAGE.validate(STAGE.parse_args(["--spawn-along", "0.0 1.2", "--spawn-lateral", "-0.2 0.2"]))
        self.assertEqual(2, len(problems))

    def test_pair_rejects_reversed_range(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            STAGE.build_parser().parse_args(["--spawn-yaw", "0.3 -0.3"])

    def test_known_orders(self):
        self.assertTrue(STAGE.is_known("ord-0001", None))
        self.assertFalse(STAGE.is_known("ORD-1", None))
        self.assertFalse(STAGE.is_known("ord-0009", {"ord-0001"}))


class BridgeTests(unittest.TestCase):
    README = (Path(__file__).resolve().parents[1] / "README.md").read_text()

    def test_readme_examples_validate(self):
        # The table in sim/README.md is the reference; every example line there must match its topic's schema.
        lines = self.README.split("\n")
        start = lines.index("예시(글자 그대로. 키 순서는 의미 없고 Isaac 은 키를 정렬해 낸다):")
        checked = 0
        topic = None
        for line in lines[start:]:
            if line.startswith("## "):
                break
            if line.startswith("/isaac/"):
                topic = line.split()[0]
            elif line.startswith("{") and topic:
                message = json.loads(line)
                problems = bridge.validate(topic, message)
                if topic == bridge.DISPENSE_REQUEST and message["request_id"] == "":
                    self.assertEqual(["request_id is empty"], problems)
                else:
                    self.assertEqual([], problems, line)
                    self.assertEqual(line, bridge.encode(topic, **{k: v for k, v in message.items() if k != "v"}))
                checked += 1
        self.assertEqual(11, checked)

    def test_decode_reports_problems(self):
        self.assertEqual(["not JSON: Expecting value: line 1 column 1 (char 0)"],
                         bridge.decode(bridge.RESET_REQUEST, "nope")[1])
        _msg, problems = bridge.decode(bridge.RESET_REQUEST, '{"v":1,"epoch":-1}')
        self.assertIn("epoch out of uint32 range", problems)
        _msg, problems = bridge.decode(bridge.RESET_REQUEST, '{"v":1,"epoch":true}')
        self.assertIn("epoch must be an integer", problems)
        _msg, problems = bridge.decode(bridge.RESET_REQUEST, '{"v":2,"epoch":1,"x":0}')
        self.assertIn("unexpected fields ['x']", problems)

    def test_encode_refuses_bad_messages(self):
        with self.assertRaises(ValueError):
            bridge.encode(bridge.BELT, stamp={"sec": 1}, occupied=True, at_end=False, order_id="", epoch=0)

    def test_stamp_rounds_into_range(self):
        self.assertEqual({"sec": 2, "nanosec": 0}, bridge.stamp(1.9999999999))
        self.assertEqual({"sec": 118, "nanosec": 200000000}, bridge.stamp(118.2))

    def test_every_topic_has_qos_and_schema(self):
        topics = {bridge.DISPENSE_REQUEST, bridge.DISPENSE_RESPONSE, bridge.RESET_REQUEST, bridge.RESET_RESPONSE,
                  bridge.BELT, bridge.EVENTS}
        self.assertEqual(topics, set(bridge.QOS))
        self.assertEqual(topics, set(bridge.SCHEMAS))
        self.assertEqual(("reliable", "transient_local", 500), bridge.QOS[bridge.EVENTS])
        self.assertEqual(("reliable", "volatile", 1), bridge.QOS[bridge.BELT])


class BeltTests(unittest.TestCase):
    def model(self):
        return belt.BeltModel(length=1.2, width=0.2, end_zone_length=0.15, settle_speed=0.01, settle_time_s=0.3)

    def test_dispense_rule_order(self):
        model = self.model()
        self.assertEqual(belt.NOT_READY, model.decide_dispense("ord-0001", ready=False, known_order=False))
        self.assertEqual(belt.UNKNOWN_ORDER, model.decide_dispense("x", ready=True, known_order=False))
        self.assertEqual("", model.decide_dispense("ord-0001", ready=True, known_order=True))
        self.assertEqual([belt.DISPENSED], model.accept("r001-0001", "ord-0001", 0.0))
        self.assertEqual(belt.BELT_OCCUPIED, model.decide_dispense("ord-0002", ready=True, known_order=True))

    def test_travel_stop_settle_then_at_end_once(self):
        model = self.model()
        model.accept("r001-0001", "ord-0001", 0.0)
        events, notes = model.observe((0.5, 0.0, 0.0), 0.15, 1.0)
        self.assertEqual(([], []), (events, notes))
        self.assertTrue(model.running)
        events, notes = model.observe((1.10, 0.0, 0.0), 0.15, 2.0)
        self.assertEqual(["stop_belt"], notes)
        self.assertFalse(model.at_end)
        self.assertEqual([], model.observe((1.12, 0.0, 0.0), 0.005, 2.1)[0])
        self.assertEqual([belt.POUCH_AT_END], model.observe((1.12, 0.0, 0.0), 0.004, 2.5)[0])
        self.assertEqual({"occupied": True, "at_end": True, "order_id": "ord-0001"}, model.state())
        self.assertEqual([], model.observe((1.12, 0.0, 0.0), 0.0, 3.0)[0])

    def test_moving_again_restarts_settling(self):
        model = self.model()
        model.accept("r", "ord-0001", 0.0)
        model.observe((1.10, 0.0, 0.0), 0.2, 1.0)
        model.observe((1.12, 0.0, 0.0), 0.005, 1.1)
        model.observe((1.13, 0.0, 0.0), 0.05, 1.3)
        self.assertEqual([], model.observe((1.13, 0.0, 0.0), 0.0, 1.5)[0])
        self.assertEqual([belt.POUCH_AT_END], model.observe((1.13, 0.0, 0.0), 0.0, 1.8)[0])

    def test_pouch_off_the_belt_clears_state(self):
        model = self.model()
        model.accept("r", "ord-0001", 0.0)
        _events, notes = model.observe((1.5, 0.0, 0.0), 0.3, 1.0)
        self.assertEqual(["pouch_left_belt"], notes)
        self.assertEqual({"occupied": False, "at_end": False, "order_id": ""}, model.state())
        model.accept("r", "ord-0002", 2.0)
        self.assertEqual(["pouch_left_belt"], model.observe(None, 0.0, 2.1)[1])

    def test_at_end_timeout_note_once(self):
        model = self.model()
        model.accept("r", "ord-0001", 0.0)
        self.assertEqual(["at_end_timeout"], model.observe((0.1, 0.0, 0.0), 0.0, 20.5)[1])
        self.assertEqual([], model.observe((0.1, 0.0, 0.0), 0.0, 21.0)[1])

    def test_belt_frame_follows_yaw(self):
        along, lateral, up = belt.belt_frame((0.0, 1.0, 0.5), (0.0, 0.0, 0.1), 1.5707963267948966)
        self.assertAlmostEqual(1.0, along)
        self.assertAlmostEqual(0.0, lateral)
        self.assertAlmostEqual(0.4, up)

    def test_invalid_geometry(self):
        with self.assertRaises(ValueError):
            belt.BeltModel(length=1.0, width=0.2, end_zone_length=2.0)


class PouchTests(unittest.TestCase):
    def test_same_seed_epoch_index_gives_same_spawn(self):
        first = pouch.sample_spawn(pouch.spawn_rng(7, 3, 2), (0.05, 0.15), (-0.04, 0.04), (-0.3, 0.3))
        again = pouch.sample_spawn(pouch.spawn_rng(7, 3, 2), (0.05, 0.15), (-0.04, 0.04), (-0.3, 0.3))
        other = pouch.sample_spawn(pouch.spawn_rng(8, 3, 2), (0.05, 0.15), (-0.04, 0.04), (-0.3, 0.3))
        self.assertEqual(first, again)
        self.assertNotEqual(first, other)
        self.assertTrue(0.05 <= first[0] <= 0.15 and -0.04 <= first[1] <= 0.04 and -0.3 <= first[2] <= 0.3)

    def test_order_ids_from_pool_text(self):
        text = "orders:\n  - {order_id: ord-0001, bed: a}\n  - {order_id: 'ord-0002'}\n# order_id: bad\n"
        self.assertEqual({"ord-0001", "ord-0002"}, pouch.order_ids_from_pool_text(text))
        repo_pool = Path(__file__).resolve().parents[2] / "src/rokey_p3_orchestrator/config/order_pool.yaml"
        if repo_pool.is_file():
            self.assertIn("ord-0001", pouch.order_ids_from_pool_text(repo_pool.read_text()))

    def test_belt_to_world_and_prim_name(self):
        x, y, z = pouch.belt_to_world((1.0, 2.0, 0.1), 0.0, 0.2, -0.05, 0.03)
        self.assertEqual((1.2, 1.95, 0.13), (round(x, 6), round(y, 6), round(z, 6)))
        self.assertEqual("Pouch_ord_0001_0003", pouch.pouch_prim_name("ord-0001", 3))


class ResetTests(unittest.TestCase):
    def test_injection(self):
        self.assertEqual((True, ""), reset.ResetInjection().outcome())
        self.assertEqual((False, "injected_failure"), reset.ResetInjection(fail=True).outcome())
        self.assertEqual(0.0, reset.ResetInjection(delay_s=-1).delay_s)

    def test_epoch_note_and_steps(self):
        self.assertIsNone(reset.epoch_note(2, 3))
        self.assertIn("not greater", reset.epoch_note(3, 3))
        self.assertEqual("stop_belt", reset.STEPS[0])
        self.assertEqual("set_epoch", reset.STEPS[-1])


class CommonTests(unittest.TestCase):
    def test_keep_running_and_schedule(self):
        self.assertFalse(common.keep_running(False, False, False))
        self.assertTrue(common.keep_running(False, False, True))
        self.assertEqual(5.0, common.next_publish_time(1.0, 5.0, 5.0))
        self.assertAlmostEqual(1.2, common.next_publish_time(1.0, 1.05, 5.0))


if __name__ == "__main__":
    unittest.main()
