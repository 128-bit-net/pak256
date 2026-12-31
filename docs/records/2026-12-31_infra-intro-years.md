# インフラの登場年の下調べ（#1646）

2026-12-31。dat と絵は変えていない。値を決めるのは進捗管理。名前の `pak256_` は省く。

## 1. 表

値は `objects/`・`infra/` の dat と表から道具で出した。引退の「—」は指定なし（2999 を含む）。「調」は検索結果の要約で確かめた物（ページの本文は開いていない）、「推」は知識からの推測。絵は代表の物を縮小して見た。

| 物 | 種類 | 登場 | 引退 | 速さ | 姿 | 実物の年代 | 根拠 | 判定 | 案 |
|---|---|---|---|---|---|---|---|---|---|
| narrow_rail | 線路（way） | 1900 | — | 60 | 砕石と木まくらぎ（低速と狭軌は道床が薄い） | 19 世紀から | —・推 | 合う | 据え置き |
| rail<br>rail_overlay | 線路（way） | 1900 | — | 160 | 砕石と木まくらぎ（低速と狭軌は道床が薄い） | 19 世紀から | —・推 | 合う | 据え置き |
| rail_light | 線路（way） | 1900 | — | 80 | 砕石と木まくらぎ（低速と狭軌は道床が薄い） | 19 世紀から | —・推 | 合う | 据え置き |
| wide_rail | 線路（way） | 1900 | — | 120 | 砕石と木まくらぎ（低速と狭軌は道床が薄い） | 19 世紀から | —・推 | 合う | 据え置き |
| rail_fast<br>rail_fast_elev | 高速の線路（way） | 2000 | — | 240 | コンクリートのスラブ軌道 | 日本は 1972 年ごろから | R1・調 | 合う（2000 年） | 据え置き |
| rail_fast_bridge | 高速の線路（bridge） | 2000 | — | 240 | コンクリートのスラブ軌道 | 日本は 1972 年ごろから | R1・調 | 合う（2000 年） | 据え置き |
| rail_fast_tunnel | 高速の線路（tunnel） | 2000 | — | 240 | コンクリートのスラブ軌道 | 日本は 1972 年ごろから | R1・調 | 合う（2000 年） | 据え置き |
| narrow_rail_bridge | 鉄道の橋（bridge） | 1900 | — | 60 | 灰色のコンクリートの床と橋脚、青い鋼の縁 | 今の姿は 1920〜50 年代以降（1900 年は鋼桁と石の橋脚） | —・推 | 合わない | 1930（それまでは谷を渡る鉄橋） |
| rail_bridge | 鉄道の橋（bridge） | 1900 | — | 160 | 灰色のコンクリートの床と橋脚、青い鋼の縁 | 今の姿は 1920〜50 年代以降（1900 年は鋼桁と石の橋脚） | —・推 | 合わない | 1930（それまでは谷を渡る鉄橋） |
| wide_rail_bridge | 鉄道の橋（bridge） | 1900 | — | 120 | 同上 | 同上 | —・推 | 合わない | 据え置き（代わりが無い） |
| narrow_rail_bridge_trestle | 鉄道の橋（bridge） | 1900 | — | 60 | 鋼のトラス桁と鉄の塔の脚（床はコンクリート） | 19 世紀後半から（日本は余部 1912 年） | R2・調・推 | 脚は合う、床は合わない | 据え置き |
| rail_bridge_trestle | 鉄道の橋（bridge） | 1900 | — | 80 | 鋼のトラス桁と鉄の塔の脚（床はコンクリート） | 19 世紀後半から（日本は余部 1912 年） | R2・調・推 | 脚は合う、床は合わない | 据え置き |
| narrow_rail_elev | 高架の線路（way） | 1900 | — | 60 | コンクリートの門形の高架 | 今の姿は 1930 年代以降（高架の鉄道は 19 世紀から、れんがや鉄） | R3・調・推 | 合わない（高架の鉄道そのものは合う） | 据え置き（古い姿が無い。駅の跨線・高架の形が依存） |
| rail_elev | 高架の線路（way） | 1900 | — | 160 | コンクリートの門形の高架 | 今の姿は 1930 年代以降（高架の鉄道は 19 世紀から、れんがや鉄） | R3・調・推 | 合わない（高架の鉄道そのものは合う） | 据え置き（古い姿が無い。駅の跨線・高架の形が依存） |
| wide_rail_elev | 高架の線路（way） | 1900 | — | 120 | コンクリートの門形の高架 | 今の姿は 1930 年代以降（高架の鉄道は 19 世紀から、れんがや鉄） | R3・調・推 | 合わない（高架の鉄道そのものは合う） | 据え置き（古い姿が無い。駅の跨線・高架の形が依存） |
| narrow_rail_tunnel | トンネル（tunnel） | 1900 | — | 60 | 石積みの坑口 | 19 世紀から | —・推 | 合う | 据え置き |
| rail_tunnel | トンネル（tunnel） | 1900 | — | 160 | 石積みの坑口 | 19 世紀から | —・推 | 合う | 据え置き |
| wide_rail_tunnel | トンネル（tunnel） | 1900 | — | 120 | 石積みの坑口 | 19 世紀から | —・推 | 合う | 据え置き |
| narrow_catenary<br>rail_catenary<br>wide_catenary | 架線（way-object） | 1900 | — | 1100 | 鋼管の片持ち柱 | 電化は 1900 年ごろから。この柱は戦後風 | —・推 | やや合わない | 1930（電気機関車が 1930 年から。失う物が無い） |
| narrow_rail_depot<br>rail_depot | 車庫（depot） | 1900 | — | — | れんが・木の車庫 | 19 世紀後半から | —・推 | 合う | 据え置き |
| wide_rail_depot | 車庫（depot） | 1900 | — | — | ガラス屋根と平屋根の車庫 | 1960 年代以降 | —・推 | 合わない | 1930（広軌の車両が 1930 年から） |
| monorail_choosesignal<br>monorail_end_of_choose<br>monorail_longblocksignal<br>monorail_oneway<br>monorail_presignal<br>monorail_prioritysignal<br>monorail_signal | モノレール一式（roadsign） | 1900 | — | — | コンクリートの跨座式の桁、色灯、金属の駅、コンテナの荷役駅 | 跨座式は 1950〜60 年代 | R4・調・推 | 合わない | 1930（車両が 1930 年から。失う物が無い） |
| monorail_freight_station<br>monorail_station<br>monorail_station_elev | モノレール一式（stop） | 1900 | — | — | コンクリートの跨座式の桁、色灯、金属の駅、コンテナの荷役駅 | 跨座式は 1950〜60 年代 | R4・調・推 | 合わない | 1930（車両が 1930 年から。失う物が無い） |
| monorail_depot | モノレール一式（depot） | 1900 | — | — | コンクリートの跨座式の桁、色灯、金属の駅、コンテナの荷役駅 | 跨座式は 1950〜60 年代 | R4・調・推 | 合わない | 1930（車両が 1930 年から。失う物が無い） |
| monorail_track<br>monorail_track_elev | モノレール一式（way） | 1900 | — | 150 | コンクリートの跨座式の桁、色灯、金属の駅、コンテナの荷役駅 | 跨座式は 1950〜60 年代 | R4・調・推 | 合わない | 1930（車両が 1930 年から。失う物が無い） |
| monorail_track_bridge | モノレール一式（bridge） | 1900 | — | 150 | コンクリートの跨座式の桁、色灯、金属の駅、コンテナの荷役駅 | 跨座式は 1950〜60 年代 | R4・調・推 | 合わない | 1930（車両が 1930 年から。失う物が無い） |
| monorail_track_tunnel | モノレール一式（tunnel） | 1900 | — | 150 | コンクリートの跨座式の桁、色灯、金属の駅、コンテナの荷役駅 | 跨座式は 1950〜60 年代 | R4・調・推 | 合わない | 1930（車両が 1930 年から。失う物が無い） |
| tram_track | 路面軌道（way） | 1900 | — | 80 | 舗装に埋めた溝レール | 19 世紀から | R5・調 | 合う | 据え置き |
| tram_track_cobble | 路面軌道（way） | 1900 | — | 60 | 舗装に埋めた溝レール | 19 世紀から | R5・調 | 合う | 据え置き |
| tram_signal | 路面電車（roadsign） | 1900 | — | — | 細い鋼柱・アーチ窓の車庫・2 灯の信号 | 1890〜1900 年代 | —・推 | 合う（信号はやや後年） | 据え置き |
| tram_catenary | 路面電車（way-object） | 1900 | — | 500 | 細い鋼柱・アーチ窓の車庫・2 灯の信号 | 1890〜1900 年代 | —・推 | 合う（信号はやや後年） | 据え置き |
| tram_depot | 路面電車（depot） | 1900 | — | — | 細い鋼柱・アーチ窓の車庫・2 灯の信号 | 1890〜1900 年代 | —・推 | 合う（信号はやや後年） | 据え置き |
| rail_semaphore<br>rail_semaphore_choosesignal<br>rail_semaphore_longblocksignal<br>rail_semaphore_presignal<br>rail_semaphore_prioritysignal | 腕木式信号（roadsign） | 1900 | 1960 | — | 格子柱と腕木 | 19 世紀から | R6・調 | 合う | 据え置き（引退 1960 は今のまま） |
| rail_choosesignal<br>rail_longblocksignal<br>rail_presignal<br>rail_prioritysignal<br>rail_signal | 色灯信号（roadsign） | 1950 | — | — | 白縁の色灯 | 1900〜20 年代から | R7・調 | 合う（1950 年） | 据え置き |
| narrow_choosesignal<br>narrow_longblocksignal<br>narrow_presignal<br>narrow_prioritysignal<br>narrow_signal<br>wide_choosesignal<br>wide_longblocksignal<br>wide_presignal<br>wide_prioritysignal<br>wide_signal | 色灯信号（roadsign） | 1900 | — | — | 線路の色灯と同じ | 普及は 1920 年代以降 | R7・調 | 合わない | 据え置き（代わりが無い。腕木式を足してから 1950） |
| taxiway_oneway | 誘導路の標識（roadsign） | 1900 | — | — | 金属の板の標識 | 現代風（ゲーム上の物） | —・推 | どちらでもない | 1930（空港の舗装と同じ年） |
| narrow_end_of_choose<br>narrow_oneway<br>rail_end_of_choose<br>rail_oneway<br>road_end_of_choose<br>road_oneway<br>wide_end_of_choose<br>wide_oneway | 標識（roadsign） | 1900 | — | — | 金属の板の標識 | 現代風（ゲーム上の物） | —・推 | 合わない・どちらでもない | 据え置き（役が要る） |
| crossing_narrow_rail<br>crossing_wide_rail | 線路どうしの交差（crossing） | 1900 | — | 160 | レールだけ | 19 世紀から | —・推（絵は縮小で見た） | 合う | 据え置き |
| crossing_narrow_wide | 線路どうしの交差（crossing） | 1900 | — | 120 | レールだけ | 19 世紀から | —・推（絵は縮小で見た） | 合う | 据え置き |
| crossing_narrow_canal<br>crossing_wide_canal | 跳ね橋（crossing） | 1900 | — | 60 | 鋼の床が立つ橋（遮断機なし） | 19 世紀半ばから | R8・調 | 合う | 据え置き |
| crossing_rail_canal | 跳ね橋（crossing） | 1900 | — | 160 | 鋼の床が立つ橋（遮断機なし） | 19 世紀半ばから | R8・調 | 合う | 据え置き |
| crossing_road_city_canal | 跳ね橋（crossing） | 1900 | — | 40 | 鋼の床が立つ橋（遮断機なし） | 19 世紀半ばから | R8・調 | 合う | 据え置き |
| crossing_road_inter_canal | 跳ね橋（crossing） | 1930 | — | 120 | 鋼の床が立つ橋（遮断機なし） | 19 世紀半ばから | R8・調 | 合う | 据え置き |
| crossing_narrow_road_city<br>crossing_rail_road_city<br>crossing_wide_road_city | 踏切（crossing） | 1900 | — | 40 | 黄黒の電動遮断機、警報灯、コンクリートの敷板 | 警報灯は 1910 年代、自動の遮断機は 1930 年代以降（日本の普及は戦後） | R9・調 | 合わない | 据え置き（古い踏切の絵を足してから 1950） |
| crossing_narrow_road_concrete<br>crossing_rail_road_concrete<br>crossing_wide_road_concrete | 踏切（crossing） | 1900 | — | 70 | 黄黒の電動遮断機、警報灯、コンクリートの敷板 | 警報灯は 1910 年代、自動の遮断機は 1930 年代以降（日本の普及は戦後） | R9・調 | 合わない | 据え置き（古い踏切の絵を足してから 1950） |
| crossing_narrow_road_inter<br>crossing_rail_road_inter<br>crossing_wide_road_inter | 踏切（crossing） | 1930 | — | 120 | 黄黒の電動遮断機、警報灯、コンクリートの敷板 | 警報灯は 1910 年代、自動の遮断機は 1930 年代以降（日本の普及は戦後） | R9・調 | 合わない | 据え置き（古い踏切の絵を足してから 1950） |
| road_dirt | 道（way） | 1900 | — | 30 | 土の道 | 古くから | —・推 | 合う | 据え置き |
| road_city<br>road_cobble | 道（way） | 1900 | — | 40 | 石畳・アスファルト。はしご形の横断歩道つき | 路面は 19 世紀から、はしご形の歩道は日本で 1965 年 | R10・調 | 横断歩道が合わない | 据え置き（町の道の役。絵の横断歩道を直す） |
| road_concrete | 道（way） | 1900 | — | 70 | 目地のある版 | 1900〜20 年代から | —・推 | やや早い | 据え置き |
| road_bridge | 道・橋・高架・トンネル（bridge） | 1930 | — | 120 | アスファルトとコンクリート | 1920〜30 年代から | —・推 | 合う（1930 年） | 据え置き |
| road_elev<br>road_inter | 道・橋・高架・トンネル（way） | 1930 | — | 120 | アスファルトとコンクリート | 1920〜30 年代から | —・推 | 合う（1930 年） | 据え置き |
| road_tunnel | 道・橋・高架・トンネル（tunnel） | 1930 | — | 120 | アスファルトとコンクリート | 1920〜30 年代から | —・推 | 合う（1930 年） | 据え置き |
| road_bridge_stone | 橋（bridge） | 1900 | 1930 | 40 | 石のアーチ | 古くから | —・推 | 合う | 引退 1930 を外す（維持費を 2200 に。下の 3 章） |
| road_depot_brick | 車庫（depot） | 1900 | 1950 | — | れんがの車庫（1900〜1950）・波形屋根の車庫（1950〜） | 19 世紀 / 1950 年代 | —・推 | 合う | 据え置き |
| road_depot | 車庫（depot） | 1950 | — | — | れんがの車庫（1900〜1950）・波形屋根の車庫（1950〜） | 19 世紀 / 1950 年代 | —・推 | 合う | 据え置き |
| road_traffic_light | 信号機（roadsign） | 1900 | — | — | 3 灯の電気信号 | 米は 1910〜20 年代、日本は 1930 年 | R11・調・推 | 合わない | 1920 |
| road_choose<br>road_private | 道路の標識（roadsign） | 1900 | — | — | 青い矢印の板など | 今の形は 1960 年の命令以降（60 の標識は 1957 年） | R12・推（命令の年は調） | やや合わない | 据え置き（役が要る） |
| road_min_speed_60 | 道路の標識（roadsign） | 1957 | — | — | 青い矢印の板など | 今の形は 1960 年の命令以降（60 の標識は 1957 年） | R12・推（命令の年は調） | やや合わない | 据え置き（役が要る） |
| canal_wharf | 運河一式（stop） | 1900 | — | — | 石とコンクリートの護岸・水路橋・坑口。車庫はトタンと黄色のクレーン | 運河は 18 世紀から。水路橋は 1900 年前後から | —・推 | 合う（車庫のクレーンはやや後年） | 据え置き |
| canal<br>canal_elev | 運河一式（way） | 1900 | — | 60 | 石とコンクリートの護岸・水路橋・坑口。車庫はトタンと黄色のクレーン | 運河は 18 世紀から。水路橋は 1900 年前後から | —・推 | 合う（車庫のクレーンはやや後年） | 据え置き |
| canal_bridge | 運河一式（bridge） | 1900 | — | 60 | 石とコンクリートの護岸・水路橋・坑口。車庫はトタンと黄色のクレーン | 運河は 18 世紀から。水路橋は 1900 年前後から | —・推 | 合う（車庫のクレーンはやや後年） | 据え置き |
| canal_depot | 運河一式（depot） | 1900 | — | — | 石とコンクリートの護岸・水路橋・坑口。車庫はトタンと黄色のクレーン | 運河は 18 世紀から。水路橋は 1900 年前後から | —・推 | 合う（車庫のクレーンはやや後年） | 据え置き |
| canal_tunnel | 運河一式（tunnel） | 1900 | — | 60 | 石とコンクリートの護岸・水路橋・坑口。車庫はトタンと黄色のクレーン | 運河は 18 世紀から。水路橋は 1900 年前後から | —・推 | 合う（車庫のクレーンはやや後年） | 据え置き |
| river_30 | 川（way） | 1 | — | 30 | 自然の川 | — | —・— | 合う | 据え置き |
| river_20 | 川（way） | 1 | — | 20 | 自然の川 | — | —・— | 合う | 据え置き |
| river_10 | 川（way） | 1 | — | 10 | 自然の川 | — | —・— | 合う | 据え置き |
| power_bridge | 送電・変電（bridge） | 1900 | — | — | 鉄塔・コンクリートの溝・変電所 | 長距離送電は 1907 年ごろから | R13・調・推 | ほぼ合う | 据え置き |
| power_conduits | 送電・変電（way） | 1920 | — | — | 鉄塔・コンクリートの溝・変電所 | 長距離送電は 1907 年ごろから | R13・調・推 | ほぼ合う | 据え置き |
| power_tunnel | 送電・変電（tunnel） | 1920 | — | — | 鉄塔・コンクリートの溝・変電所 | 長距離送電は 1907 年ごろから | R13・調・推 | ほぼ合う | 据え置き |
| powerline | 送電・変電（way） | — | — | — | 鉄塔・コンクリートの溝・変電所 | 長距離送電は 1907 年ごろから | R13・調・推 | ほぼ合う | 据え置き |
| hangar<br>hangar_3x3_bay | 空港の舗装と格納庫（depot） | 1900 | — | — | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| apron | 空港の舗装と格納庫（way） | 1900 | — | 15 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| apron_line | 空港の舗装と格納庫（way） | 1900 | — | 17 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| hangar_3x3<br>runway_overrun | 空港の舗装と格納庫（extension） | 1900 | — | — | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| runway<br>runway_large | 空港の舗装と格納庫（way） | 1900 | — | 100 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| runway_shoulder_ew_n<br>runway_shoulder_ew_s<br>runway_shoulder_ns_e<br>runway_shoulder_ns_w | 空港の舗装と格納庫（way） | 1900 | — | 20 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| taxiway | 空港の舗装と格納庫（way） | 1900 | — | 30 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| taxiway_large | 空港の舗装と格納庫（way） | 1900 | — | 25 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| taxiway_shoulder_nw<br>taxiway_shoulder_se | 空港の舗装と格納庫（way） | 1900 | — | 10 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| taxiway_shoulder_outer_nw<br>taxiway_shoulder_outer_se | 空港の舗装と格納庫（way） | 1900 | — | 9 | 中心線と番号の舗装、かまぼこ屋根の格納庫 | 舗装の滑走路は 1920 年代末から | R14・調・推 | 合わない | 1930（飛行機が 1930 年から） |
| approach_lights | 空港の灯火（extension） | 1900 | — | — | 灯の列、黄色の山形 | 1930〜40 年代以降 | —・推 | 合わない | 1930 |
| airport | 空港の駅（stop） | 1900 | — | — | ガラスのロビーと管制塔 | 管制塔は 1920 年、ガラスのロビーは 1950〜60 年代 | R15・調・推 | 合わない | 1930（飛行機の役を失わない最も遅い年） |
| airport_large | 大型の空港の駅（stop） | 1900 | — | — | 搭乗橋つきのゲート | 搭乗橋は 1959 年 | R16・調 | 合わない | 1960（小さい駅が 1930 年からある） |
| airport_large_busy | 大型の空港の駅（stop） | 1950 | — | — | 搭乗橋つきのゲート | 搭乗橋は 1959 年 | R16・調 | 合わない | 1960（小さい駅が 1930 年からある） |
| airport_floodlight<br>airport_paving<br>airport_tower | 空港の付属（extension） | 1950 | — | — | 管制塔・投光器・ターミナル | 1950〜60 年代 | —・推 | 合う | 据え置き |
| airport_terminal<br>airport_terminal_pier<br>airport_terminal_wing | 空港の付属（extension） | 1960 | — | — | 管制塔・投光器・ターミナル | 1950〜60 年代 | —・推 | 合う | 据え置き |
| heliport_single | ヘリポート（stop） | 1968 | — | — | H の円と吹き流し | 1940 年代以降 | —・推 | 合う（1968 年） | 据え置き |
| narrow_freight_station_brick<br>narrow_train_station_both_wood<br>narrow_train_station_open_both_wood<br>narrow_train_station_open_wood<br>narrow_train_station_terminus_wood<br>narrow_train_station_wait_both_wood<br>narrow_train_station_wait_wood<br>narrow_train_station_wood<br>freight_station_brick<br>train_station_both_wood<br>train_station_open_both_wood<br>train_station_open_wood<br>train_station_terminus_wood<br>train_station_wait_both_wood<br>train_station_wait_wood<br>train_station_wood<br>bus_stop_both_wood<br>bus_stop_wood<br>truck_stop_brick<br>tram_stop_both_wood<br>tram_stop_wood<br>wide_freight_station_brick<br>wide_train_station_both_wood<br>wide_train_station_open_both_wood<br>wide_train_station_open_wood<br>wide_train_station_terminus_wood<br>wide_train_station_wait_both_wood<br>wide_train_station_wait_wood<br>wide_train_station_wood | 古い姿の駅・停留所・港（stop） | 1900 | 1950 | — | 木とれんがの上屋 | 19 世紀から | —・推 | 合う | 据え置き（引退は今のまま） |
| quay_brick | 古い姿の駅・停留所・港（dock） | 1900 | 1950 | — | 木とれんがの上屋 | 19 世紀から | —・推 | 合う | 据え置き（引退は今のまま） |
| narrow_train_station_bridge<br>narrow_train_station_bridge_side<br>freight_station_elev<br>train_station_bridge<br>train_station_bridge_side<br>train_station_elev<br>wide_train_station_bridge<br>wide_train_station_bridge_side | 跨線橋・高架の駅（stop） | 1900 | — | — | 波板の金属屋根、黄色の線 | この仕上げは戦後 | R17・推 | 合わない | 据え置き（代わりが無い） |
| narrow_freight_station<br>narrow_train_station<br>narrow_train_station_both<br>narrow_train_station_open<br>narrow_train_station_open_both<br>narrow_train_station_terminus<br>narrow_train_station_wait<br>narrow_train_station_wait_both<br>freight_station<br>train_station<br>train_station_both<br>train_station_open<br>train_station_open_both<br>train_station_terminus<br>train_station_wait<br>train_station_wait_both<br>bus_stop<br>bus_stop_both<br>truck_stop<br>tram_stop<br>tram_stop_both<br>wide_freight_station<br>wide_train_station<br>wide_train_station_both<br>wide_train_station_open<br>wide_train_station_open_both<br>wide_train_station_terminus<br>wide_train_station_wait<br>wide_train_station_wait_both | 今の姿の駅・停留所・港（stop） | 1950 | — | — | 金属の屋根とガラス | 戦後 | R17・推 | 合う（1950 年） | 据え置き |
| quay<br>quay_busy | 今の姿の駅・停留所・港（dock） | 1950 | — | — | 金属の屋根とガラス | 戦後 | R17・推 | 合う（1950 年） | 据え置き |
| cargo_yard_lamp<br>station_plaza_lamp | 照明の飾り（extension） | 1900 | — | — | 腕の付いた鋼の照明柱 | 戦後（1900 年はガス灯） | —・推 | 合わない | 1950（飾りなので役を失わない） |
| station_house_large<br>station_house_small<br>station_shelter<br>station_plaza<br>station_plaza_benches<br>station_plaza_flowerbed<br>station_plaza_pattern<br>station_plaza_planter | 駅舎・駅前広場（extension） | 1900 | — | — | れんがの駅舎、舗装、花壇（小さい駅舎に現代風の街灯） | 19 世紀後半から | —・推（待合小屋は見ていない） | ほぼ合う | 据え置き |
| cargo_yard_containers<br>cargo_yard_containers_low | 荷さばき場（extension） | 1957 | — | — | 海上コンテナ | 1956 年以降 | R18・調・推 | 合う（1957 年） | 据え置き |
| cargo_yard<br>cargo_yard_bulk<br>cargo_yard_crane<br>cargo_yard_goods<br>cargo_yard_tanks<br>seawall_curb<br>seawall_curb_corner<br>seawall_fence<br>seawall_fence_corner<br>seawall_paving | 港・荷さばき場・護岸（extension） | 1900 | — | — | 桟橋・岸壁・舗装・柵 | 19 世紀から | —・推 | ほぼ合う（岸壁の黄色の線は戦後風） | 据え置き |
| large_berth<br>large_jetty<br>pier | 港・荷さばき場・護岸（habour） | 1900 | — | — | 桟橋・岸壁・舗装・柵 | 19 世紀から | —・推 | ほぼ合う（岸壁の黄色の線は戦後風） | 据え置き |
| quay_crane<br>quay_moor<br>quay_plain | 港・荷さばき場・護岸（dock） | 1900 | — | — | 桟橋・岸壁・舗装・柵 | 19 世紀から | —・推 | ほぼ合う（岸壁の黄色の線は戦後風） | 据え置き |
| large_berth_busy | 港・荷さばき場・護岸（habour） | 1950 | — | — | 桟橋・岸壁・舗装・柵 | 19 世紀から | —・推 | ほぼ合う（岸壁の黄色の線は戦後風） | 据え置き |
| food_factory<br>grain_farm | 食品の産業（v0.26.0）（factory） | 1870 | — | — | 農場・工場・食料品店 | dat の年のとおり | —・推 | 合う | 据え置き |
| food_store_1900 | 食品の産業（v0.26.0）（factory） | 1870 | 1960 | — | 農場・工場・食料品店 | dat の年のとおり | —・推 | 合う | 据え置き |
| food_store | 食品の産業（v0.26.0）（factory） | 1960 | — | — | 農場・工場・食料品店 | dat の年のとおり | —・推 | 合う | 据え置き |

