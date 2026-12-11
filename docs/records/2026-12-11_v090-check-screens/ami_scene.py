"""MIT License。AMI の物（v0.8.0 の zip にしか無い物）を 1 種ずつ置いた場面を作り、物の一覧を出して保存する（make）。
今の zip で読んで同じ一覧を出す（load）。作業ディレクトリは work/337/src（v0.8.0 の tools を使う）。

使い方: python -X utf8 ../ami_scene.py make <env> <port>   /  load <env の写し> <port> <v070|ci>
"""
import json
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

GROUND = ["ami_road_local", "ami_road_general", "ami_road_trunk", "ami_road_expressway", "ami_sidewalk",
          "ami_sidewalk_asphalt", "ami_sidewalk_brick", "ami_sidewalk_tile", "ami_rail_ballast", "ami_rail_concrete",
          "ami_rail_ladder", "ami_rail_slab", "ami_rail_turntable", "ami_tram", "ami_narrow_ballast", "ami_narrow_wood",
          "ami_maglev_guideway_single", "ami_maglev_beam", "ami_maglev_tube_single", "ami_monorail_straddle",
          "ami_monorail_suspended_center", "ami_canal", "ami_canal_scenic", "ami_mark_center_yellow", "ami_mark_lane4",
          "ami_describe_red", "ami_pier_road", "ami_pier_rail", "ami_embankment_front"]
ELEV = ["ami_road_local_elev_single", "ami_road_general_elev_single", "ami_road_expressway_elev_single",
        "ami_rail_ballast_elev_single", "ami_rail_slab_elev_single", "ami_maglev_guideway_elev_single",
        "ami_monorail_straddle_elev_center", "ami_sidewalk_elev"]
# (way, wayobj)
WAYOBJ = [("ami_tram", "ami_tram_catenary"), ("ami_road_local", "ami_wall_road_single"),
          ("ami_rail_ballast", "ami_wall_rail_single_catenary"), ("ami_rail_slab", "ami_wall_rail_single"),
          ("ami_sidewalk", "ami_wall_sidewalk_single"), ("ami_monorail_straddle", "ami_monorail_power")]
CROSS = [("ami_road_local", "ami_rail_ballast"), ("ami_canal", "ami_rail_slab"), ("ami_canal", "ami_road_general")]
SIGNS = ["ami_sign_stop", "ami_sign_one_way", "ami_sign_speed_40", "ami_sign_crosswalk", "ami_sign_min_50"]
BRIDGES = ["ami_road_local_bridge", "ami_road_general_bridge", "ami_rail_ballast_bridge", "ami_rail_slab_bridge"]
TUNNELS = [("ami_road_local", "ami_road_local_tunnel"), ("ami_rail_ballast", "ami_rail_ballast_tunnel"),
           ("ami_monorail_straddle", "ami_monorail_straddle_tunnel"), ("ami_narrow_ballast", "ami_narrow_ballast_tunnel"),
           ("ami_maglev_guideway_single", "ami_maglev_guideway_tunnel")]
DEPOTS = [("ami_road_depot", "ami_road_local", "wt_road", "pak256_bus"),
          ("ami_rail_depot", "ami_rail_ballast", "wt_rail", "pak256_diesel_loco"),
          ("ami_tram_depot", "ami_tram", "wt_tram", "pak256_tram"),
          ("ami_monorail_depot", "ami_monorail_straddle", "wt_monorail", "pak256_monorail"),
          ("ami_canal_depot", "ami_canal", "wt_water", "pak256_ferry"),
          ("ami_narrow_depot", "ami_narrow_ballast", "wt_narrowgauge", None),
          ("ami_maglev_depot", "ami_maglev_guideway_single", "wt_maglev", None)]
BUILDINGS = []
# SCENE=main は maglev と narrow を除く。SCENE=narrow・maglev はその物だけ。
SCENE = os.environ.get("SCENE", "main")


def keep(names):
    if SCENE == "main":
        return [n for n in names if not any(w in str(n) for w in ("narrow", "maglev"))]
    return [n for n in names if SCENE in str(n)]


GROUND, ELEV, WAYOBJ, CROSS, SIGNS, BRIDGES, TUNNELS, DEPOTS = (keep(v) for v in (GROUND, ELEV, WAYOBJ, CROSS, SIGNS, BRIDGES, TUNNELS, DEPOTS))
X0 = 40
PROBE = {}  # 名前 -> [(x, y, z)]


