# pak256.LongScale

256px のタイルの Simutrans 用 pak セット（略称 256LS）。線路の車両の長さは実物の長さに比例させます（ほかの乗り物を含む規格は [docs/standards.md](docs/standards.md)）。
開発中の α 版です。仮の絵は一通り描き直しました。

![pak256.LongScale の起動画面。線路の駅と列車、高架と道路、発電所のある街の上に、pak のロゴが出た起動の窓](docs/images/title.png)

## 遊ぶ

- [配布（Releases）](https://github.com/128-bit-net/pak256/releases/latest) から zip を取り、[導入方法](https://128-bit-net.github.io/pak256/install) のとおりに置きます。
- [ドキュメントサイト](https://128-bit-net.github.io/pak256/)（今の版の状態と、収支の目安）
- [不具合を知らせる](https://github.com/128-bit-net/pak256/issues/new?template=01-play-problem.md)（遊んでいておかしいと思ったこと。GitHub のアカウントが要ります）
- [X（@Pak256LS）](https://x.com/Pak256LS)（新しい版などのお知らせ）
- [使用許諾](LICENSE.md)・[作者の一覧](CREDITS.md)

## 作る

- [アドオン作者向けの仕様](https://128-bit-net.github.io/pak256/spec/)
- [参加のしかた](CONTRIBUTING.md)
- [構想](docs/concept.md)・[道筋](docs/roadmap.md)
- [大きさの規格](docs/standards.md)
- [リポジトリの形](docs/layout.md)
- [ゲームでの確認](docs/game-check.md)

## 開発

組むだけなら、[Releases](https://github.com/128-bit-net/pak256/releases/latest) の `pak256-<版>-source.zip`（v0.25.0 から）を使います。makeobj だけで組めます。

元を直すときは、YAML を直して `build.py` で組みます。Python 3 と makeobj が要ります。リポジトリの直下で次を実行すると、pak が `build/pak/` にできます。

```
pip install -r tools/requirements.txt
python -X utf8 tools/build.py
```

makeobj の指定と組み方の詳しくは [docs/layout.md](docs/layout.md) の「組み方」を見てください。確かめは次のとおりです（文書の検査は [CONTRIBUTING.md](CONTRIBUTING.md) の「文書の検査」）。

```
python -X utf8 tools/lint_config.py
python -X utf8 tools/run_tests.py
```

全部のテストは時間がかかります。PR を出すだけなら、触った物のテストを流し、全部は PR の CI に任せられます（[docs/layout.md](docs/layout.md) の「手元で流すテスト」）。
