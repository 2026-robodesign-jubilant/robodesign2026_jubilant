# 全体の木（full_flow）の評価と問題点（2026-12-19）

aruco_follower・ocr・stamp・crane-x7-sleep-model の全スキルを、1 本の BT（`jubilant_bringup/trees/full_flow.xml`）で動かし、
模擬アームで評価した結果と、見つかった問題をまとめる。

## 1. 作ったもの（このブランチ `feat/full-flow-tree`）

| ファイル | 内容 |
|---|---|
| `jubilant_bringup/trees/full_flow.xml` | 全体の木。stamp の `trees/read_and_stamp.xml`（ReBot-dev）を元に、カードを待つ間の眠気モーションを足した |
| `jubilant_bringup/launch/full.launch.py` | 実機用。robot.launch.py のあとに起動。arm_skill_server・ocr の skill_server・stamp_skills・sleep_model・bt_inputs・bt_executor |
| `jubilant_bringup/launch/sim_full.launch.py` | 模擬アーム用。カメラと Claude・VOICEVOX を使う部分は代役 |
| `jubilant_bringup/bt_inputs.py` | `/drowsiness`（Float32）を `bt/drowsiness`（Float64）に移す。bt_executor の `float_inputs` は Float64 しか読まないため |
| `jubilant_bringup/sim_stand_ins.py` | 代役: `read_card`・`speak_card`・`say_*`（ocr）、`find_field`（stamp）、`bt/card_visible`・`bt/card_toward_robot`（カメラ） |

### 木の流れ

```mermaid
graph TD
  S[待機姿勢 watch_pose] --> W{カードがある？<br/>card_visible かつ card_toward_robot}
  W -- ある --> H[watch_pose → follow_marker → read_card（2 回まで）→ speak_card]
  H --> F{find_stamp_field}
  F -- 見つけた --> P[say_stamp_start → take_stamp → stamp_card → return_stamp → say_stamp_done]
  F -- 無い --> N[say_no_field]
  P --> R[watch_pose → カードが取り除かれるまで待つ]
  N --> R
  H -- 途中で失敗 --> L[say_lost] --> R
  R --> W
  W -- 無い・drowsiness ≥ 0.6 --> Z[sleep_motion<br/>カードが置かれたら取り消す]
  Z --> W
```

- 眠気モーションは、カードを待っている間だけ（`ReactiveSequence` でカードの有無を見続け、置かれたら `sleep_motion` を取り消す）
- しきい値 `sleep_threshold` は木の中で 0.6（drowsiness_node が drowsy にする値）
- `sleep_motion` を取り消すとアームは睡眠姿勢で止まるので、カードを扱う前に必ず `watch_pose` へ行く
- 待機姿勢へ行けなくても木は終わらせない（`ForceSuccess`）

### 使ったブランチ（評価した時点。どれも今は `team.repos` のコミットに入っている）

| リポジトリ | ブランチ |
|---|---|
| aruco_follower | main（df27d7e） |
| manipulator_BehaviorTreeController | main（1958ab6） |
| ocr | `fix/read-card-stale-text`（`feat/run-skill` = PR #7 ＋ 前の文章を消す修正） |
| stamp | `feat/team-integration`（`feat/run-skill` = PR #7 ＋ `center_frame`・`init_pose` など） |
| crane-x7-sleep-model | `feat/sleep-motion-skill`（`feat/wave-realsense-ros` ＋ `sleep_motion`） |

## 2. 評価のしかた

- Docker イメージ `robodesign2026_jubilant-main`、シミュレーションは 1 つずつ・RViz なし・時間制限つき
- `sim_full.launch.py`: 模擬の ros2_control（mock_components）＋move_group、偽のカード（base_link から (0.30, 0.05, 0.05) m）、
  本物のスキル（`watch_pose`・`follow_marker`・`find_stamp_field`〔中継〕・`take_stamp`・`stamp_card`・`return_stamp`・`sleep_motion`、眠気の計算）
- 代役: `read_card`（3 秒）・`speak_card`（3 秒）・`say_*`（1 秒）・`find_field`（2 秒、押印欄はカードの中心から +3 cm）、カードの有無
- 眠くなる速さ `k_up:=0.1`（本番の既定は 0.03）。手振りの代わりに `/wake` を 10 Hz で流した

## 3. 結果