def squirrel():
    """場面を置く Squirrel の命令を、小分けにして返す（1 呼び出しが長くならないように）。"""
    out = []
    head = 'local pl = player_x(0); local s = ""; local c = function(a,b,z) { return coord3d(a,b,z); };\n'
    way = lambda a, b, name: f'command_x(tool_build_way).work(pl, {a}, {b}, "{name}")'
    y = 40
    code = []
    for n in GROUND:
        code.append(f's += "{n}=" + {way(f"c({X0},{y},0)", f"c({X0 + 6},{y},0)", n)} + "; ";')
        PROBE["way " + n] = [(X0 + 3, y, 0)]
        y += 4
        if len(code) == 8:
            out.append(head + "\n".join(code) + "\nreturn s;")
            code = []
    if code:
        out.append(head + "\n".join(code) + "\nreturn s;")
    # 高架
    y, code = 40, []
    for n in ELEV:
        code.append(f's += "{n}=" + {way(f"c({X0 + 12},{y},0)", f"c({X0 + 18},{y},0)", n)} + "; ";')
        PROBE["elev " + n] = [(X0 + 15, y, z) for z in (0, 1, 2)]
        y += 4
    out.append(head + "\n".join(code) + "\nreturn s;")
    # way-object
    y, code = 80, []
    for w, o in WAYOBJ:
        code.append(f's += "{w}=" + {way(f"c({X0 + 12},{y},0)", f"c({X0 + 18},{y},0)", w)} + "; ";')
        code.append(f's += "{o}=" + command_x.build_wayobj(pl, c({X0 + 12},{y},0), c({X0 + 18},{y},0), wayobj_desc_x("{o}")) + "; ";')
        PROBE["wayobj " + o + " on " + w] = [(X0 + 15, y, 0)]
        y += 4
    out.append(head + "\n".join(code) + "\nreturn s;")
    # 踏切（先の道を横に敷き、後の道を縦に通す）
    y, code = 108, []
    for a, b in CROSS:
        x = X0 + 15
        code.append(f's += "{a}=" + {way(f"c({X0 + 12},{y},0)", f"c({X0 + 18},{y},0)", a)} + "; ";')
        code.append(f's += "{a}x{b}=" + {way(f"c({x},{y - 2},0)", f"c({x},{y + 2},0)", b)} + "; ";')
        PROBE[f"crossing {a} x {b}"] = [(x, y, 0)]
        y += 8
    out.append(head + "\n".join(code) + "\nreturn s;")
    # 標識
    y, code = 134, []
    for n in SIGNS:
        code.append(f's += "road=" + {way(f"c({X0 + 12},{y},0)", f"c({X0 + 18},{y},0)", "ami_road_local")} + "; ";')
        code.append(f's += "{n}=" + command_x(tool_build_roadsign).work(pl, c({X0 + 15},{y},0), "{n}") + "; ";')
        PROBE["sign " + n] = [(X0 + 15, y, 0)]
        y += 4
    out.append(head + "\n".join(code) + "\nreturn s;")
    # 橋（地上から地上へ）
    y, code = 160, []
    for n in BRIDGES:
        w = n.replace("_bridge", "")
        code.append(f's += "{w}=" + {way(f"c({X0},{y},0)", f"c({X0 + 3},{y},0)", w)} + "; ";')
        code.append(f's += "{n}=" + command_x.build_bridge(pl, c({X0 + 3},{y},0), c({X0 + 8},{y},0), bridge_desc_x("{n}")) + "; ";')
        PROBE["bridge " + n] = [(x, y, z) for x in (X0 + 4, X0 + 6) for z in (0, 1)]
        y += 6
    out.append(head + "\n".join(code) + "\nreturn s;")
    # トンネル（丘を作って抜く）
    y, code = 190, []
    for w, t in TUNNELS:
        code.append(f'for (local k = 0; k < 2; k++) for (local x = {X0 + 10}; x <= {X0 + 15}; x++) for (local yy = {y - 1}; yy <= {y + 2}; yy++) command_x.grid_raise(pl, c(x, yy, 0));')
        code.append(f's += "{w}=" + {way(f"c({X0},{y},0)", f"c({X0 + 9},{y},0)", w)} + "; ";')
        code.append(f's += "{t}=" + command_x(tool_build_tunnel).work(pl, c({X0 + 9},{y},0), "{t}") + "; ";')
        PROBE["tunnel " + t] = [(x, y, 0) for x in (X0 + 9, X0 + 10)]
        out.append(head + "\n".join(code) + "\nreturn s;")
        code = []
        y += 10
    # 車庫（行き止まりに置き、車両があれば入れる）
    y = 250
    for d, w, wt, veh in DEPOTS:
        c_ = f'c({X0},{y + 1},0)'
        code = [f's += "{w}=" + {way(f"c({X0},{y},0)", f"c({X0 + 6},{y},0)", w)} + "; ";',
                f's += "{w}d=" + {way(c_, f"c({X0},{y},0)", w)} + "; ";',
                f'local dd = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) if (b.get_name() == "{d}") dd = b;',
                f's += "{d}=" + (dd == null ? "no desc" : command_x.build_depot(pl, {c_}, dd)) + "; ";']
        if veh:
            code.append(f'local car = null; foreach (v in vehicle_desc_x.get_available_vehicles({wt})) if (v.get_name() == "{veh}") car = v;'
                        f'if (car == null) s += "no vehicle {veh}; "; else {{ depot_x({X0},{y + 1},0).append_vehicle(pl, convoy_x(0), car);'
                        f' s += "in depot=" + depot_x({X0},{y + 1},0).get_convoy_list().len() + "; "; }}')
        PROBE["depot " + d] = [(X0, y + 1, 0), (X0 + 3, y, 0)]
        out.append(head + "\n".join(code) + "\nreturn s;")
        y += 6
    # 建物（景観の堤・留置線）
    y, code = 300, []
    for n in BUILDINGS:
        code.append(f's += "{n}=" + command_x(tool_build_station).work(pl, c({X0 + 12},{y},0), "{n}") + "; ";')
        code.append(f'if (tile_x({X0 + 12},{y},0).find_object(mo_building) == null) s += "{n} via house=" + command_x(tool_build_house).work(pl, c({X0 + 12},{y},0), "11{n}") + "; ";')
        PROBE["building " + n] = [(X0 + 12, y, 0)]
        y += 4
    out.append(head + "\n".join(code) + "\nreturn s;")
    return out


