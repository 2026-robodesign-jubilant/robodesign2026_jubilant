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
起動したものがそろっているかを 1 回だけ確かめ、表にして終わるノード.

robot.launch.py・full.launch.py・sim_full.launch.py の最後に、少し遅らせて起動される。
launch は止めない（NG があっても表を出すだけ）。読むだけで、アームは動かさない。

  profile:=robot … コントローラ・/joint_states・move_group・関節の可動域、
                   （hardware:=true のとき）USB の待ち時間・D435 の USB、（camera:=true のとき）カメラの画像
  profile:=full  … スキルのサーバ・bt_executor・API キー・VOICEVOX・ArUco の検出・カードの有無・眠気
  profile:=sim   … コントローラ・/joint_states・move_group・関節の可動域・スキルのサーバ・bt_executor・
                   カードの有無・眠気（カメラ・Claude・VOICEVOX は代役なので見ない）

単体でも使える（動いているものを確かめ直す）:
  ros2 run jubilant_bringup bringup_check --ros-args -p profile:=full
"""

import glob
import os
import time
import unicodedata
import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree

from aruco_opencv_msgs.msg import ArucoDetection
from controller_manager_msgs.srv import ListControllers
from rcl_interfaces.srv import GetParameters
import rclpy
from rclpy.action import get_action_names_and_types
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, qos_profile_sensor_data, QoSProfile
from sensor_msgs.msg import CameraInfo, Image, JointState
from std_msgs.msg import Bool, Float32, String

GREEN, YELLOW, RED, CYAN, BOLD, RESET = (
    '\033[32m', '\033[33m', '\033[31m', '\033[36m', '\033[1m', '\033[0m')

CONTROLLERS = ('joint_state_controller', 'crane_x7_arm_controller', 'crane_x7_gripper_controller')
SKILLS = (
    'watch_pose', 'follow_marker', 'home_pose',
    'read_card', 'speak_card', 'say_stamp_start', 'say_stamp_done', 'say_no_field', 'say_lost',
    'find_stamp_field', 'take_stamp', 'stamp_card', 'return_stamp',
    'sleep_motion',
)
ENTER_CONTAINER = 'ホストで docker compose up -d main（.env を書き換えたあとはこれで作り直される）'


def pad(text, width):
    """全角を 2 桁として数えて、右を空白で埋める."""
    used = sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in text)
    return text + ' ' * max(0, width - used)


def rate_verdict(hz, expect):
    """期待の半分以上なら OK、0 より大きければ LOW、0 なら NG."""
    if hz >= 0.5 * expect:
        return 'OK'
    return 'LOW' if hz > 0 else 'NG'


def joint_limits(urdf):
    """URDF の文字列から、可動域のある関節の {名前: (下限, 上限)} を返す."""
    limits = {}
    for joint in ElementTree.fromstring(urdf).iter('joint'):
        limit = joint.find('limit')
        if joint.get('type') in ('revolute', 'prismatic') and limit is not None:
            limits[joint.get('name')] = (float(limit.get('lower', 0.0)),
                                         float(limit.get('upper', 0.0)))
    return limits


def usb_speeds(vendor, product_prefix, root='/sys/bus/usb/devices'):
    """/sys から、vendor と product の頭が合う USB 機器の速さ [Mbps] を返す."""
    speeds = []
    for path in glob.glob(os.path.join(root, '*')):
        try:
            with open(os.path.join(path, 'idVendor')) as f:
                v = f.read().strip()
            with open(os.path.join(path, 'idProduct')) as f:
                p = f.read().strip()
            if v != vendor or not p.startswith(product_prefix):
                continue
            with open(os.path.join(path, 'speed')) as f:
                speeds.append(float(f.read().strip()))
        except OSError:
            continue
    return speeds


def http_get(url, headers=None, timeout=5.0):
    """GET して (状態コード, エラーの文) を返す。つながらなければ (None, 理由)."""
    try:
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, None
    except urllib.error.HTTPError as e:
        return e.code, None
    except (urllib.error.URLError, OSError) as e:
        return None, str(getattr(e, 'reason', e))


class BringupCheck(Node):
    """起動したものを確かめて、表にする."""

    def __init__(self):
        super().__init__('bringup_check')
        self.declare_parameter('profile', 'robot')
        self.declare_parameter('hardware', True)
        self.declare_parameter('camera', True)
        self.declare_parameter('port_name', '/dev/ttyUSB0')
        self.declare_parameter('measure_sec', 4.0)
        self.profile = self.get_parameter('profile').value
        self.hardware = bool(self.get_parameter('hardware').value)
        self.camera = bool(self.get_parameter('camera').value)

        self.counts = {}
        self.last = {}
        self.urdf = None
        sensor = qos_profile_sensor_data
        self.count('/joint_states', JointState, sensor, keep=True)
        if self.profile == 'robot' and self.camera:
            self.count('/camera/infra1/image_rect_raw', Image, sensor)
            self.count('/camera/color/image_raw', Image, sensor)
            self.count('/camera/color/camera_info', CameraInfo, sensor, keep=True)
        if self.profile in ('full', 'sim'):
            self.count('bt/card_visible', Bool, sensor, keep=True)
            self.count('/drowsiness', Float32, sensor, keep=True)
            self.count('/sleep_state', String, sensor, keep=True)
        if self.profile == 'full':
            self.count('/aruco_detections', ArucoDetection, sensor)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, '/robot_description', self.on_urdf, latched)

    def count(self, topic, msg_type, qos, keep=False):
        """Topic の数を数える（keep なら最後の値も覚える）."""
        self.counts[topic] = 0

        def callback(msg, topic=topic):
            self.counts[topic] += 1
            if keep:
                self.last[topic] = msg
        self.create_subscription(msg_type, topic, callback, qos)

    def on_urdf(self, msg):
        self.urdf = msg.data

    def spin_for(self, sec):
        end = time.monotonic() + sec
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.05)

    def call(self, client, request, timeout=3.0):
        if not client.wait_for_service(timeout_sec=timeout):
            return None
        future = client.call_async(request)
        end = time.monotonic() + timeout
        while not future.done() and time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.05)
        return future.result() if future.done() else None

    def run(self):
        measure = float(self.get_parameter('measure_sec').value)
        self.get_logger().info(f'起動チェック中...（{measure:.0f} 秒間 topic を数える）')
        self.spin_for(1.0)  # 先に購読を張ってから数え始める
        self.counts = {k: 0 for k in self.counts}
        self.spin_for(measure)
        self.rates = {k: v / measure for k, v in self.counts.items()}

        rows = []
        if self.profile in ('robot', 'sim'):
            rows += self.check_arm()
        if self.profile == 'robot' and self.hardware:
            rows += self.check_usb()
        if self.profile == 'robot' and self.camera:
            rows += self.check_camera()
        if self.profile in ('full', 'sim'):
            rows += self.check_skills()
        if self.profile == 'full':
            rows += self.check_services()
        if self.profile in ('full', 'sim'):
            rows += self.check_sensors()
        self.print_table(rows)

    # --- robot ---

    def check_arm(self):
        rows = []
        client = self.create_client(ListControllers, '/controller_manager/list_controllers')
        res = self.call(client, ListControllers.Request())
        states = {c.name: c.state for c in res.controller} if res else {}
        for name in CONTROLLERS:
            state = states.get(name, '無し')
            rows.append(('OK' if state == 'active' else 'NG', f'コントローラ {name}', state,
                         '' if state == 'active' else
                         'robot.launch.py の端末のエラーを見る（USB・電源・latency_timer）'))
        hz = self.rates['/joint_states']
        verdict = rate_verdict(hz, 20.0)
        rows.append((verdict, '/joint_states', f'{hz:6.1f} Hz',
                     '' if verdict == 'OK' else 'コントローラが動いているか'))
        names = {n for n, _ in get_action_names_and_types(self)}
        ok = '/move_action' in names
        rows.append(('OK' if ok else 'NG', 'move_group（/move_action）', 'あり' if ok else '無し',
                     '' if ok else 'robot.launch.py の move_group が起動しているか'))
        rows.append(self.check_limits())
        return rows

    def check_limits(self):
        name = '関節が可動域の中'
        js = self.last.get('/joint_states')
        if self.urdf is None or js is None:
            return ('NG', name, '確かめられない', '/robot_description と /joint_states が来ているか')
        limits = joint_limits(self.urdf)
        outside = []
        for joint, pos in zip(js.name, js.position):
            if joint in limits:
                lower, upper = limits[joint]
                over = max(lower - pos, pos - upper)
                if over > 0.0:
                    outside.append(f'{joint} {pos * 57.2958:.2f}°（{over * 57.2958:.2f}° 外）')
        if outside:
            return ('NG', name, ', '.join(outside),
                    'MoveIt が計画しない。止めて、その関節を手で少し内側へ動かしてから起動し直す')
        return ('OK', name, f'{len(limits)} 関節とも中', '')

    def check_usb(self):
        rows = []
        port = os.path.basename(self.get_parameter('port_name').value)
        path = f'/sys/bus/usb-serial/devices/{port}/latency_timer'
        try:
            with open(path) as f:
                value = f.read().strip()
            ok = value == '1'
            rows.append(('OK' if ok else 'NG', f'USB の待ち時間（{port}）', f'{value} ms',
                         '' if ok else
                         f'ホストで echo 1 | sudo tee {path}（200 Hz に間に合わない）'))
        except OSError:
            rows.append(('NG', f'USB の待ち時間（{port}）', '見つからない',
                         'CRANE-X7 の USB が挿さっているか（ls /dev/ttyUSB*）'))
        speeds = usb_speeds('8086', '0b')
        if not speeds:
            rows.append(('NG', 'D435 の USB', '見つからない', 'D435 が挿さっているか'))
        else:
            ok = max(speeds) >= 5000
            rows.append(('OK' if ok else 'NG', 'D435 の USB', f'{max(speeds):.0f} Mbps',
                         '' if ok else 'USB 3 のポートに、USB 3 のケーブルで直接挿す（USB 2 だと画像が来ない）'))
        return rows

    def check_camera(self):
        rows = []
        for name, topic, hint in (
                ('IR の画像（ArUco 用）', '/camera/infra1/image_rect_raw', 'D435 の USB・ドライバのエラー'),
                ('カラーの画像（ocr・stamp 用）', '/camera/color/image_raw', 'D435 の USB・ドライバのエラー')):
            hz = self.rates[topic]
            verdict = rate_verdict(hz, 30.0)
            rows.append((verdict, name, f'{hz:6.1f} Hz', '' if verdict == 'OK' else hint))
        req = GetParameters.Request(names=['depth_module.emitter_enabled'])
        res = self.call(self.create_client(GetParameters, '/camera/get_parameters'), req)
        if res and res.values:
            value = res.values[0].integer_value
            ok = value == 0
            rows.append(('OK' if ok else 'NG', 'IR プロジェクタ', '消えている' if ok else '点いている',
                         '' if ok else 'config/realsense.yaml が渡っているか（点いていると ArUco が見えにくい）'))
        else:
            rows.append(('NG', 'IR プロジェクタ', '確かめられない', '/camera ノードが動いているか'))
        info = self.last.get('/camera/color/camera_info')
        if info is None:
            rows.append(('NG', 'カラーの解像度', '確かめられない', 'カラーの camera_info が来ているか'))
        else:
            ok = info.width >= 1280
            rows.append(('OK' if ok else 'LOW', 'カラーの解像度', f'{info.width}x{info.height}',
                         '' if ok else 'ocr は 1280x720 を前提にしている（文字が小さいと読みにくい）'))
        return rows

    # --- full / sim ---

    def check_skills(self):
        names = {n.lstrip('/') for n, _ in get_action_names_and_types(self)}
        missing = [s for s in SKILLS if s not in names]
        rows = [('OK' if not missing else 'NG', 'スキルのサーバ',
                 f'{len(SKILLS) - len(missing)}/{len(SKILLS)}' +
                 (f'（無い: {", ".join(missing)}）' if missing else ''),
                 '' if not missing else 'その launch の端末のエラーを見る')]
        ok = 'bt_executor' in self.get_node_names()
        rows.append(('OK' if ok else 'NG', 'bt_executor', '動いている' if ok else '無い',
                     '' if ok else 'bt_delay 秒後に起動する（それより前に確かめていないか）'))
        return rows

    def check_services(self):
        rows = []
        key = os.environ.get('ANTHROPIC_API_KEY', '')
        if not key:
            rows.append(('NG', 'Claude の API キー', '入っていない',
                         '.env に ANTHROPIC_API_KEY= を書き、' + ENTER_CONTAINER))
        else:
            status, error = http_get('https://api.anthropic.com/v1/models?limit=1',
                                     {'x-api-key': key, 'anthropic-version': '2023-06-01'})
            if status == 200:
                rows.append(('OK', 'Claude の API キー', '有効', ''))
            elif status in (401, 403):
                rows.append(('NG', 'Claude の API キー', f'使えない（{status}）',
                             '.env のキーを確かめ、' + ENTER_CONTAINER))
            else:
                rows.append(('LOW', 'Claude の API キー', f'確かめられない（{status or error}）',
                             'インターネットにつながっているか'))
        url = os.environ.get('VOICEVOX_URL', 'http://localhost:50021').rstrip('/')
        status, error = http_get(url + '/version', timeout=3.0)
        ok = status == 200
        detail = '応答あり' if ok else f'応答なし（{error or status}）'
        rows.append(('OK' if ok else 'NG', 'VOICEVOX', detail,
                     '' if ok else 'ホストで docker compose up -d voicevox（デスクトップ版の VOICEVOX は閉じる）'))
        return rows

    def check_sensors(self):
        rows = []
        if self.profile == 'full':
            hz = self.rates['/aruco_detections']
            verdict = rate_verdict(hz, 10.0)
            rows.append((verdict, 'ArUco の検出', f'{hz:6.1f} Hz',
                         '' if verdict == 'OK' else 'IR の画像が来ているか（robot.launch.py の確認の表）'))
        hz = self.rates['bt/card_visible']
        verdict = rate_verdict(hz, 2.0)
        card = self.last.get('bt/card_visible')
        rows.append((verdict, 'カードの有無（bt/card_visible）',
                     f'{hz:6.1f} Hz' + (f'、今は {"ある" if card.data else "無い"}' if card else ''),
                     '' if verdict == 'OK' else 'stamp の card_target_publisher（カラーの画像）が動いているか'))
        hz = self.rates['/drowsiness']
        verdict = rate_verdict(hz, 20.0)
        value = self.last.get('/drowsiness')
        rows.append((verdict, '眠気（/drowsiness）',
                     f'{hz:6.1f} Hz' + (f'、今は {value.data:.2f}' if value else ''),
                     '' if verdict == 'OK' else 'sleep-model の drowsiness_node が動いているか'))
        state = self.last.get('/sleep_state')
        rows.append(('INFO', '眠気の状態（/sleep_state）', state.data if state else '来ていない',
                     'asleep なら、カードが無いとすぐ眠気モーションに入る（手を振ると起きる）'
                     if state and state.data == 'asleep' else ''))
        return rows

    def print_table(self, rows):
        mark = {'OK': f'{GREEN}✔ OK  {RESET}', 'LOW': f'{YELLOW}▲ LOW {RESET}',
                'NG': f'{RED}✘ NG  {RESET}', 'INFO': f'{CYAN}ℹ INFO{RESET}'}
        judged = [r for r in rows if r[0] != 'INFO']
        n_ok = sum(r[0] == 'OK' for r in judged)
        bar = '=' * 76
        lines = ['', bar, f'{BOLD} 起動チェック（{self.profile}）{RESET}', bar]
        for verdict, name, detail, hint in rows:
            lines.append(f' {mark[verdict]}  {pad(name, 34)} {detail}')
            if hint:
                lines.append(f'           → {hint}')
        lines.append(bar)
        color = GREEN if n_ok == len(judged) else RED
        lines.append(f'{color}{BOLD} {n_ok}/{len(judged)} 項目 OK'
                     f'{"" if n_ok == len(judged) else " — NG・LOW の項目を確かめてください"}{RESET}')
        lines.append(bar)
        print('\n'.join(lines), flush=True)


def main(args=None):
    rclpy.init(args=args)
    node = BringupCheck()
    try:
        node.run()
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
