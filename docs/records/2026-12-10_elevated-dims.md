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
- 線路: #371（PR 441）のマージの後に main を取り込み、`infra/rail/dims.json` の `elevated.body_inset` 2.6 → 1.2、`pier.cap_across` 8.0 → 10.8。`pak256_rail_elev`・`pak256_rail_pier` と、`pak256_rail_bridge`（線路の橋は絵が変わった）を描き直した。

- 規格 `site/spec/rail.md` の `pole_shift` の「案」を「決定」に直した。`docs/layout.md` の梁の幅の値も合わせた。
- 規格の断面の図（`site/public/spec/elevated-section.png`）は、`docs/records/2026-12-03_elevated-spec-screens/compose.py` の案 B の桁・梁の値を直して、図だけ描き直した（その記録の `section_*.png` は触らない）。

## 確かめたこと

- `python -X utf8 tools/ami_way.py render --force pak256_road_elev pak256_road_bridge pak256_road_pier` を流し、変わったのは elev と pier の絵だけ（橋の絵はバイトで同じ）。`python -X utf8 -m unittest tools.test_ami_way` は 74 件とも通った。docs-lint はエラー 0。
- 道路の dims の写し 3 か所（`infra/road/dims.json`、`pak256_road_elev`・`pak256_road_bridge` の `way.json`）は、`elevated.body_inset` 1.2・`pier.cap_across` 22.2 でそろっている。

- 線路は `python -X utf8 tools/ami_way.py render --force pak256_rail_elev pak256_rail_pier pak256_rail_bridge` を流し、`pak256_rail_elev`・`pak256_rail_pier`・`pak256_rail_bridge` の絵が変わった（線路の橋は絵が変わる。道路の橋は変わらない）。`tools/build.py` で組み直し、ゲームで撮った。

## 見本（前｜後）

前は 2b4ed58（#434 の前の main）から組んだ pak、後は今の組み。AMI の pak は同じで、`pak_infra` だけ入れ替えた。OTRP v64（検証環境 `addon_check`）、`flat_512_left_v64`、右側通行、ポート 47810〜47813。左が前、右が後。

### シートの 2 倍（高架の床と橋脚のセルを重ねた絵。`compose_sheet.py`）

温暖と雪、東西と南北。雪の橋脚の絵は無い（橋脚のシートは 1 気候）ので、雪は床だけ。

- 線路: ![線路の高架の前後](2026-12-10_elevated-dims-screens/rail_before_after.png)
- 道路: ![道路の高架の前後](2026-12-10_elevated-dims-screens/road_before_after.png)

### ゲーム（`shoot_road.py`・#371 の `shoot_rest.py`。並べ方は `compose_game.py`）

橋脚 `pak256_road_pier`・`pak256_rail_pier` を先に敷いてから高架を重ねた。

- 道路の高架（東西・南北、温暖・雪、2 倍）: ![ゲームの道路の高架](2026-12-10_elevated-dims-screens/game_road.png)
- 線路の高架（東西・坂は 2 倍、南北・斜めは等倍。坂は途中で気候が変わる）: ![ゲームの線路の高架](2026-12-10_elevated-dims-screens/game_rail_pier.png)
- 線路の橋（谷越し、橋の端、2 倍。列車が橋の端の駅で止まる）: ![ゲームの線路の橋](2026-12-10_elevated-dims-screens/game_rail_bridge.png)

見た点: 道路の高架は、床の縁の下に桁の側面が広く見え、橋脚の位置と形は変わらない。線路の高架は、桁が床の下で広がって見える（東西・南北）。線路の橋は、前後の違いがほとんど見えない（橋の絵のバイトは変わるが、見える差は小さい）。

## 確かめていないこと

- 道路の斜めと坂は撮れなかった（道路の高架の道具が回り道をして、斜め・坂の上に高架が載る場面を組めなかった。斜めの絵は桁が 1/√2 に縮むので、直線ほど変わらない見込み）。
- 道路の橋の見た目（絵が変わらないことだけ確かめた）。
- 12.5 などほかの `pole_shift`（判断 189 で変えない）。
