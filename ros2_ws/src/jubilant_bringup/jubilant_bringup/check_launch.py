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

"""launch から起動チェック（bringup_check）を遅らせて起動するための部品."""

from launch.actions import OpaqueFunction, TimerAction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def delayed_check(profile, delay_arg, **args):
    """
    起動チェック（bringup_check）を delay_arg 秒後に 1 回だけ起動する.

    args は {パラメータ名: launch の引数の名前}。名前の頭に ! を付けると true・false を逆にする。
    値はここで決めてから渡す（タイマーが発火したときに launch の設定を読まない）。
    """
    def make(context):
        params = {'profile': profile}
        for key, arg in args.items():
            text = LaunchConfiguration(arg.lstrip('!')).perform(context).strip()
            if key in ('hardware', 'camera'):
                params[key] = (text.lower() == 'true') != arg.startswith('!')
            else:
                params[key] = text
        delay = float(LaunchConfiguration(delay_arg).perform(context))
        node = Node(package='jubilant_bringup', executable='bringup_check', name='bringup_check',
                    parameters=[params], output='screen', emulate_tty=True)
        return [TimerAction(period=delay, actions=[node])]
    return OpaqueFunction(function=make)
