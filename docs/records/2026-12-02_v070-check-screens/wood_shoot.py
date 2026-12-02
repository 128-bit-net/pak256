"""#249: 長物用と混載用のトラックを右側通行で走らせて撮り、植林地 → 製材所 → 家具工場 → 家具店の連鎖で運ぶ。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-02_v070-check-screens/wood_shoot.py <検証環境> <ポート> <出力フォルダ> course
    python -X utf8 docs/records/2026-12-02_v070-check-screens/wood_shoot.py <検証環境> <ポート> <出力フォルダ> chain [--wait-full] [--table-production]

- course: 道路の輪（tools/vehicle_check/course.nut）に 2 種のトラックを走らせ、向きごとに撮る（空の絵。8 方向と曲がり）。
- chain: 産業の連鎖に荷役所とトラックを置いて運ぶ。積んだ絵（木材・板・家具）、坂、曲がり、収入、荷役所での位置を撮る。
  --wait-full は、荷役所で満載を待たせる（#248 で後ろの車両の道がふさがった。それが今の車両で起きるかを見る）。
  --table-production は、産業の生産量を固定せず、表の値のまま動かす。
右側通行への切り替えは #226 の記録（2026-12-01_right-hand-screens/shoot.py）と同じ形（2026-12-02_wood-chain-screens/shoot.py の drive_right）。
"""
import argparse
import os
import re
import sys
import time

from PIL import Image, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "tools")
sys.path.insert(0, os.path.join("tools", "vehicle_check"))
from game import Game  # noqa: E402
import run as vc  # noqa: E402  tools/vehicle_check/run.py（向きの名前・切り抜き）

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("out")
ap.add_argument("phase", choices=("course", "chain"))
ap.add_argument("--wait-full", action="store_true")
ap.add_argument("--layout", choices=("spur", "through"), default="spur", help="荷役所の作り（下の FACT）")
ap.add_argument("--table-production", action="store_true")
ap.add_argument("--minutes", type=int, default=12, help="chain で走らせる実時間の分の上限（速さ 16。家具店に着いた後 90 秒で切り上げる）")
ap.add_argument("--watch", type=int, default=150, help="chain の最後に、速さ 1 で撮る実時間の秒")
ap.add_argument("--ox", type=int, default=100, help="chain の区画の西の端（256 以上は雪の気候）")
ap.add_argument("--tag", default="summer", help="chain の画像の名前の先頭")
ap.add_argument("--pak", default=None, help="配布の zip を展開した pak256/（省くと build/pak/）")
args = ap.parse_args()
OUT = args.out
os.makedirs(OUT, exist_ok=True)
SAVE = "flat_512_left_v64"
BOX_Y = 135  # drive_left のチェックの、設定の窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)
LOG, FURN = "pak256_log_truck", "pak256_furniture_truck"


def path(name):
    return os.path.join(OUT, name + ".png")


# ---- 右側通行への切り替え ----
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
    g.sq("gui.close_all_windows(); return 1")  # 本体は窓を閉じたときに値を入れる
    time.sleep(1.5)
    value = g.sq("return settings.get_drive_on_left()")
    print("drive_on_left:", value)
    if value != "false":
        raise RuntimeError("右側通行に切り替わっていない")
    os.remove(path("setting"))


def at(x, y):
    return f"coord3d({x},{y},0)"


# ---- course: 8 方向と曲がり ----
COURSES = ((LOG, 40, 40), (FURN, 40, 100))


