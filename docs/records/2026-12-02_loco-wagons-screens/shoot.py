"""#250: ディーゼル機関車・郵便車・貨車を右側通行で動かして撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-02_loco-wagons-screens/shoot.py <検証環境> <ポート> <出力フォルダ> couple
    python -X utf8 docs/records/2026-12-02_loco-wagons-screens/shoot.py <検証環境> <ポート> <出力フォルダ> curve
    python -X utf8 docs/records/2026-12-02_loco-wagons-screens/shoot.py <検証環境> <ポート> <出力フォルダ> lines [--minutes 10]

- couple: 本体の連結の判定（is_coupling_allowed）を全部の組で読み、車庫で組めること・組めないことを確かめて、車庫の窓を撮る。
- curve: コの字の線路（曲がり 2 つ、丘 1 つ。tools/vehicle_check/rail_curve.nut の線路）を、機関車 + 郵便車 + 貨車 3 種の 5 両が走る。
  曲がり・坂・直線で、連結の隙間と位置のずれを撮る（空の絵）。
- lines: 石炭（炭鉱 → 発電所）、木材・板・家具（植林地 → 製材所 → 家具工場 → 家具店。3 本）、郵便（街 2 つ）の線路を 5 本置き、
  それぞれに機関車の編成を走らせて、運んだ量と収入を読み、積んだ絵を撮る。
注意: 貨物・郵便を運ぶ段（lines・coal・mail）は、駅 pak256_train_station に enables_post・enables_ware を足した試験用の駅で流した（リポジトリの駅は旅客だけ。#282 で貨物の駅を足す）。
右側通行への切り替えは 2026-12-02_wood-trucks-screens/shoot.py と同じ形。
"""
import argparse
import os
import re
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("out")
ap.add_argument("phase", choices=("couple", "curve", "lines", "coal", "mail", "probe"))
ap.add_argument("--minutes", type=int, default=10, help="lines で走らせる実時間の分の上限（速さ 16）")
ap.add_argument("--watch", type=int, default=120, help="lines の最後に、速さ 1 で撮る実時間の秒")
args = ap.parse_args()
OUT = args.out
os.makedirs(OUT, exist_ok=True)
SAVE = "flat_512_left_v64"
BOX_Y = 135
ON, OFF = (96, 144, 184), (248, 248, 248)
LOCO, MAIL, COAL, LOG, MIX = ("pak256_diesel_loco", "pak256_mail_van", "pak256_coal_wagon", "pak256_log_wagon", "pak256_mixed_wagon")
CAR, TRAILER = "pak256_railcar", "pak256_railcar_trailer"
ALL = (LOCO, MAIL, COAL, LOG, MIX, CAR, TRAILER)
WAY = "ami_rail_ballast"


def path(name):
    return os.path.join(OUT, name + ".png")


def at(x, y):
    return f"coord3d({x},{y},0)"


def open_settings(g):
    shot = path("setting")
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
        g.capture(shot)
        value = Image.open(shot).convert("RGB").getpixel((wx + 14, wy + BOX_Y))
        if value in (ON, OFF):
            return wx, wy, value == ON
    raise RuntimeError("設定の窓が読めない")


def drive_right(g):
    wx, wy, left = open_settings(g)
    if left:
        g.sq(f"gui.click({wx + 14}, {wy + BOX_Y}); return 1")
        time.sleep(1.5)
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)
    value = g.sq("return settings.get_drive_on_left()")
    print("drive_on_left:", value)
    if value != "false":
        raise RuntimeError("右側通行に切り替わっていない")
    os.remove(path("setting"))


def park_mouse(g):
    g.sq("gui.click(648, 30); return 1")


def has_yellow(img):
    """黄 (255,230,0) の画素（地面のカーソルの印）が写り込んでいるか。"""
    px = list(img.convert("RGB").getdata())
    return sum(1 for r, gr, b in px if r >= 240 and 200 <= gr <= 245 and b <= 40) > 15


