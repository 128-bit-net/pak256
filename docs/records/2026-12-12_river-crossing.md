# 川を渡る線路・道路が運河の絵になる（#496）

## 原因

本体（OTRP のソース）を読んだ結果です。

- 踏切（crossing）は way の種類と速さだけで選ばれます（`dataobj/crossing_logic.cc` の `get_crossing`）。川は `waytype=water`・`system_type=255` の way なので、運河の跳ね橋がそのまま当たります。
- 升では、線路か道路の way → 水の way → 踏切の奥の絵 → 手前の絵の順に重なります（`dataobj/objlist.cc` は way を waytype の小さい順に置き、`boden/grund.cc` の `display_boden` がその順に描きます）。
- 跳ね橋の奥の絵は、下地に運河の直線のセルを焼き込んでいました。そのため川の絵が運河の絵に隠れました。

## 直したこと

`tools/ami_way_blender.py` の `water_from_way` で、跳ね橋の下地の運河の絵を透明にしました（色は残します）。水は下の way の絵（運河か川）が出ます。AMI の道具と本体は直していません。線路 1・道路 2 の跳ね橋のシートを描き直しました。

幅の狭い川では、床が立っている間、床の根元と水際の間に線路・道路が地上に見えます。2026-12-12 にユーザーが「このまま作る」と決めました。線路の跳ね橋も同じ日に「一緒に直す」と決めました。

## 確かめ

2026-12-12、OTRP v64、右側通行、`flat_512_left_v64`。

開いた状態（左が直す前、右が直した後）。

![道路と線路が川と運河を渡る所の前後](2026-12-12_river-crossing-screens/open.png)

閉じた状態（船が通る）。

![川の上で跳ね橋が立ち、船が通る](2026-12-12_river-crossing-screens/closed.png)

シートのコマをゲームと同じ順に重ねた比べ（3 倍）。

![街の道路の跳ね橋。川 3 段と運河の前後](2026-12-12_river-crossing-screens/sample_city_ns.png)

![線路の跳ね橋、南北。川 3 段と運河の前後](2026-12-12_river-crossing-screens/sample_rail_ns.png)

![線路の跳ね橋、東西。川 3 段と運河の前後](2026-12-12_river-crossing-screens/sample_rail_ew.png)

運河を渡る所は、コマの合成で欄干と桁の縁の 1px の色が最大 11/255 変わるだけです。

`tools/test_ami_way.py` に、跳ね橋の開いた絵が床の外に水を持たないことの検査を足しました。
