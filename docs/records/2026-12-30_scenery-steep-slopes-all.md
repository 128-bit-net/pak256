# 地面の飾り 9 種を、2 段の坂とゆがんだ坂にも描く（#1576）

2026-12-30。[#1576](https://github.com/128-bit-net/pak256/issues/1576)。畑・茂み・草・岩・露岩の 9 種の坂を、平地と 1 段の坂の 15 種から、本体で作れる 65 種にした。調べと試作は [#1547 の記録](2026-12-29_scenery-steep-slopes.md)。

## 絵の作り方

- **今の 15 種**: 9 種とも、足す前のシートと画素まで同じ。置き直しは要らず、置いてある飾りの見た目は変わらない。畑の手前の縁は、15 種だけに共通の部分で抜く。
- **株を置く物**（茂み・草・岩）: 急な坂では、辺をまたぐ株が地面の下へ出すぎることがある。テストの上限は上げず、`ground_decor.open_cell` が株を内へ寄せて、高さ 1 段の半分に収める。
- **露岩**: 帯は、高さの違う辺の真ん中を通り、同じ高さの辺は通らない。違う辺が 3 本の坂は、帯が 2 つに分かれる（`outcrop_art.steep_bands`）。
- **テスト**: `tools/test_scenery.py` は坂を 65 種にし、絵の無い坂があると落ちる。

仕上げ（refinement）の回は設けていない。部品も色も前のままで、坂の形を足しただけだから。

## pak の大きさ

| pak | 前 | 後 |
|---|---|---|
| `scenery.fields` | 2,020,765 | 8,764,025 |
| `scenery.shrubs` | 2,130,945 | 9,234,039 |
| `scenery.rocks` | 764,152 | 3,707,516 |
| `scenery.trees` | 464,731 | 464,731 |

単位はバイト。

## ゲームでの確かめ

`flat_1024_left_3`（左側通行）で、同じ乱数の起伏に 9 種を 12×12 升ずつ置いた。どれも 144 升に置けた。壁は、急な坂の升に納屋を建てて作った。画像は Opus が確かめた。初回は露岩の帯が升の端で切れて不合格で、直して 2 回目で合格した。

左が前、右が後。

![草の上の畑と茂み](2026-12-30_scenery-steep-slopes-all-screens/grass_fields-bushes.jpg)

![草の上の下草と岩](2026-12-30_scenery-steep-slopes-all-screens/grass_grass-rocks.jpg)

![雪の畑と茂み](2026-12-30_scenery-steep-slopes-all-screens/snow_fields-bushes.jpg)

![夜の下草と岩](2026-12-30_scenery-steep-slopes-all-screens/night_grass-rocks.jpg)

壁の近く（後）。

![壁の近く](2026-12-30_scenery-steep-slopes-all-screens/wall.jpg)

## 残り

- 露岩の帯の分かれ目には、小さい角ばった陰が出る所がある（4 倍で気づく程度）。直していない。
- 本家 125.0.1 では見ていない。
