"""木材の連鎖の確かめ（#249・#275・#305。記録 docs/records/2026-12-02_v070-check-screens/wood_shoot.py の chain の道具版）。MIT License。

植林地 → 製材所 → 家具工場 → 家具店の連鎖に、道・荷役所・トラック（長物用 2 台・混載用 1 台）を置いて運ぶ。積んだ絵（木材・板・家具）、
坂、曲がり、収入、荷役所での位置を撮る。

    python -X utf8 tools/vehicle_check/wood_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> [--wait-full] [--table-production]

- 8 方向と曲がりの絵（記録の course）は run.py で撮る: run.py --save flat_1024_left_3 --drive right --vehicle pak256_log_truck
  （pak256_furniture_truck）--way pak256_road_city（--env・--out・--port も要る）。
- --wait-full は、荷役所で満載を待たせる（#248 で後ろの車両の道がふさがった。それが今の車両で起きるかを見る）。
- --table-production は、産業の生産量を固定せず、表（objects/industry/wood_chain/*.yaml）の値のまま動かす。

右側通行への切り替えと、マウスの升の印の撮り直しは tools/game.py が行う（既定は --drive right。記録に写さない。docs/game-check.md）。
pak は build/pak/（先に tools/build.py）。配布の zip には pak256 の道と車庫がまだ無いので、zip を --pak に指定すると止まる（#335 まで）。
"""
import argparse
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from game import Game, add_drive_arguments, add_pak_argument, game_options  # noqa: E402
import convoy_stats  # noqa: E402
import run as vc  # noqa: E402  tools/vehicle_check/run.py（切り抜き）

SAVE = "flat_1024_left_3"
LOG, FURN = "pak256_log_truck", "pak256_furniture_truck"
OY = 120
LAYOUTS = ("spur", "through")
TABLE_PRODUCTIVITY = {"pak256_forest_plantation": 40, "pak256_sawmill": 100, "pak256_furniture_factory": 180, "pak256_furniture_store": 420}
CARGO = {1: "Holz", 2: "Bretter", 3: "Moebel"}  # 編成の番号 → 運ぶ貨物（trucks の出す順）
# 道: 東へ 7、南へ 8（丘をまたぐ）、東へ 22、北へ 6、東へ 4（曲がり 4 つ、丘 1 つ）
HILL = ((8, 6), (9, 6))  # 道が南へ走る x=8 をまたぐ、東西の尾根（2 つの角を上げる）


def at(x, y):
    return f"coord3d({x},{y},0)"


def layout(name):
    """(産業の表, 道の表, 荷役所の位置の並び)。産業は (名前, 西北の角 x, y, 一辺, 降ろす荷役所 (x, y), 積む荷役所 (x, y))。

    spur（既定）: 産業の下に、本線（y=11）から北へ 1 タイルの枝を 2 本出し、降ろす荷役所と積む荷役所を別の枝の先に置く。
      満載を待つ車両は枝の中で止まるので、本線を通る車両をふさがない。
    through: 降ろすのも積むのも本線の上の同じ荷役所（#248 でふさがった形）。
    """
    if name == "spur":
        fact = (
            ("pak256_forest_plantation", 0, 0, 3, None, (1, 3)),
            ("pak256_sawmill", 12, 8, 2, (12, 10), (13, 10)),
            ("pak256_furniture_factory", 22, 8, 2, (22, 10), (23, 10)),
            ("pak256_furniture_store", 33, 3, 2, (33, 5), None),
        )
        spurs = (((12, 11), (12, 10)), ((13, 11), (13, 10)), ((22, 11), (22, 10)), ((23, 11), (23, 10)))
    elif name == "through":
        fact = (
            ("pak256_forest_plantation", 0, 0, 3, None, (1, 3)),
            ("pak256_sawmill", 12, 9, 2, (12, 11), (12, 11)),
            ("pak256_furniture_factory", 22, 9, 2, (22, 11), (22, 11)),
            ("pak256_furniture_store", 33, 3, 2, (33, 5), None),
        )
        spurs = ()
    else:
        raise ValueError(f"layout は {LAYOUTS} のどれか: {name!r}")
    roads = (((1, 3), (8, 3)), ((8, 3), (8, 11)), ((8, 11), (30, 11)), ((30, 11), (30, 5)), ((30, 5), (34, 5))) + spurs
    stops = list(dict.fromkeys(st for f in fact for st in (f[4], f[5]) if st))
    return fact, roads, stops


