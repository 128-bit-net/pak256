"""石のアーチの道路橋（1900 年から。#1512）の絵を Blender で描いて、infra/road/pak256_road_bridge_stone/ のシートと dat を組む。MIT License。

橋の形は stone_arch_parts.py。床には、石畳の道（pak256_road_cobble）のシートの画素をそのまま敷く（橋の口で道とつなぎ目が出ない）。
シートの大きさと並び・dat の絵の指定は、今の道路の橋（pak256_road_bridge）の dat から取る。違うのは名前と VALUES の値、雪の橋脚のセル（行 10）。
カーソルの印の置き場も今の橋のシートから測る。アイコン（セル 0.0）は新しい絵から tools/way_icons.py が描く。way.json は持たない。

    python -X utf8 objects/bridge/stone_arch/blender/render_stone_arch.py                     # 全部描いて組む
    python -X utf8 objects/bridge/stone_arch/blender/render_stone_arch.py --draw flat pier    # 名前に flat か pier を含む変種だけ描く（組まない）
    python -X utf8 objects/bridge/stone_arch/blender/render_stone_arch.py --assemble          # 描かずに、途中の絵から組む

途中の絵とログは build/blender/stone_arch/（git 無視）。2 回流して同じ画素になるように、いつも CPU で描く（GPU は描くたびに少し違う）。
1 回の Blender が長くならないように、変種を BATCH 枚ずつに分けて流す。CI では流さない（Blender が要る）。
"""
import argparse
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import ami_way_hooks  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import way_icons  # noqa: E402

CELL, CLEAR = 512, np.array(post.CLEAR)
SOURCE = "infra/road/pak256_road_bridge/pak256_road_bridge"
COBBLE = "infra/road/pak256_road_cobble/pak256_road_cobble"
TARGET = "infra/road/pak256_road_bridge_stone/pak256_road_bridge_stone"
VALUES = {"intro_year": 1900, "retire_year": 1930, "cost": 56000, "maintenance": 1300, "topspeed": 40, "max_length": 64, "pillar_distance": 1}
SNOW_PIER_ROW = 10               # 雪の橋脚を置く行（今の橋のシートでは空き）
CURSOR_SIGN = 188                # カーソルのセルで、これより上は道具の印
BATCH = 10
ENDS = [f"{p}_{d}" for p in ("ramp1", "ramp2", "start1", "start2") for d in "nsew"]
# 床の形 → 石畳の道のシートの (行, 列)。雪は 4 行下
PAVING = {"flat_ns": (0, 2), "flat_ew": (0, 3), **{f"start{i}_{d}": (0, 2 if d in "ns" else 3) for i in (1, 2) for d in "nsew"},
          **{f"ramp{i}_{d}": (1, (0 if i == 1 else 5) + c) for i in (1, 2) for c, d in enumerate("nwse")}}


def names():
    """描く変種（stone_arch_parts.py の VARIANTS と同じ）。"""
    out = []
    for season in ("summer", "snow"):
        out += [f"{p}_{layer}_{season}" for p in ["flat_ns", "flat_ew"] + ENDS for layer in ("back", "front")]
        out += [f"pier_{ax}_back_{season}" for ax in ("ns", "ew")]
    return out


def draw(work, picked, blender=None):
    os.makedirs(work, exist_ok=True)
    for i in range(0, len(picked), BATCH):
        cmd = render.command(render.find_blender(blender), os.path.join(HERE, "stone_arch_parts.py"), work, picked[i:i + BATCH])
        render.run_blender(cmd, os.path.join(work, f"blender_{i // BATCH}.log"), choice=("cpu", "2 回流して同じ画素にするため"))


def level(v):
    """本体は R・G・B を別々に 8 段きざみへ落とすので、緑の段を基準に赤と青の段を決め、色味のばらつきを消す。"""
    g = v[..., 1:2] // 8
    return ((g + np.rint((v - v[..., 1:2]) / 8)) * 8 + 4).clip(0, 255)


