"""#221: 信号の見え方を、地図の drive_left・signals_on_left の組み合わせで撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-01_signal-right-side-screens/shoot.py <検証環境> <ポート> <出力> <状態…> [--pak <pak のフォルダ>]
状態は d<drive_left>-s<signals_on_left>（値は 0 か 1。例 d0-s0）。1 つの状態で 1 回起動する。
設定の窓で切り替え、閉じて開き直したチェックと settings.get_drive_on_left で確かめてから、scene.nut の配置を置く。
同じ地図に片方向（4 本）と両方向（x + 60 の 4 本）を置き、列車なし・ありを撮る。出力は <出力>/<状態>_<1w|2w>_<empty|train>_<向き>.png。
設定の窓の位置は起動ごとに違うので、窓の枠（gui.get_windows）からの相対で読み、押す。

置いてある信号の確かめ（保存データ）:
- `--save-to <ファイル>`: 撮った後に、保存の窓の Ok で作業フォルダの写しに保存して、<ファイル> に写す。
- `--load <ファイル>`: 配置を置かずにそのファイルを読み込み、列車ありの画像（<状態>_<1w|2w>_train_<向き>.png）だけを撮る。
"""
import argparse
import hashlib
import os
import re
import shutil
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
import game  # noqa: E402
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
ap.add_argument("--save-to")
ap.add_argument("--load")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
SAVE = "flat_512_left_v64"
if args.load:  # 作業フォルダを用意した後・起動の前に、読み込むファイルを写しに置く
    launch = game.launch_command

    def launch_loaded(work, save, port, *a, **k):
        shutil.copyfile(args.load, os.path.join(work, "save", "signal221.sve"))
        return launch(work, "signal221", port, *a, **k)

    game.launch_command = launch_loaded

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


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def save_game(g, src, dst):
    """保存の窓の Ok を押して、作業フォルダの写し src が書き換わったら dst に写す。"""
    old = sha(src)
    g.sq("gui.close_all_windows(); gui.open_dialog_tool(13); return 1")
    time.sleep(3)
    ok = g.sq('local r=""; local walk; walk=function(c){ if (c.role=="button" && "text" in c && c.text=="Ok") r=c.screen_bounds.x+","+c.screen_bounds.y+","+c.screen_bounds.w+","+c.screen_bounds.h; if ("children" in c) foreach (k in c.children) walk(k); }; foreach (w in gui.get_windows()) if (w.top) foreach (c in gui.get_window_components(w.id)) walk(c); return r')
    x, y, w, h = (int(n) for n in ok.split(","))
    g.sq(f"gui.click({x + w // 2}, {y + h // 2}); return 1")
    for _ in range(30):
        time.sleep(2)
        if sha(src) != old:
            break
    time.sleep(3)
    if sha(src) == old:
        raise RuntimeError("保存されていない")
    shutil.copyfile(src, dst)
    print("保存した", dst, flush=True)


for state in args.states:
    d, s = re.fullmatch(r"d([01])-s([01])", state).groups()
    target = {"drive_left": int(d), "signals_on_left": int(s)}
    work = os.path.join("work", "game", str(args.port))
    with Game(args.env, SAVE, args.port, work=work, pak_dir=args.pak, simuconf_extra=["show_names = 0"]) as g:
        if args.load:
            loaded = read(g, os.path.join(args.out, f"{state}_setting_loaded.png"))
            if {k: loaded[k] for k in target} != target:
                raise RuntimeError(f"{state}: 読み込んだ地図の設定が違う: {loaded}")
            n = g.sq("local n=0; foreach (p in [%s]) if (square_x(p[0],p[1]).get_ground_tile().find_object(mo_signal)) n++; return n"
                     % ",".join(f"[{x + dx},{y}]" for x, y in SIGNALS.values() for dx in (0, DX)))
            print(state, "読み込んだままの設定", loaded, "信号の数", n, flush=True)
            time.sleep(5)
            shot(g, f"{state}_1w_train", 0)
            shot(g, f"{state}_2w_train", DX)
            continue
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
        if args.save_to:
            save_game(g, os.path.join(work, "save", SAVE + ".sve"), args.save_to)
