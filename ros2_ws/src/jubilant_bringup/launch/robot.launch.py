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
ロボット（ros2_control）・MoveIt（move_group）・D435 を起動する.

crane_x7_examples の demo.launch.py と同じ部品を使うが、D435 は IR（infra1）を出し、
IR プロジェクタを消して起動する。demo.launch.py は realsense の設定を固定で渡すので使わない。

  ros2 launch jubilant_bringup robot.launch.py port_name:=/dev/ttyUSB0

カメラの topic:
  /camera/infra1/image_rect_raw  IR（ArUco 用。画角が広い）
  /camera/color/image_raw        カラー
カメラの取り付け（camera_link まで）は URDF（use_d435）が、そこから先の光学座標系
（camera_infra1_optical_frame など）はカメラのドライバが TF で出す。
"""

from ament_index_python.packages import get_package_share_directory
from jubilant_bringup.check_launch import delayed_check
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    share = get_package_share_directory('jubilant_bringup')
    args = [
        DeclareLaunchArgument(
            'port_name', default_value='/dev/ttyUSB0',
            description='CRANE-X7 のシリアルポート。'),
        DeclareLaunchArgument(
            'use_mock_components', default_value='false',
            description='true でロボット無し（模擬ハードウェア）。'),
        DeclareLaunchArgument(
            'use_camera', default_value='true',
            description='D435 のドライバを起動する。'),
        DeclareLaunchArgument(
            'infra_profile', default_value='1280,720,30',
            description='IR の 幅,高さ,fps。'),
        # 既定の camera_example.rviz はカメラ表示で RViz が固まるので、aruco_follower のものを使う
        DeclareLaunchArgument(
            'rviz_config',
            default_value=get_package_share_directory('crane_x7_aruco_pick')
            + '/config/pick.rviz',
            description='RViz の設定ファイル。'),
        DeclareLaunchArgument(
            'check_delay', default_value='15.0',
            description='起動チェック（コントローラ・USB・関節・カメラ）の表を出すまでの時間 [s]。'),
    ]

    robot_args = {
        'port_name': LaunchConfiguration('port_name'),
        'use_mock_components': LaunchConfiguration('use_mock_components'),
        'use_d435': 'true',
    }.items()
    move_group = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('crane_x7_moveit_config'),
            '/launch/run_move_group.launch.py']),
        launch_arguments=robot_args,
    )
    control = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('crane_x7_control'),
            '/launch/crane_x7_control.launch.py']),
        launch_arguments=robot_args,
    )

    camera = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('realsense2_camera'), '/launch/rs_launch.py']),
        condition=IfCondition(LaunchConfiguration('use_camera')),
        launch_arguments={
            'camera_namespace': '',
            'device_type': 'd435',
            'enable_infra1': 'true',
            'depth_module.infra_profile': LaunchConfiguration('infra_profile'),
            # IR は深度のモジュールから出るが、深度そのものは使わない
            'enable_depth': 'false',
            # カラーは OCR などが使う
            'enable_color': 'true',
            # IR プロジェクタを消す（rs_launch.py の引数に無いので設定ファイルで渡す）
            'config_file': share + '/config/realsense.yaml',
        }.items(),
    )

    # 少し待ってから、起動したものがそろっているかを表にする（NG でも launch は止めない）
    check = delayed_check('robot', 'check_delay', port_name='port_name', camera='use_camera',
                          hardware='!use_mock_components')

    return LaunchDescription(args + [move_group, control, camera, check])