def place(g, args, ox, fact, roads, stops):
    code = ['local pl=player_x(0); local s="";']
    for (x, y) in HILL:
        code.append(f's+=command_x.grid_raise(pl, {at(ox + x, OY + y)})+" ";')
    for (a, b) in roads:
        if a[0] == b[0] == HILL[0][0] and a[1] < b[1]:
            # 丘をまたぐ道は 1 タイルずつ敷く（長く敷くと、本体が丘をよける経路を選ぶ。#46 の線路と同じ）
            for y in range(a[1], b[1]):
                code.append(f's+=command_x(tool_build_way).work(pl, {at(ox + a[0], OY + y)}, {at(ox + a[0], OY + y + 1)}, "pak256_road_city")+" ";')
        else:
            code.append(f's+=command_x(tool_build_way).work(pl, {at(ox + a[0], OY + a[1])}, {at(ox + b[0], OY + b[1])}, "pak256_road_city")+" ";')
    for name, x, y, *_ in fact:
        # 既定は生産量を 50 に固定。--table-production は、各産業の表の productivity の値を渡す
        prod = TABLE_PRODUCTIVITY[name] if args.table_production else 50
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(ox + x, OY + y)}, "00{prod},{name}")+" ";')
    for a, b in zip(fact, fact[1:]):
        code.append(f's+=command_x(tool_link_factory).work(pl, {at(ox + a[1], OY + a[2])}, {at(ox + b[1], OY + b[2])}, "")+" ";')
    for sx, sy in stops:
        code.append(f's+=command_x(tool_build_station).work(pl, {at(ox + sx, OY + sy)}, "pak256_truck_stop")+" ";')
    print("place:", g.sq(" ".join(code) + " return s", timeout=90))


def trucks(g, args, ox, fact):
    """車庫を道の脇に置き、3 台を出す: 長物用が植林地 → 製材所（木材）、長物用が製材所 → 家具工場（板）、混載用が家具工場 → 家具店。"""
    dx, dy = ox + 10, OY + 12
    wait = "100" if args.wait_full else "0"
    code = ['local pl=player_x(0); local s="";',
            'local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) '
            'if (d.get_name()=="pak256_road_depot") { desc=d; break; }',
            f'command_x(tool_build_way).work(pl, {at(dx, dy - 1)}, {at(dx, dy)}, "pak256_road_city");',
            f's+=command_x.build_depot(pl, {at(dx, dy)}, desc)+" ";',
            f'local depot=depot_x({dx}, {dy}, 0);']
    legs = ((LOG, 0, 1), (LOG, 1, 2), (FURN, 2, 3))
    for veh, a, b in legs:
        ax, ay = ox + fact[a][5][0], OY + fact[a][5][1]  # 積む荷役所
        bx, by = ox + fact[b][4][0], OY + fact[b][4][1]  # 降ろす荷役所
        # 積むほう（a）で満載まで待たせるのは --wait-full のとき。降ろすほう（b）は待たない
        code.append(f'{{ local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) '
                    f'if (v.get_name()=="{veh}") veh=v; depot.append_vehicle(pl, convoy_x(0), veh); '
                    f'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
                    f'cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x({at(ax, ay)},{wait},0), '
                    f'schedule_entry_x({at(bx, by)},0,0)])); depot.start_convoy(pl, cnv); }}')
    print("trucks:", g.sq(" ".join(code) + " gui.close_all_windows(); return s", timeout=90))


def stocks(g, ox, fact):
    at_list = ",".join(f"[{ox + x},{OY + y}]" for _, x, y, *_ in fact)
    return g.sq(f'local s=""; foreach (a in [{at_list}]) {{ local f=factory_x(a[0],a[1]); s+=f.get_name()+":"; '
                'foreach (k,v in f.input) s+=" in_"+k+"="+v.get_storage()[0]; '
                'foreach (k,v in f.output) s+=" out_"+k+"="+v.get_storage()[0]; s+="; " } return s')


def place_of(rx, ry, speed):
    """編成の場所の種類（産業の西北の角からの差ではなく、区画の西の端からの差 rx・ry）。"""
    if speed == 0:
        return "stop"
    if rx == 8 and 4 <= ry <= 8:
        return "hill"
    if min(abs(rx - cx) + abs(ry - cy) for cx, cy in ((8, 3), (8, 11), (30, 11), (30, 5))) <= 1:
        return "corner"
    return "straight"


def bad_crop(img_path):
    """切り抜きに、画面の外の黒・下の状態バーの青が入っているか（入っていれば撮り直す。升の印は Game.capture が消す）。"""
    px = list(Image.open(img_path).convert("RGB").get_flattened_data())
    n = len(px)
    black = sum(1 for r, gr, b in px if r < 8 and gr < 8 and b < 8)
    bar = sum(1 for r, gr, b in px if abs(r - 112) < 12 and abs(gr - 176) < 12 and abs(b - 224) < 12)
    return black > n * 0.005 or bar > n * 0.002


