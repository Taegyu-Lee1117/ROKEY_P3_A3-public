# Hospital Standalone overlay

These files are an overlay for `ROKEY_P3_A3`, not a separate Python project.
Copy `sim/` onto the repository's existing `sim/` directory. Existing
`p3sim/common.py`, `prepare_hospital_scene.py`, and `sim/scenes/hospital_layout.usda`
are reused and must remain present.

## Inspect sorter variables

```bash
~/isaacsim/python.sh sim/standalone/hospital_main.py \
  --scene /home/rokey/hospital_costume/hospital_costume/hospital_costume.usd \
  --inspect-sorters
```

Copy `conveyor_config.example.json` to `conveyor_config.json` and replace the
paths with the printed node-input paths.

Conveyor 7 does not use a graph variable for its branch. Its actual node input
is `/World/Conveyor/ConveyorTrack_07/ConveyorBeltGraph/ConveyorNode.inputs:direction`:

- left: `[-1, 0, 0]`
- right: `[1, 0, 0]`

Junctions 2 and 3 use the Constant Bool node named `reroute` inside each Sorter
ActionGraph. Their attributes are:

- `/World/Conveyor/ConveyorTrack_02/Sorter/ActionGraph/reroute.inputs:value`
- `/World/Conveyor/ConveyorTrack_03/Sorter/ActionGraph/reroute.inputs:value`

The direction is selected by setting that Boolean to `True` or `False`.

## Direct collected-scene run

```bash
~/isaacsim/python.sh sim/standalone/hospital_main.py \
  --scene /home/rokey/hospital_costume/hospital_costume/hospital_costume.usd \
  --sorter-config sim/standalone/conveyor_config.json \
  --route 3 --play
```

## Repository template run

```bash
~/isaacsim/python.sh sim/standalone/hospital_main.py \
  --custom-assets-zip /absolute/path/to/hospital-assets.zip \
  --isaac-assets-root /absolute/path/to/Assets/Isaac/5.1 \
  --sorter-config sim/standalone/conveyor_config.json \
  --route 3 --play
```

Routes are fixed as follows:

- 1: junction 7 left, junction 3 left
- 2: junction 7 left, junction 3 down
- 3: junction 7 right, junction 2 down
- 4: junction 7 right, junction 2 right

## Conveyor route test

Run all four routes in the Isaac Sim GUI. The script verifies the written USD
attributes automatically, then keeps each route active for 8 seconds so one
parcel can be observed physically:

```bash
~/isaacsim/python.sh sim/standalone/test_conveyor_routes.py \
  --scene /home/rokey/hospital_costume/hospital_costume/hospital_costume.usd \
  --sorter-config sim/standalone/conveyor_config.example.json \
  --routes 1 2 3 4 --hold-seconds 8
```

Test one route for longer:

```bash
~/isaacsim/python.sh sim/standalone/test_conveyor_routes.py \
  --scene /home/rokey/hospital_costume/hospital_costume/hospital_costume.usd \
  --routes 3 --hold-seconds 20
```

`RESULT: PASS (attribute readback)` means the graph inputs retained the command.
The final physical outlet must still be checked in the viewport because the
script cannot infer whether the Sorter Constant Bool's `True` and `False`
directions are physically reversed. If route 1/2 or 3/4 is swapped, reverse the
corresponding Boolean values in `conveyor_config.example.json`.


## Persistent route control

Keep the hospital scene running in terminal 1 and accept repeated outlet commands
on `/isaac/conveyor/route` as `std_msgs/msg/Int32`. The scene waits paused for
the first command. Every accepted command selects the sorter route, restores
`/World/Cube_01` to its startup world pose, clears both velocities, and starts
or resumes physics.

Terminal 1 (the conveyor and ROS extensions are enabled automatically):

```bash
i_py sim/standalone/hospital_main.py
```

The defaults are this PC's collected scene, its Isaac 5.1 asset directory,
`conveyor_config.example.json`, `/World/Cube_01`, and `/isaac/conveyor/route`.
To use another machine's asset collection without adding long flags, set these
environment variables before the command: `P3_HOSPITAL_CUSTOM_ASSETS`,
`P3_HOSPITAL_ISAAC_ASSETS_ROOT`, `P3_HOSPITAL_SORTER_CONFIG`, and optionally
`P3_HOSPITAL_ROUTE_TOPIC`.

Terminal 2 must use the same `ROS_DOMAIN_ID` as terminal 1:

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=0
ros2 topic pub --once /isaac/conveyor/route std_msgs/msg/Int32 "{data: 1}"
```

Replace `1` with `2`, `3`, or `4` for another outlet. A later command
interrupts the current trip by resetting the same parcel and starting the new
route.