根拠:

- R1: <https://www.jstage.jst.go.jp/article/rtriqr/42/1/42_1_35/_article>
- R2: <https://www.toretabi.jp/railway_info/entry-4270.html>
- R3: <https://trafficnews.jp/post/121418>
- R4: <https://en.wikipedia.org/wiki/Alweg>、<https://www.wikiwand.com/en/articles/Tokyo_Monorail>
- R5: <https://en.wikipedia.org/wiki/Tramway_track>
- R6: <https://www.police.pref.okinawa.jp/docs/2015030500091/>（腕木の年の出典の対応は見直していない）
- R7: <https://railsigns.uk/sect2page5.html>、<https://kotobank.jp/word/%E9%89%84%E9%81%93%E4%BF%A1%E5%8F%B7-101126>
- R8: <https://en.wikipedia.org/wiki/Bascule_bridge>
- R9: <https://onlinepubs.trb.org/Onlinepubs/trnews/trnews147-001.pdf>、<https://bunshun.jp/articles/-/83274>
- R10: <https://www.pref.hiroshima.lg.jp/site/police/055-05599-oudan-hist.html>
- R11: <https://www.pref.nagano.lg.jp/police/rekishi/shingomenkyo.html>
- R12: <https://www.mlit.go.jp/notice/noticedata/sgml/070/79000130/79000130.html>
- R13: <https://www.bunka.go.jp/kindai/kenzoubutsu/research_doboku/denryoku/soudensisetsu/t005/index.html>
- R14: <https://en.wikipedia.org/wiki/Ford_Airport_(Dearborn)>
- R15: <https://www.nats.aero/news/100th-anniversary-of-first-control-tower-marks-birth-of-air-traffic-control/>
- R16: <https://www.flightradar24.com/blog/aviation-explainer-series/a-brief-history-of-the-jet-bridge/>
- R17: <https://trafficnews.jp/post/678277>
- R18: <https://www.city.yokohama.lg.jp/lang/overseas/port/about_us/history/h5.html>