def watch(g, args, ox, out, seconds, limit_per_key=2):
    """速さ 1 で、積んだ編成と空の編成が坂・曲がり・直線・荷役所にいる所を、見つけた順に撮る（種類ごとに limit_per_key 枚まで）。
    積載率は撮る前後の 2 回とも 0 より大きい（空は 2 回とも 0）ときだけ採る。"""
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); return 1")
    seen = {}
    end = time.time() + seconds
    while time.time() < end:
        for c in convoy_stats.convoys(g):
            key = (CARGO.get(c.number, "?"), "loaded" if c.load > 0 else "empty", place_of(c.x - ox, c.y - OY, c.speed))
            if seen.get(key, 0) >= limit_per_key:
                continue
            g.sq(f"gui.close_all_windows(); gui.jump(coord3d({c.x},{c.y},0)); return 1")
            time.sleep(0.3)
            name = f"{args.tag}_{key[0]}_{key[1]}_{key[2]}_{seen.get(key, 0)}"
            shot = os.path.join(out, name + ".png")
            g.capture(shot)
            now = {r.number: r for r in convoy_stats.convoys(g)}.get(c.number)
            ok = now is not None and (now.load > 0) == (c.load > 0)
            zoom = shot[:-4] + "_zoom.png"
            if not ok or not vc.keep_shot(shot, now.x - c.x, now.y - c.y):
                os.remove(shot)
                continue
            if bad_crop(zoom):
                print("[bad crop]", name, flush=True)
                os.remove(shot)
                os.remove(zoom)
                continue
            seen[key] = seen.get(key, 0) + 1
            print("[shot]", name, flush=True)
    return seen


def depot_window(g, args, ox, out):
    """車庫の窓を開いて撮る（車両の一覧で、2 種のトラックを見分けられるか）。車庫のタイルは、飛んだ画面の真ん中に出る。"""
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(ox + 10, OY + 12)}); return 1")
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
            shot = os.path.join(out, f"{args.tag}_depot.png")
            g.capture(shot)
            Image.open(shot).convert("RGB").crop((x, y, x + w, y + h)).save(shot)
            print("depot window:", box, flush=True)
            break
    g.sq("gui.close_all_windows(); return 1")


def chain(g, args, out):
    ox = args.ox
    fact, roads, stops = layout(args.layout)
    place(g, args, ox, fact, roads, stops)
    g.settle(40)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(5); gui.jump({at(ox + 17, OY + 7)}); return 1")  # 縮小して全体
    time.sleep(1.5)
    g.capture(os.path.join(out, f"{args.tag}_overview.png"))
    for name, jx, jy in (("sawmill", 12, 9), ("hill", 8, 6)):
        g.sq(f"gui.set_zoom(3); gui.jump({at(ox + jx, OY + jy)}); return 1")
        time.sleep(1.5)
        g.capture(os.path.join(out, f"{args.tag}_site_{name}.png"))
    trucks(g, args, ox, fact)
    g.settle(20)
    g.sq("gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    delivered = None
    while time.time() - start < args.minutes * 60:
        time.sleep(15)
        line = stocks(g, ox, fact)
        print(f"{int(time.time() - start)}s", line, flush=True)
        print("  ", convoy_stats.show(g), flush=True)
        store = line.split(";")[3]
        if delivered is None and "in_Moebel=" in store and not store.strip().endswith("in_Moebel=0"):
            delivered = int(time.time() - start)
            print(f"家具店に着いた {delivered}s", flush=True)
        if delivered is not None and time.time() - start > delivered + 90:  # 着いた後、もう少し往復させて収入をためる
            break
    print("final stocks:", stocks(g, ox, fact))
    print("final convoys:", convoy_stats.show(g))
    print("cash:", g.sq("return player_x(0).get_current_cash()"))
    depot_window(g, args, ox, out)
    seen = watch(g, args, ox, out, args.watch)
    print("seen:", sorted(seen))
    g.dialog("finances")
    time.sleep(2)
    g.capture(os.path.join(out, f"{args.tag}_finances.png"))
    g.sq("gui.close_all_windows(); return 1")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"))
    ap.add_argument("--save", default=SAVE)
    ap.add_argument("--out", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--wait-full", action="store_true")
    ap.add_argument("--layout", choices=LAYOUTS, default="spur", help="荷役所の作り（layout の説明）")
    ap.add_argument("--table-production", action="store_true")
    ap.add_argument("--minutes", type=int, default=12, help="走らせる実時間の分の上限（速さ 16。家具店に着いた後 90 秒で切り上げる）")
    ap.add_argument("--watch", type=int, default=150, help="最後に、速さ 1 で撮る実時間の秒")
    ap.add_argument("--ox", type=int, default=100, help="区画の西の端（z=0 の温帯に置くので 507 まで。512 以上は高さ 8 の降雪の台地で、この道具は置けない）")
    ap.add_argument("--tag", default="summer", help="画像の名前の先頭")
    ap.add_argument("--mcp-client", default=os.environ.get("MCP_CLIENT"))
    add_pak_argument(ap)
    add_drive_arguments(ap)
    ap.set_defaults(drive="right")  # 記録（wood_shoot.py）と同じ。左のままにするなら --drive left
    args = ap.parse_args(argv)
    if not args.env:
        sys.exit("検証環境を --env か PAK256_GAME_ENV で渡す")
    os.makedirs(args.out, exist_ok=True)
    with Game(args.env, args.save, args.port, client=args.mcp_client, pak_dir=args.pak,
              simuconf_extra=["show_names = 0"], **game_options(args)) as g:
        chain(g, args, args.out)
    if g.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
