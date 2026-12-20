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
全員のスキルと BT を起動し、全体の木（trees/full_flow.xml）を動かす（実機）.

先に別の端末で robot.launch.py を起動しておく（ロボット・move_group・D435）。
aruco.launch.py と同時に起動しないこと（arm_skill_server と bt_executor が 2 つになる）。
ANTHROPIC_API_KEY を環境変数で渡し、VOICEVOX ENGINE を起動しておく（ocr・stamp が使う）。

  ros2 launch jubilant_bringup full.launch.py camera_model_confirmed:=true

  アーム   … aruco_follower の arm_skill_server（IR で ArUco を見て card_center に正対する）
  OCR      … ocr_skills の skill_server（カラー画像を読む）
  はんこ   … stamp の stamp_skills.launch.py（カラー画像で押印欄を探す。bt/card_visible・bt/card_toward_robot も出す）
  眠気     … crane-x7-sleep-model の sleep_model.launch.py（/drowsiness と sleep_motion。手振りはカラー画像）
  BT       … bt_inputs（/drowsiness → bt/drowsiness）と bt_executor
"""

from ament_index_python.packages import get_package_share_directory
from jubilant_bringup.check_launch import delayed_check
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

CARD_MARKER_SIZE = '0.030'
IR_TOPIC = '/camera/infra1/image_rect_raw'
IR_FRAME = 'camera_infra1_optical_frame'
COLOR_TOPIC = '/camera/color/image_raw'
COLOR_INFO_TOPIC = '/camera/color/camera_info'
# aruco_follower の待機姿勢（arm_skill_server の watch_pose）。はんこを押したあともここへ戻す
WATCH_POSE = '[0.0, 90.0, 0.0, -160.0, 0.0, -50.0, 90.0]'


def generate_launch_description():
    share = get_package_share_directory('jubilant_bringup')
    args = [
        DeclareLaunchArgument(
            'tree_file', default_value=share + '/trees/full_flow.xml', description='実行する木。'),
        DeclareLaunchArgument(
            'hover_offset', default_value='0.25', description='カードからカメラまでの距離 [m]。'),
        DeclareLaunchArgument(
            'velocity_scale', default_value='0.2', description='アームの速さ（最大に対する割合）。'),
        DeclareLaunchArgument(
            'paper_z', default_value='0.0', description='カードの表面の高さ（base_link 基準 [m]）。'),
        DeclareLaunchArgument(
            'use_stand', default_value='true',
            description='はんこを置き場から取って、押したあと戻すか（stamp の take_stamp・return_stamp）。'
                        'false なら はんこは人が手に持たせたまま'),
        DeclareLaunchArgument(
            'camera_model_confirmed', default_value='false',
            description='眠気モーション: 先端の衝突モデルが実物と合っていると確かめたか（false なら動かない）。'),
        DeclareLaunchArgument(
            'add_floor', default_value='false',
            description='眠気モーションの床を、共有の move_group に足すか（はんこを紙に押す動きと干渉するため既定は false）。'),
        DeclareLaunchArgument(
            'add_tip_boxes', default_value='false',
            description='眠気モーションの先端の箱を、共有の move_group に足すか'
                        '（true だと aruco_follower の待機姿勢で上腕と重なり、どの計画も通らない）。'),
        DeclareLaunchArgument(
            'bt_delay', default_value='10.0',
            description='BT の起動を遅らせる時間 [s]（スキルのサーバが立ち上がるまで）。'),
        DeclareLaunchArgument(
            'check_delay', default_value='20.0',
            description='起動チェック（スキル・API キー・VOICEVOX・センサ・眠気）の表を出すまでの時間 [s]。'),
    ]

    arm = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('crane_x7_aruco_pick'),
            '/launch/arm_skill_server.launch.py']),
        launch_arguments={  # aruco.launch.py と同じ
            'cam_base_topic': IR_TOPIC,
            'marker_size': CARD_MARKER_SIZE,
            'use_card': 'true',
            'card_reference_frame': IR_FRAME,
            'marker_frame': 'card_center',
            'view_link': IR_FRAME,
            'approach_yaw': '90.0',
            'hover_offset': LaunchConfiguration('hover_offset'),
            'velocity_scale': LaunchConfiguration('velocity_scale'),
        }.items(),
    )

    ocr = Node(
        package='ocr_skills',
        executable='skill_server',
        output='screen',
        parameters=[{'image_topic': COLOR_TOPIC}],
    )

    stamp = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('crane_x7_stamp'),
            '/launch/stamp_skills.launch.py']),
        launch_arguments={
            'publish_mount': 'false',               # カメラの TF は URDF とドライバが出す
            'image_topic': COLOR_TOPIC,
            'camera_info_topic': COLOR_INFO_TOPIC,
            # card_center は aruco_follower の card_tf（IR）が出す。stamp の card_center・card_view は出さない
            'center_frame': '',
            'paper_z': LaunchConfiguration('paper_z'),
            'use_stand': LaunchConfiguration('use_stand'),
            'init_pose': WATCH_POSE,
        }.items(),
    )

    sleep = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('arm_control'),
            '/launch/sleep_model.launch.py']),
        launch_arguments={
            'wave_camera': 'external',
            'wave_image_topic': COLOR_TOPIC,
            'camera_model_confirmed': LaunchConfiguration('camera_model_confirmed'),
            'add_floor': LaunchConfiguration('add_floor'),
            'add_tip_boxes': LaunchConfiguration('add_tip_boxes'),
        }.items(),
    )

    inputs = Node(package='jubilant_bringup', executable='bt_inputs', output='screen')

    bt = Node(
        package='manipulator_bt',
        executable='bt_executor',
        output='screen',
        parameters=[{
            'tree_file': LaunchConfiguration('tree_file'),
            'bool_inputs': ['card_visible', 'card_toward_robot'],
            'float_inputs': ['drowsiness'],
        }],
    )

    return LaunchDescription(args + [
        arm, ocr, stamp, sleep, inputs,
        TimerAction(period=LaunchConfiguration('bt_delay'), actions=[bt]),
        # 少し待ってから、起動したものがそろっているかを表にする（NG でも launch は止めない）
        delayed_check('full', 'check_delay'),
    ])