## 2. 案を当てた後に、年ごとに作れる物の数

役ごとの数。「無」はその年に作れる物が無い。道路の高架・トンネルと 120km/h の道の踏切が 1930 年まで無いのは、今も同じ。案で 1900〜1920 年に無くなる役は、架線（線路・狭軌・広軌）、広軌の車庫、モノレール一式、空港一式で、どれもその年に走る車両が無い（車両の最初の年は、電気機関車・広軌・モノレール・飛行機が 1930 年）。道路の信号機は 1900・1910 年が無くなる。

| 役 | 1900 | 1910 | 1920 | 1930 | 1950 |
|---|---|---|---|---|---|
| モノレール: ほかの信号・標識 | **無** | **無** | **無** | 6 | 6 |
| モノレール: トンネル | **無** | **無** | **無** | 1 | 1 |
| モノレール: 旅客駅 | **無** | **無** | **無** | 2 | 2 |
| モノレール: 橋 | **無** | **無** | **無** | 1 | 1 |
| モノレール: 貨物駅 | **無** | **無** | **無** | 1 | 1 |
| モノレール: 車庫 | **無** | **無** | **無** | 1 | 1 |
| モノレール: 道・線路 | **無** | **無** | **無** | 1 | 1 |
| モノレール: 閉塞信号 | **無** | **無** | **無** | 1 | 1 |
| モノレール: 高架 | **無** | **無** | **無** | 1 | 1 |
| 広軌: ほかの信号・標識 | 6 | 6 | 6 | 6 | 6 |
| 広軌: トンネル | 1 | 1 | 1 | 1 | 1 |
| 広軌: 旅客駅 | 9 | 9 | 9 | 9 | 9 |
| 広軌: 架線 | **無** | **無** | **無** | 1 | 1 |
| 広軌: 橋 | 1 | 1 | 1 | 1 | 1 |
| 広軌: 貨物駅 | 1 | 1 | 1 | 1 | 1 |
| 広軌: 車庫 | **無** | **無** | **無** | 1 | 1 |
| 広軌: 道・線路 | 1 | 1 | 1 | 1 | 1 |
| 広軌: 閉塞信号 | 1 | 1 | 1 | 1 | 1 |
| 広軌: 高架 | 1 | 1 | 1 | 1 | 1 |
| 狭軌: ほかの信号・標識 | 6 | 6 | 6 | 6 | 6 |
| 狭軌: トンネル | 1 | 1 | 1 | 1 | 1 |
| 狭軌: 旅客駅 | 9 | 9 | 9 | 9 | 9 |
| 狭軌: 架線 | **無** | **無** | **無** | 1 | 1 |
| 狭軌: 橋 | 1 | 1 | 1 | 2 | 2 |
| 狭軌: 貨物駅 | 1 | 1 | 1 | 1 | 1 |
| 狭軌: 車庫 | 1 | 1 | 1 | 1 | 1 |
| 狭軌: 道・線路 | 1 | 1 | 1 | 1 | 1 |
| 狭軌: 閉塞信号 | 1 | 1 | 1 | 1 | 1 |
| 狭軌: 高架 | 1 | 1 | 1 | 1 | 1 |
| 空港: ほかの信号・標識 | **無** | **無** | **無** | 1 | 1 |
| 空港: エプロン | **無** | **無** | **無** | 2 | 2 |
| 空港: 滑走路 | **無** | **無** | **無** | 2 | 2 |
| 空港: 誘導路 | **無** | **無** | **無** | 2 | 2 |
| 空港: 路肩 | **無** | **無** | **無** | 8 | 8 |
| 空港: 車庫 | **無** | **無** | **無** | 2 | 2 |
| 空港: 駅・埠頭 | **無** | **無** | **無** | 1 | 1 |
| 線路: ほかの信号・標識 | 6 | 6 | 6 | 6 | 10 |
| 線路: トンネル | 1 | 1 | 1 | 1 | 1 |
| 線路: 旅客駅 | 10 | 10 | 10 | 10 | 10 |
| 線路: 架線 | **無** | **無** | **無** | 1 | 1 |
| 線路: 橋 | 1 | 1 | 1 | 2 | 2 |
| 線路: 貨物駅 | 2 | 2 | 2 | 2 | 2 |
| 線路: 車庫 | 1 | 1 | 1 | 1 | 1 |
| 線路: 道・線路 | 3 | 3 | 3 | 3 | 3 |
| 線路: 閉塞信号 | 1 | 1 | 1 | 1 | 2 |
| 線路: 高架 | 1 | 1 | 1 | 1 | 1 |
| 路面軌道: 旅客駅 | 2 | 2 | 2 | 2 | 2 |
| 路面軌道: 架線 | 1 | 1 | 1 | 1 | 1 |
| 路面軌道: 車庫 | 1 | 1 | 1 | 1 | 1 |
| 路面軌道: 道・線路 | 2 | 2 | 2 | 2 | 2 |
| 路面軌道: 閉塞信号 | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×狭軌 | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×狭軌（どれか） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×線路 | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×線路（どれか） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×運河・水 | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×運河・水（どれか） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×道路（どれか） | 2 | 2 | 2 | 3 | 3 |
| 踏切: 広軌×道路（コンクリート） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 広軌×道路（街どうし） | **無** | **無** | **無** | 1 | 1 |
| 踏切: 広軌×道路（街の道・石畳） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 狭軌×線路 | 1 | 1 | 1 | 1 | 1 |
| 踏切: 狭軌×線路（どれか） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 狭軌×運河・水 | 1 | 1 | 1 | 1 | 1 |
| 踏切: 狭軌×運河・水（どれか） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 狭軌×道路（どれか） | 2 | 2 | 2 | 3 | 3 |
| 踏切: 狭軌×道路（コンクリート） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 狭軌×道路（街どうし） | **無** | **無** | **無** | 1 | 1 |
| 踏切: 狭軌×道路（街の道・石畳） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 線路×運河・水 | 1 | 1 | 1 | 1 | 1 |
| 踏切: 線路×運河・水（どれか） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 道路×線路（どれか） | 2 | 2 | 2 | 3 | 3 |
| 踏切: 道路×線路（コンクリート） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 道路×線路（街どうし） | **無** | **無** | **無** | 1 | 1 |
| 踏切: 道路×線路（街の道・石畳） | 1 | 1 | 1 | 1 | 1 |
| 踏切: 道路×運河・水（どれか） | 1 | 1 | 1 | 2 | 2 |
| 踏切: 道路×運河・水（街どうし） | **無** | **無** | **無** | 1 | 1 |
| 踏切: 道路×運河・水（街の道・石畳） | 1 | 1 | 1 | 1 | 1 |
| 運河・水: トンネル | 1 | 1 | 1 | 1 | 1 |
| 運河・水: 橋 | 1 | 1 | 1 | 1 | 1 |
| 運河・水: 港 | 7 | 7 | 7 | 7 | 9 |
| 運河・水: 車庫 | 1 | 1 | 1 | 1 | 1 |
| 運河・水: 道・線路 | 1 | 1 | 1 | 1 | 1 |
| 運河・水: 駅・埠頭 | 1 | 1 | 1 | 1 | 1 |
| 運河・水: 高架 | 1 | 1 | 1 | 1 | 1 |
| 道路: トンネル | **無** | **無** | **無** | 1 | 1 |
| 道路: 信号機 | **無** | **無** | 1 | 1 | 1 |
| 道路: 旅客駅 | 2 | 2 | 2 | 2 | 2 |
| 道路: 標識 | 4 | 4 | 4 | 4 | 4 |
| 道路: 橋 | 1 | 1 | 1 | 2 | 2 |
| 道路: 貨物駅 | 1 | 1 | 1 | 1 | 1 |
| 道路: 車庫 | 1 | 1 | 1 | 1 | 1 |
| 道路: 道・線路 | 4 | 4 | 4 | 5 | 5 |
| 道路: 高架 | **無** | **無** | **無** | 1 | 1 |

