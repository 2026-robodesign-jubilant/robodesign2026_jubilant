# BehaviorTreeを用いた状態遷移の流れ

# 実行するパッケージ
- aruco_follower (https : https://github.com/2026-robodesign-jubilant/aruco_follower.git)
- ocr (https : https://github.com/2026-robodesign-jubilant/ocr.git)
- stamp (https : https://github.com/2026-robodesign-jubilant/stamp.git)
- crane_x7_sleep_model (https : https://github.com/2026-robodesign-jubilant/crane-x7-sleep-model.git)

1. arucomarkerを検出->aruco_followerで移動。画像とaruco座標をpublish
2. それをocrが受け取って認識、読み上げ
3. 完了するとstampでstampを押す 

aruco読み取り中でないときに眠気変数が一定以上になったら眠気モーション

# 問題

### ocr
- ocrはArUcoマーカ４つすべて映る必要がある ー解決済み
- ocrもirに切り替える必要あり ー解決済み
- ocrの要求するパッケージのdocker追加 ー解決済み
- 
### stamp
- stampはmove_groupがいるのでMoveIt が２つ同時起動する
- カメラの TF がぶつかる可能性がある。 card_target.launch.py は、手先 → camera_color_optical_frame の static TF を自分で出します。一方、aruco と同じ demo.launch.py use_d435:=true で起動すると、URDF 側もカメラの TF を出します。同じフレームに親が2つできるので、publish_mount:=false で片方にそろえる必要があります。
- press_stampははじめと終わりに自分で待機姿勢に動く
- 押印欄を探すのに Claude をもう1回呼びます（ocr と合わせて1枚で2回）。欄の位置が決まっているなら、stamp_point_mm で固定すれば呼ばずに済みます。
### slepmodel
- sleep_modelはsrc/crane_x7_ros を中にファイルとして持っている。そのためBTの動作を上書きするしビルドできない。
- sleepmodelはROSのパッケージになっていない
- 眠気変数の型あわせ
-


# アーム軌道計画と実行方法の違い
1. aruco_follower MoveItPyで動作を複数計画し、成功したものをMoveItPyで司令
1. stamp move_groundで目標位置を指定して計画から実行までをmove_groundで
1. sleepmodel軌道計画はmove_groundでするが、加速度レベルで制御するため実行はローレベルそのまま実行
  