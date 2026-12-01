"""#211: GUI の絵の出る画面の撮影。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_spec-gui-screens/shoot.py <検証環境> <ポート> <出力フォルダ>
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。保存データは flat_512_left_v64 の写し。
地図は左側通行なので、設定の窓で右側通行に切り替え、get_drive_on_left で確かめてから撮る。
窓とツールバーの位置は画面 1600x900 の座標を決め打ちしている（OTRP v64）。撮った画像は開いて確かめる。
起動の画面（title.png・loading.png）は tools/title_shot.py で撮る。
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


def sq(label, code, player_nr=0):
    r = g.sq(code, timeout=280, player_nr=player_nr)
    if r not in ("None", "null", "", "1"):
        print(label, "->", r)


def way(name, x1, y1, x2, y2):
    sq(name, f'return command_x(tool_build_way).work(player_x(0), coord3d({x1},{y1},0), coord3d({x2},{y2},0), "{name}")')


def raise_points(x1, y1, x2, y2, times=1):
    sq("raise", f"local pl = player_x(0); for (local k = 0; k < {times}; k++) for (local x = {x1}; x <= {x2}; x++) "
                f"for (local y = {y1}; y <= {y2}; y++) command_x.grid_raise(pl, coord3d(x, y, 0)); return 1")


def build():
    # 歩道のある道（夏と、x が 256 以上の雪の気候）
    for bx in (0, 170):
        raise_points(110 + bx, 94, 112 + bx, 98)
        g.city_road(104 + bx, 96, 118 + bx, 96)
    # 線路とトンネル（口が 2 段の坂）
    raise_points(110, 119, 115, 123, times=2)
    way("ami_rail_ballast", 100, 121, 109, 121)
    sq("tunnel", 'return command_x(tool_build_tunnel).work(player_x(0), coord3d(109,121,0), "ami_rail_ballast_tunnel")')
    way("ami_rail_ballast", 97, 112, 109, 112)
    g.station(101, 112, "pak256_train_station")
    g.station(102, 112, "pak256_train_station")
    g.station(105, 96, "pak256_bus_stop")
    # 電化した路面電車の車庫
    way("ami_tram", 98, 140, 108, 140)
    sq("catenary", 'return command_x.build_wayobj(player_x(0), coord3d(98,140,0), coord3d(108,140,0), '
                   'wayobj_desc_x("ami_tram_catenary"))')
    sq("tram depot", 'return command_x(tool_build_depot).work(player_x(0), coord3d(98,140,0), "ami_tram_depot")')
    # 街と建物
    sq("city", 'return command_x(tool_add_city).work(player_x(1), coord3d(180,130,0))', player_nr=1)
    for x, y, n in ((186, 128, "pak256_house_small"), (186, 130, "pak256_shop"), (186, 132, "pak256_workshop"),
                    (188, 128, "pak256_apartment"), (188, 130, "pak256_office"), (188, 132, "pak256_factory")):
        sq(n, f'return command_x(tool_build_house).work(player_x(1), coord3d({x},{y},0), "00{n}")', player_nr=1)
    g.settle(20)


def construction():
    jump(150, 130)
    way("ami_road_local", 146, 130, 154, 130)
    g.station(150, 130, "pak256_truck_stop")
    sq("road depot", 'return command_x(tool_build_depot).work(player_x(0), coord3d(146,130,0), "ami_road_depot")')
    time.sleep(1)
    cap("construction")
    g.settle(20)


def display_tab(x):
    dialog(7)
    click(x, 90)


def hidden():
    # 透明度設定: シルエットを外して、建物の表示を進める（街の建物を隠す → すべて隠す）。撮った後で戻す
    display_tab(157)
    click(15, 120)
    click(637, 166)
    jump(185, 130)
    cap("hide_city")
    display_tab(157)
    click(637, 166)  # もう 1 つ進める（建物をすべて隠す。役場は 5 番）
    jump(185, 130)
    cap("hide_all")
    display_tab(157)
    click(15, 166)
    click(15, 166)
    click(15, 120)
    close()


def tunnel_pixels():
    """撮った tunnel.png の中の、トンネルの中の地面の色（draw_gui.py の (70,60,55) を 16 ビット色にした辺り）の画素数。"""
    im = Image.open(os.path.join(out, "tunnel.png")).convert("RGB")
    return sum(n for n, (r, gr, b) in im.getcolors(1 << 20) if 60 <= r <= 74 and 52 <= gr <= 62 and 46 <= b <= 58)


def tunnel():
    jump(111, 121)
    click(1272, 24, 3)  # 地下の表示（高さの切り取り）
    # 切り取る高さは直前のカーソルの位置で変わるので、トンネルの中の地面が写る高さまで上下する（1320 上・1368 下）
    for step in (None, 1320, 1368, 1368, 1368):
        if step:
            click(step, 24, 3)
        cap("tunnel")
        if tunnel_pixels() > 5000:
            break
    else:
        raise RuntimeError("トンネルの中の地面が写らない")
    click(1272, 24)


def ground():
    jump(110, 96)
    cap("sidewalk")
    jump(280, 96)
    cap("sidewalk_snow")
    tunnel()
    display_tab(302)  # 交通設定の show connected directions
    click(15, 355)
    jump(110, 96)
    cap("arrow")
    display_tab(302)
    click(15, 355)
    close()


def cursors():
    jump(200, 100)
    cap("toolbar")
    click(120, 24, 1)  # 問い合わせ
    click(*CENTER)
    close()
    cap("cursor_inquiry")
    jump(220, 100)
    click(264, 24)  # 道路のツールバー
    click(24, 104)  # 最初の道
    click(*CENTER, wait=2)
    cap("cursor_builder")
    jump(230, 100)
    click(552, 24)  # 特別
    click(120, 104)  # 目印
    click(*CENTER)
    close()
    click(300, 700)  # カーソルを目印の外へ
    close()
    cap("cursor_marked")
    jump(210, 106)
    click(216, 24)  # 線路のツールバー
    cap("menu_rail")
    click(648, 200)  # 信号
    click(*CENTER, wait=2)  # 草の上なので、知らせの窓が出てカーソルが残る
    cap("cursor_signal")
    cap("message")


def windows():
    for name, nr in (("halt_list", 14), ("language", 9), ("color", 10)):
        dialog(nr)
        cap(name)
    dialog(4)
    click(60, 100)  # メッセージの設定
    cap("msgoptions")
    jump(98, 140)
    click(120, 24, 1)
    click(*CENTER, wait=3)
    cap("depot")
    close()


def seasons():
    jump(60, 60)
    for name, month in (("summer", 6), ("autumn", 9), ("winter", 0), ("spring", 3)):
        g.wait_month(month, timeout=520)
        time.sleep(3)
        cap("season_" + name)


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    right_hand()
    build()
    construction()
    cursors()
    windows()
    ground()
    hidden()
    seasons()
    print("done")
if g.left_over:
    sys.exit(1)