def stone(rgb):
    """石の色の段。暖色の画素は、緑の段からの差を決まった値にする（石ごとに桃色や緑に転ばない）。雪と影の青い画素は level のまま。"""
    out, g = level(rgb), rgb[..., 1] // 8
    warm = rgb[..., 0] - rgb[..., 2] > 8
    fixed = np.stack([g + 1, g, g - np.where(g >= 9, 2, 1)], 2) * 8 + 4
    out[warm] = fixed.clip(4, 252)[warm]
    return out


def opaque(rgb):
    return (rgb != CLEAR).any(2)


def spread(rgb, mask, n=12):
    """透明な画素を、隣の画素の色で埋めて広げる。"""
    rgb, mask = rgb.copy(), mask.copy()
    for _ in range(n):
        for ax, d in ((1, 1), (1, -1), (0, 1), (0, -1)):
            near, color = np.roll(mask, d, ax), np.roll(rgb, d, ax)
            new = near & ~mask
            rgb[new], mask = color[new], mask | new
    return rgb


def pave(work, name, rgb, mask, cobble):
    """石畳の目印の所の (画素の場所, 色)。石畳の道の画素に、描いた影だけを掛ける。"""
    raw = Image.open(os.path.join(work, name + "_raw.png"))
    n = raw.width // CELL
    mark = np.array(Image.open(os.path.join(work, name + "_ground.png")).convert("RGBA"))[..., 0] == 1
    share, cover = (x.reshape(CELL, n, CELL, n).mean((1, 3)) for x in (mark, np.array(raw.getchannel("A")) / 255))
    floor = (share >= cover * .5) & mask                         # 升の辺の、一部だけ覆う画素も床に数える
    part, way, _, season = name.split("_")
    r, c = PAVING[f"{part}_{way}"]
    r += 4 if season == "snow" else 0
    tile = cobble[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL].astype(float)
    # 石畳の道が覆うのに床の絵に無い、床の隣の画素（升の端の 1px）。埋めないと、2 倍の表示で道との境に下の草が点線で透ける
    near = floor.copy()
    for ax, d in ((1, 1), (1, -1), (0, 1), (0, -1)):
        near |= np.roll(floor, d, ax)
    seam = near & opaque(tile) & ~mask
    tile = spread(tile, opaque(tile))
    light = rgb.mean(2)
    ratio = (light / np.percentile(light[floor], 80)).clip(.5, 1)[..., None]
    ratio[ratio > .94] = 1                                       # 影の無い所は、道の画素のまま
    ratio[seam] = 1
    floor = floor | seam
    return floor, np.where(ratio < 1, level(tile * ratio), tile)[floor]


def art(work, name, cobble):
    """変種の絵（RGB・透明色）。"""
    rgb = np.array(post.cell(os.path.join(work, name + "_raw.png"), CELL)).astype(float)
    mask = opaque(rgb)
    out = stone(rgb)
    if "_back_" in name and not name.startswith("pier"):
        floor, color = pave(work, name, rgb, mask, cobble)
        out[floor] = color
        mask = mask | floor
    out = np.array(post.avoid_special(Image.fromarray(out.astype(np.uint8))))
    out[~mask] = CLEAR
    return out


def variant_of(key):
    """dat の絵のキー → 変種の名前（空のセルなら None）。本体は、高さ 2 の平らな区間も backimage[..] を使う（backimage2 が無いとき）。"""
    layer, what, two, way, snow = re.fullmatch(r"(back|front)(image|ramp|start|pillar)(2?)\[(\w+)\]\[([01])\]", key).groups()
    if (what == "pillar" and layer == "front") or (what == "image" and two):
        return None
    part = {"image": "flat", "pillar": "pier"}.get(what) or what + (two or "1")
    way = {"s": "ns", "w": "ew"}[way] if what == "pillar" else way
    return f"{part}_{way}_{layer}_{'snow' if snow == '1' else 'summer'}"


