# crane-x7-sleep-model への変更依頼（Claude Code 向け）

対象: https://github.com/2026-robodesign-jubilant/crane-x7-sleep-model

このファイルは、crane-x7-sleep-model リポジトリを開いた Claude Code への指示書。
チーム共通の約束は [README.md](README.md) にあり、**先に読むこと**。特に「2. スキルの書き方」「3. 守ること」「5. スキルの一覧」。

## いまの状態（2026-12-19）

- 1・2 は、持ち主のブランチ `feat/wave-realsense-ros`（main には未マージ）で済んでいる。**この指示書と違うところ**:
  - crane_x7_ros は `.repos` ではなく **submodule** にした。チームは `--recursive` を付けずに取り込むので中身は空のままで、パッケージは重ならない
    （[README.md](README.md) の「3. 守ること」の「submodule をチームで使わない」とは少し食い違う）
  - パッケージ名は `arm_control`（`ament_cmake`）
  - 手振りは Web カメラではなく、D435 のカラーも使える（`wave_webcam.launch.py camera:=external image_topic:=...`）。
    下の 4 の「`/webcam/image_raw` のままでよい」は古い。チームの構成では `/camera/color/image_raw` を渡す
- 3・4 は PR #1（`feat/sleep-motion-skill` → `feat/wave-realsense-ros`、マージ済み）: `sleep_motion_server.py` と `sleep_model.launch.py`
- `team.repos` は、main ではなく `feat/wave-realsense-ros` の `56b4ed7`（PR #1 のマージ）に固定している。main に入ったら main のコミットに替える
  - `sleep_motion` は、起きたら元の姿勢へ戻ってから成功で返す（持ち主に相談中）
  - チームの URDF の D435（`camera_link`）と先端の箱が重なるので、`extra_touch_links` を足した
  - **先端の箱が aruco の待機姿勢で上腕と重なり、共有の move_group でほかのスキルが計画できなくなる。** チームの launch では
    `add_tip_boxes:=false` にしている（[full_flow_evaluation.md](full_flow_evaluation.md) の問題 1。持ち主に相談中）
- 実機の 50 Hz は、チームの `robot.launch.py`（200 Hz）では効かない（同じく問題 10）

**以下は依頼した時点の指示書（記録）。作業は済んでいるので、もう一度 Claude Code に渡さないこと。**

## このリポジトリの役割

- 眠気の計算: `activity_monitor` → `drowsiness_node` → `/drowsiness`・`/sleep_state`。手振り（`/wake`）、LED もここ。
  **これらはアームを動かさないので、チームでも今のまま常に動かす**
- `sleep_motion`: 眠気モーション（うとうと・眠る）をするスキル。カードを扱っていないときに眠気が一定以上なら、木が呼ぶ

眠気の値（`/drowsiness`、`std_msgs/Float32`）は今のまま出し続ける。木がそれを読んで「眠気モーションに入るか」を決める
（`Float32` を読めるようにするのはチーム側の仕事。このリポジトリでは型を変えない）。

## いまの状態と問題

1. **`src/crane_x7_ros` をファイルとして同梱している。** チームのワークスペースでは `team.repos` も crane_x7_ros を取り込むので、
   `crane_x7_control` などが2つになり、colcon が `Duplicate package names` で止まる
   - 同梱した crane_x7_ros にはローカル修正がある（`src/arm_control/THIRD_PARTY.md`）:
     `crane_x7_control.launch.py` の `control_update_rate` 引数（実機を 50 Hz で動かすため）と、`crane_x7_with_table.launch.py` の Gazebo の起動の直し
2. **`src/arm_control` が ROS 2 のパッケージになっていない**（`package.xml`・`setup.py` が無い）。
   `ros2 launch ./src/...` のようにパスで起動する前提で、チームの launch から起動できない
3. **`sleep_expression` が、`/sleep_state` の変化で勝手にアームを動かす。** チームでは aruco_follower や stamp の動作中にも割り込み、
   軌道を上書きしてしまう。「カードを扱っていないときだけ眠気モーション」を守れない

## やること

convert-to-bt-skill の手順（[SKILL.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/SKILL.md)）と
[references/python.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/references/python.md) を読む。
`sleep_expression` はタイマーで動き続けるノードなので、python.md の「5. 動き続けるノード」にあたる。
このリポジトリは MoveItPy ではなく、`FollowJointTrajectory` と move_group のサービスを直接使っている。その作りは変えない。

### 1. 同梱の crane_x7_ros を外す

- crane_x7_ros を、crane_x7_description と同じく `crane_x7.repos` で取り込む形にする。コミットはチームと同じ `3761ab179dbcbd7432b28968340e2225978006de`。
  `src/crane_x7_ros/` は git の管理から外し、`.gitignore` に入れる（aruco_follower の `ros2_ws_main/main.repos` と `src/.gitignore` が同じ形）
- **ローカル修正は crane_x7_ros を書き換えずに、このリポジトリのパッケージの中で実現する。** 例:
  - 実機の 50 Hz: 自分のパッケージに、コントローラの設定（`update_rate`）を持つ launch を置き、`crane_x7_control` の launch の代わりに使う
  - Gazebo の起動の直し: 直した launch を自分のパッケージに置く
  - どうしても crane_x7_ros を直す必要があるなら、作業を止めて持ち主に報告する（チームでフォークするか決める）