def shoot_center(g, name, dx=0, dy=0, half=(360, 200), scale=2):
    """撮って、画面の真ん中（gui.jump で飛んだタイル。(dx, dy) は撮った後のタイルのずれ）の周りを切り抜いて拡大する。"""
    shot = path(name + "_full")
    g.capture(shot)
    img = Image.open(shot).convert("RGB")
    w, h = img.size
    cx = w // 2 + 128 * (dx - dy)
    cy = h // 2 + 64 * (dx + dy)
    # 編成は先頭のタイルから後ろへ伸びる。切り抜きだと端に寄るので、画面全体を残す（地図の外の黒は無い）
    bad = has_yellow(img)
    img.save(path(name))
    os.remove(shot)
    return not bad


def pick_code():
    return ('local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) '
            'if (v.get_name() == name) return v; return null; };')


def build_consist(depot_expr, names, sched):
    """車庫に names の順で車両を足し、sched（[(x, y, 積む割合)]）の予定で出す Squirrel。足せなかった車両は数えて返す。"""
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


# ---------------- couple ----------------
def couple(g):
    code = [pick_code(), 'local s = ""; local names = [%s];' % ",".join(f'"{n}"' for n in ALL),
            'foreach (a in names) { local da = pick(a); s += a + ": lead=" + (da.can_be_first() ? 1 : 0) + " last=" + (da.can_be_last() ? 1 : 0) + " after=["; '
            'foreach (b in names) { local db = pick(b); if (vehicle_desc_x.is_coupling_allowed(db, da)) s += b + " "; } s += "]\\n"; } return s']
    print(g.sq(" ".join(code)))
    # 車庫で組む: 平らな土地に線路と車庫を置き、足した後の編成の長さを数える
    pl = ('local pl = player_x(0); command_x(tool_build_way).work(pl, coord3d(100,100,0), coord3d(112,100,0), "%s"); '
          'command_x(tool_build_way).work(pl, coord3d(104,101,0), coord3d(104,100,0), "%s"); '
          'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
          'if (x.get_waytype() == wt_rail && x.get_name() == "ami_rail_depot") d = x; '
          'return command_x.build_depot(pl, coord3d(104,101,0), d);' % (WAY, WAY))
    print("depot:", g.sq(pl))
    g.settle(15)
    # 車庫の窓（まだ編成の無い車庫）。タブごとに撮る（車両の一覧で見分けられるか）
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(104, 101)}); return 1")
    time.sleep(1.5)
    g.sq("gui.click(896, 575); return 1")
    time.sleep(2)
    for i, tx in enumerate((24, 64, 104, 144)):
        g.sq(f"gui.click({tx}, 430); return 1")
        time.sleep(1)
        park_mouse(g)
        time.sleep(0.5)
        g.capture(path(f"depot_tab{i}"))
    g.sq("gui.close_all_windows(); return 1")
    tries = [
        ("loco+coal+coal", [LOCO, COAL, COAL], 3),
        ("loco+mail+log+mixed", [LOCO, MAIL, LOG, MIX], 4),
        ("loco+trailer+trailer", [LOCO, TRAILER, TRAILER], 3),
        ("loco+mail+trailer", [LOCO, MAIL, TRAILER], 3),
        ("railcar+mail", [CAR, MAIL], 2),
        ("railcar+coal（組めない）", [CAR, COAL], 1),
        ("mail+coal（先頭が郵便車: 組めない）", [MAIL, COAL], 0),
        ("loco+trailer+coal（組めない）", [LOCO, TRAILER, COAL], 2),
    ]
    for label, names, want in tries:
        n = len(names)
        code = [pick_code(), 'local depot = depot_x(104,101,0); local pl = player_x(0);',
                'local before = depot.get_convoy_list().len();',
                'depot.append_vehicle(pl, convoy_x(0), pick("%s"));' % names[0],
                'local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];']
        code += ['depot.append_vehicle(pl, cnv, pick("%s"));' % x for x in names[1:]]
        code.append('return "convoys " + before + "->" + depot.get_convoy_list().len() + " len=" + (depot.get_convoy_list().len() > before ? cnv.get_vehicles().len() : 0);')
        print(f"{label}: 期待の長さ {want}:", g.sq(" ".join(code)))
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(104, 101)}); return 1")
    time.sleep(1.5)
    g.capture(path("couple_depot_site"))
    park_mouse(g)
    for cx, cy in ((896, 575), (896, 540), (896, 610), (896, 500)):
        g.sq(f"gui.click({cx}, {cy}); return 1")
        time.sleep(2)
        box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) '
                   'r=w.bounds.x+","+w.bounds.y+","+w.bounds.w+","+w.bounds.h; return r')
        print("window:", cx, cy, box)
        if box:
            park_mouse(g)
            time.sleep(0.5)
            g.capture(path("couple_depot_window"))
            break