def course(g):
    heads = []
    for veh, ox, oy in COURSES:
        with open(os.path.join("tools", "vehicle_check", "course.nut"), encoding="utf-8") as f:
            nut = f.read()
        head = f'OX <- {ox}; OY <- {oy}; VEH <- "{veh}"; DEPOT <- ""; WAY <- "ami_road_local";\n'
        print("[course]", veh, g.sq(head + nut, timeout=60), flush=True)
    g.settle(30)  # 車庫・停留所の工事
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); return 1")
    park_mouse(g)
    query = ('local s=""; foreach (c in world.get_convoy_list()) { local p = c.get_pos();'
             ' s += c.get_vehicles().len() + " " + p.x + " " + p.y + " " + c.get_speed() + "|" + c.get_name() + ";"; }'
             ' return s')
    seen = {}
    deadline = time.time() + 420
    while time.time() < deadline:
        time.sleep(3)
        rows = []
        for row in filter(None, g.sq(query).split(";")):
            nums, name = row.split("|", 1)
            m = re.match(r"\((\d+)\)", name)
            rows.append((int(m.group(1)) if m else 0, tuple(int(v) for v in nums.split())))
        rows = [r for _, r in sorted(rows)]
        for veh, ox, oy in COURSES:
            mine = [r for r in rows if ox - 1 <= r[1] <= ox + vc.W + vc.D + 1 and oy - 3 <= r[2] <= oy + 2 * vc.D + vc.H + 1]
            for k, (n, x, y, speed) in enumerate(mine):
                cw = k < 2
                d = "stop" if (x, y) == (ox + vc.W // 2, oy) and speed == 0 else vc.where(x - ox, y - oy, cw)
                key = (veh, n, d, cw)
                if key in seen:
                    continue
                g.sq(f"gui.close_all_windows(); gui.jump(coord3d({x},{y},0)); return 1")
                time.sleep(0.3)
                name = f"course_{veh}_{d}_{n}car_{'cw' if cw else 'ccw'}"
                shot = path(name)
                g.capture(shot)
                again = [r for r in rows_of(g, query) if ox - 1 <= r[1] <= ox + vc.W + vc.D + 1 and oy - 3 <= r[2] <= oy + 2 * vc.D + vc.H + 1]
                _, x2, y2, _ = again[k]
                if not vc.keep_shot(shot, x2 - x, y2 - y):
                    os.remove(shot)
                    continue
                if has_yellow(shot[:-4] + "_zoom.png"):  # カーソルの黄が写り込んだ。撮り直す
                    os.remove(shot)
                    os.remove(shot[:-4] + "_zoom.png")
                    continue
                seen[key] = shot
                print("[shot]", shot, flush=True)
        dirs = {(v, d) for (v, _, d, _) in seen}
        if all(len({d for (v2, d) in dirs if v2 == v}) >= 11 for v, _, _ in COURSES):
            break
    print("[done] directions:", sorted({(v, d) for (v, _, d, _) in seen}))


def rows_of(g, query):
    rows = []
    for row in filter(None, g.sq(query).split(";")):
        nums, name = row.split("|", 1)
        m = re.match(r"\((\d+)\)", name)
        rows.append((int(m.group(1)) if m else 0, tuple(int(v) for v in nums.split())))
    return [r for _, r in sorted(rows)]


# ---- chain: 連鎖 ----
OY = 120
OX = args.ox
# (名前, 西北の角 x, y, 一辺, 降ろす荷役所 (x, y), 積む荷役所 (x, y))
# spur（既定）: 産業の下に、本線（y=11）から北へ 1 タイルの枝を 2 本出し、降ろす荷役所と積む荷役所を別の枝の先に置く。
#   満載を待つ車両は枝の中で止まるので、本線を通る車両をふさがない。
# through: 降ろすのも積むのも本線の上の同じ荷役所（#248 でふさがった形）。
if args.layout == "spur":
    FACT = (
        ("pak256_forest_plantation", 0, 0, 3, None, (1, 3)),
        ("pak256_sawmill", 12, 8, 2, (12, 10), (13, 10)),
        ("pak256_furniture_factory", 22, 8, 2, (22, 10), (23, 10)),
        ("pak256_furniture_store", 33, 3, 2, (33, 5), None),
    )
    SPURS = (((12, 11), (12, 10)), ((13, 11), (13, 10)), ((22, 11), (22, 10)), ((23, 11), (23, 10)))
else:
    FACT = (
        ("pak256_forest_plantation", 0, 0, 3, None, (1, 3)),
        ("pak256_sawmill", 12, 9, 2, (12, 11), (12, 11)),
        ("pak256_furniture_factory", 22, 9, 2, (22, 11), (22, 11)),
        ("pak256_furniture_store", 33, 3, 2, (33, 5), None),
    )
    SPURS = ()
# 道: 東へ 7、南へ 8（丘をまたぐ）、東へ 22、北へ 6、東へ 4（曲がり 4 つ、丘 1 つ）
ROADS = (((1, 3), (8, 3)), ((8, 3), (8, 11)), ((8, 11), (30, 11)), ((30, 11), (30, 5)), ((30, 5), (34, 5))) + SPURS
HILL = ((8, 6), (9, 6))  # 道が南へ走る x=8 をまたぐ、東西の尾根（2 つの角を上げる）
TABLE_PRODUCTIVITY = {"pak256_forest_plantation": 40, "pak256_sawmill": 100, "pak256_furniture_factory": 180, "pak256_furniture_store": 420}
STOPS = list(dict.fromkeys(st for f in FACT for st in (f[4], f[5]) if st))


def chain_place(g):
    pl = "local pl=player_x(0); local s=\"\";"
    code = [pl]
    for (x, y) in HILL:
        code.append(f"s+=command_x.grid_raise(pl, {at(OX + x, OY + y)})+\" \";")
    for (a, b) in ROADS:
        if a[0] == b[0] == HILL[0][0] and a[1] < b[1]:
            # 丘をまたぐ道は 1 タイルずつ敷く（長く敷くと、本体が丘をよける経路を選ぶ。#46 の線路と同じ）
            for y in range(a[1], b[1]):
                code.append(f's+=command_x(tool_build_way).work(pl, {at(OX + a[0], OY + y)}, {at(OX + a[0], OY + y + 1)}, "ami_road_local")+" ";')
        else:
            code.append(f's+=command_x(tool_build_way).work(pl, {at(OX + a[0], OY + a[1])}, {at(OX + b[0], OY + b[1])}, "ami_road_local")+" ";')
    for name, x, y, *_ in FACT:
        # 既定は生産量を 50 に固定。--table-production は、各産業の表（objects/industry/wood_chain/*.yaml）の productivity の値を渡す
        prod = TABLE_PRODUCTIVITY[name] if args.table_production else 50
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(OX + x, OY + y)}, "00{prod},{name}")+" ";')
    for a, b in zip(FACT, FACT[1:]):
        code.append(f's+=command_x(tool_link_factory).work(pl, {at(OX + a[1], OY + a[2])}, {at(OX + b[1], OY + b[2])}, "")+" ";')
    for sx, sy in STOPS:
        code.append(f's+=command_x(tool_build_station).work(pl, {at(OX + sx, OY + sy)}, "pak256_truck_stop")+" ";')
    print("place:", g.sq(" ".join(code) + " return s", timeout=90))


