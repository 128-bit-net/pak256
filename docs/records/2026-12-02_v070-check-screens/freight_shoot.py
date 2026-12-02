"""#282: 線路の貨物の駅 pak256_freight_station を右側通行で動かして撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-02_v070-check-screens/freight_shoot.py <検証環境> <ポート> <出力フォルダ> side
    python -X utf8 docs/records/2026-12-02_v070-check-screens/freight_shoot.py <検証環境> <ポート> <出力フォルダ> lines --minutes 8
    python -X utf8 docs/records/2026-12-02_v070-check-screens/freight_shoot.py <検証環境> <ポート> <出力フォルダ> mail --minutes 6

- side: 1 本の線路に旅客の駅（3 タイル）と貨物の駅（3 タイル）を並べ、止まった列車と一緒に撮る。
- lines: 石炭（炭鉱 → 発電所）と木材（植林地 → 製材所）の線路を置き、機関車 + 貨車を走らせて、運んだ量と収入を読む。駅は貨物の駅。
- mail: 街 2 つの間を、機関車 + 郵便車 + 付随車が往復する。駅は旅客の駅（郵便も扱う）。
右側通行への切り替えは Game(drive="right")。黄 (255,230,0) の画素（地面のカーソルの印）が写った画像は撮り直す。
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
ap.add_argument("phase", choices=("side", "lines", "mail"))
ap.add_argument("--minutes", type=int, default=8)
ap.add_argument("--pak", default=None, help="配布の zip を展開した pak256/（省くと build/pak/）")
args = ap.parse_args()
OUT = args.out
os.makedirs(OUT, exist_ok=True)
SAVE = "flat_512_left_v64"
LOCO, MAIL, COAL, LOG = "pak256_diesel_loco", "pak256_mail_van", "pak256_coal_wagon", "pak256_log_wagon"
TRAILER = "pak256_railcar_trailer"
WAY = "ami_rail_ballast"
PAX, FREIGHT = "pak256_train_station", "pak256_freight_station"


def path(name):
    return os.path.join(OUT, name + ".png")


def at(x, y):
    return f"coord3d({x},{y},0)"


def park_mouse(g):
    g.sq("gui.click(648, 30); return 1")


def has_yellow(img):
    px = list(img.convert("RGB").getdata())
    return sum(1 for r, gr, b in px if r >= 240 and 200 <= gr <= 245 and b <= 40) > 15


def shoot(g, name):
    """撮る。黄い印が写ったら False（撮り直し）。"""
    shot = path(name)
    g.capture(shot)
    if has_yellow(Image.open(shot)):
        os.remove(shot)
        return False
    return True


def pick_code():
    return ('local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) '
            'if (v.get_name() == name) return v; return null; };')


def build_consist(depot_expr, names, sched):
    entries = ", ".join(f"schedule_entry_x({at(x, y)}, {load}, 0)" for x, y, load in sched)
    lines = [pick_code(), f"local depot = {depot_expr}; local pl = player_x(0); local out = \"\";",
             "depot.append_vehicle(pl, convoy_x(0), pick(\"%s\"));" % names[0],
             "local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];"]
    for n in names[1:]:
        lines.append("depot.append_vehicle(pl, cnv, pick(\"%s\"));" % n)
    lines.append('out += "len=" + cnv.get_vehicles().len() + ";";')
    lines.append(f"cnv.change_schedule(pl, schedule_x(wt_rail, [{entries}]));")
    lines.append("depot.start_convoy(pl, cnv); return out;")
    return " ".join(lines)


def depot_code(dx, y):
    return (f'command_x(tool_build_way).work(pl, {at(dx, y + 1)}, {at(dx, y)}, "{WAY}"); '
            'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
            'if (x.get_waytype() == wt_rail && x.get_name() == "ami_rail_depot") d = x; '
            f's += command_x.build_depot(pl, {at(dx, y + 1)}, d) + " ";')


def stats(g):
    return g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.get_name()+" pos="+p.x+","+p.y; '
                'try { s += " load="+c.get_loading_level(); } catch (e) { s += " load=ERR"; } '
                'try { s += " goods="+c.get_transported_goods()[0]; } catch (e) { s += " goods=ERR"; } '
                'try { s += " revenue="+c.get_revenue()[0]; } catch (e) { s += " revenue=ERR"; } '
                's += ";"; } return s')


# ---------------- side ----------------
def side(g):
    y, x0 = 100, 98
    code = ['local pl = player_x(0); local s = "";',
            f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + 26, y)}, "{WAY}") + " ";']
    for i in range(3):
        code.append(f's += command_x(tool_build_station).work(pl, {at(x0 + 4 + i, y)}, "{PAX}") + " ";')
        code.append(f's += command_x(tool_build_station).work(pl, {at(x0 + 14 + i, y)}, "{FREIGHT}") + " ";')
    code.append(depot_code(x0 + 10, y))
    print("[side] place:", g.sq(" ".join(code), timeout=90))
    g.settle(30)
    park_mouse(g)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(x0 + 11, y)}); return 1")
    time.sleep(1.5)
    for attempt in range(3):
        if shoot(g, "side_static"):
            break
        park_mouse(g)
        time.sleep(1)
    # 貨車と郵便車の 2 両を引く機関車を、貨物の駅（x0+15）と旅客の駅（x0+5）で止める
    print("[side] train:", g.sq(build_consist(f"depot_x({x0 + 10}, {y + 1}, 0)", [LOCO, MAIL, COAL],
                                              [(x0 + 15, y, 0), (x0 + 5, y, 0)]), timeout=60))
    g.settle(10)
    g.sq("debug.set_game_speed(4); return 1")
    seen = set()
    t0 = time.time()
    q = 'local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += p.x+" "+p.y+" "+c.get_speed()+";"; } return s'
    while time.time() - t0 < 240 and len(seen) < 2:
        rows = [r for r in g.sq(q).split(";") if r]
        if rows:
            x, yy, speed = (int(v) for v in rows[0].split())
            for key, sx in (("freight", x0 + 15), ("pax", x0 + 5)):
                if key not in seen and abs(x - sx) <= 1 and speed == 0:
                    g.sq("debug.set_game_speed(1); return 1")
                    g.sq(f"gui.close_all_windows(); gui.jump({at(sx, y)}); return 1")
                    time.sleep(1)
                    park_mouse(g)
                    time.sleep(0.5)
                    if shoot(g, f"side_train_at_{key}"):
                        seen.add(key)
                        print("[shot]", key, x, yy, flush=True)
                    g.sq("debug.set_game_speed(4); return 1")
        time.sleep(0.3)
    print("seen:", seen)
    g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")


# ---------------- lines ----------------
OX, OY = 100, 150
LEN = 40
LINES = (
    ("coal", OX, OY, ("pak256_coal_mine", 2), ("pak256_coal_kraftwerk", 3), [LOCO, COAL, COAL], 0),
    ("holz", OX, OY - 14, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO, LOG, LOG], 0),
)


def place_line(g, name, x0, y):
    A, B = x0 + 4, x0 + 34
    code = ['local pl = player_x(0); local s = "";',
            f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + LEN, y)}, "{WAY}") + " ";']
    for sx in (A, B):
        for i in range(3):
            code.append(f's += command_x(tool_build_station).work(pl, {at(sx + i, y)}, "{FREIGHT}") + " ";')
    code.append(depot_code(x0 + 20, y))
    print(f"[{name}] place:", g.sq(" ".join(code), timeout=90))
    return A, B, x0 + 20


def lines(g):
    info = []
    for name, x0, y, src, dst, consist, load in LINES:
        info.append(((name, x0, y, consist, load), place_line(g, name, x0, y)))
    placed = {}
    code = ['local pl = player_x(0); local s = "";']
    for name, x0, y, src, dst, *_ in LINES:
        for kind, sx in ((src, x0 + 5), (dst, x0 + 35)):
            fname, size = kind
            fy = y - 4 if size == 3 else y - 3
            placed[fname] = (sx, fy)
            code.append(f's += command_x(tool_build_factory).work(pl, {at(sx, fy)}, "0050,{fname}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90))
    for a, b in (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")):
        ax, ay = placed[a]
        bx, by = placed[b]
        print("link", a, b, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {at(ax, ay)}, {at(bx, by)}, "")'))
    g.settle(40)
    park_mouse(g)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(OX + 6, OY - 1)}); return 1")
    time.sleep(1.5)
    shoot(g, "lines_overview")
    for (name, x0, y, consist, load), (A, B, dx) in info:
        sched = [(A + 1, y, load), (B + 1, y, 0)]
        print(f"[{name}] train:", g.sq(build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, sched), timeout=60))
    g.settle(20)
    g.sq("gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        print(f"{int(time.time() - start)}s", stats(g), flush=True)
    print("final:", stats(g))
    g.sq("debug.set_game_speed(1); return 1")
    # 積んだ編成を撮る
    q = 'local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.get_name()+"|"+p.x+" "+p.y+" "+c.get_speed()+" "+c.get_loading_level()+";"; } return s'
    seen = {}
    end = time.time() + 240
    g.sq("debug.set_game_speed(2); return 1")
    while time.time() < end and len(seen) < 2:
        for item in filter(None, g.sq(q).split(";")):
            nm, nums = item.rsplit("|", 1)
            x, y, speed, load = (int(v) for v in nums.split())
            key = (nm[:10], "loaded" if load > 0 else "empty", y)
            if key in seen or speed == 0 or load == 0:
                continue
            g.sq(f"gui.close_all_windows(); gui.jump({at(x, y)}); return 1")
            time.sleep(0.3)
            if shoot(g, f"lines_loaded_{len(seen)}_{x}_{y}"):
                seen[key] = 1
                print("[shot]", key, flush=True)
    g.dialog("finances")
    time.sleep(2)
    g.capture(path("lines_finances"))
    g.sq("gui.close_all_windows(); return 1")


# ---------------- mail ----------------
def mail(g):
    with open(os.path.join("tools", "vehicle_check", "rail.nut"), encoding="utf-8") as f:
        nut = f.read()
    cut = nut.index("local car = pick(")
    head = f'OX <- 40; OY <- 60; WAY <- "{WAY}"; CITIES <- 1; CARS <- 1; TRAILER <- 0;\n'
    tail = build_consist("depot", [LOCO, MAIL, TRAILER], [(47, 60, 0), (93, 60, 0)])
    print("[mail]", g.sq(head + nut[:cut] + tail.replace("local depot = depot;", ""), timeout=90))
    g.settle(25)
    g.sq("debug.set_game_speed(16); gui.set_zoom(3); return 1")
    park_mouse(g)
    start = time.time()
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        print(f"{int(time.time() - start)}s", stats(g), flush=True)
    g.sq("debug.set_game_speed(1); return 1")
    g.dialog("finances")
    time.sleep(2)
    g.capture(path("mail_finances"))
    g.sq("gui.close_all_windows(); return 1")


with Game(args.env, SAVE, args.port, drive="right", pak_dir=args.pak, simuconf_extra=["show_names = 0"]) as g:
    {"side": side, "lines": lines, "mail": mail}[args.phase](g)
