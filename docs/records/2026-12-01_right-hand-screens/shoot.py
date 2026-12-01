"""#226: 道路の車両・街の車・歩行者・道路の停留所と車庫・路面電車を、drive_left の 0（右側通行）と 1（左側通行）で同じ配置で撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（1 つの状態で 1 回起動する）:
    python -X utf8 docs/records/2026-12-01_right-hand-screens/shoot.py <検証環境> <ポート> <出力フォルダ> <d0|d1> [--scenes stops,overtake,...]
出力は <出力フォルダ>/<d0|d1>/<場面>_<札>.png（全画面から、飛んだタイルの周りを切り抜いた物）。場面ごとの撮った座標は標準出力と <出力フォルダ>/<d0|d1>/log.txt。
設定の窓の切り替えと確かめは、#221 の記録（2026-12-01_signal-right-side-screens/shoot.py）と同じ形。窓の位置は起動ごとに違うので、窓の枠からの相対で読み、押す。
"""
import argparse
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("out")
ap.add_argument("state", choices=("d0", "d1"))
ap.add_argument("--scenes", default="stops,overtake,depot,cross,citycar,loop,tram,pedestrian,meet,citycar2,tram4,tramdepot")
args = ap.parse_args()
OUT = os.path.join(args.out, args.state)
os.makedirs(OUT, exist_ok=True)
SAVE = "flat_512_left_v64"
BOX_Y = 135  # drive_left のチェックの、設定の窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)
ROAD = "ami_road_local"
LOG = open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8")


def log(*a):
    s = " ".join(str(v) for v in a)
    print(s, flush=True)
    LOG.write(s + "\n")
    LOG.flush()


def c(x, y):
    return f"coord3d({x},{y},0)"


# ---- 地図の設定 ----
def open_settings(g, path):
    for attempt in range(8):
        if attempt % 3 == 0:
            g.sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
        time.sleep(2.5)
        box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
        if not box:
            continue
        wx, wy, wh = (int(v) for v in box.split(","))
        if wh < 600:
            continue
        g.capture(path)
        im = Image.open(path).convert("RGB")
        if im.getpixel((wx + 14, wy + BOX_Y)) in (ON, OFF):
            return im, wx, wy
    raise RuntimeError(f"設定の窓が読めない: {path}")


def close(g):
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def read_setting(g, tag):
    path = os.path.join(OUT, f"setting_{tag}.png")
    im, wx, wy = open_settings(g, path)
    value = (int(im.getpixel((wx + 14, wy + BOX_Y)) == ON), g.sq("return settings.get_drive_on_left()"))
    close(g)
    log(f"[setting {tag}] 窓の drive_left={value[0]} api get_drive_on_left={value[1]}")
    return value


def set_drive(g, left):
    before = read_setting(g, "before")
    im, wx, wy = open_settings(g, os.path.join(OUT, "setting_open.png"))
    if before[0] != left:
        g.sq(f"gui.click({wx + 14}, {wy + BOX_Y}); return 1")
        time.sleep(1.5)
    close(g)  # 本体は窓を閉じたときに値を入れる
    after = read_setting(g, "after")
    if after != (left, "true" if left else "false"):
        raise RuntimeError(f"切り替わっていない: {after}")


# ---- 撮る ----
def shot(g, name, x, y, wait=0.0):
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({c(x, y)}); return 1")
    time.sleep(wait)
    path = os.path.join(OUT, name + ".png")
    g.capture(path)
    Image.open(path).convert("RGB").crop((896 - 256, 575 - 200, 896 + 256, 575 + 120)).save(path)
    log("[shot]", name, f"jump={x},{y}")


def positions(g):
    s = g.sq('local s=""; foreach (v in world.get_convoy_list()) { local p=v.get_pos();'
             ' s += v.id + " " + p.x + " " + p.y + " " + v.get_speed() + ";"; } return s')
    out = {}
    for row in filter(None, s.split(";")):
        cid, x, y, speed = (int(v) for v in row.split())
        out[cid] = (x, y, speed)
    return out


