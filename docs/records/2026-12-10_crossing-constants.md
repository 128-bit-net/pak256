# 2026-12-10 踏切に残る出どころの無い定数を決める（#452）

対象: [#452](https://github.com/128-bit-net/pak256/issues/452)（親 #433）。[#436](https://github.com/128-bit-net/pak256/issues/436) で扱わなかった、線路 × 道路の踏切の定数を決めた。値の意味と出どころは規格 `site/spec/rail.md` の「踏切」の表が本体。案と問いは [issue のコメント](https://github.com/128-bit-net/pak256/issues/452#issuecomment-7578412866)。

## 決まったこと

| 判断 | 内容 |
|---|---|
| 236 | 太さ・縞・厚さ・角度・高さは今の値で書く。出どころの無い値を判断で決めた物とする |
| 237 | 遮断機の箱の位置（`GATE_IN` 0.92）は今のまま |
| 238 | 停止線の中心を 12.54 から 12.975 にし、外の端をタイルの端に合わせる |
| 239 | 色、描くための内部の値、運河の跳ね橋の定数は含めない |

実物の寸法は、柱・かんの太さと停止線の位置を Web で探したが、根拠にできる値は見つからなかった。

## 直し方

- 太さ・縞・厚さは `tools/ami_way_blender.py` の `SIGN_M`、傾きは `SIGN_ANGLE_DEG` で固定する。
- 停止線の位置・高さ・箱の位置・かんの長さは `infra/crossing/dims.json` に書く。
- 背板の面から灯の中心までの距離は AMI の関数の中の値で、替える口が無いので触らない。

描き直して絵が変わったのは、線路 × 街の道路と線路 × 街どうしの道路の 2 つ。運河の踏切 3 つは変わらない。m に丸めた分は、停止線の位置だけを変えた絵と比べて、街の道路の踏切の 1 コマ（512px 四方）あたり 38〜56 画素の差になった（柱・かんの縁）。

## 見本（左が前、右が後）

前は `origin/main` の踏切のシート、後はこの変更のシートから組んだ pak。検証環境 `addon_check` の `sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64`、右側通行、AMI の pak を除いた自前の pak だけ。ゲームの画面を切り抜いて 3 倍にした。

- 閉じた踏切: ![](2026-12-10_crossing-constants-screens/game_closed_warm.png) ![](2026-12-10_crossing-constants-screens/game_closed_snow.png)
- 開いた踏切: ![](2026-12-10_crossing-constants-screens/game_open_warm.png) ![](2026-12-10_crossing-constants-screens/game_open_snow.png)
- 停止線（8 倍）: ![](2026-12-10_crossing-constants-screens/game_stopline.png)

見える違いは、停止線がタイルの端の側へ約 2px 寄ること。

判断の前に出した案の見本（シートを重ねた合成）は、同じフォルダの `parts.png`・`zoom_*.png`・`b_*.png`・`c_*.png`。

## 確かめていないこと

- 閉じた踏切を列車や道路の車両が通る所の重なりは見ていない（列車が踏切に着く前に撮った）。
- 拡大率を変えた表示。
- 本家の Simutrans。
