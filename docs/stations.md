# 道路の停留所・線路の駅（pak256 の物）

停留所と駅の、この pak の値と道具。決まりはサイトの [駅・停留所](https://128-bit-net.github.io/pak256/spec/station)（元は [site/spec/station.md](../site/spec/station.md)）。経緯は [記録](records/2026-11-27_spec-stations.md)。絵は、バス停・荷役所・路面電車の停留所・線路・モノレール・狭軌・広軌の駅・港が Blender（会社の色を持つ）で、pak128 の絵は使っていない。

## 道路の停留所（pak256 の物）

pak256 の物（[#94](https://github.com/128-bit-net/pak256/issues/94)。AMI の停留所には頼らない）。置き場は `objects/station/road_stops/`。表（`.yaml`）は `draw_stops.py`（MIT。`python -X utf8 objects/station/road_stops/draw_stops.py`。Pillow が要る）が書き、絵（PNG）は Blender で描く（`blender/render_bus_stop.py`・`render_truck_stop.py`。[#846](https://github.com/128-bit-net/pak256/issues/846)。docs/blender-art.md の「停留所」）。

| `name` | `obj` | `type` | `waytype` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|---|
| `pak256_bus_stop` | `building` | `stop` | `road` | 旅客（`enables_pax`）・郵便（`enables_post`） | バス停 / Bus Stop |
| `pak256_bus_stop_wood` | `building` | `stop` | `road` | 旅客（`enables_pax`）・郵便（`enables_post`） | バス停（木造） / Wooden Bus Stop |
| `pak256_bus_stop_both` | `building` | `stop` | `road` | 旅客（`enables_pax`）・郵便（`enables_post`） | バス停（両側の待合室） / Bus Stop (Shelters on Both Sides) |
| `pak256_bus_stop_both_wood` | `building` | `stop` | `road` | 旅客（`enables_pax`）・郵便（`enables_post`） | バス停（木造・両側の待合室） / Wooden Bus Stop (Shelters on Both Sides) |
| `pak256_truck_stop` | `building` | `stop` | `road` | 貨物（`enables_ware`。旅客・郵便は扱わない） | トラックの荷役所 / Truck Loading Bay |
| `pak256_truck_stop_brick` | `building` | `stop` | `road` | 貨物（`enables_ware`。旅客・郵便は扱わない） | トラックの荷役所（れんが） / Brick Truck Loading Bay |

- 値: `level` はバス停 2、両側の待合室のバス停 4、トラックの荷役所 3（下の「`level` の決め方」）。登場年 1950（1949 年までは下の「1900 年ごろの古い姿」の物）、`allow_underground` 2、`noinfo` 1。建設費・維持費は書いていない。`cursor` は下の「置くときのカーソル」。
- 置き方と高さの決まりは、サイトの [駅・停留所](https://128-bit-net.github.io/pak256/spec/station)の「大きさと基準点」。越えない線は pak256 の街の道路の縁石の外端の 0.159・0.841（[#334](https://github.com/128-bit-net/pak256/issues/334)）。描く帯は `draw_stops.py` の `FAR`・`BUS_FAR`・`NEAR`、線は `LINE_FAR`・`LINE_NEAR`。
- **手前と奥の出し分け**（[#1319](https://github.com/128-bit-net/pak256/issues/1319)）: バス停は `dims=1,1,16`。0〜7 は待合室が奥、8〜15 は手前（壁の無い待合室。`objects/station/blender/parts_near.py`）。本体は向きの 8 を「道と直交する隣の向きのある停留所の向きの 8 の反対」にする（隣がどちら側にあるかは関係ない。荷役所は常に 0〜7 なので、隣のバス停は手前になる。路面電車の停留所の隣では、その停留所の待合室が奥なら手前、手前なら奥）ので、1 つだけ置くと奥、2 本並べた道は、奥の道から建てると外側どうし、手前の道から建てると内側どうしになる。内側どうしでも屋根は隠れない。待合室の反対の側と、荷役所の手前の側には何も置かない（[#1697](https://github.com/128-bit-net/pak256/issues/1697)。低い歩道の帯は、歩道の無い道で草の上に板が浮いて見えた。歩道つきの道路では道路の歩道がそのまま出る）。前の版の保存データのバス停は、向きが 0〜7 のままで同じ見た目で残る。確かめは [記録](records/2026-12-27_stop-near-side.md)。
- **両側の待合室のバス停**（`pak256_bus_stop_both`、[#1319](https://github.com/128-bit-net/pak256/issues/1319)）: 1 車線の道の奥と手前の両方に待合室がある 8 向きの物。`level` 4（pak128 の旅客と郵便の両方を扱う大きいバス停 `big_*_bus_stop`。値段・維持費・容量は今のバス停の 2 倍）。絵は描かず、`draw_stops.py` がバス停のシートの升（向き 0〜7 の後ろと、向き 8〜15 の前）を組んで `bus_stop_both.png` を書く。バス停の絵を描き直したら流し直す。向きが 8 以上なので、隣の停留所には奥の向きとして扱われる（道と直交する隣のバス停は手前に、同じ道に並べたバス停は奥になる）。
- 会社の色（#846）: バス停・トラックの荷役所・路面電車の停留所は、屋根は灰の折板で、縁だけを色1 にする（縁の上面は段 6、左下を向く面は段 5、右下を向く面は段 4。[#1011](https://github.com/128-bit-net/pak256/issues/1011)。色2 は無い。前は屋根の広い面が色1・縁の下の帯が色2 で、ユーザーの決定はバス停の「屋根の全面」、2026-12-22）。標識の印（バス停は赤・路面電車は緑・荷役所は黄。光らない塗り）・ガラス・ベンチ・歩道は会社の色にしない。荷役所はバス停と、高さ 1m の積み降ろし場・壁とシャッターのある小屋・木箱・四角い標識で見分ける。道具の絵はこれだけでは 48px で似るので、荷役所の道具の絵にだけ、荷台に木箱を積んだトラックを横付けして描く（地図に置く絵には出ない。[#1218](https://github.com/128-bit-net/pak256/issues/1218)）。
- 検査 `tools/test_stations.py`: どの向きの絵も画面で線の内側に画素を置かないこと（手前の待合室の絵と、両側の待合室の停留所の前の絵だけは、屋根の縁が掛かるので c の下限を 0.73 にする。測った最小は 0.736）。`test_stop_roof_player_color` が 3 種の屋根の会社の色（8 向きの後ろの絵と道具の絵。前の絵には無い。バス停・路面電車の停留所の向き 8〜15 は逆で、前の絵にある）、`test_bus_stop_back_edge` がバス停の歩道の奥の端（c = 0 まで。[#139](https://github.com/128-bit-net/pak256/issues/139)）を検査する。
- ゲームでの確かめは [道路の停留所](records/2026-11-26_road-stops.md)・[白線に重ならない並び](records/2026-11-26_stop-overlap.md)の記録。

### pak256 の道路との関係

- 停留所の絵はどの道路にも置かれるので、線は幅の広い側（街の道路の縁石の外端）に合わせる（[#334](https://github.com/128-bit-net/pak256/issues/334)）。道路の寸法は [site/spec/road.md](../site/spec/road.md)。寸法を変えたら `LINE_FAR`・`LINE_NEAR` も直す。

### AMI の停留所の扱い・保存データへの影響

AMI を同梱していた頃（#335 まで）の話。AMI の停留所は AMI の側で外した。経緯と、保存データを読んだときの動きは [記録](records/2026-11-27_spec-stations.md)。

## 1900 年ごろの古い姿

1900 年の街の画面で、金属の屋根の上屋とガラスの待合が今風に見えたので、よく見える物に 1949 年までの姿を足した（停留所と岸壁は [#1476](https://github.com/128-bit-net/pak256/issues/1476)、地上の駅と道路の車庫は [#1520](https://github.com/128-bit-net/pak256/issues/1520)、屋根なし・待合室のあるホームは [#1524](https://github.com/128-bit-net/pak256/issues/1524)）。今の物の `name` と値は変えず、登場年だけ 1950 にした。古い姿の値（`level`・扱う貨物・向きの数）は今の物と同じで、建てられるのは 1900〜1949 年（`intro_year` 1900・`retire_year` 1950。月は書かないので、切り替わりは 1950 年 1 月で、どちらも建てられない月は無い）。置いた物は年が過ぎても残る。年代設定が切のときは両方が道具に並ぶ（並びは役・容量・`level`・`name` の順なので、古い姿は今の物の隣に来る。本体の `hausbauer.cc` の `compare_station_desc` の読み）。

| 古い姿（画面の名前） | 対になる今の物 | 姿 |
|---|---|---|
| 岸壁（れんがの上屋） | `pak256_quay` | れんがの切妻の上屋と緑の板の引き戸 |
| バス停（木造） | `pak256_bus_stop` | れんがの腰と板壁の小屋 |
| バス停（木造・両側の待合室） | `pak256_bus_stop_both` | 上の小屋を奥と手前に |
| 路面電車の停留所（木造） | `pak256_tram_stop` | 小さい小屋 2 つと間の標識 |
| 路面電車の停留所（木造・両側の待合室） | `pak256_tram_stop_both` | 上の小屋を奥と手前に |
| トラックの荷役所（れんが） | `pak256_truck_stop` | れんがの積み降ろし場と荷小屋 |
| 駅（木造）・両側にホームのある駅（木造）・行き止まりの駅（木造） | `pak256_train_station`・`_both`・`_terminus`（狭軌・広軌も） | れんがの台に、木の柱とスレートの切妻の上屋、波形の飾り板 |
| 貨物の駅（れんが） | `pak256_freight_station`（狭軌・広軌も） | れんがの台に、緑の板戸の倉庫と木箱と樽 |
| 屋根の無いホームの駅（木造）・両側の物 | `pak256_train_station_open`・`_open_both`（狭軌・広軌も） | れんがの台に、花の植え込みと丸い株・ベンチ・掲示の板・ガス灯。屋根も庇も無い |
| 待合室のあるホームの駅（木造）・両側の物 | `pak256_train_station_wait`・`_wait_both`（狭軌・広軌も） | 木の上屋に短い差し掛けを足し、れんが積みの待合室と煙突 |
| 道路の車庫（れんが） | `pak256_road_depot` | れんがの壁とスレートの切妻 3 連、煙突 |
| 運河の船着き場（れんが） | `pak256_canal_wharf` | 今と同じ板に、れんがの待合の小屋（スレートの切妻）と鉄の灯籠、木箱と樽（[#1725](https://github.com/128-bit-net/pak256/issues/1725)） |

- 会社の色: 岸壁は屋根が色1・軒下の帯が色2（今の岸壁と同じ場所。屋根は暗い段で、塗った屋根に見せる）。停留所と荷役所は灰の暗い屋根で、破風と軒の縁だけが色1。
- 停留所と荷役所の標識は、木の柱の鉄の灯籠。窓は 3 種とも同じで、昼は点いていないガラス、夜は暖色（[player-color.md](player-color.md) の「夜と灯りの色」。[#1727](https://github.com/128-bit-net/pak256/issues/1727)）。種類は光の色でなく、建物の形（待合 1 棟・待合 2 棟・積み降ろし場と荷小屋）で見分ける。
- 選んだ案と見本は、木とれんがの案と鋳鉄の柱の案を比べて決めた（2026-12-29）。
- 駅と車庫の形は 2 案の見本から決めた（2026-12-29）。ホームはれんがの台にスレートの切妻の案と板の片流れの案、車庫は れんがの案と木の下見板の案を比べた。
- 屋根なし・待合室のホームは 2 案ずつの見本と精細化のラウンドで決めた（2026-12-29。[記録](records/2026-12-29_old-open-waiting.md)）。
- 跨線橋の駅、高架の駅、ほかの車庫、駅舎、水の物（岸壁と運河の船着き場は除く）は古い姿を作らず、今の物が 1900 年から並ぶ。モノレールの物は車両と同じ 1930 年から、駅前広場の街灯と港の荷さばき場の灯は 1950 年から（#1646）。

## 線路の駅（pak256 の物）

置き場は `objects/station/rail_stops/`。表（`.yaml`）は `draw_stops.py`（MIT。`python -X utf8 objects/station/rail_stops/draw_stops.py`。Pillow が要る）が書き、絵（PNG）は Blender で描く（`blender/render_rail.py`。[#847](https://github.com/128-bit-net/pak256/issues/847)。[blender-art.md](blender-art.md) の「線路の駅」）。狭軌・広軌・モノレールの駅の道具は、このファイルの表を書く関数を使う。線路の信号は [signals.md](signals.md)。

## 駅の表

| `name` | `obj` | `type` | `waytype` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|---|
| `pak256_train_station` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 駅 / Train Station |
| `pak256_train_station_wood` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 駅（木造） / Wooden Station |
| `pak256_freight_station` | `building` | `stop` | `track` | 貨物（`enables_ware`。旅客・郵便は扱わない） | 貨物の駅 / Freight Station |
| `pak256_freight_station_brick` | `building` | `stop` | `track` | 貨物（`enables_ware`。旅客・郵便は扱わない） | 貨物の駅（れんが） / Brick Freight Station |
| `pak256_train_station_elev` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 高架の駅 / Elevated Train Station |
| `pak256_freight_station_elev` | `building` | `stop` | `track` | 貨物（`enables_ware`。旅客・郵便は扱わない） | 高架の貨物の駅 / Elevated Freight Station |
| `pak256_train_station_terminus` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 行き止まりの駅 / Terminal Station |
| `pak256_train_station_terminus_wood` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 行き止まりの駅（木造） / Wooden Terminal Station |
| `pak256_train_station_both` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 両側にホームのある駅 / Two-Platform Station |
| `pak256_train_station_both_wood` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 両側にホームのある駅（木造） / Wooden Two-Platform Station |
| `pak256_train_station_bridge` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 跨線橋のある駅 / Footbridge Station |
| `pak256_train_station_bridge_side` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 跨線橋のある駅（片側ホーム） / Footbridge Station, one side |
| `pak256_train_station_open` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 屋根の無いホームの駅 / Open Platform Station |
| `pak256_train_station_open_both` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 両側に屋根の無いホームのある駅 / Open Two-Platform Station |
| `pak256_train_station_wait` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 待合室のあるホームの駅 / Waiting Room Station |
| `pak256_train_station_wait_both` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 両側に待合室のあるホームの駅 / Two-Platform Waiting Room Station |
| `pak256_train_station_open_wood` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 屋根の無いホームの駅（木造） / Wooden Open Platform Station |
| `pak256_train_station_open_both_wood` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 両側に屋根の無いホームのある駅（木造） / Wooden Open Two-Platform Station |
| `pak256_train_station_wait_wood` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 待合室のあるホームの駅（木造） / Wooden Waiting Room Station |
| `pak256_train_station_wait_both_wood` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 両側に待合室のあるホームの駅（木造） / Wooden Two-Platform Waiting Room Station |
| `pak256_train_station_halt` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 土盛りの小さいホームの駅 / Small Earth Platform Halt |
| `pak256_train_station_halt_plank` | `building` | `stop` | `track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 板張りの小さいホームの駅 / Small Plank Platform Halt |

- 郵便は旅客の駅が扱う（[#282](https://github.com/128-bit-net/pak256/issues/282)）。道路でバス停が旅客と郵便を、トラックの荷役所が貨物を扱うのと同じ分け方。貨物の駅は旅客の駅と同じ高さ 0.9m のホームに、れんがの壁の倉庫と荷（木箱と覆いのある荷）を置き、屋根つきの待合とベンチの旅客の駅と形で見分ける。屋根はどちらも灰で、縁の帯が会社の色1、駅名の板の面が色2（[player-color.md](player-color.md)）。
- **ホームの向き**（[#481](https://github.com/128-bit-net/pak256/issues/481)、判断 287）: 線路の奥と手前の 16 通り。0〜7 がホームが線路の奥、8〜15 が手前（[#1550](https://github.com/128-bit-net/pak256/issues/1550)。前は逆で、バス停・pak128・AMI と合わなかった）。手前の線路の駅を先に、隣の奥の線路を後に建てると島式、逆の順なら対向式になる。前の版の保存データの片側ホームの駅は、線路の反対の側へ移る（番号が保存データに入るため）。道具の絵（`icon`）は手前のホームのまま（線路が無く、置く側はカーソルが示す。描き直すより大きく読みやすい今の絵を残した）。1 マスは向きを変える道具で変えられる。線路に直交する向きの隣に荷役所や、待合室が奥のバス停・路面電車の停留所（向き 0〜7）があると、その停留所がどちら側にあっても手前のホームになる。手前の待合室のバス停・路面電車の停留所（向き 8〜15）の隣は奥のホームになる（[#1319](https://github.com/128-bit-net/pak256/issues/1319)・[#1320](https://github.com/128-bit-net/pak256/issues/1320)）。
- **高架の駅**（`pak256_train_station_elev`・`pak256_freight_station_elev`、[#476](https://github.com/128-bit-net/pak256/issues/476)、判断 288）: 地上の駅のホームはタイルの端まであり、高架の床（±6.6m）の外で浮くので、高架専用の駅を別の物にした。ホームは欄干の内側（中心から 6.2m）で止め、床の上面に立てる。床の規格は変えない。高架の線路に建て済みの地上用の駅は、`level` が同じなので、置き換えるには Ctrl を押す（本体のコードの読み）。
- 値: `level` 2（容量 64。下の「`level` の決め方」）、登場年 1950（1949 年までは上の「1900 年ごろの古い姿」の物）。1900 年ごろの古い姿の 8 種の値は、登場年 1900・廃止年 1950、`allow_underground` 2、`noinfo` 1。
- ホームの位置と高さの決まりは、サイトの [駅・停留所](https://128-bit-net.github.io/pak256/spec/station)の「大きさと基準点」。
- 確かめは [気動車の停車](records/2026-11-25_rail-train.md)・[信号と周回](records/2026-11-26_rail-signal.md)・[貨物の駅](records/2026-12-02_freight-station.md)・[ホームの向きと高架の駅](records/2026-12-11_platform-sides.md)の記録。

## モノレールの駅

置き場は `objects/station/monorail_stops/`（[#156](https://github.com/128-bit-net/pak256/issues/156)）。表は `draw_stops.py`（MIT。`python -X utf8 objects/station/monorail_stops/draw_stops.py`）が書き、絵は Blender で描く（モデルは `blender/`、寸法は `layout.py`、描くのは `rail_stops/blender/render_rail.py`。[#848](https://github.com/128-bit-net/pak256/issues/848)）。会社の色は線路の駅と同じ（屋根の縁の帯が色1、駅名の板が色2）。

| `name` | `obj` | `type` | `waytype` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|---|
| `pak256_monorail_station` | `building` | `stop` | `monorail_track` | 旅客（`enables_pax`） | モノレールの駅 / Monorail Station |
| `pak256_monorail_station_elev` | `building` | `stop` | `monorail_track` | 旅客（`enables_pax`） | 高架のモノレールの駅 / Elevated Monorail Station |
| `pak256_monorail_freight_station` | `building` | `stop` | `monorail_track` | 貨物（`enables_ware`）。旅客は扱わない。地上だけ | モノレールの貨物の駅 / Monorail Freight Station |

- 旅客の駅の値: `level` 4（下の「`level` の決め方」）、登場年 1930（車両と同じ。#1646）、`allow_underground` 2、`noinfo` 1（貨物の駅は「モノレールの貨物」）。車両は `length=9` なので、1 両なら 1 タイル、2〜3 両なら 2 タイル並べる。

- **高架の駅**（`pak256_monorail_station_elev`、[#424](https://github.com/128-bit-net/pak256/issues/424)）: 本体は駅の絵を高架かどうかで替えられないので、高架専用の駅を別の物にした（判断 173）。ホームの下の短い柱は、高架の上では桁の高さで止まって宙に浮くので、前の絵に、ホームの四隅の脚（1 辺 0.9m）を描き、タイルの両端の門（`infra/monorail/pak256_monorail_track_elev`）の梁の上に立てる（判断 178・181）。脚の下端は桁の下面（地面から 8.40m）、上端は床板の下面 2.0m。値の出どころは[記録](records/2026-12-09_gate-station.md#数値の出どころ)の表。手前の角の脚はセルの下端を越えるので、絵を `ELEV_SHIFT` px 上へずらして描き、dat の画像の指定の `,0,<yoff>` で戻す。手前の向きは後ろの絵が無い。地上の駅は変えない。
- **ホームの向き**（#481、判断 289）: 線路の駅と同じく、地上と高架の両方を 16 通りにした。0〜7 は桁の奥のホームで、全部を後ろの絵に描く（[#1550](https://github.com/128-bit-net/pak256/issues/1550) で 0〜7 と 8〜15 を入れ替えた）。

## 狭軌の駅（#635）

置き場は `objects/station/narrow_stops/`。表は `draw_stops.py`（MIT。`python -X utf8 objects/station/narrow_stops/draw_stops.py`）が書き、絵は線路の駅の Blender のモデルを `rail_stops/blender/render_rail.py` が描く（[#848](https://github.com/128-bit-net/pak256/issues/848)）。旅客の駅（形違いを含めて 8 種）と貨物の駅の 9 種で、地上だけ（高架の駅は作らない。ユーザーの決定、2026-12-17）。

| `name` | `obj` | `type` | `waytype` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|---|
| `pak256_narrow_train_station` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の駅 / Narrow Gauge Station |
| `pak256_narrow_train_station_wood` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の駅（木造） / Narrow Gauge Wooden Station |
| `pak256_narrow_freight_station` | `building` | `stop` | `narrowgauge_track` | 貨物（`enables_ware`）。旅客・郵便は扱わない | 狭軌の貨物の駅 / Narrow Gauge Freight Station |
| `pak256_narrow_freight_station_brick` | `building` | `stop` | `narrowgauge_track` | 貨物（`enables_ware`）。旅客・郵便は扱わない | 狭軌の貨物の駅（れんが） / Narrow Gauge Brick Freight Station |
| `pak256_narrow_train_station_terminus` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の行き止まりの駅 / Narrow Gauge Terminal Station |
| `pak256_narrow_train_station_terminus_wood` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の行き止まりの駅（木造） / Narrow Gauge Wooden Terminal Station |
| `pak256_narrow_train_station_both` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の両側にホームのある駅 / Narrow Gauge Two-Platform Station |
| `pak256_narrow_train_station_both_wood` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の両側にホームのある駅（木造） / Narrow Gauge Wooden Two-Platform Station |
| `pak256_narrow_train_station_bridge` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の跨線橋のある駅 / Narrow Gauge Footbridge Station |
| `pak256_narrow_train_station_bridge_side` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の跨線橋のある駅（片側ホーム） / Narrow Gauge Footbridge Station, one side |
| `pak256_narrow_train_station_open` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の屋根の無いホームの駅 / Narrow Gauge Open Platform Station |
| `pak256_narrow_train_station_open_both` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の両側に屋根の無いホームのある駅 / Narrow Gauge Open Two-Platform Station |
| `pak256_narrow_train_station_wait` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の待合室のあるホームの駅 / Narrow Gauge Waiting Room Station |
| `pak256_narrow_train_station_wait_both` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の両側に待合室のあるホームの駅 / Narrow Gauge Two-Platform Waiting Room Station |
| `pak256_narrow_train_station_open_wood` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の屋根の無いホームの駅（木造） / Narrow Gauge Wooden Open Platform Station |
| `pak256_narrow_train_station_open_both_wood` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の両側に屋根の無いホームのある駅（木造） / Narrow Gauge Wooden Open Two-Platform Station |
| `pak256_narrow_train_station_wait_wood` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の待合室のあるホームの駅（木造） / Narrow Gauge Wooden Waiting Room Station |
| `pak256_narrow_train_station_wait_both_wood` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の両側に待合室のあるホームの駅（木造） / Narrow Gauge Wooden Two-Platform Waiting Room Station |
| `pak256_narrow_train_station_halt` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の土盛りの小さいホームの駅 / Narrow Gauge Small Earth Platform Halt |
| `pak256_narrow_train_station_halt_plank` | `building` | `stop` | `narrowgauge_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 狭軌の板張りの小さいホームの駅 / Narrow Gauge Small Plank Platform Halt |

- 旅客と貨物の駅の絵・向き 16 通り・`level` 2・登場年（今の物は 1950、古い姿は 1900〜1949）は線路の駅と同じ。ホームも標準軌と同じ位置（線路の中心から 2.1m）。標準軌のレールだけの道を重ねたとき、標準軌の車両がホームに触れないため。違うのは `waytype` と名前、道具の絵の地の色（緑）だけ。

## 広軌の駅（#656）

置き場は `objects/station/wide_stops/`。表は `draw_stops.py`（MIT。`python -X utf8 objects/station/wide_stops/draw_stops.py`）が書き、絵は線路の駅の Blender のモデルを `rail_stops/blender/render_rail.py` が描く（[#848](https://github.com/128-bit-net/pak256/issues/848)）。旅客の駅（形違いを含めて 8 種）と貨物の駅の 9 種で、地上だけ。

| `name` | `obj` | `type` | `waytype` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|---|
| `pak256_wide_train_station` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の駅 / Broad Gauge Station |
| `pak256_wide_train_station_wood` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の駅（木造） / Broad Gauge Wooden Station |
| `pak256_wide_freight_station` | `building` | `stop` | `maglev_track` | 貨物（`enables_ware`）。旅客・郵便は扱わない | 広軌の貨物の駅 / Broad Gauge Freight Station |
| `pak256_wide_freight_station_brick` | `building` | `stop` | `maglev_track` | 貨物（`enables_ware`）。旅客・郵便は扱わない | 広軌の貨物の駅（れんが） / Broad Gauge Brick Freight Station |
| `pak256_wide_train_station_terminus` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の行き止まりの駅 / Broad Gauge Terminal Station |
| `pak256_wide_train_station_terminus_wood` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の行き止まりの駅（木造） / Broad Gauge Wooden Terminal Station |
| `pak256_wide_train_station_both` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の両側にホームのある駅 / Broad Gauge Two-Platform Station |
| `pak256_wide_train_station_both_wood` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の両側にホームのある駅（木造） / Broad Gauge Wooden Two-Platform Station |
| `pak256_wide_train_station_bridge` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の跨線橋のある駅 / Broad Gauge Footbridge Station |
| `pak256_wide_train_station_bridge_side` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の跨線橋のある駅（片側ホーム） / Broad Gauge Footbridge Station, one side |
| `pak256_wide_train_station_open` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の屋根の無いホームの駅 / Broad Gauge Open Platform Station |
| `pak256_wide_train_station_open_both` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の両側に屋根の無いホームのある駅 / Broad Gauge Open Two-Platform Station |
| `pak256_wide_train_station_wait` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の待合室のあるホームの駅 / Broad Gauge Waiting Room Station |
| `pak256_wide_train_station_wait_both` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の両側に待合室のあるホームの駅 / Broad Gauge Two-Platform Waiting Room Station |
| `pak256_wide_train_station_open_wood` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の屋根の無いホームの駅（木造） / Broad Gauge Wooden Open Platform Station |
| `pak256_wide_train_station_open_both_wood` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の両側に屋根の無いホームのある駅（木造） / Broad Gauge Wooden Open Two-Platform Station |
| `pak256_wide_train_station_wait_wood` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の待合室のあるホームの駅（木造） / Broad Gauge Wooden Waiting Room Station |
| `pak256_wide_train_station_wait_both_wood` | `building` | `stop` | `maglev_track` | 旅客（`enables_pax`）・郵便（`enables_post`）。貨物は扱わない | 広軌の両側に待合室のあるホームの駅（木造） / Broad Gauge Wooden Two-Platform Waiting Room Station |

- 絵・向き 16 通り・`level` 2・登場年（今の物は 1950、古い姿は 1900〜1949）・ホームの位置（線路の中心から 2.1m）は線路の駅と同じ。違うのは `waytype`（本体の枠の名前 `maglev_track`）と名前、道具の絵の地の色（赤茶）だけ。
- 広軌の外側のレール（中心から 1.25m）とホームの端（2.1m）の間は 0.85m。ホームの位置は標準軌と同じなので、車体の半幅が標準軌の 1.95m（ホームとの間は約 0.15m。ホームの端は線路の中心から 2.1m）を超える広軌の車両はホームに触れる。広軌の車両は、この上限の中の実物の幅 2.78m（描く 3.89m）にした（[vehicles.md](vehicles.md) の「広軌の車両」）。

## 行き止まりの駅・両側のホーム・跨線橋

1 枚の升の両側にホームがある駅（[#1086](https://github.com/128-bit-net/pak256/issues/1086)）。標準軌・狭軌・広軌の 3 種ずつで、地上だけ。モデルは `rail_stops/blender/`（共通の部品は `parts_variants.py`）、寸法は `rail_stops/layout.py`、表は各置き場の `draw_stops.py`、描くのは `render_rail.py`。

- **向き**: 行き止まりの駅は 4 通り（`dims=1,1,4`。0 = 南へつながる・1 = 東・2 = 北・3 = 西）で、行き止まりの升にだけ置ける。両側のホームと跨線橋は 8 通り。今の駅と 1 つの駅になり、ホームの長さにも 1 升に数える（コードの読み）。
- 値: `level` 4（pak128 の `train_station_early`・`train_flat_station_early`。下の「`level` の決め方」）、登場年 1950（跨線橋の駅は 1900（仮）のまま）、`allow_underground` 2、`noinfo` 1。
- **手前の屋根と階段**（[#1160](https://github.com/128-bit-net/pak256/issues/1160)。[記録](records/2026-12-25_station-roofs.md)）: 手前のホームの屋根は、片側の駅・奥のホームと同じ全幅（`layout.py` の `ROOF_C`）。跨線橋の手前にも屋根を付け、階段は両側とも屋根つきで、屋根の幅の内側（`STAIR_C`）と升の中（`STAIR_FOOT_A`）で終わり、下は壁で閉じる。
  - 前は車両を隠さないように、両側・行き止まりの手前の屋根を線路の側で 2.15m 引き、跨線橋の手前は屋根なしにしていた。片側の駅と並べると段になり、手前と奥で屋根がそろわなかったので、そろえた。
  - 電車が隠れる割合（案の見本で、1 升だけの駅の絵で測った値）: 両側の駅は 9.2%（片側の駅と同じ。前は 0%）、跨線橋の駅は 45.6%（前は 31.6%）。
  - **奥のホームの物は奥の絵に入れる。** 手前の絵の物は、手前の隣の升の奥のホームの屋根の上に重ねて描かれる（前は奥の階段が手前の絵にあって、隣の屋根を突き抜けて見えた）。
- **車両の通る所**: 線路の中心から 1.96m の内側・高さ 7.1m まで（`layout.py` の `CAR_HALF`・`CAR_TOP`）には物を置かない。モデルは描くときにこれを見て、入る物があれば止まる。行き止まりは、線路の終わりの側（`TERM_END` より先）を除く。跨線橋の下端は 7.4m。
- **行き止まりで列車が止まる位置**（OTRP v64 で確かめた）: 線路の終わりが西・北の向きは、先頭が車止めの手前（升の端から 3 分の 1 ほど）で止まる。東・南の向きは、先頭が升の端まで進み、車止めを突き抜ける。本体の動きなので直さず、車止めの後ろの改札の小屋を前の絵にして先頭を隠す。車止めの絵はどの向きにもあり、東・南の向きで車両に重なるのは、前の絵に隠れるので直さない。
- 跨線橋の升には信号を置ける。
- 跨線橋の限り: 線路 1 本だけに置いても橋は升の端まで出る（隣の有無で絵を替えられない）。高架の床の下端（9.18m）より橋が高いので、上に高架を通すと橋に当たる。
- **片側ホームの跨線橋の駅**（`train_station_bridge_side`。[#1505](https://github.com/128-bit-net/pak256/issues/1505)）: 片側の駅と同じ 16 通り（`dims=1,1,16`。0〜7 はホームが線路の奥）で、ホームと階段は片側だけ、橋はホームの無い側の升の端まで伸びる。値は `level` 2（片側の駅と同じ）。モデルは `train_station_bridge_side.py`（橋・柱・階段は両側の跨線橋の駅の関数を使う）。
  - 向かい合わせのホーム・島式・3 線以上で、隣の線路の跨線橋の升とつないで使う。1 線だけに置くと橋の端が行き止まりに見える。
  - ホームの無い側は、地面（0m）から立つ柱の列 1 つ（`BRIDGE_END_COLUMN_C`。c = 10.0m）で支える。向かい合わせでも隣の升の列と 6.4m 離れる。柱は太く、足元をコンクリートの地中梁でつなぎ、橋の向きに方杖を付ける。橋の端には会社の色1の破風板を付ける。
  - 2 列の柱（線路の脇と升の端）は向かい合わせで線路の間に 8 本が並び、階段塔にする案は複線の間に用の無い出入口と扉が残るので、どちらも採らなかった（見本を並べて比べた）。
  - 橋は前の絵（車両の上）、奥のホームと階段は後ろの絵。向き 0〜7 にも前の絵がある。
- ゲームでの確かめは [記録](records/2026-12-24_station-variants.md)（片側ホームの跨線橋の駅は [記録](records/2026-12-29_footbridge-side.md)）。
- **アイコンとカーソル**: 停留所の表に `icon` も `cursor` も無いと、ゲームで建てたときに本体が落ちた（仮の表で 2 回。`icon` だけあれば落ちない）。

## 屋根の無いホーム・待合室のあるホーム

今の駅と並べて使う、形の違う駅（[#1303](https://github.com/128-bit-net/pak256/issues/1303)）。標準軌・狭軌・広軌の片側と両側の 2 種ずつで、地上だけ（狭軌・広軌は [#1381](https://github.com/128-bit-net/pak256/issues/1381)。同じモデルで、道具の絵の地の色だけが違う）。モデルは `rail_stops/blender/parts_platform.py`、選んだ案と見本は[記録](records/2026-12-26_platform-tiles-ideas.md)。

- **そろえる物**: ホームの床の外形と、屋根・庇の高さと幅は今の駅と同じで、混ぜて並べても段にならない。今の駅の絵は変えない。
- **屋根の無いホーム**: ベンチ・植え込み・街灯・案内図を置く。隣に続く側にだけ短い庇を付けるので、1 升だけ置くと庇も屋根も無い。
- **待合室のあるホーム**: ガラスの中屋根の下に、窓のある待合室を置く。夜は窓と、窓の下の床が光る。
- 値・向きは、片側は今の駅（`level` 2・16 通り）、両側は両側にホームのある駅（`level` 4・8 通り）と同じ。登場年は 1950（1949 年までは上の「1900 年ごろの古い姿」の物。[#1524](https://github.com/128-bit-net/pak256/issues/1524)）。古い姿の屋根の無いホームには、端の庇が無い（隣の上屋は自分の妻で閉じる）。

## 小さい無人駅のホーム

山里の無人駅向けの、低くて狭いホーム（[#1698](https://github.com/128-bit-net/pak256/issues/1698)）。土盛りに野石の縁（`train_station_halt`、高さ 0.6m）と、杭の上の板張り（`train_station_halt_plank`、高さ 0.72m）の 2 種で、標準軌と狭軌の片側だけ。広軌は太い線路に小さい無人駅が合わないので作らない。両側の物も、無人駅には要らないので作らない。モデルは `rail_stops/blender/parts_platform_halt.py`（[記録](records/2027-01-01_halt-platforms.md)）。

- 線路の側の端は今の駅と同じ（線路の中心から 2.1m）で、線路と反対の側を詰めて奥行きを今の半分ほどにする。今のホーム（0.9m）と続けて置くと段が出る。
- 置く物は灯 1 本と小さい駅名の板だけで、隣に続く升が無い側の端の升に分けて置く（1 升だけなら両方）。列の端は斜路で地面に下りる。
- 会社の色は駅名の板の縁の色1 だけ。板を色2 にすると、初めの会社では避けたい黄色い看板に見える。
- 値: `level` 1（容量 32。無人駅の待合と同じ）。今の屋根の無いホーム（`level` 2）より小さく安い。登場年 1900、廃止年なし。向きは片側の駅と同じ 16 通り。

## 駅舎（付属の建物）

線路の駅の隣に建てる付属の建物（[#1086](https://github.com/128-bit-net/pak256/issues/1086)）。置き場は `objects/station/station_houses/`。寸法と升の並びは `house_layout.py`、表は `draw_houses.py`、絵は `blender/render_houses.py`。軌間に依らない。

| `name` | 大きさ | `level` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|
| `pak256_station_house_small` | 1×1 | 2 | 旅客・郵便 | 小さい駅舎 / Small Station Building |
| `pak256_station_house_large` | 1×2（線路に沿って 2 升） | 8 | 旅客・郵便 | 大きい駅舎 / Large Station Building |
| `pak256_station_shelter` | 1×1 | 1 | 旅客・郵便 | 無人駅の待合 / Waiting Shelter |

- 待合（[#1489](https://github.com/128-bit-net/pak256/issues/1489)）は、畑や農家の並ぶ山里の無人駅向け。壁 3 面の切妻の板張りの小屋で、ホームと同じ 0.9m の野石の台に建ち、裏へ下りる踏み跡が升の端まで伸びる。駅舎 2 種は駅前を舗装した町の駅、待合は舗装の無い小さい駅。モデルは `blender/station_shelter.py`。地面の影は `render_houses.py` が絵の後ろに重ねる。舗装の無い拡張の建物は、`house_layout.py` の `shadow` で地面の影を描く。拡張の建物は、`waytype` が同じ道具の並びにだけ出る（本体の `hausbauer.cc` の `fill_menu`。待合は鉄道の並び）が、狭軌と広軌の駅の隣にも建つ。坂の升に置くと本体が土台の壁を描く。停留所は斜めの線路の升に置けないので、斜めの線路の所では直線の停留所の隣に置く。ホームのある側の隣に置くと、上屋の無いホームの案内板が後ろに隠れる（サイトの案内は「隣の升に置く」）。経緯は [記録](records/2026-12-29_station-shelter.md)。
- `type: extension`・`waytype: track`・`needs_ground: 1`。登場年 1900（仮）。
- `level` は升ごとの値で、pak128 の駅舎に合わせた（小は `Almuthof_StationBlg` の 2、大は 2 升の `VictorianStation` の 8）。待合は小さい駅舎の半分の 1。
- 向きは 4 通りで、0 = 線路の駅が北・1 = 西・2 = 南・3 = 東。向きを選ばずに置くと、本体が隣の駅の側で選ぶ（本体の `simtool.cc` の読み）。
- 夜の灯りは、前の絵に半透明の光る色で重ねる（街の建物と同じ `tools/lights.py`）。
- 付属の建物は、停留所の隣の升と、すでに付いた付属の建物の隣に置け、触れた停留所に付く（線路の駅とバス停の両方が周りにあると、どちらに付くかは升の位置で変わる。今回の場面では通り側の 6 升がバス停に付いた）。駅の範囲と容量が増え、維持費がかかる。`level` 1 の 1×1 では容量が 1 升につき +32 だった（2026-12-26 に仮の部品で確かめた。[記録](records/2026-12-26_station-front-survey.md)）。

## 高架の駅の階段

高架の駅の隣の地面に建てる付属の建物（[#1693](https://github.com/128-bit-net/pak256/issues/1693)）。置き場は `objects/station/station_stairs/`。寸法は `stairs_layout.py`、表は `draw_stairs.py`、絵は `blender/render_stairs.py`。

| `name` | `waytype` | 大きさ | `level` | 扱う貨物 | 登場〜引退 | 画面の名前（ja / en） |
|---|---|---|---|---|---|---|
| `pak256_monorail_station_stairs_beam` | `monorail_track` | 1×1 | 1 | 旅客 | 1930〜 | 高架のモノレールの駅の階段（線路の側） / Elevated Monorail Station Stairs (Track Side) |
| `pak256_monorail_station_stairs_deck` | `monorail_track` | 1×1 | 1 | 旅客 | 1930〜 | 高架のモノレールの駅の階段（ホームの側） / Elevated Monorail Station Stairs (Platform Side) |
| `pak256_station_stairs` | `track` | 1×1 | 1 | 旅客・郵便 | 1950〜 | 高架の駅の階段 / Elevated Station Stairs |
| `pak256_station_stairs_old` | `track` | 1×1 | 1 | 旅客・郵便 | 1900〜1949 | 高架の駅の階段（鉄骨） / Elevated Station Stairs (Iron) |
| `pak256_station_stairs_elevator` | `track` | 1×1 | 2 | 旅客・郵便 | 1990〜 | 高架の駅のエレベーター / Elevated Station Elevator |

- 隣の升の地面に建て、渡りの通路を駅の升の側へ伸ばす。標準軌の通路の床は地面から 11.68m（高架 10.78m + ホーム 0.9m）で、欄干の外側（駅の中心から 6.6m）まで。256px のセルに収まる。狭軌と広軌には高架の駅が無い。
- モノレールの駅はホームが片側だけなので、置く側ごとに 2 つの物にする。1 枚の絵では両方に合わず（桁の下の縁とホームの床の下の縁が画面でずれる）、向きを 8 つにする手も使えない（本体の `hausbauer.cc` の `build_station_extension_depot` が、向きが 4 つより多い建物を組み直し、北と南・西と東が同じ絵になる。コードの読み）。
  - 線路の側（`beam`）: 通路の床は 5.20m で、桁の下（下面 8.40m）をくぐる。駅が奥の向きは桁の後ろで通路の絵を切り、駅が手前の向きはホームの床の下で壁を付けて終わる。
  - ホームの側（`deck`）: 通路の床は 13.18m（高架 10.78m + ホーム 2.4m）で、ホームの外の縁まで。
  - 逆の側に置くと、`beam` は閉じた通路の端が桁の下に浮き、`deck` は通路が桁の手前で切れる。
- 向きは 4 通り（0 = 駅が北・1 = 西・2 = 南・3 = 東）。向きを選ばずに置くと、本体が隣の駅の側で選ぶ（停留所が複数の側にあるときは、線路のある停留所の升が多い側（斜めの升も数える）、同じなら北・南・西・東の順で先の側。本体の `simtool.cc` の `tool_station_building_aux` の読み。Ctrl で向きを選ぶ窓が出る）。
- 標準軌の物は、ホームのある側の隣に置く。反対の側では、通路が欄干の所で終わり、線路は渡らない。奥の側に置くと、大部分が駅の後ろに隠れる。
- エレベーターの姿（1990 年から）は、階段の脇にガラスの塔を立て、通路の両側をガラスにした姿で、`level` は 2。階段の姿はそのまま建てられる。エレベーターは標準軌だけで、モノレールの版は作らない（道具の並びが増えすぎるため）。
- 標準軌とホームの側の物は、停まった列車（車両の幅 ±1.96m）の下へ通路が入らないので、重なりの順は変わらない。線路の側の物は、通路が桁の下をくぐる。
- 道具の並びは、`level` などが同じなら内部名の順になる。線路の側（`beam`）が先に並ぶのは、この名前の順による。

## 夜の床の光

線路の駅・狭軌と広軌の駅・バス停・路面電車の停留所・岸壁（部品入りも）・大型船の突堤は、灯の下の床が夜に淡く光る（[#1288](https://github.com/128-bit-net/pak256/issues/1288)）。濃さと置き方の決まりは [player-color.md](player-color.md) の「夜と灯りの色」。線路の高架の駅は灯具が無く、大型船の船着き場・桟橋・運河の船着き場・荷役所は床を照らす灯が無いので光らない。モノレールの駅は、旅客は奥の向きのホーム、貨物は一部の向きだけが光る。旅客の手前の向きは床の絵が車両より手前の絵にあるので光を置かない（灯が屋根の陰で効き目が小さい）。バス停と路面電車の停留所は、手前の待合室の向き（8〜15）と両側の待合室の物も同じように光る（路面電車の停留所は [#1359](https://github.com/128-bit-net/pak256/issues/1359)）。手前の待合室の床も車両より手前の絵にあるが、こちらは光の掛かる床の画素を見た目を変えずに後ろの絵へ移してから光を重ねる（床の高さの面だけを照らす）。

## 駅前広場の部品

線路の駅の前に敷く 1 升の付属の建物（[#1302](https://github.com/128-bit-net/pak256/issues/1302)）。置き場は `objects/station/station_plaza/`。寸法と目地の値は `plaza_layout.py`、表は `draw_plaza.py`、絵は `blender/render_plaza.py`。作りは駅舎と同じで、軌間に依らない。

| `name` | 大きさ | `level` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|
| `pak256_station_plaza` | 1×1 | 1 | 旅客・郵便 | 駅前広場（舗装） / Station Plaza Paving |
| `pak256_station_plaza_pattern` | 1×1 | 1 | 旅客・郵便 | 駅前広場（模様） / Patterned Station Plaza Paving |
| `pak256_station_plaza_flowerbed` | 1×1 | 1 | 旅客・郵便 | 駅前広場の花壇 / Station Plaza Flower Bed |
| `pak256_station_plaza_planter` | 1×1 | 1 | 旅客・郵便 | 駅前広場の植え込み / Station Plaza Planter |
| `pak256_station_plaza_benches` | 1×1 | 1 | 旅客・郵便 | 駅前広場のベンチ / Station Plaza Benches |
| `pak256_station_plaza_lamp` | 1×1 | 1 | 旅客・郵便 | 駅前広場の街灯 / Station Plaza Lamp |

- pak128 に level 1 の旅客の付属の建物は無いので、舗装だけの升として、貨物の台の `plain_tile_high`（level 1）に合わせた。建設費・維持費・容量は `level` から本体が出す（容量は 1 升につき +32）。
- 置けるのは、停留所か、すでに付いた付属の建物の隣だけ。触れた停留所（線路の駅かバス停）に付き、駅の範囲と容量が増え、維持費がかかる。
- 向きは 4 通り（0 = 駅が北・1 = 西・2 = 南・3 = 東）。向きを選ばずに置くと、本体が隣の停留所・付属の建物のある側で決める。Ctrl を押して道具を選ぶと、向きを選ぶ窓が出る（本体の `simtool.cc` の `tool_build_station_t::init`。コードの読み）。
- 舗装は道路の歩道の色に合わせ、模様は升の 4 辺で閉じる（1 升でも何升並べても外周が同じ形）。雪の絵は通る所を除雪した形。
- 街灯の足元の光は駅舎の街灯と同じ作り（#1126）。
- 花壇・植え込み・ベンチの列には、高さ 1m ほどの足元灯を 1 升に 2 本置く（[#1421](https://github.com/128-bit-net/pak256/issues/1421)。夜に灯の無い升が真っ暗になるため。2026-12-28）。頭は街灯と同じ灯り（`lamp_head`）で、足元に同じ淡い光を置く。光は低い面（1.2m まで）だけに当たり、低い木の上の方は暗いまま。位置は `plaza_layout.py` の `BOLLARDS`（部品ごとにずらし、並べても等間隔の列に見えないようにする）。道具の絵には描かない。
- 中身と高さ（地面からの最高点。どれも高架の床の下面 9.18m より低い）: 舗装は 1.65m 角の平板、模様は幅 1.65m の濃い帯を 6.6m おきに格子で通す。花壇は 16×6.2m の花壇とベンチ 3 脚（1.88m）、植え込みは石縁の植え込み 2 つに低い木 1 本ずつとベンチ 2 脚（木は小さい駅舎の木と同じ大きさまで。5.33m）、ベンチの列は背もたれつき 3m のベンチ 3 脚 × 2 列とくず入れ 2 つ（1.08m。雪は 1.17m）、街灯は 13.2m おきに 2 本（3.79m）。
- 花壇・植え込み・ベンチの列・街灯は、向き 0・2 と 1・3 で見分けられる（置いた向きで長い辺の向きが変わる）。

## モノレールの貨物

モノレールは、動力車 + コンテナの貨車で家具（`Moebel`）を運べる（[#1080](https://github.com/128-bit-net/pak256/issues/1080)。車両の値は [vehicles.md](vehicles.md) の「モノレールの車両」、絵は [記録](records/2026-12-24_monorail-freight-art.md)）。石炭・鉄鉱石はホッパー車、原油・ガソリンはタンク車で運べる（[#1174](https://github.com/128-bit-net/pak256/issues/1174)）。

- 駅は `pak256_monorail_freight_station`。値: `level` 2（線路の貨物の駅と同じ。pak128 にモノレールの貨物の駅は無い）、登場年 1930（車両と同じ。#1646）、`allow_underground` 2、`noinfo` 1。
- 向きは 16 通りで、絵は `monorail_freight_station.png` の 8 列（`layout.py` の `FREIGHT_COLUMNS`。置き場の手前・奥、桁の向き、クレーンの有無）。表を書くのは `draw_stops.py` の `freight_column`。クレーンのある升は単独と南・東の端、北・西の端と長い駅の中間はクレーンの無い升（クレーンが並びすぎないようにする）。
- **地上だけ**。本体は駅の絵を高架かどうかで替えられず、高架の桁には高架専用の駅が要るため、高架の貨物の駅は作っていない。地上の貨物の駅は高架の軌道にも置けて、置き場が桁の高さで宙に浮いて見える（ゲームで確かめた。2026-12-25）。地上で使う。
- 描くのは `blender/render_monorail_freight.py`、寸法を見るのは `blender/check_monorail_freight.py` と `tools/test_monorail_freight.py`。

## `level` の決め方

建設費・維持費・容量は、dat に書かず `level` から本体が出す。`level` は、同じ `waytype` と役の pak128 の物に合わせる（[balance.md](balance.md) の 1.3。[#349](https://github.com/128-bit-net/pak256/issues/349)）。路面電車の停留所は pak128 に無いのでバス停と同じ、岸壁は桟橋と同じにした。比べた物の名前と、直す前と後の建設費・維持費・容量は [値を合わせた記録](records/2026-12-03_industry-station-values.md)。

## 下の地面

サイトの [駅・停留所](https://128-bit-net.github.io/pak256/spec/station)の「地面と季節」。道から離して置く拡張の建物を作るときは `needs_ground` が要る（[buildings.md](buildings.md) の「下の地面」。#126）。

## 向きの絵

向き（バス停と路面電車の停留所は 16 通り、荷役所と両側の待合室の停留所は 8 通り、線路・モノレールの駅は 16 通り。モノレールの貨物の駅は 16 通りで絵は 8 列）と、後ろと前の 2 層の決まりは、サイトの [駅・停留所](https://128-bit-net.github.io/pak256/spec/station)の「絵」。この pak の道具の並び:

- シートは 4・8・16 列（向き。バス停と路面電車の停留所は 16）× 5 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵、3 行 = 雪の後ろ、4 行 = 雪の前。#1026）。港も雪の行は道具の絵の行の下に、夏と同じ並びで置く。セルの名前は `<名前>.<行>.<列>`。
- 道具の絵（`icon`）は 2 行 0 列のセルの左上の角に置いた 192px の角丸の四角（`tools/tool_art.py` の `tool_icon`。地の形と切り出しは [gui.md](gui.md) の「物のアイコン（道具の絵）」）。道路の停留所は後ろ（奥の側）の絵だけ（待合室は 1 升に建つ数を写す。路面電車の停留所は 2 つと間の標識〔[#1637](https://github.com/128-bit-net/pak256/issues/1637)〕、バス停は 1 つ。荷役所は横付けのトラックを足す。両側の待合室の停留所は、奥の後ろに手前の前を寄せて重ねた絵）、線路の駅は向き 0 の後ろと前を重ねた絵（旅客の駅は単独で置いた形の向き 6）から作る（理由は [記録](records/2026-11-27_spec-stations.md)）。192px にした理由は [記録](records/2026-11-25_rail-leftovers.md)（[#71](https://github.com/128-bit-net/pak256/issues/71)）。
- **置くときのカーソル**（[#1162](https://github.com/128-bit-net/pak256/issues/1162)）: 駅・停留所・港・駅舎・空港の建物の全部に、`cursor` を書く。`tools/station_cursors.py` が、夏の絵（`backimage`・`frontimage`）の向き 1 つを重ねて `<物>_cursor.png` を作る。向きは、まわりに何も無い所に建てた形（向きが 8 通り以上の停留所・駅は 6、向きが 16 通りの港は 15、ほかは 0）。2 升以上の物（大きい駅舎・ターミナル・大型の格納庫・滑走路の過走帯・進入灯・大型の桟橋）は、全部の升を置いた並びで奥から重ね、敷地を囲む四角の幅と底が 1 升の菱形を囲む四角（256×128px）に合う大きさ（倍率は 2÷（幅の升数＋奥行きの升数）。2×1 は 2/3、3×4 は 2/7）に面積の平均で縮める。表の `dims` が 2 升以上なら自動でこの形になる（敷地の大きさも `dims` から取る）（[#1503](https://github.com/128-bit-net/pak256/issues/1503)）。建物は菱形の上へ伸び、正方形でない敷地は角が菱形の外へ少し出る。進入灯は細い物だけでできていて、面積の平均では灯が 2px ほどの半透明の点になって地面に紛れるので、縮めた後に灯を 3px 四方の不透明な点に打ち直し、透明度が 64 以上の画素を不透明にする（`THIN`）。色は透明度を掛けて平均し、会社の色・光る色は、覆う面積の半分を超えるときだけそのまま残す（会社の色は 8 段を合わせて数える）。大型の格納庫は口の升に絵が無い（車庫を置く升）ので、そこは空く。表には `cursor: <物>_cursor.0.0,0,-16` と書き、高架の絵は元の位置指定に -16 を足す（モノレールの高架は `,0,-4`）。シートを描き直したら `python -X utf8 tools/station_cursors.py` を流す（流し忘れと付け忘れは `tools/test_station_cursors.py` が落ちる）。
- **配置が 17 以上の停留所**（`dims` の 3 つ目が 48・80・112。斜め・坂に建つ OTRP の形）は、雪の行が無いと本家 125.0.1 が起動の途中で落ちる。雪の絵の無い物は配置 16 に空の雪の行を足し、夏に絵のある配置にも同じセルの雪の行を書く（16 だけだと降雪地で絵が消える）（AMI の [way-addon.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/way-addon.md) の「斜め・坂に建つ停留所」と [rotary-stop.md](https://github.com/128na/simutrans-addon-dev/blob/main/addons/ami/docs/objects/rotary-stop.md)）。pak256 の停留所と付属の建物は多くて 16 配置（2026-12-26 に表で数えた）。

## 新しい駅の絵を足すときに直すテストの一覧

`tools/test_stations.py`（床の光を持つ物・手前の絵が空の向き）、`tools/test_stations_lights_ports.py`（`level` の表・雪の差の下限・夜の灯りのある升）、`test_greys.py` の段をそろえる絵、`test_special_colors.py` の許可の色、`test_dat_cells.py` の空のセルの控え。

## 港（pak256 の物）

[#154](https://github.com/128-bit-net/pak256/issues/154)。絵は Blender で描いた（[#849](https://github.com/128-bit-net/pak256/issues/849)）。pak128 の絵は使っていない。同梱していた AMI の 256 版には港が無かったので pak256 の物にした。置き場は `objects/station/ports/`。`draw_ports.py`（MIT）が表（`.yaml`）を書き、PNG は `blender/render_ports.py` が Blender で描く（[blender-art.md](blender-art.md) の「港」）。向きと升の辺の決まりは `layout.py`。検査は `tools/test_stations_lights_ports.py` の `PortTest`。

| `name` | `type` | 建てる所 | 画面の名前（ja / en） |
|---|---|---|---|
| `pak256_pier` | `habour`（桟橋） | 水に面した 1 段の坂 | 桟橋 / Pier |
| `pak256_quay` | `dock`（岸壁） | 水に面した平らな土地（水面と同じ高さ） | 岸壁 / Quay |
| `pak256_quay_brick` | 同上 | 同上 | 岸壁（れんがの上屋） / Quay (Brick Shed) |
| `pak256_quay_busy` | 同上 | 同上 | 岸壁（荷役中） / Quay (Loading) |
| `pak256_quay_plain` | 同上 | 同上 | 岸壁（舗装） / Quay (Paved) |
| `pak256_quay_moor` | 同上 | 同上 | 岸壁（係船具） / Quay (Mooring Gear) |
| `pak256_quay_crane` | 同上 | 同上 | 岸壁（荷役クレーン） / Quay (Harbour Crane) |
| `pak256_canal_wharf` | `stop`・`waytype: water` | 運河（`pak256_canal`）の道の上 | 運河の船着き場 / Canal Wharf |
| `pak256_canal_wharf_brick` | 同上 | 同上 | 運河の船着き場（れんが） / Brick Canal Wharf |
| `pak256_large_berth` | `habour`（大型船の船着き場。1 升） | 水に面した 1 段の坂 | 大型船の船着き場 / Large Ship Berth |
| `pak256_large_berth_busy` | 同上 | 同上 | 大型船の船着き場（荷役中） / Large Ship Berth (Loading) |
| `pak256_large_jetty` | `habour`（大型船の突堤。1×5） | 水に面した 1 段の坂と、その先の水 4 升 | 大型船の突堤 / Large Ship Jetty |

- **部品入りの種類**（[#1258](https://github.com/128-bit-net/pak256/issues/1258)）: `_busy` の 2 つは、今の岸壁・船着き場にフォークリフトや荷を足した物。値は今の物と同じで、登場年は 1950（大型船の船着き場は元が 1900。大型の駐機場の部品入りは元と同じ 1960）。メニューでは今の物のすぐ後ろに並ぶ。並べるときは 4 つに 1 つほど混ぜると列に見えない。荷役所は作らなかった。足した荷が元の木箱と同じに見え、1/2 では今の物と区別できないため。
- **上屋の無い岸壁**（[#1289](https://github.com/128-bit-net/pak256/issues/1289)）: `pak256_quay_plain`（舗装と係船柱だけ。灯は無い）と `pak256_quay_moor`（それに係船の綱 2・車止め 2・柱の灯）。同じ上屋が並ぶ長い岸の繰り返しを減らすために混ぜる。値・受け入れる荷は岸壁と同じで、登場年は 1900（役が同じ `dock` の港で、本体は `level` から容量・費用を出すので、見た目が違っても差を付けない。pak128 の同じ役の港も同じ考え方で決めた）。会社の色の面は持たない（縁と係船柱は隣に並べる今の岸壁とそろえる。[会社の色](player-color.md)）。9 升なら上屋のある升 5〜6（うち荷役中 1〜2）に 3〜4 升を混ぜる。パレットは 1900 年に合わないので置かない。
- **港の道具の絵**（[#1469](https://github.com/128-bit-net/pak256/issues/1469)）: 水面と同じ高さの平らな岸に置く物（岸壁・荷さばき場・護岸）は低く、1 段高い坂の岸に置く大型船の船着き場は高い側面を見せて、置く場所が分かるようにする。係船の岸壁の道具の絵は、綱・係船柱・灯を置く絵と同じ並びで約 3 倍にする（`quay_moor.icon`）。
- **岸壁の床の高さ**（[#1471](https://github.com/128-bit-net/pak256/issues/1471)）: 床は地面の高さ（荷さばき場の部品・護岸・駅前広場の舗装と同じ）で、敷き面の色と雪も荷さばき場に合わせ、水の側は 4 方向とも低い笠石。升の手前の 2 辺の下には暗い側面（夏 (92, 92, 88)・雪 (112, 114, 118)、3px。`render_ports.py` の `side_faces`）を足し、突堤の先のように手前が水の升に縁を残す。手前に床を置くと、後から描かれる床に隠れる。比べた案と画面は [記録](records/2026-12-28_quay-floor.md)。
- **クレーンの岸壁**（[#1393](https://github.com/128-bit-net/pak256/issues/1393)）: `pak256_quay_crane` は舗装の岸壁に、門形の台で旋回する腕のクレーンを載せた物（形は下の「港の荷さばき場の部品」のクレーンと同じ `parts_crane.py`。腕は水の側）。値は岸壁と同じで、登場年は 1900。会社の色は持たない。升（256px）の上に出るので絵を 2 段に分け（腕が下の段に収まらない向きだけ上の段の絵を持つ）、`height_clearance: 4` を書く（上の段の絵を含めた腕の先まで。値の式は下の「荷役クレーン」と同じで、32px で 1 段）。
- **会社の色**（ユーザーの決定、2026-12-22）: 小屋・上屋のある港（桟橋・岸壁・運河の船着き場）は屋根が色1・屋根の下の帯が色2。建物の無い港（大型船の船着き場・突堤）は船が着く辺の縁の帯が色1・係船柱の頭が色2。上屋の無い岸壁の 2 種は会社の色を持たない。標識・黄色い線・灯り・戸・窓・水際の物は会社の色にしない。道具の絵にも同じ所に入れる（[#1162](https://github.com/128-bit-net/pak256/issues/1162)）。
  - 例外は「運河の船着き場（れんが）」（[#1725](https://github.com/128-bit-net/pak256/issues/1725)）: 屋根は暗いスレートのままで、破風と軒の縁の帯だけが色1（色2 は無い）。固定の設備は会社の色を強く出さなくてよい（ユーザー、2027-01-01）ので、木造の停留所と同じ入れ方にした。
- どれも旅客・郵便・貨物を扱う（`enables_pax`・`enables_post`・`enables_ware`）。大型船の突堤のほかは 1x1 タイル。`level` は桟橋 5・岸壁 5・大型船の船着き場 5・大型船の突堤 5（pak128 の港と同じく升ごとの値）・運河の船着き場 2（上の「`level` の決め方」）。登場年 1900（仮。`pak256_quay`・`pak256_canal_wharf` と部品入りの `_busy` は 1950。下の「1900 年ごろの古い姿」）、建設費・維持費は書いていない（本体の既定）。
- **大型船の港 2 種**（[#537](https://github.com/128-bit-net/pak256/issues/537)、判断 347〜353）: 224.5m のフェリー（#538）向け。床は坂の上の地面と同じ高さで、上屋は置かない。大型フェリーは胴の真ん中が停留升に来るので、停め方は [船・港](https://128-bit-net.github.io/pak256/spec/ship) の「大型船の停め方」。船着き場は 16 通り（隣に並べると脇がつながる）、突堤は 4 通り。突堤を横に並べると継ぎ目に縁と係船柱が残る（判断 352 で許容）。ゲームでの確かめは [記録](records/2026-12-12_large-port.md)。
- **岸壁の表の `level` は 6**。makeobj 60.12 は `type=dock` の `level` を 1 引いて書くので、ゲームでは 5 になる。makeobj を上げるときは見直す。
- 向きの並び・高さ・建てる所・ダイヤの行き先・車庫の置き方は、サイトの [船・港](https://128-bit-net.github.io/pak256/spec/ship)（元は [site/spec/ship.md](../site/spec/ship.md)）。
- 車庫は `pak256_canal_depot`（`infra/canal/`）。AMI の `ami_canal_depot` で置けた升と断られた升は[船の記録](records/2026-11-26_ships.md)。
- 川の物と、川を船が通るかは [config.md](config.md) の「川」。
- ゲームでの確かめは [記録](records/2026-11-26_ships.md)。

## 港の護岸の部品

岸を港町の岸にする 1 升の付属の建物（水面と同じ高さの平らな岸が基本で、1 段高い坂の岸にも置ける。[#1392](https://github.com/128-bit-net/pak256/issues/1392)）。置き場は `objects/station/seawall/`。物の一覧と寸法は `seawall_layout.py`、表は `draw_seawall.py`、絵は `blender/render_seawall.py`。

| `name` | 扱うもの | 画面の名前（ja / en） | 中身 |
|---|---|---|---|
| `pak256_seawall_curb` | 貨物 | 護岸（縁石） / Seawall Curb | 水の側に縁石と係船柱のある舗装 |
| `pak256_seawall_curb_corner` | 貨物 | 護岸（縁石・角） / Seawall Curb Corner | 2 辺が水の角 |
| `pak256_seawall_fence` | 旅客 | 護岸（柵の散歩道） / Seawall Promenade | 水の側に柵と灯のある散歩道 |
| `pak256_seawall_fence_corner` | 旅客 | 護岸（柵の散歩道・角） / Seawall Promenade Corner | 2 辺が水の角。灯の代わりにベンチ |
| `pak256_seawall_paving` | 旅客 | 護岸（散歩道の舗装） / Seawall Promenade Paving | 柵の無い舗装。道具の並びには出さない（[#1470](https://github.com/128-bit-net/pak256/issues/1470)） |

- **道具の絵**（[#1469](https://github.com/128-bit-net/pak256/issues/1469)）: 水面を床とほぼ同じ高さにした低い縁で描く（`parts_seawall.icon`）。高い壁を描くと、1 段高い坂の岸に置く大型船の船着き場と見分けられない。道具の絵だけを直すときは `render_seawall.py --icons-only`。
- どれも 1900 年から。`level` 1（値は荷さばき場の舗装と同じ）。`type: extension`・`waytype: water`（散歩道の舗装のほかは船の道具の並びに出る。停留所の隣か、舗装の隣から続けて置く）。名前は main に入れた後は変えない（置いた物が消える）。
- **向き = 水の側。** 窓の 南・東・北・西 が、縁や柵の付く辺になる。向きを選ばずに置くと、本体は停留所のある側を向きにする（`simtool.cc` の `tool_build_station_t::tool_station_building_aux`。順は北・南・西・東で、斜めを含む 3 升を数える）ので、岸沿いの列では合わない。Ctrl を押しながら道具を選ぶと向きの窓が出る（コードの読み）。窓に並ぶ向きは 4 つまでなので、角は別の物にした。角の向きは 南＝南と東、東＝東と北、北＝北と西、西＝西と南。
- **坂の岸**に置くと上の段に持ち上がり、水の側に建物の基礎の共通の壁（`Basement`）が出る。奥の辺（北・西）には本体が柵と石の縁を描くので、散歩道の北と西の辺は柵を付けず、低い笠石だけにした。水に接する平らな岸の北・西には柵が無い。
- **凹んだ角**（水が升の角だけに接する所）は、縁石の側は荷さばき場の舗装、散歩道の側は駅前広場の舗装（`pak256_station_plaza`）を置くと、両隣の縁がつながる。
- **散歩道の舗装は道具の並びに出さない**（[#1470](https://github.com/128-bit-net/pak256/issues/1470)）。`pak256_seawall_paving` は駅前広場の舗装と目地・色が同じなので（違いは雪の踏み残しのまだらだけで、駅前広場の舗装には無い）、`icon` を外して並びから消し、前の版で置いた物のために定義と絵は残す。船の道具には、駅前広場の舗装を直に並べる（`menuconf.tab` の `general_tool[19],,,pak256_station_plaza`。本体は `icon` の無い建物に道具を作らない。`hausbauer.cc` の `register_desc`）。付属の建物の収支は waytype で決まるので、船の道具から置いても駅前広場の舗装の費用は線路の収支に入る（本体の `building_desc.cc` の読み）。
- 岸壁との境は、床の高さと敷き面の色が同じで、段が出ない（[#1471](https://github.com/128-bit-net/pak256/issues/1471)）。

## 港の荷さばき場の部品

岸壁や船着き場の後ろに敷く 1 升の付属の建物（[#1391](https://github.com/128-bit-net/pak256/issues/1391)）。置き場は `objects/station/cargo_yard/`。物の一覧と建てられる年は `yard_layout.py`、表は `draw_yard.py`、絵は `blender/render_yard.py`。作りは駅前広場の部品と同じで、扱うのは貨物だけ。

| `name` | 大きさ | `level` | 建てられる年 | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|---|
| `pak256_cargo_yard` | 1×1 | 1 | 1900 | 貨物 | 荷さばき場（舗装） / Cargo Yard Paving |
| `pak256_cargo_yard_lamp` | 1×1 | 1 | 1950 | 貨物 | 荷さばき場（灯） / Cargo Yard Lamp |
| `pak256_cargo_yard_goods` | 1×1 | 1 | 1900 | 貨物 | 荷の野積み / Cargo Stacks |
| `pak256_cargo_yard_bulk` | 1×1 | 1 | 1900 | 貨物 | ばら積みの山 / Bulk Cargo Piles |
| `pak256_cargo_yard_tanks` | 1×1 | 1 | 1900 | 貨物 | タンク置き場 / Storage Tank Yard |
| `pak256_cargo_yard_crane` | 1×1 | 1 | 1900 | 貨物 | 荷役クレーン / Harbour Crane |
| `pak256_cargo_yard_containers` | 1×1 | 1 | 1957 | 貨物 | コンテナ置き場 / Container Yard |
| `pak256_cargo_yard_containers_low` | 1×1 | 1 | 1957 | 貨物 | コンテナ置き場（低い積み） / Container Yard (Low Stacks) |

- `level` 1 は駅前広場の部品と同じ考え方（pak128 の貨物の台の `plain_tile_high` に合わせた）。舗装と荷を置くだけの升で、荷の種類が違っても値は変えない。
- `type: extension`・`waytype: water`（船の道具の並びに出る。付くのは隣の停留所で、駅・トラックの荷役所にも付く）。建設費・維持費・容量は `level` から本体が出す（駅前広場の部品と同じ）。
- 道具の並びに出るのは `config/menuconf.tab` の `buildings(35,3)` の行による。付属の建物の waytype の行が無いと建てられない（`tools/test_stations_lights_ports.py` が確かめる）。
- 荷役クレーン（[#1393](https://github.com/128-bit-net/pak256/issues/1393)）は、遠くから港と分かる目印。門形の台（足の下を車が抜ける）の上で旋回する腕のクレーン（先は地面から約 32m。上屋は約 5m）で、腕は停留所の側へ向く。腕を含めて升の中（中心から 11.7m 以内）に収め、隣の升の物との前後を崩さない。背が高いので、岸壁のクレーンと同じく絵を 2 段に分ける（描画は上の段だけカメラを 1 升ぶん上へずらす）。`height_clearance` は、絵の上の端の行を top として `max(0, 128 - top) // 32` 段（本体の式。`tile_height` 8 × 256 ÷ 64 = 32px で 1 段。`descriptor/building_desc.cc` の `get_drawn_height`。上の段の絵の上端で数えて 4 段（`tools/test_stations_lights_ports.py` が確かめる）。[#1463](https://github.com/128-bit-net/pak256/issues/1463)）。形は `blender/parts_crane.py`。1900 年は電動・蒸気の門形クレーンが港で使われた時代に合わせた。
- 床は地面の高さ。坂の岸の大型船の船着き場の床と同じ高さで、平らな岸の岸壁の床も同じ高さ（[#1471](https://github.com/128-bit-net/pak256/issues/1471)）。色と目地は岸壁の舗装に合わせる。
- 向きは 4 通りで、荷の並びは向きごとに違う。向きを選ばずに置くと本体が隣の停留所の側で選ぶので、同じ部品を続けると同じ並びになる。Ctrl を押して道具を選ぶと向きを選ぶ窓が出る（本体の `simtool.cc` の `tool_build_station_t::init`。コードの読み）。
- 水ぎわに直に敷くと縁に壁が無く、板が水に接して見える。水ぎわには岸壁を置く（護岸は [#1392](https://github.com/128-bit-net/pak256/issues/1392)）。
- 場面の比べは [記録](records/2026-12-28_port-yard-screens/scene.py) の台本で撮り直せる。年代ごとの道具の並びは [同じフォルダの台本](records/2026-12-28_port-yard-screens/toolbar.py) で撮る（台本の押す位置は、2026-12-29 に上の欄を並び替える前の座標。#1504）。撮った画像: [昼](records/2026-12-28_port-yard-screens/day.jpg)・[夜](records/2026-12-28_port-yard-screens/night.jpg)・[雪](records/2026-12-28_port-yard-screens/snow.jpg)・[1/2](records/2026-12-28_port-yard-screens/half.jpg)・[道具の並び](records/2026-12-28_port-yard-screens/toolbar.png)。

## 路面電車の停留所（pak256 の物）

置き場は `objects/station/tram_stops/`（[#153](https://github.com/128-bit-net/pak256/issues/153)）。表（`.yaml`）は `draw_stops.py`（MIT）が書き、絵（PNG）は Blender で描く（`blender/render_tram_stop.py`。#846。バス停と同じ共通部品）。道路の停留所の `draw_stops.py` の関数と定数を読んで使う（写して増やさない）。屋根は会社の色（バス停と同じ入れ方）、標識は緑。

| `name` | `obj` | `type` | `waytype` | 扱う貨物 | 画面の名前（ja / en） |
|---|---|---|---|---|---|
| `pak256_tram_stop` | `building` | `stop` | `tram_track` | 旅客（`enables_pax`。郵便・貨物は扱わない） | 路面電車の停留所 / Tram Stop |
| `pak256_tram_stop_wood` | `building` | `stop` | `tram_track` | 旅客（`enables_pax`。郵便・貨物は扱わない） | 路面電車の停留所（木造） / Wooden Tram Stop |
| `pak256_tram_stop_both` | `building` | `stop` | `tram_track` | 旅客（`enables_pax`） | 路面電車の停留所（両側の待合室） / Tram Stop (Shelters on Both Sides) |
| `pak256_tram_stop_both_wood` | `building` | `stop` | `tram_track` | 旅客（`enables_pax`） | 路面電車の停留所（木造・両側の待合室） / Wooden Tram Stop (Shelters on Both Sides) |

- 値: `level` は 2、両側の待合室の停留所は 4（上の「`level` の決め方」。値段・維持費・容量は 2 倍。両側の待合室のバス停と同じ決め方）、登場年 1950（1949 年までは上の「1900 年ごろの古い姿」の物）、`allow_underground` 2、`noinfo` 1。建設費・維持費は書いていない。
- **手前と奥の出し分け**（[#1320](https://github.com/128-bit-net/pak256/issues/1320)）: `dims=1,1,16`。0〜7 は待合室が奥、8〜15 は手前（壁の無い待合室。`parts_near.py` の `tram_near`）。待合室の反対の側には何も置かない（[#1461](https://github.com/128-bit-net/pak256/issues/1461)。低い歩道は、道路の無い軌道では草の上に浮いて見えた。歩道の絵は道路の有無を見分けられないので、歩道の無い道路でも反対の側は空く）。向きの決まり方はバス停と同じ（上の「手前と奥の出し分け」）。1 本の軌道に 1 つ置くと奥、2 本並べた軌道は、奥の軌道から建てると待合室が外側どうしになる。
- **両側の待合室の停留所**（`pak256_tram_stop_both`）: 8 向き。`draw_stops.py` が路面電車の停留所のシートの升を組んで `tram_stop_both.png` を書く。停留所の絵を描き直したら流し直す。
- 置き方の決まり（縁石の外、架線の柱の列を空ける）は、サイトの [駅・停留所](https://128-bit-net.github.io/pak256/spec/station)の「大きさと基準点」。柱の位置は `infra/tram/dims.json` の `tram_catenary.pole_u` と `pak256_tram_catenary` の `way.json` の `pole_shift` から出した a ≒ 0.064・c ≒ 0.144 で、`tools/test_stations.py` の `test_tram_stop_clear_of_catenary_pole` が読む。柱の位置を変えたら、検査と絵を直して撮り直す（以前の AMI の柱の値は[記録](records/2026-11-27_tram195.md)）。
- ゲームでの確かめは [記録](records/2026-11-26_tram.md)。

## 道路の車庫

道路の車庫は `infra/road/` の `pak256_road_depot`（[layout.md](layout.md) の「自前のインフラ」）。経緯: 仮の物（[#58](https://github.com/128-bit-net/pak256/issues/58)。名前は今と同じ `pak256_road_depot`）を [#64](https://github.com/128-bit-net/pak256/issues/64) で消して同梱の AMI の `ami_road_depot` に置き換え（ゲームでの確かめは [記録](records/2026-11-25_ami-road-depot.md)）、[#335](https://github.com/128-bit-net/pak256/issues/335) で AMI の同梱をやめて自前の物にした。下の保存データの話は #64 の時点の物で、同じ名前の今の車庫が入った版でどう読まれるかは確かめていない。

- **保存データへの影響**: 保存データは建物を名前で引く。仮の車庫（`pak256_road_depot`）を置いた保存データを今の pak256 で読むと、その名前の建物が無い。本体（125.0.1）のコードの読みでは次のとおり（`gebaeude_t::rdwr`・`depot_t::rdwr_vehikel`。置いて確かめてはいない）。町の建物の名前の形でなければ、`gebaeude_t::rdwr` は「足りない pak」として記録し、タイルは空のまま抜ける。続く `depot_t::rdwr_vehikel` は「tile for depot not found」のエラーを記録したうえで、**その車庫のタイルを住宅（`city_res` の 1 つ目）に差し替え**、中の車両は普通に読み込む。つまり、仮の車庫があった場所は**住宅の見た目の車庫の入れ物**になり、中の編成は入ったまま（車両の定義が残っていれば。クリックすれば車庫の窓が開く）になるはず。町の建物として街に数えられるかは未確認。
- 今の道路の車庫は dat に `noconstruction=1` があり、置いた直後から車庫の絵が出る。`noconstruction=1` の無い建物（駅・家・飛行機の格納庫など）は、置いた直後に建設中の絵（柵と土の工事中の敷地。`objects/gui/construction.png`）が出るので、終わるまで待つ（`Game.wait_built`。[game-check.md](game-check.md) の「別の道具から使う」）。
