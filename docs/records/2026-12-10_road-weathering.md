# 自前の道の汚しと精細化のラウンド（道路の 1 回目）

[#340](https://github.com/128-bit-net/pak256/issues/340)。版は地上の街の道路と街どうしの道路で比べ、選んだ版を高架・橋・トンネルにも入れた。

## 進め方の決定

| 項目 | 決定（2026-12-10、ユーザー） |
|---|---|
| 汚しの色・幅・濃さ | 試して決めてよい。規格の寸法・値は変えない（判断 250） |
| 回す順番 | 道路 → 線路 → 路面軌道 → 運河・モノレール → 踏切（判断 251） |
| 道路の版 | e（わだち ×0.8）を選ぶ（判断 252） |

## 試した版

描き分けは `way.json` の `weathering` で指定する（`tools/ami_way_blender.py` の `road_weathering`）。試しの版は、本番の `way.json` に `weathering` だけを足した写し。

| 版 | `weathering` | 見え方 |
|---|---|---|
| 今 | なし（AMI の幹線道路の路面の色） | AMI の道路よりかなり暗い。わだち・油の帯はほぼ読めない |
| c | `{"asphalt": "street"}` | AMI の生活道路と同じ明るさ。わだちの色が路面と同じになり、見えない |
| cw・cn・co | c に `"rut": "wide"`・`"rut": "none"`・`"oil": false` | c との違いは画面でほぼ読めない |
| d1・d2・d3 | わだち ×0.85・×0.7・なし、油 ×0.75・×0.6・×0.6 | わだちは d1 でうっすら、d2 ではっきり。油は元の色（路面より暗い）より薄くなったので、倍率を掛けるのをやめた |
| e | `{"asphalt": "street", "rut_k": 0.8}` | うっすらした帯（街・街どうし） |
| f | `{"asphalt": "street", "rut_k": 0.7}` | はっきりした帯（街・街どうし） |

`rut_k` は、いちばん濃い層の色の、路面の色に対する倍率（広い層ほど路面に近づける）。油の帯は元の色のまま。わだちと油の位置（`road.wear_in`・`road.wear_out`・`road.oil`）は変えていない。

直線を横切る向きの明るさ（256 階調、道に沿って平均）では、AMI の生活道路の帯は路面より約 9 暗く、d1 は約 5、d2 は約 11 暗かった。

## 評価（今の絵と比べる）

| 観点 | e・f |
|---|---|
| ① 欠陥 | 撮った場面では欠け・段・すき間は見えない。`sheet_audit.py` と輪郭の差は流していない |
| ② 写実 | わだちが読める |
| ③ くどさ | 道路には物差しが無い（AMI の知見の 11 章）。数値では測っていない |
| ④ そろい | 街と街どうしは同じ指定。版が決まった後、高架・橋・トンネルにも同じ指定を入れた（下の「本番に入れた物」） |

## 見本

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA256 `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`）、右側通行。左から今・c・e・f・AMI（ami-256-alpha.11）。車両は街の車（温暖だけ）。

- 街の道路: [温暖](2026-12-10_road-weathering-screens/city_warm.png)・[雪](2026-12-10_road-weathering-screens/city_snow.png)
- 街どうしの道路: [温暖](2026-12-10_road-weathering-screens/inter_warm.png)・[雪](2026-12-10_road-weathering-screens/inter_snow.png)

## 本番に入れた物

`infra/road/` の `pak256_road_city`・`pak256_road_inter`・`pak256_road_elev`・`pak256_road_bridge`・`pak256_road_tunnel` の `way.json` に、`"weathering": {"asphalt": "street", "rut_k": 0.8}` を足して描き直した。道路の面を写す踏切 4 つ（線路と街・街どうし、運河と街・街どうし）も描き直した。

車庫（`pak256_road_depot`）は壁だけを描き、道路の面が無いので変えていない。橋脚（`pak256_road_pier`）も面が無い。試しの道路（`pak256_road_trial`、配布しない）は変えていない。

変更前と変更後（左が変更前。ゲームの画面を 2 倍に拡大して切り出した物）:

- 地上: [温暖](2026-12-10_road-weathering-screens/after_ground_warm.png)・[雪](2026-12-10_road-weathering-screens/after_ground_snow.png)
- 高架・橋・トンネルの入口: [温暖](2026-12-10_road-weathering-screens/after_deck_warm.png)・[雪](2026-12-10_road-weathering-screens/after_deck_snow.png)

撮った場面、線路・運河との踏切（温暖、直交）、路面軌道を重ねた直線（温暖）では、路面の色の段や欠けは見えなかった。トンネルの入口の見本で変わっているのは手前の道路で、坑口の中の路面はこの画面では見えない。

## 確かめていないこと

- 坂・行き止まり、停留所を置いた所、トンネルの中を通る車両。踏切の雪の絵。
- 左側通行、本家の Simutrans。

## 線路の 1 回目

対象は地上の線路（`infra/rail/pak256_rail`）。絵はまだ本番に入れていない。汚れの色は AMI の在来線と同じ物を使っていて、AMI との違いは線路の寸法（規格どおりで AMI より細い）。

`way.json` の `weathering` を線路にも使えるようにした（`tools/ami_way_blender.py` の `track_weathering`）。値はどれも AMI の色への倍率で、全部 1 にすると今のシートと画素まで同じになる（確かめた）。雪の絵は変えない。

| 試した値 | 見え方 |
|---|---|
| `rust` 0 | レールの脇の茶色が消え、灰色になる |
| `rust` 2 | まくらぎの間が濃い茶のまだらになる |
| `oil` 2 | まくらぎの間が暗い市松になる |
| `ballast` 0.75 | 道床が暗くなる。差は小さい |
| `sleeper` 0.7 | まくらぎが道床に沈み、梯子の形が読みにくい |
| `rail` 0.5 | レール 2 本の線がはっきりする |

そこから 3 つの版にした。

| 版 | `weathering` |
|---|---|
| a | `{"rail": 0.5}` |
| b | `{"rail": 0.5, "ballast": 0.85}` |
| c | `{"rail": 0.5, "rust": 1.4}` |

見本（温暖。ゲームの画面を 3 倍に拡大した物。今・a・b・c・AMI）: [直線](2026-12-10_road-weathering-screens/rail_straight.png)・[曲がり角](2026-12-10_road-weathering-screens/rail_curve.png)・[斜め](2026-12-10_road-weathering-screens/rail_diag.png)

おすすめは a。レールが読みやすくなり、描き込みは増えない。汚れを足したいなら c。

確かめていないこと: 分かれ道・十字・行き止まり・坂、高架・橋・トンネル・車庫、踏切と跳ね橋、車両を置いた所。くどさの数値は測っていない。

### 線路の版の決定と本番

b（`{"rail": 0.5, "ballast": 0.85}`）に決まった（判断 253、2026-12-10）。`pak256_rail`・`pak256_rail_elev`・`pak256_rail_bridge`・`pak256_rail_tunnel` の `way.json` に足して描き直し、線路の踏切 3 つも描き直した。踏切と車庫は道床の面を自分で描かないので、道路との踏切の絵は変わらない。橋脚・架線は変えていない。

変更前と変更後（左が変更前。3 倍に拡大）:

- 地上: [温暖](2026-12-10_road-weathering-screens/rail_after_ground_warm.png)・[雪](2026-12-10_road-weathering-screens/rail_after_ground_snow.png)
- 高架・橋・トンネルの入口: [温暖](2026-12-10_road-weathering-screens/rail_after_deck_warm.png)・[雪](2026-12-10_road-weathering-screens/rail_after_deck_snow.png)
- 踏切・跳ね橋: [温暖](2026-12-10_road-weathering-screens/rail_after_cross_warm.png)

撮った場面では欠けや段は見えなかった。跳ね橋の上のレールは別の色の指定で、はじめは暗くならなかったので、線路の `rail` の倍率を橋のレールにも掛けるようにして描き直した（前後の画素の差で確かめた）。坂・行き止まり・車両を置いた所・踏切の雪の絵は確かめていない。

## 路面軌道の 1 回目

自前の路面軌道（`pak256_tram_track`）は AMI の `ami_tram` と同じ作りで、寸法だけが規格の値。床と縁の帯が明るく、濃くした道路（街の道路）の上で白っぽく目立つ。`way.json` の `weathering` を路面軌道にも足して（`bed`・`edge`・`rail`・`rust`。全部 1 なら本番と画素が同じ）、次を試した。路面軌道の雪の絵は夏と同じ作りなので、差し替えは雪にも効く。

| 版 | 指定 |
|---|---|
| 今のまま | なし |
| b | `{"bed": 0.8, "edge": 0.8}` |
| c | `{"bed": 0.65, "edge": 0.7}` |
| d | `{"bed": 0.8, "edge": 0.8, "rust": 1.6}` |

見本（3 倍に拡大。AMI の列は AMI の生活道路の上の `ami_tram`）: [T 字（温暖）](2026-12-10_road-weathering-screens/tram_tee_warm.png)・[曲がり角（温暖）](2026-12-10_road-weathering-screens/tram_curve_warm.png)・[T 字（雪）](2026-12-10_road-weathering-screens/tram_tee_snow.png)

おすすめは b（道路になじみ、レールと溝の線は読める。c は床と路面の差が小さくなる）。坂・行き止まり・車両を置いた所は確かめていない。架線・車庫は変えていない。

### 路面軌道の版の決定と本番

c（`{"bed": 0.65, "edge": 0.7}`）に決まった（判断 254、2026-12-10）。`pak256_tram_track` の `way.json` に足して描き直した（試しの c と画素が同じ）。路面軌道を持つ物はこの 1 つで、高架・橋・トンネル・踏切の版は無い。架線は線だけ、車庫は壁だけを描くので変えていない。

変更前と変更後（左が変更前。3 倍に拡大）: [温暖](2026-12-10_road-weathering-screens/tram_after_warm.png)・[雪](2026-12-10_road-weathering-screens/tram_after_snow.png)

## 運河・モノレールの 1 回目

どちらも AMI と同じ作りで寸法だけが規格の値。`way.json` の `weathering` を `canal`（`water`・`wall`・`coping`・`bank`）と `monorail`・`monorail_elevated`（`beam`・`pier`）にも足した。全部 1 の版は本番と画素が同じ（運河と地上のモノレールで確かめた）。

| 版 | 運河 | モノレール（地上・高架） |
|---|---|---|
| b | `{"wall": 0.8, "coping": 0.8, "bank": 0.85}` | `{"beam": 0.85, "pier": 0.85}` |
| c | `{"water": 0.8, "wall": 0.65, "coping": 0.65, "bank": 0.75}` | `{"beam": 0.7, "pier": 0.7}` |

見本（3 倍に拡大。左上が今のまま、右下が AMI）:

- 運河: [温暖](2026-12-10_road-weathering-screens/canal_trial_warm.png)・[雪](2026-12-10_road-weathering-screens/canal_trial_snow.png)
- モノレール: [温暖](2026-12-10_road-weathering-screens/mono_trial_warm.png)・[雪](2026-12-10_road-weathering-screens/mono_trial_snow.png)
- 高架のモノレール: [温暖](2026-12-10_road-weathering-screens/elev_trial_warm.png)・[雪](2026-12-10_road-weathering-screens/elev_trial_snow.png)

おすすめはどちらも b。運河は護岸の白さが抑えられ、水面の色は変わらないので周りの水とそろう。モノレールは c だと汚れて見える。坂・分かれ道・駅・車両を置いた所と、トンネルの版は確かめていない。

### 運河・モノレールの版の決定と本番

運河は b（判断 255）、モノレールは b（判断 256。地上と高架）に決まった（2026-12-10）。運河は `pak256_canal` を、モノレールは地上・高架・坑口を描き直し、運河の跳ね橋 3 つ（線路・街の道路・街どうしの道路）も描き直した。坑口の中の桁にも同じ `beam` を入れた。車庫は壁だけを描くので変えていない。

高架の門型の柱は、雪の絵では別の材質（夏の柱の写し）なので、はじめは雪だけ暗くならなかった。写しの元を差し替えて直した。

変更前・変更後・AMI（3 倍に拡大）: [温暖](2026-12-10_road-weathering-screens/cm_after_warm.png)・[雪](2026-12-10_road-weathering-screens/cm_after_snow.png)。坑口と跳ね橋の描き直し後の絵は、ゲームの中では撮っていない。

## 踏切の 1 回目

踏切の道と線路の色は、それぞれの道の絵に合わせて描き直し済み。残るのは踏切だけの部品で、`way.json` の `weathering` を `crossing`（`panel`: 踏板）と `canal_crossing`（`railing`: 欄干、`deck`: 線路の床の板）に足して試した。雪の踏板は変えない。

| 版 | 踏切（道路と線路） | 運河の跳ね橋 |
|---|---|---|
| b | `{"panel": 0.7}` | 欄干 0.8、線路の床 0.85 |
| c | `{"panel": 0.5}` | 欄干 0.65、線路の床 0.7 |

見本（6 倍に拡大。左上が今のまま、右下が AMI）:

- 踏切: [温暖](2026-12-10_road-weathering-screens/level_trial_warm.png)・[雪](2026-12-10_road-weathering-screens/level_trial_snow.png)
- 線路の跳ね橋: [温暖](2026-12-10_road-weathering-screens/lift_rail_trial_warm.png)・[雪](2026-12-10_road-weathering-screens/lift_rail_trial_snow.png)
- 道路の跳ね橋: [温暖](2026-12-10_road-weathering-screens/lift_road_trial_warm.png)・[雪](2026-12-10_road-weathering-screens/lift_road_trial_snow.png)

おすすめは踏切が c（濃くした路面になじみ、レールの線は読める。b は今との差が小さい）、跳ね橋が b（c は欄干がくすんで水面に沈む）。踏切の閉じた絵（遮断かんを下ろした状態）と車両を置いた所は確かめていない。

### 線路の跳ね橋のレール

進捗管理の指摘で拡大して見ると、橋の上のレールがまくらぎに埋もれて読めなかった（[原因の比較](2026-12-10_road-weathering-screens/deck_rail_cause.png)）。上の「線路の `rail` の倍率を橋のレールにも掛けた」が原因だった。前後の画素の差は暗くなったことを示すだけで、レールが見えるかは確かめていなかった。

倍率を掛けるのをやめ、橋のレールを main の色に戻した。見本の[温暖](2026-12-10_road-weathering-screens/lift_rail_trial_warm.png)・[雪](2026-12-10_road-weathering-screens/lift_rail_trial_snow.png)も撮り直した。

跳ね橋の絵を画素で比べると、直した後と main の違いは運河の護岸（判断 255）だけで、橋の部分は同じ。判断 253（線路の b を踏切にも写す）のうち、橋の上のレールは写さないことになる。

main の色でも、AMI のような通しの明るい 2 本には見えない。これは #340 の前からで、直していない。雪の絵では 1 本ははっきり通るので、温暖で読めないのは色の差が小さいためと見える。もう 1 本は手前の欄干に重なってほとんど見えない。直す場合の案:

1. 橋のレールだけ上面を明るい色にする（暗いまくらぎの上で線が通る。地上の線路は変えない。欄干に重なる 1 本は残る）。
2. 橋のレールの幅を 1 段広げる（寸法を変えるので仕様の確認が要る）。
3. そのままにする。

### 踏板の版の決定と本番

踏板は c（×0.5。判断 257）に決まった。踏切 2 つ（街の道路・街どうしの道路と線路）の `way.json` に `{"panel": 0.5}` を入れて描き直し、温暖で撮って確かめた。雪の踏板は変えていない。跳ね橋の版は決まっていない。

### 跳ね橋の版の決定と本番

跳ね橋は b（欄干 ×0.8・線路の床 ×0.85。判断 258）、線路の跳ね橋のレールは上面だけ明るくする（判断 259）に決まった。上面の倍率は 1.5・1.9・2.3 を描いて撮り比べ、1.9 にした（`way.json` の `rail_top`）。雪の絵のレールの上面も同じ倍率で明るくなる（夏と同じ材質。画素の比較で確かめた。画面では差は小さい）。地上の線路と寸法は変えていない。描き直した跳ね橋 3 つと、線路・モノレール・道路の坑口は、ゲームで撮って確かめた。

## 変更前・変更後・AMI の見本

街の道路（[温暖](2026-12-10_road-weathering-screens/pr_city_warm.png)・[雪](2026-12-10_road-weathering-screens/pr_city_snow.png)）・街どうしの道路（[温暖](2026-12-10_road-weathering-screens/pr_inter_warm.png)・[雪](2026-12-10_road-weathering-screens/pr_inter_snow.png)）・線路（[温暖](2026-12-10_road-weathering-screens/pr_rail_warm.png)・[雪](2026-12-10_road-weathering-screens/pr_rail_snow.png)）・路面軌道（[温暖](2026-12-10_road-weathering-screens/pr_tram_warm.png)・[雪](2026-12-10_road-weathering-screens/pr_tram_snow.png)）・運河（[温暖](2026-12-10_road-weathering-screens/pr_canal_warm.png)・[雪](2026-12-10_road-weathering-screens/pr_canal_snow.png)）・モノレール（[温暖](2026-12-10_road-weathering-screens/pr_mono_warm.png)・[雪](2026-12-10_road-weathering-screens/pr_mono_snow.png)）・[踏切](2026-12-10_road-weathering-screens/pr_crossing.png)・[跳ね橋](2026-12-10_road-weathering-screens/pr_drawbridge.png)・[橋のレールの拡大](2026-12-10_road-weathering-screens/pr_deck_rail.png)。

## 確かめていないこと

- 高架・橋・坑口を AMI と並べた比較（地上の道と、踏切・跳ね橋だけを並べた）。
- 坂、駅・停留所、行き止まり、車両を置いた所。
- 踏切の遮断かんを下ろした状態、跳ね橋の開いた状態。
- 描き直した後の高架・橋・坑口の雪の絵の一部（版を選ぶときと坑口の撮影で見た範囲を除く）。