## 進捗管理の決定（2026-12-31）

- 石の道路橋は引退を外し、維持費を 1300 から 2200 にする。
- 年の変更は案のとおりまとめて入れる。鉄道の橋は 1930 年まで 80km/h の鉄橋だけになるが、1930 年より前の機関車は 55km/h の 1 種類だけなので、遅くなる列車は無い（dat で確かめた）。
- 踏切の古い姿、狭軌・広軌の腕木式信号、横断歩道の絵の直しは別の issue。踏切と色灯の年は、その絵と同じ PR で変える。

## 3. 石の道路橋の引退

本体（`origin/OTRP-KUTAv6`、5826c4586）の読み。実行はしていない。

- 橋は `bauer/brueckenbauer.cc:82` の `find_bridge` が選ぶ。指定の速さ以上の橋があれば、その中で維持費が最小の物。無ければ最速の物。長さ・高さは見ない。
- 地図を作るときの街どうしの道は、指定の速さに 15 を渡す（`simworld.cc:919`）。石の橋（40）も候補になる。街の川渡し（`simcity.cc:4494`）と AI は道の速さを渡す。
- 石の橋を外せる dat の値は、維持費だけ（速さを 15 未満にする手は、橋の性能が変わる）。
- **案**: 引退を外し、石の橋の維持費を 1300 から 2200（月 44。今の 120 の橋は 2100 で月 42）にする。1930 年からは、橋は 120 の橋が選ばれる。1900〜1929 年は道路の橋が石の橋だけなので、選び方は変わらず、維持費だけが月 26 から 44 に上がる。年代設定を切った地図でも、120 の橋が選ばれるようになる（今は石の橋）。
- 代わりの案: 引退 1930 を残す（値を何も変えない）。
- 引退を外すだけ（維持費を変えない）だと、1930 年より後の新しい地図で、120 の街どうしの道が橋の上だけ 40 になる。

