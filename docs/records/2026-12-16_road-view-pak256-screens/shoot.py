"""#595: pak256 の道路で、車両の車線との見え方・曲がり・停留所・歩行者を撮る。MIT License。

使い方（リポジトリの直下から。先に tools/build.py を流す）:
    python -X utf8 docs/records/2026-12-16_road-view-pak256-screens/shoot.py <検証環境> <ポート>
撮った画像は work/595/ に出る。右側通行、flat_1024_left_3、拡大 3。
曲がりの輪（温帯の街の道路・街どうしの道路、雪の台地の街の道路）にバス・郵便のトラック・石炭のトラックを走らせ、
別の場所の歩道の付いた街の道路に街・バス停・車庫を置いて歩行者を待つ。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port = sys.argv[1], int(sys.argv[2])
OUT = os.path.abspath("work/595")
os.makedirs(OUT, exist_ok=True)
VEHICLES = ("pak256_bus", "pak256_mail_truck", "pak256_coal_truck")

LOOP = r'''
local pl = player_x(0); local s = "";
local x0 = OX, x1 = OX + 10, y0 = OY, y1 = OY + 6, z = OZ;
foreach (c in [[x0,y0,x1,y0],[x1,y0,x1,y1],[x0,y1,x1,y1],[x0,y0,x0,y1]])
  s += "road=" + command_x(tool_build_way).work(pl, coord3d(c[0],c[1],z), coord3d(c[2],c[3],z), WAY) + " ";
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_road_depot") depot_desc = d;
command_x(tool_build_way).work(pl, coord3d(x0+5,y0,z), coord3d(x0+5,y0-1,z), WAY);
s += "depot=" + command_x.build_depot(pl, coord3d(x0+5,y0-1,z), depot_desc) + " ";
local depot = depot_x(x0+5, y0-1, z);
local cw = [coord3d(x0,y0,z), coord3d(x1,y0,z), coord3d(x1,y1,z), coord3d(x0,y1,z)];
local ccw = [coord3d(x0,y1,z), coord3d(x1,y1,z), coord3d(x1,y0,z), coord3d(x0,y0,z)];
foreach (p in [["pak256_bus", cw], ["pak256_mail_truck", ccw], ["pak256_coal_truck", cw]]) {
  local v = null;
  foreach (d in vehicle_desc_x.get_available_vehicles(wt_road)) if (d.get_name() == p[0]) v = d;
  depot.append_vehicle(pl, convoy_x(0), v);
  local list = depot.get_convoy_list(); local cnv = list[list.len()-1];
  local e = []; foreach (c in p[1]) e.append(schedule_entry_x(c, 0, 0));
  cnv.change_schedule(pl, schedule_x(wt_road, e));
  depot.start_convoy(pl, cnv);
  s += "[" + p[0] + "] ";
}
return s;
'''

POS = ('local s=""; foreach (c in world.get_convoy_list()) { local v=c.get_vehicles(); local p=c.get_pos(); '
       's += v[0].get_name() + ":" + p.x + "," + p.y + " " } return s')
LOOPS = (("city", 140, 60, 0, "pak256_road_city"), ("inter", 140, 90, 0, "pak256_road_inter"),
         ("snow", 652, 60, 8, "pak256_road_city"))


def shot_when(g, tag, ox, oy, targets, limit=150):
    """targets の升のどれかに車両が来たら、その升へ飛んで撮る。升ごとに、車両の種類につき 1 枚。"""
    done, want = set(), {(t, n) for t in targets for n in VEHICLES}
    end = time.monotonic() + limit
    while time.monotonic() < end and done != want:
        for item in g.sq(POS).split():
            name, xy = item.rsplit(":", 1)
            x, y = (int(v) for v in xy.split(","))
            key = ((x - ox, y - oy), name)
            if key in want and key not in done:
                g.capture_at(f"{OUT}/{tag}_{name[7:]}_{x - ox}_{y - oy}.png", x, y)
                done.add(key)
                break
        time.sleep(0.2)
    print(tag, "shots", len(done), "/", len(want))


with Game(env, "flat_1024_left_3", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    for tag, ox, oy, oz, way in LOOPS:
        print(tag, g.sq(f'OX <- {ox}; OY <- {oy}; OZ <- {oz}; WAY <- "{way}"; ' + " ".join(LOOP.split("\n")), timeout=60))
    g.settle(20)
    for tag, ox, oy, _, _ in LOOPS:
        shot_when(g, tag, ox, oy, [(3, 0), (3, 6), (10, 3), (0, 3), (10, 0), (0, 0), (10, 6), (0, 6)])
    for tag, ox, oy, _, _ in LOOPS[:2]:
        g.capture_at(f"{OUT}/{tag}_empty_late.png", ox + 3, oy + 6)  # 線の位置を測る直線
    print(g.city_road(50, 160, 110, 160))
    with open("tools/vehicle_check/road_stop_bus.nut", encoding="utf-8") as f:
        nut = f.read().replace("ay = 60", "ay = 160").replace("by = 60", "by = 160")
    print(g.sq(nut, timeout=60))
    g.settle(30)
    scan = ('local s=""; for(local x=50;x<=110;x++) for(local y=155;y<=165;y++){ local t=square_x(x,y).get_ground_tile(); '
            'if (t.find_object(mo_pedestrian) && t.get_way_dirs(wt_road)==10) s+=x+","+y+" "; } return s')
    n = 0
    for _ in range(90):
        found = g.sq(scan).split()
        if found:
            x, y = found[0].split(",")
            g.capture_at(f"{OUT}/ped_{n}.png", int(x), int(y))
            n += 1
            if n == 6:
                break
        time.sleep(2)
    g.capture_at(f"{OUT}/stop_a.png", 60, 160)
    g.capture_at(f"{OUT}/stop_b.png", 100, 160)
