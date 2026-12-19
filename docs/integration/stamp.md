# stamp への変更依頼（Claude Code 向け）

対象: https://github.com/2026-robodesign-jubilant/stamp

このファイルは、stamp リポジトリを開いた Claude Code への指示書。
チーム共通の約束は [README.md](README.md) にあり、**先に読むこと**。特に「2. スキルの書き方」「3. 守ること」「5. スキルの一覧」。

## いまの状態（2026-12-19）

ReBot-dev の PR #7（`feat/run-skill`）でスキル版ができ、main に入っている（`team.repos` は `693fd25`）。**この指示書と違うところ**:

- 押す動作は、C++ の `press_stamp` のスキル版ではなく、紙に当たるまで下ろす Python の `press_stamp_contact_server.py`（アクション名は同じ `press_stamp`）
- RunSkill のスキルは `stamp_bt_skills.py` が出し、stamp の中のアクションを中継する: `find_stamp_field`（→ `find_field`）・
  `stamp_card`（→ `press_stamp`）・`take_stamp`・`return_stamp`（→ `stamp_tool`。はんこ置き場から取る・戻す）。
  RunSkill のスキル名は `press_stamp` ではなく `stamp_card`
- `stamp_skills.launch.py` は `bt_skills:=true`（既定）でスキルも起動する。`publish_mount` もそこから渡せる
- `card_target_publisher` は、`bt/card_visible`・`bt/card_toward_robot`（カードの有無と向き。木が使う）、
  `follow_marker` 用の TF `card_view`、見つけた欄を覚えておく `hold_target` も出す
- 取り消し: `stamp_card` は中継なので「持ち上げる前に `context.canceled()`」は当てはまらない。紙に当たったあとに取り消すと、
  `press_stamp` 側が持ち上げて待機姿勢に戻ってから CANCELED を返す（模擬アームで確認）
- チームの構成で使う引数（`center_frame`・`view_frame`・`init_pose`）と `stamp.repos` は、PR #8 で足した（main に入っている）
- **決まっていないこと**: TF `card_center` を aruco_follower と stamp のどちらが出すか（[full_flow_evaluation.md](full_flow_evaluation.md) の問題 3）

スキルの成否は [README.md](README.md) の「5. スキルの一覧」を見ること。

**以下は依頼した時点の指示書（記録）。作業は済んでいるので、もう一度 Claude Code に渡さないこと。**

## このリポジトリの役割

チームの流れの3番目。ocr がカードを読み上げたあと、カードの押印欄を探し、はんこを押す。

- `find_stamp_field`: カードの押印欄を見つけ、TF `target_0` を出す（アームは使わない）
- `press_stamp`: `target_0` にはんこを押して持ち上げ、待機姿勢に戻る（アームを使う）

2つのスキルの間の受け渡し（押す位置）は、今と同じく **TF `target_0`** で行う。

## いまの状態と問題

- `find_field`（`card_target_publisher.py`）と `press_stamp`（`press_stamp_server.cpp`）は、独自の型
  `stamp_skill_msgs/action/FindField`・`PressStamp` のアクションサーバになっている。
  **チームの木の `RunSkill` が呼べるのは `manipulator_bt_msgs/action/RunSkill` だけ** なので、このままでは木から呼べない
- どちらも goal に値（`field_type`、`timeout`、`target_frame`、`press_depth`、`velocity_scale`）を持つが、RunSkill の goal は空
- `card_target.launch.py` は、手先からカメラへの static TF（`camera_mount_tf`）を出す。チームでは URDF（`demo.launch.py use_d435:=true`）が
  カメラの TF を出すので、両方が出ると同じフレームに親が2つになる

## やること

convert-to-bt-skill の手順（[SKILL.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/SKILL.md)）に従う。
`press_stamp` は C++ なので [references/cpp.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/references/cpp.md)、
`find_field` は Python なので [references/python.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/references/python.md) を読む。
どちらも「独自のアクションサーバを BT の形に合わせる」場合にあたる。

### 1. 開発用の取り込みを足す

- `manipulator_BehaviorTreeController` を、単体開発用に取り込めるようにする。
  `.repos` ファイル（crane_x7_ros・crane_x7_description・manipulator_BehaviorTreeController を固定コミットで）を足し、README の手順を
  `git clone` の羅列から `vcs import` に揃えてよい。リポジトリの中には置かない（`.gitignore`）
- `crane_x7_stamp/package.xml` に `<depend>manipulator_bt</depend>`（C++）を足す。`find_field` のスキル版を Python で書くなら、
  それを置くパッケージに `<exec_depend>manipulator_bt_py</exec_depend>`