- `THIRD_PARTY.md` と README のセットアップ手順を、新しい取り込み方に合わせて直す
- `manipulator_BehaviorTreeController` も、単体開発用に `crane_x7.repos` で取り込めるようにする（スキル版が `manipulator_bt_py` を使うため）

### 2. `arm_control` を ROS 2 のパッケージにする

- `ament_python` のパッケージにする（`package.xml`、`setup.py`、`setup.cfg`、`resource/`）。パッケージ名は持ち主に聞く（例: `crane_x7_sleep_model`）
- 各ノード（`activity_monitor`、`drowsiness_node`、`sleep_expression`、`led_node`、`led_serial_node`、`wave_wake_node`、`webcam_publisher` など）を
  `entry_points` の実行ファイルにする。モジュール同士の import（`from drowsiness_expression import ...` など）を、パッケージの中の import に直す
- launch とデータファイルを `share/` に入れ、`ros2 launch <パッケージ> <launch>` で起動できるようにする
- **今の起動の仕方（README の手順）と、テストが、同じ結果になること**。`simulation/` と `tests/` のテストが通ること
- 依存（`mediapipe` など pip でしか入らないもの）は README に書く。rosdep で入るものは `package.xml` に書く

### 3. `sleep_motion` スキルを足す

- 元の `sleep_expression`（`/sleep_state` で自動で動く）は **残す**。単体の試験・デモはこれまでどおり使う
- スキル版の実行ファイルを足す（名前の例: `sleep_motion_server`）。action_name は **`sleep_motion`**
- 動作の中身（うとうと・眠る・呼吸の軌道、睡眠姿勢、衝突の確認）は元と共有する。タイマーで状態を見て動く部分を、
  「呼ばれている間だけ動く」ループにする（python.md の 5）
- スキル版の動き:
  - 呼ばれたら、そのときの `/sleep_state` に応じてうとうと・眠る表現をする（元と同じ）
  - **成功**: `/sleep_state` が `awake` に戻った（手振りで起きた）。起きている姿勢へ戻るかどうかは持ち主に聞く（戻らなければ、次のスキルが自分の姿勢へ動く）
  - **失敗**: 姿勢の計画・軌道の実行に失敗した、`/sleep_state`・`/joint_states` が届かない
  - `stop()`: 送っている `FollowJointTrajectory` の goal を取り消して、アームを止める
  - 呼ばれたときに既に `awake` なら、すぐ成功で返してよい
- `/expression_active`・`/expression_joint_velocity`・`/breath` は、スキル版でも元と同じく出す（`activity_monitor`・`wave_wake_node`・`led_node` が使う）
- 元とスキル版は **同時に起動しない**（同じアームを動かす）。README に書く

### 4. チームで使う launch を足す

- アームを動かさないノードだけを起動する launch を足す（例: `sleep_model.launch.py`）:
  `activity_monitor`、`drowsiness_node`、`led_node`（と `led_serial_node`）、`wave_wake_node`、`webcam_publisher`
  - ロボット・Gazebo・`sleep_expression` は起動しない
  - 手振り用の Web カメラの topic（今は `/webcam/image_raw`）は、チームの D435（`/camera/color/image_raw`）とぶつからないので今のままでよい
- スキル版 `sleep_motion` を起動する launch か引数を足す

## やらないこと

- 眠気の計算（係数・しきい値・状態の決め方）と、表現動作の軌道を変えない
- `/drowsiness` の型（`Float32`）や topic 名を変えない
- 木（XML）と全体の launch は書かない（チームのリポジトリが持つ）

## 持ち主に確認すること

- パッケージ名
- `sleep_motion` が成功で返る前に、起きている姿勢へ戻るか
- 眠気が「動くほど増えにくい」作りなのを、当初の「動作量が多いと疲れて眠くなる」に合わせるか（チームで決める。[README.md](README.md) の 7）。
  合わせると決まるまでは、計算は変えない

## 確かめること

SKILL.md の「7. 確かめる」に従う。シミュレーションは1つずつ（PC の負荷に注意）。

1. crane_x7_ros を `crane_x7.repos` で取り込んだワークスペースで `colcon build` が通る。`src/crane_x7_ros` がリポジトリに残っていない
2. 今の README のシミュレーション（`manual_activity.launch.py` 相当を、パッケージの launch で）が、今までどおり約 30 秒でうとうと・約 63 秒で眠り、`/wake` で起きる
3. `tests/` と `simulation/` のテストが通る
4. スキル版: 眠った状態で `ros2 action send_goal /sleep_motion manipulator_bt_msgs/action/RunSkill "{}"` を送り、`/wake` を流すと成功が返る。
   表現の途中で Ctrl-C を押すと、アームが止まって取り消し（CANCELED）が返る
5. 実機で 50 Hz の設定が効いている（確かめられなければ、確かめていないと報告する）

## 報告

SKILL.md の「報告のしかた」の形でまとめる。加えて、crane_x7_ros のローカル修正をどう置き換えたかを書く。
