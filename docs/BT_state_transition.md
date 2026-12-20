# BehaviorTreeを用いた状態遷移の流れ

# 実行するパッケージ
- aruco_follower (https : https://github.com/2026-robodesign-jubilant/aruco_follower.git)
- ocr (https : https://github.com/2026-robodesign-jubilant/ocr.git)
- stamp (https : https://github.com/2026-robodesign-jubilant/stamp.git)
- crane_x7_sleep_model (https : https://github.com/2026-robodesign-jubilant/crane-x7-sleep-model.git)

木は `ros2_ws/src/jubilant_bringup/trees/full_flow.xml`、起動は `full.launch.py`（使い方は [usage.md](usage.md)）。

1. ArUcoマーカ4つを D435 の IR で検出 -> aruco_follower の follow_marker でカードに正対（TF `card_center` を追う）
2. ocr がカメラのカラー画像を自分で読んで認識（read_card）-> 読み上げ（speak_card）。読む・読み上げる順番は BT が管理する
3. 押印欄を探す（find_stamp_field）-> はんこを置き場から取る（take_stamp）-> 押す（stamp_card）-> 置き場へ戻す（return_stamp）
4. 待機姿勢に戻り、カードが取り除かれるのを待つ。途中で失敗したら「あれ、どこだっけ」と言って待機姿勢に戻る

カードが無い間に眠気変数（/drowsiness）が 0.6 以上になったら眠気モーション（sleep_motion）。カードが置かれたら取り消す

スキルの一覧と木の図は [integration/README.md](integration/README.md)。

# 問題

### ocr
- ocrはArUcoマーカ４つすべて映る必要がある ー解決済み
- ocrもirに切り替える必要あり ー解決済み（正対は IR、読むのはカラー画像。カラーにカードが収まるか・解像度は実機で確認中）
- ocrの要求するパッケージのdocker追加 ー解決済み
- read_aloud を read_card・speak_card・say_* に分けた（順番は BT が管理） ー解決済み
- API キーと VOICEVOX の準備が難しい ー解決済み（キーは .env に書く。VOICEVOX は main と一緒に起動する）
### stamp
- stampはmove_groupがいるのでMoveIt が２つ同時起動する　ー解決済み
- カメラの TF がぶつかる可能性がある。 card_target.launch.py は、手先 → camera_color_optical_frame の static TF を自分で出します。一方、aruco と同じ demo.launch.py use_d435:=true で起動すると、URDF 側もカメラの TF を出します。同じフレームに親が2つできるので、publish_mount:=false で片方にそろえる必要があります。　ー解決済み
- press_stampははじめと終わりに自分で待機姿勢に動く　ー問題なし
- 押印欄を探すのに Claude をもう1回呼びます（ocr と合わせて1枚で2回）。欄の位置が決まっているなら、stamp_point_mm で固定すれば呼ばずに済みます。　ー問題なし
- TF card_center を aruco と stamp の両方が出す ー解決済み（full.launch.py で stamp 側は出さない。aruco の IR の方を使う）
- はんこの持たせ方 ー解決済み（置き場から取って戻す use_stand:=true を既定にした。実機の指の開閉は未確認）
### sleepmodel
- sleep_modelはsrc/crane_x7_ros を中にファイルとして持っている。そのためBTの動作を上書きするしビルドできない。 ー解決済み（feat/wave-realsense-ros で submodule にした。team.repos はこのブランチのコミット）
- sleepmodelはROSのパッケージになっていない ー解決済み（arm_control）
- 眠気変数の型あわせ ー解決済み（jubilant_bringup の bt_inputs が Float32 を Float64 に移す）
- sleep_expression が眠気で勝手にアームを動かす ー解決済み（BT から呼ぶ sleep_motion を足した）
- 先端の箱が aruco の待機姿勢で上腕と重なり、どの計画も通らない ー衝突判定は既定で off（add_tip_boxes:=false）。問題が出たら直す
### 実機（2026-12-19 の試験。詳しくは [issue_2026_1219.md](issue_2026_1219.md)）
- D435 が USB 2 だと画像が来ない ー USB 3 に挿す
- latency_timer が USB の挿し直しで 16 に戻り、200 Hz に間に合わない ー挿すたびに 1 にする
- follow_marker が近づいたあとマーカを2つ見失って失敗する ー未解決（hover_offset を伸ばす案）
- カードの有無（card_visible）がちらつき、眠気モーションと取り除き待ちが誤って動く ー未解決


# アーム軌道計画と実行方法の違い
全員が1つの move_group を共有する（MoveItPy は使わない）。
1. aruco_follower move_group のアクション（/move_action）で計画から実行まで。決まった動きは /execute_trajectory（MoveItPy はやめた）
1. stamp move_group（/move_action・/execute_trajectory・/compute_cartesian_path）で動き、押し下げなどは FollowJointTrajectory を直接送る
1. sleepmodel 軌道計画と衝突の確認は move_group でするが、加速度レベルで制御するため実行は FollowJointTrajectory でそのまま実行
