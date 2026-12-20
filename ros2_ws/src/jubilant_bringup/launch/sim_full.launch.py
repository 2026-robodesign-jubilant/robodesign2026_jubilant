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
ロボットもカメラも無しで、全体の木（trees/full_flow.xml）を試す.

模擬ハードウェア・move_group・偽のカード・アームのスキル（aruco_follower）・はんこのスキル（stamp）・
眠気（crane-x7-sleep-model）・BT を起動する。カメラと Claude・VOICEVOX を使う部分は代役（sim_stand_ins）が受け持つ:
read_card・speak_card・say_*・find_field と、bt/card_visible・bt/card_toward_robot。
robot.launch.py や full.launch.py と同時に起動しないこと。

  ros2 launch jubilant_bringup sim_full.launch.py
  ros2 param set /sim_stand_ins card_present true    # カードを置く
  ros2 param set /sim_stand_ins card_present false   # カードを取り除く
  ros2 topic pub -r 10 /wake std_msgs/msg/Empty "{}" # 手振りの代わりに起こす
"""

from ament_index_python.packages import get_package_share_directory
from jubilant_bringup.check_launch import delayed_check
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node

# aruco_follower の待機姿勢（arm_skill_server の watch_pose）。はんこを押したあともここへ戻す
WATCH_POSE = '[0.0, 90.0, 0.0, -160.0, 0.0, -50.0, 90.0]'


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
            'use_stand', default_value='true',
            description='はんこを置き場から取って、押したあと戻すか（stamp の take_stamp・return_stamp）。'
                        'false なら はんこは人が手に持たせたまま'),
        DeclareLaunchArgument(
            'k_up', default_value='0.1',
            description='眠くなる速さ（drowsiness_node。本番の既定は 0.03）。'),
        DeclareLaunchArgument(
            'add_floor', default_value='true',
            description='眠気モーションの床を、共有の move_group に足すか。'),
        DeclareLaunchArgument(
            'add_tip_boxes', default_value='false',
            description='眠気モーションの先端の箱を、共有の move_group に足すか'
                        '（true だと aruco_follower の待機姿勢で上腕と重なり、どの計画も通らない）。'),
        DeclareLaunchArgument(
            'bt_delay', default_value='20.0',
            description='BT の起動を遅らせる時間 [s]（スキルのサーバが立ち上がるまで）。'),
        DeclareLaunchArgument(
            'check_delay', default_value='35.0',
            description='起動チェック（コントローラ・スキル・センサ・眠気）の表を出すまでの時間 [s]。'),
    ]
    card_z = LaunchConfiguration('card_z')

    arm = IncludeLaunchDescription(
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
            ('use_rviz', 'false'),
        ],
    )

    stamp = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('crane_x7_stamp'),
            '/launch/stamp_skills.launch.py']),
        launch_arguments={
            'use_camera': 'false',          # find_field は代役
            'paper_z': card_z,
            'fake_contact_sec': '1.0',      # 模擬の腕には力が無いので、1 秒で当たったことにする
            'use_gripper': 'false',
            'use_stand': LaunchConfiguration('use_stand'),
            'init_pose': WATCH_POSE,
        }.items(),
    )

    sleep = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('arm_control'),
            '/launch/sleep_model.launch.py']),
        launch_arguments={
            'wave': 'false',
            'k_up': LaunchConfiguration('k_up'),
            'hardware_plugin': 'mock_components/GenericSystem',
            'camera_model_confirmed': 'true',
            'add_floor': LaunchConfiguration('add_floor'),
            'add_tip_boxes': LaunchConfiguration('add_tip_boxes'),
        }.items(),
    )

    stand_ins = Node(
        package='jubilant_bringup',
        executable='sim_stand_ins',
        output='screen',
        parameters=[{'target_xyz': PythonExpression([
            '[', LaunchConfiguration('card_x'), ', ', LaunchConfiguration('card_y'), ' + 0.03, ',
            card_z, ']'])}],
    )

    inputs = Node(package='jubilant_bringup', executable='bt_inputs', output='screen')

    bt = Node(
        package='manipulator_bt',
        executable='bt_executor',
        output='screen',
        parameters=[{
            'tree_file': share + '/trees/full_flow.xml',
            'bool_inputs': ['card_visible', 'card_toward_robot'],
            'float_inputs': ['drowsiness'],
            'groot_port': 0,
        }],
    )

    return LaunchDescription(args + [
        arm,
        stamp,
        sleep,
        stand_ins,
        inputs,
        TimerAction(period=LaunchConfiguration('bt_delay'), actions=[bt]),
        # 少し待ってから、起動したものがそろっているかを表にする（NG でも launch は止めない）
        delayed_check('sim', 'check_delay'),
    ])
