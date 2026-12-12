# 2026-12-12 道路の橋の桁の内寄せ（#519）

対象: [#519](https://github.com/128-bit-net/pak256/issues/519)。#473 の洗い出しで、道路の橋は `elevated.body_inset` 1.2m が効かないことが分かった（判断 325）。

## 決まったこと

**今のまま**（判断 361、2026-12-12）。道路の橋の桁は、床の端まで（半幅 12.3）の青い帯にする。絵と `way.json` は変えず、[規格の頁](../../site/spec/elevated.md)に書き足した。

判断 357 も「今のまま」だったが、下の誤った見本で出たので、正しい見本で取り直した。

## 分かったこと

- 効かないのは設定の漏れではなく、AMI の道具が道路の橋だけ `body_inset=0.0` に固定しているため（`AMI_COMMIT` 7c1da2e の `addons/ami/blender/render.py` 830〜844 行）。コメントは、床の縁の下に青い鋼の帯を壁の外の面まで出す見せ方で、2026-11-19 にユーザーが確定したと書いている。pak256 でも [#423](2026-12-09_bridge-deck.md) で、桁は青いままにした。
- 線路の橋は、高架の内寄せを引き継ぎ、桁は灰色（青い画素は 0）。
- 高架の内寄せは 1.2m。`way.json` の `dims` の値は m で、描く前に 2.64 で割られる。直線 東西の x=180・200・220 で、床の下の構造の下端は高架の道路と橋の 1.2m が同じ y（282・292・302）で、橋の 0m はそれより 6px 下。
- **`way.json` の `profile` の長さは m でなく描く道具の単位（1 単位 = 2.64m）。** 橋を内寄せ 1.2m で描くには `"body_inset": 0.454545`（1.2 / 2.64）を書く（採らなかった）。

青い画素（青が赤より 25 以上大きく、緑以上の画素）の数。シートの 1 セルの奥と手前を重ねた物。今 → 内寄せ 1.2m:

| 場面 | 温暖 | 雪 |
|---|---|---|
| 直線 南北 | 1512 → 668 | 1435 → 605 |
| 直線 東西 | 1475 → 568 | 1403 → 547 |
| 端の坂 n | 529 → 4 | 527 → 3 |
| 端の坂 w | 822 → 4 | 807 → 4 |
| 端の坂 2段 n | 869 → 0 | 867 → 0 |
| 坂から始まる端 n | 848 → 23 | 848 → 23 |
| 坂から始まる端 e | 1189 → 576 | 1189 → 575 |

## 誤った見本

最初の見本の「案（内寄せ 1.2）」は、`profile` に `1.2` を書いて描いたので、**実際は約 3.2m の内寄せ**（半幅 約 9.1）だった。長辺の青い帯が見えなくなるという説明も、この絵の話で誤り。`issue-519-road-bridge-girder` の 7a0a6b9 までの画像と、issue の最初の見本のコメントがこれに当たる。下の 3 列の右の列は、その画像を「約 3.2m（参考）」と書き直した物。

## 見本

ゲーム（OTRP v64、`addon_check`、`flat_512_left_v64`、右側通行、等倍。exe の SHA256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`）。橋は下の道をまたぐ 2 段。

3 列は、左から 0m（今）／1.2m（高架と同じ）／約 3.2m（参考）:

![東西の橋 3 案](2026-12-12_road-bridge-girder-screens/three_game_ew.png)

![南北の橋 3 案](2026-12-12_road-bridge-girder-screens/three_game_ns.png)

![直線 3 案（3 倍）](2026-12-12_road-bridge-girder-screens/three_flat_x3.png)

端の坂（最近傍で 3 倍。左が今、右が 1.2m）:

![端の坂](2026-12-12_road-bridge-girder-screens/ends_x3.png)

高架の道路との比べ（2 倍）:

![高架との比べ](2026-12-12_road-bridge-girder-screens/elev_vs_bridge.png)

2 列の版: [東西の橋](2026-12-12_road-bridge-girder-screens/game_ew.png)・[南北の橋](2026-12-12_road-bridge-girder-screens/game_ns.png)・[直線](2026-12-12_road-bridge-girder-screens/flat_x3.png)。

見た点: 内寄せ 1.2m では、直線の青い帯が細くなって残り、端の坂の青い線はほぼ消え、ゲームでは橋の下から柱の頭が小さく出て見える。

## 作り直し方（2 列の版）

リポジトリの直下で、次の順に流す。スクリプトは `2026-12-12_road-bridge-girder-screens/` にある。

1. `infra/road/pak256_road_bridge/pak256_road_bridge.png` を `work/519/before.png` に写す。
2. `way.json` の `profile` に `"body_inset": 0.454545` を仮に足し、`python -X utf8 tools/ami_way.py render --force pak256_road_bridge` で描く。できた PNG を `work/519/after.png` に写し、`infra/` の変更は戻す。
3. シートの見本: `samples.py <リポジトリ>`、`elev.py <リポジトリ>`。
4. ゲーム: `tools/build.py` の後、`afterpak.py <リポジトリ>` で案の pak を作る。`shoot.py <検証環境> work/519/shot_before <ポート> build/pak` と `shoot.py <検証環境> work/519/shot_after <ポート> work/519/pak_after` を流し、`gamecompose.py <リポジトリ>` で並べる。

3 列の版は、この 2 列の版に、上の誤った見本の右の列を足して並べた物（作るスクリプトは残していない）。

## 確かめていないこと

- 3 段以上の高い橋、川や谷をまたぐ橋、車両が橋を通る所（内寄せ 1.2m の側）。
