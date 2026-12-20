# 使い方の詳しい説明

[README](../README.md) のコマンドを、1 つずつ詳しく説明する。README と同じ順に並べている。

## 0. 前提

PC は Ubuntu。端末（Ctrl+Alt+T で開く）にコマンドを 1 行ずつ貼り付けて Enter を押す（端末への貼り付けは Ctrl+Shift+V）。
`#` から後ろは説明なので、打たなくてよい。

道具がそろっているか確かめる:

```bash
git --version
docker --version
docker compose version
vcs --version
```

どれも版が出ればよい。「コマンドが見つかりません」と出たら入れる:

- `vcs` が無い: `sudo apt install -y python3-vcstool`
- `docker` が無い: [Docker の公式の手順](https://docs.docker.com/engine/install/ubuntu/) で Docker Engine を入れる
- `docker` を打つと「permission denied」と出る: `sudo usermod -aG docker $USER` を打ってから、一度ログアウトしてログインし直す

## 1. セットアップ

### チームのリポジトリを取ってくる

`git clone` で `~/Documents/dp3_jubilant/robodesign2026_jubilant` に取ってくる。すでにあるなら、そのフォルダで `git pull` するだけでよい。

### 各メンバーのリポジトリを取り込む

`vcs import ros2_ws/src/external < team.repos` は、`team.repos` に書いたリポジトリを、書いた版で `ros2_ws/src/external/` に取ってくる。
`ls ros2_ws/src/external` で、`aruco_follower`・`crane-x7-sleep-model`・`crane_x7_description`・`crane_x7_ros`・
`manipulator_BehaviorTreeController`・`ocr`・`stamp` の 7 つと `README.md` が出ればよい。

- `external/` は `.gitignore` 済みで、このリポジトリには入らない。各リポジトリの中で普段どおりブランチを切り、commit・push する
- colcon は `ros2_ws/src` の下を深くまで探すので、`external/` の中のパッケージもそのままビルドされる
- **取り込んだリポジトリの中にある `.repos`（aruco_follower の `main.repos` など）は使わない。** 単体で開発するためのもので、
  ここで使うと crane_x7 が二重に入り、colcon が `Duplicate package names` で止まる。crane_x7 の版は `team.repos` で 1 回だけ固定する

### Docker のイメージを作る

`docker compose build base` で ROS 2 Jazzy と MoveIt などを入れた土台を、`docker compose build main` で ocr・stamp・眠気モデルが使うもの
（`anthropic`、MediaPipe の venv と手のモデルなど）を足したイメージを作る。合わせて 10 分前後（ネットワークによってはもっとかかる）。
赤い `ERROR` で止まらずに終わればよい。

### API キーを書く `.env` を作る

ocr（カードを読む）と stamp（押印欄を探す）が Claude を呼ぶので、Claude の API キーが要る。
[Claude Console](https://platform.claude.com) の API Keys で作る（`sk-ant-` で始まる。Billing にクレジットが要る）。

`cp .env.example .env && chmod 600 .env` で、見本から `.env` を作り、自分だけが読めるようにする。`nano .env` で開いたら:

1. 矢印キーで `ANTHROPIC_API_KEY=` の行へ行き、行の終わり（`=` のすぐ後ろ）でキーを貼り付ける（Ctrl+Shift+V）。
   空白や引用符（`"`）は付けない。例: `ANTHROPIC_API_KEY=sk-ant-xxxxxxxx`
2. Ctrl+O → Enter で保存し、Ctrl+X で閉じる（VS Code で書くなら `code .env`）

書けたか確かめる（キーは画面に出ない）: `grep -c '^ANTHROPIC_API_KEY=sk-ant-' .env` が `1` なら書けている。

- `.env` は `.gitignore` 済みなので commit されない。キーを人に見せない・チャットに貼らない。漏れたら Console で削除して作り直す
- docker compose は起動のたびに `.env` を読んでコンテナに渡す。キーを変えたら `.env` を書き換えて `docker compose up -d main` を打てば、
  コンテナが作り直されて新しいキーになる（コンテナの中の `/workspace` に置いたものは消える）
- 端末で `ANTHROPIC_API_KEY` を export していると、`.env` よりそちらが優先される。古いキーが残っていたら `unset ANTHROPIC_API_KEY`
- 同じネットワークで他の ROS 2 と混ざるときは、`.env` に `ROS_DOMAIN_ID=151` のように書く（既定は 150）

### ワークスペースをビルドする（コンテナの中で）

- `rosdep update` と `rosdep install -r -y -i --from-paths src` は、パッケージが求めるのにまだ入っていないものを入れる。
  ここで入れたものはコンテナを作り直すと消えるので、毎回入るものがあれば `docker/Dockerfile_main` に足す
- `colcon build --symlink-install` でビルドする。`Summary: 22 packages finished` で終わればよい（`had stderr output` は警告なので気にしなくてよい）
- `build`・`install`・`log` は名前つきボリュームに置いているので、コンテナを作り直しても残る。消したいときは `docker compose down -v`

## 2. 毎回の起動

- `xhost +local:docker` は、コンテナから RViz などの画面を出せるようにする（PC を再起動したら毎回）
- `docker compose up -d main` は、コンテナと、音声合成の VOICEVOX ENGINE を起動する（VOICEVOX は `restart: unless-stopped` なので、
  自分で止めない限り PC を再起動しても立ち上がる）。デスクトップ版の VOICEVOX アプリとは同時に起動できない（50021 番がぶつかる）
- `docker compose exec main bash` でコンテナに入る。行の頭が `root@...:/workspace#` のように変われば中にいる。
  中では ROS と `/workspace/install/setup.bash` が自動で読み込まれているので、すぐ `ros2 ...` を打てる
- **コンテナの端末を増やすとき**は、ホストで新しい端末を開き、`cd ~/Documents/dp3_jubilant/robodesign2026_jubilant` してから
  `docker compose exec main bash`
- コンテナから出るのは `exit`（出てもコンテナは動いたまま）。使い終わったら、ホストで `docker compose stop`（コンテナと VOICEVOX を止める）
- CycloneDDS が求めるカーネルの設定（ソケットバッファの下限 10 MB）は、コンテナの起動時に `docker/entrypoint.sh` が自動で入れる。
  入らないと画像が届かなかったり、ノードが `rmw_create_node: failed to create domain` で作れなかったりする。
  確かめるならホストで `sysctl net.core.rmem_max`（2147483647 なら入っている）。失敗したときは `docker logs jubilant_env` に警告が出る

キーと VOICEVOX が届いているか確かめる（キーは画面に出さない）:

```bash
docker compose exec main bash -c 'printenv ANTHROPIC_API_KEY | wc -c'    # 100 前後なら入っている。0 か 1 なら .env を確かめる
docker compose exec main bash -c 'curl -s https://api.anthropic.com/v1/models -H "x-api-key: $ANTHROPIC_API_KEY" -H "anthropic-version: 2023-06-01" | head -c 300; echo'
curl -s localhost:50021/version; echo                                     # 版が返れば VOICEVOX が動いている
```

2 つ目はモデルの一覧を取るだけで料金はかからない。`{"data":[{"type":"model",...` で始まればキーは有効、
`authentication_error` ならキーの書き間違い。クレジットの残高はこれでは分からない（足りないと `read_card` が失敗する）。

## 起動チェック

`robot.launch.py`・`full.launch.py`・`sim_full.launch.py` は、起動してから少し待ったあと（既定でそれぞれ 15・20・35 秒。
引数 `check_delay` で変えられる）、起動したものがそろっているかを 1 回だけ確かめて表にする（`jubilant_bringup` の `bringup_check`）。
NG があっても launch は止めない。読むだけで、アームは動かさない。表の `→` の行が直し方。

| launch | 確かめること |
|---|---|
| `robot.launch.py` | 3 つのコントローラが active か・`/joint_states` が来ているか・move_group（`/move_action`）があるか・関節が可動域の中か（肘が限界の外だと MoveIt が計画しない）・CRANE-X7 の USB の待ち時間（`latency_timer`）が 1 か・D435 が USB 3 か・IR とカラーの画像の周波数・IR プロジェクタが消えているか・カラーの解像度（1280x720 でなければ LOW）。ロボット無し（`use_mock_components:=true`）なら USB を、`use_camera:=false` ならカメラを見ない |
| `full.launch.py` | 全スキルのサーバがあるか・`bt_executor` が動いているか・Claude の API キーが入っていて使えるか（モデルの一覧を取るだけで料金はかからない）・VOICEVOX が応答するか・ArUco の検出の周波数・カードの有無（`bt/card_visible`）が出ているか・眠気（`/drowsiness`）の値と状態（`/sleep_state`） |
| `sim_full.launch.py` | `robot.launch.py` のうちコントローラ・`/joint_states`・move_group・可動域と、`full.launch.py` のうちスキル・`bt_executor`・カードの有無・眠気（カメラ・Claude・VOICEVOX は代役なので見ない） |

動いているものを、あとから確かめ直すこともできる（`profile` は `robot`・`full`・`sim`）:

```bash
ros2 run jubilant_bringup bringup_check --ros-args -p profile:=full
```

## 3. 実機で全部動かす（`full.launch.py`）

木は `trees/full_flow.xml`:

- カードが置かれたら: 待機姿勢 → カードに正対（`follow_marker`）→ 読む（`read_card`）→ 読み上げる（`speak_card`）→
  押印欄があれば、はんこを置き場から取って押し、置き場へ戻す → 待機姿勢 → カードが取り除かれるのを待つ
- 途中で失敗したら「あれ、どこだっけ」と言って待機姿勢に戻り、次のカードを待つ
- カードが無い間に眠気（`/drowsiness`）が 0.6 以上になったら眠気モーション（`sleep_motion`）。手振りで起きるか、カードが置かれたら終わる

スキルの一覧と木の図は [docs/integration/README.md](integration/README.md)、評価の結果は
[full_flow_evaluation.md](integration/full_flow_evaluation.md)、残っている問題は [issue_log.md](integration/issue_log.md)、
実機で試したときの記録は [issue_2026_1219.md](issue_2026_1219.md)。

### 用意するもの

- CRANE-X7（USB は `/dev/ttyUSB0`）と、手先の D435（**USB 3 のポートに、USB 3 のケーブルで直接**挿す。USB 2 だと画像が来ない）
- カード（ocr の `ocr_recognizer/test_docs/card/corner0.pdf` を印刷したもの。ArUco `DICT_4X4_50`、ID 1〜4、30 mm）と、はんこ
- CRANE-X7 には非常停止ボタンが無い。動かしている間は、電源にすぐ手が届くところにいる

### 起動の前に

- **USB の待ち時間**: `echo 1 | sudo tee /sys/bus/usb-serial/devices/ttyUSB0/latency_timer` は、USB シリアルの待ち時間を 1 ms にする。
  しないと 200 Hz の制御が間に合わない（overrun の警告が出続ける）。USB を挿し直すと元の 16 に戻るので、そのたびに打つ。
  `cat /sys/bus/usb-serial/devices/ttyUSB0/latency_timer` が `1` なら設定できている。ファイルが無いと言われたら、`ls /dev/ttyUSB*` で名前を確かめる
- **肘を少し開く**: たたんである腕は、肘が可動域の限界（-161°）にわずかに当たったままのことがある。そのままだと MoveIt が
  「出発点が範囲外」として最初の動きを計画しない。`robot.launch.py` の前に、肘を手で数度だけ開いておく
- **はんこ置き場**: ロボットの左前、根元から約 25 cm（`base_link` から見て、だいたい (0.12, 0.21) m）に、はんこを印面を下にして立てる。
  正確な位置は「単体で動かす」の置き場の印付けで決める
- **カードの高さ（`paper_z`）**: ロボットと同じ机に置くなら 0.0 のまま。カードを見せたとき
  `ros2 run tf2_ros tf2_echo base_link card_center` の z がほぼカードの表面の高さなので、ずれていれば `paper_z:=` で渡す
- **カードの置き方**: 待機姿勢のカメラの画面の真ん中に、4 つのマーカがすべて入るように置く。ほかのマーカ付きの紙は視野から片付ける

### ロボットと D435（`robot.launch.py`）

ロボット（ros2_control）・MoveIt（move_group）・D435 を起動する。D435 は IR（infra1）を出し、IR プロジェクタを消す。
別の端末で確かめる:

```bash
ros2 topic hz /camera/infra1/image_rect_raw          # IR が出ている（ArUco 用）
ros2 topic hz /camera/color/image_raw                # カラーが出ている（ocr・stamp・手振り用）
ros2 param get /camera depth_module.emitter_enabled   # 0（IR プロジェクタが消えている）
ros2 control list_controllers                         # 3 つのコントローラが active
```

`realsense-viewer` と同時には D435 を開けない（viewer は閉じておく）。USB を抜き挿ししたら、起動しているものは起動し直す。

### 全員のスキルと BT（`full.launch.py`）

`camera_model_confirmed:=true` を付けないと、眠気モーションは動かない（sleep-model の安全のための確認）。
最初は `velocity_scale:=0.1` で遅くして試し、問題が無ければ既定の 0.2 に戻す。

| 引数 | 既定 | 内容 |
|---|---|---|
| `paper_z` | 0.0 | カードの表面の高さ（`base_link` 基準 [m]） |
| `use_stand` | true | はんこを置き場から取って戻す。false なら はんこは人が手に持たせたまま |
| `camera_model_confirmed` | false | 眠気モーションを動かしてよいか |
| `hover_offset` | 0.25 | カードからカメラまでの距離 [m]。近づいたときにマーカが画面から切れるなら大きくする（0.32 など） |
| `velocity_scale` | 0.2 | アームの速さ（最大に対する割合） |
| `add_floor` | false | 眠気モーションの床を move_group に入れる（はんこを紙に押す動きと干渉するため false） |
| `add_tip_boxes` | false | 眠気モーションの先端の箱を move_group に入れる（true だと待機姿勢からどの計画も通らない） |
| `tree_file` | `trees/full_flow.xml` | 実行する木 |
| `bt_delay` | 10.0 | BT の起動を遅らせる時間 [s] |

様子を見る:

```bash
ros2 topic echo /drowsiness           # 眠気 0〜1（止まっていると約 30 秒で 0.6、約 63 秒で 0.85）
ros2 topic echo /sleep_state          # awake・drowsy・asleep
ros2 topic echo /bt/card_visible      # カードが見えているか（stamp が出す）
```

`full.launch.py` の端末には、BT が呼んだスキルが `[RunSkill] 〜 を開始`・`〜: 成功` のように出る。

### 止める

止める前に、カードを置いていない（BT が待っている）間に `home_pose` を呼んで、アームを休めの姿勢へ動かす。
立てた姿勢のまま止めると、力が抜けて腕が倒れることがある。そのあと `full.launch.py`、`robot.launch.py` の順に Ctrl+C で止める。

### 気をつけること

- **`full.launch.py` と同時に起動しないもの**: `aruco.launch.py`（`arm_skill_server` と BT が 2 つになる）、
  ocr の `ocr_node`（同じカードを 2 回読み、Claude の料金も 2 回かかる）、sleep-model の `sleep_expression`・
  `hardware_sleep_expression`（自分でアームを動かす）、stamp の `press_stamp_server` の単独起動
- 眠気モーションの先端の箱は入れていない（`add_tip_boxes:=false`）。手先のライトや大きい指との干渉は見ていないので、
  最初の眠気モーションは手を添えられる距離で見る
- LED は `full.launch.py` では有効にしていない
- bag は、コンテナの中で `cd /workspace/src` してから `ros2 bag record` すると、ホストの `ros2_ws/src` に残る
  （`/workspace` に置くと、コンテナを作り直したときに消える）

## 4. 単体で動かす

### スキルを 1 つずつ呼ぶ

`full.launch.py` に `bt_delay:=100000` を付けると、その間 BT は動かず、スキルのサーバだけが起動する。
`ros2 action list | grep -E "watch_pose|read_card|stamp_card|sleep_motion"` でスキルがそろっているか見る。
スキルは `ros2 action send_goal /<スキル名> manipulator_bt_msgs/action/RunSkill "{}" --feedback` で呼ぶ（途中で Ctrl+C を押すと取り消し）。

| 順番 | 呼ぶもの | 確かめること |
|---|---|---|
| 1 | `watch_pose` | 待機姿勢へ動く |
| 2 | （カードを置く） | ロボットから見て文字が正しい向きで、カメラの前の机に置く。`ros2 topic echo /bt/card_visible` と `/bt/card_toward_robot` が両方 true |
| 3 | `follow_marker` | カードに正対する（`ros2 run tf2_ros tf2_echo camera_infra1_optical_frame card_center` の x・y がほぼ 0） |
| 4 | `read_card` → `speak_card` | 読んで読み上げる（Claude の料金がかかる。音が出る） |
| 5 | `find_stamp_field` | Claude で押印欄を探し、押す位置の TF `target_0` が出る |
| 6 | 置き場の印付け（初回だけ） | 下を参照 |
| 7 | `take_stamp` → `stamp_card` → `return_stamp` | 置き場から取り、5 で見つけた欄に押し、置き場へ戻す |
| 8 | `sleep_motion` | 眠気が 0.6 未満ならすぐ成功。眠らせて試すなら、止まったまま約 1 分待つ（`ros2 topic echo /sleep_state` が asleep）。呼んでからカメラの前で手を振ると起きて成功 |

ほかに `home_pose`（休めの姿勢）、`say_stamp_start` などの決まった言葉、`motion_tired`・`motion_look_around`（決まった動き）もある。

**置き場の印付け（初回だけ）**: グリッパを開いて（下のコマンド。`position` は rad で、0.52 が約 30°）はんこを指の間に持たせ、
値を小さくして少しずつ閉じて軽く握らせる（押す前に `stamp_card` が自分で握り直す）。そのあと `return_stamp` を呼ぶと、
机に当たるまで下ろして置くので、置いた位置に印を付ける（置き場にはインクが付くので、紙かテープを貼っておく）。

```bash
ros2 action send_goal /crane_x7_gripper_controller/gripper_cmd control_msgs/action/ParallelGripperCommand "{command: {name: [crane_x7_gripper_finger_a_joint], position: [0.52]}}"
```

### カードへの正対だけを試す（`aruco.launch.py`）

aruco_follower のスキル（`arm_skill_server`、ArUco 検出、`card_tf`）と、正対だけの木 `trees/aruco_follow.xml` を起動する。
`/bt/mode` に `follow` を送ると待機姿勢からカードを探して正対し、`home` を送ると home へ戻る。
4 個のマーカがすべて見えている前提で、カメラ（D435 の IR）の光軸をカードの中心へ向ける。
仕組みは [aruco_follower の README](https://github.com/2026-robodesign-jubilant/aruco_follower#カード四隅マーカ-4-個の中心へ正対する) を参照。

## 5. ロボット無しで試す

### 全体の木（`sim_full.launch.py`）

模擬ハードウェア・move_group・偽のカード・本物のアームのスキル（aruco・stamp・眠気モーション）・眠気の計算を起動する。
カメラと Claude・VOICEVOX を使う部分（読む・読み上げる・押印欄を探す・カードの有無）は代役（`sim_stand_ins`）なので、料金も音も出ない。
BT は起動の 20 秒後に動き出す。眠くなる速さは本番の約 3 倍（`k_up:=0.1`）で、何もしないと約 9 秒でうとうと（0.6）、約 19 秒で眠る。
カード 1 枚は約 1 分（代役の時間を含む）。

| 引数 | 既定 | 内容 |
|---|---|---|
| `card_x`・`card_y`・`card_z`、`card_roll_deg` など | 0.30・0.05・0.05 m、0° | 偽のカードの中心（`base_link` 基準） |
| `k_up` | 0.1 | 眠くなる速さ（本番の既定は 0.03） |
| `use_stand` | true | はんこを置き場から取って戻す |
| `add_floor` | true | 眠気モーションの床を move_group に入れる |
| `add_tip_boxes` | false | 眠気モーションの先端の箱を move_group に入れる |
| `bt_delay` | 20.0 | BT の起動を遅らせる時間 [s] |

### 正対だけ（`sim_aruco.launch.py`）

`aruco.launch.py` と同じ木を、模擬ハードウェアと偽のカードで試す。偽のカードは `card_roll_deg:=20 card_yaw_deg:=30` のように傾けられる。

## 6. launch の一覧（`ros2_ws/src/jubilant_bringup`）

| launch | 起動するもの |
|---|---|
| `robot.launch.py` | ロボット（ros2_control）・MoveIt（move_group）・D435 |
| `full.launch.py` | 全員のスキル（aruco・ocr・stamp・眠気）と BT（木 `trees/full_flow.xml`） |
| `aruco.launch.py` | aruco_follower のスキルと BT（木 `trees/aruco_follow.xml`） |
| `sim_full.launch.py` | ロボット・カメラ・Claude・VOICEVOX 無しで、`full.launch.py` と同じ木を試す |
| `sim_aruco.launch.py` | ロボット・カメラ無しで、`aruco.launch.py` と同じ木を試す |

## 7. 取り込むリポジトリを更新する

- `vcs import ros2_ws/src/external < team.repos` は、`team.repos` が版（コミット）を固定しているリポジトリをその版にそろえる
- `version: main` のもの（aruco_follower・manipulator_BehaviorTreeController）は、すでにあると import では進まないので `vcs pull` する
- 全リポジトリの状態は `vcs status ros2_ws/src/external` で見られる
- 動作を確かめた組み合わせができたら、`team.repos` の `version` を各リポジトリのタグかコミットに書き換える。
  いまの組み合わせは `vcs export --exact ros2_ws/src/external` で書き出せる
