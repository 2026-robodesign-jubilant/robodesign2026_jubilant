# robodesign2026_jubilant

CRANE-X7 + RealSense D435 / ROS 2 Jazzy / Docker

チームのワークスペースを組み立てるリポジトリ。各機能は別のリポジトリで開発し、ここでは
**どのリポジトリのどのバージョンを使うか**（`team.repos`）と、実行環境（Docker）だけを持つ。

| リポジトリ | 役割 |
|---|---|
| [aruco_follower](https://github.com/2026-robodesign-jubilant/aruco_follower) | ArUco マーカの認識と追従 |
| [manipulator_BehaviorTreeController](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController) | BT で各スキルを組み合わせて動かす |
| [crane_x7_ros](https://github.com/rt-net/crane_x7_ros) / [crane_x7_description](https://github.com/rt-net/crane_x7_description) | CRANE-X7 本体（RT 社） |

## セットアップ（初回のみ）

```bash
vcs import ros2_ws/src < team.repos
docker compose build base && docker compose build main
```

`ros2_ws/src` に取り込んだリポジトリは `.gitignore` 済み。各リポジトリの中で普段どおり
ブランチを切り、commit・push する（このリポジトリには入らない）。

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

ロボット無しで BT を試す:

```bash
ros2 launch manipulator_bt_mocks mock_demo.launch.py
```

実機で ArUco マーカを追従する手順は
[aruco_follower の README](https://github.com/2026-robodesign-jubilant/aruco_follower#実行コンテナ内) を参照。

## 取り込むリポジトリを更新する

全リポジトリをまとめて最新にする:

```bash
vcs pull ros2_ws/src
```

全リポジトリの状態をまとめて見る:

```bash
vcs status ros2_ws/src
```

動作を確認した組み合わせができたら、`team.repos` の `version` を各リポジトリのタグかコミットに
書き換えて PR を出す。いまの組み合わせは次のコマンドで書き出せる:

```bash
vcs export --exact ros2_ws/src
```