def chain_trucks(g):
    """車庫を道の脇に置き、3 台を出す: 長物用が植林地 → 製材所（木材）、長物用が製材所 → 家具工場（板）、混載用が家具工場 → 家具店。"""
    dx, dy = OX + 10, OY + 12
    wait = "100" if args.wait_full else "0"
    code = ['local pl=player_x(0); local s="";',
            'local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) '
            'if (d.get_waytype()==wt_road) { desc=d; break; }',
            f'command_x(tool_build_way).work(pl, {at(dx, dy - 1)}, {at(dx, dy)}, "ami_road_local");',
            f's+=command_x.build_depot(pl, {at(dx, dy)}, desc)+" ";',
            f'local depot=depot_x({dx}, {dy}, 0);']
    legs = ((LOG, 0, 1), (LOG, 1, 2), (FURN, 2, 3))
    for veh, a, b in legs:
        ax, ay = OX + FACT[a][5][0], OY + FACT[a][5][1]  # 積む荷役所
        bx, by = OX + FACT[b][4][0], OY + FACT[b][4][1]  # 降ろす荷役所
        # 積むほう（a）で満載まで待たせるのは --wait-full のとき。降ろすほう（b）は待たない
        code.append(f'{{ local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) '
                    f'if (v.get_name()=="{veh}") veh=v; depot.append_vehicle(pl, convoy_x(0), veh); '
                    f'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
                    f'cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x({at(ax, ay)},{wait},0), '
                    f'schedule_entry_x({at(bx, by)},0,0)])); depot.start_convoy(pl, cnv); }}')
    print("trucks:", g.sq(" ".join(code) + " gui.close_all_windows(); return s", timeout=90))


