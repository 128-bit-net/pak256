"""#208: 仕様のページに載せる建物と産業の画面の撮影。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-01_spec-buildings-screens/shoot.py <検証環境> <ポート> <出力フォルダ>
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。保存データは flat_512_left_v64 の写し。
検証用の地図は左側通行なので、設定の窓で drive_left・signals_on_left を 0 に切り替え、開き直したチェックで確かめてから撮る
（切り替え方は 2026-12-01_signal-right-side-screens/shoot.py と同じ）。
街（住宅・商業・工業と役場）を夏と冬に、炭鉱と発電所を夏に撮る。切り出しは crop.py。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
BOXES = {"drive_left": 135, "signals_on_left": 157}  # チェックの、窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)  # チェックの中心の画素
X0, Y0 = 60, 140
TOWNHALL = (X0, Y0)
ROWS = [["pak256_house_small", "pak256_house_wide", "pak256_row_house", "pak256_apartment"],
        ["pak256_shop", "pak256_store", "pak256_office"],
        ["pak256_workshop", "pak256_warehouse", "pak256_factory"]]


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
        if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in BOXES.values()):
            return im, wx, wy
    raise RuntimeError(f"設定の窓が読めない: {path}")


def close(g):
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def read(g, name):
    im, wx, wy = open_settings(g, os.path.join(out, name))
    values = {k: int(im.getpixel((wx + 14, wy + y)) == ON) for k, y in BOXES.items()}
    values["api_drive_on_left"] = g.sq("return settings.get_drive_on_left()")
    close(g)
    return values


def right_hand(g):
    before = read(g, "setting_before.png")
    im, wx, wy = open_settings(g, os.path.join(out, "setting_open.png"))
    for k, y in BOXES.items():
        if before[k]:
            g.sq(f"gui.click({wx + 14}, {wy + y}); return 1")
            time.sleep(1.5)
    close(g)  # 本体は窓を閉じたときに値を入れる
    after = read(g, "setting_after.png")
    if after["drive_left"] or after["signals_on_left"] or after["api_drive_on_left"] != "false":
        raise RuntimeError(f"切り替わっていない: {after}")
    print("設定: 切り替える前", before, "後", after, flush=True)


def shot(g, x, y, name, zoom=3):
    g.sq(f"gui.set_zoom({zoom}); gui.close_all_windows(); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(3)
    g.capture(os.path.join(out, name + ".png"))


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6)
    right_hand(g)
    print("city", g.sq(f"return command_x(tool_add_city).work(player_x(0), coord3d({TOWNHALL[0]},{TOWNHALL[1]},0))"), flush=True)
    # 街が自分で建てた物と道の升は飛ばして、役場の右下に 2 升おきに置く
    free = [(X0 + dx, Y0 + dy) for dy in range(1, 9, 2) for dx in range(1, 9, 2)]
    for row in ROWS:
        for n in row:
            while True:
                x, y = free.pop(0)
                r = g.sq(f'return command_x(tool_build_house).work(player_x(0), coord3d({x},{y},0), "00{n}")')
                if r in ("None", "null", ""):
                    break
                print(" skip", x, y, r, flush=True)
            print(n, x, y, flush=True)
    print("mine", g.sq(f'return command_x(tool_build_factory).work(player_x(0), coord3d({X0 + 30},{Y0},0), "0050,pak256_coal_mine")'))
    print("plant", g.sq(f'return command_x(tool_build_factory).work(player_x(0), coord3d({X0 + 35},{Y0},0), "0050,pak256_coal_kraftwerk")'))
    g.settle(25)
    for month, season in ((6, "summer"), (0, "winter")):
        g.wait_month(month)
        time.sleep(8)
        shot(g, X0 + 3, Y0 + 3, f"{season}_town", zoom=4)
        shot(g, X0 + 35, Y0 + 1, f"{season}_industry")
    if g.left_over:
        sys.exit(1)
