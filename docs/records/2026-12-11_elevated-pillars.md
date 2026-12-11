# 高架の道の絵に橋脚を描き込む（#480、2026-12-11）

[#480](https://github.com/128-bit-net/pak256/issues/480)。今の決まりは [高架・橋・トンネル・坂](../../site/spec/elevated.md) の「高架の柱」。

## 決めたこと

- 本体は高架の道の絵だけを描く。pak128 と同じく、柱を道の絵に描き込む。
- 判断 283: 直線と坂は、柱を床の端寄りに 2 本（曲がり・丁字・斜め・行き止まりは中央の 1 本）。下に道や線路がある所で柱がその上に立つことは、承知の上の選択。
- 判断 284: 別置きの橋脚（`pak256_rail_pier`・`pak256_road_pier`）は外す。保存データの互換は直さない。

見本は [線路](2026-12-11_elevated-pillars-screens/sample480_rail.png)・[道路](2026-12-11_elevated-pillars-screens/sample480_road.png)・[下に道がある所](2026-12-11_elevated-pillars-screens/sample480_under.png)、本番の前後は [線路](2026-12-11_elevated-pillars-screens/ingame480_rail.png)・[道路](2026-12-11_elevated-pillars-screens/ingame480_road.png)（OTRP v64、右側通行、温暖、3 倍）。雪の絵はシートで見ただけで、ゲームでは撮っていない。

## 初期マップの直し方

`demo/demo.sve` の橋脚の道（モノレールの種類、21 升）は、直す前の pak でゲームに読ませ、`command_x(tool_remove_way)` で撤去して保存窓から保存した。

- 保存窓の OK の位置は `gui.get_windows()` と `gui.get_window_components()` の `screen_bounds` で読む（窓の開く位置は実行ごとに違う）。
- 保存データの 1 行目の pak の名前は、読ませた pak のフォルダの名前になる。作業フォルダの `pak/` で保存したので、`pak256` に書き戻した。
- 保存し直したので、ゲームの中の時間がわずかに進み、歩行者の数なども変わっている。
