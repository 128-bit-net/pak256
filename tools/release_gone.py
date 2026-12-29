"""版で消える物の場面（tools/release_check.py の --gone の段。docs/game-check.md の「版を出すときの確かめ」）。MIT License。

物の名前を受けて、前の版で置いて保存し（place）、各版で読んで、置いた升に残っている物と、車庫に入れた編成を出せるかを読む（check）。
置けるのは、車庫（水の車庫を除く。飛行機の格納庫は air.nut の空港に建てる）・停留所・道路と線路の道・車両（水を除く）・それ以外の建物。
種類は、前の版のゲームの中の一覧から見分ける。車庫と車両は、予定表を付けた編成を車庫に入れたまま（出さずに）保存する。
"""
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VC = os.path.join(HERE, "vehicle_check")

# wt の数値（本体の waytype_t）ごとの、車庫の車両を走らせる線。(Squirrel の名前, 道, 車庫, 停留所)
LAND = {
    1: ("wt_road", "pak256_road_city", "pak256_road_depot", "pak256_bus_stop"),
    2: ("wt_rail", "pak256_rail", "pak256_rail_depot", "pak256_train_station"),
    5: ("wt_monorail", "pak256_monorail_track", "pak256_monorail_depot", "pak256_monorail_station"),
    6: ("wt_maglev", "pak256_wide_rail", "pak256_wide_rail_depot", "pak256_wide_train_station"),
    8: ("wt_narrowgauge", "pak256_narrow_rail", "pak256_narrow_rail_depot", "pak256_narrow_train_station"),
    7: ("wt_tram", "pak256_tram_track", "pak256_tram_depot", "pak256_tram_stop"),
}
AIR_WT = 16
AIR = {"AX": 60, "AY": 360, "BX": 150, "BY": 360, "LEN": 18}  # land の場面の空港と同じ置き場
AIR_STEP = 20  # 2 つ目以降の空港は、南へずらす
HANGAR, PLANE = "pak256_hangar", "pak256_airliner"
CATENARY = {2: "pak256_rail_catenary", 6: "pak256_wide_catenary", 7: "pak256_tram_catenary", 8: "pak256_narrow_catenary"}  # 電気の車両を出すのに張る架線（wt ごと）
ROW_X, ROW_Y, ROW_STEP = 60, 60, 12  # 飛行機でない物は、1 つに 1 行
LINE_LEN = 14  # 道の長さ。車庫は西の端、停留所は東の端の手前

# 名前 → "depot <wt>"・"station <wt>"・"way <wt>"・"vehicle <wt>"・"building"
KIND = ('local n="{name}"; '
        # 本体の get_building_list は車庫・停留所・港で同じ一覧を返すので、get_type で分ける
        'foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) {{ if (d.get_name()!=n) continue; '
        'if (d.get_type()==building_desc_x.depot) return "depot " + d.get_waytype(); '
        'if (d.get_type()==building_desc_x.station) return "station " + d.get_waytype(); return "other " + d.get_type(); }} '
        'foreach (wt in [wt_road, wt_rail, wt_water, wt_monorail, wt_maglev, wt_tram, wt_narrowgauge, wt_air]) {{ '
        'foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name()==n) return "vehicle " + wt; '
        'foreach (st in [st_flat, st_tram]) foreach (w in way_desc_x.get_available_ways(wt, st)) if (w.get_name()==n) return "way " + wt; }} '
        'return "building"')
# 升に載っている物（種類:名前）
TILE = ('local s=""; local t=square_x({x},{y}).get_ground_tile(); '
        'foreach (o in [["building", mo_building], ["way", mo_way], ["depot_road", mo_depot_road], ["depot_rail", mo_depot_rail], '
        '["depot_air", mo_depot_air], ["depot_monorail", mo_depot_monorail], ["depot_maglev", mo_depot_maglev], '
        '["depot_narrow", mo_depot_narrowgauge], ["depot_tram", mo_depot_tram], ["tree", mo_tree]]) {{ '
        'local b=t.find_object(o[1]); if (b==null) continue; local name="?"; try {{ name=b.get_desc().get_name(); }} catch(e) {{}} '
        's += o[0] + ":" + name + " "; }} return s')
