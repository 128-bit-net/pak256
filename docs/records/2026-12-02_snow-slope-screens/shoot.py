"""#233: 雪の坂と凹みの角の前後を、同じ地形・同じ見方で撮る。MIT License。

リポジトリの直下で（先に tools/build.py を流し、案ごとの pak をそれぞれ別のフォルダに写しておく。作り方は variants.py）:
    python -X utf8 docs/records/2026-12-02_snow-slope-screens/shoot.py <検証環境> <ポート> <pak のフォルダ> <出力フォルダ>
地図は flat_512_left_v64 の写し。左側通行なので、設定の窓で右側通行に切り替えて確かめてから撮る
（切り替え方は 2026-12-01_hill-corner-screens/shoot.py と同じ）。
撮る地形は 2026-12-01_hill-corner-screens/shoot.py の温帯（y=160 の帯）と雪（y=210 の帯。気候を雪に塗る）の丘と凹みに、
雪の帯の 1 段・2 段の丘の林（木の雪の絵）と、雪の帯の縁をまたぐ丘（気候の境）、14 段の台地（高さで決まる雪）を足した。
出力の log.txt に、設定と坂の番号を書く。7 月。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, pak, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4])
OTHERS_ONLY = sys.argv[5:] == ["climates"]  # ほかの気候の 1 段・2 段の丘だけを撮る
OTHERS = (("desert", 1), ("tropic", 2), ("mediterran", 3), ("tundra", 5), ("rocky", 6))
os.makedirs(out, exist_ok=True)
BOXES = {"drive_left": 135, "signals_on_left": 157}  # チェックの、窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)  # チェックの中心の画素
BANDS = (("temp", 160), ("snow", 210))
FORESTS = ((224, 228, 1), (236, 228, 2))  # (x, y, 段): 雪の帯の丘の左上の格子点と段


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
    path = os.path.join(out, name + ".png")
    for _ in range(10):  # 実機のマウスが窓に乗ると、升の黄色い印が写ることがある。消えるまで撮り直す
        g.capture(path)
        im = Image.open(path).convert("RGB").crop((0, 60, 1600, 878))
        if not any(n for n, (r, gg, b) in im.getcolors(1 << 20) if r >= 240 and gg >= 200 and b <= 16):
            return
        time.sleep(3)
    log("印が残った:", name)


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


def other_climates(g):
    for i, (name, climate) in enumerate(OTHERS):
        y = 260 + 24 * i
        raise_area(g, 200, y, 203, y + 3, 1)
        raise_area(g, 214, y, 217, y + 3, 2)
        log("気候", name, "->", g.climate(190, y - 8, 230, y + 11, climate, timeout=120))
    time.sleep(3)
    for i, (name, _) in enumerate(OTHERS):
        y = 260 + 24 * i
        shot(g, 202, y + 2, f"{name}_hill1")
        shot(g, 217, y + 2, f"{name}_hill2")


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), pak_dir=pak,
          simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6)
    right_hand(g)
    if OTHERS_ONLY:
        other_climates(g)
        log("done")
        sys.exit(0)
    for band, y in BANDS:
        raise_area(g, 200, y, 203, y + 3, 1)       # 1 段の坂の丘
        raise_area(g, 214, y, 217, y + 3, 2)       # 2 段の坂の丘
        lower_area(g, 200, y + 20, 203, y + 23, 1)  # 1 段の凹み
        lower_area(g, 214, y + 20, 217, y + 23, 2)  # 2 段の凹み
    for x, y, lift in FORESTS:
        raise_area(g, x, y, x + 3, y + 3, lift)
    raise_area(g, 211, 194, 214, 197, 1)           # 雪の帯の縁をまたぐ丘
    # 気候は地形の後に塗る（地形を変えると高さで決まり直る）。雪の帯の全部（丘から凹みまで）
    log("気候 arctic ->", g.climate(190, 196, 248, 245, "arctic", timeout=120))
    for x, y, lift in FORESTS:
        r = g.sq(f'return command_x(tool_forest).work(player_x(1), coord3d({x - 3}, {y - 3}, 0), coord3d({x + 5}, {y + 5}, 0), "")',
                 timeout=120, player_nr=1)
        log("林", (x, y, lift), "->", r)
    raise_area(g, 40, 150, 42, 152, 14)            # 雪線を超える台地
    time.sleep(8)  # 木の絵が雪に入れ替わるのを待つ
    for band, y in BANDS:
        log(band, "1 段の丘:", slopes(g, 199, y - 1, 203, y + 3))
        log(band, "2 段の丘:", slopes(g, 213, y - 1, 217, y + 3))
        log(band, "1 段の凹み:", slopes(g, 199, y + 19, 203, y + 23))
        log(band, "2 段の凹み:", slopes(g, 213, y + 19, 217, y + 23))
        shot(g, 202, y + 2, f"{band}_hill1")
        shot(g, 217, y + 2, f"{band}_hill2")        # 2 段は縦に長いので、先端が帯に隠れないように中心をずらす
        shot(g, 202, y + 22, f"{band}_pit1")
        shot(g, 215, y + 21, f"{band}_pit2")
    for x, y, lift in FORESTS:
        shot(g, x + (3 if lift == 2 else 2), y + 2, f"forest{lift}")  # 2 段は手前の先端が帯に隠れないように
    shot(g, 213, 196, "border")                    # 雪の帯の縁（丘の中央）
    shot(g, 43, 153, "plateau", zoom=8, z=7)       # 台地の全体（手前の先端まで入る中心）
    log("done")
if g.left_over:
    sys.exit(1)
