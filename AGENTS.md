# pak256 の作業ガイド

Simutrans の pak セット pak256（pak128 のタイルを 2 倍にし、車両を実物の長さに比例させる）のリポジトリ。ここは入口で、決まりは下の文書にある（写さずにリンクで引く）。

- [README.md](README.md): 何のリポジトリか、入れ方と遊び方
- [CONTRIBUTING.md](CONTRIBUTING.md): 参加のしかた、許諾（CC BY-SA 4.0・MIT）、文書の検査の流し方
- [docs/concept.md](docs/concept.md): 構想と決めたこと
- [docs/roadmap.md](docs/roadmap.md): 道筋
- [docs/standards.md](docs/standards.md): 大きさの規格（車両は [docs/vehicles.md](docs/vehicles.md)、値は [docs/balance.md](docs/balance.md)）
- [docs/layout.md](docs/layout.md): フォルダの形、物の作り方、道具、CI（クラウドの道具の用意は「クラウドの Claude Code」）
- [docs/art-style.md](docs/art-style.md)・[docs/blender-art.md](docs/blender-art.md): 絵の作り方（Blender）
- [docs/player-color.md](docs/player-color.md): 会社の色の入れ方
- [docs/game-check.md](docs/game-check.md): ゲームでの確かめ方
- [.github/pull_request_template.md](.github/pull_request_template.md): PR の本文の雛形
- issue の雛形は `.github/ISSUE_TEMPLATE/`。手元のセッションで進める物は `local.md`、クラウドの Claude Code に渡す物は `cloud.md`（ラベル `cloud` が付く）

## クラウドの Claude Code で動くとき

- ゲームの起動はしない。Blender での描画は、issue に描画をすると書いてあるときだけしてよい。書いていない issue で絵を変える必要が分かったら、報告に書く。
- 成果は、渡された issue へのコメントか PR まで。マージ、ラベルの付け外し、issue のクローズはしない。
- GitHub は `gh api`（REST）で読み書きする。`gh issue`・`gh pr`・`gh release` は GraphQL のため通らないことがある。
- 隣のフォルダ（`../refs`・`../simutrans` など）は無い。手本との比べが要る所は「未確認」と書く。
- 着手の前に、同じ issue の開いた PR とブランチが無いかを見る。手元のセッションとは連携していない。