# ---------------- curve ----------------
def curve(g):
    with open(os.path.join("tools", "vehicle_check", "rail_curve.nut"), encoding="utf-8") as f:
        nut = f.read()
    cut = nut.index("local car = pick(")
    head = f'OX <- 100; OY <- 100; WAY <- "{WAY}"; TRAILER <- 0;\n'
    tail = build_consist("depot", [LOCO, MAIL, COAL, LOG, MIX], [(107, 100, 0), (107, 110, 0)])
    code = head + nut[:cut] + tail.replace("local depot = depot;", "")
    print("[curve]", g.sq(code, timeout=90))
    g.settle(25)
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); return 1")
    park_mouse(g)
    spots = [("hill", (121, 100), 5), ("corner_ne", (130, 100), 3), ("corner_se", (130, 110), 3), ("straight", (112, 100), 1)]
    done = {}
    query = 'local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += p.x+" "+p.y+" "+c.get_speed()+";"; } return s'
    t0 = time.time()
    while time.time() - t0 < 420:
        rows = [r for r in g.sq(query).split(";") if r]
        if not rows:
            time.sleep(0.5)
            continue
        x, y, speed = (int(v) for v in rows[0].split())
        for name, (sx, sy), near in spots:
            if abs(x - sx) <= near and abs(y - sy) <= near and done.get(name, 0) < 4 and done.get(name + "p") != (x, y) and speed > 0:
                g.sq(f"gui.close_all_windows(); gui.jump({at(x, y)}); return 1")
                time.sleep(0.2)
                x2, y2, _ = (int(v) for v in g.sq(query).split(";")[0].split())
                if shoot_center(g, f"curve_{name}_{done.get(name, 0)}_{x}_{y}", x2 - x, y2 - y, (420, 220)):
                    done[name] = done.get(name, 0) + 1
                    done[name + "p"] = (x, y)
                    print("[shot]", name, x, y, flush=True)
        if all(done.get(n, 0) >= 3 for n, _, _ in spots):
            break
        time.sleep(0.05)
    print("done:", {k: v for k, v in done.items() if not k.endswith("p")})


# ---------------- lines ----------------
OX, OY = 100, 150
LEN = 40
# 1 本の線路: 西端 x0、行 y。駅は x0+4..6（A）と x0+34..36（B）、車庫は x0+20 の南の脇。産業は駅の北に 2 タイル離して置く。
# (名前, x0, y, 積む産業, 降ろす産業, 編成, 運ぶ貨物, 積む割合)
LINES = (
    ("coal", OX, OY, ("pak256_coal_mine", 2), ("pak256_coal_kraftwerk", 3), [LOCO, COAL, COAL], "Kohle", 0),
    ("holz", OX, OY - 14, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO, LOG, LOG], "Holz", 0),
    ("bretter", OX + 30, OY - 19, None, ("pak256_furniture_factory", 2), [LOCO, LOG], "Bretter", 0),
    ("moebel", OX + 60, OY - 24, None, ("pak256_furniture_store", 2), [LOCO, MIX, MIX], "Moebel", 0),
)
ACTIVE = LINES[:1] if args.phase == "coal" else LINES  # coal: 石炭の 1 本だけ（石炭が運ばれない原因の切り分け用）
TABLE = {"pak256_coal_mine": 50, "pak256_coal_kraftwerk": 50, "pak256_forest_plantation": 50, "pak256_sawmill": 50,
         "pak256_furniture_factory": 50, "pak256_furniture_store": 50}


