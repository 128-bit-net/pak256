# ロードマップ（大まか）

2026-11-24 に立てた。決めたことは [concept.md](concept.md)。この文書は道筋で、作業の単位は issue に起こす。段階 0 と 1 は、同じ名前のマイルストーン（「段階 0 土台」#1〜#4・#12・#17、「α0.1 起動できる」#5〜#11）に起こした。段階 0・1 は済んだ（v0.1.0 を 2026-11-25 に公開し、2 つのマイルストーンを閉じた）。段階 2 はマイルストーン「α0.2 遊べる」に起こし、v0.2.0 を 2026-11-25 に公開して閉じた。段階 3 はマイルストーン「α0.3 広げる」から起こしている（その後の版はマイルストーンと [Releases](https://github.com/128-bit-net/pak256/releases) を見る）。

## 進め方（2026-11-24、ユーザー）

- 完璧を目指さず、まず動く状態にしてアルファ版を出す。その後は週に 1 回くらい、小さく出して活動を見せながら進める。
- まずは 1 人で進める。複数人で進捗を合わせる仕組みは、メンバーが増えたときに考える。
- pak256 は、ゲームとして成り立つよう基本的なアドオンを一通り自分で作る。十分な絵を作り込む知見がまだ無いので、当面は動くことを優先する。AMI は景観に寄せたアドオンで方向が違い、車両の見た目などを確かめるために間借りしていただけ（[#335](https://github.com/128-bit-net/pak256/issues/335) で同梱をやめた）。pak256 の規格（[standards.md](standards.md)）ができたら、道路・線路なども pak256 専用のアドオンとして作る（2026-11-26、ユーザー。AMI のセッションで）。
- （#335 まで）当面は、今入っている AMI の道路・線路・車庫を使い、AMI に無い物（駅・信号など）は pak256 で簡単な絵で作る（停留所は後で pak256 の物に戻した。#94）。AMI の 256 の見た目の直しは #76・#81 までにする（2026-11-26、ユーザー）。
- AMI はインフラと景観のアドオンで、細かい装飾は基本的なゲームの範囲を超えるので、pak セットの土台にそのまま使うのには向かない。pak256 の開発が熟したら、AMI を 256 にも対応した景観アドオンにすることは考える余地がある。今はそれぞれのマイルストーンを進め、大きさの決まり・道具・作業の知見は AMI と共有しながら進める（2026-11-26、ユーザー。取り決めは親フォルダの手順書 pm.md の「進捗管理が 2 つ並ぶとき」）。
- （2026-11-26 の決定より前の記録）インフラ（線路・道路・橋・トンネル・車庫・架線・駅・停留所・信号・空港と港の道・電線）は AMI に任せる（#46 の駅だけは仮に pak256 で作る。道路の車庫は #64、バス停と荷役所は #72 で AMI の物にした。#94 で pak256 の物に戻した）。AMI の 256 対応は [128na/simutrans-addon-dev#261](https://github.com/128na/simutrans-addon-dev/issues/261)、駅・信号などを AMI の範囲に入れるのは [#264](https://github.com/128na/simutrans-addon-dev/issues/264)。
- AMI の 256 版は pak256 の配布に同梱する（2026-11-24、ユーザー）。道路が 1 つも無いと本体が起動しないので、pak256 だけで遊べるようにする。AMI は CC BY 4.0 なので入れられる。帰属は配布の文書に書く。→ [#335](https://github.com/128-bit-net/pak256/issues/335) で同梱をやめ、`infra/` の自前の物にした（判断 66・67・69）。AMI の v2 を後で入れるときは git の履歴から戻す。
- AMI は 128 用で、256 は本来 AMI の範囲外。256 の見た目の直し（道路の路面の粗さなど。[#81](https://github.com/128-bit-net/pak256/issues/81)）は pak256 で引き受け、128 の絵に影響するものだけ AMI の側で合わせる（2026-11-25、ユーザー）。

## 要る物の一覧

pak128（`refs/pak128`）の中身と、本体が起動に求める物（下の「本体が必ず求める物」）から洗い出した。担当の「AMI」は AMI に任せる物（[#335](https://github.com/128-bit-net/pak256/issues/335) で同梱をやめるまでの分け方）。車両などの「入っている物」は α0.6（2026-12-01）の時点。

| 種類 | 中身 | 担当 | アルファに要るか・入っている物 |
|---|---|---|---|
| 設定 | `simuconf.tab`・`cityrules.tab`・`menuconf.tab`・`speedbonus.tab` | pak256 | 要る |
| 地面 | 気候ごとの地面・光の向き・坂・海岸・水（動く絵）・基礎・柵・印・境界・地図の外 | pak256 | 要る |
| GUI | ツールバーのアイコン（一般・簡単・ダイアログ・バー）・記号（季節・旅客・郵便・貨物など）・カーソル・建設中の絵・ロゴ | pak256 | 要る（記号と同じ大きさで足りる） |
| 貨物 | `Passagiere`・`Post`・`None` と、pak128 に寄せた貨物（concept の E） | pak256 | 要る（産業の分だけ） |
| 道路・線路など | 道路・線路・路面軌道・高架・橋・トンネル・車庫・架線・踏切・道路標識・運河・モノレール | pak256（`infra/`。[#335](https://github.com/128-bit-net/pak256/issues/335) までは AMI） | 要る（道路・線路）。道路 2 種と、線路・路面軌道・運河・モノレール各 1 種、架線・高架・橋・トンネル・車庫・踏切が入っている（判断 69）。道路標識は無い。リニアと狭軌の物は作らない（判断 67） |
| 駅・停留所 | 駅・バス停・トラックの荷役所・港・空港の建物 | 線路の駅は pak256（[#73](https://github.com/128-bit-net/pak256/issues/73)。AMI は駅を作らない、2026-11-26）。バス停と荷役所は、仮に pak256 で作り（[#44](https://github.com/128-bit-net/pak256/issues/44)）、AMI の 256 版に置き換えた（[#72](https://github.com/128-bit-net/pak256/issues/72)）が、2026-11-26 に pak256 の物に戻した（[#94](https://github.com/128-bit-net/pak256/issues/94)） | 要る（バス停・荷役所・駅。どれも pak256 の物） |
| 信号 | 線路の信号 | pak256（[#73](https://github.com/128-bit-net/pak256/issues/73)。2026-11-26 に AMI から変えた） | 要る（1 種） |
| 空港・港の道 | 滑走路・誘導路・船の航路の物 | 滑走路・誘導路は pak256（[#155](https://github.com/128-bit-net/pak256/issues/155)。AMI の 256 版に無い。[airport.md](airport.md)）。航路の物は AMI（#264） | α には要らなかった（滑走路・誘導路は α0.5 で入れた。航路の物は無い） |
| 電線 | 電線・変電所 | AMI（#264） | 要らない |
| 街 | 役場・住宅・商業・工業の建物（`cityrules.tab` の段ごと）・記念物・本社 | pak256 | 要る（役場と、段ごとに数軒） |
| 産業 | 工場・発電所と貨物のつながり | pak256 | 要る（1 本の連鎖）。炭鉱 → 発電所と、植林地 → 製材所 → 家具工場 → 家具店（[#248](https://github.com/128-bit-net/pak256/issues/248)）の仮の物がある |
| 車両 | 列車（旅客・郵便・貨物）・バス・トラック・路面電車・船・飛行機・モノレール | pak256 | 要る（バス・トラックを少し）。バス・郵便と石炭と長物用と混載用のトラック（[#249](https://github.com/128-bit-net/pak256/issues/249)）、気動車と付随車（[#46](https://github.com/128-bit-net/pak256/issues/46)）、ディーゼル機関車・郵便車・貨車 3 種（石炭・長物用・混載用。[#250](https://github.com/128-bit-net/pak256/issues/250)）、路面電車・船 2 種・旅客機・モノレール（α0.5）の仮の物がある |
| 景観 | 木・岩などの物・川 | pak256 | 要る（木を数種。川は [#158](https://github.com/128-bit-net/pak256/issues/158) で仮の 3 段） |
| 街の動き | 歩行者・街の車・煙 | pak256 | 要らない。歩行者（#172）・街の車（#173）・煙（#174）の仮の物を入れた |
| 音 | 車両・環境の音 | pak256 | 最初の版には要らない（本体の既定で鳴る分でよい）。車両と産業の音は α0.6 で入れた（[sound.md](sound.md)）。環境の音は無い |
| 文言 | 物の名前の訳（日本語・英語）・街の名前 | pak256 | 要る（日本語・英語） |
| 道具 | dat を表から作る道具・Blender の描画・CI での pak 作り・配布の zip | pak256 | 要る |

### 本体が必ず求める物（OTRP の fork のコードで確かめた。2026-11-24）

無いと起動しない、または遊べない物。名前は dat の `name=`。

- 貨物: `Passagiere`・`Post`・`None`（`bauer/goods_manager.cc` の 32 行）。
- 地面: `ClimateTexture`・`LightTexture`・`ShoreTrans`・`SlopeTrans`・`Basement`・`Slopes`・`Fence`・`Marker`・`Borders`・`Water`・`Outside`（`descriptor/ground_desc.cc` の 357 行）。海岸の絵 `Shore` は、無くても動くので作っていない（[ground.md](ground.md)）。
- GUI: `simskin.cc` の 89〜166 行の、その他（`RibiArrow`・`Construction`・`Sidewalk`・`TunnelTexture` など）・メニュー（`GeneralTools`・`SimpleTools`・`DialogeTools`・`BarTools` など）・記号（`Seasons`・`Passagiere`・`Post`・`Waren` など）・カーソル（`Builder`・`GeneralTools`・`Marked`）。`BigLogo`・`Mouse`・駅の種類の記号などは無くても起動する（同じファイルの「fakultative」）。ただし駅の種類の記号が無いと駅・車庫の窓を開くと落ちるので置いた（[gui.md](gui.md)）。
- 道路が 1 つ以上（`bauer/wegbauer.cc` の 103 行）。`cityrules.tab`（`simcity.cc` の 301 行）。
- 本家 125.0.1 でも同じかは確かめていない。

## 段階

時期は 1 人で進める前提の目安。週に 1 回出すので、段階の中でも出来た物から出す。

### 0. 土台（1〜2 週。済み）

- リポジトリの形を決める（物の種類ごとのフォルダ、表から dat を作る形、Blender の元データの置き場）。
- CI で makeobj を回して pak を作り、配布の zip を作る。タグを打つと GitHub の Release に上がる形にする。
- 設定ファイル 4 つを pak128 を元に作る（256 に合わせて直す所を洗い出す）。
- 貨物の dat（必須の 3 つ + 最初の産業の分）。

### 1. 起動できる（α0.1、2〜3 週。済み）

本体が必ず求める物をすべて自前の絵でそろえ、地図を作って街が建つところまで。絵は仮でよい。

- 地面一式（温帯だけ。雪・ほかの気候は後で）、水、坂。
- GUI の記号・カーソル・ツールバーのアイコン（`menuconf.tab` で並べる）。アイコンの大きさは `icon_height` 48 に決めた（[gui.md](gui.md)、#6）。
- 道路 1 種（AMI の 256 版。`ami-256-alpha.1` で同梱し、#64 で `ami-256-alpha.2`（線路・車庫などの 7 つの pak）に上げた）。
- 役場と住宅を数軒。木を 2〜3 種。
- 日本語・英語の訳。

### 2. 遊べる（α0.2、3〜4 週。済み）

旅客と貨物を運んでお金が回るところまで。ここをアルファ版として広く知らせる。

**道路から先に回す**（2026-11-25、ユーザーの決定）。AMI の駅・信号（[#264](https://github.com/128na/simutrans-addon-dev/issues/264)）は AMI の第 5 弾の見込みで、待つと進まないため。バスとトラックなら、道路（済み）・仮のバス停と荷役所・車両・産業で、旅客と貨物を運んでお金が回る。順は次のとおり。

1. [#40](https://github.com/128-bit-net/pak256/issues/40) 車両の長さと描画位置の決まり（済み。[vehicles.md](vehicles.md)）
2. [#43](https://github.com/128-bit-net/pak256/issues/43) 産業 1 本の連鎖（炭鉱 → 発電所。済み）
3. [#44](https://github.com/128-bit-net/pak256/issues/44) 仮のバス停と荷役所。AMI の第 5 弾の 256 版が出るまで pak256 で仮に作り、[#72](https://github.com/128-bit-net/pak256/issues/72) で AMI の物に置き換えた（済み）。
4. [#41](https://github.com/128-bit-net/pak256/issues/41) バスと郵便の車両、[#42](https://github.com/128-bit-net/pak256/issues/42) 石炭のトラック
5. [#30](https://github.com/128-bit-net/pak256/issues/30) 街の成長（旅客を運んで街が育つことを確かめる。住宅の段ごとの数軒は #8 で済み。商業・工業の建物は α0.2 では作らない）
6. [#45](https://github.com/128-bit-net/pak256/issues/45) α0.2 を出す。線路側の [#46](https://github.com/128-bit-net/pak256/issues/46) を待たない。

線路・車庫・列車は [#46](https://github.com/128-bit-net/pak256/issues/46) に起こした。AMI の 256 版（[#261](https://github.com/128na/simutrans-addon-dev/issues/261) の C（線路）・D（車庫））が出るのを待つ。α0.2 に間に合えば入れ、間に合わなければ次（α0.3）に回す。駅・信号は AMI の第 5 弾（#264）の見込みだった（2026-11-26 に AMI は作らないことになり、pak256 の物にした。#73）。#46 で、線路・車庫は AMI の `ami-256-alpha.2`、駅は仮に pak256 で作り、信号は入れずに進めた。

- 車両: バス・トラックを先に。旅客と郵便・貨物の列車は、線路が来てから 1〜2 編成。concept の C（長さの換算）と D（描画位置の数値）は #40 で決めた。
- 線路・車庫・架線: AMI（#335 まで）。駅・信号 1 種: pak256（#73。2026-11-26 に AMI から変えた）。

### 3. 広げる（α0.3〜、毎週）

毎週 1〜2 つずつ足す。順番は遊んだ感触で決める。

- v0.3.0 を 2026-11-25 に公開し、マイルストーン「α0.3 広げる」を閉じた。v0.3.0 を触った感想の直しは、マイルストーン「α0.3 の直し」に起こした（2026-11-26 の時点で #71・#72・#73・#76・#77・#78・#80・#81・#83・#84・#85・#94 は済み、v0.3.1 の公開 #99 も済み）。初期マップ（#79）はユーザーの保存データ待ちで、このマイルストーンから外した。v0.3.1 は 2026-11-26 に公開し、マイルストーンを閉じた。次の段はマイルストーン「α0.4 気候と街」に起こした（2026-11-26、ユーザーの決定）: 気候の地面 [#101](https://github.com/128-bit-net/pak256/issues/101)・木の気候と季節 [#102](https://github.com/128-bit-net/pak256/issues/102)・街の商業と工業の建物 [#103](https://github.com/128-bit-net/pak256/issues/103)・縮尺の確定 [#104](https://github.com/128-bit-net/pak256/issues/104)・α0.4 を出す [#105](https://github.com/128-bit-net/pak256/issues/105)。テストプレイの感想の直しは、届いたら同じマイルストーンに足す。
- v0.4.0 を 2026-11-26 に公開した。次の段はマイルストーン「α0.5 運び方を広げる」に起こした（2026-11-26、ユーザーの決定）。入った物は、路面電車 [#153](https://github.com/128-bit-net/pak256/issues/153)・船と港 [#154](https://github.com/128-bit-net/pak256/issues/154)・飛行機と空港 [#155](https://github.com/128-bit-net/pak256/issues/155)・モノレール [#156](https://github.com/128-bit-net/pak256/issues/156)・川 [#158](https://github.com/128-bit-net/pak256/issues/158)・AMI の 256 版を `ami-256-alpha.8` に上げる [#159](https://github.com/128-bit-net/pak256/issues/159)・船と飛行機の大きさの比べ [#164](https://github.com/128-bit-net/pak256/issues/164)・初期マップ `demo.sve` [#79](https://github.com/128-bit-net/pak256/issues/79)。α0.5（v0.5.0）を出すのは [#157](https://github.com/128-bit-net/pak256/issues/157)（[確かめの記録](records/2026-11-27_v050-check.md)）。
- v0.5.0 を 2026-11-27 に公開した。次の段はマイルストーン「α0.6 街のにぎわいと規格」: 歩行者 [#172](https://github.com/128-bit-net/pak256/issues/172)・街の車 [#173](https://github.com/128-bit-net/pak256/issues/173)（台数は [#182](https://github.com/128-bit-net/pak256/issues/182)、初期マップは [#194](https://github.com/128-bit-net/pak256/issues/194)）・煙 [#174](https://github.com/128-bit-net/pak256/issues/174)・音 [#175](https://github.com/128-bit-net/pak256/issues/175)・路面電車の電化 [#189](https://github.com/128-bit-net/pak256/issues/189) と停留所の屋根 [#195](https://github.com/128-bit-net/pak256/issues/195)・AMI の物の訳 [#196](https://github.com/128-bit-net/pak256/issues/196)・AMI の 256 版を `ami-256-alpha.11` に上げる [#219](https://github.com/128-bit-net/pak256/issues/219)・信号を右側通行にそろえる [#221](https://github.com/128-bit-net/pak256/issues/221)（2026-12-01、ユーザーの決定）・川の合流 [#224](https://github.com/128-bit-net/pak256/issues/224) と右側通行の見え方 [#226](https://github.com/128-bit-net/pak256/issues/226)・規格の未確認の前提 [#176](https://github.com/128-bit-net/pak256/issues/176)。公開の README とドキュメントサイト（[#200](https://github.com/128-bit-net/pak256/issues/200)・[#201](https://github.com/128-bit-net/pak256/issues/201)）、アドオン作者向けの仕様（[#177](https://github.com/128-bit-net/pak256/issues/177)・#204〜#209・#211・#212）と直し（#214・#223）、道具（#170・#181・#184・#188）。α0.6（v0.6.0）を出すのは [#178](https://github.com/128-bit-net/pak256/issues/178)（[確かめの記録](records/2026-12-01_v060-check.md)）。
- 次の段はマイルストーン「α0.7 産業と貨物」（2026-12-01、ユーザーの決定）: 木材と家具の産業の連鎖 [#248](https://github.com/128-bit-net/pak256/issues/248)（植林地・製材所・家具工場・家具店。貨物の木材・板・家具）・長物用と混載用のトラック [#249](https://github.com/128-bit-net/pak256/issues/249)・ディーゼル機関車と貨車・郵便車 [#250](https://github.com/128-bit-net/pak256/issues/250)・線路の貨物の駅 [#282](https://github.com/128-bit-net/pak256/issues/282)（郵便は旅客の駅で扱う）・産業の敷地の雪 [#281](https://github.com/128-bit-net/pak256/issues/281)・v0.6.0 の既知の問題の直し（カーソル [#236](https://github.com/128-bit-net/pak256/issues/236)・矢印 [#237](https://github.com/128-bit-net/pak256/issues/237)・丘の角 [#232](https://github.com/128-bit-net/pak256/issues/232)・雪の坂 [#233](https://github.com/128-bit-net/pak256/issues/233)・木の幹 [#234](https://github.com/128-bit-net/pak256/issues/234)）・道具と検査（#240・#242〜#247・#255〜#265・#267・#269・#286・#287）。α0.7（v0.7.0）を出すのは [#251](https://github.com/128-bit-net/pak256/issues/251)（[確かめの記録](records/2026-12-02_v070-check.md)）。
- v0.7.0 の後に起こしたマイルストーン「α0.7.1 直し」（コードの見直しの記録 [#298](https://github.com/128-bit-net/pak256/issues/298) と、道具と文書の直し #299・#300・#304・#305）は、Release を出さずに閉じた。
- 次の段はマイルストーン「α0.8 値の釣り合い」（2026-12-03、ユーザーの決定）: 方針（[#346](https://github.com/128-bit-net/pak256/issues/346)。[balance.md](balance.md)）・車両の値（[#347](https://github.com/128-bit-net/pak256/issues/347)）・貨物の値と `speedbonus.tab`（[#348](https://github.com/128-bit-net/pak256/issues/348)）・産業と駅と信号の値（[#349](https://github.com/128-bit-net/pak256/issues/349)）・収支の確かめ（[#350](https://github.com/128-bit-net/pak256/issues/350)）。α0.8（v0.8.0）を出すのは [#351](https://github.com/128-bit-net/pak256/issues/351)（[確かめの記録](records/2026-12-03_v080-check.md)）。自前のインフラの段は、値の釣り合いの段を先に進めるので α0.9 にした。
- 次の段はマイルストーン「α0.9 自前のインフラ」（2026-12-03、ユーザーの決定。判断 65〜71・81）: AMI の同梱をやめ、道路 2 種・線路・路面軌道・運河・モノレール各 1 種と、高架・橋・トンネル・車庫・架線・踏切を pak256 の自前の物（`infra/`）にする（[#335](https://github.com/128-bit-net/pak256/issues/335)・[#336](https://github.com/128-bit-net/pak256/issues/336)。規格は [standards.md](standards.md)）。α0.9（v0.9.0）を出すのは [#337](https://github.com/128-bit-net/pak256/issues/337)（[確かめの記録](records/2026-12-11_v090-check.md)）。
- v0.9.0 を 2026-12-11 に公開した。次の段はマイルストーン「α0.10 フィードバックの直し」: 高架の線路の駅 [#476](https://github.com/128-bit-net/pak256/issues/476)・スロープの道具のアイコン [#479](https://github.com/128-bit-net/pak256/issues/479)・高架の道の橋脚 [#480](https://github.com/128-bit-net/pak256/issues/480)・駅の両側のホーム [#481](https://github.com/128-bit-net/pak256/issues/481)・路面電車とモノレールの信号 [#482](https://github.com/128-bit-net/pak256/issues/482)。α0.10（v0.10.0）を出すのは [#492](https://github.com/128-bit-net/pak256/issues/492)（[確かめの記録](records/2026-12-12_v0100-check.md)）。
- v0.10.0 を 2026-12-12 に公開した。次の段はマイルストーン「α0.11 直しと大型の設備」: 川の絵と、線路と高架の脚の見た目の直し（[#496](https://github.com/128-bit-net/pak256/issues/496)〜[#499](https://github.com/128-bit-net/pak256/issues/499)・[#506](https://github.com/128-bit-net/pak256/issues/506)）・信号の形と種類 [#500](https://github.com/128-bit-net/pak256/issues/500)・大型機向けの空港 [#501](https://github.com/128-bit-net/pak256/issues/501)（[#523](https://github.com/128-bit-net/pak256/issues/523)〜[#525](https://github.com/128-bit-net/pak256/issues/525)）・大型船向けの港 [#502](https://github.com/128-bit-net/pak256/issues/502)（[#537](https://github.com/128-bit-net/pak256/issues/537)・[#538](https://github.com/128-bit-net/pak256/issues/538)）。公開の版には、次の段の [#527](https://github.com/128-bit-net/pak256/issues/527)・[#553](https://github.com/128-bit-net/pak256/issues/553) も入る。α0.11（v0.11.0）を出すのは [#565](https://github.com/128-bit-net/pak256/issues/565)（[確かめの記録](records/2026-12-15_v0110-check.md)）。
- v0.11.0 を 2026-12-15 に公開した。次の段はマイルストーン「α0.12 仮の絵とアイコンの直し」: 仮の絵（カーソル・記号・地面）の描き直し [#552](https://github.com/128-bit-net/pak256/issues/552) と小さい印 [#568](https://github.com/128-bit-net/pak256/issues/568)・大型旅客機のエンジンの見え方 [#556](https://github.com/128-bit-net/pak256/issues/556)・高架の道路の分岐の口 [#557](https://github.com/128-bit-net/pak256/issues/557)・分岐の切り替わった絵の道床と描く道具の AMI [#558](https://github.com/128-bit-net/pak256/issues/558)・中型船と小型旅客機の基準点 [#559](https://github.com/128-bit-net/pak256/issues/559)・[#560](https://github.com/128-bit-net/pak256/issues/560)・規格の記述 [#561](https://github.com/128-bit-net/pak256/issues/561)・検証の地図の切り替え [#569](https://github.com/128-bit-net/pak256/issues/569)。[#527](https://github.com/128-bit-net/pak256/issues/527)・[#553](https://github.com/128-bit-net/pak256/issues/553) は v0.11.0 に入っている。α0.12（v0.12.0）を出すのは [#579](https://github.com/128-bit-net/pak256/issues/579)（[確かめの記録](records/2026-12-16_v0120-check.md)）。
- v0.12.0 を 2026-12-16 に公開した。次の段はマイルストーン「α0.13 プレーヤーカラーの試作」: 会社の色の試作 [#554](https://github.com/128-bit-net/pak256/issues/554)・誘導線付きのエプロン [#562](https://github.com/128-bit-net/pak256/issues/562)・誘導路の一方通行の標識 [#563](https://github.com/128-bit-net/pak256/issues/563)・3×3 の格納庫 [#564](https://github.com/128-bit-net/pak256/issues/564)。切り替えた分岐の角の直し [#581](https://github.com/128-bit-net/pak256/issues/581) も入る。α0.13（v0.13.0）を出すのは [#591](https://github.com/128-bit-net/pak256/issues/591)（[確かめの記録](records/2026-12-16_v0130-check.md)）。

- 気候（雪・砂漠など）と季節の絵（α0.4 の [#101](https://github.com/128-bit-net/pak256/issues/101)・[#102](https://github.com/128-bit-net/pak256/issues/102)。済み）。
- 産業の連鎖を増やす（pak128 の 7 分類に沿って）。
- 線路・車庫・列車・駅（#46。線路は当時は AMI の 256 版で #335 から自前、駅と列車は仮の絵。済み）と、信号（pak256 の閉塞信号。#73、済み）。道路の停留所は pak256 の物（#94、済み）。
- ツールバーのアイコンを、何の道具か分かる絵にする（[#66](https://github.com/128-bit-net/pak256/issues/66)。済み）。
- 車両の顔ぶれと時代（登場年・引退年）。
- 路面電車・船と港（仮の 2 種と港 3 つは [#154](https://github.com/128-bit-net/pak256/issues/154)）・飛行機と空港（仮の旅客機 1 種と空港の物は [#155](https://github.com/128-bit-net/pak256/issues/155)）・モノレール（α0.5。済み）。
- 歩行者・街の車・煙・音（α0.6。済み。歩行者は [#172](https://github.com/128-bit-net/pak256/issues/172) で仮の 3 種。[pedestrians.md](pedestrians.md)。街の車は [#173](https://github.com/128-bit-net/pak256/issues/173) で仮の 3 種を入れた。煙は [#174](https://github.com/128-bit-net/pak256/issues/174) で仮の物を入れた。[smoke.md](smoke.md)。車両と産業の音は [#175](https://github.com/128-bit-net/pak256/issues/175) で合成の物を入れた。[sound.md](sound.md)）。
- 街の建物の数（商業と工業は α0.4 の [#103](https://github.com/128-bit-net/pak256/issues/103)。数はこの後も足す）。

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
- 仮の建物（街・空港）の描き直し。
