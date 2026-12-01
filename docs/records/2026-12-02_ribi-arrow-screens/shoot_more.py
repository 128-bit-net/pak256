"""#237: shoot.py に入れていない場面の撮影（直した後だけ）。MIT License。

リポジトリの直下で（先に tools/build.py。Pillow が要る）:
    python -X utf8 docs/records/2026-12-02_ribi-arrow-screens/shoot_more.py <検証環境> <ポート> <出力フォルダ>
2 段の坂・橋・高架・トンネルの口・路面電車の乗る道・小さい拡大・一方通行だけの表示。
"""
import os
import runpy
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
ROAD = "ami_road_local"
CENTER = (896, 575)


def sq(code, player_nr=0):
    return g.sq(code, timeout=280, player_nr=player_nr)


def road(x1, y1, x2, y2, extra="", z1=0, z2=0, name=ROAD, tool="tool_build_way"):
    r = sq(f'return command_x({tool}).work(player_x(0), coord3d({x1},{y1},{z1}), coord3d({x2},{y2},{z2}), "{name}{extra}")')
    if r not in ("None", "null", "", "1"):
        print(tool, (x1, y1, x2, y2), "->", r)


def click(x, y, wait=1.5):
    sq(f"gui.click({x}, {y}); return 1")
    time.sleep(wait)


def close():
    sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def window():
    return (int(v) for v in sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y; return r').split(","))


def display(*boxes):
    """表示の設定の「交通設定」のチェックを押す（窓の左上からの y）。"""
    sq("gui.close_all_windows(); gui.open_dialog_tool(7); return 1")
    time.sleep(2)
    wx, wy = window()
    click(wx + 302, wy + 32)
    for y in boxes:
        click(wx + 15, wy + y)
    g.capture(os.path.join(out, "display.png"))
    close()


def right_hand():
    sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
    time.sleep(3)
    wx, wy = window()
    g.capture(os.path.join(out, "setting.png"))
    im = Image.open(os.path.join(out, "setting.png")).convert("RGB")
    for y in (135, 157):
        if im.getpixel((wx + 14, wy + y)) == (96, 144, 184):
            click(wx + 14, wy + y)
    close()
    if sq("return settings.get_drive_on_left()") != "false":
        raise RuntimeError("右側通行に切り替わっていない")


def has_cursor(path):
    im = Image.open(path).convert("RGB").crop((0, 60, 1600, 870))
    return sum(n for n, (r, gr, b) in im.getcolors(1 << 20) if r >= 240 and 220 <= gr <= 236 and b < 16) > 100


def shot(name, x, y, z=0, zoom=3, wait=2.5):
    sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(wait)
    path = os.path.join(out, name + ".png")
    for _ in range(6):
        g.capture(path)
        if not has_cursor(path):
            return
        time.sleep(5)
    print("カーソルの印が残った:", name)


def raise_area(x1, y1, x2, y2, times):
    sq(f"for (local k = 0; k < {times}; k++) for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) "
       "command_x.grid_raise(player_x(0), coord3d(x, y, k)); return 1")


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    right_hand()
    # 2 段の坂（高さ 2 の台を越える道）
    raise_area(44, 98, 47, 102, 2)
    road(38, 100, 45, 100, z2=2)
    road(45, 100, 54, 100, z1=2)
    # 高架（真ん中の 1 直線）
    road(60, 100, 68, 100, name="ami_road_local_elev_single")
    # 橋（川の代わりに 2 本の坂の間に渡すのでなく、平地の始点から渡す）
    sq('return command_x(tool_build_bridge).work(player_x(0), coord3d(76,100,0), coord3d(82,100,0), "ami_road_local_bridge")')
    # トンネル
    raise_area(94, 98, 97, 102, 1)
    road(86, 100, 93, 100)
    sq('return command_x(tool_build_tunnel).work(player_x(0), coord3d(93,100,0), "ami_road_local_tunnel")')
    # 路面電車の乗る道
    road(40, 112, 48, 112)
    road(40, 112, 48, 112, name="ami_tram")
    # 一方通行と二方向の道を並べる（一方通行だけの表示）
    road(56, 111, 64, 111, ",0,0,0,0")
    road(56, 113, 64, 113)
    # 3×3 の道（小さい拡大で見る）
    for k in range(3):
        road(40, 70 + k, 42, 70 + k)
        road(40 + k, 70, 40 + k, 72)
    print("slope",[sq(f"local t = square_x({x},100).get_ground_tile(); return t.z + \"/\" + t.get_slope()") for x in range(42, 50)])
    display(297)
    shot("slope2", 45, 100, 1)
    shot("elevated", 64, 100)
    shot("bridge", 79, 100)
    shot("tunnel_mouth", 93, 100)
    shot("tram", 44, 112)
    shot("oneway_all", 60, 112)
    for zoom in (4, 5):
        shot(f"zoom{zoom}", 41, 71, zoom=zoom)
        shot(f"zoom{zoom}_oneway", 60, 112, zoom=zoom)
    if os.environ.get("ONEWAY_ONLY_Y"):
        display(int(os.environ["ONEWAY_ONLY_Y"]))
        shot("oneway_only", 60, 112)
    print("done")
if g.left_over:
    sys.exit(1)
