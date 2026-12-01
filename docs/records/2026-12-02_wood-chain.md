# 植林地・製材所・家具工場・家具店をゲームで確かめた記録（2026-12-02）

## 背景

[#248](https://github.com/128-bit-net/pak256/issues/248) の 2 つ目の産業の連鎖（[industry.md](../industry.md)）と、貨物の木材・板・家具（[goods.md](../goods.md)）が、地図に置けて、順に運べるかを OTRP v64（`sim-WinGDI64-OTRPv64.exe`。SHA256 の頭 `d2f1c2114088`）で確かめた。

## 手順

- `python -X utf8 tools/build.py` で組む（makeobj のログに `Warning`・`ERROR` は無い。`industry.wood_chain.pak` ができる）。
- [shoot.py](2026-12-02_wood-chain-screens/shoot.py) が、`flat_512_left_v64` を右側通行に切り替え（`get_drive_on_left()` が false になることを見る）、夏の区画（x=100〜122・y=120〜124）と雪の区画（x=300〜322）に同じ配置を置いて撮る。名札は消す。
- 産業は `tool_build_factory`（引数の先頭 4 文字は `0050`。生産量を小さく固定するので、表の `productivity` は使われない）、つなぎは `tool_link_factory` で手で付けた。
- 木材・板・家具を運ぶ車両はまだ無い（[#249](https://github.com/128-bit-net/pak256/issues/249)）。石炭のトラックの絵と値で運ぶ貨物だけを替えた、確かめ専用の車両を組んで足した（pak にもリポジトリにも入れていない）。画面のトラックが石炭のトラックの形なのはそのため。
- 荷役所は道の上に 4 つ、車庫は 1 つ。3 台がそれぞれ隣の産業の間を往復する。**停留所で積むのを待たせると、後ろの車両の道がふさがって板が運ばれなかった**ので、待たずに発車させた。

```
python -X utf8 docs/records/2026-12-02_wood-chain-screens/shoot.py <検証環境> <ポート> <出力フォルダ> --before-pak <変更前の pak のフォルダ>
```

## 結果

- **4 つとも置けた。** 植林地 3×3、ほかは 2×2。家具工場と家具店は `location: City` だが、道具では街の無い所にも置けた。家具店は登場年 1940 より前の 1930 年の地図でも道具で置けた。
- **つながり**: 産業の窓に、供給元と需要先が出る。植林地 → 製材所 → 家具工場 → 家具店の順につながった。
- **貨物が順に動いた**: 植林地の木材が製材所に着き、製材所の板が家具工場に着き、家具工場の家具が家具店に着いた（家具店の `Moebel` の在庫が 0 より大きくなった）。
- **煙**: 製材所の煙突の上に出た。生産の量がたまったときだけ出るので、早送りして撮った。
- **雪**: 雪の気候では 4 つとも雪の絵になった。
- **貨物の窓の色の線**: 貨物を足したことで、石炭の線が黄色から緑に変わった（本体が貨物の並びから決めるため。黄色は板の線になった）。
- **石炭の連鎖**: 変更の前後で `industry.coal_chain.pak` は同じバイト。変わった pak は `goods.pak`（貨物 3 つ）と、増えた `industry.wood_chain.pak` だけ。

| 画像 | 見所 |
|---|---|
| ![夏の 4 つ](2026-12-02_wood-chain-screens/overview_summer.png) | 左から植林地・製材所・家具工場・家具店（縮小の表示） |
| ![雪の 4 つ](2026-12-02_wood-chain-screens/overview_snow.png) | 同じ配置の雪の区画 |
| ![夏の拡大](2026-12-02_wood-chain-screens/closeup_summer.png) | 等倍。左上から植林地・製材所・家具工場・家具店 |
| ![雪の拡大](2026-12-02_wood-chain-screens/closeup_snow.png) | 同じ並びの雪 |
| ![産業の窓](2026-12-02_wood-chain-screens/windows.png) | 4 つの産業の窓の供給元と需要先 |
| ![走行](2026-12-02_wood-chain-screens/trucks.png) | 植林地と製材所の間を走る確かめ専用の車両 |
| ![煙](2026-12-02_wood-chain-screens/smoke.png) | 製材所の煙突の煙 |
| ![貨物の窓](2026-12-02_wood-chain-screens/goods.png) | 左が変更前、右が変更後 |
| ![サイトのページ](2026-12-02_wood-chain-screens/page_industry.jpg) | サイトの「産業」の画像の所（手元で組んだサイト） |

## 確かめていないこと

- 地図を作るときの自動の配置（家具工場・家具店が街の中に建つこと、供給する産業の数）。起動画面の間は MCP が答えない。
- 表の `productivity`・`range` で動かしたときの生産の釣り合い。
- 専用の車両（長物用・混載用）での輸送と収入（[#249](https://github.com/128-bit-net/pak256/issues/249)）。
- 夜と、雪線の上の雪。雪の気候の区画だけを撮った。
- 本家 125.0.1。
