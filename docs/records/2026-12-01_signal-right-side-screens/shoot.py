"""#221: 信号の見え方を、地図の drive_left・signals_on_left の組み合わせで撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-01_signal-right-side-screens/shoot.py <検証環境> <ポート> <出力> <状態…> [--pak <pak のフォルダ>]
状態は d<drive_left>-s<signals_on_left>（値は 0 か 1。例 d0-s0）。1 つの状態で 1 回起動する。
設定の窓で切り替え、閉じて開き直したチェックと settings.get_drive_on_left で確かめてから、scene.nut の配置を置く。
同じ地図に片方向（4 本）と両方向（x + 60 の 4 本）を置き、列車なし・ありを撮る。出力は <出力>/<状態>_<1w|2w>_<empty|train>_<向き>.png。
設定の窓の位置は起動ごとに違うので、窓の枠（gui.get_windows）からの相対で読み、押す。
"""
import argparse
import os
import re
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BOXES = {"drive_left": 135, "signals_on_left": 157}  # チェックの、窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)  # チェックの中心の画素
SIGNALS = {"w": (66, 60), "e": (70, 70), "s": (90, 70), "n": (100, 66)}  # scene.nut の信号
DEPOTS = [(82, 60), (56, 70), (90, 56), (100, 82)]
DX = 60  # 両方向の組をずらす量

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("out")
ap.add_argument("states", nargs="+")
ap.add_argument("--pak")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)

with open(os.path.join(HERE, "scene.nut"), encoding="utf-8") as f:
    one = f.read()
two = one
for n in (2, 3):  # 両方向は 1 回置き
    two = two.replace(f"], {n}]", "], 1]")
two = re.sub(r"\[(\d+), (\d+)\](?=[,\]])", lambda m: f"[{int(m[1]) + DX}, {m[2]}]", two)
two_path = os.path.join(args.out, "two.nut")
with open(two_path, "w", encoding="utf-8", newline="\n") as f:
    f.write(two)


def open_settings(g, path):
    """設定の窓を開き、(撮った画像, 窓の x, y) を返す。"""
    for attempt in range(8):
        if attempt % 3 == 0:
            g.sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
        time.sleep(2.5)
        box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
        if not box:
            continue
        wx, wy, wh = (int(v) for v in box.split(","))
        if wh < 600:  # ほかの小さい窓
            continue
        g.capture(path)
        im = Image.open(path).convert("RGB")
        if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in BOXES.values()):
            return im, wx, wy
    raise RuntimeError(f"設定の窓が読めない: {path}")


def close(g):
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def read(g, path):
    im, wx, wy = open_settings(g, path)
    values = {k: int(im.getpixel((wx + 14, wy + y)) == ON) for k, y in BOXES.items()}
    values["api_drive_on_left"] = g.sq("return settings.get_drive_on_left()")
    close(g)
    return values


def shot(g, prefix, dx):
    for d, (x, y) in SIGNALS.items():
        g.sq(f"gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d({x + dx},{y},0)); return 1")
        time.sleep(0.8)
        path = os.path.join(args.out, f"{prefix}_{d}.png")
        g.capture(path)
        Image.open(path).convert("RGB").crop((896 - 240, 575 - 210, 896 + 240, 575 + 110)).save(path)


for state in args.states:
    d, s = re.fullmatch(r"d([01])-s([01])", state).groups()
    target = {"drive_left": int(d), "signals_on_left": int(s)}
    with Game(args.env, "flat_512_left_v64", args.port, work=os.path.join("work", "game", str(args.port)),
              pak_dir=args.pak, simuconf_extra=["show_names = 0"]) as g:
        g.wait_month(6)
        before = read(g, os.path.join(args.out, f"{state}_setting_before.png"))
        im, wx, wy = open_settings(g, os.path.join(args.out, f"{state}_setting_open.png"))
        for k, y in BOXES.items():
            if before[k] != target[k]:
                g.sq(f"gui.click({wx + 14}, {wy + y}); return 1")
                time.sleep(1.5)
        close(g)  # 本体は窓を閉じたときに値を入れる
        after = read(g, os.path.join(args.out, f"{state}_setting_after.png"))
        api = "true" if target["drive_left"] else "false"
        if {k: after[k] for k in target} != target or after["api_drive_on_left"] != api:
            raise RuntimeError(f"{state}: 切り替わっていない: {after}")
        print(state, "読み込んだまま", before, "切り替えた後", after, flush=True)
        print(g.sq_file(os.path.join(HERE, "scene.nut"), timeout=90), g.sq_file(two_path, timeout=90), flush=True)
        g.settle(20)
        shot(g, f"{state}_1w_empty", 0)
        shot(g, f"{state}_2w_empty", DX)
        for x, y in DEPOTS:
            for dx in (0, DX):
                g.sq(f"local d=depot_x({x + dx},{y},0); d.start_convoy(player_x(0), d.get_convoy_list()[0]); return 1")
        g.settle(30, speed=4)
        shot(g, f"{state}_1w_train", 0)
        shot(g, f"{state}_2w_train", DX)
        print(state, "撮った後", read(g, os.path.join(args.out, f"{state}_setting_end.png")), flush=True)
