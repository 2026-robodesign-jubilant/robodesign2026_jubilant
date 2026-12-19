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
各リポジトリの topic を、bt_executor が読める形（bt/<名前>）に移すノード.

bt_executor の float_inputs は std_msgs/Float64 しか読まない。
crane-x7-sleep-model の /drowsiness は std_msgs/Float32 なので、ここで Float64 にして bt/drowsiness に流す。
木では {drowsiness} として読める（bt_executor の float_inputs に drowsiness を入れる）。
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Float64


class BtInputs(Node):
    """/drowsiness（Float32）を bt/drowsiness（Float64）へ移す."""

    def __init__(self):
        super().__init__('bt_inputs')
        self.drowsiness = self.create_publisher(Float64, 'bt/drowsiness', 10)
        self.create_subscription(Float32, '/drowsiness', self.on_drowsiness, 10)

    def on_drowsiness(self, msg):
        self.drowsiness.publish(Float64(data=float(msg.data)))


def main(args=None):
    rclpy.init(args=args)
    node = BtInputs()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
