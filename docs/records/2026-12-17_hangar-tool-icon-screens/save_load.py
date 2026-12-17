"""#590: 3×3 の格納庫（建物・車庫・機体）を置いて保存し、別のゲームで読み込んで比べる。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-17_hangar-tool-icon-screens/save_load.py <検証環境> <ポート> <出力フォルダ>
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。地図は flat_512_left_v64（通行の向きは合わせない）。

流れ: 空港 A・B（tools/vehicle_check/air.nut。1 機が A と B の駅を往復する）の駅の南に 3×3 の格納庫を建て、
口の升（建物を建てると空く）に誘導路を引いて車庫を置き、機体を 1 機入れる → 保存 → 保存データだけを写した
検証環境の写しで読み込んで、置いた物と車庫の機体を比べる → 機体を出し、予定表に車庫の升を入れて戻す。
"""
import glob
import os
import shutil
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
HEAD = "AX <- 60; AY <- 100; BX <- 150; BY <- 100; LEN <- 18;\n"
with open("tools/vehicle_check/air.nut", encoding="utf-8") as f:
    AIR = f.read()
NX, NY = 64, 106            # 3×3 の北西の角。A の駅の升 (65..67, 105) の南に接する
BX_, BY_ = NX + 1, NY + 2   # 口の升（南の側の真ん中）。ここに車庫を置く
STOP_A, STOP_B = (66, 105), (156, 105)
WAY = r'''
function way(a, b, name) {
  local e = command_x(tool_build_way).work(player_x(0), a, b, name);
  return e == null ? "" : "[" + name + ": " + e + "]";
}
'''
HANGAR = WAY + f'''
local e = command_x(tool_build_station).work(player_x(0), coord3d({NX}, {NY}, 0), "pak256_hangar_3x3");
local s = "hangar=" + e + ";";
for (local y = {NY} - 1; y <= {NY} + 3; y++) {{ for (local x = {NX} - 1; x <= {NX} + 3; x++) {{
  s += (tile_x(x, y, 0).find_object(mo_building) != null) ? "B" : ".";
}} s += "\\n"; }}
return s;
'''
BAY = WAY + f'''
local s = "";
s += way(coord3d({BX_}, {BY_}, 0), coord3d({BX_}, {BY_ + 1}, 0), "pak256_taxiway");
s += way(coord3d({BX_}, {BY_ + 1}, 0), coord3d(73, {BY_ + 1}, 0), "pak256_taxiway");
s += way(coord3d(73, {BY_ + 1}, 0), coord3d(73, 103, 0), "pak256_taxiway");
local dd = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_hangar_3x3_bay") dd = d;
local e = command_x.build_depot(player_x(0), coord3d({BX_}, {BY_}, 0), dd);
return s + "bay=" + e + ";";
'''
PLANE = f'''
local pl = player_x(0);
local depot = depot_x({BX_}, {BY_}, 0);
local plane = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == "pak256_airliner") plane = v;
depot.append_vehicle(pl, convoy_x(0), plane);
return "in_bay=" + depot.get_convoy_list().len();
'''
STATE = f'''
local s = "";
local d = depot_x({BX_}, {BY_}, 0);
s += "depot_valid=" + d.is_valid() + " convoys_in_bay=" + d.get_convoy_list().len() + "\\n";
s += "bay_tile depot=" + (tile_x({BX_}, {BY_}, 0).find_object(mo_depot_air) != null) + "\\n";
local n = 0;
for (local y = {NY}; y <= {NY} + 2; y++) for (local x = {NX}; x <= {NX} + 2; x++) if (tile_x(x, y, 0).find_object(mo_building) != null) n++;
s += "hangar building tiles (mouth tile excluded): " + n + " (expect 8)\\n";
local nc = 0; foreach (c in world.get_convoy_list()) nc++;
s += "convoys total=" + nc + "\\n";
s += "cash=" + player_x(0).get_current_cash() + "\\n";
return s;
'''
POS = ('local s=""; foreach (c in world.get_convoy_list()) {{ local p = c.get_pos(); s += c.get_state()+"@"+p.x+","+p.y+" "; }} '
       'local d = depot_x({0}, {1}, 0); return s + "in_bay=" + d.get_convoy_list().len()').format(BX_, BY_)
# 予定表（駅 A・B）。車庫の升を入れずに出す。出した後に、駅 A と車庫の升の 2 項目へ替えて戻す
OUT = (f'local d = depot_x({BX_}, {BY_}, 0); local c = d.get_convoy_list()[0]; '
       f'c.change_schedule(player_x(0), schedule_x(wt_air, [schedule_entry_x(coord3d({STOP_A[0]}, {STOP_A[1]}, 0), 0, 0), '
       f'schedule_entry_x(coord3d({STOP_B[0]}, {STOP_B[1]}, 0), 0, 0)])); return d.start_convoy(player_x(0), c)')
BACK = ('local r = ""; foreach (c in world.get_convoy_list()) { if (c.get_state() != 0) { r += c.change_schedule(player_x(0), '
        f'schedule_x(wt_air, [schedule_entry_x(coord3d({STOP_A[0]}, {STOP_A[1]}, 0), 0, 0), '
        f'schedule_entry_x(coord3d({BX_}, {BY_}, 0), 0, 0)])) + " "; ' + '} } return r')


def sq(label, code):
    r = g.sq(code, timeout=120)
    print(label, "->", r, flush=True)
    return r


work1 = os.path.join(out, "_w")
with Game(env, "flat_512_left_v64", port, work=work1, keep=True, simuconf_extra=["show_names = 0"]) as g:
    sq("air", HEAD + AIR)
    g.settle(20)
    sq("hangar", HANGAR)
    sq("bay", BAY)
    g.settle(20)
    sq("plane", PLANE)
    before = sq("state_before", STATE)
    g.capture_at(os.path.join(out, "before_save.png"), BX_, BY_ - 1, 3)
    print("save ->", g.sq('world.save_game("h590"); return 1', timeout=90), flush=True)
    time.sleep(8)
if g.left_over:
    sys.exit(1)

# 読み込む側: 保存データだけを写した検証環境の写し（検証環境には書かない）
env2 = os.path.join(out, "_env2")
shutil.rmtree(env2, ignore_errors=True)
os.makedirs(os.path.join(env2, "save"))
with open(os.path.join(env2, game.MARK), "w", encoding="utf-8") as f:
    f.write("save_load.py\n")
shutil.copyfile(os.path.join(env, game.EXE), os.path.join(env2, game.EXE))
for dll in glob.glob(os.path.join(env, "*.dll")):
    shutil.copyfile(dll, os.path.join(env2, os.path.basename(dll)))
for d in game.ENV_DIRS:
    if os.path.isdir(os.path.join(env, d)):
        shutil.copytree(os.path.join(env, d), os.path.join(env2, d))
shutil.copyfile(glob.glob(os.path.join(work1, "save", "h590*"))[0], os.path.join(env2, "save", "h590.sve"))
with Game(env2, "h590", port, work=os.path.join(out, "_w2"), keep=True, rewrite_roads=False, simuconf_extra=["show_names = 0"]) as g:
    after = sq("state_after", STATE)
    print("same state:", before == after)
    g.capture_at(os.path.join(out, "after_load.png"), BX_, BY_ - 1, 3)
    print("out ->", g.sq(OUT))
    g.sq("debug.set_game_speed(16); return 1")
    for i in range(12):
        time.sleep(8)
        print(i, g.sq(POS), flush=True)
        if i == 4:
            print("back ->", g.sq(BACK))
    g.sq("debug.set_game_speed(1); return 1")
if g.left_over:
    sys.exit(1)
print("done")
