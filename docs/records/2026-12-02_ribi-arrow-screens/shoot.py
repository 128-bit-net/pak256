"""#237: 通れる向きの矢印（RibiArrow）の撮影。MIT License。

リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-02_ribi-arrow-screens/shoot.py <検証環境> <ポート> <出力フォルダ> [pak のフォルダ]
pak のフォルダを省くと build/pak/。直す前の画面は、直す前に組んだ build/pak/ の写しを渡す。
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。保存データは flat_512_left_v64 の写しで、右側通行に切り替える。
道を置いた後、表示の設定の「交通設定」の show connected directions を入れて撮る。夏は x < 256、雪の気候は x + 220。
設定の窓の中の位置は決め打ちしている（OTRP v64）。撮った画像は開いて確かめる。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
pak = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else None
os.makedirs(out, exist_ok=True)

ROAD = "ami_road_local"
SNOW = 220                      # 雪の気候の区画は x をこれだけずらす
DIRS = {1: (0, -1), 2: (1, 0), 4: (0, 1), 8: (-1, 0)}   # 北・東・南・西
ONEWAY = ",0,0,0,0"             # overtaking_mode = oneway_mode
BOXES = {"drive_left": 135, "signals_on_left": 157}
ON, OFF = (96, 144, 184), (248, 248, 248)


def star(r):
    """ribi = r の中心のタイル（腕は 1 タイル。腕の先は行き止まり）。"""
    return 40 + 6 * ((r - 1) % 5), 40 + 6 * ((r - 1) // 5)


def sq(code, player_nr=0):
    return g.sq(code, timeout=280, player_nr=player_nr)


def road(x1, y1, x2, y2, extra="", z1=0, z2=0, name=ROAD):
    r = sq(f'return command_x(tool_build_way).work(player_x(0), coord3d({x1},{y1},{z1}), coord3d({x2},{y2},{z2}), "{name}{extra}")')
    if r not in ("None", "null", "", "1"):
        print("road", (x1, y1, x2, y2), "->", r)


def dirs(x, y):
    return sq(f"local t = square_x({x},{y}).get_ground_tile(); "
              "return t.get_way_dirs(wt_road) + \"/\" + t.get_way_dirs_masked(wt_road)")


def click(x, y, wait=1.5):
    sq(f"gui.click({x}, {y}); return 1")
    time.sleep(wait)


def close():
    sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def dialog(nr):
    sq(f"gui.close_all_windows(); gui.open_dialog_tool({nr}); return 1")
    time.sleep(2)


def right_hand():
    for attempt in range(8):
        if attempt % 3 == 0:
            dialog(27)
        time.sleep(1)
        box = sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
        if not box:
            continue
        wx, wy, wh = (int(v) for v in box.split(","))
        if wh < 600:
            continue
        g.capture(os.path.join(out, "setting.png"))
        im = Image.open(os.path.join(out, "setting.png")).convert("RGB")
        if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in BOXES.values()):
            break
    else:
        raise RuntimeError("設定の窓が読めない")
    for y in BOXES.values():
        if im.getpixel((wx + 14, wy + y)) == ON:
            click(wx + 14, wy + y)
    close()
    if sq("return settings.get_drive_on_left()") != "false":
        raise RuntimeError("右側通行に切り替わっていない")


def shot(name, x, y, wait=2.5):
    sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(wait)
    path = os.path.join(out, name + ".png")
    for _ in range(6):
        g.capture(path)
        if not has_cursor(path):
            return
        time.sleep(5)
    print("カーソルの印が残った:", name)


def has_cursor(path):
    """マウスの位置のカーソル（黄 (255,230,0) の枠。矢印の (255,208,0) とは緑が違う）が地図に写ったか。"""
    im = Image.open(path).convert("RGB").crop((0, 60, 1600, 870))
    return sum(n for n, (r, gr, b) in im.getcolors(1 << 20) if r >= 240 and 220 <= gr <= 236 and b < 16) > 100


def build(ox):
    for r in range(1, 16):
        cx, cy = star(r)
        cx += ox
        for bit, (dx, dy) in DIRS.items():
            if r & bit:
                road(cx, cy, cx + dx, cy + dy)
    # 隣り合うタイルがすべて道の 3×3（十字・T 字・曲がりが隣り合う）
    for k in range(3):
        road(40 + ox, 70 + k, 42 + ox, 70 + k)
        road(40 + k + ox, 70, 40 + k + ox, 72)
    # 二方向の直線 2 本
    road(48 + ox, 71, 56 + ox, 71)
    road(60 + ox, 66, 60 + ox, 75)
    # 一方通行: 東向き・西向き・南向き・北向きと、曲がり
    road(40 + ox, 82, 46 + ox, 82, ONEWAY)
    road(46 + ox, 84, 40 + ox, 84, ONEWAY)
    road(50 + ox, 80, 50 + ox, 86, ONEWAY)
    road(52 + ox, 86, 52 + ox, 80, ONEWAY)
    road(56 + ox, 82, 60 + ox, 82, ONEWAY)
    road(60 + ox, 82, 60 + ox, 86, ONEWAY)
    # 坂（1 段）を越える道
    for x in (72, 73):
        for y in (68, 69, 70, 71, 72, 73):
            sq(f"command_x.grid_raise(player_x(0), coord3d({x + ox},{y},0)); return 1")
    road(68 + ox, 71, 72 + ox, 71, z2=1)
    road(72 + ox, 71, 78 + ox, 71, z1=1)
    print("slope", [dirs(x + ox, 71) for x in range(70, 76)])


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), pak_dir=pak,
          simuconf_extra=["show_names = 0"]) as g:
    right_hand()
    for ox in (0, SNOW):
        build(ox)
    # 線路（矢印が出ないことを見る）
    road(48, 76, 56, 76, name="ami_rail_ballast")
    road(48, 74, 56, 74)
    for ox, tag in ((0, "summer"), (SNOW, "snow")):
        print(tag, "stars", [dirs(star(r)[0] + ox, star(r)[1]) for r in range(1, 16)])
        print(tag, "oneway", [dirs(x + ox, y) for x, y in ((43, 82), (43, 84), (50, 83), (52, 83), (60, 82))])
    # 表示の設定の「交通設定」の show connected directions
    dialog(7)
    wx, wy = (int(v) for v in sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y; return r').split(","))
    click(wx + 302, wy + 32)
    click(wx + 15, wy + 297)
    g.capture(os.path.join(out, "display.png"))
    close()
    g.capture(os.path.join(out, "check.png"))
    for ox, tag in ((0, "summer"), (SNOW, "snow")):
        for r in range(1, 16):
            x, y = star(r)
            shot(f"{tag}_star{r:02d}", x + ox, y)
        for name, x, y in (("block", 41, 71), ("straight_ew", 52, 71), ("straight_ns", 60, 71),
                           ("oneway_ew", 43, 83), ("oneway_ns", 51, 83), ("oneway_bend", 59, 83),
                           ("slope", 73, 71)):
            shot(f"{tag}_{name}", x + ox, y)
    shot("summer_rail", 52, 75)
    # 街の車と矢印の重なり（一方通行の道に置く）
    for x in range(40, 47):
        sq(f'command_x(tool_add_citycar).work(player_x(1), square_x({x},{82 if x % 2 == 0 else 84}).get_ground_tile(), '
           f'"pak256_citycar_{("sedan", "large", "small")[x % 3]}"); return 1', player_nr=1)
    shot("summer_car", 43, 83, wait=0.5)
    print("done")
if g.left_over:
    sys.exit(1)