def stocks(g):
    at_list = ",".join(f"[{OX + x},{OY + y}]" for _, x, y, *_ in FACT)
    return g.sq(f'local s=""; foreach (a in [{at_list}]) {{ local f=factory_x(a[0],a[1]); s+=f.get_name()+":"; '
                'foreach (k,v in f.input) s+=" in_"+k+"="+v.get_storage()[0]; '
                'foreach (k,v in f.output) s+=" out_"+k+"="+v.get_storage()[0]; s+="; " } return s')


def convoy_stats(g):
    # 取れない項目は ERR にして続ける（どの呼び出しが使えるかを試しながら組むため）
    return g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.get_name()+" pos="+p.x+","+p.y; '
                'try { s += " load="+c.get_loading_level(); } catch (e) { s += " load=ERR"; } '
                'try { s += " dist="+c.get_distance_traveled_total(); } catch (e) { s += " dist=ERR"; } '
                'try { s += " goods="+c.get_transported_goods()[0]; } catch (e) { s += " goods=ERR"; } '
                'try { s += " revenue="+c.get_revenue()[0]; } catch (e) { s += " revenue=ERR"; } '
                'try { s += " profit="+c.get_profit()[0]; } catch (e) { s += " profit=ERR"; } '
                's += ";"; } return s')


CARGO = {1: "Holz", 2: "Bretter", 3: "Moebel"}  # 編成の番号 → 運ぶ貨物（chain_trucks の出す順）
CONVOY_QUERY = ('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); '
                's += c.get_name()+" "+p.x+" "+p.y+" "+c.get_speed()+" "+c.get_loading_level()+";"; } return s')


def convoy_rows(g):
    """編成の (番号, x, y, 速さ, 積載率) の並び。名前は '(番号) ...' で始まる。"""
    rows = []
    for item in filter(None, g.sq(CONVOY_QUERY).split(";")):
        m = re.match(r"\((\d+)\)\s.*?(-?\d+) (-?\d+) (-?\d+) (-?\d+)$", item)
        if m:
            rows.append(tuple(int(v) for v in m.groups()))
    return sorted(rows)


def place_of(x, y, speed):
    rx, ry = x - OX, y - OY
    if speed == 0:
        return "stop"
    if rx == 8 and 4 <= ry <= 8:
        return "hill"
    if min(abs(rx - cx) + abs(ry - cy) for cx, cy in ((8, 3), (8, 11), (30, 11), (30, 5))) <= 1:
        return "corner"
    return "straight"


def park_mouse(g):
    """マウスを、ツールバーの何も無い隙間（地図の外）に置く。撮影の黄色い印（タイルのカーソル）は、実機のマウスの下の地面に出る。"""
    g.sq("gui.click(648, 30); return 1")


def has_yellow(img_path):
    """切り抜きに、写り込んだカーソルの黄 (255,230,0)・画面の外の黒・下の状態バーの青が入っているか（入っていれば撮り直す）。"""
    px = list(Image.open(img_path).convert("RGB").getdata())
    n = len(px)
    yellow = sum(1 for r, gr, b in px if r >= 240 and 200 <= gr <= 245 and b <= 40)
    black = sum(1 for r, gr, b in px if r < 8 and gr < 8 and b < 8)
    bar = sum(1 for r, gr, b in px if abs(r - 112) < 12 and abs(gr - 176) < 12 and abs(b - 224) < 12)
    return yellow > 15 or black > n * 0.005 or bar > n * 0.002


