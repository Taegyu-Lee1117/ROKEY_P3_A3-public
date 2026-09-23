# AMR 흡착 그리퍼 + D455

`short_gripper.usd` 는 [#506](https://github.com/jaebeom/ROKEY_P3_A3/pull/506) 의 `inbox/topics/amr-gripper/gripper-only.usd` 를 그대로 옮긴 것이다(2026-09-23, 재범 전결, 작성: 데이터비전(Opus)-P3A3/0923).

| 항목 | 값 |
| --- | --- |
| 원본 | master01 `/home/rokey/hospital_custome/Collected_gripper/gripper.usd` (세준 작성, #506) |
| sha256 | `4ad69ced306231d3a1ca75923bbbdd3b6daf90b0574c05aedef5b703bd29dea2` (옮긴 뒤 같다) |
| 형식 | USD crate 한 레이어, 1 m 단위, Z-up, defaultPrim `/World`, 외부 참조 없음 |
| 쓰는 곳 | `pharmacy_stage.py --amr --amr-combined … --amr-hand-camera` 가 `/World/short_gripper_01` 을 합본 `ur_arm_wrist_3_link` 아래에 reference 한다(`p3sim/amr_base.py`) |

## 오프라인으로 잰 값 (usd-core, Isaac 없이)

기준은 손목 프레임 = 자산의 `attach_frame` 이다. 자산의 `AssemblerFixedJoint` 가 `body0=ur_arm_wrist_3_link`, `body1=attach_frame` 에 로컬 자세 항등으로 묶여 있어서 두 프레임이 같다. 합본에서 `wrist_3 = tool0`(항등)이다(`amr_base.py` 탐침값).

| 무엇 | 손목 기준 값 | 코드 |
| --- | --- | --- |
| 흡착점(`suction_cup`, SurfaceGripper 부착점) | (0, 0, **0.1555**) m, 회전 없음 | `amr_base.GRIPPER_TCP_OFFSET` |
| 흡착컵 면(`gripper_tip` 메시 끝) | z = 0.158 m | 참고 |
| 컬러 카메라 `RSD455/Camera_OmniVision_OV9782_Color` | (−0.0115, 0.07, 0.0355) m, 시선 = 공구 +Z | `amr_base.GRIPPER_COLOR_CAMERA` |
| 컬러 카메라 내부값 | 초점 1.93 mm, 수평 조리개 3.896 mm → 수평 화각 90.5° | 자산 그대로 |
| 전체 외형 | 0.164 × 0.124 × 0.134 m | 참고 |

## 붙일 때 끄는 것

지금은 **겉모양·카메라·TCP 만** 쓴다. 진짜 흡착(SurfaceGripper)은 다음 단계다.

- `short_gripper_01` 의 강체(`physics:rigidBodyEnabled=false`): 팔 링크 아래 강체가 중첩되지 않게 한다.
- `AssemblerFixedJoint`·`Suction_Joint`(`physics:jointEnabled=false`): body0 이 이 장면에 없는 경로를 가리킨다.
- `SurfaceGripper` 프림(비활성): 흡착은 기존 가상 흡착(거리 판정)이 한다. 그 거리는 흡착점(위 0.1555 m)에서 잰다.
- 충돌(`physics:collisionEnabled=false`): 그리퍼 끝이 봉투를 밀지 않게 한다.

Isaac 에서 붙인 결과(L3)는 **미실행**이다.
