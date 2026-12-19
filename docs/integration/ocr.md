# ocr への変更依頼（Claude Code 向け）

対象: https://github.com/2026-robodesign-jubilant/ocr

このファイルは、ocr リポジトリを開いた Claude Code への指示書。
チーム共通の約束は [README.md](README.md) にあり、**先に読むこと**。特に「2. スキルの書き方」「3. 守ること」「5. スキルの一覧」。

## いまの状態（2026-12-19）

ReBot-dev の PR #7（`feat/run-skill`、未マージ）でスキル版ができている。**この指示書と違うところ**:

- スキルは `read_aloud` 1 つではなく、`read_card`（読んで文章を覚える）・`speak_card`（覚えた文章を読み上げる）・
  `say_<名前>`（決まった言葉。`config/phrases.yaml`）に分かれている。読む・読み上げる・言葉を挟む順番は BT が管理する、とチームで決めたので、こちらに合わせる
- `max_attempts` は無い。信頼度が `min_confidence` 未満なら `read_card` が失敗し、読み直すかは木が決める（`full_flow.xml` は 2 回まで）
- `read_text`・`speak`（`manipulator_skill_msgs`）は外した。`ocr_node` は変えていない
- `read_card` が失敗しても前のカードの文章が残る不具合の修正は、PR #8（`fix/read-card-stale-text` → `feat/run-skill`）
- 「`ocr_node` と同時に起動しない」は、まだ README に無い（PR #8 で持ち主に提案した）

スキルの成否は [README.md](README.md) の「5. スキルの一覧」を見ること。

**以下は依頼した時点の指示書（記録）。作業は済んでいるので、もう一度 Claude Code に渡さないこと。**

## このリポジトリの役割

チームの流れの2番目。aruco_follower がカードに正対したあと、カードを読み、日本語の要点を読み上げる。

- `read_aloud`: いま見えているカードを読み、読み上げ終えたら成功（アームは使わない）

画像は aruco_follower から受け取るのではなく、**カメラの topic を自分で購読する**（今の作りのまま）。
チームのカメラの topic は `/camera/color/image_raw`（チームの launch がパラメータで渡す）。

## いまの状態と問題

- `ocr_skills` は `manipulator_skill_msgs`（`ReadText`・`Speak`）に依存しているが、**今の BT リポジトリにはこのパッケージが無い**。
  BT リポジトリにあるのは `manipulator_bt_msgs`（`RunSkill` だけ）なので、`ocr_skills` はビルドも起動もできない
- `read_text` は文章と信頼度を返し、`speak` は文章を受け取る。RunSkill の goal と result には値の欄が無いので、
  **木を通して文章を受け渡せない**

## やること

convert-to-bt-skill の手順（[SKILL.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/SKILL.md)）と
[references/python.md](https://github.com/2026-robodesign-jubilant/manipulator_BehaviorTreeController/blob/main/.claude/skills/convert-to-bt-skill/references/python.md) に従う。
アームを動かさないスキルなので、MoveItPy の部分は読み飛ばしてよい。

### 1. `read_aloud` スキルにする

- 読む（`read_text` の中身）と読み上げる（`speak` の中身）を、**1つのスキル `read_aloud` の中で続けて行う**。文章はスキルの中で受け渡す
- `manipulator_bt_py` の `SkillServer` を使う（`SkillServer(node, 'read_aloud', run, stop)`）。`manipulator_skill_msgs` への依存は外す
- 読む処理は今と同じく `ocr_recognizer/reader.py` を使う（`ocr_node` と共有）
- パラメータ（今の `ocr_skills` にあるものは残す）:
  - `image_topic`（既定は今のまま `/camera/camera/color/image_raw`）
  - `wait_card_sec`（既定 5.0）
  - `min_confidence`（例: 0.6。今のコメントにある「0.6 未満なら読み直す」を、木ではなくスキルの中で行う）
  - `max_attempts`（例: 2。信頼度が低いときに読み直す回数の上限）
- 成功: 読み上げ終えた。読み直しても信頼度が上がらなければ、そのまま読み上げて成功にする（`reader.speech_text` が「原本で確認してください」を付ける）
- 失敗: カードが `wait_card_sec` 以内に止まって見えない・Claude の失敗・音声合成の失敗
- 取り消し: 今と同じく、Claude の返事は捨てて抜け、読み上げは止める。`stop()` は読み上げを止める（`reader.speak` に渡している取り消しの確認で止まるなら、`stop()` は空でよい）
- `read_text`・`speak` を残すかは持ち主に聞く。残す場合も `manipulator_skill_msgs` は使えないので、型をこのリポジトリに移すか `RunSkill` に合わせる必要がある

### 2. ビルドと依存

- `ocr_skills/package.xml` の `manipulator_skill_msgs` を `<exec_depend>manipulator_bt_py</exec_depend>` に替える
- `setup.py` の `entry_points` を、`read_aloud` を提供する実行ファイルに合わせる（例: 今の `skill_server` の名前をそのまま使い、中身を `read_aloud` にする）
- README の「チームの BT から使う」の節を直す（`manipulator_skill_msgs` の記述、アクション名、`send_goal` の例）

### 3. 単体の `ocr_node` は変えない

- `ocr_recognizer` の `ocr_node`（カードを見つけたら自動で読み上げる）は今のまま残す
- `ocr_node` とスキル版を **同時に起動しない**（同じカードを二重に読み、Claude の料金も2回かかる）。README に書く

## やらないこと

- 読む・補正する・読み上げる処理の中身（プロンプト、補正、VOICEVOX の設定）を変えない
- ArUco を aruco_follower から受け取る形に変えない（今のまま自分で探す）
- 木（XML）と全体の launch は書かない（チームのリポジトリが持つ）
- API キーをファイルに書かない

## 持ち主に確認すること

- `read_text`・`speak` を残すか、`read_aloud` に置き換えるか
- `min_confidence`・`max_attempts` の値

## 確かめること

1. `colcon build --packages-up-to ocr_skills` が通る（BT リポジトリを同じワークスペースに入れた状態で）
2. 合成画像（README の「カメラなしで試す」）を流し、`ros2 action send_goal /read_aloud manipulator_bt_msgs/action/RunSkill "{}" --feedback` が成功し、読み上げられる
3. 画像を流さずに呼ぶと、`wait_card_sec` 後に失敗（ABORTED）が返る
4. 読んでいる途中・読み上げの途中で Ctrl-C を押すと、取り消し（CANCELED）が返り、読み上げが止まる
5. `ocr_node` が今までどおり動く

Claude と VOICEVOX を使うので、試すときは料金と音量に注意する。

## 報告

SKILL.md の「報告のしかた」の形でまとめる。
