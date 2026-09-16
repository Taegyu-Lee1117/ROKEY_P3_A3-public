"""Nav2 + AMCL + map_server. ROS 2 Jazzy / Nav2 Jazzy 기준.

노드는 `namespace`(기본 `amr_1`) 안에서 돌고 토픽은 그 안의 상대 이름이다: `scan`, `odom`, `cmd_vel`.
TF 는 remap 하지 않는다. `/tf`, `/tf_static` 은 전역이고 Isaac·base_driver·zones_tf 와 같은 트리다.

맵은 9/17 마스터에서 뽑는다. 경로는 `map` 인자다.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace
from nav2_common.launch import RewrittenYaml

LOCALIZATION_NODES = ['map_server', 'amcl']
NAVIGATION_NODES = ['controller_server', 'planner_server', 'behavior_server', 'bt_navigator']


def generate_launch_description():
    """localization(map_server, amcl) 과 navigation(controller, planner, behavior, bt) 두 묶음."""
    share = get_package_share_directory('rokey_p3_navigation')
    namespace = LaunchConfiguration('namespace')
    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart = LaunchConfiguration('autostart')
    log_level = LaunchConfiguration('log_level')

    arguments = [
        DeclareLaunchArgument('namespace', default_value='amr_1',
                              description='AMR 네임스페이스. 계약의 amr_1'),
        DeclareLaunchArgument('use_sim_time', default_value='true',
                              description='/clock 은 Isaac 하나가 낸다(계약 4절)'),
        DeclareLaunchArgument('autostart', default_value='true',
                              description='lifecycle 노드를 자동으로 active 로'),
        DeclareLaunchArgument('log_level', default_value='info'),
        DeclareLaunchArgument(
            'map', default_value=os.path.join(share, 'config', 'maps', 'hospital.yaml'),
            description='occupancy map yaml. 9/17 마스터에서 추출한다'),
        DeclareLaunchArgument(
            'params_file', default_value=os.path.join(share, 'config', 'nav2_params.yaml'),
            description='Nav2 파라미터'),
    ]

    # 네임스페이스를 파라미터 키 앞에 붙이고 map 경로와 use_sim_time 을 덮어쓴다.
    parameters = RewrittenYaml(
        source_file=LaunchConfiguration('params_file'),
        root_key=namespace,
        param_rewrites={'use_sim_time': use_sim_time, 'yaml_filename': LaunchConfiguration('map')},
        convert_types=True)

    def nav2_node(package, executable, name):
        return Node(package=package, executable=executable, name=name, output='screen',
                    parameters=[parameters],
                    arguments=['--ros-args', '--log-level', log_level])

    def lifecycle_manager(name, node_names):
        return Node(package='nav2_lifecycle_manager', executable='lifecycle_manager', name=name,
                    output='screen',
                    parameters=[{'use_sim_time': use_sim_time, 'autostart': autostart,
                                 'node_names': node_names}])

    nodes = GroupAction([
        PushRosNamespace(namespace),
        nav2_node('nav2_map_server', 'map_server', 'map_server'),
        nav2_node('nav2_amcl', 'amcl', 'amcl'),
        lifecycle_manager('lifecycle_manager_localization', LOCALIZATION_NODES),
        nav2_node('nav2_controller', 'controller_server', 'controller_server'),
        nav2_node('nav2_planner', 'planner_server', 'planner_server'),
        nav2_node('nav2_behaviors', 'behavior_server', 'behavior_server'),
        nav2_node('nav2_bt_navigator', 'bt_navigator', 'bt_navigator'),
        lifecycle_manager('lifecycle_manager_navigation', NAVIGATION_NODES),
    ])

    return LaunchDescription(arguments + [nodes])