def place_line(g, name, x0, y, src, dst, consist, cargo, load):
    A, B = x0 + 4, x0 + 34
    code = ['local pl = player_x(0); local s = "";',
            f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + LEN, y)}, "{WAY}") + " ";']
    for sx in (A, B):
        for i in range(3):
            code.append(f's += command_x(tool_build_station).work(pl, {at(sx + i, y)}, "pak256_train_station") + " ";')
    dx = x0 + 20
    code += [f'command_x(tool_build_way).work(pl, {at(dx, y + 1)}, {at(dx, y)}, "{WAY}");',
             'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
             'if (x.get_waytype() == wt_rail && x.get_name() == "ami_rail_depot") d = x;',
             f's += command_x.build_depot(pl, {at(dx, y + 1)}, d) + " ";']
    print(f"[{name}] place:", g.sq(" ".join(code), timeout=90))
    return A, B, dx


def place_factories(g):
    code = ['local pl = player_x(0); local s = "";']
    placed = {}
    for name, x0, y, src, dst, *_ in ACTIVE:
        for kind, sx in ((src, x0 + 5), (dst, x0 + 35)):
            if kind is None or kind[0] in placed:
                continue
            fname, size = kind
            fy = y - 4 if size == 3 else y - 3
            placed[fname] = (sx, fy)
            code.append(f's += command_x(tool_build_factory).work(pl, {at(sx, fy)}, "00{TABLE[fname]},{fname}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90))
    return placed


def link(g, placed, a, b):
    ax, ay = placed[a]
    bx, by = placed[b]
    print("link", a, b, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {at(ax, ay)}, {at(bx, by)}, "")'))


def start_trains(g, line_info):
    for (name, x0, y, src, dst, consist, cargo, load), (A, B, dx) in line_info:
        sched = [(A + 1, y, load), (B + 1, y, 0)]
        print(f"[{name}] train:", g.sq(build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, sched), timeout=60))


def stats(g):
    return g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.get_name()+" pos="+p.x+","+p.y; '
                'try { s += " load="+c.get_loading_level(); } catch (e) { s += " load=ERR"; } '
                'try { s += " goods="+c.get_transported_goods()[0]; } catch (e) { s += " goods=ERR"; } '
                'try { s += " revenue="+c.get_revenue()[0]; } catch (e) { s += " revenue=ERR"; } '
                's += ";"; } return s')


def depot_tabs(g, dx, dy):
    """車庫の窓を開き、タブ（旅客車・機関車・貨車…）ごとに撮る。窓は開くたびに位置が変わるので、窓の枠を読んで、窓の左上からの差で押す。
    一覧は「取扱い貨物のみ」の絞り込みなので、駅が貨物を扱う線路の車庫で撮る（貨車が出る）。"""
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(dx, dy)}); return 1")
    time.sleep(1.5)
    g.sq("gui.click(896, 575); return 1")
    time.sleep(2)
    box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.w+","+w.bounds.h; return r')
    print("depot window:", box)
    if not box:
        return
    x, y, w, h = (int(v) for v in box.split(","))
    for i, tx in enumerate((24, 64, 104, 144, 184)):
        g.sq(f"gui.click({x + tx}, {y + 372}); return 1")
        time.sleep(1)
        park_mouse(g)
        time.sleep(0.5)
        shot = path(f"depot_tab{i}")
        g.capture(shot)
        Image.open(shot).convert("RGB").crop((x, y, x + w, y + h)).save(shot)
    # 機関車を 1 両足す（機関車のタブの 1 つ目を押す）。足した後の一覧には、機関車の後ろにつなげる車両だけが出る
    g.sq(f"gui.click({x + 64}, {y + 372}); return 1")
    time.sleep(1)
    g.sq(f"gui.click({x + 50}, {y + 440}); return 1")
    time.sleep(1.5)
    for i, tx in enumerate((24, 64, 104, 144, 184)):
        g.sq(f"gui.click({x + tx}, {y + 372}); return 1")
        time.sleep(1)
        park_mouse(g)
        time.sleep(0.5)
        shot = path(f"depot_loco_tab{i}")
        g.capture(shot)
        Image.open(shot).convert("RGB").crop((x, y, x + w, y + h)).save(shot)
    g.sq("gui.close_all_windows(); return 1")


