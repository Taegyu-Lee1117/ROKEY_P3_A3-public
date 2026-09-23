import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
sys.path.insert(0, str(STANDALONE))
from p3sim import authored_pouches  # noqa: E402


class TemplateSpawnerTests(unittest.TestCase):
    def test_bed_contract(self):
        self.assertEqual(
            authored_pouches.EXPECTED_BEDS,
            ("bed_a1", "bed_a2", "bed_a3", "bed_a4", "bed_b1", "bed_b2", "bed_b3", "bed_b4", "bed_b5", "bed_b6"),
        )

    def test_order_id_becomes_safe_unique_prim_name(self):
        self.assertEqual(authored_pouches.TemplateSpawner._safe_name("ord-0001/x"), "ord_0001_x")


if __name__ == "__main__":
    unittest.main()
