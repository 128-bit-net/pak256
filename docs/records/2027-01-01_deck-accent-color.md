# 高架と橋の会社の色を控えめにする（#1748）

2027-01-01。[#1748](https://github.com/128-bit-net/pak256/issues/1748)。塗り方の決まりは [player-color.md](../player-color.md) の「高架と橋」「鋼の鉄橋」。

## 直したこと

- コンクリートの高架とモノレールの橋は、面を灰にして、壁の上の縁の線（段 2、2 画素）だけを会社の色にした。
- 鋼の鉄道の橋は、主桁を段 0〜5 で描いて凹凸を出した。
- 鉄橋は桁と脚を鋼の灰にし、手すりと床の縁だけを会社の色にした。床は、線路の下が枕木、外が木の板。

## 画面（OTRP v64_3_1、前は main の絵）

撮った台本は [scenes.py](2027-01-01_deck-accent-color/scenes.py)。

- [夏の直線・分岐・斜め](2027-01-01_deck-accent-color/game-summer-1.jpg)
- [曲線・坂・橋の端](2027-01-01_deck-accent-color/game-summer-2.jpg)
- [朱・橙・公共](2027-01-01_deck-accent-color/game-colors.jpg)
- [雪と夜](2027-01-01_deck-accent-color/game-snow-night.jpg)
- [1/2 と 2 倍](2027-01-01_deck-accent-color/game-zoom.jpg)
- [アイコンとカーソル](2027-01-01_deck-accent-color/icons-cursors.png)
- 道路の高架とモノレールの高架（左が前、右が後）:
  - [道路の直線と曲がり（等倍）](2027-01-01_deck-accent-color/road-1x-1.jpg)・[T 字と坂（等倍）](2027-01-01_deck-accent-color/road-1x-2.jpg)・[2 倍](2027-01-01_deck-accent-color/road-2x.jpg)
  - [モノレールと、道路の雪と夜](2027-01-01_deck-accent-color/road-mono-snow-night.jpg)。モノレールの線は細く、等倍では薄い。道路の橋は会社の色を持たないので前後で同じ
- 見本と質問: [A・B](2027-01-01_deck-accent-color/mihon-a-b.jpg)・[C・D](2027-01-01_deck-accent-color/mihon-c-d.jpg)（答えは A2・B2・C2・D1 の手直し）

## 確かめ

- main との差で絵が変わったのは、高架 6・鉄道の橋 5・鉄橋 2 の 13 枚のシートと、サイトの鉄橋の画面だけ。架線柱とトンネルは描き直しても同じだった。
- v0.26.0 の絵の pak で高架・橋・鉄橋を置いて保存し、新しい pak で読み直して、道と橋の数が同じことを見た。

## 残った欠点

- 画面で縦に走る斜めのコマは、床の端だけで壁の絵が無いので、線が無い（線路の高架は元の絵に壁が無く、モノレールは桁の横の面が見えない）。
- 鉄橋の坂の手前の角に、明るいコンクリートが数画素残る。
- 雪の鉄橋は、線路の下のすき間が地上の雪の線路より暗い。