| # | 場面 | 結果 |
|---|---|---|
| 1 | カードを置く → 全部の流れ | 成功。watch_pose → follow_marker → read → speak → find → say → take → stamp_card（12.6 秒）→ return → say → watch_pose。1 枚 約 33 秒（代役の分を含む） |
| 2 | カードを取り除く → 眠くなる → `/wake` で起こす | 成功。取り除いて 0.4 秒で `sleep_motion` 開始。`/wake` から約 16 秒で元の姿勢へ戻り、成功 |
| 3 | 眠気モーションの途中でカードを置く | 成功。カードが見えてから 0.1 秒以内に `sleep_motion` を取り消し（FollowJointTrajectory の goal も取り消し）、0.3 秒後に `watch_pose` を開始。睡眠姿勢から待機姿勢へ 2.8 秒。そのあと 1 周通った |
| 4 | 読めない（`read_card` が 2 回とも失敗） | 成功。`say_lost` → `watch_pose` → カードが取り除かれるのを待つ |
| 5 | カードを机の高さ（z = 0）に置き、眠気モーションの床あり・なし | どちらも押せた（先端の箱なしのとき） |

最初の試行では、**1 回目の `watch_pose` から計画できず、木がすぐ終わった**（下の問題 1）。先端の箱を共有の move_group に入れないようにし、
木を待機姿勢の失敗で終わらないようにしてから、上の結果になった。

## 4. 問題点

### 実機の前に直す必要があるもの

**1. 眠気モーションの先端の箱が、aruco の待機姿勢で上腕と重なる（模擬で確認）**
- sleep-model（`hardware_sleep_expression` と `sleep_motion_server`）は、起動するとすぐ、手先に RealSense・ライト・指を覆う大きめの箱を
  move_group に登録する。move_group はチームで 1 つなので、ほかのスキルの計画にも効く
- aruco の `watch_pose`（`[0, 90, 0, -160, 0, -50, 90]`）では、この箱が `crane_x7_upper_arm_fixed_part_joint_cover_r_link` と重なり、
  出発点が「衝突している」になって **すべてのアームのスキルが計画できない**（`CheckStartStateCollision`）
- 今は `full.launch.py`・`sim_full.launch.py` で `add_tip_boxes:=false` を既定にして避けている。その代わり、眠気モーションの計画で
  先端のライトとの干渉を見なくなる
- 直し方の案（crane-x7-sleep-model の持ち主と相談）: 箱を `sleep_motion` の実行中だけ登録して、終わったら外す／箱を実物に合わせて小さくする／
  チームの URDF（`use_d435:=true`）にライトを足す

**2. 先端の箱と D435 の `camera_link` が重なる（模擬で確認。sleep-model の PR #1 で対処済み）**
- チームの URDF は D435 を持つので、箱の中に `camera_link` が入り、眠気モーションの計画が一度も通らない
- `sleep_motion_server` に `extra_touch_links`（`sleep_model.launch.py` の既定 `[camera_link]`）を足して避けた

**3. TF `card_center` を 2 か所が出す（コードで確認。両方を出しての試験はしていない）**

| | aruco の `card_tf` | stamp の `card_target_publisher` |
|---|---|---|
| 画像 | IR（infra1） | カラー |
| TF | `camera_infra1_optical_frame → card_center` | `camera_color_optical_frame → card → card_center → card_view` |
| 中心の求め方 | 四隅のマーカの中心 4 点に平面を当てる | カード全体の姿勢から、紙の寸法の半分ずらす |
| 出さないとき | マーカが 1 個でも欠けたら出さない（追う側を「見失った」にするため。aruco の docs/plan.md の I4） | カードが見えている間は出す |

- 両方が出ると、`card_center` の親が 2 つになり、新しく来たほうで上書きされる。`follow_marker` の目標が 2 つの推定（IR とカラーの校正の誤差のぶん）の間で跳ぶ。
  また、IR でマーカが欠けて `card_tf` が止まっても、カラー側が出し続けるので、aruco の「欠けたら見失ったにする」が効かなくなる
- 名前だけの問題ではなく、**どちらのカメラをカードの上に持っていくか** の違い:
  - aruco の方法（チームの `aruco.launch.py`）: `marker_frame:=card_center`、IR、`approach_yaw:=90`、`hover_offset:=0.25`。カードの上に来るのは IR カメラ
  - stamp の方法（stamp の PR #7 の `read_and_stamp.xml`・README）: `marker_frame:=card_view`、`hover_offset:=0.30`。`card_view` は `card_center` を面内で 90° 回し、
    カメラの取り付け位置のぶんずらした点で、カラーカメラが紙の中心の上に来て、長い辺が画像の横になる（モックの腕と仮想カメラでのみ確認されている）
