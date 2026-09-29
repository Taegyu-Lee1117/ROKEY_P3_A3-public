# 저장소 루트에서 source config/hospital-camera-delivery.sh 후 tools/demo_v2.sh 사용.
# PC별 자산·설치·로그 경로는 config/local/에서 지정한다.
export P3_REPO="${P3_REPO:-$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)}"
export P3_WORLD=hospital P3_SIM_SENSORS=1 P3_CAMERA_POUCHES=1 P3_CAMERA_TAGS=1
export P3_ZONES="$P3_REPO/src/rokey_p3_description/config/zones.hospital-receiver.yaml"
export P3_ROUTES="$P3_REPO/src/rokey_p3_description/config/routes.hospital-receiver.yaml"
export P3_UR5_ARM_PARAMS="$P3_REPO/src/rokey_p3_manipulation/config/ur5_arm.amr-combined.camera-receiver.yaml"
export P3_AMR_START='-8.995 4.686'
export P3_STAGE_ARGS="${P3_STAGE_ARGS:+$P3_STAGE_ARGS }--hospital-receiver-prim /World/P3Base/Scene/Environment/hospital/SM_SideTable_02a_74"
export P3_BELT_VIEW_OFFSET=0 P3_DISPENSE_WHILE_DISPATCHING=true
