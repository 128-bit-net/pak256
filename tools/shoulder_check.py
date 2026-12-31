"""大型の路肩の道具（tool/large_shoulder。#1632）を、ゲームで場面ごとに流して確かめる（MIT）。

    python -X utf8 tools/shoulder_check.py --env <検証環境> --port 47800 straight-0 bend-0

場面の名前は shoulder_scenes.all_scenes() と cut・corner・obstacle・air・rotate（省くと全部。rotate は地図を回すので最後。air は 2 分ほど。ほかの場面と同じ地図の 200〜310,100 を使うので 1 つだけで流す）。場面ごとに、大型の誘導路と滑走路を引き、道具を 2 回流して形を
shoulder_scenes の表と比べ、費用を読み、Ctrl で外して路肩が残らないこと、誘導路と滑走路のつながりが変わらないことを確かめる。
--shot <フォルダ> を付けると、場面ごとに敷いた後の画面を撮る。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
import shoulder_scenes as ss  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tool", "large_shoulder", "tool.nut")
CROSSING = "pak256_runway_large_crossing"
SPAN = 18  # 場面が入る升の四方（中心から -9〜8。一番広い場面は斜め）
COST = {"runway": 1750, "runway_shoulder": 200, "taxiway_shoulder": 100}  # 1 升の建設費（クレジット）
STEPS = ((1, 0, -1), (2, 1, 0), (4, 0, 1), (8, -1, 0))  # 向きの 1 ビットと、その隣の升


def find_origin(g):
    """地面が平らで何も無い SPAN 四方を、西北から南へ、次に東へ探す（敷いた場面の所は空き地でないので飛ばされる）。"""
    code = (f"for(local ox=40; ox<480; ox+={SPAN}) for(local oy=40; oy<470; oy+={SPAN}) {{ local ok=true; "
            f"for(local x=ox; x<ox+{SPAN} && ok; x++) for(local y=oy; y<oy+{SPAN} && ok; y++) {{ "
            "local t=square_x(x,y).get_ground_tile(); "
            "if (t.z!=0 || t.get_slope()!=0 || t.is_water() || t.has_ways() || t.find_object(mo_building)!=null) ok=false } "
            "if (ok) return ox+\",\"+oy } return \"none\"")
    r = g.sq(code, timeout=60)
    if r == "none":
        raise RuntimeError("空き地が無い")
    return tuple(map(int, r.split(",")))


def dump(g, ox, oy):
    """場面の四方の飛行機の道を {(x, y): (名前, 向き)}（x・y は場面の中の座標）で返す。"""
    r = g.sq(f"local s=\"\"; for(local x={ox}; x<{ox + SPAN}; x++) for(local y={oy}; y<{oy + SPAN}; y++) {{ "
             "local t=square_x(x,y).get_ground_tile(), w=t.get_way(wt_air); "
             "if (w) s+=x+\",\"+y+\",\"+w.get_desc().get_name()+\",\"+w.get_dirs()+\",\"+(t.has_two_ways()?1:0)+\";\" } return s", timeout=60)
    out = {}
    for item in r.split(";"):
        if not item:
            continue
        x, y, name, dirs, two = item.split(",")
        out[(int(x) - ox - SPAN // 2, int(y) - oy - SPAN // 2)] = (name, int(dirs), int(two))
    return out


def lay(g, ox, oy, core):
    cx, cy = ox + SPAN // 2, oy + SPAN // 2
    for way, x1, y1, x2, y2 in core:
        if way == ss.REMOVE:
            for x in range(min(x1, x2), max(x1, x2) + 1):
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    r = g.sq(f"local p = coord3d({cx + x},{cy + y},0); return command_x(tool_remove_way).work(player_x(0), p, p, \"\" + wt_air)")
                    if r not in ("None", ""):
                        raise RuntimeError(f"core を撤去できない {x},{y}: {r}")
            continue
        r = g.sq(f"return command_x(tool_build_way).work(player_x(0), coord3d({cx + x1},{cy + y1},0), "
                 f"coord3d({cx + x2},{cy + y2},0), \"{way}\")")
        if r not in ("None", ""):  # 空の戻りは、滑走路の升から引くとき。敷けたかは後の表で見る
            raise RuntimeError(f"core を敷けない {way} {x1},{y1}-{x2},{y2}: {r}")


def run_tool(g, head, x, y, keys):
    r = g.sq(head + f"\nreturn work(player_x(0), coord3d({x},{y},0), {keys})", timeout=120)
    return r


def spent(g):
    # 月が替わると今月の値は次の欄へ移るので、全部の欄の和で読む
    return int(float(g.sq("local s = 0; foreach (v in player_x(0).get_construction()) s += v; return s")))


def frame(sc, cx, cy):
    """場面の全体（路肩を含む）が画面に入る撮り方。戻りは (中心の x, y, 拡大の番号)。"""
    xs = [v for c in sc["core"] for v in (c[1], c[3])]
    ys = [v for c in sc["core"] for v in (c[2], c[4])]
    # 斜めの見下ろしでは、横の幅は (x の升数 + y の升数) × 128、高さはその半分（等倍）
    tiles = max(xs) - min(xs) + max(ys) - min(ys) + 6
    zoom = next((z for z, r in ((3, 1.0), (4, 0.75)) if tiles * 128 * r < 1500), 5)
    return cx + (min(xs) + max(xs)) // 2, cy + (min(ys) + max(ys)) // 2, zoom


def check(g, head, name, kind, n, shot_dir, fails):
    sc = ss.scene(kind, n)
    ox, oy = find_origin(g)
    lay(g, ox, oy, sc["core"])
    cx, cy = ox + SPAN // 2, oy + SPAN // 2
    before = dump(g, ox, oy)
    x1, y1 = sc["click"]

    def bad(msg):
        fails.append(f"{name}: {msg}")
        print(f"  NG {msg}", flush=True)

    c0 = spent(g)
    r1 = run_tool(g, head, cx + x1, cy + y1, 0)
    c1 = spent(g)
    first = dump(g, ox, oy)
    print(f"[{name}] 原点 {ox},{oy} 1 回目: {r1!r} 費用 {c0 - c1}", flush=True)
    if shot_dir:
        g.settle(3)
        g.capture_at(os.path.join(shot_dir, f"{name}.png"), *frame(sc, cx, cy))
    last = next(c for c in reversed(sc["core"]) if c[0] != ss.REMOVE)
    r2 = run_tool(g, head, cx + last[3], cy + last[4], 0)
    c2 = spent(g)
    second = dump(g, ox, oy)
    if second != first:
        bad("2 回目で形が変わる: " + str({k: (first.get(k), second.get(k)) for k in set(first) | set(second) if first.get(k) != second.get(k)}))
    if c2 != c1:
        bad(f"2 回目で費用がかかる: {c1 - c2} / {r2!r}")
    for k, (nm, dirs, two) in first.items():
        if two:
            bad(f"{k} に道が 2 本")
        # 滑走路の十字の中央とその四方は、道具が交差の中央の物に替える
        same = ss.R if kind in ("rcross", "rshort") and nm == CROSSING else nm
        if k in before and before[k][:2] != (same, dirs):
            bad(f"誘導路・滑走路が変わった {k}: {before[k]} -> {(nm, dirs)}")
    crossing = {k for k, v in first.items() if v[0] == CROSSING}
    if crossing != ({(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)} if kind in ("rcross", "rshort") else set()):
        bad(f"交差の中央の物の升が違う: {sorted(crossing)}")
    if sc["expect"] is not None:
        shoulders = {k: v for k, v in first.items() if k not in before}
        for k, (names, dirs) in sc["expect"].items():
            got = shoulders.get(k)
            if got is None:
                bad(f"{k} に路肩が無い（{sorted(names)} {dirs}）")
            elif got[0] not in names or got[1] != dirs:
                bad(f"{k} が違う: {got[:2]}（表は {sorted(names)} {dirs}）")
        for k, v in shoulders.items():
            if k not in sc["expect"]:
                bad(f"表に無い路肩 {k}: {v[:2]}")
        want = sum(COST["runway_shoulder" if any("runway" in n for n in names) else "taxiway_shoulder"]
                   for names, _ in sc["expect"].values())
        # 誘導路の内の隅は 2 列のそれぞれが引く。2 列の物が違うと、手で敷くのと同じく 2 回分かかる
        for (x, y), (names, dirs) in sc["expect"].items():
            if len(names) == 2:
                sides = [sc["expect"][(x + dx, y + dy)][0] for d, dx, dy in STEPS if dirs & d and (x + dx, y + dy) in sc["expect"]]
                want += COST["taxiway_shoulder"] * (len(set().union(*sides)) > 1)
        # 交差の中央の物を重ねる費用（大型の滑走路 5 升）
        want += len(crossing) * COST["runway"]
        if c0 - c1 != want:
            bad(f"費用 {c0 - c1}（手で敷くと {want}）")
    r3 = run_tool(g, head, cx + x1, cy + y1, 2)
    if kind == "rtee" and "T junctions" not in r1:
        bad(f"丁字の知らせが無い: {r1!r}")
    after = dump(g, ox, oy)
    if after != before:
        bad(f"Ctrl の後が敷く前と違う（{r3!r}）: " + str({k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}))


# ほかの物の脇。東西の大型の誘導路の脇の升に、道路・建物・坂・ほかの会社の路肩を置く（座標は場面の中心から）
SIDE = [(x, y) for x in range(-5, 6) for y in (-1, 1)]
ROAD = ((-4, -1), (-4, -3))
THEIRS = ((-2, 1), (-1, 1))
HOUSE = (1, -1)
RAISE = (4, -1)  # この点を上げると、(3,-1)・(4,-1) とその北が坂になる
BLOCKED = {(-4, -1), (-2, 1), (-1, 1), (1, -1), (3, -1), (4, -1)}
ALONE = {(-5, -1), (2, -1), (5, -1)}  # 両隣が敷けない 1 升


def objects(g, cx, cy):
    """路肩のほかに見る物。脇の升の建物・坂と、道路の向き・持ち主。"""
    return g.sq(f"local s=\"\"; for(local x={cx - 6}; x<={cx + 6}; x++) for(local y={cy - 3}; y<={cy + 3}; y++) {{ "
                "local t=square_x(x,y).get_ground_tile(), r=t.get_way(wt_road); "
                "s+=t.z+\"/\"+t.get_slope()+(t.find_object(mo_building)!=null?\"B\":\"\")+(r?\"R\"+r.get_dirs():\"\")+\" \" } return s", timeout=60)


def check_corner(g, head, fails):
    """十字の隅の隣に道路があるとき、隅を戻した後の敷き直しに費用がかからないこと（4 隅 × 隣 2 つ）。"""
    road = g.sq("foreach (w in way_desc_x.get_available_ways(wt_road, st_flat)) return w.get_name()")
    cash = "return player_x(0).get_construction()[0]"
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        for along_x in (True, False):
            ox, oy = find_origin(g)
            cx, cy = ox + SPAN // 2, oy + SPAN // 2
            lay(g, ox, oy, [("pak256_runway_large", 0, -4, 0, 4), ("pak256_runway_large", -4, 0, 4, 0)])
            a = (2 * sx, sy) if along_x else (sx, 2 * sy)
            b = (a[0], a[1] + 2 * sy) if along_x else (a[0] + 2 * sx, a[1])
            r = g.sq(f"return command_x(tool_build_way).work(player_x(0), coord3d({cx + a[0]},{cy + a[1]},0), coord3d({cx + b[0]},{cy + b[1]},0), \"{road}\")")
            if r != "None":
                raise RuntimeError(f"道路を敷けない {a}: {r}")
            run_tool(g, head, cx, cy, 0)
            first, before = dump(g, ox, oy), g.sq(cash)
            run_tool(g, head, cx, cy, 0)
            cost = int(g.sq(cash)) - int(before)
            if cost != 0 or dump(g, ox, oy) != first:
                fails.append(f"corner {a}: 敷き直しで費用 {cost}")
                print(f"  NG corner {a}: 敷き直しで費用 {cost}", flush=True)
            else:
                print(f"[corner] {a} 敷き直しの費用 0", flush=True)


def check_obstacle(g, head, shot_dir, fails):
    ox, oy = find_origin(g)
    cx, cy = ox + SPAN // 2, oy + SPAN // 2

    def at(p):
        return f"coord3d({cx + p[0]},{cy + p[1]},0)"

    def bad(msg):
        fails.append(f"obstacle: {msg}")
        print(f"  NG {msg}", flush=True)

    def build(player, way, a, b):
        r = g.sq(f"return command_x(tool_build_way).work(player_x({player}), {at(a)}, {at(b)}, \"{way}\")", player_nr=player)
        if r != "None":
            raise RuntimeError(f"敷けない {way} {a}-{b}: {r}")

    road = g.sq("foreach (w in way_desc_x.get_available_ways(wt_road, st_flat)) return w.get_name()")
    lay(g, ox, oy, [("pak256_taxiway_large", -5, 0, 5, 0)])
    build(0, road, *ROAD)
    build(1, "pak256_taxiway_shoulder_se", *THEIRS)
    # 建物を置くには街が要る（街の中心は場面の外）
    r = g.sq(f"return command_x(tool_add_city).work(player_x(1), {at((0, 12))})", player_nr=1)
    if r not in ("", "None"):
        raise RuntimeError(f"街を置けない: {r}")
    r = g.sq(f"return command_x(tool_build_house).work(player_x(1), {at(HOUSE)}, \"00pak256_apartment\")", player_nr=1)
    if r not in ("", "None"):
        raise RuntimeError(f"建物を置けない: {r}")
    r = g.sq(f"return command_x.grid_raise(player_x(1), {at(RAISE)})", player_nr=1)
    if r != "None":
        raise RuntimeError(f"地面を上げられない: {r}")
    before, things = dump(g, ox, oy), objects(g, cx, cy)
    if things.count("B") != 1:
        raise RuntimeError("建物が場面に無い: " + things)
    msg = run_tool(g, head, cx, cy, 0)
    first = dump(g, ox, oy)
    print(f"[obstacle] 原点 {ox},{oy}: {msg!r}", flush=True)
    if shot_dir:
        g.settle(3)
        g.capture_at(os.path.join(shot_dir, "obstacle.png"), cx, cy)
    if objects(g, cx, cy) != things:
        bad("道路・建物・坂が変わった")
    for k, v in before.items():
        if first.get(k) != v:
            bad(f"元の道が変わった {k}: {v} -> {first.get(k)}")
    laid = {k for k in first if k not in before}
    want = set(SIDE) - BLOCKED - ALONE
    if laid != want:
        bad(f"敷いた升が違う: 足りない {sorted(want - laid)} 余分 {sorted(laid - want)}")
    for k in laid:
        _, dirs, two = first[k]
        for d, dx, dy in STEPS:
            if dirs & d and (k[0] + dx, k[1] + dy) not in want:
                bad(f"{k} が敷かない升へつながる（向き {dirs}）")
        if two:
            bad(f"{k} に道が 2 本")
    left = len(BLOCKED) + len(ALONE)
    if f"Skipped {left}, failed 0" not in msg:
        bad(f"知らせの数が違う（{left} 升のはず）: {msg!r}")
    if f"Isolated single tiles: {len(ALONE)}" not in msg:
        bad(f"1 升だけ残る所の知らせが無い: {msg!r}")
    run_tool(g, head, cx, cy, 2)
    if dump(g, ox, oy) != before:
        bad("Ctrl の後が敷く前と違う")
    if objects(g, cx, cy) != things:
        bad("Ctrl で道路・建物・坂が変わった")

    # ほかの会社の誘導路をクリックしても、何もしない
    build(1, "pak256_taxiway_large", (-3, 5), (3, 5))
    now = dump(g, ox, oy)
    # 敷けたことを確かめてから流す（道具の戻りが成功でも升に道が無いと、下の確かめが別の理由で落ちる）
    theirs = g.sq(f"local w=square_x({cx},{cy + 5}).get_ground_tile().get_way(wt_air); "
                  "return w==null ? \"none\" : w.get_desc().get_name()+\" \"+(w.get_owner().get_name()==player_x(1).get_name())")
    if theirs != "pak256_taxiway_large true":
        raise RuntimeError(f"ほかの会社の誘導路が敷けていない: {theirs} {sorted(k for k in now if k[1] >= 4)}")
    msg = run_tool(g, head, cx, cy + 5, 0)
    if "Not your taxiway" not in msg or dump(g, ox, oy) != now:
        bad(f"ほかの会社の誘導路を断らない: {msg!r}")
    # 停留所のある路肩は、Ctrl で外さない（撤去すると停留所ごと消える）
    run_tool(g, head, cx, cy, 0)
    stop = (-3, -1)
    r = g.station(cx + stop[0], cy + stop[1], "pak256_airport_large")
    if r not in (None, "", "None"):
        raise RuntimeError(f"停留所を置けない: {r}")
    run_tool(g, head, cx, cy, 2)
    left_over = {k for k in dump(g, ox, oy) if k not in now}
    if left_over != {stop}:
        bad(f"Ctrl の後に残るのは停留所の路肩だけのはず: {sorted(left_over)}")


# 飛行機の走り。tools/vehicle_check/air.nut の空港 2 つを大型の誘導路・滑走路で建て、道具で路肩を敷いてから 1 機を往復させる
AIR = os.path.join(ROOT, "tools", "vehicle_check", "air.nut")
AX, AY, BX, BY, LEN = 200, 100, 290, 100, 18  # 場面を並べる列（西から）と重ならない所


def check_air(g, head, shot_dir, fails):
    def bad(msg):
        fails.append(f"air: {msg}")
        print(f"  NG {msg}", flush=True)

    code = open(AIR, encoding="utf-8").read()
    for name in ("pak256_runway", "pak256_taxiway"):
        code = code.replace(f'"{name}"', f'"{name}_large"')
    r = g.sq(f'AX <- {AX}; AY <- {AY}; BX <- {BX}; BY <- {BY}; LEN <- {LEN}; HOLD <- true;\n' + code, timeout=120)
    if not r.endswith("ok"):
        raise RuntimeError(f"空港を建てられない: {r}")
    for x, y in ((AX, AY), (BX, BY)):
        msg = run_tool(g, head, x, y, 0)
        print(f"[air] 空港 {x},{y} の路肩: {msg!r}", flush=True)
    n = int(g.sq(f"local n = 0; for(local x={AX - 10}; x<{BX + 40}; x++) for(local y={AY - 10}; y<{AY + 20}; y++) {{ local w=square_x(x,y).get_ground_tile().get_way(wt_air);"
                 " if (w && w.get_desc().get_name().find(\"shoulder\") != null) n++; } return n", timeout=60))
    if n < 2 * LEN * 2:
        bad(f"路肩が少ない: {n} 升")
    g.sq(f"depot_x({AX + 11}, {AY + 5}, 0).start_all_convoys(player_x(0)); debug.set_game_speed(8); return 1")
    seen, on_shoulder, visits = 0, [], []
    for i in range(180):
        time.sleep(1)
        row = g.sq("foreach (c in world.get_convoy_list()) { local p = c.get_pos(); local t = tile_x(p.x, p.y, p.z), w = t.get_way(wt_air);"
                   " return p.x + \",\" + p.y + \",\" + p.z + \",\" + (w ? w.get_desc().get_name() : \"-\") } return \"\"")
        if not row:
            continue
        x, y, z, way = row.split(",")
        x, y = int(x), int(y)
        seen += 1
        if "shoulder" in way:
            on_shoulder.append((x, y, way))
        for label, hx, hy in (("B", BX + 6, BY + 5), ("A", AX + 6, AY + 5)):
            # 停留所は 5〜7 の 3 升
            if abs(x - hx) <= 1 and y == hy and (not visits or visits[-1] != label):
                visits.append(label)
        if shot_dir and i == 20:
            g.capture_at(os.path.join(shot_dir, "air.png"), AX + 9, AY + 2)
        if "B" in visits and visits[-1] == "A" and visits.index("B") < len(visits) - 1:
            break
    print(f"[air] 読んだ回数 {seen}、停留所に着いた順 {visits}、路肩の上 {len(on_shoulder)}", flush=True)
    if on_shoulder:
        bad(f"路肩を走った: {on_shoulder[:5]}")
    if "B" not in visits or visits[-1] != "A":
        bad(f"往復しない: {visits}")


def check_cut(g, head, fails):
    """路肩を敷いた誘導路から、路肩の上を通して枝を引き、敷き直すと路肩がつながらず三差路の形になることを見る。"""
    ox, oy = find_origin(g)
    cx, cy = ox + SPAN // 2, oy + SPAN // 2
    sc = ss.scene("tee", 0)
    lay(g, ox, oy, sc["core"][:1])
    x, y = sc["core"][0][1], sc["core"][0][2]
    run_tool(g, head, cx + x, cy + y, 0)
    lay(g, ox, oy, sc["core"][1:])
    run_tool(g, head, cx + x, cy + y, 0)
    now = dump(g, ox, oy)
    wrong = [f"{k} {now.get(k, ('無し',))[:2]}（表は {sorted(names)} {dirs}）" for k, (names, dirs) in sc["expect"].items()
             if k not in now or now[k][0] not in names or now[k][1] != dirs or now[k][2]]
    wrong += [f"枝の脇の路肩がつながり直していない {k} {v[:2]}" for k, v in now.items() if k == (1, 1) and v[1] != sc["expect"][(1, 1)][1]]
    print(f"[cut] 原点 {ox},{oy}: 表と違う {len(wrong)}", flush=True)
    if wrong:
        fails.append(f"cut: {wrong[:4]}")
        print(f"  NG {wrong[:4]}", flush=True)


ROTATE_BUTTON = (1519, 23)  # 上の道具の帯の「地図を回す」（画面 1600x900）


def rotation(g):
    x, y = map(int, g.sq("return coord_to_string(coord(0,0))").split(","))
    return (0 if y == 0 else 3) if x == 0 else (1 if y == 0 else 2)


def check_rotate(g, head, shot_dir, fails):
    """回転 0 で敷いた場面を、地図を 1 回ずつ回して敷き直し、名前と向きが画面の側の表と合うことを見る（#1493）。"""
    scenes = []
    for name, kind, n in ss.all_scenes():
        if kind == "diag":
            continue
        ox, oy = find_origin(g)
        sc = ss.scene(kind, n)
        lay(g, ox, oy, sc["core"])
        cx, cy = ox + SPAN // 2, oy + SPAN // 2
        mid = frame(sc, cx, cy)
        scenes.append((name, kind, n, ox, oy, (cx + sc["click"][0], cy + sc["click"][1]), mid))
        run_tool(g, head, *scenes[-1][5], 0)

    def shot(name, mid):
        if shot_dir:
            g.settle(2)
            g.capture_at(os.path.join(shot_dir, f"{name}.png"), *mid)

    for view in range(4):
        if view:
            g.sq(f"gui.close_all_windows(); gui.click({ROTATE_BUTTON[0]}, {ROTATE_BUTTON[1]}); return 1")
            time.sleep(2)
        if rotation(g) != view:
            raise RuntimeError(f"地図が回っていない: {rotation(g)} != {view}")
        for name, kind, n, ox, oy, click, mid in scenes:
            old = dump(g, ox, oy)
            if view:
                shot(f"rot{view}_{name}_keep", mid)
                run_tool(g, head, *click, 0)
            now = dump(g, ox, oy)
            shot(f"rot{view}_{name}", mid)
            expect = ss.scene(kind, n, view)["expect"]
            wrong = [f"{k} {now.get(k, ('無し',))[:2]}（表は {sorted(names)} {dirs}）" for k, (names, dirs) in expect.items()
                     if k not in now or now[k][0] not in names or now[k][1] != dirs or now[k][2]]
            changed = sum(1 for k in set(old) | set(now) if old.get(k) != now.get(k))
            print(f"[rotate] {view} {name}: 敷き直しで替わった升 {changed}、表と違う升 {len(wrong)}", flush=True)
            if wrong:
                fails.append(f"rot{view} {name}: {wrong[:4]}")
                print(f"  NG {wrong[:4]}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"))
    ap.add_argument("--save", default="flat_1024_left_3")
    ap.add_argument("--port", type=int, default=47800)
    ap.add_argument("--shot", help="場面ごとの画面を撮るフォルダ")
    ap.add_argument("--drive", default="right", choices=["right", "left"])
    ap.add_argument("scenes", nargs="*")
    args = ap.parse_args()
    head = open(TOOL, encoding="utf-8").read()
    want = [s for s in ss.all_scenes() + [("cut", None, 0), ("corner", None, 0), ("obstacle", None, 0), ("air", None, 1), ("rotate", None, 2)] if not args.scenes or s[0] in args.scenes]
    shot = args.shot and game.host_path(args.shot)
    if shot:
        os.makedirs(shot, exist_ok=True)
    fails = []
    with game.Game(args.env, args.save, args.port, drive=args.drive) as g:
        for name, kind, n in want:
            if name == "rotate":
                check_rotate(g, head, shot, fails)
            elif name == "cut":
                check_cut(g, head, fails)
            elif name == "corner":
                check_corner(g, head, fails)
            elif name == "air":
                check_air(g, head, shot, fails)
            elif kind is None:
                check_obstacle(g, head, shot, fails)
            else:
                check(g, head, name, kind, n, shot, fails)
    print(f"[shoulder_check] 場面 {len(want)}、失敗 {len(fails)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
