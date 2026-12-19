# external

`team.repos` で取り込むリポジトリの置き場所。リポジトリのルートで次を実行する。

```bash
vcs import ros2_ws/src/external < team.repos
```

ここに入ったリポジトリは、このリポジトリでは管理しない（`ros2_ws/src/.gitignore` 済み）。
各リポジトリの中で普段どおりブランチを切り、commit・push する。
