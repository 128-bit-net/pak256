# 高架の橋脚の頭の梁の厚みを規格に決める（#435）

2026-12-10。[#435](https://github.com/128-bit-net/pak256/issues/435)。

## 決定

ユーザーの答え（判断 200、進捗管理のセッション）は「道路も 1.2・端 0.5」です。梁の厚みは線路・道路とも、柱の所（`pier.cap_d`）が 1.2m、端（`pier.cap_end_d`）が 0.5m です。比べた案と、A（道路 1.3 のまま）との差は [issue のコメント](https://github.com/128-bit-net/pak256/issues/435#issuecomment-7571376848) にあります。

## 数値の出どころ

| 値（m） | 意味 | 出どころ |
|---|---|---|
| `pier.cap_d` 1.2 | 柱の所で、床の下面（9.18）から下の梁の厚み | 線路は [#326 の記録](2026-12-03_elevated-spec.md) の案 B（区分は「見本」）と AMI の道具の既定値（`7c1da2e8` の `sheetlib/wall_parts.py`）。道路は判断 200 で線路にそろえた（旧 1.3 は同じ記録の案 B で、線路と違う理由の記載は無い） |
| `pier.cap_end_d` 0.5 | 梁の両端の厚み（下面を端へ絞る） | AMI [simutrans-addon-dev#525](https://github.com/128na/simutrans-addon-dev/issues/525) の案 B の「端の厚み 0.5」。判断 200 で規格に入れた |

どちらも実物の寸法などの出典はありません。

## 変えた物

- `infra/road/dims.json` の `pier.cap_d` を 1.3 → 1.2。`pak256_road_elev`・`pak256_road_bridge` の `way.json` の写しも合わせました。
- `pak256_road_pier` の絵を描き直しました。`pak256_road_elev`・`pak256_road_bridge` は描き直しても絵が変わりませんでした。線路の絵と pak は変わりません。
- 規格（`site/spec/elevated.md`）、`docs/layout.md`、断面の図（[2026-12-03 の見本の compose.py](2026-12-03_elevated-spec-screens/compose.py) の道路の梁と `elevated-section.png`）。2026-12-03 の記録の `section_*.png` は、当時の見本としてわざと直していません（この compose.py を流すと書き換わるので、流した後は `section_*.png` を戻します）。

## 見本

OTRP v64（`addon_check` の `sim-WinGDI64-OTRPv64.exe`、SHA256 `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`）、`flat_512_left_v64`、右側通行。橋脚の way を先に敷いてから高架を重ねました。「前」は 6eb3b34 から組んだ pak です。「後」の撮影に使った `road.pak256_road_pier.pak` は、この変更を `tools/build.py` で組んだ物とバイト単位で同じです。線路・道路の高架・橋の pak と線路の橋脚の pak は、前後でバイト単位で同じです。

柱だけ（東西・南北、2 倍）:

![](2026-12-10_pier-cap-depth-screens/road_only_ew_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_only_ns_2x.png)

高架を重ねた所（手前の端・東西の途中・南北の途中、2 倍）:

![](2026-12-10_pier-cap-depth-screens/road_elev_end_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_elev_ew_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_elev_ns_2x.png)

斜め・曲がり（2 倍。撮影は [shoot_other.py](2026-12-10_pier-cap-depth-screens/shoot_other.py)）:

![](2026-12-10_pier-cap-depth-screens/road_only_diag_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_elev_diag_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_only_curve_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_elev_curve_2x.png)

行き止まり・坂（1 段・2 段）:

![](2026-12-10_pier-cap-depth-screens/road_only_deadend_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_elev_deadend_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_only_slope1_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_elev_slope1_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_only_slope2_2x.png)
![](2026-12-10_pier-cap-depth-screens/road_elev_slope2_2x.png)

線路（前後で同じ絵）:

![](2026-12-10_pier-cap-depth-screens/rail_2x.png)

差の画素数は各画像に焼き込んでいます。2 倍で、柱だけの場面は 708〜5,105px、高架を重ねた場面は 0〜615px です（斜めは柱が床に隠れて 0px）。最初の 5 場面の等倍の画像は `2026-12-10_pier-cap-depth-screens/` にあります。撮影は [shoot.py](2026-12-10_pier-cap-depth-screens/shoot.py)、組み立ては [compose.py](2026-12-10_pier-cap-depth-screens/compose.py) です。

## 確かめていないこと

- 2 段の坂に高架を重ねた場面は、台地の上の 3 升（x=118〜120）に高架が敷けず、そこは柱だけです。上り下りの坂は撮れています。台地をまたぐ高架は 1 回で引くと敷けず、区間に分けて引き足しました（1 段の台地は、橋脚の有り無しに関係なく同じことを確かめた。原因は調べていません）。
- 丁字・十字の柱と、線路の斜め・曲がり・坂は撮っていません（線路の絵は前後で変わりません）。