## 4. 前の保存データと AI

本体の読み。ゲームで確かめた範囲は 5 章。

- 道・線路・橋は名前で読み込み、年を見ない。置いてある物は残る。
- 踏切は読み込みと道の付け替えのたびに、今の年と速さで選び直す（`obj/crossing.cc:151`・`:186`）。同じ速さの物が 2 つあると、名前が後ろの物になる（`dataobj/crossing_logic.cc:209-287`）。古い姿の踏切を足すときは、名前を今の物より前に並ぶ物にし、今の踏切の登場を 1950 にすれば、引退年なしで 1950 年から今の姿になる。置いてある古い踏切は、1950 年より後の読み込みで今の姿に変わる。
- **踏切の登場年は、交わる道と線路より後にしない。** 街が線路を横切る道を敷くとき、その年の踏切が無いと本体が止まる（`boden/grund.cc:2354-2356`）。今の案は踏切の年を変えない。
- **架線は、電気機関車より後にしない。** AI が架線の無い年に電気機関車を選ぶと落ちうる（`player/ai_goods.cc` の読み）。案は両方 1930。
- AI の旅客の会社は、駅が無いと落ちうる（`player/ai_passenger.cc` の読み）。案は道路の停留所を変えない。空港の駅を 1930 にしても、飛行機は 1930 年からなので、AI が空港を建てる年に駅はある見込み。
- 地図を作るときの開始年は、市役所と最も古い道の登場年で決まる（`simworld.cc:852-861`）。案は道の登場年を変えないので、影響しない。
- `config/simuconf.tab` の街の道・街どうしの道の年は、案では変えなくてよい。

