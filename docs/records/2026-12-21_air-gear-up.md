# 格納式の飛行機の脚と車輪を描かなくした確かめ（#805）

2026-12-21。ユーザーのテストプレイの気づき「飛行機のタイヤを描かない（飛行中も表示されるため。格納式でない機体はそのままでOK）」。決まりは [art-style.md](../art-style.md) の 7 章の「脚と車輪」。OTRP、検証環境（addon_check）の `sim-WinGDI64-OTRPv64.exe`（SHA256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`）、地図は `flat_1024_left_3`。

## 機体ごとの型

| 機体 | 実物の型 | 今回 |
|---|---|---|
| `pak256_airliner`（Ju 52 級） | 固定の主脚と尾輪 | 変えない |
| `pak256_airliner_dc3`（DC-3 級） | 主脚は格納式、尾輪は固定 | 主脚を消す。尾輪は残す |
| `pak256_airliner_constellation`・`pak256_airliner_prop`（Constellation 級・DC-6 級） | 前輪式で全部格納式 | 主脚・前脚を消す |
| 707・Comet・727・MD-90・DC-10・A300・A350・777 級（ジェット 8 機） | 前輪式で全部格納式 | 主脚・前脚を消す |

型は実物の知識で決めた（出典の文献は引いていない）。

## 絵の差

絵は `PAK256_BLENDER_DEVICE=cpu` で描き直した（コミット済みの絵は CPU の絵なので、脚と関係の無い画素は同じになる。GPU で描くと全画素が変わる。[blender-art.md](../blender-art.md)）。`origin/main` の絵と、8 方向ごとに全チャンネルで比べた。

| 機体 | 違う画素（1 方向） | 下端の上がり（alpha 128 以上。最大） |
|---|---|---|
| DC-3 級 | 132〜509 | 0px |
| DC-6 級 | 479〜1021 | 7px（se） |
| Constellation 級 | 437〜894 | 1px（se） |
| Comet | 544〜1047 | 5px（s・e） |
| 707 級 | 409〜1132 | 4px（s・e） |
| 727 | 277〜566 | 8px（s・e） |
| MD-90 | 386〜710 | 8px（s・e） |
| DC-10 | 160〜1281 | 8px（s・e） |
| A300 | 532〜1758 | 8px（s・e） |
| A350 | 632〜1841 | 8px（s・e） |
| 777 級 | 734〜2417 | 6px（s・e） |

上端と左右の端は、全機・全方向で変わらない。

## ゲームでの確かめ

- 駐機場（`tools/vehicle_shot.py`。DC-3 級・Constellation 級・707 級・A300）: [画像](2026-12-21_air-gear-up-screens/game-park.jpg)（左が前、右が後）。機体は地面のすぐ上に載って見え、極端な浮きは無い。
- 飛行中（離陸中の 707 級）: [画像](2026-12-21_air-gear-up-screens/game-fly-707.jpg)。脚は出ない。
- 全機の前後の比べ（sw・se、2 倍）: [1](2026-12-21_air-gear-up-screens/compare-1.jpg)・[2](2026-12-21_air-gear-up-screens/compare-2.jpg)。
- 撮っていない物: 残りの 7 機のゲーム内の駐機と飛行。