- `full.launch.py` は aruco の方法にし、最初は stamp 側を `center_frame:=stamp_card_center` にしていた（stamp の PR #8 で足した引数）。
  2026-12-19 に aruco の方法に決め、`center_frame:=''`（stamp は `card_center` も `card_view` も出さない）にした（[issue_log.md](issue_log.md) の 5）
- stamp の方法に決まれば、`arm_skill_server` を `use_card:=false marker_frame:=card_view hover_offset:=0.30` で起動し、`card_tf` は使わない。
  その場合、マーカが欠けたときに stamp 側が出すのをやめるか、`approach_yaw` が合うか（`card_view` は既定の -90° を前提にしている）を確かめる
- どちらにするかは aruco と stamp の持ち主で決める（問題 5 とつながっている）

**4. チームのワークスペースへの取り込み（済み。経緯として残す）**
- 2026-12-19 に ocr・stamp・crane-x7-sleep-model の PR がマージされ、`team.repos` に足した（ocr・stamp は main、crane-x7-sleep-model は `feat/wave-realsense-ros` の `56b4ed7`）。
  aruco_follower と BT は main のまま。以下は足す前に書いた、それぞれが要った理由

  | リポジトリ | main のままだと | 要るブランチ |
  |---|---|---|
  | ocr | スキルが古いアクション `read_text`・`speak` で、`read_card` などが無い | `feat/run-skill`（PR #7）＋ `fix/read-card-stale-text` |
  | stamp | `stamp_card`・`take_stamp`・`bt/card_toward_robot` などが無い | `feat/run-skill`（PR #7）＋ `feat/team-integration` |
  | crane-x7-sleep-model | crane_x7_ros をファイルごと同梱していて、colcon が `Duplicate package names` でワークスペース全体のビルドを止める。`arm_control` に package.xml も無い | `feat/wave-realsense-ros` ＋ `feat/sleep-motion-skill` |

- **stamp の `feat/run-skill` だけを入れると、問題 3 が黙って戻る。** ROS 2 の launch は宣言されていない引数を渡されてもエラーにしないので、
  `full.launch.py` が渡す `center_frame`・`init_pose` が無視され、`card_center` は 2 つに、押したあとの姿勢は stamp 自身の待機姿勢になる
- `jubilant_bringup` は `ocr_skills`・`crane_x7_stamp`・`stamp_skill_msgs`・`arm_control` に依存するようになった（exec_depend）。
  それらが無くても `jubilant_bringup` のビルドは通り、README の `rosdep install -r` も警告だけで続くが、`full.launch.py`・`sim_full.launch.py` は起動したところで
  `PackageNotFoundError` で止まる（`aruco.launch.py` などには影響しない）
- crane-x7-sleep-model の `feat/wave-realsense-ros` は crane_x7_ros を submodule にしている。チームは `--recursive` を付けずに取り込むので中身は空のままで重ならないが、
  `docs/integration/README.md` の「submodule をチームで使わない」とは少し食い違う
- 固定するコミット: PR のブランチのコミットに固定すると、squash でマージされてブランチが消えたとき `vcs import` で取れなくなるおそれがある。
  各 PR が main に入ってから、main のコミットに固定する。順番は、各リポジトリの PR → `team.repos` → このブランチ（`team.repos` と同じ PR でもよい）

**5. カメラの合わせ方が決まっていない（未確認）**
- `follow_marker` はチームの設定（IR、`hover_offset` 0.25 m、`approach_yaw` 90、`card_center`）で正対する。
  stamp の PR は、カラーで読むために `card_view`・`hover_offset` 0.30 m・1280x720 を求めている。カラーは IR より画角が狭く、
  0.25 m ではカードが画面からはみ出すおそれがある（ocr が読めない）
- `robot.launch.py` はカラーの解像度を指定していない。ocr は 1280x720 が要るが、手振り（MediaPipe）は小さい画像を前提にしている
  （`full.launch.py` は手振りにもカラーを渡している。1280x720 だと手振りの処理が重い）

