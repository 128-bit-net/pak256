# 2026-12-09 橋・高架の床の縁石と歩道、橋の手前の欄干（#423）

対象: [#423](https://github.com/128-bit-net/pak256/issues/423)（⑤ 床の縁石と歩道、⑦ 橋の手前の欄干、⑧ 橋の途中の絵）。AMI は触らず、pak256 の `tools/ami_way*.py` の hook で描いた。`infra/ami.env` の `AMI_COMMIT` は上げていない。

## 決まったこと

- ⑤ 道路の高架と橋の床に、縁石（高さ 0.15、8.8〜9.0）と歩道（9.0〜12.0）を描く。欄干（12.0〜12.3、高さ 1.1）は消さずに残す。way.json の `"deck_curb": true` で入れる。
  - 床の下の面は、青い基盤では歩道に見えるためコンクリート色にした。
  - 線路の橋には欄干が無い（もとの絵のまま）。
- ⑦ 橋の手前の欄干（`frontimage*` など）を、橋のシートの手前の段（`front_row=4`）に分けて描く。dat の手前の行は、奥の行の 4 行下を指す。雪の奥の行は 4 行ずらす（シートは 7680×8192）。
  - 見た目の差は、ゲームで車を通しても縁石の低い時は出なかった。縁石を描いてからは、バスが手前の縁石の後ろを通るのが見える（`2026-12-09_bridge-deck-screens/bus_*.png`）。
- ⑧ `backimage2`・`backpillar2` は足さない。**本体が `backimage` を使うので要らない。**
  - 本体は、橋の高さが 2 段以上でも `backimage2` が空なら `backimage` を使う（`descriptor/bridge_desc.cc`）。`backpillar2` は古いセーブでしか使わない（AMI 側の確認は [AMI#607](https://github.com/128-bit-net/AMI/issues/607)）。
  - pak256 のゲームで 2 段の橋を架けて確かめた。足していない版でも途切れなかった。4 段は撮っていない。
  - 手前の `frontimage2`・`frontpillar2` は空のセル（`0.9`）のままにした。

## 見本（前｜後）

前が左、後が右。温暖と雪、道路の橋・線路の橋・道路の高架。

- 道路の橋（温暖、南北）: ![道路の橋](2026-12-09_bridge-deck-screens/temperate_road_ns.png)
- 道路の橋（温暖、東西）: ![道路の橋](2026-12-09_bridge-deck-screens/temperate_road_ew.png)
- 道路の橋（雪）: ![道路の橋の雪](2026-12-09_bridge-deck-screens/snow_road_ns.png)
- 線路の橋（温暖）: ![線路の橋](2026-12-09_bridge-deck-screens/temperate_rail_ns.png)
- 道路の高架（温暖）: ![高架](2026-12-09_bridge-deck-screens/temperate_elev_ns.png)
- 道路の高架（雪）: ![高架の雪](2026-12-09_bridge-deck-screens/snow_elev_ns.png)
- バスが橋を通る所: ![バス](2026-12-09_bridge-deck-screens/bus_0.png) ![バス](2026-12-09_bridge-deck-screens/bus_1.png)

## 確かめていないこと

- 路肩の白線（8.65）は縁石の隣で見えにくい。
- 雪の歩道は灰色のまま（雪が積もった見た目にはしていない）。
- 高架は平らな所にだけ置いた。高さを変えた所は撮っていない。
- シートの斜め・曲がり・坂のセルは 1 つずつ見ていない（全体と雪の行だけ見た）。
- 橋の高さが 4 段以上の場合。
