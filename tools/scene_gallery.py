"""tools/scene_shot.py の既定の表: 物を種類ごとと、遊ぶ場面ごとに並べる（#1033）。MIT License。

座標は flat_1024_left_3 の温帯の側（--snow は道具が降雪の台地へずらす）。物を足したら、その種類の場面に足す。
"""

SCENES = []


def scene(name, group, label, at, ops, **kw):
    SCENES.append({"name": name, "group": group, "label": label, "at": at, "ops": ops, **kw})


# ---- 駅と停留所 ----
for name, label, y, way, stops in (
        ("st_rail", "標準軌の駅・貨物駅", 20, "pak256_rail", ("pak256_train_station", "pak256_freight_station")),
        ("st_narrow", "狭軌の駅・貨物駅", 30, "pak256_narrow_rail", ("pak256_narrow_train_station", "pak256_narrow_freight_station")),
        ("st_wide", "広軌の駅・貨物駅", 40, "pak256_wide_rail", ("pak256_wide_train_station", "pak256_wide_freight_station")),
        ("st_mono", "モノレールの駅", 50, "pak256_monorail_track", ("pak256_monorail_station",)),
        ("st_road", "バス停・荷役所", 60, "pak256_road_city", ("pak256_bus_stop", "pak256_truck_stop"))):
    scene(name, "stations", label, (25 if len(stops) == 1 else 27, y), [("way", 20, y, 50, y, way)]
          + [("station", 24 + 4 * i, y, stop, 3) for i, stop in enumerate(stops)], crop=(960, 560))
scene("st_tram", "stations", "路面電車の停留所", (25, 70), [
    ("way", 20, 70, 50, 70, "pak256_road_city"), ("way", 20, 70, 50, 70, "pak256_tram_track"),
    ("station", 24, 70, "pak256_tram_stop", 3)], crop=(960, 560))

# ---- 街の建物と本社 ----
HOUSES = (("house_small", "戸建て"), ("house_wide", "横長の家"), ("row_house", "長屋"), ("apartment", "集合住宅"), ("shop", "商店"),
          ("store", "百貨店"), ("office", "事務所"), ("townhall", "役場"), ("townhall_2", "役場（段 2）"), ("townhall_3", "役場（段 3）"), ("workshop", "町工場"), ("warehouse", "倉庫"),
          ("factory", "工場"))