def dump_code(keys):
    """升の物を「種類:名前」で並べる Squirrel。"""
    parts = []
    for i, k in enumerate(keys):
        cells = ",".join(f"[{x},{y},{z}]" for x, y, z in PROBE[k])
        parts.append(f'r += "{k}|"; foreach (p in [{cells}]) {{ local t = tile_x(p[0],p[1],p[2]); if (!t.is_valid()) continue; local n = "";'
                     ' foreach (o in t.get_objects()) { local ty = o.get_type(); local nm = ""; try { nm = o.get_desc().get_name(); } catch(e) { nm = ""; }'
                     ' n += ty + ":" + nm + " "; } if (n != "") r += "(" + p[2] + ") " + n; } r += "\\n";')
    return 'local r = "";\n' + "\n".join(parts) + "\nreturn r;"


def dump(g):
    keys = list(PROBE)
    res = {}
    for i in range(0, len(keys), 8):
        for line in g.sq(dump_code(keys[i:i + 8]), timeout=60).split("\n"):
            if "|" in line:
                k, v = line.split("|", 1)
                res[k] = v.strip()
    return res


def shots(g, tag):
    for i, (x, y) in enumerate(((46, 70), (55, 110), (50, 170), (46, 215), (44, 262), (50, 300))):
        g.sq(f"gui.jump(coord3d({x},{y},0)); return 1")
        time.sleep(1)
        g.capture(f"work/{tag}_{i}.png")


def main():
    mode, env, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
    cmds = squirrel()
    if mode == "make":
        with Game(env, "flat_512_left_v64", port, work=f"work/ami_make_{SCENE}", keep=True, drive="right",
                  simuconf_extra=["show_names = 0"], pak_dir="work/a08/v070/x/pak256") as g:
            for code in cmds:
                try:
                    print(g.sq(code, timeout=90), flush=True)
                except RuntimeError as e:
                    print("FAILED", e, code[:600], flush=True)
            g.settle(40)
            res = dump(g)
            shots(g, f"ami_make_{SCENE}")
            g.sq('world.save_game("ami_scene"); return 1', timeout=90)
            time.sleep(8)
        json.dump(res, open(f"work/ami_make_{SCENE}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        side = sys.argv[4]
        with Game(env, "ami_scene", port, work=f"work/ami_load_{SCENE}_{side}", keep=True, rewrite_roads=False,
                  simuconf_extra=["show_names = 0"], extra_args=["-log", "-debug", "3"],
                  pak_dir=f"work/a08/{side}/x/pak256") as g:
            g.capture(f"work/ami_load_{SCENE}_{side}_first.png")
            res = dump(g)
            print("maint", g.sq("return player_x(0).get_current_maintenance()"))
            g.sq("debug.set_game_speed(16); return 1")
            time.sleep(60)
            g.sq("debug.set_game_speed(1); return 1")
            res2 = dump(g)
            print("changed after running:", {k: (res[k], res2.get(k)) for k in res if res[k] != res2.get(k)})
            shots(g, f"ami_load_{SCENE}_{side}")
        json.dump(res, open(f"work/ami_load_{SCENE}_{side}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in res.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
