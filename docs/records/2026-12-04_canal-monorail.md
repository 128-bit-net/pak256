# 自前の運河とモノレール（#333、2026-12-04）

[#333](https://github.com/128-bit-net/pak256/issues/333) の 1 回目。運河・運河の車庫・地上のモノレール・そのトンネル・モノレールの車庫の絵を、AMI の Blender の道具で描いた。配布の zip には入れない。決まりは [site/spec/canal-monorail-depot.md](../../site/spec/canal-monorail-depot.md)。

道具の直しは、絵の無い PR に分けて先にマージした: [#374](https://github.com/128-bit-net/pak256/pull/374)（AMI の版）、[#376](https://github.com/128-bit-net/pak256/pull/376)（運河とモノレールの `kind`）。

## 作った物

| 名前 | 物 | 置き場 |
|---|---|---|
| `pak256_canal` | 運河 | `infra/canal/` |
| `pak256_canal_depot` | 運河の車庫 | `infra/canal/` |
| `pak256_monorail_track` | 地上のモノレール | `infra/monorail/` |
| `pak256_monorail_track_tunnel` | モノレールのトンネル | `infra/monorail/` |
| `pak256_monorail_depot` | モノレールの車庫 | `infra/monorail/` |

地上の道の名前は、車両の `pak256_monorail` と訳の鍵が重ならないように `_track` を付けた。

## 決めた値

規格の頁の値は、運河の水面 19.0（`canal.water_half` 9.5・`water_z` 0）、笠石 9.5〜10.0、桁の幅 2.24・上面 1.85、車庫の入口（運河 12.0×7.4、モノレール 6.0×7.0）。規格に無く、絵を作るときに決めた値は次のとおり。

- 笠石の高さ 0.3、護岸の底 −1.85（規格の頁の見本の値）。
- 岸の道の色は、踏み固めた土（`tools/ami_way_blender.py` の `BANK_RGB`）。
- 坂の水面は、AMI の描き方のまま坂に沿って傾ける。
- モノレールのトンネルの穴の半幅 4.5・高さ 8.0、躯体の半幅 6.0（線路のトンネルと同じ形の値）。

## 高架のモノレールは入れていない

門型の柱は、AMI の [#525](https://github.com/128na/simutrans-addon-dev/issues/525) で描けるようになるのを待つ（進捗管理の指示）。

寸法のキーと差し替えで一度描いて、ゲームで見た結果は次のとおり。試しの道具と絵はこの PR に入れず、画面だけを残す。

![高架の試し（道路の上）](2026-12-04_canal-monorail-screens/monorail_elev_trial.png)

- 規格の値（脚 12.0〜12.9、梁の下面 7.6、桁の下面 8.40）で、南の脚の下端まで切れずに描けた（[issue の注意](https://github.com/128-bit-net/pak256/issues/333)の「256 のセルの下端を越える」は、絵では起きなかった）。
- AMI は出入りする辺の全部に柱を立てるので、1 タイルに 1 つにするには、柱を減らす差し替えが要った。
- 下に道路を通すと、脚は舗装の端に立つ。高架の駅の絵は、短い脚が宙に浮いた。

## ゲームで確かめたこと

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA256 `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`）、`flat_512_left_v64`、右側通行。

- 運河: 旅客船と貨物船が往復し、今の船着き場に停まる。車庫は 4 向き。坂は 1 段・2 段。曲がり・斜め。雪。
- モノレール: 今の車両が地上の桁の上を走る。トンネルを抜ける。車庫は 4 向き。雪。
- 画面は、AMI の `46b34ae` で描いた絵で撮った（トンネルの画面は `8799436`）。`8799436` で描き直しても、絵は 1 バイトも変わらなかった。
- 西の坑口では、車両が出入りするとき、躯体の下に車体の一部がはみ出して見える。同じ場面の AMI のモノレールのトンネル（躯体が広い）では、車体は躯体に隠れた。下の画面は上が pak256、下が AMI。

  ![坑口の比べ](2026-12-04_canal-monorail-screens/monorail_tunnel_compare.png)
- 斜めの運河とモノレールの桁は、直線より細く見える（AMI の描き方）。
- 運河の車庫は、中の床も運河のまま（水面が見える）。

| 運河 | 坂 |
|---|---|
| ![運河と船](2026-12-04_canal-monorail-screens/canal.png) | ![運河の坂](2026-12-04_canal-monorail-screens/canal_slope.png) |

| 曲がりと斜め | 車庫の 4 向き |
|---|---|
| ![曲がりと斜め](2026-12-04_canal-monorail-screens/canal_curve.png) | ![運河の車庫](2026-12-04_canal-monorail-screens/canal_depot.png) |

![雪の運河](2026-12-04_canal-monorail-screens/canal_snow.png)

| モノレールと車両 | 車庫の 4 向き |
|---|---|
| ![モノレール](2026-12-04_canal-monorail-screens/monorail.png) | ![モノレールの車庫](2026-12-04_canal-monorail-screens/monorail_depot.png) |

| トンネル | 雪 |
|---|---|
| ![トンネル](2026-12-04_canal-monorail-screens/monorail_tunnel.png) | ![雪のモノレール](2026-12-04_canal-monorail-screens/monorail_snow.png) |

![雪のモノレールの車庫](2026-12-04_canal-monorail-screens/monorail_depot_snow.png)

## 残り

- 高架のモノレール（AMI の #525 の後）。
- 運河の踏切（道路 × 運河、線路 × 運河）。
- 線路の車庫の入口が、規格（8.0×7.6）でなく AMI の既定のまま（#330 の物）。
- モノレールの車庫の戸口で、桁の上の縁に沿って地面が点々と透ける（戸口の見える 2 向きをゲームで見た）。運河の車庫の同じ 2 向きでは見当たらない。線路の車庫は、絵を重ねて数えた点がある（ゲームでは未確認）。
- 西から南へ斜めに分かれるモノレールの分岐で、桁の側面に暗い三角が出る。AMI の `ami_monorail_straddle` を並べて敷くと、同じ三角が出る。
