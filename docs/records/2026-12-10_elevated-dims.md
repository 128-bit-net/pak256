# 2026-12-10 高架の床・桁・柱の値を決める（#434）

対象: [#434](https://github.com/128-bit-net/pak256/issues/434)（親 #433）。規格 `site/spec/elevated.md` が「見本の値」としていた値を、ユーザーの判断で本番の値にした。規格整備のフェーズでは根拠のない数値を入れない（判断 181・184）ので、案と根拠を先に出して判断をもらった（案の表と見本は [#434 のコメント](https://github.com/128-bit-net/pak256/issues/434#issuecomment-7556066005)）。

## 決まったこと

| 値 | 決定 | 判断 |
|---|---|---|
| 桁の半幅 | 線路 5.4・道路 11.1（床の半幅 6.6・12.3 − AMI の内寄せ 1.19m を 1.2 に丸めた値）。頭の梁の幅（`pier.cap_across`）も桁にそろえる（10.8・22.2） | 187（AMI の内寄せ） |
| 床の板と桁の内訳 | 今のまま（線路 0.4/0.6、道路 0.4/1.2）。合計は床の上面・下面の決定で固定 | 188 |
| 高架の柱の形・橋の柱 | 今のまま（柱 2.4×1.6・3.2×2.0、橋の柱 2.4・3.2） | 189 |
| `pole_shift` | 11.5 のまま | 189 |

実物の構造の数値は、一次資料を確かめられず案に入れていない。柱の形・`pole_shift` に出典は無い（決めた人の判断）。

## 絵に入れた物

- 道路: `infra/road/dims.json` と `pak256_road_elev`・`pak256_road_bridge` の `way.json` の dims の写しで、`elevated.body_inset` 2.3 → 1.2、`pier.cap_across` 20.0 → 22.2。`pak256_road_elev` と `pak256_road_pier` を描き直した。橋（`pak256_road_bridge`）は桁を内寄せ 0 で描くので、絵は変わらない。
- 線路（桁 5.4、梁 10.8）は、#371 の描き直しの後に `infra/rail/dims.json` を変えて描き直す。

- 規格 `site/spec/rail.md` の `pole_shift` の「案」を「決定」に直した。`docs/layout.md` の梁の幅の値も合わせた。
- 規格の断面の図（`site/public/spec/elevated-section.png`）は旧い見本の値（桁 4.0・10.0、梁 ±10.0）のままで、規格の頁に注記した。描き直しは別（図を作る道具 `docs/records/2026-12-03_elevated-spec-screens/compose.py` の値を直す）。

## 確かめたこと

- `python -X utf8 tools/ami_way.py render --force pak256_road_elev pak256_road_bridge pak256_road_pier` を流し、変わったのは elev と pier の絵だけ（橋の絵はバイトで同じ）。`python -X utf8 -m unittest tools.test_ami_way` は 74 件とも通った。docs-lint はエラー 0。
- 道路の dims の写し 3 か所（`infra/road/dims.json`、`pak256_road_elev`・`pak256_road_bridge` の `way.json`）は、`elevated.body_inset` 1.2・`pier.cap_across` 22.2 でそろっている。

## 見本（前｜後）

温暖と雪、東西と南北。シートの 512 セルを重ねた絵で、2 倍に拡大した（高架は橋脚の 64px 上）。雪の橋脚の絵は無い（橋脚のシートは 1 気候）ので、雪は床だけ。

![道路の高架の前後](2026-12-10_elevated-dims-screens/road_before_after.png)

## 確かめていないこと

- ゲームでの見た目（判断の後に撮る）。
- 線路の絵（#371 の後）。