def watch(g, seconds, limit_per_key=2):
    """速さ 1 で、積んだ編成と空の編成が坂・曲がり・直線・荷役所にいる所を、見つけた順に撮る（種類ごとに limit_per_key 枚まで）。
    積載率は撮る前後の 2 回とも 0 より大きい（空は 2 回とも 0）ときだけ採る。"""
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); return 1")
    park_mouse(g)
    seen = {}
    end = time.time() + seconds
    while time.time() < end:
        for n, x, y, speed, load in convoy_rows(g):
            key = (CARGO.get(n, "?"), "loaded" if load > 0 else "empty", place_of(x, y, speed))
            if seen.get(key, 0) >= limit_per_key:
                continue
            g.sq(f"gui.close_all_windows(); gui.jump(coord3d({x},{y},0)); return 1")
            time.sleep(0.3)
            name = f"{args.tag}_{key[0]}_{key[1]}_{key[2]}_{seen.get(key, 0)}"
            shot = path(name)
            g.capture(shot)
            now = {r[0]: r for r in convoy_rows(g)}.get(n)
            ok = now is not None and (now[4] > 0) == (load > 0)
            if not ok or not vc.keep_shot(shot, now[1] - x, now[2] - y):
                os.remove(shot)
                continue
            if has_yellow(shot[:-4] + "_zoom.png"):
                print("[yellow]", name, flush=True)
                os.remove(shot)
                os.remove(shot[:-4] + "_zoom.png")
                continue
            seen[key] = seen.get(key, 0) + 1
            print("[shot]", name, flush=True)
    return seen


def depot_window(g):
    """車庫の窓を開いて撮る（車両の一覧で、2 種のトラックを見分けられるか）。車庫のタイルは、飛んだ画面の真ん中に出る。"""
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(OX + 10, OY + 12)}); return 1")
    time.sleep(1.5)
    for cx, cy in ((896, 575), (896, 540), (896, 610)):
        g.sq(f"gui.click({cx}, {cy}); return 1")
        time.sleep(2)
        box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) '
                   'r=w.bounds.x+","+w.bounds.y+","+w.bounds.w+","+w.bounds.h; return r')
        if box:
            x, y, w, h = (int(v) for v in box.split(","))
            g.sq(f"gui.click({x + 47}, {y + 362}); return 1")  # 一覧の「トラック」の見出し（窓の左上からの差）
            time.sleep(1.5)
            park_mouse(g)
            time.sleep(0.5)
            shot = path(f"{args.tag}_depot")
            g.capture(shot)
            Image.open(shot).convert("RGB").crop((x, y, x + w, y + h)).save(shot)
            print("depot window:", box, flush=True)
            break
    g.sq("gui.close_all_windows(); return 1")
    park_mouse(g)


def chain(g):
    chain_place(g)
    g.settle(40)
    park_mouse(g)
    cx, cy = OX + 17, OY + 7
    g.sq(f"gui.close_all_windows(); gui.set_zoom(5); gui.jump({at(cx, cy)}); return 1")  # 縮小して全体
    time.sleep(1.5)
    g.capture(path(f"{args.tag}_overview"))
    for name, jx, jy in (("sawmill", 12, 9), ("hill", 8, 6)):
        g.sq(f"gui.set_zoom(3); gui.jump({at(OX + jx, OY + jy)}); return 1")
        time.sleep(1.5)
        g.capture(path(f"{args.tag}_site_{name}"))
    chain_trucks(g)
    g.settle(20)
    g.sq("gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    delivered = None
    while time.time() - start < args.minutes * 60:
        time.sleep(15)
        line = stocks(g)
        print(f"{int(time.time() - start)}s", line, flush=True)
        print("  ", convoy_stats(g), flush=True)
        store = line.split(";")[3]
        if delivered is None and "in_Moebel=" in store and not store.strip().endswith("in_Moebel=0"):
            delivered = int(time.time() - start)
            print(f"家具店に着いた {delivered}s", flush=True)
        if delivered is not None and time.time() - start > delivered + 90:  # 着いた後、もう少し往復させて収入をためる
            break
    print("final stocks:", stocks(g))
    print("final convoys:", convoy_stats(g))
    print("cash:", g.sq("return player_x(0).get_current_cash()"))
    depot_window(g)
    seen = watch(g, args.watch)
    print("seen:", sorted(seen))
    g.dialog("finances")
    time.sleep(2)
    g.capture(path(f"{args.tag}_finances"))
    g.sq("gui.close_all_windows(); return 1")


with Game(args.env, SAVE, args.port, pak_dir=args.pak, simuconf_extra=["show_names = 0"]) as g:
    drive_right(g)
    if args.phase == "course":
        course(g)
    else:
        chain(g)
