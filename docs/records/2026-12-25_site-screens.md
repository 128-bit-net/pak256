# 公開サイトの画面の撮り直し（v0.19.1 の前）

[#1207](https://github.com/128-bit-net/pak256/issues/1207)。#1158 から #1162 までの道路・空港・アイコンの直しと、#1193 の路面のざらつきで、今の絵と違う画面を撮り直した記録。

## 撮った条件

- pak: main（`81e537a8`）から組んだ物
- 本体: OTRP の検証用の環境。右側通行の地図
- 夜の画面は無い

## 画像と撮り方

撮り方の道具は [2026-12-24 の記録](2026-12-24_site-screens.md) と同じで、切り出しは [crop.py](2026-12-25_site-screens/crop.py)。

| 画像（`site/public/spec/`） | 写る物 | 結果 |
|---|---|---|
| road-vehicles・road-trucks・pedestrians・road-citycars・scale-road | バス・トラック・歩行者・街の車 | 撮り直した。コマと箱を選び直した。街の並びは前と違う |
| building-town・building-winter・industry-chain・industry-wood-chain | 街の建物・産業 | 撮り直した |
| air-large・air-plane・air-apron・air-large-airliner・air-airport | 空港と旅客機 | 撮り直した。air-airport・air-apron・air-large-airliner は、前の画像と同じになり差し替えていない |
| gui-screen-construction・sidewalk・arrow・tunnel・cursor・toolbar・gui-infra-icons | 画面とアイコン | 撮り直した。線路のツールバーは 16 個で折り返すので、2 段とも写した。tunnel は前と同じで差し替えていない |
| rail-tram・rail-monorail・station-tram・station-monorail・road-tram・station-truck | 路面電車・モノレール・路面軌道・荷役所 | 撮り直した |
| smoke-screen-truck | トラックの発車の煙 | 撮り直した。コマを選び直した。「左上へ」の煙は前と同じく薄い |

撮り直していない画像: 線路だけが写る画面（rail-station・rail-curve・station-rail・scale-rail・smoke-screen-rail）・船・港・木・地面。挙がった差し替えが線路と水の絵に無い。
