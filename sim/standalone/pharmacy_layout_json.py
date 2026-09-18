"""Print the pharmacy scene v2 layout as the /m0609/shelf/inventory JSON, without Isaac (plain Python 3).

For the arm session's clearance model (#168 clearance.py Box(name, center, size)) and teach planning: the same
cells, targets and obstacle boxes the stage publishes, every canister present. Placeholder dimensions
(p3sim/layout_v2.py).

    python3 sim/standalone/pharmacy_layout_json.py --scene v2 > /tmp/pharmacy_v2.json
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def build(argv=None):
    import pharmacy_stage as stage  # imports no Isaac module at load time (sim/tests checks it)

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scene", choices=("v2",), default="v2")
    known, rest = parser.parse_known_args(argv)
    args = stage.parse_args(["--scene", known.scene, *rest])
    layout = stage.room(args)["v2"]
    rail = {"names": list(stage.RAIL_JOINTS_V2),
            "limits": [[-args.rail_x_stroke / 2, args.rail_x_stroke / 2], list(args.rail_y_limits),
                       list(args.rail_z_limits)],
            "origin": [args.rail_origin[0], args.rail_origin[1], args.rail_origin[2] + args.carriage_height]}
    return stage.layout_v2.inventory(layout["cells"], {}, layout["targets"], layout["obstacles"], rail=rail)


def main(argv=None):
    print(json.dumps(build(argv), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
