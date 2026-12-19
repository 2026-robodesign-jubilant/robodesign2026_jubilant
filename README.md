# robodesign2026_jubilant

CRANE-X7 + RealSense D435 / ROS 2 Jazzy / Docker

チームのワークスペースを組み立てるリポジトリ。各機能は別のリポジトリで開発し、ここでは
**どのリポジトリのどのバージョンを使うか**（`team.repos`）、実行環境（Docker）、
それらをまとめて起動する launch・パラメータ・BT の木（`ros2_ws/src/jubilant_bringup`）だけを持つ。

| リポジトリ | 役割 |
|---|---|
| [aruco_follower](https://github.com/2026-robodesign-jubilant/aruco_follower) | ArUco マーカの認識と追従 |
| [manipulator_BehaviorTreeController](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController) | BT で各スキルを組み合わせて動かす |
| [crane_x7_ros](https://github.com/rt-net/crane_x7_ros) / [crane_x7_description](https://github.com/rt-net/crane_x7_description) | CRANE-X7 本体（RT 社） |

## セットアップ（初回のみ）

```bash
vcs import ros2_ws/src/external < team.repos
docker compose build base && docker compose build main
```

取り込んだリポジトリは `ros2_ws/src/external/` に入る（`.gitignore` 済み）。このリポジトリが管理する
`ros2_ws/src/jubilant_bringup` と分けるため。各リポジトリの中で普段どおりブランチを切り、commit・push する
（このリポジトリには入らない）。colcon は `ros2_ws/src` の下を深くまで探すので、ビルドの手順は変わらない。

**`ros2_ws/src` の直下に取り込んでいた人へ**（2026-12-19 に `external/` へ移した）: 直下に残ったままだと、
同じパッケージが 2 つになり colcon が `Duplicate package names` で止まる。移してから、前のビルドを消す
（`--symlink-install` のリンクが前の場所を指しているため）。

```bash
mkdir -p ros2_ws/src/external
mv ros2_ws/src/{aruco_follower,manipulator_BehaviorTreeController,crane_x7_ros,crane_x7_description} ros2_ws/src/external/
vcs import ros2_ws/src/external < team.repos   # 新しく足したリポジトリ（ocr・stamp・crane-x7-sleep-model）を取り込む
# version が main のもの（aruco_follower・manipulator_BehaviorTreeController）は、前からあると import では進まないので pull する
vcs pull ros2_ws/src/external/aruco_follower ros2_ws/src/external/manipulator_BehaviorTreeController
# コンテナの中で: rm -rf /workspace/build /workspace/install（ボリュームの中身を消す）
```

**取り込んだリポジトリの中にある `.repos`（aruco_follower の `main.repos` など）は使わない。**
単体で開発するためのもので、ここで使うと crane_x7 が二重に入り、colcon が
`Duplicate package names` で止まる。crane_x7 のバージョンは `team.repos` で1回だけ固定する。

### CycloneDDS のカーネル設定について

CycloneDDS が要求する大きなソケットバッファ（下限 10MB）を確保するためのカーネル設定は、
**コンテナ起動時に `docker/entrypoint.sh` が自動で適用する**ので手動設定は不要。

未適用だと画像トピックが購読側に届かないだけでなく、ノード生成自体が
`rmw_create_node: failed to create domain` で失敗する。

- 設定値: `docker/99-cyclonedds.conf`（イメージ内の `/etc/sysctl.d/` に配置される）
- CycloneDDS 本体の設定: `docker/cyclonedds.xml` を `CYCLONEDDS_URI` 経由で読み込む

`privileged: true` + `network_mode: host` のため、コンテナからホストのカーネル設定を
書き換えている。適用に失敗した場合は起動時に警告が出るので `docker logs jubilant_env` を確認。

確認:

```bash
sysctl net.core.rmem_max    # 2147483647 になっていれば OK
```

## 起動

```bash
xhost +local:docker
docker compose up -d main
docker compose exec main bash          # 端末を増やすときも同じコマンド
```

`ROS_DOMAIN_ID` の既定は 150。同じネットワークで他の ROS 2 と混ざるときは、
`ROS_DOMAIN_ID=151 docker compose up -d main` のように起動時に変える。

## ワークスペースのビルド（コンテナ内）

```bash
rosdep update
cd /workspace/src && rosdep install -r -y -i --from-paths .
cd /workspace && colcon build --symlink-install
source /workspace/install/setup.bash
```

`rosdep install` で入るものはコンテナを作り直すと消える。毎回入るものがあれば
`docker/Dockerfile_main` に足す。

`build` / `install` / `log` は名前つきボリュームに置いているので、コンテナを作り直しても残る。
消したいときは `docker compose down -v`。

## 動かす（コンテナ内）

起動の設定は `ros2_ws/src/jubilant_bringup`（このリポジトリで管理するパッケージ）にある。

| launch | 起動するもの |
|---|---|
| `robot.launch.py` | ロボット（ros2_control）・MoveIt（move_group）・D435。D435 は IR（infra1）を出し、IR プロジェクタを消す |
| `aruco.launch.py` | aruco_follower のスキル（`arm_skill_server`、ArUco 検出、`card_tf`）と BT（木 `trees/aruco_follow.xml`） |
| `sim_aruco.launch.py` | ロボット・カメラ無しで、`aruco.launch.py` と同じ木を試す（模擬ハードウェアと偽のカード） |

### カード（四隅マーカ 4 個）の中心へ正対する

読むカードは ocr リポジトリの `ocr_recognizer/test_docs/card/corner0.pdf`（ArUco `DICT_4X4_50`、ID 1〜4、30 mm）。
4 個のマーカがすべて見えている前提で、カメラ（D435 の IR）の光軸をカードの中心へ向ける。

```bash
# 端末 1: ロボットと D435
ros2 launch jubilant_bringup robot.launch.py port_name:=/dev/ttyUSB0
# 端末 2: スキルと BT
ros2 launch jubilant_bringup aruco.launch.py
# 端末 3: 切り替える
ros2 topic pub -1 /bt/mode std_msgs/msg/String "{data: follow}"   # 待機姿勢からカードを探して正対する
ros2 topic pub -1 /bt/mode std_msgs/msg/String "{data: home}"     # home へ戻る
```

ロボット無しで試す（偽のカードは引数で傾けられる）:

```bash
ros2 launch jubilant_bringup sim_aruco.launch.py card_roll_deg:=20 card_yaw_deg:=30
ros2 topic pub -1 /bt/mode std_msgs/msg/String "{data: follow}"
```

実機で最初に確かめること（D435 の IR の設定）:

```bash
ros2 topic hz /camera/infra1/image_rect_raw              # IR が出ている
ros2 param get /camera depth_module.emitter_enabled       # 0（IR プロジェクタが消えている）
ros2 run tf2_ros tf2_echo camera_infra1_optical_frame card_center   # カードが見えているとき、x と y がほぼ 0
```

仕組み（カードの中心の求め方、カメラで狙う設定）は
[aruco_follower の README](https://github.com/2026-robodesign-jubilant/aruco_follower#カード四隅マーカ-4-個の中心へ正対する) を参照。

## 取り込むリポジトリを更新する

全リポジトリをまとめて最新にする:

```bash
vcs pull ros2_ws/src/external
```

全リポジトリの状態をまとめて見る:

```bash
vcs status ros2_ws/src/external
```

動作を確認した組み合わせができたら、`team.repos` の `version` を各リポジトリのタグかコミットに
書き換えて PR を出す。いまの組み合わせは次のコマンドで書き出せる:

```bash
vcs export --exact ros2_ws/src/external
```
