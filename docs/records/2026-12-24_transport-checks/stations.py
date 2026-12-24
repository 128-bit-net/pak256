"""#1076 の行き止まりの駅・両側ホーム・モノレール貨物。python -X utf8 stations.py <worktree> <port> <仮の pak>"""
import os, sys, time

wt, port, pak = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sys.path.insert(0, os.path.join(wt, "tools"))
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
client = os.environ["SIMUTRANS_MCP_CLIENT"]
LIB = r'''
local pl = player_x(0); local out = "";
local function c(x, y) { return coord3d(x, y, 0); }
local function way(x1, y1, x2, y2, n) { local e = command_x(tool_build_way).work(player_x(0), c(x1, y1), c(x2, y2), n); return e == null ? "" : "[way " + e + "]"; }
local function stop(x, y, n) { local e = command_x(tool_build_station).work(player_x(0), c(x, y), n); return e == null ? "ok" : e; }
local function depot(x, y, n) { foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == n) return command_x.build_depot(player_x(0), c(x, y), d); return "no depot"; }
local function halt(x, y) { local h = tile_x(x, y, 0).get_halt(); return h ? h.get_name() : "-"; }
local function veh(wtype, n) { foreach (v in vehicle_desc_x.get_available_vehicles(wtype)) if (v.get_name() == n) return v; return null; }
local function run(dx, dy, wtype, cars, sched) {
  local d = depot_x(dx, dy, 0);
  d.append_vehicle(player_x(0), convoy_x(0), veh(wtype, cars[0]));
  local l = d.get_convoy_list(); local cnv = l[l.len() - 1];
  for (local i = 1; i < cars.len(); i++) d.append_vehicle(player_x(0), cnv, veh(wtype, cars[i]));
  cnv.change_schedule(player_x(0), schedule_x(wtype, sched));
  d.start_convoy(player_x(0), cnv);
  return cnv.id;
}
'''
# 行き止まりの駅: 向き (dx, dy) は終端 P から線路が伸びる向き。(px, py) は車庫の枝の向き
TERM = [("E", 100, 100, 1, 0, 0, 1), ("W", 160, 100, -1, 0, 0, 1), ("S", 190, 60, 0, 1, 1, 0), ("N", 210, 120, 0, -1, 1, 0),
        ("E-depart", 100, 130, 1, 0, 0, 1)]
term = ""
for name, x, y, dx, dy, px, py in TERM:
    p = lambda k: (x + k * dx, y + k * dy)
    bx, by = p(9)
    far = p(16)
    term += f'out += "{name}: " + way({x}, {y}, {p(19)[0]}, {p(19)[1]}, "pak256_rail");\n'
    term += f'out += way({bx}, {by}, {bx + 2 * px}, {by + 2 * py}, "pak256_rail");\n'
    term += f'out += "mid=" + stop({p(5)[0]}, {p(5)[1]}, "poc_terminal_station");\n'
    term += f'out += " end=" + stop({x}, {y}, "poc_terminal_station");\n'
    for k in (1, 2):
        term += f'out += " n{k}=" + stop({p(k)[0]}, {p(k)[1]}, "pak256_train_station");\n'
    for k in (15, 16, 17):
        term += f'stop({p(k)[0]}, {p(k)[1]}, "pak256_train_station");\n'
    term += f'out += " halt=" + halt({x}, {y}) + "/" + halt({p(2)[0]}, {p(2)[1]});\n'
    term += f'out += " depot=" + depot({bx + 2 * px}, {by + 2 * py}, "pak256_rail_depot");\n'
    a, b = f"schedule_entry_x(c({x}, {y}), ", f"schedule_entry_x(c({far[0]}, {far[1]}), "
    sched = f"[{a}0, 0), {b}100, 0)]" if name.endswith("depart") else f"[{b}0, 0), {a}100, 0)]"
    term += (f'out += " #" + run({bx + 2 * px}, {by + 2 * py}, wt_rail, ["pak256_diesel_loco", "pak256_railcar_trailer", '
             f'"pak256_railcar_trailer"], {sched}) + "#{name}; ";\n')

