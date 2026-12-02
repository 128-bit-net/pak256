"""#281: 産業の敷地の雪の色を下げた前後を、#267 と同じ場所・同じ倍率で撮る。MIT License。

リポジトリの直下で（先に tools/build.py を流し、前と後の pak をそれぞれ別のフォルダに写しておく）:
    python -X utf8 docs/records/2026-12-02_industry-snow-screens/shoot.py <検証環境> <ポート> <pak のフォルダ> <出力フォルダ> <前か後の名札>

地図は flat_512_left_v64 の写し（x が 256 以上は雪の気候）。右側通行に切り替えて確かめてから撮る
（切り替え方は 2026-12-02_snow-blend-screens/shoot.py と同じ）。
- 雪の気候: 植林地・製材所・家具工場・家具店・炭鉱・発電所を (300, 300) から。#267 の industry と同じ置き方・同じ撮る場所
- 夏（温暖）: 同じ並びを (60, 300) から。夏の絵が変わらないことを画面でも見る
出力の log_<名札>.txt に、置いた物と値を書く。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, pak, out, tag = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4]), sys.argv[5]
os.makedirs(out, exist_ok=True)
BOX_Y = 135  # drive_left のチェックの、設定の窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)
YELLOW = (255, 230, 0)


def log(*a):
    line = " ".join(str(v) for v in a)
    print(line, flush=True)
    with open(os.path.join(out, f"log_{tag}.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def at(x, y, z=0):
    return f"coord3d({x},{y},{z})"


def open_settings(g):
    shot = os.path.join(out, f"_setting_{tag}.png")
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
        g.capture(shot)
        value = Image.open(shot).convert("RGB").getpixel((wx + 14, wy + BOX_Y))
        if value in (ON, OFF):
            return wx, wy, value == ON
    raise RuntimeError("設定の窓が読めない")


def drive_right(g):
    wx, wy, left = open_settings(g)
    if left:
        g.sq(f"gui.click({wx + 14}, {wy + BOX_Y}); return 1")
        time.sleep(1.5)
    g.sq("gui.close_all_windows(); return 1")  # 本体は窓を閉じたときに値を入れる
    time.sleep(1.5)
    value = g.sq("return settings.get_drive_on_left()")
    log("drive_on_left:", value)
    if value != "false":
        raise RuntimeError("右側通行に切り替わっていない")
    os.remove(os.path.join(out, f"_setting_{tag}.png"))


def industry(g, ox, oy):
    chain = (("pak256_forest_plantation", 0, 0), ("pak256_sawmill", 6, 1), ("pak256_furniture_factory", 12, 1), ("pak256_furniture_store", 18, 1),
             ("pak256_coal_mine", 0, 8), ("pak256_coal_kraftwerk", 8, 8))
    code = ['local pl=player_x(0); local s="";',
            f's+=command_x(tool_build_way).work(pl, {at(ox, oy + 3)}, {at(ox + 22, oy + 3)}, "ami_road_local")+" ";']
    for name, x, y in chain:
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(ox + x, oy + y)}, "0050,{name}")+" ";')
    log("industry", (ox, oy), g.sq(" ".join(code) + " return s", timeout=60))


def shot(g, x, y, name, zoom=3):
    g.sq(f"gui.set_zoom({zoom}); gui.close_all_windows(); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(3)
    path = os.path.join(out, f"{name}_{tag}.png")
    for _ in range(10):  # マウスが窓に乗ると、升の黄色い印（#265）が写ることがある。黄の画素を数えて、消えるまで撮り直す
        g.capture(path)
        im = Image.open(path).convert("RGB").crop((0, 60, 1600, 878))
        n = sum(c for c, px in im.getcolors(1 << 20) if px == YELLOW)
        if n == 0:
            return
        time.sleep(3)
    log("印が残った:", name)


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, f"_w_{tag}"), pak_dir=pak,
          simuconf_extra=["show_names = 0"]) as g:
    log("月（0 = 1 月）:", g.sq("return world.get_time().month"))
    drive_right(g)
    log("気候 arctic ->", g.climate(280, 180, 340, 360, "arctic", timeout=120))
    industry(g, 300, 300)  # 雪
    industry(g, 60, 300)   # 夏
    g.settle(15)
    log("月（0 = 1 月）:", g.sq("return world.get_time().month"))
    time.sleep(3)
    for dx, kind in ((311, "industry"), (71, "summer")):
        ox = dx - 11  # 雪は 300 から（#267 と同じ撮る場所）、夏は 60 から
        shot(g, ox + 11, 303, kind)
        shot(g, ox + 16, 302, kind + "2")  # 家具工場と家具店
        shot(g, ox + 5, 311, kind + "3")   # 炭鉱と発電所
    log("drive_on_left:", g.sq("return settings.get_drive_on_left()"))
    log("done")
if g.left_over:
    sys.exit(1)
