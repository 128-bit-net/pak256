"""#251 の確かめの共通部分。MIT License。

配布の zip を展開した pak256/ だけで起動する（Game の pak_dir）。展開先は work/a07/<v060 か ci>/x/pak256
（docs/records/2026-11-26_v040-check-screens/prep_zips.py で作る）。右側通行（drive_left=0）にしてから物を置く。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402,F401

V = "work/a07"
VC = "tools/vehicle_check"
SETUP = "docs/records/2026-11-25_alpha03-screens/setup.nut"
SETUP_HEAD = 'local WAY = "ami_road_local"; local RWAY = "ami_rail_ballast"; '
DRIVE_Y, SIGNAL_Y = 135, 157  # 設定の窓のチェックの、窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)

# 編成: 番号・名前・位置・速さ・車庫の中か・直近 12 か月の運んだ数
CONVOYS = ('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); local g=0; '
           'foreach (v in c.get_transported_goods()) g+=v; '
           's += c.id+"|"+c.get_name()+"|"+p.x+","+p.y+","+p.z+"|"+c.get_speed()+"|"+(c.is_in_depot()?1:0)+"|"+g+";"; } return s')
HALTS = 'local s=""; foreach (h in halt_list_x()) { s += h.get_name()+" ("+h.get_tile_list().len()+"); "; } return s'
SETTINGS = 'local t=world.get_time(); return "drive_left="+settings.get_drive_on_left()+" year="+t.year+" month="+t.month'


def pak(side):
    """side は v060 か ci。zip を展開した pak256/ を Game に渡す。"""
    return {"pak_dir": f"{V}/{side}/x/pak256"}


DEBUG = ["-log", "-debug", "3"]  # 作業フォルダの simu.log に本体の警告を残す


# ---- 地図の設定（#221 の記録の shoot.py と同じ形。窓の位置は起動ごとに違うので、窓の枠からの相対で読み、押す） ----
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
        if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in (DRIVE_Y, SIGNAL_Y)):
            return im, wx, wy
    raise RuntimeError(f"設定の窓が読めない: {path}")


def close_windows(g):
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def read_setting(g, tag):
    """(drive_left のチェック, signals_on_left のチェック, get_drive_on_left()) を返し、出す。"""
    path = f"{V}/setting_{tag}.png"
    im, wx, wy = open_settings(g, path)
    value = tuple(int(im.getpixel((wx + 14, wy + y)) == ON) for y in (DRIVE_Y, SIGNAL_Y))
    close_windows(g)
    value += (g.sq("return settings.get_drive_on_left()"),)
    print(f"[setting {tag}] 窓の drive_left={value[0]} signals_on_left={value[1]} api get_drive_on_left={value[2]}", flush=True)
    return value


def set_right_hand(g, tag):
    """drive_left を 0 にする。窓を閉じるまで値が入らないので、開き直して確かめる。"""
    if read_setting(g, tag + "_before")[0]:
        _, wx, wy = open_settings(g, f"{V}/setting_{tag}_open.png")
        g.sq(f"gui.click({wx + 14}, {wy + DRIVE_Y}); return 1")
        time.sleep(1.5)
        close_windows(g)
    after = read_setting(g, tag + "_after")
    if after[0] != 0 or after[2] != "false":
        raise RuntimeError(f"右側通行に切り替わっていない: {after}")


# ---- 走らせる・撮る ----
def nut(g, path, head="", player_nr=0, ok=True):
    with open(path, encoding="utf-8") as f:
        code = head + f.read()
    result = str(g.sq(code, timeout=120, player_nr=player_nr))
    print(f"[{os.path.basename(path)}] {result}".replace("\n", " | "), flush=True)
    if ok and not result.rstrip().endswith("ok"):
        raise RuntimeError(f"{path} が最後まで通らなかった")
    return result


def convoys(g):
    out = {}
    for row in filter(None, g.sq(CONVOYS).split(";")):
        cid, name, pos, speed, depot, goods = row.split("|")
        out[cid] = (name, pos, int(speed), int(depot), int(goods))
    return out


def poll(g, n, wait=10, speed=128):
    """速さ speed で n 回読み、編成ごとの「通った位置の数」と、運んだ数の最大を返して出す。"""
    seen, goods, last = {}, {}, {}
    g.sq(f"debug.set_game_speed({speed}); return 1")
    for _ in range(n):
        time.sleep(wait)
        for cid, (name, pos, sp, depot, got) in convoys(g).items():
            seen.setdefault(cid, set()).add(pos)
            goods[cid] = max(goods.get(cid, 0), got)
            last[cid] = (name, pos, sp, depot)
    g.sq("debug.set_game_speed(1); return 1")
    for cid, (name, pos, sp, depot) in sorted(last.items()):
        print(f"  [convoy {cid}] {name}: 位置 {len(seen[cid])} 通り/{n} 回, 最後 {pos} 速さ {sp} 車庫 {depot}, "
              f"12 か月の運んだ数の最大 {goods[cid]}", flush=True)
    return seen, goods, last


def shot(g, x, y, path, z=0, wait=3.0):
    g.sq(f"gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(wait)
    g.capture(path)


def window_shot(g, tool, path):
    g.sq(f"gui.close_all_windows(); gui.open_dialog_tool({tool}); return 1")
    time.sleep(2)
    g.capture(path)
    g.sq("gui.close_all_windows(); return 1")


# ---- 地図の物の一覧（読み込みの前後・版の比べ） ----
KINDS = ('[["building",mo_building],["way",mo_way],["wayobj",mo_wayobj],["signal",mo_signal],["roadsign",mo_roadsign],'
         '["tree",mo_tree],["bridge",mo_bridge],["tunnel",mo_tunnel],["depot_road",mo_depot_road],["depot_rail",mo_depot_rail],'
         '["depot_tram",mo_depot_tram],["depot_monorail",mo_depot_monorail],["depot_water",mo_depot_water],["depot_air",mo_depot_air]]')


def objects(g, x0, y0, x1, y1, step=8):
    """矩形の中の物を {「種類:名前」: 数} で返す。名前を取れない物は種類だけ。"""
    total = {}
    for ya in range(y0, y1 + 1, step):
        code = (f'local n={{}}; local K={KINDS}; for (local y={ya}; y<{min(ya + step, y1 + 1)}; y++) '
                f'for (local x={x0}; x<={x1}; x++) for (local z=-2; z<=3; z++) {{ local t=square_x(x,y).get_tile_at_height(z); '
                'if (t==null) continue; foreach (k in K) { local o=t.find_object(k[1]); if (o==null) continue; local key=k[0]; '
                'if (k[0].find("depot")!=0) { try { key += ":"+o.get_desc().get_name(); } catch (e) {} } '
                'if (!(key in n)) n[key] <- 0; n[key]++; } } '
                'local s=""; foreach (k,v in n) s += k+"="+v+";"; return s')
        for row in filter(None, g.sq(code, timeout=90).split(";")):
            key, value = row.rsplit("=", 1)
            total[key] = total.get(key, 0) + int(value)
    return dict(sorted(total.items()))
