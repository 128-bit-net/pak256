# 記号と枠・矢印の描き直し（2026-12-22）

[#943](https://github.com/128-bit-net/pak256/issues/943)（親 [#812](https://github.com/128-bit-net/pak256/issues/812)）で、16px・32px・64px の記号と方位、選択の枠・建築の枠・向きの矢印を、[#921 のアイコン](2026-12-22_icon-redraw.md)と同じ作風で描き直した。名前・番号の並び・シートの大きさ・透明の扱い・空きの番号は変えていない。`Logo`・`BigLogo`・ツールバーのアイコン・道具のカーソルは変えていない。

- 描いた所: クラウドの Claude Code（Pillow だけ。ゲームは起動していない）。
- 決まり: [gui.md](../gui.md) の「記号と枠の絵」。絵は `objects/gui/gui_symbols.py`（前の `gui_marks.py` と、`gui_art.py` の記号の部分を置き換えた）。
- 比べる絵を作るのは [2026-12-22_symbol-redraw/](2026-12-22_symbol-redraw/) の `compare.py`。

## 今の絵と新しい絵

上が今（描き直す前）、下が新しい絵。明るい地と暗い地の上に、等倍と 4 倍（64px の絵は 3 倍）。

![積み荷と街](2026-12-22_symbol-redraw/list_cargo.png)

![駅の種類](2026-12-22_symbol-redraw/list_stops.png)

![地図の駅の種類](2026-12-22_symbol-redraw/list_station_type.png)

![状態](2026-12-22_symbol-redraw/list_status.png)

![季節](2026-12-22_symbol-redraw/list_seasons.png)

![窓の絵 32px と会社の色](2026-12-22_symbol-redraw/list_windows.png)

![窓の絵 64px](2026-12-22_symbol-redraw/list_pictures.png)

![方位（地図の窓）](2026-12-22_symbol-redraw/list_compass_map.png)

![方位（画面の隅）](2026-12-22_symbol-redraw/list_compass_screen.png)

## 組ごとに並べた絵

![明るい地](2026-12-22_symbol-redraw/rows_light.png)

![暗い地](2026-12-22_symbol-redraw/rows_dark.png)

## 枠と矢印（草・雪・道路の上に 2 × 2 升）

![目印の枠](2026-12-22_symbol-redraw/tiles_marked.png)

![建築の枠](2026-12-22_symbol-redraw/tiles_builder.png)

![向きの矢印](2026-12-22_symbol-redraw/tiles_arrow.png)

## 8 の倍数へ切り捨てた絵

上が描いたままの色、下が各色を 8 の倍数へ切り捨てた色（本体は 1 色 5 ビットで描く）。

![積み荷と街 8 段](2026-12-22_symbol-redraw/eight_cargo.png)

![駅の種類 8 段](2026-12-22_symbol-redraw/eight_stops.png)

![地図の駅の種類 8 段](2026-12-22_symbol-redraw/eight_station_type.png)

![状態 8 段](2026-12-22_symbol-redraw/eight_status.png)

![季節 8 段](2026-12-22_symbol-redraw/eight_seasons.png)

![窓の絵 32px と会社の色 8 段](2026-12-22_symbol-redraw/eight_windows.png)

![窓の絵 64px 8 段](2026-12-22_symbol-redraw/eight_pictures.png)

![方位（地図の窓） 8 段](2026-12-22_symbol-redraw/eight_compass_map.png)

![方位（画面の隅） 8 段](2026-12-22_symbol-redraw/eight_compass_screen.png)

## 描くときに決めたこと

迷った所は、後で戻せる方を選んだ。

| 物 | 決めたこと | 理由 |
|---|---|---|
| 16px の四角の角 | 丸めず、隅まで不透明のまま | 透明の扱いを変えない決まり。アイコンの角丸（48px で 6px）は、16px では 1 画素の欠けにしかならない |
| 広軌の駅（`MaglevStop`）の地の色 | 道のアイコンと同じ赤の地に、淡い色の車体（2026-12-23） | 道のアイコンの広軌の色（赤）にそろえる。車体は地の赤と分かれる色にする |
| 広軌の列車の形 | 前から見た、標準軌の電車より幅の広い車体と線路 | 軌間の違いを形で見せる |
| トラックの地の色 | バスと同じ青の色相で、暗くした | どちらも道路の色なので色相は変えられず、形だけでは等倍で近い |
| 積み荷の地の色 | 旅客は青、郵便は赤、貨物は緑 | 前は旅客と貨物が同じ薄い灰だった |
| 状態の行の印 | 13px の四角の地に白い絵 | 道具のアイコン（一時停止・早送り）と同じ形にした。14px 間隔で並ぶので、隣と 1px 空く |
| 会社の色（`ColorOptions`） | 2 色の面はそのまま、境に白い線、縁を紺に | 塗り替わる色を変えない。面に陰を付けると、会社の色の別の段か、塗り替わらない色が要る |
| `Marked`・`Builder` | 菱形の画素の形は同じで、色の段だけを付けた | 並べたときに線がそろう。`Marked` は隣との境に濃い線が 1 本入り、升の数が読める |
| 向きの矢印 | 形は同じで、右下に暗い面だけ | 形と間隔は [#237](https://github.com/128-bit-net/pak256/issues/237) で決めた物 |

直しは 1 つにつき多くて 1 回。

## 確かめていないこと

- ゲームの画面。窓の地の色はテーマで違うので、比べる絵の灰色は見立て。
- 地図の窓の駅の種類の印と、画面の隅の方位（表示の設定が要る）の、実際の見え方。
- ほかの pak の絵との比べ。

## ゲームでの確かめ（2026-12-23）

広軌の駅の種類の記号の地は、道のアイコンと同じ赤に直した（車体は淡い色）。左が直す前、右が直した後。撮った窓は、駅の窓・駅の一覧・路線の窓・車庫の窓・地図の路線図・知らせの設定・新しい年の知らせ・言語・会社の色・画面の隅の方位・下の帯の季節と一時停止と早送り・目印の枠・道を引く 1 点目・向きの矢印。

![駅の窓](2026-12-22_symbol-redraw/game/halt_window.png)

![画面の隅の方位](2026-12-22_symbol-redraw/game/compass.png)

![駅の一覧](2026-12-22_symbol-redraw/game/halt_list.png)

![地図の路線図](2026-12-22_symbol-redraw/game/minimap.png)

![知らせの設定](2026-12-22_symbol-redraw/game/msgoptions.png)

![新しい年の知らせ](2026-12-22_symbol-redraw/game/newyear.png)

![目印の枠](2026-12-22_symbol-redraw/game/marked.png)

![道を引く 1 点目](2026-12-22_symbol-redraw/game/builder.png)

坂の上の向きの矢印、雪の上の目印の枠、会社の色を 2 色とも替えた後の会社の色の印は、直した後だけを撮った。

![坂の上の向きの矢印](2026-12-22_symbol-redraw/game/slope_arrow.png)

![雪の上の目印の枠](2026-12-22_symbol-redraw/game/snow_marked.png)

![基調色を赤、補助色を橙に替えた会社の色の窓](2026-12-22_symbol-redraw/game/color_changed.png)

結果: 前後の画像 18 枚は、作業者と別のエージェント（画像を見る役）が確かめ、直した後の絵に欠け・はみ出し・透けは見つからなかった。坂の矢印は道の坂に沿い、会社の色の印は 2 色とも塗り替わった。

見ていない所: 名所の一覧（この pak に名所が無い）、知らせの窓の絵と新しい地図の窓の絵（新しい地図の窓はスクリプトで開けない）、下の帯の年代と通信の印（撮った場面に出ない）、地図の窓を回したときの方位。
広軌と標準軌の記号はどちらも正面向きの車体で、見分けは地の色（赤と緑）が主で、形は車体の幅と線路が違う。地図には鉄道の印を出さないので、地図の上で 2 つが並ぶことは無い。