### 2. `press_stamp` のスキル版を足す（C++）

- 元の `press_stamp_server`（PressStamp 型）は **残す**。動作の中身（印面の真上 → 押す → 止める → 持ち上げる → 待機姿勢）は、
  元とスキル版で1か所を共有する（クラスをヘッダに移すなど。SKILL.md の「2. 動作の中身を共有する形にする」）
- スキル版の実行ファイルを足す（名前の例: `press_stamp_skill_server`）。action_name は **`press_stamp`**
  - goal の値はノードのパラメータにする: `target_frame`（既定 `target_0`）、`press_depth`、`velocity_scale`（既存のパラメータがあればそれを使う）
  - 成功: 押して持ち上げ、待機姿勢に戻った。失敗: TF が無い・届かない・直線で押せない（今の abort と同じ）
  - `stop()`: 動いている軌道を止める（`MoveGroupInterface::stop()`）
- **取り消されたときに持ち上げてから止まる、今の動きを保つ**。`SkillServer` は、`run` が `context.canceled()` を呼んで取り消しに気づくまで
  `stop()` を繰り返し呼ぶので、**持ち上げる前に必ず `context.canceled()` を呼ぶ**こと（呼ばないと持ち上げの動きも止められる）
- 元の `press_stamp_server` とスキル版は、action 名が同じ `press_stamp` になるので **同時に起動しない**。README に書く

### 3. `find_field` のスキル版を足す（Python）

- 元の `find_field`（FindField 型）と `auto_find` の動きは **残す**
- スキル版の action_name は **`find_stamp_field`**。`field_type` は `stamp` 固定（パラメータ `field_type`、既定 `stamp`）、`timeout` もパラメータ
- 成功: 押印欄を見つけ、TF `card → target_0` を出した。失敗: カードが `timeout` 以内に止まって見えない・欄が無い・Claude の失敗
- 結果（位置・mm・ラベル）は RunSkill では返せないので、ログに出す。`press_stamp` は TF `target_0` を読む
- アームを動かさないので `stop()` は「探すのをやめる」だけでよい（取り消しで Claude の返事を捨てて抜ける）
- 実行中も取り消しと画像を受け取れるように、`MultiThreadedExecutor` と `ReentrantCallbackGroup` を使う（今の作りを保つ）

### 4. launch

- `stamp_skills.launch.py` に、スキル版を起動する引数を足す（例: `use_bt_skills:=true` でスキル版、`false` で今の FindField / PressStamp 版）。
  既定は今の動きのまま
- **カメラの static TF を出さない引数を launch の外から指定できるようにする**（`card_target.launch.py` の `publish_mount` を `stamp_skills.launch.py` からも渡せるように）。
  チームでは `publish_mount:=false`、`image_topic:=/camera/color/image_raw`、`camera_info_topic:=/camera/color/camera_info` を渡す
- `demo.launch.py`（move_group）は、このリポジトリの launch に含めない（チームの launch が起動する）

## やらないこと

- 押す動作そのもの（姿勢・速さ・寸法の計算）を変えない
- `stamp_skill_msgs` を消さない（元の実行ファイルが使う）
- 木（XML）と、全体を起動する launch は書かない（チームのリポジトリが持つ）
- crane_x7_ros などをリポジトリにコピーしない

## 持ち主に確認すること

- はんこを最初にどうやって掴ませるか（人が手で持たせる、開閉のスキルを別に作る、など）。チームで決める（[README.md](README.md) の 7）
- 押印欄の位置がカードで決まっているなら、Claude を呼ばずに `stamp_point_mm` で固定するか（1枚あたり Claude の呼び出しが1回減る）

## 確かめること

SKILL.md の「7. 確かめる」に従う。シミュレーションは1つずつ（PC の負荷に注意）。

1. ビルドが通る。元の実行ファイルとスキル版の両方ができている
2. 元の `press_stamp_server` と `find_field` が今までどおり動く（README の 2026-11-30 の確認と同じ手順）
3. `use_mock_components:=true` と `use_fixed_target:=true`、`paper_z:=0.05` で、
   `ros2 action send_goal /press_stamp manipulator_bt_msgs/action/RunSkill "{}"` が成功する。動作中に取り消すと、持ち上げてから止まる
4. 合成画像で `ros2 action send_goal /find_stamp_field manipulator_bt_msgs/action/RunSkill "{}"` が成功し、TF `target_0` が出る

## 報告

SKILL.md の「報告のしかた」の形でまとめる。確かめられなかったこと（実機・カメラ）はそのまま書く。