CONVOY = ('local s="none"; foreach (c in world.get_convoy_list()) if (c.id=={id}) {{ local p=c.get_pos(); local v=""; '
          'foreach (d in c.get_vehicles()) v += d.get_name() + ","; s = p.x + "," + p.y + " " + v; }} return s')


def names_of(text):
    """--gone の値（名前を , で並べた物）を並びにする。"""
    return [n.strip() for n in (text or "").split(",") if n.strip()]


def parse_kind(text):
    """KIND の答えを (種類, wt の数値 か None) にする。"""
    kind, *rest = text.split()
    return kind, int(rest[0]) if rest else None


def layout(found):
    """[(名前, 種類, wt)] に置き場を決める。飛行機の物は空港、ほかは 1 つに 1 行。"""
    items, air, row = [], 0, 0
    for name, kind, wt in found:
        if kind == "other":
            raise ValueError(f"この建物の種類はまだ置けない（停留所の増築・港など）: {name}")
        if wt == AIR_WT and kind in ("depot", "vehicle"):
            items.append({"name": name, "kind": kind, "wt": wt, "x": AIR["AX"] + 11, "y": AIR["AY"] + 5 + air * AIR_STEP})
            air += 1
            continue
        if kind in ("depot", "vehicle") and wt not in LAND:
            raise ValueError(f"この車庫・車両の種類はまだ置けない（水の車庫と船は未対応）: {name}")
        if kind == "way" and wt not in LAND:
            raise ValueError(f"この道の種類はまだ置けない: {name}")
        if kind == "station" and wt not in LAND:
            raise ValueError(f"この停留所の種類はまだ置けない: {name}")
        x = ROW_X + LINE_LEN - 2 if kind == "station" else ROW_X + 4 if kind in ("way", "building") else ROW_X
        items.append({"name": name, "kind": kind, "wt": wt, "x": x, "y": ROW_Y + row * ROW_STEP})
        row += 1
    return items


def _expect(label, result):
    if not result.rstrip().endswith("ok"):
        raise RuntimeError(f"{label}: 置けなかった: {result}")


def _way(g, x0, y, x1, name):
    """(x0, y) から (x1, y) へ道を敷く。"""
    return (f'local pl=player_x(0); local e=command_x(tool_build_way).work(pl, coord3d({x0},{y},0), coord3d({x1},{y},0), "{name}"); ')


# 車庫に入れる編成（名前の並び）と、架線が要るか。名前が空なら最初の動力車。動力の無い車両には、前後の連結の条件を満たす動力車を先頭に付ける
CONSIST = ('local all=vehicle_desc_x.get_available_vehicles({wt_name}); local n="{vehicle}"; local t=null; '
           'local has=function(list, name) {{ if (list.len()==0) return true; foreach (d in list) if (d!=null && d.get_name()==name) return true; return false; }}; '
           'foreach (v in all) if (n!="" && v.get_name()==n) {{ t=v; break; }} '
           'if (n!="" && t==null) return "no vehicle"; '
           'if (t!=null && t.get_power()>0) return (t.needs_electrification() ? "1 " : "0 ") + n; '
           'foreach (h in all) {{ if (h.get_power()==0) continue; '
           'if (t==null) return (h.needs_electrification() ? "1 " : "0 ") + h.get_name(); '
           'if (has(h.get_successors(), n) && has(t.get_predecessors(), h.get_name())) '
           'return (h.needs_electrification() ? "1 " : "0 ") + h.get_name() + "," + n; }} '
           'return "no vehicle"')


def parse_consist(text):
    """CONSIST の答え（"<架線が要るか> <名前,…>"）を (架線が要るか, 名前の並び) にする。"""
    flag, _, names = text.strip().partition(" ")
    if flag not in ("0", "1") or not names:
        raise RuntimeError(f"車庫に入れる車両を決められなかった: {text}")
    return flag == "1", names.split(",")


