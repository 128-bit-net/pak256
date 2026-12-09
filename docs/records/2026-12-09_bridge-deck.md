# 2026-12-09 橋・高架の床の縁石と歩道、橋の手前の欄干（#423）

対象: [#423](https://github.com/128-bit-net/pak256/issues/423)（⑤ 床の縁石と歩道、⑦ 橋の手前の欄干、⑧ 橋の途中の絵）。AMI は触らず、pak256 の `tools/ami_way*.py` の hook で描いた。`infra/ami.env` の `AMI_COMMIT` は上げていない。

## 決まったこと

- ⑤ 道路の高架と橋の床に、縁石（高さ 0.15、8.8〜9.0）と歩道（9.0〜12.0）を描く。欄干（12.0〜12.3、高さ 1.1）は消さずに残す。way.json の `"deck_curb": true` で入れる。
  - 橋の床の基盤（縁石の外の歩道に見える面）は、青い鋼のままでは歩道に見えないため、舗装と同じコンクリート色にした。桁は青いまま。前後は `temperate_road_ns.png`（左が前、右が後）。
  - 路側の白線（8.65）は、地上の街の道路と同じく消した（縁石が車線の端。`deck_curb` で `edge_line=False`）。
  - 雪の歩道: 地上の道路は縁石の外が雪（白）なので、橋・高架の基盤も雪の絵では白くした（`snow_base`）。
  - 線路の橋には欄干が無い（もとの絵のまま）。
- ⑦ 橋の手前の欄干（`frontimage*` など）を、橋のシートの手前の段（`front_row=4`）に分けて描く。dat の手前の行は、奥の行の 4 行下を指す。雪の奥の行は 4 行ずらす（シートは 7680×8192）。
  - 見た目の差は、ゲームで車を通しても縁石の低い時は出なかった。縁石を描いてからは、バスが手前の縁石の後ろを通るのが見える（`2026-12-09_bridge-deck-screens/bus_*.png`）。
- ⑧ `backimage2`・`backpillar2` は足さない。**本体が `backimage` を使うので要らない。**
  - 足していなくても本体は `backimage` に戻るので、描かれなくなることは無い。直したのは `frontimage2` が空だったこと（手前の絵）。
  - 本体は、橋の高さが 2 段以上でも `backimage2` が空なら `backimage` を使う（`descriptor/bridge_desc.cc`）。`backpillar2` は古いセーブでしか使わない（AMI 側の確認は [AMI#607](https://github.com/128-bit-net/AMI/issues/607)）。
  - pak256 のゲームで 2 段の橋を架けて確かめた。足していない版でも途切れなかった。4 段は撮っていない。
  - 手前の `frontimage2`・`frontpillar2` は空のセル（`0.9`）のままにした。

## 見本（前｜後）

前が左、後が右。温暖と雪、道路の橋・線路の橋・道路の高架。

- 道路の橋（温暖、南北）: ![道路の橋](2026-12-09_bridge-deck-screens/temperate_road_ns.png)
- 道路の橋（温暖、東西）: ![道路の橋](2026-12-09_bridge-deck-screens/temperate_road_ew.png)
- 道路の橋（雪）: ![道路の橋の雪](2026-12-09_bridge-deck-screens/snow_road_ns.png)
- 線路の橋（温暖）: ![線路の橋](2026-12-09_bridge-deck-screens/temperate_rail_ns.png)
- 道路の高架（谷越し。両端を高さ 2 に上げ、谷の上は地面から 2 段上。橋脚 `pak256_road_pier` を先に敷いた。上が前（main）、下が後）: ![高架 南北](2026-12-09_bridge-deck-screens/temperate_elev_ns.png) ![高架 東西](2026-12-09_bridge-deck-screens/temperate_elev_ew.png)
- 道路の高架（雪）: ![高架の雪 南北](2026-12-09_bridge-deck-screens/snow_elev_ns.png) ![高架の雪 東西](2026-12-09_bridge-deck-screens/snow_elev_ew.png)
- 高架の折れ曲がり（ジグザグ）と、地上の道路との継ぎ目の縁取りは、前（main）にも同じ形で出る。今回の変更ではなく、ゲームの坂のつき方と高架の端の絵による。
- バスが橋を通る所（白線を消す前の撮影）: ![バス](2026-12-09_bridge-deck-screens/bus_0.png) ![バス](2026-12-09_bridge-deck-screens/bus_1.png)

## 確かめていないこと

- 高架の端の斜め・坂の継ぎ目（谷越しの撮影では、台との継ぎ目が折れて見える所がある。ゲームの坂の付き方による）。
- シートの斜め・曲がり・坂のセルは 1 つずつ見ていない（全体と雪の行だけ見た）。
- 橋の高さが 4 段以上の場合。
