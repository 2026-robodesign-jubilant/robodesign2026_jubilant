# robodesign2026_jubilant

CRANE-X7 + RealSense D435 / ROS 2 Jazzy / Docker

ロボット設計製作論 2026 チーム Jubilant の、チームのワークスペースを組み立てるリポジトリ。各機能は別のリポジトリで開発し、ここでは
**どのリポジトリのどのバージョンを使うか**（`team.repos`）、実行環境（Docker）、
それらをまとめて起動する launch・パラメータ・BT の木（`ros2_ws/src/jubilant_bringup`）だけを持つ。

作っているのは、机の上で人を手伝うデスクライト型のロボット。CRANE-X7 の先端に D435 とライトを付け、
四隅に ArUco マーカを印刷した紙（カード）を置くと、正対して読み、日本語で読み上げ、押印欄があればはんこを押す。
カードが無い間はだんだん眠くなり、手を振ると起きる。

| リポジトリ | 役割 |
|---|---|
| [aruco_follower](https://github.com/2026-robodesign-jubilant/aruco_follower) | ArUco マーカの認識と追従 |
| [manipulator_BehaviorTreeController](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController) | BT で各スキルを組み合わせて動かす |
| [ocr](https://github.com/2026-robodesign-jubilant/ocr) | カードを読み（Claude）、読み上げる（VOICEVOX） |
| [stamp](https://github.com/2026-robodesign-jubilant/stamp) | 押印欄を探し（Claude）、はんこを取って押し、戻す |
| [crane-x7-sleep-model](https://github.com/2026-robodesign-jubilant/crane-x7-sleep-model) | 眠気の計算・眠気モーション・手振りで起きる・LED |
| [hardware](https://github.com/2026-robodesign-jubilant/hardware) | D435 とライトを先端に固定する部品（CAD・STL）。ワークスペースには取り込まない |
| [micon_for_light](https://github.com/2026-robodesign-jubilant/micon_for_light) | ライトを光らせるマイコンのプログラム。ワークスペースには取り込まない |
| [crane_x7_ros](https://github.com/rt-net/crane_x7_ros) / [crane_x7_description](https://github.com/rt-net/crane_x7_description) | CRANE-X7 本体（RT 社） |

## いまの状態（2026-12-20）

| 段階 | 状態 |
|---|---|
| 各リポジトリのスキルを `team.repos` に入れる | 済み（2026-12-19）。スキルの一覧は [docs/integration/README.md](docs/integration/README.md) |
| 全員のスキルを 1 本の木（`trees/full_flow.xml`）につなぎ、ロボット無しで通す | 済み（2026-12-19）。カード 1 枚の流れ、眠る・起こす、眠気モーションの途中でカードを置く、読めないとき、が通る。結果は [docs/integration/full_flow_evaluation.md](docs/integration/full_flow_evaluation.md) |
| 実機で全体を通す | 2026-12-19 の時点では、まだ通っていない。下の「実機で動かす」の手順 5（スキルを 1 つずつ試す）を進めている段階 |

つないだときに見つかった問題と対応は [docs/integration/issue_log.md](docs/integration/issue_log.md) に残している。
チームの紹介と、来年度の人に向けたまとめは [4s_robodesign_Jubilant](https://github.com/2026-robodesign-jubilant/4s_robodesign_Jubilant) にある。

使い方の詳しい説明は [docs/usage.md](docs/usage.md) にある。

## セットアップ（初回だけ）

Ubuntu に git・Docker・vcs（`python3-vcstool`）が入っていること（入れ方は [docs/usage.md](docs/usage.md#0-前提)）。
端末（Ctrl+Alt+T）に上から 1 行ずつ貼り付けて Enter（`#` から後ろは説明なので打たなくてよい）。

```bash
git clone https://github.com/2026-robodesign-jubilant/robodesign2026_jubilant.git ~/Documents/dp3_jubilant/robodesign2026_jubilant  # チームのリポジトリを取ってくる
cd ~/Documents/dp3_jubilant/robodesign2026_jubilant    # そのフォルダへ移る
vcs import ros2_ws/src/external < team.repos            # 各メンバーのリポジトリを ros2_ws/src/external に取り込む
docker compose build base                               # Docker の土台のイメージを作る（数分）
docker compose build main                               # チーム用のイメージを作る（数分）
cp .env.example .env && chmod 600 .env                  # API キーを書くファイルを作る
nano .env                                               # ANTHROPIC_API_KEY= の後ろに Claude の API キーを貼り、Ctrl+O → Enter → Ctrl+X で保存して閉じる
```

**取り込んだリポジトリの中にある `.repos`（aruco_follower の `main.repos` など）は使わない。** crane_x7 が二重に入り、ビルドが止まる。

続けて、コンテナに入ってワークスペースをビルドする:

```bash
xhost +local:docker                                     # コンテナから画面（RViz）を出せるようにする
docker compose up -d main                               # コンテナと音声合成（VOICEVOX）を起動する
docker compose exec main bash                           # コンテナに入る
```

コンテナの中で:

```bash
cd /workspace                                           # ワークスペースへ移る
rosdep update                                           # 依存の一覧を最新にする
rosdep install -r -y -i --from-paths src                # 足りない依存を入れる
colcon build --symlink-install                          # ビルドする（Summary: 22 packages finished なら成功）
exit                                                    # コンテナから出る
```

## 毎回の起動（コンテナに入る）

```bash
cd ~/Documents/dp3_jubilant/robodesign2026_jubilant    # チームのリポジトリへ移る
xhost +local:docker                                     # コンテナから画面を出せるようにする
docker compose up -d main                               # コンテナと VOICEVOX を起動する（動いていれば何もしない）
docker compose exec main bash                           # コンテナに入る
```

端末を増やすときは、新しい端末で最初の行（`cd`）と最後の行（`docker compose exec main bash`）だけを打つ。
使い終わったら、ホストで `docker compose stop`。

## 実機で全部動かす

ホストで（USB を挿したら毎回）。そのあと、たたんである腕の肘を手で数度だけ開いておく:

```bash
echo 1 | sudo tee /sys/bus/usb-serial/devices/ttyUSB0/latency_timer   # CRANE-X7 の USB の待ち時間を 1 ms にする
```

コンテナの端末 1:

```bash
ros2 launch jubilant_bringup robot.launch.py port_name:=/dev/ttyUSB0   # ロボット・MoveIt・D435 を起動する（15 秒後に起動チェックの表が出る）
```

コンテナの端末 2:

```bash
ros2 launch jubilant_bringup full.launch.py camera_model_confirmed:=true   # 全員のスキルと BT を起動する（20 秒後に起動チェックの表が出る）
```

止めるときは、カードを置いていない間にコンテナの端末 3 で次を打ってから、端末 2、端末 1 の順に Ctrl+C:

```bash
ros2 action send_goal /home_pose manipulator_bt_msgs/action/RunSkill "{}"   # アームを休めの姿勢にする
```

## 単体で動かす

端末 1 で `robot.launch.py` を起動したうえで、コンテナの端末 2:

```bash
ros2 launch jubilant_bringup full.launch.py camera_model_confirmed:=true velocity_scale:=0.1 bt_delay:=100000   # BT を止めたまま、スキルだけを遅い速さで起動する
```

コンテナの端末 3:

```bash
ros2 action send_goal /watch_pose manipulator_bt_msgs/action/RunSkill "{}" --feedback   # スキルを 1 つ呼ぶ（/watch_pose を下の名前に入れ替える）
```

スキル: `watch_pose`・`follow_marker`・`read_card`・`speak_card`・`find_stamp_field`・`take_stamp`・`stamp_card`・`return_stamp`・`sleep_motion`・`home_pose`
（順番と確かめることは [docs/usage.md](docs/usage.md#4-単体で動かす)）。カードへの正対だけを試すなら、端末 2 で次を使う:

```bash
ros2 launch jubilant_bringup aruco.launch.py                          # 正対のスキルと木だけを起動する
ros2 topic pub -1 /bt/mode std_msgs/msg/String "{data: follow}"       # （端末 3 で）カードを探して正対する。home にすると戻る
```

## ロボット無しで試す

コンテナの端末 1:

```bash
ros2 launch jubilant_bringup sim_full.launch.py                       # 模擬アームで全体の木を動かす（35 秒後に起動チェックの表が出る）
```

コンテナの端末 2:

```bash
ros2 param set /sim_stand_ins card_present true                       # カードを置いたことにする（false で取り除く）
ros2 param set /sim_stand_ins read_ok false                           # 読めなかったことにする
ros2 topic pub -r 10 /wake std_msgs/msg/Empty "{}"                    # 手を振ったことにして起こす（Ctrl+C で止める）
```

正対だけなら、端末 1 で `ros2 launch jubilant_bringup sim_aruco.launch.py`、端末 2 で上の `/bt/mode` の `follow` を送る。

## リポジトリを更新する

```bash
cd ~/Documents/dp3_jubilant/robodesign2026_jubilant    # チームのリポジトリへ移る
git pull                                                # チームのリポジトリを最新にする
vcs import ros2_ws/src/external < team.repos            # 各メンバーのリポジトリを team.repos の版にそろえる
vcs pull ros2_ws/src/external/aruco_follower ros2_ws/src/external/manipulator_BehaviorTreeController   # main を指すものを最新にする
```

そのあと、コンテナの中で `cd /workspace && colcon build --symlink-install`。
