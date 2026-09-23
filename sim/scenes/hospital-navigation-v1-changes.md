# Hospital navigation v1 scene refresh (2026-09-23)

## Source and files

- Authoring source: `/home/rokey/hospital_custome/hopital_custome/hospital_navigationv1.usd` (SHA-256 `7b725f010f961faf44c510bfd86238af0c6a4bbe83d7151a99e737f6b982481a`).
- `hospital_navigationv1.usda` and `hospital_navigationv1.usdc` contain the same authored scene. The `omni_layer.authoring_layer` metadata names each file's own extension.
- The source's `/World/Graph/ROS_Clock` publisher and unused root `/Graph` prim were omitted. The other authored ROS graphs remain.
- The earlier `hospital_navigationv1.usd` was an older partial scene and is removed to avoid a third, inconsistent copy.

## Geometry and placement

- **C1 north:** `SM_Door_02b2_01` is gone. `Geo_M1_DoorWall24` has Y scale 1.5 and moved south. The wall mesh opening at 1 m height is approximately **1.976 m**, versus **1.317 m** at scale 1. This is a mesh opening width, not a measured robot clearance.
- **C1 south:** `Geo_M_DoorFloor22` is inactive. `Geo_M1_WallClose_1033` is removed. The old two-door C1 anchor layout needs to be rechecked against the new wall arrangement.
- **C2:** `SM_Door_02b2` is inactive. `Geo_O_DoorWall_918` has Y scale 1.5 and moved south. Its mesh opening at 1 m height is approximately **1.973 m**, versus **1.315 m** at scale 1.
- All three old threshold prims (`Geo_M_DoorFloor11`, `Geo_M_DoorFloor22`, `Geo_M_DoorFloor23`) are inactive. Related door trim and frames are also deactivated in the finished source.
- D1–D4 beds were aligned to the new room coordinates. D5–D10 beds moved from six scene roots into `/World/Environment/hospital` as `SM_HospitalBed_02d4_04` through `_09`; the matching bedside tables and several other hospital prims were added or repositioned. This also makes those beds part of the default `/World` reference.
- Conveyor outlet support tables were replaced/repositioned (`SM_SideTable_02a_73`, `_74`, `_77`–`_79`); the old `_75` and `_76` are absent. The embedded Ridgeback moved from `(2, 2, 0.028)` to approximately `(-2.191, 3.996, 0.028)`.
- The finished source also includes pouch pool, gripper, lidar, and ROS camera/scan/odometry/velocity graphs. These are preserved except for the clock graph.

## Navigation follow-up

The committed `hospital.pgm`, anchor JSON, zones, and routes still describe the previous scene. In particular, the anchor extractor refers to removed bed and outlet prim names and to the three now inactive door-floor prims. Their source hashes will differ from this scene until they are regenerated. Per the final comment on [PR #517](https://github.com/jaebeom/ROKEY_P3_A3/pull/517#issuecomment-5787986755), the navigation owner will regenerate those files on top of this scene PR. The new scene needs a master02 L3 run with **6/6 arrivals and zero touches** before the navigation issue is called resolved.

The opening widths above come from the referenced wall meshes' horizontal cross-section at 1 m and the authored Y scale. They do not include trim, collision approximation, or driving margin. Isaac/PhysX and L3 validation have not been run for this change.
