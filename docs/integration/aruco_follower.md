# aruco_follower への変更依頼（Claude Code 向け）

対象: https://github.com/2026-robodesign-jubilant/aruco_follower

このファイルは、aruco_follower リポジトリを開いた Claude Code への指示書。
チーム共通の約束は [README.md](README.md) にあり、**先に読むこと**。

## このリポジトリの役割

チームの流れの1番目。カードの ArUco マーカを見つけ、カードに正対する。そのあと ocr がカードを読む。

- `watch_pose`・`follow_marker`・`home_pose`・`motion_<名前>` を、`arm_skill_server` が提供している（convert-to-bt-skill で書き換え済み）
- カードの四隅マーカ 4 個から中心の TF `card_center` を出す `card_tf` があり、`follow_marker` はカメラ（IR）の光軸をカードの中心へ向ける

画像やマーカの座標を ocr に渡す必要は無い（ocr は同じカメラの topic を自分で見る）。正対して止まれば役目は終わり。

## いまの状態

スキル版はできていて、シミュレーションで次を確かめてある。

- 各スキルの単体の呼び出し
- 取り消し
- 木から呼んで割り込む
- 傾けた偽のカードの中心へ、カメラの光軸を向けて正対する（チームの `jubilant_bringup` の `sim_aruco.launch.py`）

チームの設定（IR の topic、`card_center`、`view_link` など）は `jubilant_bringup` の `aruco.launch.py` が渡すので、
このリポジトリでは変えなくてよい。

下の「やること」は済んでいる（2026-12-19 時点の main で、`main.repos` の BT は `43e144a`）。**もう一度 Claude Code に渡さないこと。**

- **決まっていないこと**: stamp の `card_target_publisher` も TF `card_center` を出す。どちらが出すか、`follow_marker` で IR とカラーの
  どちらのカメラをカードの上に持っていくかは、stamp の持ち主と決める（[full_flow_evaluation.md](full_flow_evaluation.md) の問題 3）

## やること（済み）

1. `main.repos` の `manipulator_BehaviorTreeController` の `version` を `43e144a` 以降（その時点の main の最新コミット）に更新する

## やらないこと

- 正対の判断（`viewpoint.py`）と、アームの操作（`arm.py`）の中身を変えない
- 元の `follow_marker` 実行ファイルの動きを変えない
- 木（XML）と全体の launch は書かない（チームのリポジトリが持つ）

## 確かめること

1. ビルドとテスト（`colcon test`）が通る
2. 更新した BT リポジトリの版で、`sim_arm_skills.launch.py` のスキルの呼び出しと取り消しが今までどおり動く（シミュレーションは1つずつ）

## 報告

変えたファイルと、更新したコミットを書く。