# 両側ホーム: 2 本の線（y と y+1）。上が仮の両側、下が今の駅。右は今の駅と仮の物を混ぜた並び
both = '''
out += way(100, 170, 130, 170, "pak256_rail"); for (local x = 100; x < 130; x++) out += way(x, 171, x + 1, 171, "pak256_rail");
foreach (x in [105, 106, 107]) out += "[" + stop(x, 170, "poc_both_station") + stop(x, 171, "pak256_train_station") + "]";
out += " halt=" + halt(105, 170) + "/" + halt(105, 171);
foreach (p in [[115, "pak256_train_station"], [116, "poc_both_station"], [117, "pak256_train_station"], [121, "poc_both_station"], [122, "poc_both_station"]]) out += " " + stop(p[0], 170, p[1]);
out += " mix=" + halt(115, 170) + "/" + halt(116, 170) + "/" + halt(117, 170);
// 付属の建物（拡張）を隣に置く
local ext = null; foreach (d in building_desc_x.get_building_list(building_desc_x.station)) if (d.get_name() == "pak256_approach_lights") ext = d;
out += " ext=" + stop(105, 169, "pak256_approach_lights") + "/" + halt(105, 169);
return out;
'''
# モノレールの貨物
mono = '''
out += way(300, 100, 330, 100, "pak256_monorail_track") + way(314, 100, 314, 102, "pak256_monorail_track");
out += " st=" + stop(303, 100, "poc_monorail_freight_station") + "/" + stop(326, 100, "poc_monorail_freight_station");
foreach (f in [["poc_furniture_source", 302, 97], ["pak256_furniture_store", 326, 97]]) {
  local e = command_x(tool_build_factory).work(player_x(0), c(f[1], f[2]), "0100," + f[0]);
  out += " " + f[0] + "=" + e;
}
out += " link=" + command_x(tool_link_factory).work(player_x(0), c(302, 97), c(326, 97), "");
out += " depot=" + depot(314, 102, "pak256_monorail_depot");
out += " #" + run(314, 102, wt_monorail, ["poc_monorail_wagon"], [schedule_entry_x(c(303, 100), 10, 0), schedule_entry_x(c(326, 100), 0, 0)]) + "#mono; ";
return out;
'''

with Game(os.environ["SIMUTRANS_CHECK"], "flat_1024_left_3", port, client=client, root=wt, extra_paks=(pak,)) as g:
    print("[term]", g.sq(LIB + term + "return out;", timeout=90), flush=True)
    print("[both]", g.sq(LIB + both, timeout=90), flush=True)
    print("[mono]", g.sq(LIB + mono, timeout=90), flush=True)
    g.sq("debug.set_game_speed(32); return 1")
    seen = {}
    Q = ('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); local t=c.get_transported_goods(); local r=c.get_revenue();'
         ' local tt=0; foreach (v in t) tt+=v; local rr=0; foreach (v in r) rr+=v; local w=c.get_loading_level();'
         ' s+=c.id+","+p.x+","+p.y+","+c.get_speed()+","+tt+","+rr+","+w+";" } return s')
    end = time.monotonic() + 60
    while time.monotonic() < end:
        for row in g.sq(Q).split(";"):
            if not row:
                continue
            f = row.split(",")
            h = seen.setdefault(f[0], {"trail": [], "max": [0, 0, 0]})
            pos = (int(f[1]), int(f[2]))
            if not h["trail"] or h["trail"][-1] != pos:
                h["trail"].append(pos)
            h["speed"] = int(f[3])
            for i, v in enumerate((f[4], f[5], f[6])):
                h["max"][i] = max(h["max"][i], int(float(v)))
        time.sleep(1)
    for i, h in seen.items():
        print("convoy", i, "last", h["trail"][-1], "speed", h["speed"], "transported,revenue,load", h["max"], "trail", h["trail"][-12:], flush=True)
    g.sq("debug.set_game_speed(1); return 1")
    for name, x, y in (("termE", 103, 100), ("termW", 157, 100), ("termS", 190, 63), ("termN", 210, 117),
                       ("both", 106, 171), ("mix", 118, 170), ("mono-src", 304, 99), ("mono-dst", 325, 99)):
        g.capture_at(os.path.join(HERE, f"1076-{name}.png"), x, y, zoom=0 if name.startswith("term") else 3)
    g.dialog("messages")
    time.sleep(1)
    g.capture(os.path.join(HERE, "1076-msg2.png"))