## 5. ゲームで確かめたこと（2026-12-31、値を変えた後）

本体は、手元の検証環境（OTRP v64_3）と、OTRP-KUTAv6 の写しの `simmain.cc` を環境変数の指定で地図を作るように直して組んだ物（確かめだけに使い、コミットしていない）。

- **新しい地図（a）**: 256×256・街 16。1900 年と 1930 年の各 3 種で作り、どれも止まらなかった。1930 年は種 1〜5 で、橋の下の道を数え直した。街どうしの道路（`pak256_road_inter`）の橋は 120km/h の橋（架かった地図は 5 枚中 2 枚）。石の橋は街の道路の下だけにあった。街が過去の年に架けた分と読める（[#1512 の記録](2026-12-29_slow-road-bridge.md)）。
- **作れる物（b）**: インフラの 230 個の登場年・引退年が 2 章の案と同じ。1900・1929・1930 年の 1 月に、作れる・作れないの食い違いは無かった。空港・滑走路・旅客機・線路の架線・電気機関車は、どれも 1930 年 1 月から。
- **AI の会社（c）**: 256×256・街 12 に貨物と旅客の AI を 1 社ずつ置き、1900 年から 5 年、1930 年から 6 年進めて、止まらなかった。どちらの年も使ったのは道路の車両だけで、線路・空港・架線は作らなかった。
- **前の版の保存データ（d）**: 変更前の pak で 1900 年の地図に、空港（大型を含む）・モノレール・コンクリート橋 2 種・架線 3 種・広軌の車庫・道路の信号機・照明の飾り 2 種などを置いて保存した。今の pak で読み、2 か月進めても、種類と数が同じだった。
- **初期マップと道具の場面（e）**: `demo/demo.sve` は 1930 年で年代設定が無効。置いた物を失わず、道具にも影響しない。`tools/` で開始年を指定するのは街の育ちの数え方（`town_mix.py` の `era1900`）だけで、インフラを置かない。

## 6. 見ていないこと

引いた: 上の c（AI が線路・空港を作った場面は無い）、`player/ai_goods.cc`・`ai_passenger.cc` の読み

- AI の会社が線路や空港を作る場面は、ゲームで出ていない（1930 年より後の線路の橋と架線の選び方は、本体の読みだけ）。
- 引退を外すだけ（維持費を変えない）だと、1930 年より後の新しい地図で、120 の街どうしの道が橋の上だけ 40 になる（この形は試していない）。
- 初期マップは、ゲームで読み込んで年と年代設定を見ただけで、画面は見ていない。
