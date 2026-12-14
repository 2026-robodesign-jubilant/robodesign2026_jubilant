# Copyright 2026 YamamotoSoya
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
ロボットもカメラも無しで、aruco.launch.py と同じ木を試す.

模擬ハードウェア・move_group・偽のカード（四隅マーカ 4 個の TF）・card_tf・アームのスキル・BT を起動する。
robot.launch.py や aruco.launch.py と同時に起動しないこと。

  ros2 launch jubilant_bringup sim_aruco.launch.py card_roll_deg:=20
  ros2 topic pub -1 /bt/mode std_msgs/msg/String "{data: follow}"
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory('jubilant_bringup')
    card = {'x': '0.30', 'y': '0.05', 'z': '0.05',
            'roll_deg': '0.0', 'pitch_deg': '0.0', 'yaw_deg': '0.0'}
    args = [
        DeclareLaunchArgument(f'card_{name}', default_value=value,
                              description=f'偽のカードの中心の {name}（base_link 基準）。')
        for name, value in card.items()
    ] + [
        DeclareLaunchArgument(
            'initial_mode', default_value='home',
            description='/bt/mode が届くまでの {mode}。'),
        DeclareLaunchArgument(
            'bt_delay', default_value='15.0',
            description='BT の起動を遅らせる時間 [s]（スキルのサーバが立ち上がるまで）。'),
    ]

    skills = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('crane_x7_aruco_pick'),
            '/launch/sim_arm_skills.launch.py']),
        launch_arguments=[
            (f'marker_{name}', LaunchConfiguration(f'card_{name}')) for name in card
        ] + [
            ('use_fake_card', 'true'),
            ('marker_frame', 'card_center'),
            ('view_link', 'camera_infra1_optical_frame'),
            ('approach_yaw', '90.0'),  # aruco.launch.py と同じ
        ],
    )

    bt = Node(
        package='manipulator_bt',
        executable='bt_executor',
        output='screen',
        parameters=[{
            'tree_file': share + '/trees/aruco_follow.xml',
            'initial_mode': LaunchConfiguration('initial_mode'),
            'groot_port': 0,
        }],
    )

    return LaunchDescription(args + [
        skills,
        TimerAction(period=LaunchConfiguration('bt_delay'), actions=[bt]),
    ])