def must(label, result):
    if result not in ("ok", "None", None):
        raise RuntimeError(f"{label}: {result}")


def road(g, x0, y0, x1, y1, way=ROAD):
    must(f"road {x0},{y0}-{x1},{y1}", str(g.road(x0, y0, x1, y1, way)))


def station(g, x, y, name):
    must(f"station {x},{y}", str(g.station(x, y, name)))


def depot(g, x, y, side_x, side_y, name="ami_road_depot", way=ROAD):
    """道の (x, y) の脇 (side_x, side_y) に車庫を置く。"""
    road(g, x, y, side_x, side_y, way)
    code = ('local dd=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) '
            f'if (d.get_name()=="{name}") dd=d; local e=command_x.build_depot(player_x(0), {c(side_x, side_y)}, dd); '
            'return e==null ? "ok" : e')
    must(f"depot {side_x},{side_y}", g.sq(code))


def convoy(g, dx, dy, name, entries):
    """(dx, dy) の車庫で 1 両の編成を作り、entries（(x, y, 積載の待ち%)）を回るダイヤで出して、id を返す。"""
    sch = ",".join(f"schedule_entry_x({c(x, y)},{load},0)" for x, y, load in entries)
    code = (f"local pl=player_x(0); local depot=depot_x({dx},{dy},0); local v=null; "
            f'foreach (d in vehicle_desc_x.get_available_vehicles(wt_road)) if (d.get_name()=="{name}") v=d; '
            'if (v==null) return "no vehicle"; depot.append_vehicle(pl, convoy_x(0), v); '
            "local l=depot.get_convoy_list(); local cnv=l[l.len()-1]; "
            f"cnv.change_schedule(pl, schedule_x(wt_road, [{sch}])); depot.start_convoy(pl, cnv); "
            "gui.close_all_windows(); return cnv.id")
    cid = int(g.sq(code, timeout=60))
    log(f"[convoy] id={cid} {name} depot={dx},{dy} {entries}")
    return cid


def watch(g, targets, seconds):
    """targets = {札: (編成 id, 向き, [(x, y)…], 中心)}。編成がタイルに来て、向きが合ったら 1 回撮る。向きは直前のタイルとの差。"""
    prev, heading = {}, {}
    todo = dict(targets)
    t0 = time.time()
    while todo and time.time() - t0 < seconds:
        pos = positions(g)
        for cid, (x, y, _) in pos.items():
            if cid in prev and prev[cid] != (x, y):
                ox, oy = prev[cid]
                heading[cid] = ("s" if y > oy else "n" if y < oy else "") + ("e" if x > ox else "w" if x < ox else "")
            prev[cid] = (x, y)
        for tag, (cid, tiles, center) in list(todo.items()):
            if cid not in pos or cid not in heading:
                continue
            x, y, _ = pos[cid]
            if (x, y) not in tiles:
                continue
            name = f"{tag}_{heading[cid]}"
            shot(g, name, *(center or (x, y)))
            after = positions(g).get(cid)
            log(f"  {name} 撮る前={x},{y} 撮った後={after[:2] if after else None}")
            del todo[tag]
        time.sleep(0.1)
    if todo:
        log("[未撮影]", sorted(todo))


