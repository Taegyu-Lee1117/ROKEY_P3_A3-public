"""Geometry adapter preserves the established ROS controller and wire layout."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'standalone'))
from p3sim import workcell_layout as W  # noqa: E402


def fixture():
    cells = {}
    for i in range(9):
        for col, kind in enumerate(('cylinder', 'module')):
            cells[f'shelf_{i}/r0c{col}'] = {
                'shelf': f'shelf_{i}', 'row': 0, 'col': col, 'type': kind, 'access': 'front',
                'surface': [float(i), 1., .878], 'height': .12 if col == 0 else .14,
                'size': {'diameter': .07, 'height': .12} if col == 0 else {'x': .06, 'y': .10, 'z': .14}}
    return {'version': 1, 'frame': 'hospital_world_m_z_up', 'cells': cells,
            'source_sha256': 'test', 'targets': {'round': {}, 'module': {}}, 'obstacles': [],
            'rail': {'origin': [-3.3, 10.75, 0.], 'x_stroke': 11.4, 'y_limits': [-.1, .33],
                     'z_limits': [0., 1.1], 'carriage_height': .25},
            'belt': {'start': [-9.82, 10.9, .82], 'length': 1.6, 'yaw': -1.57},
            'amr_start': [2., 2.]}


class WorkcellTests(unittest.TestCase):
    def test_compaction_preserves_union_and_inlet_semantics(self):
        def box(name, center, size):
            return {'name': name, 'center': center, 'size': size}
        outer = box('Dispenser_outer', [0., 0., 0.], [2., 2., 2.])
        inner = box('Dispenser_inner', [0., 0., 0.], [1., 1., 1.])
        edge = box('Dispenser_edge', [1., 0., 0.], [1., 1., 1.])
        inlet = box('RoundBinFloor', [0., 0., 0.], [.1, .1, .1])
        duplicate = dict(outer, name='Dispenser_duplicate')
        retained, covered = W.compact_body_obstacles([inner, outer, edge, inlet, duplicate])
        self.assertEqual(retained, [outer, edge, inlet])
        self.assertEqual(covered, {'Dispenser_inner': 'Dispenser_outer',
                                   'Dispenser_duplicate': 'Dispenser_outer'})
        self.assertEqual(W.compact_body_obstacles(retained), (retained, {}))

    def load(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'workcell.json'
            path.write_text(json.dumps(data))
            return W.load(path)

    def test_geometry_does_not_replace_motion_profiles(self):
        args = SimpleNamespace(rail_speed=.8, rail_accel=1., joint_max_speed=[2., 3.])
        data = self.load(fixture())
        W.configure(args, data)
        self.assertEqual((args.rail_speed, args.rail_accel, args.joint_max_speed), (.8, 1., [2., 3.]))
        self.assertEqual(args.mode, 'ros')
        self.assertFalse(args.ros_refill_selfdemo)
        self.assertTrue(args.amr)
        message = W.inventory_for_planning(data)
        self.assertEqual(message['rail']['origin'], [-3.3, 10.75, .25])
        self.assertEqual(len(message['cells']), 18)
        self.assertTrue(all(c['present'] for c in message['cells']))
        self.assertEqual(message['cells'][0]['pose']['xyz'][2], .938)
        self.assertEqual(W.room(args, data)['v2']['cells'], data['cells'])

    def test_rejects_duplicate_kind_and_nonfinite_geometry(self):
        data = fixture()
        data['cells']['shelf_0/r0c1']['type'] = 'cylinder'
        with self.assertRaisesRegex(ValueError, 'one cylinder'):
            self.load(data)
        data = fixture()
        data['rail']['y_limits'] = [float('nan'), .33]
        with self.assertRaisesRegex(ValueError, 'rail y_limits'):
            self.load(data)
        data = fixture()
        data['cells']['shelf_0/r0c0']['surface'][0] = float('inf')
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            self.load(data)


if __name__ == '__main__':
    unittest.main()