def _consist(g, wt, vehicle):
    name = LAND[wt][0] if wt in LAND else "wt_air"
    return parse_consist(g.sq(CONSIST.format(wt_name=name, vehicle=vehicle or ""), timeout=60))


def _park(g, x, y, wt, names):
    """車庫 (x, y) に names の編成を入れ、予定表を付ける。出さない。編成の番号を返す。"""
    wt_name = LAND[wt][0] if wt in LAND else "wt_air"
    if wt == AIR_WT:
        stops = [(AIR["AX"] + 6, y), (AIR["BX"] + 6, y)]
    else:
        stops = [(x + 4, y), (x + LINE_LEN - 1, y)]
    entries = ", ".join(f"schedule_entry_x(coord3d({a},{b},0),0,0)" for a, b in stops)
    quoted = ", ".join(f'"{n}"' for n in names)
    result = g.sq(f'local pl=player_x(0); local depot=depot_x({x},{y},0); local cnv=null; '
                  f'foreach (name in [{quoted}]) {{ local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles({wt_name})) if (v.get_name()==name) veh=v; '
                  'if (veh==null) return "no vehicle " + name; depot.append_vehicle(pl, cnv==null ? convoy_x(0) : cnv, veh); '
                  'if (cnv==null) { local list=depot.get_convoy_list(); cnv=list[list.len()-1]; } } '
                  f'cnv.change_schedule(pl, schedule_x({wt_name}, [{entries}])); return "" + cnv.id', timeout=60)
    if not result.strip().isdigit():
        raise RuntimeError(f"車庫に編成を入れられなかった（{names}）: {result}")
    return int(result)


def _place_air(g, item, air_index):
    """空港 2 つと往復する機を air.nut で置き、A の格納庫に予定表を付けた機を 1 つ残す。"""
    dy = air_index * AIR_STEP
    hangar = item["name"] if item["kind"] == "depot" else HANGAR
    head = (f'AX <- {AIR["AX"]}; AY <- {AIR["AY"] + dy}; BX <- {AIR["BX"]}; BY <- {AIR["BY"] + dy}; LEN <- {AIR["LEN"]}; '
            f'HANGAR <- "{hangar}";\n')
    _expect(item["name"], g.sq_file(os.path.join(VC, "air.nut"), head=head, timeout=120))
    _electric, names = _consist(g, AIR_WT, item["name"] if item["kind"] == "vehicle" else PLANE)
    return _park(g, item["x"], item["y"], AIR_WT, names)


def _place_land(g, item):
    x, y, wt, kind, name = item["x"], item["y"], item["wt"], item["kind"], item["name"]
    if kind == "building":
        _expect(name, g.sq(f'local e=command_x(tool_add_city).work(player_x(1), coord3d({x},{y - 4},0)); '
                           f'local r=command_x(tool_build_house).work(player_x(1), coord3d({x},{y},0), "00{name}"); '
                           'return r==null ? "ok" : "house: " + r', player_nr=1, timeout=60))
        return None
    _wt_name, way, depot, stop = LAND[wt]
    if kind == "way":
        _expect(name, g.sq(_way(g, x - 4, y, x + 4, name) + 'return e==null ? "ok" : e', timeout=60))
        return None
    if kind == "station":
        _expect(name, g.sq(_way(g, ROW_X, y, ROW_X + LINE_LEN, way) +
                           f'local r=command_x(tool_build_station).work(pl, coord3d({x},{y},0), "{name}"); return r==null ? "ok" : r', timeout=60))
        return None
    # 車庫と車両: 道と、車庫、停留所 2 つ
    depot_name = name if kind == "depot" else depot
    electric, consist = _consist(g, wt, name if kind == "vehicle" else None)
    if electric and wt not in CATENARY:
        raise ValueError(f"電気の車両を出す架線が無い種類: {name}")
    code = _way(g, x, y, x + LINE_LEN, way)
    code += (f'local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="{depot_name}") desc=d; '
             f'local r=command_x.build_depot(pl, coord3d({x},{y},0), desc); if (r!=null) return "depot: " + r; '
             f'foreach (sx in [{x + 4}, {x + LINE_LEN - 1}]) {{ local q=command_x(tool_build_station).work(pl, coord3d(sx,{y},0), "{stop}"); '
             'if (q!=null) return "stop: " + q; } ')
    if electric:
        code += (f'local w=command_x.build_wayobj(pl, coord3d({x},{y},0), coord3d({x + LINE_LEN},{y},0), wayobj_desc_x("{CATENARY.get(wt)}")); '
                 'if (w!=null) return "catenary: " + w; ')
    code += 'return "ok"'
    _expect(name, g.sq(code, timeout=60))
    g.settle(5)
    return _park(g, x, y, wt, consist)