# ---- 場面 ----
def scene_stops(g):
    """東西の道路（y=70）と南北の道路（x=120）にバス停と荷役所を置き、積載の待ち 100% で両方の車線に停める。"""
    EY, NX = 70, 120
    road(g, 52, EY, 84, EY)
    road(g, NX, 50, NX, 82)
    plan = [("pak256_truck_stop", "pak256_coal_truck", 70, 64), ("pak256_truck_stop", "pak256_mail_truck", 65, 69),
            ("pak256_bus_stop", "pak256_bus", 60, 74)]
    for stop, _, x, y in plan:
        station(g, x, EY, stop)
        station(g, NX, y, stop)
    for i in range(3):
        station(g, 73 + i, EY, "pak256_bus_stop")
        station(g, NX, 58 + i, "pak256_truck_stop")
    station(g, 79, EY, "pak256_bus_stop")
    station(g, NX, 54, "pak256_bus_stop")
    depot(g, 54, EY, 54, EY + 1)
    depot(g, NX, 80, NX + 1, 80)
    depot(g, 83, EY, 83, EY + 1)
    depot(g, NX, 51, NX + 1, 51)
    g.settle(20)
    for _, veh, x, y in plan:  # 車庫から遠い停留所から先に出す
        convoy(g, 54, EY + 1, veh, [(x, EY, 100), (53, EY, 0)])
        convoy(g, NX + 1, 80, veh, [(NX, y, 100), (NX, 81, 0)])
        g.settle(3)
    convoy(g, 83, EY + 1, "pak256_bus", [(79, EY, 100), (84, EY, 0)])
    convoy(g, NX + 1, 51, "pak256_bus", [(NX, 54, 100), (NX, 50, 0)])
    g.settle(30)
    log("[停車]", positions(g))
    for tag, x, y in [("ew_bus", 60, EY), ("ew_mail", 65, EY), ("ew_coal", 70, EY), ("ew_back_bus", 79, EY),
                      ("ew_empty", 74, EY), ("ns_coal", NX, 64), ("ns_mail", NX, 69), ("ns_bus", NX, 74),
                      ("ns_back_bus", NX, 54), ("ns_empty", NX, 59)]:
        shot(g, f"stops_{tag}", x, y, wait=1.0)


def scene_overtake(g):
    """停留所で積載を待つ車両を、後ろから来たバスが追い越す所。東西（y=90、向きを分けて 2 本）と南北（x=140・150）。"""
    lines = [  # 札, 道の端 a, 端 b, 停める所（a から 14 タイル）
        ("e", (52, 90), (90, 90)), ("w", (90, 96), (52, 96)), ("s", (140, 50), (140, 88)), ("n", (150, 88), (150, 50))]
    runs = []
    for tag, a, b in lines:
        road(g, a[0], a[1], b[0], b[1])
        ux, uy = (b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1])
        stop = (a[0] + ux * 16, a[1] + uy * 16)
        start = (a[0] + ux * 2, a[1] + uy * 2)
        side = (start[0] + abs(uy), start[1] + abs(ux))
        station(g, stop[0], stop[1], "pak256_truck_stop")
        depot(g, start[0], start[1], side[0], side[1])
        runs.append((tag, a, b, ux, uy, stop, side))
    g.settle(20)
    for tag, a, b, ux, uy, stop, side in runs:
        convoy(g, side[0], side[1], "pak256_coal_truck", [(stop[0], stop[1], 100), (a[0], a[1], 0)])
    g.settle(30)
    log("[追い越される車]", positions(g))
    g.sq("debug.set_game_speed(1); return 1")
    for tag, a, b, ux, uy, stop, side in runs:
        cid = convoy(g, side[0], side[1], "pak256_bus", [(b[0], b[1], 0), (a[0], a[1], 0)])
        targets = {f"overtake_{tag}_{k}": (cid, [(stop[0] + ux * k, stop[1] + uy * k)], stop) for k in (-1, 0, 1)}
        watch(g, targets, 90)


def scene_return(g):
    """追い越した後、車線に戻る瞬間。西向き（y=96 の形）と東向き（y=90 の形）を、追い越される車を抜いた直後に続けて撮る。"""
    for tag, y, a, b in (("w", 196, 90, 52), ("e", 204, 52, 90)):
        u = 1 if b > a else -1
        road(g, a, y, b, y)
        stop, start = a + u * 16, a + u * 2
        station(g, stop, y, "pak256_truck_stop")
        depot(g, start, y, start, y + 1)
        g.settle(20)
        convoy(g, start, y + 1, "pak256_coal_truck", [(stop, y, 100), (a, y, 0)])
        g.settle(30)
        g.sq("debug.set_game_speed(1); return 1")
        cid = convoy(g, start, y + 1, "pak256_bus", [(b, y, 0), (a, y, 0)])
        t0, n = time.time(), 0
        while time.time() - t0 < 90 and n < 10:
            p = positions(g).get(cid)
            if p and p[1] == y and 0 <= (p[0] - stop) * u <= 2:
                shot(g, f"return_{tag}_{n}", stop, y)
                log("  ", positions(g).get(cid))
                n += 1
                time.sleep(0.2)
            time.sleep(0.05)
        log("[return]", tag, n)


