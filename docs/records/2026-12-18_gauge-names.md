# 広軌・狭軌の表示名を pak の訳で上書きする（2026-12-18）

[#367](https://github.com/128-bit-net/pak256/issues/367)。決まりは [#360](https://github.com/128-bit-net/pak256/issues/360)（判断 90）で、`maglev` を広軌、`narrowgauge` を狭軌として使う。本体の訳は「リニア」「ナローゲージ」と出すので、pak の `text/ja.tab`・`en.tab` で訳の名前ごとに上書きした。前の確かめは [2026-12-04_gauge.md](2026-12-04_gauge.md) の「確かめ 4」。

## 作った物

- `text/ja.tab`・`text/en.tab` に 24 個の訳を足した。本体の `ja.tab` で「リニア」「ナロー」を含む訳は 27 個（[`2026-12-04_gauge-screens/names.py`](2026-12-04_gauge-screens/names.py) が出した一覧と同じ）で、うち 3 個（`MONORAILTOOLS`・`NARROWGAUGETOOLS`・`monorail vehicle`）は pak に既にあった。重複と食い違いは無い（`MONORAILTOOLS`・`monorail vehicle` の訳は「リニア」を含まないモノレール用で、本体の「モノレール/リニアツール」より狭い pak の訳のまま残した）。
- 置き換えは、「ナローゲージ」「ナロー」→「狭軌」、「リニア」→「広軌」。英語は、本体の英語が無い訳の名前は名前そのものが表示に出るので、全部書いた（`Maglev` → `Broad Gauge`、`Narrowgauge` → `Narrow Gauge`、`maglev` を含む文は `broad gauge`、`narrowgauge` を含む文は `narrow gauge`）。世界記録の知らせの英語は、本体の英語（`Levitating on magnets at…`）の形に合わせた。
- 漏れの見つけ方（下の「漏れを見つける」）として `tools/check_gauge_names.py` と `tools/test_check_gauge_names.py` を足した。

## ゲームでの確かめ

OTRP v64（`addon_check` の `sim-WinGDI64-OTRPv64.exe`）、`flat_1024_left_3`、言語 ja、MCP ポート 47840。pak は `build/pak/`（この変更の `text/`）に、確かめ用にマリンエクスプレスの way を足した物。

pak256 は今 maglev の道具を置いていない（`config/menuconf.tab` に広軌のツールバーが無い）ので、広軌のツールバーを見るために、確かめ用の `menuconf.tab`（リニア用のメニューを置いた物。作業用の写しだけで、コミットしない）と、`refs/marine_express_1.1` の `way.*.pak`（maglev の道）を足して起動した。

![ツールバーの窓の題](2026-12-18_gauge-names-screens/toolbar_titles.png)

| 面 | 結果 |
|---|---|
| ツールバーの窓の題 | この変更で効くのは広軌の窓（狭軌の「狭軌ツール」は pak に既にあった）。広軌の窓が「広軌ツール」、狭軌の窓が「狭軌ツール」（上の画面。置き換え前の本体の訳は「リニアツール」「ナローツール」） |
| 訳の関数（Squirrel の `translate`） | 27 個の名前すべてで、置き換えた訳（「広軌」「狭軌」。モノレール用の 3 個は pak の訳）を返した。世界記録の文は `最高速度記録（広軌）\n　時速 %.1f km\n「%s」が達成` と `最高速度記録（狭軌）…`。出力は下の表 |
| ツールチップ | **見ていない**。`gui.click` はクリックの入力しか送らず、道具のボタンの上に止まって吹き出しを出す操作ができなかった（ツールバーのボタンを押した後・メニューの中のボタンを押した後に 3〜4 秒待って、生の `capture_screen` で撮っても吹き出しは出なかった）。吹き出しの文は、本体のコードを読むと `translate` の訳から作られる（`simtool.cc` の撤去の道具は `translate("remove maglev tracks")` などを返し、車庫は `tooltip_with_price_maintenance` が `translate` する。ゲームの吹き出しでは確かめていない）。撤去の道具の吹き出しの元と見ている名前は `remove maglev tracks`・`remove narrowgauge tracks`（`translate` が「広軌の撤去」「狭軌の撤去」を返すことは確かめた） |
| 世界記録の知らせ | **知らせそのものは出せなかった**。`records.cc` は、速度の最高がほぼ同じ升で、月をまたいで再び出たときだけ知らせる。狭軌の気動車を 40 升の線で往復させて、ゲームの中の約 4 年（速さ 32〜64）を回したが、知らせは出なかった（最高速度の升が往復ごとに変わるため、と見ているが確かめていない）。広軌は pak256 に広軌の車庫が無いので、車両を出せない。知らせの文が置き換えた訳で返ることは上の `translate` で確かめた。#360 の「確かめ 4」でも、既定の訳での知らせは出ていた |
| 編成一覧の絞り込み | 開いたが、車種の絞り込みの項目（`clf_chk_maglev`・`clf_chk_narrowgauge`）は出なかった（今の窓は特殊フィルター・旅客/貨物だけ）。この訳は今の窓から引かれない |
| アイコン | 変わらない（AMI のアイコンのまま。#360 と同じ） |

### `translate` の出力（27 個）

| 名前 | 置き換えた訳 |
|---|---|
| `Maglevhalt muss auf\nMaglevschiene liegen!\n` | 広軌の駅は広軌軌道上にのみ\n設置できます。 |
| `Narrowgaugehalt muss auf\nNarrowgauge liegen!\n` | 狭軌の駅は\n狭軌軌道上に\n設置してください！\n |
| `On narrowgauge track only!\n` | 狭軌軌道上にのみ設置可能です! |
| `MAGLEVTOOLS` | 広軌ツール |
| `NARROWGAUGETOOLS` | 狭軌ツール（pak に既にあった） |
| `Build maglev depot` | 広軌車庫の建設 |
| `Build narrowgauge depot` | 狭軌車庫の建設 |
| `clf_chk_maglev`・`clf_chk_narrowgauge` | 広軌・狭軌 |
| `hlf_chk_maglevstop`・`hlf_chk_narrowgaugestop` | 広軌駅・狭軌駅 |
| `Maglev`・`maglev_track` | 広軌・広軌 |
| `Narrowgauge`・`narrowgauge_track` | 狭軌・狭軌 |
| `maglev vehicle`・`narrowgauge vehicle` | 広軌車両・狭軌車両 |
| `Maglevdepot`・`Narrowgaugedepot` | 広軌車庫・狭軌車庫 |
| `Narrowgauge are not available yet!` | 狭軌は\nまだ利用できません。 |
| `remove maglev tracks`・`remove narrowgauge tracks` | 広軌の撤去・狭軌の撤去 |
| `tram %i km/h, monorail %i km/h\nmaglev %i km/h, narrowgauge %i km/h.` | 路面電車 %ikm/h, モノレール %ikm/h\n広軌 %ikm/h, 狭軌 %ikm/h |
| `New world record for maglevs: …`・`…narrowgauges: …` | 最高速度記録（広軌）…・最高速度記録（狭軌）… |
| `MONORAILTOOLS`・`monorail vehicle` | モノレールツール・モノレール車両（pak に既にあった） |

## 品物の名前（`SHIPPING_MAGLEV`・`SHIPPING_NARROWGAUGE`）

OTRP の航送（車両を船・貨車で運ぶ機能）の品物。本体のソースの `bauer/goods_manager.cc` が名前で引く。訳は本体の `documentation/ja.OTRP.tab` にあり、「マグレブ車両を航送」「ナローゲージ車両を航送」。**pak256 はこの品物をまだ定義していない**（`objects/` に `SHIPPING_*` が無い）ので、今はどこにも表示されない。

案とおすすめ（決めるのは進捗管理とユーザー）:

| 案 | 内容 |
|---|---|
| A（おすすめ） | 今は何もしない。航送の品物を足す issue のときに、`SHIPPING_MAGLEV` → 「広軌車両を航送」、`SHIPPING_NARROWGAUGE` → 「狭軌車両を航送」の訳（ja・en）を、品物と一緒に足す。漏れは `check_gauge_names.py --base <ja.OTRP.tab>` が見つける |
| B | 今、訳だけ先に足す。表示されない訳が `text/` に残り、品物の名前の決まり（`SHIPPING_*` の英語名）が定まる前の書き込みになる |

A のおすすめの理由は、表示されない訳を残さないことと、航送の品物を足すときに訳も一緒に決める（航送の訳の言い回しは、そのとき他の `SHIPPING_*` と並べて決める）方が、食い違いが出にくいこと。品物の名前（キー）は変えない（本体が名前で引くため）。

`ja.OTRP.tab` には、ほかにも「マグレブ」「ナローゲージ」を含む `station_coverage[maglev_track]`・`station_coverage[narrowguage_track]` がある（`narrowguage` は本体の綴りのまま）。どちらも今の `build/pak/` では表示されることを確かめていない。航送と同じく、表示される機能を足すときに訳を足す。

## 漏れを見つける

本体の訳の名前が増えたり変わったりすると、上書きが漏れる。次で見つける。

```
python -X utf8 tools/check_gauge_names.py                       # 本体の text/ja.tab を gh で読む（OTRP-KUTAv6）
python -X utf8 tools/check_gauge_names.py --base <本体の ja.tab> --base <documentation/ja.OTRP.tab>
```

- 本体の訳に「リニア」「マグレブ」「ナロー」を含む名前が、pak の `ja.tab` に無い・訳に残っている、`en.tab` に無い、どちらかに同じ名前が 2 回ある、のどれかなら終了コード 1。
- 今の `OTRP-KUTAv6` の `text/ja.tab`（対象 27 個）では、問題 0 件。`ja.OTRP.tab` も渡すと、`SHIPPING_MAGLEV`・`SHIPPING_NARROWGAUGE`・`station_coverage[…]` 2 個が出る（上の理由で今は残す）。
- `tools/test_check_gauge_names.py`（`run_tests.py` に入る）は、検査の本体を作り物の表で確かめ、今の `ja.tab`・`en.tab` が上の 27 個の代表を上書き済みであることを確かめる。本体の `ja.tab` は読まないので、**本体の訳が増えたことは検査では見つからない**。本体を新しい版に上げたとき（`OTRP-KUTAv6` に本家の修正が入ったとき）に、上の道具を流す。道具は `gh` が要るので CI には入れていない。

## 確かめていないこと

- ツールチップの吹き出し、世界記録の知らせそのもの（上の表）。
- `en.tab` のゲーム内の表示（言語 en で起動していない。ja と同じ 24 個の名前を `check_gauge_names.py` が見る）。
- 広軌の車庫・駅・車両の窓（pak256 に広軌の物が無い）。

- 対象は ja・en の 2 言語。de・fr など他の言語は本体の訳のまま（「リニア」相当）が出る。
