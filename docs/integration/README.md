# 各リポジトリへの統合の依頼（Claude Code 向け）

チームの流れ（[BT_state_transition.md](../BT_state_transition.md)）を BT で動かすために、
各メンバーのリポジトリに必要な変更を、Claude Code に渡す指示書としてまとめたもの。

**使い方（人間向け）**: 自分のリポジトリを開いた Claude Code に、次のように頼む。

```
https://github.com/2026-robodesign-jubilant/robodesign2026_jubilant/blob/main/docs/integration/<自分のリポジトリ>.md
の指示に従って、このリポジトリを書き換えて
```

| リポジトリ | 指示書 | 状態（2026-12-19） |
|---|---|---|
| [aruco_follower](https://github.com/2026-robodesign-jubilant/aruco_follower) | [aruco_follower.md](aruco_follower.md) | 済み（main。BT の版の固定を `43e144a` に更新） |
| [ocr](https://github.com/2026-robodesign-jubilant/ocr) | [ocr.md](ocr.md) | 済み（main。PR #7・#8）。スキルは `read_aloud` ではなく `read_card`・`speak_card`・`say_<名前>` に分けた |
| [stamp](https://github.com/2026-robodesign-jubilant/stamp) | [stamp.md](stamp.md) | 済み（main。PR #7・#8）。スキルは `find_stamp_field`・`take_stamp`・`stamp_card`・`return_stamp` |
| [crane-x7-sleep-model](https://github.com/2026-robodesign-jubilant/crane-x7-sleep-model) | [crane-x7-sleep-model.md](crane-x7-sleep-model.md) | 済み。ただし main ではなく、持ち主のブランチ `feat/wave-realsense-ros`（同梱をやめてパッケージにした）に `sleep_motion` の PR #1 をマージしたもの |

**どの指示書の作業も済んでいて、`team.repos` に入っている。指示書は依頼した時点の記録として残しているので、もう一度 Claude Code に渡さないこと。**
実際にできた形が指示書と違うところは、各指示書の冒頭の「いまの状態」と、下の「5. スキルの一覧」に書いた。
全スキルを 1 本の木でつないで評価した結果は [full_flow_evaluation.md](full_flow_evaluation.md)、残っている問題と対応は [issue_log.md](issue_log.md) にある。

この README は、どの指示書からも参照する **チーム共通の約束** を書く。

---

## 1. 全体の流れ

```mermaid
graph LR
  subgraph 各メンバーのリポジトリ（スキル）
    A["aruco_follower<br/>follow_marker など"]
    O["ocr<br/>read_card / speak_card / say_*"]
    S["stamp<br/>find_stamp_field / take_stamp<br/>stamp_card / return_stamp"]
    Z["crane-x7-sleep-model<br/>sleep_motion<br/>＋ 眠気の計算（/drowsiness）"]
  end
  BT["bt_executor（チームの木）"] == RunSkill ==> A
  BT == RunSkill ==> O
  BT == RunSkill ==> S
  BT == RunSkill ==> Z
  Z -. "/drowsiness（木の判断に使う）" .-> BT
  CAM["D435<br/>IR: /camera/infra1/image_rect_raw<br/>カラー: /camera/color/image_raw"] --> A
  CAM --> O
  CAM --> S
```

1. ArUco（カードの四隅マーカ）を見つけて正対する（aruco_follower）
2. カードを読んで、日本語で読み上げる（ocr）
3. 押印欄を探して、はんこを取り、押して、戻す（stamp）。その前後の言葉は ocr の `say_*`
4. カードを扱っていないときに眠気が一定以上なら、眠気モーションをする（crane-x7-sleep-model）

「いつ・どれを動かすか」はチームの木（BT）が決める。各リポジトリは「呼ばれたら1回の動作をして、成否を返す」スキルを提供するだけ。

## 2. スキルの書き方（必読）

スキルは、BT リポジトリ [manipulator_BehaviorTreeController](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController) の
`SkillServer` を使って書く。既存のノードからスキル版を足す手順は、Claude Code のスキル **convert-to-bt-skill** にまとまっている。

- 手順: [convert-to-bt-skill/SKILL.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/SKILL.md)
- Python（rclpy）: [references/python.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/references/python.md)
- C++（MoveGroupInterface）: [references/cpp.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/references/cpp.md)
- 人間向けの解説: [docs/usage.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/docs/usage.md)

手引きとサンプルの Python 版は、BT リポジトリの main（`1958ab6`）で、MoveItPy ではなく move_group（`MoveGroupClient`）を使う形になっている（下の 4）。

**Claude Code へ**: 作業を始める前に、BT リポジトリを作業中のワークスペースの `src/` に clone し、
`src/manipulator_BehaviorTreeController/.claude/skills/convert-to-bt-skill/SKILL.md` と、言語に合う `references/` を読んでから手を付けること。
スキルのファイルを自分のリポジトリにコピーしてコミットしない（BT リポジトリ側の更新と食い違う）。

## 3. 守ること

| 約束 | 理由 |
|---|---|
| スキルは `manipulator_bt_msgs/action/RunSkill` のアクションサーバにする（`SkillServer` を使う）。独自のアクション型は木から呼べない | 木の `RunSkill` ノードが呼べるのはこの型だけ |
| RunSkill の goal と result には値の欄が無い。入力は **ノードのパラメータ** で渡し、スキルの間の受け渡しは **TF や topic**、またはスキルの中で済ませる | BT で値を運ばない設計にしている |
| **元の実行ファイルは残し、スキル版を別の実行ファイルとして足す**。各自の単体試験はこれまでどおり続ける | 持ち主の開発を止めない |
| `crane_x7_ros`・`crane_x7_description`・`manipulator_BehaviorTreeController` を **リポジトリの中に置かない**（ファイルとして同梱しない・submodule をチームで使わない）。単体開発用には `.repos` と `.gitignore` で取り込む（aruco_follower の `main.repos` と同じ形） | チームは `team.repos` で1回だけ取り込む。二重に入ると colcon が `Duplicate package names` で止まる |
| チームの構成では、BT から呼ばれたとき以外に **アームを動かさない**（自分のタイマーやトピックの変化で勝手に動くノードを起動しない） | アームを同時に2つの動作が動かすと、軌道が上書きし合う。BT の `RunSkill` は arm を1つずつにするが、BT の外の動きは止められない |
| すべてのパッケージは colcon でビルドできる ROS 2 パッケージにする（`package.xml` があり、`ros2 run` / `ros2 launch <パッケージ>` で起動できる） | チームの launch から起動するため |
| API キーなどの秘密は、リポジトリに入れない。手元の `.env`（`.gitignore` 済み）か環境変数で受け取る | リポジトリに残さない |

## 4. チームの実行環境（前提）

- ROS 2 Jazzy。ロボットと MoveIt と D435 は、チームの `ros2 launch jubilant_bringup robot.launch.py port_name:=/dev/ttyUSB0` で起動する
  （`crane_x7_examples` の `demo.launch.py` と同じ部品で、D435 の設定だけが違う）
  - **move_group が動いている**。アームの経路の計画・実行・検証（IK・衝突）は、この move_group（1 つ）に頼む。
    周りの状況（障害物・手に持っている物）と MoveIt の設定を、全スキルで共有するため。
    BT は「いつ・どれを動かすか」、move_group は「どう動くか」を受け持つ（Nav2 と同じ分け方）
  - **MoveItPy は使わない**（MoveIt をもう 1 つ持つことになり、周りの状況も設定も共有されない）。
    C++ は `MoveGroupInterface`、Python は move_group のアクション（`/move_action`、`/execute_trajectory`）と
    サービス（`/compute_ik`、`/check_state_validity` など）を使う。aruco_follower の `arm.py` が Python の例
  - 計画した軌道を `FollowJointTrajectory` で直接送ってよいのは、次の 3 つを守るときだけ:
    (1) BT のスキルとして動かす（勝手に動かさない）、(2) `stop()` で自分が送った goal を取り消す、
    (3) 点と点の間・速さが関節の制限内に収まるのは送る側の責任
- カメラは手先の D435。topic は次のとおり:
  - IR（infra1）: **`/camera/infra1/image_rect_raw`**、`/camera/infra1/camera_info`。カラーより画角が広い（約 87×58°）。ArUco はこちらで見る
  - カラー: **`/camera/color/image_raw`**、`/camera/color/camera_info`
  - **IR プロジェクタは消している**（深度は使わない）。深度や IR のドット模様が要るなら、チームに相談する
- カメラの TF: 手先から `camera_link` までは URDF（`use_d435:=true`）が、そこから先の光学座標系（`camera_infra1_optical_frame`、
  `camera_color_optical_frame` など）はカメラのドライバが出す。**自分でカメラの static TF を出さない**（同じフレームを2か所から出すことになる）
- 画像 topic・カメラのフレーム名は、ノードのパラメータで変えられるようにしておく（既定値は変えなくてよい。チームの launch が渡す）
- 読むカード: ocr リポジトリの `ocr_recognizer/test_docs/card/corner0.pdf`。ArUco `DICT_4X4_50` の ID 1〜4、黒い四角は一辺 30 mm

## 5. スキルの一覧（チームの約束）

木はこの名前で呼ぶ。名前・成否の意味を変えるときはチームに相談する。

| スキル（action_name） | 提供するリポジトリ | アーム | 成功 | 失敗 |
|---|---|---|---|---|
| `watch_pose` | aruco_follower | 使う | 待機姿勢に着いた | 計画・実行に失敗 |
| `follow_marker` | aruco_follower | 使う | マーカに正対し、`settle_time` 動かずに済んだ | 見失った・正対できない・時間切れ |
| `home_pose` | aruco_follower | 使う | home に着いた | 計画・実行に失敗 |
| `read_card` | ocr | 使わない | カードを読み、文章を覚えた | カードが止まって見えない・信頼度が `min_confidence` 未満・Claude の失敗 |
| `speak_card` | ocr | 使わない | 最後の `read_card` で読んだ文章を読み上げ終えた | 読んだ文章が無い（最後の `read_card` が失敗した）・音声合成の失敗 |
| `say_<名前>` | ocr | 使わない | 決まった言葉（`stamp_start`・`stamp_done`・`no_field`・`lost`）を読み上げ終えた | 音声合成の失敗 |
| `find_stamp_field` | stamp | 使わない | 押印欄を見つけ、TF `target_0` を出した | カードが見えない・欄が無い・Claude の失敗 |
| `take_stamp` | stamp | 使う | はんこを置き場から取った（`use_stand:=false` なら何もせず成功） | 計画・実行に失敗 |
| `stamp_card` | stamp | 使う | `target_0` に押して持ち上げ、待機姿勢に戻った | TF が無い・届かない・押せない |
| `return_stamp` | stamp | 使う | はんこを置き場へ戻し、待機姿勢に戻った（`use_stand:=false` なら何もせず成功） | 計画・実行に失敗 |
| `sleep_motion` | crane-x7-sleep-model | 使う | 起きて（`/sleep_state` が `awake` に戻って）、元の姿勢へ戻った。呼ばれたとき起きていればすぐ成功 | 姿勢の計画・軌道の実行に失敗、入力が途切れた |

最初の依頼の `read_aloud`（ocr）と `press_stamp`（stamp）は、上のように分けた。読む・読み上げる・言葉を挟む順番と、失敗したときの後始末を、木の側で決めるため。
stamp の `press_stamp` は、スキル `stamp_card` が中継する、stamp の中のアクション（`PressStamp` 型）の名前として残っている。

アームを使わないスキルは、木で `<RunSkill action_name="..." resource=""/>` として呼ぶ（アームの使用中でも動ける）。

取り消し（cancel）について: BT は割り込むときにスキルを取り消す。`SkillServer` は、`run` が `context.canceled()` で取り消しに気づくか、
`run` が返るまで `stop()` を繰り返し呼ぶ。**取り消されたあとに後始末でアームを動かすなら、先に `context.canceled()` を呼んでから動かす**
（呼ばずに動かすと、その動きも `stop()` で止められる）。

## 6. チーム側（このリポジトリと BT リポジトリ）でやること

各メンバーはやらなくてよい。

- `team.repos` に ocr・stamp・crane-x7-sleep-model を足す（済み。crane-x7-sleep-model だけは main ではなく `feat/wave-realsense-ros` のコミット。main に入ったら替える）
- 全体を起動する launch と木（XML）を書く。パラメータ（画像 topic、マーカの大きさなど）はここで渡す
  （`jubilant_bringup` の `full.launch.py`・`sim_full.launch.py`・`trees/full_flow.xml`）
- `/drowsiness`（`std_msgs/Float32`）を木の変数として読めるようにする（`jubilant_bringup` の `bt_inputs` が `bt/drowsiness`〔Float64〕に移す。BT リポジトリは変えていない）
- Docker に、ocr と stamp が使う `anthropic` などの Python パッケージと VOICEVOX ENGINE を入れる

## 7. まだ決まっていないこと（チームで決める）

指示書の中で「チームで決める」と書いたものは、Claude Code は推測で決めずに持ち主に聞くこと。

- 眠気モーションに入る眠気のしきい値（`full_flow.xml` では仮に 0.6。drowsiness_node が drowsy にする値）
- TF `card_center` を aruco_follower と stamp のどちらが出すか。IR とカラーのどちらのカメラをカードの上に持っていくかの違い（[full_flow_evaluation.md](full_flow_evaluation.md) の問題 3）
- 眠気モーションの先端の箱を、共有の move_group にどう入れるか（同じく問題 1）
- 眠気の計算が「動くほど眠くなりにくい」作りなのを、当初の「動作量が多いと疲れて眠くなる」に合わせるか
- はんこを最初にどうやって掴ませるか
