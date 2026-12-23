# ロードマップ（大まか）

2026-11-24 に立てた。決めたことは [concept.md](concept.md)。この文書は道筋で、作業の単位は issue に起こし、段ごとに[マイルストーン](https://github.com/128-bit-net/pak256/milestones?state=all)にまとめる。版ごとの経緯は[記録](records/2026-12-22_roadmap-history.md)。

## 今の段

段階 3 の途中で、マイルストーン「[α0.18 テストプレイの気づき](https://github.com/128-bit-net/pak256/milestone/21)」。ユーザーのテストプレイ（2026-12-21）の気づきを直す段で、新しい物の追加より、描き直しと方針をそろえることを優先する。公開した版は [Releases](https://github.com/128-bit-net/pak256/releases)。

v0.18.0（α0.18）は、この段の気づきの直し（仮の絵の描き直し、夜の灯り、駅・停留所・港の雪の絵、建物の動き、年代で入れ替わる街の建物）と、会社の本社を出す版（[#1058](https://github.com/128-bit-net/pak256/issues/1058)）。

## 進め方（2026-11-24、ユーザー）

- 完璧を目指さず、まず動く状態にしてアルファ版を出す。その後は週に 1 回くらい、小さく出して活動を見せながら進める。
- まずは 1 人で進める。複数人で進捗を合わせる仕組みは、メンバーが増えたときに考える。
- pak256 は、ゲームとして成り立つよう基本的なアドオンを一通り自分で作る。十分な絵を作り込む知見がまだ無いので、当面は動くことを優先する（2026-11-26、ユーザー）。道路・線路などのインフラも pak256 の物（`infra/`）で、AMI は同梱しない（[#335](https://github.com/128-bit-net/pak256/issues/335)）。AMI は景観に寄せたアドオンで方向が違う。大きさの決まり・道具・作業の知見は AMI と共有する（同日）。AMI 同梱の頃の決定は[記録](records/2026-12-16_roadmap-ami-history.md)。

## 要る物の一覧

担当が決まっている物は、道路・線路などのインフラ（`infra/`）も含めてすべて pak256 が作る。まだ無い物は次のとおり。pak128 と比べた細かい一覧（本社・記念碑・観光地など）と作る順は [unimplemented-parts.md](unimplemented-parts.md)。

| まだ無い物 | 担当・扱い |
|---|---|
| 道路標識 | pak256 |
| 電線・変電所 | 未定（まだ作らず、分担も決めていない） |
| 船の航路の物 | 未定（同上） |
| リニアの物 | 作らない。本体の maglev の枠は広軌に使う（[#366](https://github.com/128-bit-net/pak256/issues/366)） |
| 環境の音 | pak256。本体の既定で鳴る分でよい（[sound.md](sound.md)） |

### 本体が必ず求める物（OTRP の fork のコードで確かめた。2026-11-24）

無いと起動しない、または遊べない物。名前は dat の `name=`。

- 貨物: `Passagiere`・`Post`・`None`（`bauer/goods_manager.cc` の 32 行）。
- 地面: `ClimateTexture`・`LightTexture`・`ShoreTrans`・`SlopeTrans`・`Basement`・`Slopes`・`Fence`・`Marker`・`Borders`・`Water`・`Outside`（`descriptor/ground_desc.cc` の 357 行）。海岸の絵 `Shore` は作らない（本体は無くても動く。理由は [ground.md](ground.md)）。
- GUI: `simskin.cc` の 89〜166 行の、その他（`RibiArrow`・`Construction`・`Sidewalk`・`TunnelTexture` など）・メニュー（`GeneralTools`・`SimpleTools`・`DialogeTools`・`BarTools` など）・記号（`Seasons`・`Passagiere`・`Post`・`Waren` など）・カーソル（`Builder`・`GeneralTools`・`Marked`）。`BigLogo`・`Mouse`・駅の種類の記号などは無くても起動する（同じファイルの「fakultative」）。ただし駅の種類の記号が無いと駅・車庫の窓を開くと落ちるので置いた（[gui.md](gui.md)）。
- 道路が 1 つ以上（`bauer/wegbauer.cc` の 103 行）。`cityrules.tab`（`simcity.cc` の 301 行）。
- 本家 125.0.1 でも同じかは確かめていない。

## 段階

時期は 1 人で進める前提の目安。週に 1 回出すので、段階の中でも出来た物から出す。

### 0. 土台（済み）

リポジトリの形・CI と配布の zip・設定ファイル・貨物の dat。当時の中身は[記録](records/2026-12-22_roadmap-history.md)。

### 1. 起動できる（α0.1、2〜3 週。済み）

本体が必ず求める物をすべて自前の絵でそろえ、地図を作って街が建つところまで。当時の中身は[記録](records/2026-12-16_roadmap-ami-history.md)。

### 2. 遊べる（α0.2、3〜4 週。済み）

旅客と貨物を運んでお金が回るところまで。ここをアルファ版として広く知らせる。順と当時の分担は[記録](records/2026-12-16_roadmap-ami-history.md)。

### 3. 広げる（α0.3〜、毎週）

毎週 1〜2 つずつ足す。順番は遊んだ感触で決める。

版ごとに足した物は[記録](records/2026-12-22_roadmap-history.md)。この後も足す物:

- 産業の連鎖を増やす（pak128 の 7 分類に沿って）。
- 車両の顔ぶれと時代（登場年・引退年）。方針は [vehicle-eras.md](vehicle-eras.md)。
- 街の建物の数。

### 4. ベータ

- pak128 から移る人が困らない範囲（貨物の連鎖・車両の時代の幅・街の育ち方）がそろう。
- 値（費用・速さ・運賃）の釣り合いをそろえる。
- 本家 125.0.1 で動くことを確かめる（concept の F）。

## 毎週の出し方

- タグ（`v0.1.0` など）を打つと、CI が pak を作って Release に上げる。
- Release の説明に、足した物・変えた物と、画面の写真を付ける。
- 2026-11-25 の決定（ユーザー）: 知らせるのは、線路と道路が入ったとき（Discord など）から。それまでは private のリポジトリの Release に出すだけ、としていた。
- 今の状態: 線路と道路は入り、リポジトリは 2026-11-27 に公開した。Release とドキュメントサイトは誰でも見られる。知らせる場所と文面は、下の「決めていないこと」。

## 決めていないこと

- 線路と道路が入ったときの、知らせる場所と文面。
