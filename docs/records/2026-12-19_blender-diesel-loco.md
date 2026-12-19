# ディーゼル機関車を Blender で描き直した（#683）

2026-12-19。親 [#670](https://github.com/128-bit-net/pak256/issues/670)。見本の最終の見た目（試作 `models_r2.py` の `build_loco`）を、512 のセル・8 方向の本番に入れた。モデル `objects/vehicle/rail/diesel_loco/blender/diesel_loco.py`、描くスクリプト `render_diesel_loco.py`（`tools/blender` を使う）。形と画像の判断は Opus のサブエージェント。

## 結果

- 今の絵（箱塗り）と重ねた。8 方向とも外接枠の差は 1〜2px 以内（左・上・右・下の最大 2px）。足元の菱形・原点・車輪の下端（`RAIL_WHEEL_DROP_PX`）・位置合わせ -128,-128 は今のまま。 [今と新（3 倍）](2026-12-19_blender-diesel-loco-screens/compare_3x.jpg)・[重ね](2026-12-19_blender-diesel-loco-screens/overlay_4x.png)・[新だけ 6 倍](2026-12-19_blender-diesel-loco-screens/new_6x.png)
- 緩衝梁は暗い灰色（判断 508）。会社の色の面は今の絵に無いので使っていない。特別な色・半透明は無い（`test_special_colors`・`test_blender_art`）。PNG は RGBA（α は 0 と 255 だけ）。
- 描く時間は 8 方向で約 70〜80 秒。同じコマンドで 2 回描いて PNG はバイトまで同じ。
- 在来線（`pak256_rail`）で、機関車 + 客車 2 両が 2 つの駅の間を速さ 90 で走った（`tools/vehicle_check/rail_run.py --head pak256_diesel_loco --coach pak256_passenger_coach --coaches 2 --cities`）。 [走行中](2026-12-19_blender-diesel-loco-screens/running.png)

## 見た点・欠点

- 外接枠を今の絵に合わせるため、試作の見本より、連結器が前に出ない・台車が内に寄る・床下のタンクが短い・ステップが 1 段になっている。
- 屋根は青（見本に合わせた）。ファンの網は淡い灰色。
- 真横（sw・ne）の両端に、緩衝梁の上面が幅 1px の暗い灰色の縦の帯として出る（梁が運転室の前面から 0.17m 出る形のとおり。今の絵には無い）。
- s・w・n・e・se・nw は上端が今の絵より 1px 下（屋根の角の丸め）。

## 確かめていないこと

- 曲がり・坂・橋・トンネルでの見え方、夜の見え方。
- 同じ機関車を使う狭軌・広軌の車両（別の絵）との並び。
