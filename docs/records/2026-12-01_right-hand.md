# 右側通行の地図での道路の車両・街の車・歩行者・停留所・車庫・路面電車（2026-12-01）

## 背景

[#226](https://github.com/128-bit-net/pak256/issues/226)。pak256 は右側通行にそろえる（[#221](https://github.com/128-bit-net/pak256/issues/221)）が、今までの確かめは左側通行の地図が元だった（右側通行は、絵をずらした写しを左側通行の地図で見ただけ）。ここでは地図の設定 `drive_left` を 0 にして確かめた。この確かめでは、絵も設定ファイルも直していない。

## 使った本体とデータ

- 検証環境の `sim-WinGDI64-OTRPv64.exe`（v64 の公開版。SHA256 `D2F1C2114088415F0E4DFDDD565AD42238D86A247DD16511127AD81AE0C599CF`）。11-27 以前の画像は混ぜていない。
- 保存データ `flat_512_left_v64` の写し。温帯（x<256）、昼、拡大 3。元のファイルの SHA256 は撮影の前後で同じ（先頭 `FC0E0C824812CDD7`）。
- pak は main の `6215067` を `tools/build.py` で組んだ物（AMI は `ami-256-alpha.9`）。makeobj の警告は無い。

## 手順

```
python -X utf8 docs/records/2026-12-01_right-hand-screens/shoot.py <検証環境> <ポート> <出力> d0
python -X utf8 docs/records/2026-12-01_right-hand-screens/shoot.py <検証環境> <ポート> <出力> d1
python -X utf8 docs/records/2026-12-01_right-hand-screens/shoot.py <検証環境> <ポート> <出力> d0 --scenes return
python -X utf8 docs/records/2026-12-01_right-hand-screens/shoot.py <検証環境> <ポート> <出力> d1 --scenes return
python -X utf8 docs/records/2026-12-01_right-hand-screens/compose.py <出力> docs/records/2026-12-01_right-hand-screens
```

- `d0` が右側通行（`drive_left=0`）、`d1` が左側通行（`drive_left=1`）。起動のたびに設定の窓で切り替え、閉じて開き直したチェックと `settings.get_drive_on_left()` の両方を確かめてから、道と車両を置いた。撮った後にも同じ値を読んだ。
- 画像は左が右側通行、右が左側通行。走っている車両は撮る瞬間の位置が左右でそろわない。街の車と歩行者は、出る物と場所が起動ごとに違う。
- 場面 `meet`・`citycar2`・`tram4`・`tramdepot` は、同じスクリプトの `--scenes` で後から撮った（`tram4` は右側通行が時間切れ、左側通行が `run_squirrel` の失敗で終わりの前に止まったが、どちらも場所と向きの 10 組を撮れた）。追い越しの戻り際は `--scenes return` で撮り、西向きの 1 コマ（`return_w_2`）だけを使った（東向きの回は途中で止まった）。
- 右側通行の西向きの追い越しは、1 回目の撮影が 1 タイル遅れて車線に戻った後が写ったので、撮り直した画像を使っている。
- 一覧の画像は 256 色にしてある。

## 結果

| 物 | 右側通行で見たこと | 画像 |
|---|---|---|
| バス・郵便のトラック・石炭のトラックの車線 | 直線 4 方向・斜め・直角の曲がり・十字路で、進む向きの右の車線を走る。左側通行と左右が入れ替わった形で、右側通行だけに出るずれは見当たらない。画面で横向き・縦向きになる斜めの道では、車体が白線に掛かる（左側通行も同じ） | `loop_bus.png`・`loop_mail.png`・`loop_coal.png`・`cross.png` |
| 向かい合う 2 台の前後の順 | 直線（東西・南北）と直角の曲がり 4 種で、画面の手前の車両が手前に描かれる。順の誤りは見当たらない | `meet_straight.png`・`meet_corner.png` |
| 道路の停留所（バス停・荷役所）と停まる所 | 右の車線に停まる。東行き・北行きは手前の車線、西行き・南行きは奥の車線で、奥の車両の陰で待合・小屋の下側が隠れる（左側通行では向きが入れ替わる）。白線の外の歩道との重なり方は左右で同じ。車両のいない停留所の画面は、左右で画素の差が無い | `stops_ew.png`・`stops_ns.png` |
| 追い越し（停留所で積載を待つ石炭トラックをバスが抜く） | 4 方向とも、左の車線に出て抜き、右の車線に戻る。戻った直後は、抜いた車のすぐ前に入り、後ろの端が運転台に隠れる（下の「追い越しの戻り際」） | `overtake_e.png`・`overtake_w.png`・`overtake_s.png`・`overtake_n.png` |
| 道路の車庫の出入り（AMI の `ami_road_depot`、道の 4 辺） | 出入りできる。車庫の柱の近くで、柱が車両に掛かって車両が欠けて描かれる瞬間がある（下の「車庫の柱」） | `depot_north.png`・`depot_south.png`・`depot_west.png`・`depot_east.png` |
| 街の車（3 種） | 直線・曲がり・十字路で右の車線を走る。停まっているトラックを左の車線から抜く場面も写った。抜いて戻り、トラックに重なった 1 コマでは、手前の車が手前に描かれる。右側通行だけに出るずれは見当たらない。街の車どうしが重なる瞬間は見ていない | `citycar.png`・`citycar_turns.png`・`citycar_pass.png`・`citycar_return.png` |
| 歩行者 | 道の端を歩く（拡大して見た 3 人は白線の外）。本体の `vehicle/pedestrian.cc`（タグ `v64`）には `drive_left` を読む所が無く（本体のリポジトリで `git grep -n drive_left v64 -- vehicle/pedestrian.cc` が一致なし）、左右どちらを歩くかは人ごとに決まる。交差点の舗装を通る人がいるのは左側通行と同じ。車両や停留所の絵と重なる瞬間は撮っていない | `pedestrian.png`・`pedestrian_zoom.png` |
| 路面電車と停留所・車庫（AMI の軌道、架線あり、2 両） | 道路の上でも専用の軌道でも、軌道の中央を走る。直線は東西南北の 4 方向、停留所は北向き（専用の軌道）と西向き（道路の上）、車庫は向き 4 通りに置いた。戸から出る所が写ったのは、戸が画面の手前を向く 2 通り（配置の東・南）で、奥を向く 2 通り（西・北）は車庫の陰になり写っていない。戻る側は 4 通りとも車庫の少し手前まで写り、戸をくぐる瞬間は撮っていない。写った場面では、左右の画像で位置や前後の順の違い、架線の柱・停留所・車庫との重なりの誤りは見当たらない | `tram.png`・`tram_4dirs.png`・`tramdepot_east.png`・`tramdepot_west.png`・`tramdepot_south.png`・`tramdepot_north.png` |

![東西の道路の停留所](2026-12-01_right-hand-screens/stops_ew.png)

![南北の道路の停留所](2026-12-01_right-hand-screens/stops_ns.png)

![東向きの追い越し](2026-12-01_right-hand-screens/overtake_e.png)

![直線のすれ違い](2026-12-01_right-hand-screens/meet_straight.png)

![曲がりで出会う 2 台](2026-12-01_right-hand-screens/meet_corner.png)

![路面電車](2026-12-01_right-hand-screens/tram.png)

![路面電車の 4 方向](2026-12-01_right-hand-screens/tram_4dirs.png)

![歩行者](2026-12-01_right-hand-screens/pedestrian.png)

![歩行者の拡大](2026-12-01_right-hand-screens/pedestrian_zoom.png)

### 車庫の柱

車庫の出入り口の前の道路で、車庫の手前の柱が車両の上に描かれ、車体の端が欠ける・三角に切れる瞬間がある。右側通行（北の脇の車庫など）と左側通行（西の脇の車庫など）の両方で起き、出る場所が違う。

- `ami_road_depot` の絵を `tools/pakimage.py` で書き出して調べた。4 向きの手前と奥の絵は、どれも車庫のタイルの菱形の下の辺より下に画素が無い。絵がタイルからはみ出して道に掛かっているのではない。
- 車両がタイルの境をまたぐときに、本体の描く順で柱が後から描かれると見ているが、本体のコードは追っていない。
- ユーザーの決定で直さない（記録だけ。2026-12-01、[#226](https://github.com/128-bit-net/pak256/issues/226)）。下の追い越しの戻り際も同じ。

![車庫の柱（拡大）](2026-12-01_right-hand-screens/depot_pillar.png)

![北の脇の車庫](2026-12-01_right-hand-screens/depot_north.png)

![西の脇の車庫](2026-12-01_right-hand-screens/depot_west.png)

### 追い越しの戻り際

追い越した車両は、抜いた車のすぐ前で元の車線に戻り、後ろの端が抜かれた車の運転台に隠れる瞬間がある（手前の車が手前に描かれていて、順は正しい）。右側通行と左側通行で同じ形に出る。車線に戻る時機は本体の動きで、pak の絵では変えていない。

![戻った直後](2026-12-01_right-hand-screens/overtake_return.png)

## 確かめていないこと

- 本家の Simutrans。
- 右側通行の新しい地図（読み込んだ地図の設定を切り替えて確かめた）。
- 坂、橋、トンネル、雪の気候、夜、拡大 3 以外。
- `ami_road_local` 以外の道路（一方通行・高速道路・追い越しの形を変えた道を含む）。
- 十字路で 2 台の絵が重なる瞬間の前後の順（十字路の画面には、重なる瞬間が写っていない）。
- 2 両以上の連結の道路の車両（輪には 2 両の編成も走らせたが、撮る対象にしていない）。
- 路面電車と道路の車両が同じ道に並ぶ場面。路面電車の東向き・南向きの停留所。路面電車が車庫の戸をくぐる所（配置の西・北の出る側は全く写っていない）。
- 線路の車両・線路の駅・モノレール・港（線路の直線の列車は、[#221 の信号の確かめ](2026-12-01_signal-drive-left.md)で `drive_left` を替えても画素が変わらないことを見ている）。