for i, (key, label) in enumerate(HOUSES):
    x, y = 104 + 8 * (i % 4), 20 + 8 * (i // 4)
    scene(f"house_{key}", "buildings", label, (x, y), ([("city", 130, 60)] if i == 0 else [])
          + [("house", x, y, f"pak256_{key}"), ("house", x + 2, y, f"pak256_{key}")], crop=(420, 320),
          **({"needs": ("house_house_small",)} if i else {}))
for i in range(3):
    scene(f"hq_{i + 1}", "buildings", f"本社 {i + 1} 段目", (140 + 8 * i, 20), [("hq", 140 + 8 * i, 20, f"pak256_hq_{i + 1}")],
          crop=(420, 320))

# ---- 産業 ----
for i, (key, label) in enumerate((("coal_mine", "炭鉱"), ("coal_kraftwerk", "発電所"), ("forest_plantation", "植林地"),
                                  ("sawmill", "製材所"), ("furniture_factory", "家具工場"), ("furniture_store", "家具店"),
                                  ("furniture_store_1900", "家具店（1939 年まで）"))):
    x, y = 204 + 14 * (i % 3), 20 + 14 * (i // 3)
    scene(f"factory_{key}", "industry", label, (x, y), [("factory", x, y, f"pak256_{key}")], crop=(860, 640))

# ---- 車庫 ----
for i, (key, way, label) in enumerate((
        ("rail", "pak256_rail", "標準軌"), ("narrow_rail", "pak256_narrow_rail", "狭軌"), ("wide_rail", "pak256_wide_rail", "広軌"),
        ("monorail", "pak256_monorail_track", "モノレール"), ("road", "pak256_road_city", "道路"), ("tram", "pak256_tram_track", "路面電車"))):
    x, y = 204 + 6 * i, 60
    scene(f"depot_{key}", "depots", f"{label}の車庫", (x, y), [("way", x, y, x, y + 3, way), ("depot", x, y, f"pak256_{key}_depot")],
          crop=(420, 300))

# ---- 信号 ----
SEMAPHORE_SUFFIXES = ("", "_presignal", "_choosesignal", "_longblocksignal", "_prioritysignal")
OTHER_SIGNS = ("signal", "presignal", "prioritysignal", "longblocksignal", "choosesignal", "end_of_choose", "oneway")
for i, (key, way, label, names) in enumerate((
        ("sig_color", "pak256_rail", "色灯式の信号", ("rail_signal", "rail_presignal", "rail_choosesignal", "rail_longblocksignal",
                                              "rail_prioritysignal", "rail_end_of_choose", "rail_oneway")),
        ("sig_semaphore", "pak256_rail", "腕木式の信号", ("rail_semaphore", "rail_semaphore_presignal", "rail_semaphore_choosesignal",
                                                    "rail_semaphore_longblocksignal", "rail_semaphore_prioritysignal")),
        ("sig_narrow", "pak256_narrow_rail", "狭軌の信号", tuple(f"narrow_{k}" for k in OTHER_SIGNS)),
        ("sig_wide", "pak256_wide_rail", "広軌の信号", tuple(f"wide_{k}" for k in OTHER_SIGNS)),
        ("sig_monorail", "pak256_monorail_track", "モノレールの信号", tuple(f"monorail_{k}" for k in OTHER_SIGNS)),
        ("sig_tram", "pak256_tram_track", "路面電車の信号", ("tram_signal",)),
        ("sig_narrow_semaphore", "pak256_narrow_rail", "狭軌の腕木式の信号", tuple(f"narrow_semaphore{k}" for k in SEMAPHORE_SUFFIXES)),
        ("sig_wide_semaphore", "pak256_wide_rail", "広軌の腕木式の信号", tuple(f"wide_semaphore{k}" for k in SEMAPHORE_SUFFIXES)))):
    y = 76 + 4 * i
    scene(key, "signals", label, (204 + len(names) - 1, y), [("way", 200, y, 232, y, way)]
          + [("sign", 204 + 2 * n, y, f"pak256_{name}") for n, name in enumerate(names)], crop=(900, 520))

# ---- 木 ----
for i, (key, label) in enumerate((("acacia", "アカシア"), ("birch", "シラカバ"), ("cedar", "杉"), ("kapok", "カポック"), ("palm", "ヤシ"),
                                  ("pine", "松"), ("spruce", "トウヒ"), ("zelkova", "ケヤキ"))):
    x0, y0 = 104 + 7 * (i % 4), 140 + 7 * (i // 4)
    scene(f"tree_{key}", "trees", label, (x0 + 1, y0 + 1),
          [("tree", x, y, f"pak256_{key}") for y in range(y0, y0 + 4) for x in range(x0, x0 + 4) if (x + y) % 2 == 0],
          crop=(420, 320))

# ---- 遊ぶ場面 ----
MIX = ("house_small", "shop", "house_wide", "apartment", "store", "row_house", "office", "house_small", "workshop")
town = [("city", 130, 100), ("city_road", 300, 110, 330, 110, "pak256_road_city"), ("city_road", 314, 100, 314, 122, "pak256_road_city")]
town += [("house", x, y, f"pak256_{MIX[(x + 3 * y) % len(MIX)]}") for y in (108, 109, 111, 112) for x in range(306, 325)
         if x not in (314, 318)]
town += [("way", 300, 115, 330, 115, "pak256_rail"), ("station", 306, 115, "pak256_train_station", 3),
         ("station", 318, 110, "pak256_bus_stop")]
town += [("tree", x, y, "pak256_zelkova") for x, y in ((311, 114), (312, 114), (320, 114), (306, 117), (308, 117), (318, 117))]
scene("town_center", "play", "街の中心", (312, 110), town, crop=(1100, 580))
scene("town_station", "play", "駅前", (308, 115), [], crop=(1100, 580), needs=("town_center",))
scene("freight", "play", "工場と貨物線", (306, 138), [
    ("factory", 302, 137, "pak256_coal_mine"), ("factory", 307, 136, "pak256_coal_kraftwerk"),
    ("way", 298, 141, 330, 141, "pak256_rail"), ("way", 298, 143, 330, 143, "pak256_road_city"),
    ("station", 302, 141, "pak256_freight_station", 3), ("station", 309, 141, "pak256_freight_station", 3),
    ("station", 303, 143, "pak256_truck_stop"), ("depot", 330, 141, "pak256_rail_depot")], zoom=5, crop=(1200, 640))
