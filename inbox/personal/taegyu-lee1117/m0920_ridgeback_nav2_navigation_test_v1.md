# Ridgeback UR5 Nav2 Integration

Isaac Sim 5.1의 병원 환경에서 Clearpath Ridgeback UR5를 ROS 2 Jazzy 및 Nav2와 연결한 Navigation 실습 프로젝트입니다.

Ridgeback의 전후·좌우·회전 명령을 Isaac Sim의 가상 베이스 관절로 전달하고, LiDAR·odometry·TF 데이터를 ROS 2로 발행합니다. RViz에서 초기 위치를 설정하고 Nav2 Goal 또는 station 이름을 이용해 로봇을 이동할 수 있습니다.

## 구현 기능

### Ridgeback 베이스 제어

- `/cmd_vel`의 `linear.x`, `linear.y`, `angular.z` 구독
- 속도 명령을 X/Y/yaw 가상 관절로 전달
- 전후·좌우·회전이 가능한 holonomic 이동 지원

사용하는 가상 관절은 다음과 같습니다.

```text
dummy_base_prismatic_x_joint
dummy_base_prismatic_y_joint
dummy_base_revolute_z_joint
```

### Odometry와 TF

- `/odom` 발행
- `odom -> base_link` TF 발행
- `base_link -> lidar_link` TF 발행
- AMCL의 `map -> odom`과 결합해 다음 좌표 구조 구성

```text
map -> odom -> base_link -> lidar_link
```

### LiDAR

- RTX 2D LiDAR 사용
- Config: `Example_Rotary_2D`
- `/scan` 발행
- LiDAR frame: `lidar_link`

### Nav2 및 RViz

- 병원 Occupancy Map 사용
- Ridgeback의 holonomic 이동을 위한 DWB 설정
- Map Server, AMCL, Planner, Controller, BT Navigator 실행
- RViz에서 다음 항목 표시
  - Map
  - LaserScan
  - Odometry와 TF
  - Global/Local Costmap
  - Global/Local Path
  - Robot Footprint
  - Navigation2 패널
- `2D Pose Estimate`로 초기 위치 설정
- `Nav2 Goal`로 목표 위치 주행

현재 `robot_description`을 발행하지 않으므로 RViz의 RobotModel에는 Ridgeback 3D 형상이 표시되지 않습니다. 로봇 위치는 TF와 footprint로 확인합니다.

### Station 명령 이동

`/move_command`에서 station 이름을 받으면 `station_dispatcher`가 YAML에 저장된 좌표를 찾아 Nav2의 `NavigateToPose` 액션으로 전달합니다.

```text
/move_command
    -> station_dispatcher
    -> NavigateToPose
    -> Nav2
    -> /cmd_vel
    -> Isaac Sim Ridgeback
```

예시 명령:

```bash
ros2 topic pub --once /move_command std_msgs/msg/String "{data: station_1}"
```

station 좌표는 다음 파일에서 관리합니다.

```text
ros2_ws/src/ridgeback_nav/config/stations.yaml
```

현재 좌표는 예시값이므로 RViz에서 측정한 실제 `map` 기준 x, y, yaw 값으로 교체해야 합니다.

## 프로젝트 구성

```text
test_amr/
├── first_file/
│   └── hospital_amr_nav.usd
├── ros2_ws/
│   └── src/
│       └── ridgeback_nav/
│           ├── config/
│           │   ├── nav2_params.yaml
│           │   ├── ridgeback_nav.rviz
│           │   └── stations.yaml
│           ├── launch/
│           │   └── navigation.launch.py
│           ├── maps/
│           │   ├── hospital_map.png
│           │   └── hospital_map.yaml
│           ├── ridgeback_nav/
│           │   └── station_dispatcher.py
│           ├── package.xml
│           ├── setup.py
│           └── README.md
├── tools/
│   ├── start_isaac_domain118.sh
│   ├── create_hospital_amr_nav.py
│   ├── inspect_usd.py
│   └── run_hospital_amr_nav_check.py
└── IMPLEMENTATION_PLAN.md
```

## 실행 환경

- Ubuntu
- Isaac Sim 5.1
- ROS 2 Jazzy
- Nav2
- ROS domain ID: `118`
- RMW: Fast DDS (`rmw_fastrtps_cpp`)

> Isaac Sim 5.1은 Python 3.11을 사용하고 시스템 ROS 2 Jazzy는 Python 3.12를 사용합니다. Isaac Sim을 실행하는 터미널에서 `source /opt/ros/jazzy/setup.bash`를 실행하면 ROS 2 Bridge가 충돌할 수 있습니다.

## 실행 방법

### 1. Isaac Sim 실행

첫 번째 터미널에서 다음 스크립트를 실행합니다.

```bash
cd /home/rokey/test_amr
./tools/start_isaac_domain118.sh
```

Isaac Sim에서 다음 USD를 **File -> Open**으로 직접 엽니다.

```text
/home/rokey/test_amr/first_file/hospital_amr_nav.usd
```

Content Browser에서 USD를 기존 Stage로 드래그하지 마세요. Reference로 삽입하면 `/Graphs`가 실행되지 않아 `/clock`만 발행될 수 있습니다.

Stage 최상위에 `/World`와 `/Graphs`가 있는지 확인하고 Play를 누릅니다. Navigation을 사용하는 동안 Timeline을 Play 상태로 유지합니다.

