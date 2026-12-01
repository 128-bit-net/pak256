"""#232: 丘の角の明るさの前後を、同じ地形・同じ見方で撮る。MIT License。

リポジトリの直下で（先に tools/build.py を流し、前後の build/pak/ をそれぞれ別のフォルダに写しておく）:
    python -X utf8 docs/records/2026-12-01_hill-corner-screens/shoot.py <検証環境> <ポート> <pak のフォルダ> <出力フォルダ>
地図は flat_512_left_v64 の写し。左側通行なので、設定の窓で右側通行に切り替えて確かめてから撮る
（切り替え方は 2026-12-01_spec-tree-ground-screens/shoot.py と同じ）。
撮る地形は、温帯（y=160 の帯）と雪（y=210 の帯。気候を雪に塗る）で同じ並び:
1 段の坂の丘と 2 段の坂の丘（上は 3×3 升）、格子点を 1 つだけ 1 段・2 段上げた山、1 段・2 段の凹み（3×3 升）。
ほかに 14 段の台地（上は 2×2 升。#209 と同じ位置）。出力の log.txt に、設定と坂の番号を書く。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, pak, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4])
os.makedirs(out, exist_ok=True)
BOXES = {"drive_left": 135, "signals_on_left": 157}  # チェックの、窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)  # チェックの中心の画素
BANDS = (("temp", 160), ("snow", 210))


def log(*a):
    line = " ".join(str(v) for v in a)
    print(line, flush=True)
    with open(os.path.join(out, "log.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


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
    log("設定: 切り替える前", before, "後", after)


def shot(g, x, y, name, zoom=3, z=0):
    g.sq(f"gui.set_zoom({zoom}); gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(3)
    g.capture(os.path.join(out, name + ".png"))


def grid(g, tool, x1, y1, x2, y2, level):
    r = g.sq(f'local r = ""; for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) '
             f'{{ local e = command_x.{tool}(player_x(0), coord3d(x, y, {level})); if (e) r += x + "," + y + ":" + e + " " }} return r',
             timeout=280)
    if r:
        log(tool, (x1, y1, x2, y2, level), "->", r)


def raise_area(g, x1, y1, x2, y2, lift):
    for k in range(lift):
        grid(g, "grid_raise", x1, y1, x2, y2, k)


def lower_area(g, x1, y1, x2, y2, depth):
    for k in range(depth):
        grid(g, "grid_lower", x1, y1, x2, y2, -k)


def slopes(g, x1, y1, x2, y2):
    """矩形の升の「坂の番号@底の高さ」を行ごとに。"""
    return g.sq(f'local r = ""; for (local y = {y1}; y <= {y2}; y++) {{ for (local x = {x1}; x <= {x2}; x++) '
                '{ local t = square_x(x, y).get_ground_tile(); r += t.get_slope() + "@" + t.z + " " } r += "/ " } return r')


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), pak_dir=pak,
          simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6)
    right_hand(g)
    for band, y in BANDS:
        raise_area(g, 200, y, 203, y + 3, 1)       # 1 段の坂の丘
        raise_area(g, 214, y, 217, y + 3, 2)       # 2 段の坂の丘
        raise_area(g, 232, y + 2, 232, y + 2, 1)   # 格子点 1 つを 1 段
        raise_area(g, 238, y + 2, 238, y + 2, 2)   # 格子点 1 つを 2 段
        lower_area(g, 200, y + 20, 203, y + 23, 1)  # 1 段の凹み
        lower_area(g, 214, y + 20, 217, y + 23, 2)  # 2 段の凹み
    # 気候は地形の後に塗る（地形を変えると高さで決まり直る）。雪の帯の全部（丘から凹みまで）
    log("気候 arctic ->", g.climate(190, 196, 248, 245, "arctic", timeout=120))
    raise_area(g, 40, 150, 42, 152, 14)            # 雪線を超える台地
    time.sleep(3)
    for band, y in BANDS:
        log(band, "1 段の丘:", slopes(g, 199, y - 1, 203, y + 3))
        log(band, "2 段の丘:", slopes(g, 213, y - 1, 217, y + 3))
        log(band, "1 点 1 段:", slopes(g, 231, y + 1, 232, y + 2))
        log(band, "1 点 2 段:", slopes(g, 237, y + 1, 238, y + 2))
        log(band, "1 段の凹み:", slopes(g, 199, y + 19, 203, y + 23))
        log(band, "2 段の凹み:", slopes(g, 213, y + 19, 217, y + 23))
        shot(g, 202, y + 2, f"{band}_hill1")
        shot(g, 217, y + 2, f"{band}_hill2")        # 2 段は縦に長いので、先端が帯に隠れないように中心をずらす
        shot(g, 235, y + 2, f"{band}_points")
        shot(g, 202, y + 22, f"{band}_pit1")
        shot(g, 215, y + 21, f"{band}_pit2")
    shot(g, 43, 153, "plateau", zoom=8, z=7)       # 台地の全体（手前の先端まで入る中心）
    shot(g, 36, 146, "plateau_back", z=6)          # 奥の角の対角（等倍。高さ 6 の升）
    shot(g, 45, 155, "plateau_front", z=6)         # 手前の角の対角
    shot(g, 36, 155, "plateau_left", z=6)          # 左の角
    shot(g, 45, 146, "plateau_right", z=6)         # 右の角
    log("done")
if g.left_over:
    sys.exit(1)
