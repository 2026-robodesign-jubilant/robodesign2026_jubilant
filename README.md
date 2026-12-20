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

## セットアップ（初回のみ）

```bash
vcs import ros2_ws/src/external < team.repos
docker compose build base && docker compose build main
cp .env.example .env && chmod 600 .env
```

最後の行で作った `.env` を開き、`ANTHROPIC_API_KEY=` のあとに Claude の API キー（[Claude Console](https://platform.claude.com) の API Keys で作る。
`sk-ant-` で始まる）を書く。docker compose は起動のたびに `.env` を読んでコンテナに渡すので、毎回 export する必要は無い。
`.env` は `.gitignore` 済み（commit しない）。キーを変えたら `.env` を書き換えて `docker compose up -d main` すれば、コンテナが作り直されて新しいキーになる。
起動する端末で `ANTHROPIC_API_KEY` を export していると、`.env` よりそちらが優先される（古いキーが残っていたら `unset ANTHROPIC_API_KEY`）。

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
docker compose up -d main             # 音声合成の VOICEVOX ENGINE も一緒に起動する
docker compose exec main bash          # 端末を増やすときも同じコマンド
```

`ROS_DOMAIN_ID` の既定は 150。同じネットワークで他の ROS 2 と混ざるときは、`.env` に `ROS_DOMAIN_ID=151` のように書く。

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
| `full.launch.py` | 全員のスキル（aruco・ocr・stamp・眠気）と BT（木 `trees/full_flow.xml`）。下の「全体の流れを動かす」 |
| `sim_full.launch.py` | ロボット・カメラ・Claude・VOICEVOX 無しで、`full.launch.py` と同じ木を試す |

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

## 全体の流れを動かす（カード・はんこ・眠気）

木は `trees/full_flow.xml`。

- カードが置かれたら: 待機姿勢 → カードに正対（`follow_marker`）→ 読む（`read_card`）→ 読み上げる（`speak_card`）→
  押印欄があれば、はんこを置き場から取って押し、置き場へ戻す → 待機姿勢 → カードが取り除かれるのを待つ
- 途中で失敗したら「あれ、どこだっけ」と言って待機姿勢に戻り、次のカードを待つ
- カードが無い間に眠気（`/drowsiness`）が 0.6 以上になったら眠気モーション（`sleep_motion`）。
  手振りで起きるか、カードが置かれたら終わる

スキルの一覧と木の図は [docs/integration/README.md](docs/integration/README.md)、評価の結果は
[docs/integration/full_flow_evaluation.md](docs/integration/full_flow_evaluation.md)、残っている問題は
[docs/integration/issue_log.md](docs/integration/issue_log.md)。

### ロボット無しで試す

模擬ハードウェア・move_group・偽のカード・本物のアームのスキル（aruco・stamp・眠気モーション）・眠気の計算を起動する。
カメラと Claude・VOICEVOX を使う部分（読む・読み上げる・押印欄を探す・カードの有無）は代役（`sim_stand_ins`）なので、料金も音も出ない。

```bash
ros2 launch jubilant_bringup sim_full.launch.py
```

別の端末で操作する（BT は起動の 20 秒後に動き出す）:

```bash
ros2 param set /sim_stand_ins card_present true     # カードを置く（false で取り除く）
ros2 param set /sim_stand_ins read_ok false         # 読めなかったことにする
ros2 param set /sim_stand_ins field_found false     # 押印欄が無いことにする
ros2 topic pub -r 10 /wake std_msgs/msg/Empty "{}"  # 手振りの代わりに起こす（Ctrl-C で止める）
```

眠くなる速さは本番の約 3 倍（`k_up:=0.1`）で、何もしないと約 9 秒でうとうと（0.6）、約 19 秒で眠る。
カード 1 枚は約 1 分（代役の時間を含む）。

| 引数 | 既定 | 内容 |
|---|---|---|
| `card_x`・`card_y`・`card_z`、`card_roll_deg` など | 0.30・0.05・0.05 m、0° | 偽のカードの中心（`base_link` 基準） |
| `k_up` | 0.1 | 眠くなる速さ（本番の既定は 0.03） |
| `use_stand` | true | はんこを置き場から取って戻す |
| `add_floor` | true | 眠気モーションの床を move_group に入れる |
| `add_tip_boxes` | false | 眠気モーションの先端の箱を move_group に入れる（true だと待機姿勢からどの計画も通らない） |
| `bt_delay` | 20.0 | BT の起動を遅らせる時間 [s] |

### 実機で動かす

最初はスキルを 1 つずつ確かめてから（手順 5）、BT に任せる（手順 6）。

#### 1. 用意するもの

- CRANE-X7（USB は `/dev/ttyUSB0`）と、手先の D435（USB 3 のポートに挿す）
- カード（ocr の `ocr_recognizer/test_docs/card/corner0.pdf` を印刷したもの）と、はんこ
- Claude の API キー（[Claude Console](https://platform.claude.com) の API Keys で作る。Billing にクレジットが要る）
- CRANE-X7 には非常停止ボタンが無い。動かしている間は、電源にすぐ手が届くところにいる

#### 2. ホストの準備（毎回）

① USB シリアルの待ち時間を 1 ms にする（しないと 200 Hz の制御が間に合わない。USB を挿し直すと元に戻る）

```bash
echo 1 | sudo tee /sys/bus/usb-serial/devices/ttyUSB0/latency_timer
```

`cat /sys/bus/usb-serial/devices/ttyUSB0/latency_timer` が `1` なら設定できている。ファイルが無いと言われたら、`ls /dev/ttyUSB*` で USB の名前を確かめる。

② チームのリポジトリへ移り、RViz を表示できるようにして、コンテナを起動する（VOICEVOX ENGINE も一緒に起動する。
デスクトップ版の VOICEVOX は閉じておく）。API キーは、セットアップで作った `.env` から渡る

```bash
cd ~/Documents/dp3_jubilant/robodesign2026_jubilant
xhost +local:docker
docker compose up -d main
```

`.env` を書き換えていたら、このときコンテナが作り直される（コンテナの中の `/workspace` に置いた bag などは消える）。

③ キーと VOICEVOX が届いているか確かめる（キーは画面に出さない）

```bash
docker compose exec main bash -c 'printenv ANTHROPIC_API_KEY | wc -c'    # 100 前後なら入っている。0 か 1 なら .env を確かめる
docker compose exec main bash -c 'curl -s https://api.anthropic.com/v1/models -H "x-api-key: $ANTHROPIC_API_KEY" -H "anthropic-version: 2023-06-01" | head -c 300; echo'
curl -s localhost:50021/version; echo                                     # 版が返れば VOICEVOX が動いている
```

2 つ目はモデルの一覧を取るだけで料金はかからない。`{"data":[{"type":"model",...` で始まればキーは有効、
`authentication_error` ならキーの書き間違い。クレジットの残高はこれでは分からない（足りないと `read_card` が失敗する）。

④ コンテナに入る（端末を増やすときも同じ）。リポジトリを更新したときだけ、中で `colcon build --symlink-install` する

```bash
docker compose exec main bash
```

#### 3. ロボットと D435 を起動する（コンテナの端末 1）

```bash
ros2 launch jubilant_bringup robot.launch.py port_name:=/dev/ttyUSB0
```

別の端末で確かめる:

```bash
ros2 topic hz /camera/infra1/image_rect_raw          # IR が出ている（ArUco 用）
ros2 topic hz /camera/color/image_raw                # カラーが出ている（ocr・stamp・手振り用）
ros2 param get /camera depth_module.emitter_enabled   # 0（IR プロジェクタが消えている）
```

端末 1 に、制御周期が間に合わない（overrun）警告が出続けていないことも見る（出続けるなら ① を確かめる）。

#### 4. はんこ置き場とカードの高さ

- **はんこ置き場**: ロボットの左前、根元から約 25 cm（`base_link` から見て、だいたい (0.12, 0.21) m）に、はんこを印面を下にして立てる。
  正確な位置は、手順 5 の「置き場の印付け」で決める
- **カードの高さ（`paper_z`）**: ロボットと同じ机に置くなら 0.0 のまま。手順 5 でカードを見せたとき
  `ros2 run tf2_ros tf2_echo base_link card_center` の z がほぼカードの表面の高さなので、ずれていれば `paper_z:=` で渡して起動し直す

#### 5. スキルを 1 つずつ試す（コンテナの端末 2・3）

BT を止めたまま（`bt_delay` を大きくすると、その間 BT は動かない）、遅い速さでスキルだけ起動する:

```bash
ros2 launch jubilant_bringup full.launch.py camera_model_confirmed:=true velocity_scale:=0.1 bt_delay:=100000
```

`ros2 action list | grep -E "watch_pose|read_card|stamp_card|sleep_motion"` でスキルがそろっているか見る。
スキルは次の形で呼ぶ（`<スキル名>` を入れ替える。途中で Ctrl-C を押すと取り消し）:

```bash
ros2 action send_goal /<スキル名> manipulator_bt_msgs/action/RunSkill "{}" --feedback
```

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

**置き場の印付け（初回だけ）**: グリッパを開いて（`position` は rad、0.52 が約 30°）はんこを指の間に持たせ、
値を小さくして少しずつ閉じて軽く握らせる（押す前に `stamp_card` が自分で握り直す）。そのあと `return_stamp` を呼ぶと、
机に当たるまで下ろして置くので、置いた位置に印を付ける（置き場にはインクが付くので、紙かテープを貼っておく）。

```bash
ros2 action send_goal /crane_x7_gripper_controller/gripper_cmd control_msgs/action/ParallelGripperCommand "{command: {name: [crane_x7_gripper_finger_a_joint], position: [0.52]}}"
```

#### 6. BT で通す

`bt_delay` を外して（既定の 10 秒）起動し直す。最初は遅い速さで:

```bash
ros2 launch jubilant_bringup full.launch.py camera_model_confirmed:=true velocity_scale:=0.1
```

- 待機姿勢へ行ったあと、カードを置くと 正対 → 読む → 読み上げ → 押印 → 待機姿勢 → カードを取り除くのを待つ
- カードを置かずに約 30 秒たつと うとうとして眠気モーションに入る。手を振るか、カードを置くと終わる
- 問題が無ければ、`velocity_scale` を既定の 0.2 に戻す

`camera_model_confirmed:=true` を付けないと、眠気モーションは動かない（sleep-model の安全のための確認）。

| 引数 | 既定 | 内容 |
|---|---|---|
| `paper_z` | 0.0 | カードの表面の高さ（`base_link` 基準 [m]） |
| `use_stand` | true | はんこを置き場から取って戻す。false なら はんこは人が手に持たせたまま |
| `camera_model_confirmed` | false | 眠気モーションを動かしてよいか |
| `hover_offset` | 0.25 | カードからカメラまでの距離 [m] |
| `velocity_scale` | 0.2 | アームの速さ（最大に対する割合）。最初は小さくして試す |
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

端末 2 には、BT が呼んだスキルが `[RunSkill] 〜 を開始`・`〜: 成功` のように出る。

#### 7. 止める

① カードを置いていない（BT が待っている）間に、アームを休めの姿勢（`home`）へ動かす。立てた姿勢のまま止めると、力が抜けて腕が倒れることがある

```bash
ros2 action send_goal /home_pose manipulator_bt_msgs/action/RunSkill "{}"
```

② 端末 2（`full.launch.py`）、端末 1（`robot.launch.py`）の順に Ctrl-C で止める。使い終わったら `docker compose stop`（main と VOICEVOX を止める）。

#### 気をつけること

- **`full.launch.py` と同時に起動しないもの**: `aruco.launch.py`（`arm_skill_server` と BT が 2 つになる）、
  ocr の `ocr_node`（同じカードを 2 回読み、Claude の料金も 2 回かかる）、sleep-model の `sleep_expression`・
  `hardware_sleep_expression`（自分でアームを動かす）、stamp の `press_stamp_server` の単独起動
- 眠気モーションの先端の箱は入れていない（`add_tip_boxes:=false`）。手先のライトや大きい指との干渉は見ていないので、
  最初の眠気モーションは手を添えられる距離で見る
- LED は `full.launch.py` では有効にしていない
- API キーは `.env` だけに書く（commit しない・チャットに貼らない）。漏れたら Console で削除して作り直し、`.env` を書き換える

実機ではまだ確かめていないこと（カメラの合わせ方、はんこ置き場の指の開閉、200 Hz での眠気モーションなど）は
[docs/integration/issue_log.md](docs/integration/issue_log.md) にある。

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
