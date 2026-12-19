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
シミュレーションで、カメラと Claude・VOICEVOX を使う部分の代役をするノード（sim_full.launch.py が起動する）.

本物と同じ名前・型で、決まった時間だけ待って結果を返す。料金も音も出ない。

  ocr の代役      … スキル read_card・speak_card・say_<名前>（RunSkill）
  stamp の代役    … アクション find_field（stamp_skill_msgs/FindField）。
                    見つけたら TF base_link → target_0 を出し続ける
                    （stamp の hold_target と同じく base_link の子）。
                    stamp_bt_skills.py の find_stamp_field から呼ばれる
  カメラの代役    … bt/card_visible・bt/card_toward_robot（std_msgs/Bool）を 0.5 秒ごとに流す

動きはパラメータで変えられる（実行中に ros2 param set で変えてよい）:
  card_present … カードが置いてあるか（bt/card_visible と bt/card_toward_robot の値）
  read_ok      … read_card が成功するか
  field_found  … find_field が押印欄を見つけるか
"""

import time

from geometry_msgs.msg import Point, TransformStamped
from manipulator_bt_py import SkillServer
import rclpy
from rclpy.action import ActionServer, CancelResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from stamp_skill_msgs.action import FindField
from std_msgs.msg import Bool
from tf2_ros import TransformBroadcaster

PHRASES = ('stamp_start', 'stamp_done', 'no_field', 'lost')


class SimStandIns(Node):
    """カメラと Claude・VOICEVOX を使う部分の代役."""

    def __init__(self):
        super().__init__('sim_stand_ins')
        self.declare_parameter('card_present', False)
        self.declare_parameter('read_ok', True)
        self.declare_parameter('field_found', True)
        self.declare_parameter('read_sec', 3.0)
        self.declare_parameter('speak_sec', 3.0)
        self.declare_parameter('say_sec', 1.0)
        self.declare_parameter('find_sec', 2.0)
        # 押印欄の位置（base_link 基準 [m]）。偽のカードの上に置く
        self.declare_parameter('target_xyz', [0.30, 0.08, 0.05])

        self.visible = self.create_publisher(Bool, 'bt/card_visible', 10)
        self.toward = self.create_publisher(Bool, 'bt/card_toward_robot', 10)
        self.create_timer(0.5, self.publish_card)
        self.tf = TransformBroadcaster(self)
        self.target = None     # 見つけた押印欄（base_link 基準 [m]）
        self.create_timer(0.1, self.publish_target)

        self.skills = [
            SkillServer(self, 'read_card', self.read_card, lambda: None),
            SkillServer(self, 'speak_card',
                        lambda c: self.wait(c, 'speak_card', 'speak_sec'), lambda: None),
        ]
        for name in PHRASES:
            self.skills.append(SkillServer(
                self, f'say_{name}',
                lambda c, n=name: self.wait(c, f'say_{n}', 'say_sec'), lambda: None))
        self.find = ActionServer(
            self, FindField, 'find_field', self.find_field,
            cancel_callback=lambda _: CancelResponse.ACCEPT,
            callback_group=ReentrantCallbackGroup())
        self.get_logger().info('代役: read_card・speak_card・say_*・find_field・bt/card_*')

    def value(self, name):
        return self.get_parameter(name).value

    def publish_card(self):
        present = bool(self.value('card_present'))
        self.visible.publish(Bool(data=present))
        self.toward.publish(Bool(data=present))

    def publish_target(self):
        if self.target is None:
            return
        t = TransformStamped()
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'base_link'
        t.child_frame_id = 'target_0'
        x, y, z = self.target
        t.transform.translation.x, t.transform.translation.y, t.transform.translation.z = x, y, z
        t.transform.rotation.w = 1.0
        self.tf.sendTransform(t)

    def wait(self, context, name, sec_param):
        """sec_param 秒待って成功。途中で取り消されたら失敗."""
        self.get_logger().info(f'[代役] {name} 開始')
        deadline = time.monotonic() + self.value(sec_param)
        while time.monotonic() < deadline:
            if context.canceled():
                self.get_logger().info(f'[代役] {name} 取り消し')
                return False
            time.sleep(0.05)
        self.get_logger().info(f'[代役] {name} 終了')
        return True

    def read_card(self, context):
        if not self.wait(context, 'read_card', 'read_sec'):
            return False
        if not self.value('read_ok'):
            self.get_logger().info('[代役] read_card は読めなかったことにする')
            return False
        return True

    def find_field(self, goal_handle):
        self.get_logger().info('[代役] find_field 開始')
        deadline = time.monotonic() + self.value('find_sec')
        result = FindField.Result()
        while time.monotonic() < deadline:
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                return result
            time.sleep(0.05)
        if not self.value('field_found'):
            result.message = '押印欄が無い（代役）'
            goal_handle.abort()
            return result
        x, y, z = (float(v) for v in self.value('target_xyz'))
        self.target = (x, y, z)
        result.target_frame = 'target_0'
        result.position = Point(x=x, y=y, z=z)
        result.label = 'stand-in'
        result.message = '見つけた（代役）'
        goal_handle.succeed()
        self.get_logger().info('[代役] find_field 終了')
        return result


def main(args=None):
    rclpy.init(args=args)
    node = SimStandIns()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