def place(g, names, shot):
    """names の物を置いて撮る。置いた物の表（場所・種類・車庫に入れた編成の番号）を返す。shot(i) は i 番目の絵の場所。"""
    found = [(n, *parse_kind(g.sq(KIND.format(name=n), timeout=60))) for n in names]
    items = layout(found)
    air = 0
    for item in items:
        if item["wt"] == AIR_WT and item["kind"] in ("depot", "vehicle"):
            item["convoy"] = _place_air(g, item, air)
            air += 1
        else:
            item["convoy"] = _place_land(g, item)
        print(f"[gone] 置いた: {item}", flush=True)
    g.settle(20)
    for i, item in enumerate(items):
        item["tile"] = g.sq(TILE.format(**item)).strip()
        if item["convoy"] is not None:
            item["placed_convoy"] = g.sq(CONVOY.format(id=item["convoy"])).strip()
        g.capture_at(shot(i), item["x"], item["y"], 4)
    return items


def check(g, items, shot):
    """読み込んだ後に、置いた升の物と、車庫の編成を読み、出せるか（位置が変わるか）を見る。名前ごとの結果の並びを返す。

    編成は全部出してから 1 回だけ走らせる（1 つずつ走らせると、物の数だけ段が延びる）。"""
    results, waiting = [], []
    for i, item in enumerate(items):
        row = {"name": item["name"], "kind": item["kind"], "tile": g.sq(TILE.format(**item)).strip()}
        g.capture_at(shot(i), item["x"], item["y"], 4)
        if item["convoy"] is not None:
            query = CONVOY.format(id=item["convoy"])
            row["convoy"] = g.sq(query).strip()
            start = row["convoy"].split(" ")[0]
            row["start"] = g.sq(f'try {{ local d=depot_x({item["x"]},{item["y"]},0); foreach (c in d.get_convoy_list()) '
                                f'if (c.id=={item["convoy"]}) {{ d.start_convoy(player_x(0), c); return "ok"; }} return "not in depot"; }} '
                                'catch(e) { return "catch: " + e }', timeout=60).strip()
            waiting.append((row, query, start))
        results.append(row)
    seen = [set() for _ in waiting]
    if waiting:
        g.sq("debug.set_game_speed(16); return 1")
        for _ in range(6):
            time.sleep(5)
            for positions, (_row, query, _start) in zip(seen, waiting):
                positions.add(g.sq(query).split(" ")[0])
        g.sq("debug.set_game_speed(1); return 1")
    for positions, (row, _query, start) in zip(seen, waiting):
        row["moved"] = bool(positions - {start, "none"})
    for row in results:
        print(f"[gone] {row}", flush=True)
    return results


def compare(prev_items, prev_rows, new_rows):
    """前の版で読んだ結果と確かめる版で読んだ結果を、名前ごとの行にする。"""
    lines = []
    for item, a, b in zip(prev_items, prev_rows, new_rows):
        lines.append(f"  {item['name']}（{item['kind']}）")
        lines.append(f"    置いた升: 置いた直後 [{item['tile']}] / 前で読む [{a['tile']}] / 今で読む [{b['tile']}]")
        if item["convoy"] is not None:
            lines.append(f"    車庫の編成: 前 [{a['convoy']}] 出す={a['start']} 動いた={a['moved']} / "
                         f"今 [{b['convoy']}] 出す={b['start']} 動いた={b['moved']}")
    return lines
