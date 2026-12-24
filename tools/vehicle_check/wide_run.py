"""広軌の車両の確かめ（docs/vehicles.md の「広軌の車両」・#658）。MIT License。

本体を起動し、wide.nut で広軌の周回線（旅客の駅 2 つ・車庫・信号・街の道路との踏切）と、気動車・機関車 + 混載貨車の 2 つの編成を置く。
駅に停まった編成、踏切を渡る編成、信号の手前で止まった編成、車庫の前を撮り、早送りの後で、編成ごとの運んだ数と収支、財務の窓を出す。
`maglev` は本体の waytype 名（wt_maglev）で、アドオンの物の名前ではない。狭軌の narrow_run.py が手本。

    python -X utf8 tools/vehicle_check/wide_run.py --env <検証環境> --save flat_1024_left_3 --out <撮った絵の場所> --port 47820 [--snow]
    ... --side [--ns] [--snow]   標準軌の車両と広軌の車両を同じ並びの駅に止め、並べて撮る（--ns は南北の線）。ホームと車体の重なりもここで見る
    ... --freight-chain          木材の連鎖の最後の区間（家具工場 → 家具店）を広軌の機関車 + 混載貨車で運ぶ（混載貨車の積み降ろし）
    （--freight-chain は車両の名前で絞るので --lang ja 前提）
    ... --freight-chain --std    同じ区間を標準軌の機関車 + 混載貨車で運ぶ（運賃を広軌と比べる）。--timeline で作業用の写しの年代設定を有効にする（収支・運賃はこれで測る）
    ... --keep-raw               --side・--signals・--crossings の生の画面（*_z0.png・*_z3.png）を消さずに残す。--signals・--crossings・--side・--reject は 1 つずつ（同時に渡すと先頭の 1 つだけ）
    ... --reject                 標準軌の機関車を広軌の車庫へ入れて予定表を付けて出し、走り出せないことを見る（広軌の機関車を同じ車庫から出す対照つき）
    ... --signals [--part ew|ns] 信号の灯り（赤・青）と、先の列車で赤になる所・発車の動き
    ... --crossings              踏切の開いた絵と閉じた絵（街の道路・街どうしの道路・南北・標準軌との平面交差）

--snow は雪の台地（x=612〜・高さ 8）に敷く（街は置かない）。右側通行が既定（--drive left で戻せる）。ゲームの用意・起動・閉じ方は tools/game.py（docs/game-check.md）。
pak は build/pak/ の物（先に tools/build.py）。--pak で別のフォルダの pak を使える。信号の状態は tile.find_object(mo_signal).get_state()（0 赤・1 青・2 黄）で読む。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import launch  # noqa: E402
import convoy_stats  # noqa: E402
import narrow_run  # noqa: E402  駅の周りの建物（station_houses）
import wood_run  # noqa: E402  木材の連鎖の置き方（freight）

W, H = 24, 8
STATION_TOP, STATION_BOTTOM = 5, 15  # 駅の西の端（OX からの差）
CROSSING_X = 9
CAR, LOCO, WAGON = "pak256_wide_railcar", "pak256_wide_diesel_loco", "pak256_wide_mixed_wagon"


def jump(game, out, name, x, y, z, zoom=3):
    game.sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(0.4)
    game.capture(os.path.join(out, name + ".png"))


def say(text):
    print(text, flush=True)


def watch(game, args, ox, oy, z, out):
    """速さ 4 で見て、駅に停まった編成・踏切を渡る編成・信号の手前で止まった編成を見つけて撮る。"""
    want = {"station": None, "crossing": None, "signal": None}
    stations = ((ox + STATION_TOP, oy), (ox + STATION_BOTTOM, oy + H))
    signals = ((ox + 14, oy), (ox + 20, oy), (ox, oy + 3), (ox, oy + 6))
    game.sq("debug.set_game_speed(4); gui.set_zoom(3); return 1")
    end = time.time() + args.watch
    stopped_seen = []
    while time.time() < end and not all(want.values()):
        for c in convoy_stats.convoys(game):
            at_station = any(abs(c.y - sy) <= 0 and sx <= c.x <= sx + 3 for sx, sy in stations)
            if c.speed == 0 and at_station and want["station"] is None:
                want["station"] = (c.x, c.y)
            elif c.speed == 0 and not at_station and want["signal"] is None:
                near = [p for p in signals if abs(c.x - p[0]) + abs(c.y - p[1]) <= 3]
                if near:
                    want["signal"] = (c.x, c.y)
                    stopped_seen.append((c.x, c.y, near[0]))
            elif c.speed > 0 and abs(c.x - (ox + CROSSING_X)) <= 1 and abs(c.y - (oy + H)) <= 0 and want["crossing"] is None:
                want["crossing"] = (c.x, c.y)
            else:
                continue
            for key, pos in want.items():
                if pos == (c.x, c.y) and not os.path.exists(os.path.join(out, f"{key}.png")):
                    game.sq("debug.set_game_speed(1); return 1")
                    jump(game, out, key, c.x, c.y, z)
                    say(f"[wide] {key} {c.name} pos={c.x},{c.y} speed={c.speed} load={c.load}")
                    game.sq("debug.set_game_speed(4); return 1")
        time.sleep(0.2)
    say(f"[wide] 撮れた: {want} 信号の手前で止まった所: {stopped_seen}")


def build_line(game, args, pt, along0, across, z, way, depot, station, wt, consist):
    """1 本の線（along0 から +16）に、駅 3 升（along0+8〜10）・端の車庫を置き、consist の編成を駅の 2 升目と 3 升目の間で止まるよう走らせる。"""
    ox, oy = pt(along0, across)
    code = ['local pl=player_x(0); local s="";',
            f'local ds=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="{depot}") ds=d;']
    # 1 升ずつ敷く（docs/game-check.md）
    for a in range(0, 16):
        x0, y0 = pt(along0 + a, across)
        x1, y1 = pt(along0 + a + 1, across)
        code.append(f's+=command_x(tool_build_way).work(pl, coord3d({x0},{y0},{z}), coord3d({x1},{y1},{z}), "{way}")+" ";')
    for i in range(3):
        sx, sy = pt(along0 + 8 + i, across)
        code.append(f's+=command_x(tool_build_station).work(pl, coord3d({sx},{sy},{z}), "{station}")+" ";')
    dx, dy = pt(along0, across)
    code.append(f's+=command_x.build_depot(pl, coord3d({dx},{dy},{z}), ds)+" ";')
    e1, e2 = pt(along0 + 9, across), pt(along0 + 10, across)
    code.append(f'local pick=function(n){{ foreach (v in vehicle_desc_x.get_available_vehicles({wt})) if (v.get_name()==n) return v; return null; }}; '
                f'local depot=depot_x({dx},{dy},{z}); depot.append_vehicle(pl, convoy_x(0), pick("{consist[0]}")); '
                'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; ')
    for name in consist[1:]:
        code.append(f'depot.append_vehicle(pl, cnv, pick("{name}")); ')
    code.append(f'cnv.change_schedule(pl, schedule_x({wt}, [schedule_entry_x(coord3d({e1[0]},{e1[1]},{z}),100,0), schedule_entry_x(coord3d({e2[0]},{e2[1]},{z}),100,0)])); depot.start_convoy(pl, cnv); '
                'return s + " len=" + cnv.get_vehicles().len()')
    say(f"[side] {way}: " + game.sq(" ".join(code), timeout=90))


def side(game, args, ox, oy, z, out):
    """標準軌と広軌の車両を、同じ並びの駅に止めて並べて撮る。線は 4 本（5 升おき）: 標準軌の気動車 + 付随車、広軌の気動車 2 両、
    標準軌の機関車 + 混載貨車 2 両、広軌の機関車 + 混載貨車 2 両。駅は満載まで待つ予定表（街が無いので旅客は来ず、貨車も空のまま）で、編成は駅に止まり続ける。
    --ns なら南北の線（along = y）にする。"""
    ns = args.ns

    def pt(a, c):
        return (ox + c, oy + a) if ns else (ox + a, oy + c)

    lines = [  # (across, 道, 車庫, 駅, wt, 編成)
        (0, "pak256_rail", "pak256_rail_depot", "pak256_train_station", "wt_rail", ["pak256_railcar", "pak256_railcar_trailer"]),
        (5, "pak256_wide_rail", "pak256_wide_rail_depot", "pak256_wide_train_station", "wt_maglev", [CAR, CAR]),
        (10, "pak256_rail", "pak256_rail_depot", "pak256_freight_station", "wt_rail", ["pak256_diesel_loco", "pak256_mixed_wagon", "pak256_mixed_wagon"]),
        (15, "pak256_wide_rail", "pak256_wide_rail_depot", "pak256_wide_freight_station", "wt_maglev", [LOCO, WAGON, WAGON]),
    ]
    for across, way, depot, station, wt, consist in lines:
        build_line(game, args, pt, 0, across, z, way, depot, station, wt, consist)
    game.settle(20)
    game.sq("debug.set_game_speed(8); gui.set_zoom(3); return 1")
    end = time.time() + 240
    along = (lambda c: c.y) if ns else (lambda c: c.x)
    base = (oy if ns else ox)
    while time.time() < end:
        rows = convoy_stats.convoys(game)
        if len(rows) == 4 and all(c.speed == 0 and base + 7 <= along(c) <= base + 12 for c in rows):
            break
        time.sleep(1)
    say("[side] " + convoy_stats.show(game))
    game.sq("debug.set_game_speed(1); return 1")
    time.sleep(2)
    tag = "ns" if ns else "ew"
    # 4 本の線を 1 本ずつ、駅の真ん中の升（along 9）に飛んで撮る（拡大 3 = 等倍）。並べる画像は compose_side が作る
    for across, label in ((0, "std_railcar"), (5, "wide_railcar"), (10, "std_freight"), (15, "wide_freight")):
        x, y = pt(9, across)
        game.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},{z})); return 1")
        time.sleep(0.6)
        game.capture(os.path.join(out, f"raw_{tag}_{label}_z3.png"))
    compose_side(out, tag, args.snow, args.keep_raw)


FONT = "C:/Windows/Fonts/meiryo.ttc"  # 画像に焼き込む日本語の文字（Windows の標準の字体）
# 駅の真ん中の升が画面に写る位置（拡大 3 = 等倍。1600x900。jump の中心から少し下に寄る）。切り抜きの箱 (左, 上, 右, 下) と最近傍の拡大率
SIDE_CROPS = {"ew": (((610, 460, 1110, 720), 2, "x2"), ((780, 520, 1080, 680), 4, "x4")),
              "ns": (((680, 470, 1180, 730), 2, "x2"), ((700, 500, 1000, 660), 4, "x4"))}


def label_panel(im, text):
    """画像の左上に名前を焼き込む。"""
    from PIL import ImageDraw, ImageFont
    font = ImageFont.truetype(FONT, 18)
    d = ImageDraw.Draw(im)
    w = int(d.textlength(text, font=font))
    d.rectangle((0, 0, w + 12, 28), fill=(0, 0, 0))
    d.text((6, 3), text, fill=(255, 255, 255), font=font)
    return im


def compose_side(out, tag, snow, keep_raw=False):
    """撮った raw_<tag>_<線>_z3.png を、標準軌の車両（上）と広軌の車両（下）に縦に並べて side_<tag>_<種類>_<x2|x4>.png にする。
    駅の真ん中の升のまわりを切り抜き（SIDE_CROPS）、最近傍で拡大する。生の画面（raw_*）は消す（keep_raw なら残す）。"""
    from PIL import Image
    climate = "雪" if snow else "温帯"
    axis = "南北" if tag == "ns" else "東西"
    for kind, name in (("railcar", "気動車"), ("freight", "機関車 + 貨車")):
        for box, scale, suffix in SIDE_CROPS[tag]:
            panels = []
            for gauge, gname in (("std", "標準軌"), ("wide", "広軌")):
                with Image.open(os.path.join(out, f"raw_{tag}_{gauge}_{kind}_z3.png")) as im:
                    crop = im.convert("RGB").crop(box).resize(((box[2] - box[0]) * scale, (box[3] - box[1]) * scale), Image.NEAREST)
                panels.append(label_panel(crop, f"{gname}の{name}（{axis}・{climate}・等倍の {scale} 倍）"))
            sheet = Image.new("RGB", (panels[0].width, panels[0].height * 2 + 4), (255, 0, 255))
            sheet.paste(panels[0], (0, 0))
            sheet.paste(panels[1], (0, panels[0].height + 4))
            sheet.save(os.path.join(out, f"side_{tag}_{kind}_{suffix}.png"))
    for f in os.listdir(out):
        if f.startswith("raw_") and not keep_raw:
            os.remove(os.path.join(out, f))


def place_freight_chain(game, ox, std=False, rail=None):
    """木材の連鎖を置き、最後の区間の機関車 + 混載貨車を出す（std なら標準軌。rail は (線路, 車庫, 駅, waytype, 機関車, 貨車) で差し替える）。(産業の表, 駅の西の端 2 つ, 線の y) を返す。"""
    way, depot_name, station_name, wt = (("pak256_rail", "pak256_rail_depot", "pak256_freight_station", "wt_rail") if std
                                         else ("pak256_wide_rail", "pak256_wide_rail_depot", "pak256_wide_freight_station", "wt_maglev"))
    loco, wagon = (("pak256_diesel_loco", "pak256_mixed_wagon") if std else (LOCO, WAGON))
    if rail:
        way, depot_name, station_name, wt, loco, wagon = rail
    oy = wood_run.OY
    ns = argparse.Namespace(table_production=False, wait_full=False)
    fact, roads, stops = wood_run.layout("spur")
    if rail:  # モノレールは道と平面で交われないので、列車が運ぶ店の側の道と荷役所を敷かない
        roads = tuple(r for r in roads if r[0][0] < 30)
        stops = [st for st in stops if st[0] < 30]
    wood_run.place(game, ns, ox, fact, roads, stops)
    # 先の 2 区間（木材・板）はトラック。家具のトラックは出さない（家具は広軌の貨車が運ぶ）
    dx, dy = ox + 10, oy + 12
    code = ['local pl=player_x(0); local s="";',
            'local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="pak256_road_depot") { desc=d; break; }',
            f'command_x(tool_build_way).work(pl, coord3d({dx},{dy - 1},0), coord3d({dx},{dy},0), "pak256_road_city");',
            f's+=command_x.build_depot(pl, coord3d({dx},{dy},0), desc)+" ";', f'local depot=depot_x({dx}, {dy}, 0);']
    for veh, a, b in ((wood_run.LOG, 0, 1), (wood_run.LOG, 1, 2)):
        ax, ay = ox + fact[a][5][0], oy + fact[a][5][1]
        bx, by = ox + fact[b][4][0], oy + fact[b][4][1]
        code.append(f'{{ local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name()=="{veh}") veh=v; '
                    f'depot.append_vehicle(pl, convoy_x(0), veh); local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
                    f'cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(coord3d({ax},{ay},0),0,0), schedule_entry_x(coord3d({bx},{by},0),0,0)])); '
                    'depot.start_convoy(pl, cnv); }')
    say("[chain] trucks: " + game.sq(" ".join(code) + " return s", timeout=90))
    # 広軌の線: 工場の北 2 升の線（y = oy + 6）に、東西 17〜37。車庫は西の端、貨物の駅は工場の脇（x=22〜24）と店の脇（x=33〜35）
    y = oy + 6
    sa, sb = ox + 22, ox + 33
    wide = ['local pl=player_x(0); local s="";',
            'local ds=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="%s") ds=d;' % depot_name + '',
            f'for (local x={ox + 17}; x<{ox + 37}; x++) s+=command_x(tool_build_way).work(pl, coord3d(x,{y},0), coord3d(x+1,{y},0), "%s")+" ";' % way]
    for st in (sa, sb):
        for i in range(3):
            wide.append(f's+=command_x(tool_build_station).work(pl, coord3d({st + i},{y},0), "%s")+" ";' % station_name)
    wide.append(f's+=command_x.build_depot(pl, coord3d({ox + 17},{y},0), ds)+" ";')
    say("[chain] wide: " + game.sq(" ".join(wide) + " return s", timeout=90))
    game.settle(30)
    consist = ('local pick=function(n){ foreach (v in vehicle_desc_x.get_available_vehicles(%s)) if (v.get_name()==n)' % wt + ' return v; return null; }; '
               f'local depot=depot_x({ox + 17},{y},0); local pl=player_x(0); depot.append_vehicle(pl, convoy_x(0), pick("{loco}")); '
               'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
               f'depot.append_vehicle(pl, cnv, pick("{wagon}")); depot.append_vehicle(pl, cnv, pick("{wagon}")); '
               f'cnv.change_schedule(pl, schedule_x({wt}, [schedule_entry_x(coord3d({sa + 1},{y},0),25,0), schedule_entry_x(coord3d({sb + 1},{y},0),0,0)])); '
               'depot.start_convoy(pl, cnv); return cnv.get_vehicles().len()')
    say("[chain] consist len: " + str(game.sq(consist, timeout=60)))
    return fact, (sa, sb), y


def freight_chain(game, args):
    """木材の連鎖を置き、最後の区間（家具工場 → 家具店）を広軌の機関車 + 混載貨車で運ぶ（--std なら同じ区間を標準軌の物で運ぶ。運賃の比べ用）。"""
    std, ox = args.std, args.ox
    fact, (sa, sb), y = place_freight_chain(game, ox, std)
    game.sq("gui.close_all_windows(); gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    shot = False
    while time.time() - start < args.minutes * 60:
        time.sleep(15)
        say(f"{int(time.time() - start)}s {wood_run.stocks(game, ox, fact)}")
        rows = [c for c in convoy_stats.convoys(game) if ("wide" in c.name or "広軌" in c.name) != std and "トラック" not in c.name]
        say("   " + "; ".join(convoy_stats.describe(c) for c in rows))
        for c in rows:
            moved = c.goods and sum(c.goods) > 0
            if c.load > 0 and c.speed > 0 and not shot:
                game.sq("debug.set_game_speed(1); return 1")
                jump(game, args.out, "freight_loaded", c.x, c.y, 0)
                say(f"[wide] 積んで走る {c.name} pos={c.x},{c.y} load={c.load}")
                shot = True
                game.sq("debug.set_game_speed(16); return 1")
            if moved:
                say("[wide] 運んだ（運んだ数・収入あり）: " + convoy_stats.describe(c))
                if time.time() - start > 120:
                    args.minutes = 0
    game.sq("debug.set_game_speed(1); return 1")
    jump(game, args.out, "freight_station_a", sa + 1, y, 0)
    jump(game, args.out, "freight_station_b", sb + 1, y, 0)
    say("[wide] final: " + "; ".join(convoy_stats.describe(c) for c in convoy_stats.convoys(game)))
    game.dialog("finances")
    time.sleep(1)
    game.capture(os.path.join(args.out, "freight_finances.png"))
    game.sq("gui.close_all_windows(); return 1")


STATES = ('local s=""; foreach (c in world.get_convoy_list()) { local n=0; foreach (e in c.get_schedule().entries) n++; '
          's+=c.get_name()+":state="+c.get_state()+"@"+c.get_pos().x+","+c.get_pos().y+" schedule_entries="+n+" "; } return s')  # 予定表が付いたか（change_schedule は後から効く）


def reject(game, args, ox, oy, z, out):
    """標準軌の機関車を広軌の車庫に入れて、予定表を付けて出す。予定表が付いたか（change_schedule の戻りと get_schedule の駅の数。wide.nut が出す）と、
    車庫の外へ動くかを見る。対照として、同じ車庫から広軌の機関車を同じ予定表で出し、動くことも見る。"""
    head = f"OX <- {ox}; OY <- {oy}; Z <- {z}; CARS <- 0; FREIGHT <- 0; EXTRA <- 0; REJECT <- 1;\n"
    say("[wide] " + game.sq_file(os.path.join(HERE, "wide.nut"), head=head, timeout=120))
    game.settle(10)
    game.sq("debug.set_game_speed(8); return 1")
    for _ in range(4):
        time.sleep(10)
        say("[wide] 標準軌の機関車: " + convoy_stats.show(game) + " | " + game.sq(STATES))
    game.sq("debug.set_game_speed(1); return 1")
    jump(game, out, "reject_depot", ox - 1, oy + 1, z)
    # 対照: 広軌の機関車を同じ車庫から同じ予定表で出す
    TA, BA = ox + 5, ox + 15
    code = (f'local pl=player_x(0); local depot=depot_x({ox - 1},{oy + 1},{z}); local loco=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_maglev)) if (v.get_name()=="{LOCO}") loco=v; '
            'depot.append_vehicle(pl, convoy_x(0), loco); local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
            f'local rc=cnv.change_schedule(pl, schedule_x(wt_maglev, [schedule_entry_x(coord3d({TA + 1},{oy},{z}),0,0), schedule_entry_x(coord3d({BA + 1},{oy + H},{z}),0,0)])); '
            'local n=0; foreach (e in cnv.get_schedule().entries) n++; depot.start_convoy(pl, cnv); return "change_schedule=" + rc + " entries=" + n')
    say("[wide] 広軌の機関車（対照）: " + game.sq(code, timeout=60))
    game.sq("debug.set_game_speed(8); return 1")
    for _ in range(3):
        time.sleep(10)
        say("[wide] 両方: " + convoy_stats.show(game) + " | " + game.sq(STATES))
    game.sq("debug.set_game_speed(1); return 1")
    game.dialog("messages")
    time.sleep(1.5)
    game.capture(os.path.join(out, "reject_messages.png"), keep_mark=True)
    game.sq("gui.close_all_windows(); return 1")


# ---- 信号・踏切 ----

def make(g, dep, consist, entries, z):
    """車庫 dep=(x,y) に consist の車両を並べ、予定表 entries=[(x,y,積む割合)] を付けて出す。"""
    code = ["local pl=player_x(0); local z=%d;" % z,
            "local pick=function(n){ foreach (v in vehicle_desc_x.get_available_vehicles(wt_maglev)) if (v.get_name()==n) return v; return null; };",
            "local depot=depot_x(%d,%d,z);" % dep,
            'depot.append_vehicle(pl, convoy_x(0), pick("%s")); local list=depot.get_convoy_list(); local cnv=list[list.len()-1];' % consist[0]]
    code += ['depot.append_vehicle(pl, cnv, pick("%s"));' % n for n in consist[1:]]
    ents = ",".join("schedule_entry_x(coord3d(%d,%d,z),%d,0)" % e for e in entries)
    code.append("cnv.change_schedule(pl, schedule_x(wt_maglev, [%s])); depot.start_convoy(pl, cnv); return cnv.get_name() + \"|len=\" + cnv.get_vehicles().len();" % ents)
    return g.sq(" ".join(code), timeout=90)


def sig_states(g, pts):
    code = 'local r=""; foreach (p in [%s]) r += square_x(p[0],p[1]).get_ground_tile().find_object(mo_signal).get_state() + ","; return r' % ",".join(
        "[%d,%d]" % p for p in pts)
    return [int(v) for v in g.sq(code).strip().rstrip(",").split(",")]


def shot(g, out, name, x, y, zooms=(0, 3)):
    for zm in zooms:
        g.capture_at(os.path.join(out, "%s_z%d.png" % (name, zm)), x, y, zm)


def wait_for(g, pts, targets, limit, speed=2):
    """pts の信号のどれかが targets の状態になったら一時停止してインデックスを返す。"""
    cond = " || ".join("(i==%d && v==%d)" % (i, t) for i, t in enumerate(targets))
    code = ('local r=""; local hit=-1; local i=0; foreach (p in [%s]) { local v=square_x(p[0],p[1]).get_ground_tile().find_object(mo_signal).get_state(); '
            'r += v + ","; if (hit<0 && (%s)) hit=i; i++; } if (hit>=0) debug.pause(); return hit + ":" + r') % (
        ",".join("[%d,%d]" % p for p in pts), cond)
    g.sq("debug.set_game_speed(%d); return 1" % speed)
    end = time.time() + limit
    got = "-1:"
    while time.time() < end:
        got = g.sq(code).strip()
        hit = int(got.split(":")[0])
        if hit >= 0:
            return hit, got.split(":")[1]
        time.sleep(0.15)
    return -1, got


def resume(g, speed=1):
    g.sq("debug.set_game_speed(%d); return 1" % speed)


def compose_grid(out, cells, cols, size, scale, fname):
    """cells = [(ファイル名, 切り抜きの箱, 名前)] を cols 列の格子に並べて fname に書く。ファイルが無いコマは空ける。"""
    from PIL import Image
    pw, ph = size[0] * scale, size[1] * scale
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (pw * cols + 4 * (cols - 1), ph * rows + 4 * (rows - 1)), (255, 0, 255))
    for i, (name, box, text) in enumerate(cells):
        path = os.path.join(out, name)
        if not os.path.exists(path):
            continue
        with Image.open(path) as im:
            crop = im.convert("RGB").crop(box).resize((pw, ph), Image.NEAREST)
        sheet.paste(label_panel(crop, text), ((i % cols) * (pw + 4), (i // cols) * (ph + 4)))
    sheet.save(os.path.join(out, fname))


def box_at(cx, cy, w, h):
    return (cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)


def remove_raw(out, keep_raw):
    """撮った生の画面（*_z0.png・*_z3.png）を消す（keep_raw なら残す）。残すのは格子に並べた画像だけ。"""
    if not keep_raw:
        for n in os.listdir(out):
            if n.endswith(("_z0.png", "_z3.png")):
                os.remove(os.path.join(out, n))


def compose_signals(out, snow, keep_raw=False):
    """信号の撮影を 1 枚の格子（signals.png）にする。拡大 0（2 倍表示）の画面から、信号の柱のまわり（東西は (730, 660)、南北は (905, 705)）を 2 倍に拡大する。"""
    c = "雪" if snow else "温帯"
    ew, ns = box_at(740, 690, 520, 240), box_at(905, 715, 520, 240)
    cells = [("idle_ew_z0.png", ew, f"{c}・東西: 赤（列車なし）"), ("ew_green_0_z0.png", ew, f"{c}・東西: 青（列車が近づく）"),
             ("ew_red_wait_z0.png", ew, f"{c}・東西: 赤（先の区間に列車がいて停止中）"),
             ("idle_ns_z0.png", ns, f"{c}・南北（北へ走る）: 赤（列車なし）"), ("ns_green_0_z0.png", ns, f"{c}・南北: 青（列車が近づく）")]
    compose_grid(out, cells, 2, (520, 240), 2, "signals.png")
    remove_raw(out, keep_raw)


def compose_crossings(out, snow, keep_raw=False):
    """踏切の撮影を 1 枚の格子（crossings.png。左: 開、右: 閉。上から 街の道路・街どうしの道路・標準軌との平面交差・南北の街の道路）にする。"""
    c = "雪" if snow else "温帯"
    box = box_at(770, 740, 500, 280)
    cells = []
    for name, text in (("city", "街の道路"), ("inter", "街どうしの道路"), ("rail", "標準軌との平面交差"), ("city_ns", "南北の広軌 × 街の道路")):
        cells += [(f"{name}_open_z0.png", box, f"{c}・{text}: 開（列車なし）"), (f"{name}_closed_z0.png", box, f"{c}・{text}: 閉（列車が踏切の升にかかる）")]
    compose_grid(out, cells, 2, (500, 280), 2, "crossings.png")
    remove_raw(out, keep_raw)


def signals(g, args, ox, oy, z, out):
    say("scene: " + g.sq_file(os.path.join(HERE, "wide_signals.nut"), head="OX <- %d; OY <- %d; Z <- %d;\n" % (ox, oy, z), timeout=180))
    g.settle(10)
    g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")
    e1, e2, n1 = oy, oy + 5, ox + 38
    s_e1 = [(ox + 22, e1), (ox + 14, e1)]
    s_e2 = [(ox + 22, e2), (ox + 14, e2)]
    s_n1 = [(n1, oy + 16), (n1, oy + 8)]
    say("idle E1 %s E2 %s N1 %s" % (sig_states(g, s_e1), sig_states(g, s_e2), sig_states(g, s_n1)))
    shot(g, out, "idle_ew", ox + 22, e1)
    shot(g, out, "idle_ns", n1, oy + 16)
    if args.part != "ns":
        say("E1 train: " + make(g, (ox + 32, e1), [LOCO, WAGON], [(ox + 5, e1, 100), (ox + 6, e1, 100)], z))
        for i, (sx, sy) in enumerate(s_e1):
            hit, st = wait_for(g, s_e1[i:i + 1], [1], 120)
            c = convoy_stats.convoys(g)[-1]
            say("E1 green wait signal#%d at %d,%d: hit=%d states=%s convoy pos=%d,%d speed=%d" % (i, sx, sy, hit, st, c.x, c.y, c.speed))
            if hit >= 0:
                shot(g, out, "ew_green_%d" % i, sx, sy)
            resume(g)
        # E2: 先の列車を駅に止め、後の列車が赤の信号で止まるのを見る
        say("E2 A: " + make(g, (ox + 32, e2), [LOCO, WAGON], [(ox + 17, e2, 100), (ox + 18, e2, 100)], z))
        g.sq("debug.set_game_speed(4); return 1")
        end = time.time() + 150
        while time.time() < end:
            a = [c for c in convoy_stats.convoys(g) if c.y == e2 and c.x <= ox + 19]
            if a and a[0].speed == 0:
                break
            time.sleep(1)
        say("E2 states with A parked: %s" % sig_states(g, s_e2))
        shot(g, out, "ew_red_idle_blocked", ox + 22, e2)
        say("E2 B: " + make(g, (ox + 32, e2), [LOCO, WAGON], [(ox + 17, e2, 100), (ox + 18, e2, 100)], z))
        end = time.time() + 150
        stopped = None
        while time.time() < end:
            for c in convoy_stats.convoys(g):
                if c.y == e2 and ox + 20 <= c.x <= ox + 26 and c.speed == 0:
                    stopped = c
            if stopped:
                break
            time.sleep(0.5)
        g.sq("debug.set_game_speed(1); return 1")
        say("E2 B stopped: %s states=%s" % (stopped, sig_states(g, s_e2)))
        if stopped:
            shot(g, out, "ew_red_wait", ox + 22, e2)
        # A を消して先の区間を空ける（先頭が柱を過ぎて止まっている B は赤のままだった。原因は調べていない）
        say("E2 destroy A: " + g.sq('foreach (c in world.get_convoy_list()) { local p=c.get_pos(); if (p.y==%d && p.x<=%d) { c.destroy(player_x(0)); return "destroyed " + c.get_name(); } } return "not found"' % (e2, ox + 19)))
        resume(g)
        t0 = time.time()
        seq = 0
        while time.time() - t0 < 60 and seq < 4:
            for c in convoy_stats.convoys(g):
                if c.y == e2 and ox + 17 <= c.x <= ox + 27 and c.speed > 0 and seq < 4:
                    g.sq("debug.pause(); return 1")
                    say("E2 moving frame %d: t=%.1f pos=%d,%d speed=%d states=%s" % (seq, time.time() - t0, c.x, c.y, c.speed, sig_states(g, s_e2)))
                    shot(g, out, "ew_go_%d" % seq, ox + 22, e2, zooms=(3,))
                    seq += 1
                    resume(g)
                    time.sleep(0.8)
            time.sleep(0.1)
    if args.part != "ew":
        say("N1 train: " + make(g, (n1, oy + 29), [LOCO, WAGON], [(n1, oy + 2, 100), (n1, oy + 1, 100)], z))
        for i, (sx, sy) in enumerate(s_n1):
            hit, st = wait_for(g, s_n1[i:i + 1], [1], 120)
            c = convoy_stats.convoys(g)[-1]
            say("N1 green wait signal#%d at %d,%d: hit=%d states=%s convoy pos=%d,%d speed=%d" % (i, sx, sy, hit, st, c.x, c.y, c.speed))
            if hit >= 0:
                shot(g, out, "ns_green_%d" % i, sx, sy)
            resume(g)
    compose_signals(out, args.snow, args.keep_raw)


def crossings(g, args, ox, oy, z, out):
    say("scene: " + g.sq_file(os.path.join(HERE, "wide_crossings.nut"), head="OX <- %d; OY <- %d; Z <- %d;\n" % (ox, oy, z), timeout=240))
    g.settle(10)
    g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")
    # (名前, 踏切の升, 車庫, 駅の升)
    cs = [("city", (ox + 12, oy), (ox + 32, oy), (ox + 11, oy)),
          ("inter", (ox + 12, oy + 10), (ox + 32, oy + 10), (ox + 11, oy + 10)),
          ("rail", (ox + 12, oy + 20), (ox + 32, oy + 20), (ox + 11, oy + 20)),
          ("city_ns", (ox + 40, oy + 10), (ox + 40, oy - 1), (ox + 40, oy + 11))]
    for name, (cx, cy), _, _ in cs:
        say("crossing %s %d,%d: is_crossing wide=%s" % (name, cx, cy, g.sq("return square_x(%d,%d).get_ground_tile().get_way(wt_maglev).is_crossing()" % (cx, cy))))
        shot(g, out, "%s_open" % name, cx, cy)
    for name, _, dep, st in cs:
        say("%s train: %s" % (name, make(g, dep, [CAR] * 2, [(st[0], st[1], 100), (st[0], st[1], 100)], z)))
    g.sq("debug.set_game_speed(4); return 1")
    end = time.time() + 240
    while time.time() < end:
        got = convoy_stats.convoys(g)[-4:]
        if len(got) == 4 and all(c.speed == 0 and abs(c.x - st[0]) <= 1 and abs(c.y - st[1]) <= 1 for c, (_, _, _, st) in zip(got, cs)):
            break
        time.sleep(1)
    g.sq("debug.set_game_speed(1); return 1")
    time.sleep(2)
    say("parked: " + convoy_stats.show(g))
    for name, (cx, cy), _, _ in cs:
        shot(g, out, "%s_closed" % name, cx, cy)
        shot(g, out, "%s_closed_wide" % name, cx, cy, zooms=(3,))
    compose_crossings(out, args.snow, args.keep_raw)


def main():
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap)
    ap.add_argument("--snow", action="store_true", help="雪の台地（x=612〜・高さ 8）に敷く（街は置かない）")
    ap.add_argument("--reject", action="store_true", help="標準軌の機関車を広軌の車庫から出して、走り出せないことを見る（広軌の機関車の対照つき）")
    ap.add_argument("--side", action="store_true", help="標準軌と広軌の車両を同じ並びの駅に止めて並べて撮る")
    ap.add_argument("--keep-raw", action="store_true", help="--side の生の画面（raw_*）を消さずに残す（切り抜きの位置を決めるとき）")
    ap.add_argument("--ns", action="store_true", help="--side を南北の線にする")
    ap.add_argument("--signals", action="store_true", help="信号の灯りの赤・青と発車の動き")
    ap.add_argument("--part", default="all", choices=["all", "ew", "ns"], help="--signals で撮る線（東西か南北だけ）")
    ap.add_argument("--crossings", action="store_true", help="踏切の開いた絵と閉じた絵")
    ap.add_argument("--freight-chain", action="store_true", help="木材の連鎖の最後の区間を広軌の貨車で運ぶ（混載貨車の積み降ろし）")
    ap.add_argument("--std", action="store_true", help="--freight-chain を標準軌の機関車 + 混載貨車にする（運賃を広軌と比べる）")
    ap.add_argument("--timeline", action="store_true", help="作業用の写しの年代設定を有効にする（収支・運賃は有効にして測る。docs/game-check.md）")
    ap.add_argument("--minutes", type=int, default=12, help="--freight-chain で走らせる実時間の分の上限（速さ 16）")
    ap.add_argument("--ox", type=int, default=100, help="--freight-chain の区画の西の端（wood_run.py と同じ）")
    ap.add_argument("--cars", type=int, default=2, help="気動車の両数")
    ap.add_argument("--extra", type=int, default=2, help="機関車 + 混載貨車 1 両の編成を続けて出す数（信号の手前で待つ場面を作る）")
    ap.add_argument("--freight", type=int, default=2, help="機関車が引く混載貨車の両数")
    ap.add_argument("--watch", type=float, default=300.0, help="撮る場面を探す実時間の秒")
    ap.add_argument("--run", type=float, default=90.0, help="収支を見る前の早送りの秒（速さ 64）")
    ap.set_defaults(drive="right")  # 記録（段 1〜4）と同じ右側通行。左のままにするなら --drive left
    args = ap.parse_args()
    launch.require_env(args)
    if args.timeline:
        import balance_run
        balance_run.patch_prepare()
    os.makedirs(args.out, exist_ok=True)
    ox, oy, z = (612, 100, 8) if args.snow else (100, 100, 0)
    phases = {"side": side, "signals": signals, "crossings": crossings}
    chosen = [k for k in phases if getattr(args, k)]
    if args.freight_chain:
        with launch.open_game(args, simuconf_extra=["show_names = 0"]) as game:
            freight_chain(game, args)
        if game.left_over:
            sys.exit(1)
        return
    if chosen or args.reject:
        with launch.open_game(args, simuconf_extra=["show_names = 0"]) as game:
            say("drive_left=" + str(game.sq("return settings.get_drive_on_left()")))
            if args.reject:
                reject(game, args, ox, oy, z, args.out)
            else:
                phases[chosen[0]](game, args, ox, oy, z, args.out)
            game.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")
        if game.left_over:
            sys.exit(1)
        return
    with launch.open_game(args) as game:
        head = f"OX <- {ox}; OY <- {oy}; Z <- {z}; CARS <- {args.cars}; FREIGHT <- {args.freight}; EXTRA <- {args.extra}; REJECT <- 0;\n"
        say("[wide] " + game.sq_file(os.path.join(HERE, "wide.nut"), head=head, timeout=120))
        if not args.snow:
            # 街は線路を敷いた後に置く（先に置くと、街の建物が線の通り道をふさぐことがある）
            say("[city] " + game.sq_file(os.path.join(HERE, "wide_city.nut"), head=head, player_nr=1))
            say("[houses] " + narrow_run.station_houses(game, (ox, oy - 2, ox + W, oy + H + 2)))
        game.settle(25)
        game.sq("debug.set_game_speed(1); gui.set_zoom(3); return 1")
        jump(game, args.out, "depot", ox - 1, oy + 1, z)
        watch(game, args, ox, oy, z, args.out)
        game.sq("debug.set_game_speed(64); return 1")
        time.sleep(args.run)
        game.sq("debug.set_game_speed(1); return 1")
        say("[wide] " + convoy_stats.show(game))
        game.dialog("finances")
        time.sleep(1)
        game.capture(os.path.join(args.out, "finances.png"))
        game.sq("gui.close_all_windows(); return 1")
    if game.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