필수 Action Graph:

```text
/Graphs/Ridgeback_Scan
/Graphs/Ridgeback_TF_Odom
/Graphs/Velocity_Controller
```

### 2. Nav2와 RViz 실행

Isaac Sim에서 Play를 누른 뒤 두 번째 터미널에서 실행합니다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=118
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp

cd /home/rokey/test_amr/ros2_ws
source install/setup.bash
ros2 launch ridgeback_nav navigation.launch.py
```

RViz 없이 실행하려면 다음 옵션을 사용합니다.

```bash
ros2 launch ridgeback_nav navigation.launch.py use_rviz:=false
```

### 3. RViz 초기 위치 설정

1. Fixed Frame이 `map`인지 확인합니다.
2. `2D Pose Estimate`를 선택합니다.
3. 지도에서 Isaac Sim 로봇의 실제 시작 위치를 클릭합니다.
4. 로봇이 바라보는 방향으로 드래그합니다.
5. 파티클, TF, footprint가 로봇 주변에 표시되는지 확인합니다.
6. `Nav2 Goal` 또는 `2D Goal Pose`로 가까운 빈 공간에 목표를 지정합니다.

Isaac odometry는 시작 이후의 상대 이동만 알기 때문에 AMCL에 지도상의 초기 위치를 제공해야 합니다.

### 4. Station 명령 실행

세 번째 터미널에서 ROS 환경을 설정합니다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=118
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
```

station 명령을 발행합니다.

```bash
ros2 topic pub --once /move_command std_msgs/msg/String "{data: station_1}"
```

## 상태 확인

### Topic 연결

```bash
ros2 topic info /odom -v
ros2 topic info /scan -v
ros2 topic info /tf -v
ros2 topic info /cmd_vel -v
ros2 topic info /clock -v
```

정상 조건:

- `/odom`: Isaac Publisher가 존재함
- `/scan`: Isaac Publisher가 존재함
- `/tf`: odom 및 sensor TF Publisher가 존재함
- `/cmd_vel`: Isaac Subscriber가 존재함
- `/clock`: Isaac Publisher가 존재함

### TF

```bash
ros2 run tf2_ros tf2_echo odom base_link
ros2 run tf2_ros tf2_echo map base_link
ros2 run tf2_ros tf2_echo base_link lidar_link
```

### Nav2 lifecycle

```bash
ros2 lifecycle get /map_server
ros2 lifecycle get /amcl
ros2 lifecycle get /controller_server
ros2 lifecycle get /planner_server
ros2 lifecycle get /bt_navigator
```

모든 결과가 `active [3]`이어야 합니다.

## 검증 결과

다음 기능을 Isaac Sim과 ROS 2에서 확인했습니다.

- X 방향 속도 명령에 따른 odometry x 증가
- Y 방향 속도 명령에 따른 odometry y 증가
- `angular.z` 명령에 따른 yaw 회전
- holonomic 이동
- `/scan`, `/odom`, `/tf`, `/cmd_vel`, `/clock` 연결
- RViz Nav2 Goal 주행

## 빌드

```bash
source /opt/ros/jazzy/setup.bash
cd /home/rokey/test_amr/ros2_ws
colcon build --symlink-install --packages-select ridgeback_nav
source install/setup.bash
```

## 남은 작업

### Station 실제 좌표 설정

- RViz에서 `station_1`, `station_2`, `home`의 x, y, yaw 측정
- `config/stations.yaml`의 예시 좌표 교체
- 각 station의 왕복 주행 검증

### AMCL 초기 위치 자동화

로봇이 항상 같은 위치에서 시작한다면 `nav2_params.yaml`에 초기 pose를 설정해 RViz의 수동 `2D Pose Estimate` 단계를 자동화할 수 있습니다.

### RViz RobotModel 표시

Ridgeback UR5의 3D 모델을 RViz에 표시하려면 다음 구성이 추가로 필요합니다.

- Ridgeback UR5 URDF/Xacro
- `robot_description`
- `robot_state_publisher`
- 필요한 joint state 또는 고정 관절 TF

## 재실행 점검표

- [ ] Isaac Sim을 전용 스크립트로 실행했는가?
- [ ] 모든 ROS 터미널의 `ROS_DOMAIN_ID`가 118인가?
- [ ] USD를 Reference로 삽입하지 않고 File -> Open으로 열었는가?
- [ ] Stage에 `/Graphs`가 보이는가?
- [ ] Isaac Timeline이 Play 상태인가?
- [ ] `/odom`, `/scan`, `/tf`에 Isaac Publisher가 있는가?
- [ ] Nav2 lifecycle 노드가 모두 active인가?
- [ ] AMCL 초기 pose를 지정했는가?
- [ ] 실제 station 좌표가 저장되어 있는가?

## 참고

- [Isaac Sim 5.1 RTX LiDAR](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/ros2_tutorials/tutorial_ros2_rtx_lidar.html)
- [Isaac Sim 5.1 TF/Odometry](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/ros2_tutorials/tutorial_ros2_tf.html)
- [Isaac Sim Articulation Controller](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/robot_simulation/articulation_controller.html)
- [작업 정리 Notion 페이지](https://app.notion.com/p/3e1036664d42801abafadce1a1278288)