def cursor_sign(cell, text):
    """カーソルの速さの札。今の橋のカーソルの札と同じ所・大きさの地に、数字を 3x5 の点（縦横 2 倍）で描く。"""
    ys, xs = np.nonzero(opaque(cell[:CURSOR_SIGN]))
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    out = np.full_like(cell, CLEAR)
    out[y0:y1 + 1, x0:x1 + 1] = 252
    out[y0 + 1:y1, x0 + 1:x1] = (28, 52, 108)
    px, py = (x0 + x1 + 1 - (len(text) * 8 - 2)) // 2, (y0 + y1 + 1 - 10) // 2
    for i, ch in enumerate(text):
        for y, row in enumerate(way_icons.DIGITS[ch].split()):
            for x, c in enumerate(row):
                if c == "#":
                    out[py + y * 2:py + y * 2 + 2, px + i * 8 + x * 2:px + i * 8 + x * 2 + 2] = 252
    return out


def dat_text():
    """今の橋の dat の名前・値・雪の橋脚の指定を替えた本文。"""
    old, new = os.path.basename(SOURCE), os.path.basename(TARGET)
    with open(os.path.join(ROOT, SOURCE + ".dat"), encoding="utf-8") as f:
        text = "\n".join(ln for ln in f.read().split("\n") if not ln.startswith("#"))
    text = re.sub(re.escape(old) + r"(?=\.\d|$)", new, text, flags=re.M)
    for key, value in VALUES.items():
        text, n = re.subn(rf"(?m)^{key}=.*$", f"{key}={value}", text)
        if n != 1:
            raise SystemExit(f"今の橋の dat に {key} の行が 1 つでない")
    text = re.sub(r"(?m)^(pillar_distance=.*)$", r"\1\npillar_asymmetric=1", text)
    text, n = re.subn(r"(?m)^(backpillar\[[sw]\]\[1\]=.*\.)2(?=\.[01],)", rf"\g<1>{SNOW_PIER_ROW}", text)
    if n != 2:
        raise SystemExit("今の橋の dat に雪の橋脚の行が 2 つでない")
    return text


def assemble(work, folder):
    text = dat_text()
    dat = dict(ln.split("=", 1) for ln in text.split("\n") if "=" in ln)
    with Image.open(os.path.join(ROOT, SOURCE + ".png")) as im:
        source = np.array(im.convert("RGB"))
    with Image.open(os.path.join(ROOT, COBBLE + ".png")) as im:
        cobble = np.array(im.convert("RGB"))
    sheet = np.empty_like(source)
    sheet[:] = CLEAR

    def at(key):
        r, c = way_icons.cell_of(dat[key])
        return np.s_[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
    for key in dat:
        name = variant_of(key) if key.startswith(("back", "front")) else None
        if name:
            sheet[at(key)] = art(work, name, cobble)
    cursor = cursor_sign(source[at("cursor")], str(VALUES["topspeed"]))
    for key in ("backimage[ns][0]", "frontimage[ns][0]"):
        cell = sheet[at(key)]
        cursor[opaque(cell)] = cell[opaque(cell)]
    sheet[at("cursor")] = cursor
    os.makedirs(folder, exist_ok=True)
    name = os.path.basename(TARGET)
    path = os.path.join(folder, name + ".png")
    sheet = ami_way_hooks.bridge_wall_front(sheet, text)  # 橋の端の欄干の下の壁を手前の絵にも写す（#1556）
    Image.fromarray(sheet).save(path, optimize=True)
    with open(os.path.join(folder, name + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {name}: objects/bridge/stone_arch/blender/render_stone_arch.py が書き出す。手で直さない\n" + text)
    way_icons.write(path, name, {name: os.path.join(folder, "way.json")})   # 使うのは置き場のフォルダだけ
    print(f"[stone_arch] {path} を書いた", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draw", nargs="+", metavar="語", help="名前にどれかの語を含む変種だけ描く（組まない）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵から組む")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "stone_arch"), help="途中の絵とログの置き場")
    ap.add_argument("--out", default=os.path.join(ROOT, os.path.dirname(TARGET)), help="シートと dat の置き場")
    a = ap.parse_args(argv)
    if a.draw and a.assemble:
        ap.error("--draw と --assemble は一緒に使わない")
    work = os.path.abspath(a.work)
    if not a.assemble:
        picked = [v for v in names() if not a.draw or any(w in v for w in a.draw)]
        if not picked:
            ap.error(f"当たる変種が無い: {a.draw}")
        draw(work, picked, a.blender)
    if not a.draw:
        assemble(work, os.path.abspath(a.out))


if __name__ == "__main__":
    main()
