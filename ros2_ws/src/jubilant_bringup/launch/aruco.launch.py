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
aruco_follower のスキルと BT を起動し、カード（四隅マーカ 4 個）の中心へ正対させる.

先に別の端末で robot.launch.py を起動しておく。

  ros2 launch jubilant_bringup aruco.launch.py
  ros2 topic pub -1 /bt/mode std_msgs/msg/String "{data: follow}"   # 正対する
  ros2 topic pub -1 /bt/mode std_msgs/msg/String "{data: home}"     # home へ戻る

ArUco は D435 の IR（infra1）で見る。card_tf が marker_1〜4 から card_center を出し、
follow_marker はカメラ（camera_infra1_optical_frame）の光軸をカードの中心へ向ける。
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

# カードの四隅マーカ（ocr リポジトリの ocr_recognizer/test_docs/card/corner0.pdf）
CARD_MARKER_SIZE = '0.030'
# ArUco を見るカメラ
CAMERA_TOPIC = '/camera/infra1/image_rect_raw'
CAMERA_FRAME = 'camera_infra1_optical_frame'


def generate_launch_description():
    share = get_package_share_directory('jubilant_bringup')
    args = [
        DeclareLaunchArgument(
            'tree_file', default_value=share + '/trees/aruco_follow.xml',
            description='実行する木。'),
        DeclareLaunchArgument(
            'initial_mode', default_value='home',
            description='/bt/mode が届くまでの {mode}。'),
        DeclareLaunchArgument(
            'hover_offset', default_value='0.25',
            description='カードからカメラまでの距離 [m]。'),
        DeclareLaunchArgument(
            'velocity_scale', default_value='0.2',
            description='アームの速さ（最大に対する割合）。'),
    ]

    skills = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('crane_x7_aruco_pick'),
            '/launch/arm_skill_server.launch.py']),
        launch_arguments={
            'cam_base_topic': CAMERA_TOPIC,
            'marker_size': CARD_MARKER_SIZE,
            'use_card': 'true',
            'card_reference_frame': CAMERA_FRAME,
            'marker_frame': 'card_center',
            'view_link': CAMERA_FRAME,
            # 光学座標系の x は手先の x と逆向き。手先で狙うときの -90 と同じ手首の向きになる
            # 90 にする（0 や -90 は、机の上のカードに対して IK の解が無かった）。
            # カードの横（210 mm）は画像の縦に並ぶが、IR の画角なら 0.25 m で収まる
            'approach_yaw': '90.0',
            'hover_offset': LaunchConfiguration('hover_offset'),
            'velocity_scale': LaunchConfiguration('velocity_scale'),
        }.items(),
    )

    bt = Node(
        package='manipulator_bt',
        executable='bt_executor',
        output='screen',
        parameters=[{
            'tree_file': LaunchConfiguration('tree_file'),
            'initial_mode': LaunchConfiguration('initial_mode'),
        }],
    )

    return LaunchDescription(args + [skills, bt])
