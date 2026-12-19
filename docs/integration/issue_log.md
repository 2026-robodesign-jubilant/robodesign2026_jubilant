# 問題と対応の記録

全体の木（`full_flow.xml`）をつないだあとに残った問題と、その対応。詳しい経緯は [full_flow_evaluation.md](full_flow_evaluation.md)。

## 2026-12-19

| # | 問題 | 対応 |
|---|---|---|
| 1 | `feat/full-flow-tree` がチームの main に入っていない | main にマージした（3118e5f）。 |
| 2 | 手元のワークスペースが前の置き方（`ros2_ws/src` の直下）のまま | 4 つを `external/` へ移して取り込み直し、前のビルドを消して全 22 パッケージのビルドが通った。 |
| 3 | crane-x7-sleep-model の `feat/wave-realsense-ros` が main に入っていない | チームの判断で、このブランチ（`team.repos` の 56b4ed7）のまま進める。 |
| 4 | 眠気モデルの先端の箱があると、aruco の待機姿勢からどのアームのスキルも計画できない | 当たるのは板と指の箱で、待機姿勢を `[0,80,0,-145,0,-55,90]` まで開けば通ると分かった（模擬）。チームの判断で、先端の箱の衝突判定は既定で off（`add_tip_boxes:=false`）のままにし、問題が出たら直す。 |
| 5 | TF `card_center` を aruco の `card_tf` と stamp の `card_target_publisher` の両方が出す | どちらも BT のスキルではなく常に動くノードなので重なる（main の `stamp_card_center` への改名でも動く）。`full.launch.py` で stamp に `center_frame:=''` を渡し、aruco の方法（IR）に決めた。 |
| 6 | IR で正対したとき、カラーにカードが収まるか。カラーの解像度 | 今は対処しない。実機で確かめる事項として残す。 |
| 7 | 眠気モーション中に、カードを置いたことが分かるか | 今は対処しない。 |
| 8 | カードを扱っている間も眠気が上がり、取り除くとすぐ眠る | 活動度は眠気の増え方を遅くするだけで、下げはしない（下げるのは手振りだけ）と確認した。変えるかは未定。 |
| 9 | 眠気の計算の向き | 「動いているほど眠くなりにくく、時間で眠くなる」で正しいとチームで確認したので、変えない。 |
| 10 | はんこを最初にどう持たせるか | 置き場から取って戻す `use_stand:=true` をチームの launch の既定にした（模擬で 1 枚通ることを確認、実機は未確認）。 |
| 11 | sleep は実機を 50 Hz、チームは 200 Hz で動かす | 200 Hz は crane_x7_ros の `crane_x7_controllers.yaml`。sleep の 50 Hz は `latency_timer` を 1 にしていなかったときの回避とみられるので、実機で確かめる。 |
| 12 | 1 枚で Claude を 2〜3 回呼ぶ | そのままにする。 |
| 13 | ocr の README に「`ocr_node` と同時に起動しない」が無い | ocr の PR #8 で提案した。未対応。 |
| 14 | ocr の `skill_server.py` に 99 文字を超える行が 2 つある | 未対応（動作には関係ない）。 |
| 15 | `sleep_motion` は起きたら元の姿勢へ戻ってから成功する | 持ち主の返事が無いので、今のまま。 |
| 16 | `sim_full.launch.py` が Ctrl-C ですぐ止まりきらない | 未対応。試験ごとに `ROS_DOMAIN_ID` を変えて避ける。 |
| 17 | stamp の `read_and_stamp.xml` を残すか | 未定。 |
| 18 | sleep が crane_x7_ros を submodule にしている（チームの約束と食い違う） | `--recursive` なしで取り込めば害は無いので、記録だけ。 |
| 19 | `docs/BT_state_transition.md` の `press_stamp` が古い名前 | 未対応（今は `stamp_card`）。 |
