"""#236: 道具のカーソルと置いた物の位置を撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（Pillow が要る）:
    python -X utf8 docs/records/2026-12-02_cursor-offset-screens/shoot.py <検証環境> <ポート> <出力フォルダ>
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。保存データは flat_512_left_v64 の写し。
地図は左側通行なので、設定の窓で右側通行に切り替え、get_drive_on_left で確かめてから撮る。
窓とツールバーの位置は画面 1600x900 の座標を決め打ちしている（OTRP v64）。撮った menu_*.png で位置が合うかを開いて確かめる。
カーソルは、道具を選んで画面の中央（飛んだタイル）を 1 回押して出す。置いた物は、同じ画面の位置に来るように飛んで撮る。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
BOXES = {"drive_left": 135, "signals_on_left": 157}  # 設定の窓のチェックの、窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)
CENTER = (896, 575)  # gui.jump で飛んだタイルの画面の位置
SIGNAL = "pak256_rail_signal"
RAIL = "pak256_rail"
# ツールバーの位置（OTRP v64、1600x900）。サブメニューの窓は起動ごとに位置が違うので、中の位置は窓の左上からの差で持つ
AIR_BAR, RAIL_BAR, INQUIRY = (408, 24), (216, 24), (120, 24)
TAXIWAY, RUNWAY, HANGAR, AIRSTOP = (24, 46), (72, 46), (168, 46), (216, 46)
SIGNAL_ICON, STATION_ICON = (360, 103), (935, 142)


def cap(name):
    g.capture(os.path.join(out, name + ".png"), keep_mark=(name != "setting"))


def click(x, y, wait=1.5):
    g.sq(f"gui.click({x}, {y}); return 1")
    time.sleep(wait)


def close():
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def jump(x, y, wait=2.5):
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(wait)


def dialog(nr):
    g.sq(f"gui.close_all_windows(); gui.open_dialog_tool({nr}); return 1")
    time.sleep(2)


def right_hand():
    def settings():
        for attempt in range(8):
            if attempt % 3 == 0:
                dialog(27)
            time.sleep(1)
            box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
            if not box:
                continue
            wx, wy, wh = (int(v) for v in box.split(","))
            if wh < 600:
                continue
            cap("setting")
            im = Image.open(os.path.join(out, "setting.png")).convert("RGB")
            if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in BOXES.values()):
                return im, wx, wy
        raise RuntimeError("設定の窓が読めない")

    im, wx, wy = settings()
    for y in BOXES.values():
        if im.getpixel((wx + 14, wy + y)) == ON:
            click(wx + 14, wy + y)
    close()  # 本体は窓を閉じたときに値を入れる
    value = g.sq("return settings.get_drive_on_left()")
    print("drive_on_left", value)
    if value != "false":
        raise RuntimeError("右側通行に切り替わっていない")


def sq(label, code):
    r = g.sq(code, timeout=280)
    if r not in ("None", "null", "", "1", "true"):
        print(label, "->", r)


def way(name, x1, y1, x2, y2, z2=0):
    sq(name, f'return command_x(tool_build_way).work(player_x(0), coord3d({x1},{y1},0), coord3d({x2},{y2},{z2}), "{name}")')


def signal(x, y, times, z=0):
    """build_sign_at を times 回重ねる。1 回目は両方向、2 回目は片方向（東西は西、南北は南）、3 回目は反対。"""
    for _ in range(times):
        sq("signal", f'local s=null; foreach (d in sign_desc_x.get_available_signs(wt_rail)) if (d.get_name()=="{SIGNAL}") s=d; '
                     f'return command_x.build_sign_at(player_x(0), coord3d({x},{y},{z}), s)')


def raise_area(x1, y1, x2, y2):
    sq("raise", f"local pl = player_x(0); for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) "
                "command_x.grid_raise(pl, coord3d(x, y, 0)); return 1")


def has(label, x, y, z=0):
    r = g.sq(f"local t = tile_x({x},{y},{z}); return t.is_valid() + \" way=\" + (t.find_object(mo_way) != null) "
             "+ \" sign=\" + (t.find_object(mo_signal) != null) + \" slope=\" + t.get_slope()")
    print(label, x, y, z, r)



def build():
    way(RAIL, 210, 112, 210, 128)
    way("pak256_taxiway", 240, 96, 240, 108)


def tool(bar, icon, name=None):
    close()
    click(*INQUIRY, wait=1)
    click(*bar)
    if name:
        cap(name)
    wx, wy = (int(v) for v in g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y; return r').split(","))
    click(icon[0], icon[1])  # 窓は (0, 58) に出た（menu_rail.png）。絶対座標


def repeat(x, y, bar, icon, prefix, n, menu=None):
    tool(bar, icon, menu)
    g.sq(f"gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(2)
    for i in range(1, n + 1):
        click(*CENTER, wait=2)
        cap(f"{prefix}_{i}")


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    right_hand()
    build()
    repeat(210, 120, RAIL_BAR, SIGNAL_ICON, "rail", 3, "menu_rail")
    repeat(240, 102, AIR_BAR, (600, 103), "air", 2)
    print("done")
if g.left_over:
    sys.exit(1)