def lines(g):
    info = []
    for line in ACTIVE:
        info.append((line, place_line(g, *line)))
    placed = place_factories(g)
    link(g, placed, "pak256_coal_mine", "pak256_coal_kraftwerk")
    if args.phase != "coal":
        link(g, placed, "pak256_forest_plantation", "pak256_sawmill")
        link(g, placed, "pak256_sawmill", "pak256_furniture_factory")
        link(g, placed, "pak256_furniture_factory", "pak256_furniture_store")
    g.settle(40)
    park_mouse(g)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(5); gui.jump({at(OX + 55, OY - 12)}); return 1")
    time.sleep(1.5)
    g.capture(path("lines_overview"))
    depot_tabs(g, OX + 20, OY + 1)
    start_trains(g, info)
    g.settle(20)
    g.sq("gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        print(f"{int(time.time() - start)}s", stats(g), flush=True)
        if args.phase in ("coal", "probe"):
            for (fx, fy) in placed.values():
                print("  factory", fx, fy, g.sq(f'local f=factory_x({fx},{fy}); local s=f.get_name()+":"; '
                                                  'foreach (k,v in f.input) s+=" in_"+k+"="+v.get_storage()[0]; '
                                                  'foreach (k,v in f.output) s+=" out_"+k+"="+v.get_storage()[0]; return s'), flush=True)
    print("final:", stats(g))
    print("cash:", g.sq("return player_x(0).get_current_cash()"))
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); return 1")
    park_mouse(g)
    end = time.time() + args.watch
    seen = {}
    q = 'local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.get_name()+"|"+p.x+" "+p.y+" "+c.get_speed()+" "+c.get_loading_level()+";"; } return s'
    while time.time() < end:
        for item in filter(None, g.sq(q).split(";")):
            nm, nums = item.rsplit("|", 1)
            x, y, speed, load = (int(v) for v in nums.split())
            key = (nm[:12], "loaded" if load > 0 else "empty")
            if seen.get(key, 0) >= 2 or speed == 0:
                continue
            g.sq(f"gui.close_all_windows(); gui.jump({at(x, y)}); return 1")
            time.sleep(0.3)
            if shoot_center(g, f"lines_{key[0].strip('() ')}_{key[1]}_{seen.get(key, 0)}", 0, 0, (420, 220)):
                seen[key] = seen.get(key, 0) + 1
                print("[shot]", key, flush=True)
    g.dialog("finances")
    time.sleep(2)
    g.capture(path("lines_finances"))
    g.sq("gui.close_all_windows(); return 1")


def mail(g):
    """街 2 つの間（rail.nut の線路・駅・車庫・街）を、機関車 + 郵便車 + 付随車が往復する。郵便と旅客の運んだ量・収入を読む。"""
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
        print("  post/pax:", g.sq('local s=""; foreach (c in world.get_convoy_list()) { '
                                  'try { local t=c.get_transported_goods(); s += "goods=" + t[0] + " "; } catch (e) { s += "ERR "; } '
                                  'foreach (v in c.get_vehicles()) { s += v.get_name() + " "; } } return s'), flush=True)
    g.sq("debug.set_game_speed(1); return 1")
    g.dialog("finances")
    time.sleep(2)
    g.capture(path("mail_finances"))
    g.sq("gui.close_all_windows(); return 1")


with Game(args.env, SAVE, args.port, simuconf_extra=["show_names = 0"]) as g:
    drive_right(g)
    {"couple": couple, "curve": curve, "lines": lines, "coal": lines, "mail": mail, "probe": lines}[args.phase](g)
