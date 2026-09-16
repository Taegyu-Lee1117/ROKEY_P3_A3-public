"""navigation 레인 한 묶음: base_driver, fleet, zones_tf 와 Nav2 스택.

세 노드는 전역 네임스페이스에서 돌고 토픽 이름은 `robot_namespace` 파라미터로 만든다.
`/tf`, `/tf_static` 이 전역이라야 Isaac·AMCL 과 같은 트리를 쓴다.
Nav2 는 `use_nav2:=false` 로 뺄 수 있다(맵이 없을 때).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from nav2_common.launch import RewrittenYaml


def generate_launch_description():
    """세 노드 + (선택) Nav2."""
    share = get_package_share_directory('rokey_p3_navigation')
    namespace = LaunchConfiguration('namespace')
    use_sim_time = LaunchConfiguration('use_sim_time')

    arguments = [
        DeclareLaunchArgument('namespace', default_value='amr_1',
                              description='AMR 네임스페이스. 계약의 amr_1'),
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('use_nav2', default_value='true',
                              description='Nav2 + AMCL + map_server 도 띄운다'),
        DeclareLaunchArgument(
            'zones_file', default_value='',
            description='비면 rokey_p3_description share 의 config/zones.yaml'),
        DeclareLaunchArgument(
            'params_file', default_value=os.path.join(share, 'config', 'navigation_params.yaml'),
            description='base_driver, fleet, zones_tf 파라미터'),
        DeclareLaunchArgument(
            'map', default_value=os.path.join(share, 'config', 'maps', 'hospital.yaml'),
            description='occupancy map yaml. 9/17 마스터에서 추출한다'),
        DeclareLaunchArgument(
            'nav2_params_file', default_value=os.path.join(share, 'config', 'nav2_params.yaml')),
    ]

    # root_key 를 주지 않는다. 세 노드는 전역 네임스페이스라 파일의 키가 곧 노드 이름이다.
    parameters = RewrittenYaml(
        source_file=LaunchConfiguration('params_file'),
        param_rewrites={'use_sim_time': use_sim_time, 'robot_namespace': namespace,
                        'zones_file': LaunchConfiguration('zones_file')},
        convert_types=True)

    def lane_node(executable):
        return Node(package='rokey_p3_navigation', executable=executable, name=executable,
                    output='screen', parameters=[parameters])

    return LaunchDescription(arguments + [
        lane_node('base_driver'),
        lane_node('fleet'),
        lane_node('zones_tf'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'nav2.launch.py')),
            condition=IfCondition(LaunchConfiguration('use_nav2')),
            launch_arguments={'namespace': namespace, 'use_sim_time': use_sim_time,
                              'map': LaunchConfiguration('map'),
                              'params_file': LaunchConfiguration('nav2_params_file')}.items()),
    ])