def scene_depot(g):
    """道路の 4 辺に車庫を置き、出る所と戻る所。東西の道路 y=110（北と南の脇）、南北の道路 x=180（西と東の脇）。"""
    road(g, 52, 110, 76, 110)
    road(g, 180, 50, 180, 74)
    sides = [("north", (58, 110), (58, 109), (52, 110), (76, 110)), ("south", (68, 110), (68, 111), (52, 110), (76, 110)),
             ("west", (180, 58), (179, 58), (180, 50), (180, 74)), ("east", (180, 68), (181, 68), (180, 50), (180, 74))]
    for tag, on, side, a, b in sides:
        depot(g, on[0], on[1], side[0], side[1])
    g.settle(25)
    for tag, on, side, a, b in sides:
        shot(g, f"depot_{tag}_empty", on[0], on[1], wait=1.0)
    g.sq("debug.set_game_speed(1); return 1")
    for tag, on, side, a, b in sides:
        for k, end in enumerate((a, b)):
            # 端まで行って、車庫へ戻る（車庫のタイルをダイヤに入れると入庫する）
            cid = convoy(g, side[0], side[1], "pak256_bus", [(end[0], end[1], 0), (side[0], side[1], 0)])
            mid = ((on[0] + end[0]) // 2, (on[1] + end[1]) // 2)
            name = f"depot_{tag}_to{k}"
            for i in range(4):
                shot(g, f"{name}_out{i}", on[0], on[1], wait=0.0)
                log("  ", positions(g).get(cid))
                time.sleep(0.5)
            prev_far, t0 = False, time.time()
            while time.time() - t0 < 90:  # 端で折り返して車庫の手前に戻る所
                p = positions(g).get(cid)
                if p is None:
                    break
                if abs(p[0] - on[0]) + abs(p[1] - on[1]) >= 4:
                    prev_far = True
                if prev_far and p[:2] == on:
                    shot(g, f"{name}_in", on[0], on[1])
                    log("  ", positions(g).get(cid))
                    break
                time.sleep(0.1)
            time.sleep(3)


def scene_cross(g):
    """十字路（200, 60）。直進と右左折。"""
    road(g, 192, 60, 208, 60)
    road(g, 200, 52, 200, 68)
    depot(g, 194, 60, 194, 59)
    depot(g, 200, 54, 201, 54)
    depot(g, 206, 60, 206, 61)
    depot(g, 200, 66, 199, 66)
    g.settle(25)
    g.sq("debug.set_game_speed(1); return 1")
    ids = [convoy(g, 194, 59, "pak256_mail_truck", [(208, 60, 0), (192, 60, 0)]),
           convoy(g, 201, 54, "pak256_coal_truck", [(200, 68, 0), (200, 52, 0)]),
           convoy(g, 206, 61, "pak256_bus", [(200, 52, 0), (208, 60, 0)]),
           convoy(g, 199, 66, "pak256_mail_truck", [(192, 60, 0), (200, 68, 0)])]
    targets = {}
    for i, cid in enumerate(ids):
        for j, tile in enumerate([(199, 60), (201, 60), (200, 59), (200, 61), (200, 60)]):
            targets[f"cross_c{i}_t{j}"] = (cid, [tile], (200, 60))
    watch(g, targets, 150)


def scene_citycar(g):
    """直線の道路（東西 y=130、南北 x=160）と直角の曲がりに街の車を置く。"""
    road(g, 52, 130, 70, 130)
    road(g, 160, 100, 160, 118)
    road(g, 70, 130, 70, 140)
    names = ["pak256_citycar_small", "pak256_citycar_sedan", "pak256_citycar_large"]
    spots = [(54 + 2 * i, 130) for i in range(8)] + [(160, 102 + 2 * i) for i in range(8)]
    for i, (x, y) in enumerate(spots):
        r = g.sq(f'return command_x(tool_add_citycar).work(player_x(1), tile_x({x},{y},0), "{names[i % 3]}")', player_nr=1)
        log("[citycar]", x, y, r)
    g.sq("debug.set_game_speed(1); return 1")
    for i, (x, y) in enumerate([(56, 130), (62, 130), (68, 130), (160, 104), (160, 110), (160, 116), (70, 130)]):
        shot(g, f"citycar_{i}", x, y, wait=1.5)


def scene_loop(g):
    """道路の輪（tools/vehicle_check/course.nut）。バス・郵便・石炭の 8 方向と曲がり。同じタイルを両方の回りの向きで撮る。"""
    with open("tools/vehicle_check/course.nut", encoding="utf-8") as f:
        nut = f.read()
    loops = []
    for tag, veh, ox, oy in (("bus", "pak256_bus", 20, 20), ("mail", "pak256_mail_truck", 50, 20),
                             ("coal", "pak256_coal_truck", 80, 20)):
        before = set(positions(g))
        head = f'OX <- {ox}; OY <- {oy}; VEH <- "{veh}"; DEPOT <- "ami_road_depot"; WAY <- "{ROAD}";\n'
        res = g.sq(head + nut, timeout=60)
        if not res.rstrip().endswith("ok"):
            raise RuntimeError(f"course {tag}: {res}")
        ids = sorted(set(positions(g)) - before)
        loops.append((tag, ox, oy, ids))
        log("[loop]", tag, ids)
    g.settle(20)
    g.sq("debug.set_game_speed(1); return 1")
    tiles = {"e": (7, 0), "se": (13, 3), "s": (16, 10), "sw": (13, 17), "w": (5, 20), "n": (0, 10),
             "nw": (0, 0), "csw": (0, 20), "cne": (10, 0), "cse": (16, 14)}
    targets = {}
    for tag, ox, oy, ids in loops:
        for who, cid in (("cw", ids[0]), ("ccw", ids[2])):
            for tn, (rx, ry) in tiles.items():
                targets[f"loop_{tag}_{tn}_{who}"] = (cid, [(ox + rx, oy + ry)], None)
    watch(g, targets, 420)


def scene_tram(g):
    """路面電車（tools/vehicle_check/tram.nut）。道路の上の軌道・専用の軌道・停留所・車庫。"""
    ox, oy = 40, 210
    with open("tools/vehicle_check/tram.nut", encoding="utf-8") as f:
        nut = f.read()
    before = set(positions(g))
    res = g.sq(f"OX <- {ox}; OY <- {oy}; CARS <- 2; CATENARY <- 1;\n" + nut, timeout=90)
    log("[tram]", res)
    if not res.rstrip().endswith("ok"):
        raise RuntimeError(res)
    cid = sorted(set(positions(g)) - before)[0]
    g.settle(25)
    g.sq("debug.set_game_speed(1); return 1")
    mid, low, cx, ex = oy + 8, oy + 14, ox + 16, ox + 36
    shot(g, "tram_depot", ox - 2, oy, wait=1.0)
    places = {"road_straight": (ox + 12, oy), "road_corner": (cx, oy), "road_stop": (ox + 4, oy),
              "own_straight": (ox + 22, low), "own_stop": (ex, mid + 1)}
    for rnd in ("a", "b"):  # 行きと帰り
        watch(g, {f"tram_{n}_{rnd}": (cid, [p], p) for n, p in places.items()}, 150)


def watch_headings(g, cid, places, seconds, prefix):
    """編成が places のタイルに来るたびに、場所と向きの組ごとに 1 回撮る。"""
    prev, heading, got, t0 = None, "", set(), time.time()
    while time.time() - t0 < seconds:
        p = positions(g).get(cid)
        if p is None:
            break
        x, y, _ = p
        if prev and prev != (x, y):
            heading = ("s" if y > prev[1] else "n" if y < prev[1] else "") + ("e" if x > prev[0] else "w" if x < prev[0] else "")
        prev = (x, y)
        for name, tile in places.items():
            if tile == (x, y) and heading and (name, heading) not in got:
                got.add((name, heading))
                shot(g, f"{prefix}_{name}_{heading}", *tile)
                log("  撮った後", positions(g).get(cid))
        time.sleep(0.1)
    log(f"[{prefix}] 撮った組", sorted(got))


def scene_tram4(g):
    """路面電車の 4 方向（道路の上と専用の軌道の、東西・南北の直線と停留所）。tram.nut のコースを往復させる。"""
    ox, oy = 100, 210
    with open("tools/vehicle_check/tram.nut", encoding="utf-8") as f:
        nut = f.read()
    before = set(positions(g))
    res = g.sq(f"OX <- {ox}; OY <- {oy}; CARS <- 2; CATENARY <- 1;\n" + nut, timeout=90)
    log("[tram4]", res)
    if not res.rstrip().endswith("ok"):
        raise RuntimeError(res)
    cid = sorted(set(positions(g)) - before)[0]
    g.settle(25)
    g.sq("debug.set_game_speed(1); return 1")
    mid, low, cx, ex = oy + 8, oy + 14, ox + 16, ox + 36
    watch_headings(g, cid, {"road_ew": (ox + 12, oy), "road_ns": (cx, oy + 4), "road_stop": (ox + 4, oy),
                            "own_ew": (ox + 22, low), "own_ns": (cx, oy + 11), "own_stop": (ex, mid + 1)}, 360, "tram4")


def scene_tramdepot(g):
    """路面電車の車庫の出入り（車庫の戸が東・西・南・北を向く 4 本の短い軌道）。"""
    way = "ami_tram"
    lines = [("east", (60, 232), (72, 232)), ("west", (92, 232), (80, 232)),
             ("south", (100, 228), (100, 240)), ("north", (108, 240), (108, 228))]  # 札（戸の向き）, 車庫, 反対の端
    for tag, d, far in lines:
        ux, uy = (far[0] > d[0]) - (far[0] < d[0]), (far[1] > d[1]) - (far[1] < d[1])
        road(g, d[0], d[1], far[0], far[1], way)
        code = ('local dd=null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
                f'if (b.get_name()=="ami_tram_depot") dd=b; local e=command_x.build_depot(player_x(0), {c(*d)}, dd); '
                'return e==null ? "ok" : e')
        must(f"tram depot {tag}", g.sq(code))
        g.sq(f'command_x.build_wayobj(player_x(0), {c(*d)}, {c(*far)}, wayobj_desc_x("ami_tram_catenary")); return 1')
    g.settle(25)
    g.sq("debug.set_game_speed(1); return 1")
    for tag, d, far in lines:
        ux, uy = (far[0] > d[0]) - (far[0] < d[0]), (far[1] > d[1]) - (far[1] < d[1])
        near = (d[0] + ux, d[1] + uy)
        code = (f"local pl=player_x(0); local depot=depot_x({d[0]},{d[1]},0); local v=null; "
                'foreach (x in vehicle_desc_x.get_available_vehicles(wt_tram)) if (x.get_name()=="pak256_tram") v=x; '
                "depot.append_vehicle(pl, convoy_x(0), v); local l=depot.get_convoy_list(); local cnv=l[l.len()-1]; "
                f"cnv.change_schedule(pl, schedule_x(wt_tram, [schedule_entry_x({c(*far)},0,0), schedule_entry_x({c(*d)},0,0)])); "
                "depot.start_convoy(pl, cnv); gui.close_all_windows(); return cnv.id")
        cid = int(g.sq(code, timeout=60))
        for i in range(6):
            shot(g, f"tramdepot_{tag}_out{i}", *near)
            log("  ", positions(g).get(cid))
            time.sleep(0.4)
        went, k, t0 = False, 0, time.time()
        while time.time() - t0 < 120 and k < 3:
            p = positions(g).get(cid)
            if p is None:
                break
            dist = abs(p[0] - near[0]) + abs(p[1] - near[1])
            went = went or dist >= 5
            if went and p[:2] in (near, (d[0] + 2 * ux, d[1] + 2 * uy)):
                shot(g, f"tramdepot_{tag}_in{k}", *near)
                log("  ", positions(g).get(cid))
                k += 1
                time.sleep(0.3)
            time.sleep(0.1)
        log("[tramdepot]", tag, "入る側", k)


def scene_pedestrian(g):
    """街 2 つと道とバス停（tools/vehicle_check/road_stop_bus.nut を y=180 にずらす）。歩行者と、停まるバス・郵便。"""
    with open("tools/vehicle_check/road_stop_bus.nut", encoding="utf-8") as f:
        nut = f.read()
    old = "local ax = 60, ay = 60, bx = 100, by = 60;"
    if old not in nut:
        raise RuntimeError("road_stop_bus.nut の座標の行が違う")
    log("[ped]", g.sq(nut.replace(old, "local ax = 60, ay = 180, bx = 100, by = 180;"), timeout=90))
    g.settle(30)
    g.sq("debug.set_game_speed(1); return 1")
    scan = ('local s=""; for(local x=50;x<=110;x++) for(local y=174;y<=186;y++){ local t=square_x(x,y).get_ground_tile(); '
            'if (t.find_object(mo_pedestrian)) s+=x+","+y+","+t.get_way_dirs(wt_road)+" "; } return s')
    got, seen, t0 = 0, set(), time.time()
    while got < 8 and time.time() - t0 < 200:
        for item in g.sq(scan).split():
            x, y, d = (int(v) for v in item.split(","))
            if (x, y) in seen or got >= 8:
                continue
            seen.add((x, y))
            shot(g, f"pedestrian_{got}", x, y)
            got += 1
        time.sleep(1)
    log("[ped] 撮った数", got)


def scene_meet(g):
    """向かい合う 2 台（郵便と石炭）が出会う所。直線 2 本（東西・南北）と、直角の曲がり 4 種。両方がタイルの近くに来たら撮る。"""
    spots = []  # (札, 中心, [道の折れ線], 近さ)
    spots.append(("straight_ew", (62, 150), [(52, 150), (72, 150)], 1))
    spots.append(("straight_ns", (215, 110), [(215, 100), (215, 120)], 1))
    for tag, cx, cy, dx, dy in (("corner_ne", 90, 150, -1, 1), ("corner_nw", 110, 150, 1, 1),
                                ("corner_se", 130, 158, -1, -1), ("corner_sw", 150, 158, 1, -1)):
        spots.append((tag, (cx, cy), [(cx + 8 * dx, cy), (cx, cy), (cx, cy + 8 * dy)], 1))
    pairs = {}
    for tag, center, line, near in spots:
        for a, b in zip(line, line[1:]):
            road(g, a[0], a[1], b[0], b[1])
    for tag, center, line, near in spots:
        ids = []
        for veh, end, other in (("pak256_mail_truck", line[0], line[-1]), ("pak256_coal_truck", line[-1], line[0])):
            nxt = line[1] if end == line[0] else line[-2]
            ux, uy = (nxt[0] > end[0]) - (nxt[0] < end[0]), (nxt[1] > end[1]) - (nxt[1] < end[1])
            on = (end[0] + ux, end[1] + uy)
            side = (on[0] - abs(uy), on[1] - abs(ux))
            depot(g, on[0], on[1], side[0], side[1])
            ids.append((veh, side, end, other))
        pairs[tag] = ids
    g.settle(25)
    g.sq("debug.set_game_speed(1); return 1")
    for tag, center, line, near in spots:
        cids = [convoy(g, side[0], side[1], veh, [(other[0], other[1], 0), (end[0], end[1], 0)])
                for veh, side, end, other in pairs[tag]]
        n, t0, last = 0, time.time(), 0.0
        while n < 4 and time.time() - t0 < 80:
            pos = positions(g)
            p = [pos[i] for i in cids if i in pos]
            if (len(p) == 2 and time.time() - last > 0.8
                    and all(abs(v[0] - center[0]) + abs(v[1] - center[1]) <= near for v in p)):
                shot(g, f"meet_{tag}_{n}", *center)
                log("  ", p, positions(g))
                n, last = n + 1, time.time()
            time.sleep(0.05)
        log("[meet]", tag, n)


def scene_citycar2(g):
    """街の車を、小さい輪と十字（曲がり・交差点）と、積載を待つ石炭トラックの後ろ（追い越し）に置く。"""
    for a, b in (((170, 150), (178, 150)), ((178, 150), (178, 158)), ((178, 158), (170, 158)), ((170, 158), (170, 150)),
                 ((174, 150), (174, 158)), ((170, 154), (178, 154))):
        road(g, a[0], a[1], b[0], b[1])
    road(g, 190, 150, 220, 150)
    station(g, 206, 150, "pak256_truck_stop")
    depot(g, 192, 150, 192, 151)
    g.settle(20)
    convoy(g, 192, 151, "pak256_coal_truck", [(206, 150, 100), (190, 150, 0)])
    g.settle(20)
    g.sq("debug.set_game_speed(1); return 1")
    names = ["pak256_citycar_small", "pak256_citycar_sedan", "pak256_citycar_large"]

    def add(i, x, y):
        g.sq(f'return command_x(tool_add_citycar).work(player_x(1), tile_x({x},{y},0), "{names[i % 3]}")', player_nr=1)

    for i, (x, y) in enumerate([(171, 150), (173, 150), (176, 150), (178, 152), (178, 156), (176, 158), (172, 158),
                                (170, 156), (170, 152), (174, 152), (174, 156), (172, 154), (176, 154)]):
        add(i, x, y)
    spots = [("nw", 170, 150), ("ne", 178, 150), ("se", 178, 158), ("sw", 170, 158), ("cross", 174, 154)]
    for tag, x, y in spots:
        n, t0 = 0, time.time()
        while n < 4 and time.time() - t0 < 30:
            if g.sq(f"return tile_x({x},{y},0).find_object(mo_city_car) != null") == "true":
                shot(g, f"citycar2_{tag}_{n}", x, y)
                n += 1
                time.sleep(2)
            time.sleep(0.1)
        log("[citycar2]", tag, n)
    for k in range(6):  # 停まっている石炭の後ろから街の車を出す（両向き）
        add(k, 202, 150)
        add(k + 1, 210, 150)
        for j in range(3):
            shot(g, f"citycar2_pass_{k}_{j}", 206, 150, wait=1.0)


SCENES = {"tram4": scene_tram4, "tramdepot": scene_tramdepot, "return": scene_return,"meet": scene_meet,"citycar2": scene_citycar2, "stops": scene_stops,"overtake": scene_overtake, "depot": scene_depot, "cross": scene_cross,
          "citycar": scene_citycar, "loop": scene_loop, "tram": scene_tram, "pedestrian": scene_pedestrian}

work = os.path.join("work", "game", str(args.port))
with Game(args.env, SAVE, args.port, work=work, simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6)
    set_drive(g, int(args.state[1]))
    failed = []
    for name in args.scenes.split(","):
        log(f"=== {name} ===")
        try:
            SCENES[name](g)
        except Exception as e:  # 1 つの場面の失敗で、ほかの場面を捨てない
            log(f"[失敗] {name}: {type(e).__name__}: {e}")
            failed.append(name)
    read_setting(g, "end")
    log("[失敗した場面]", failed)
if g.left_over:
    sys.exit(1)