**6. 「カードがある」の合図が、腕のカラーカメラ頼み（未確認）**
- `bt/card_visible`・`bt/card_toward_robot` は stamp の `card_target_publisher` がカラー画像から出す。
  眠気モーション中は腕が睡眠姿勢で、カメラが机のカードを見ていないかもしれない。そのとき、カードを置いても眠気モーションは取り消されず、
  手振りで起こすまで待つことになる
- aruco の `card_tf`（IR）も別にカードを見ているので、「カードがある」の判定が 2 つのカメラで食い違うことがある

### 決めることがあるもの

**7. カードを扱っている間も眠気が上がり、取り除くとすぐ眠る（模擬で確認）**
- 模擬（`k_up:=0.1`）では、最初のカードの前に `asleep` になり、カードを扱っている間も `asleep` のまま。カードを取り除いて 0.4 秒で眠気モーションに入った
- aruco・stamp の動きは `activity_monitor` が「動かされた」と数え、眠気が増えにくくなるだけで、下がりはしない
- チームの README の「動くほど眠くなりにくい」の件と合わせて決める。木の側で「カードのあと N 秒は眠らない」とすることもできる

**8. Claude の呼び出しと時間**
- 1 枚あたり、ocr の `read_card`（読み直しで最大 2 回）＋ stamp の `find_stamp_field` で 2〜3 回。
  PR の記録では読む約 8 秒・読み上げ約 40 秒なので、実機の 1 周は 90 秒前後になりそう
- 押印欄の位置が決まっているなら、stamp の `stamp_point_mm` で Claude を 1 回減らせる

**9. 一緒に起動してはいけないもの**
- `full.launch.py` と同時に起動しない: `aruco.launch.py`（arm_skill_server・bt_executor が 2 つ）、ocr の `ocr_node`（同じカードを 2 回読む）、
  sleep-model の `sleep_expression`・`hardware_sleep_expression`（自分でアームを動かす）、stamp の `press_stamp_server` の単独起動

**10. 制御の周期**
- sleep-model は実機を 50 Hz で動かす前提で調整されている。チームの `robot.launch.py` は 200 Hz。眠気モーションの揺れ・呼吸が同じに見えるかは未確認

### 小さなもの

- **11.** `sim_full.launch.py` は Ctrl-C から 8 秒では止まりきらないことがある。強制終了すると子のノードが残り、同じ `ROS_DOMAIN_ID` の次の試験に混ざる
  （action に応答が 2 つ返り、`unknown goal response` が出て失敗する）。試験ごとに `ROS_DOMAIN_ID` を変えるか、終わりを待つ
- **12.** チームの文書（`docs/integration/README.md` のスキル一覧）は `read_aloud`・`press_stamp` のままだった。実際は `read_card`＋`speak_card`、`stamp_card`
  （ocr・stamp の PR #7。読む・読み上げる順番は BT で管理する、と決めた）。このブランチで、スキル一覧と各指示書の冒頭の「いまの状態」を直した
- **13.** `/drowsiness` の Float32 は、BT リポジトリを変えずに `bt_inputs` で Float64 に移した
- **14.** stamp の `hold_target` は、押印欄を見つけたあとカードが動かない前提
- **15.** 手振りの MediaPipe の venv の場所は、docker-compose で `ARM_CONTROL_ROOT=/opt/mediapipe` にした（前の entrypoint.sh のリンクは、crane-x7-sleep-model の `wave_webcam.launch.py` が `launch/` に移ったため効かなくなっていた）

## 5. 確かめていないこと

- 実機・D435 でのすべて（正対、カラーでの読み取り、押印の位置、カードの有無の合図、手振り）
- 本物の Claude・VOICEVOX を使った通し（代役で置き換えた）
- はんこ置き場（`use_stand:=true` の `take_stamp`・`return_stamp`）の実機。評価のときは何もせずに成功する設定だった（2026-12-19 に既定を true にし、模擬で 1 枚通った。1 枚 約 58 秒）
- LED（`led_serial_node`）、Groot での木の表示
- `full.launch.py` の起動（`--show-args` とビルドだけ確認）

## 6. 試し方

```bash
ros2 launch jubilant_bringup sim_full.launch.py
ros2 param set /sim_stand_ins card_present true      # カードを置く
ros2 param set /sim_stand_ins card_present false     # 取り除く
ros2 param set /sim_stand_ins read_ok false          # 読めなかったことにする
ros2 topic pub -r 10 /wake std_msgs/msg/Empty "{}"   # 手振りの代わりに起こす
```
