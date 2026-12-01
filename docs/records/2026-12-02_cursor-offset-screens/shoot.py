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
RAIL = "ami_rail_ballast"
# ツールバーの位置（OTRP v64、1600x900）。サブメニューの窓は起動ごとに位置が違うので、中の位置は窓の左上からの差で持つ
AIR_BAR, RAIL_BAR, INQUIRY = (408, 24), (216, 24), (120, 24)
TAXIWAY, RUNWAY, HANGAR, AIRSTOP = (24, 46), (72, 46), (168, 46), (216, 46)
SIGNAL_ICON, STATION_ICON = (647, 142), (935, 142)


def cap(name):
    g.capture(os.path.join(out, name + ".png"))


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
    way(RAIL, 210, 112, 210, 128)  # 南北（カーソルと重ねる信号）
    signal(210, 120, 1)
    way(RAIL, 216, 112, 216, 128)  # 南北（北へ）
    signal(216, 120, 3)
    way(RAIL, 222, 112, 222, 128)  # 南北（南へ）
    signal(222, 120, 2)
    way(RAIL, 192, 136, 214, 136)  # 東西
    signal(197, 136, 2)  # 西へ
    signal(207, 136, 3)  # 東へ
    way("pak256_taxiway", 240, 96, 240, 108)
    way("pak256_runway", 246, 96, 246, 108)
    # 坂: y = 142〜143 の東西の線路を x = 230 のタイルで上げる。y = 150〜151 は線路の無い坂（カーソル用）
    raise_area(231, 142, 238, 143)
    raise_area(231, 150, 238, 151)
    way(RAIL, 224, 142, 235, 142, 1)
    signal(230, 142, 2)
    has("slope signal", 230, 142)
    raise_area(231, 158, 238, 159)  # 同じ形の坂に東向きの信号
    way(RAIL, 224, 158, 235, 158, 1)
    signal(230, 158, 3)
    has("slope signal e", 230, 158)
    has("slope bare", 230, 150)
    for x, y in ((210, 120), (216, 120), (222, 120), (197, 136), (207, 136)):
        has("signal", x, y)
    has("taxiway", 240, 102)
    has("runway", 246, 102)


def tool(bar, icon, name=None):
    """ツールバー bar を開き、icon の道具を選ぶ。"""
    close()
    click(*INQUIRY, wait=1)
    click(*bar)
    if name:
        cap(name)
    wx, wy = (int(v) for v in g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y; return r').split(","))
    click(wx + icon[0], wy + icon[1])


def cursor_at(x, y, bar, icon, name, menu=None):
    """道具を選び、(x, y) を中央にして 1 回押してカーソルを出し、窓を閉じて撮る。"""
    tool(bar, icon, menu)
    g.sq(f"gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(2)
    click(*CENTER, wait=2)
    cap(name)  # 窓は閉じない（道具のサブメニューを閉じると、道具が問い合わせに戻る）


def placed(x, y, name):
    close()
    click(*INQUIRY, wait=1)
    click(300, 800, wait=1)  # 問い合わせのカーソルを画面の端へ
    jump(x, y)
    cap(name)


def shots():
    jump(200, 100)
    # カーソル（草の上。道は 1 回目の始点、信号・駅・格納庫は置けない知らせが出てカーソルが残る）
    cursor_at(200, 100, AIR_BAR, TAXIWAY, "cursor_taxiway", "menu_air")
    cursor_at(206, 100, AIR_BAR, RUNWAY, "cursor_runway")
    cursor_at(200, 106, RAIL_BAR, SIGNAL_ICON, "cursor_signal", "menu_rail")
    cursor_at(206, 106, RAIL_BAR, STATION_ICON, "cursor_station")
    cursor_at(212, 100, AIR_BAR, HANGAR, "cursor_hangar")
    cursor_at(212, 106, AIR_BAR, AIRSTOP, "cursor_airstop")
    cursor_at(230, 150, RAIL_BAR, SIGNAL_ICON, "cursor_slope")
    # 置いた物
    placed(210, 120, "placed_signal_both")
    placed(216, 120, "placed_signal_n")
    placed(222, 120, "placed_signal_s")
    placed(197, 136, "placed_signal_w")
    placed(207, 136, "placed_signal_e")
    placed(240, 102, "placed_taxiway")
    placed(246, 102, "placed_runway")
    placed(230, 142, "placed_slope_w")
    placed(230, 158, "placed_slope_e")
    # 重ねる: 置いた物のタイルで道具を押す。道は始点の印が出るだけ、信号は両方向 → 片方向（南へ）に変わる
    cursor_at(240, 102, AIR_BAR, TAXIWAY, "over_taxiway")
    cursor_at(246, 102, AIR_BAR, RUNWAY, "over_runway")
    cursor_at(210, 120, RAIL_BAR, SIGNAL_ICON, "over_signal")


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    right_hand()
    build()
    shots()
    print("done")
if g.left_over:
    sys.exit(1)
