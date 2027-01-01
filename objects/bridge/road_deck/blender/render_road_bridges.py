"""床板の道路橋 4 つ（#1695）の絵を Blender で描いて、infra/road/<obj 名>/ のシートと dat を組む。MIT License。

- girder → pak256_road_bridge_concrete_girder（コンクリートの桁と柱。1905 年から、床はコンクリートの道）
- timber → pak256_road_bridge_timber（木の桁橋。1900 年から、床は土の道）
- arch → pak256_road_bridge_concrete_open_arch（開いたコンクリートのアーチ。1905 年から、床はコンクリートの道）
- rubble → pak256_road_bridge_rubble（野石積みのアーチ。1900 年から、床は土の道）

橋の形は road_bridge_parts.py。組み方は objects/bridge/stone_arch/blender/render_stone_arch.py と同じで、その関数を使う。
違うのは、床に敷く道（コンクリートか土）・材の色の段・土の道の縁の埋め方。way.json は持たない。
床は橋の材の影で道より暗くなるので、南と西の端の床は、つながる道のセルの平均の明るさまで上げる（LIFT）。

    python -X utf8 objects/bridge/road_deck/blender/render_road_bridges.py                                     # 4 つとも全部描いて組む
    python -X utf8 objects/bridge/road_deck/blender/render_road_bridges.py --style girder                      # 1 つだけ
    python -X utf8 objects/bridge/road_deck/blender/render_road_bridges.py --style girder --draw flat pier     # 名前に flat か pier を含む変種だけ描く（組まない）
    python -X utf8 objects/bridge/road_deck/blender/render_road_bridges.py --assemble                          # 描かずに、途中の絵から組む

途中の絵とログは build/blender/road_bridges/（git 無視）。2 回流して同じ画素になるように、いつも CPU で描く。CI では流さない（Blender が要る）。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "bridge", "stone_arch", "blender"))
import render_stone_arch as A  # noqa: E402  tools/ と tools/blender/ も sys.path に入る
from render_stone_arch import CELL, CLEAR, ami_way_hooks, opaque, post, render, way_icons  # noqa: E402

CONCRETE, DIRT = (f"infra/road/pak256_road_{n}/pak256_road_{n}" for n in ("concrete", "dirt"))
# 形 → (obj の名前, 床の道, 値, 緑の段 g から赤と青の段への差)
STYLES = {
    "girder": ("pak256_road_bridge_concrete_girder", CONCRETE,
               {"intro_year": 1905, "cost": 68000, "maintenance": 2300, "topspeed": 70, "max_length": 64, "pillar_distance": 1},
               (lambda g: 0 * g, lambda g: 0 * g - 1)),
    "timber": ("pak256_road_bridge_timber", DIRT,
               {"intro_year": 1900, "cost": 43000, "maintenance": 2400, "topspeed": 30, "max_length": 64, "pillar_distance": 1},
               (lambda g: np.rint(g * .16).clip(0, 2), lambda g: -np.rint(g * .21).clip(1, 3))),   # 灰色がかった茶
    "arch": ("pak256_road_bridge_concrete_open_arch", CONCRETE,
             {"intro_year": 1905, "cost": 76000, "maintenance": 2500, "topspeed": 70, "max_length": 64, "pillar_distance": 1},
             (lambda g: 0 * g, lambda g: 0 * g - 1)),
    "rubble": ("pak256_road_bridge_rubble", DIRT,
               {"intro_year": 1900, "cost": 50000, "maintenance": 2600, "topspeed": 30, "max_length": 64, "pillar_distance": 1},
               (lambda g: 0 * g, lambda g: 0 * g - 1)),
}
LIFT = ("timber", "arch", "rubble")                                # 南と西の端の床を、道のセルの明るさに合わせる形
BATCH = 10


def load(path):
    with Image.open(os.path.join(ROOT, path + ".png")) as im:
        return np.array(im.convert("RGB"))


def draw(work, picked, blender=None):
    os.makedirs(work, exist_ok=True)
    for i in range(0, len(picked), BATCH):
        part = picked[i:i + BATCH]
        cmd = render.command(render.find_blender(blender), os.path.join(HERE, "road_bridge_parts.py"), work, part)
        render.run_blender(cmd, os.path.join(work, f"blender_{part[0]}.log"), choice=("cpu", "2 回流して同じ画素にするため"))


def tint(rgb, offsets):
    """材の色の段。暖色の画素は、緑の段からの差を決まった値にする（雪と影の青い画素は、8 段きざみに落とすだけ）。"""
    out, g = A.level(rgb), rgb[..., 1] // 8
    warm = rgb[..., 0] - rgb[..., 2] > 2
    fixed = np.stack([g + offsets[0](g), g, g + offsets[1](g)], 2) * 8 + 4
    out[warm] = fixed.clip(4, 252)[warm]
    return out


def shift(a, dx, dy):
    return np.roll(a, (dy, dx), (0, 1))


def widen(tile, way, snow):
    """土の道の不ぞろいな縁を埋めて、床の幅いっぱいの土にする。縁の暗い画素は捨て、少し内側の土の画素を写す（引き伸ばすと筋になる）。"""
    have = opaque(tile)
    if snow:                                                       # 雪の縁は白い一色なので、そのまま広げる
        return A.spread(tile, have, 14)
    ux, uy = (2, 1) if way in "ns" else (-2, 1)     # 道を横切る向き（画面）
    solid = have.copy()
    for n in (1, 2, 3):
        solid &= shift(have, ux * n, uy * n) & shift(have, -ux * n, -uy * n)
    out, got = tile.copy(), solid.copy()
    for n in (7, 10, 13):
        for s in (1, -1):
            near, color = shift(solid, s * ux * n, s * uy * n), shift(tile, s * ux * n, s * uy * n)
            new = near & ~got
            out[new], got = color[new], got | new
    return A.spread(out, got, 6)


def pave(work, name, rgb, mask, sheet, cover_sheet, dirt):
    """床の目印の所の (画素の場所, 色)。道の画素に、描いた影だけを掛ける（手本の pave と同じ。道の覆う範囲は、縁のまっすぐなコンクリートの道で見る）。"""
    raw = Image.open(os.path.join(work, name + "_raw.png"))
    n = raw.width // CELL
    mark = np.array(Image.open(os.path.join(work, name + "_ground.png")).convert("RGBA"))[..., 0] == 1
    share, cover = (x.reshape(CELL, n, CELL, n).mean((1, 3)) for x in (mark, np.array(raw.getchannel("A")) / 255))
    floor = (share >= cover * .5) & mask
    style, part, way, _, season = name.split("_")
    r, c = A.PAVING[f"{part}_{way}"]
    r += 4 if season == "snow" else 0
    at = np.s_[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
    tile = sheet[at].astype(float)
    near = floor.copy()
    for ax, d in ((1, 1), (1, -1), (0, 1), (0, -1)):
        near |= np.roll(floor, d, ax)
    seam = near & opaque(cover_sheet[at]) & ~mask
    tile = widen(tile, way, season == "snow") if dirt else A.spread(tile, opaque(tile))
    light = rgb.mean(2)
    ratio = (light / np.percentile(light[floor], 80)).clip(.5, 1)[..., None]
    ratio[ratio > .88] = 1                                       # 薄い影は捨てる（段に落とすと、道の粒が消えた斑に見える）
    ratio[seam] = 1
    floor = floor | seam
    color = np.where(ratio < 1, A.level(tile * ratio), tile)[floor]
    if style in LIFT and part != "flat" and way in "sw":
        road = sheet[at][opaque(sheet[at])].mean()
        color = np.rint(color * max(1, road / color.mean())).clip(0, 255)
    return floor, color


def art(work, style, name, sheet, cover_sheet):
    _, way, _, offsets = STYLES[style]
    name = f"{style}_{name}"
    rgb = np.array(post.cell(os.path.join(work, name + "_raw.png"), CELL)).astype(float)
    mask = opaque(rgb)
    out = tint(rgb, offsets)
    if "_back_" in name and "_pier_" not in name:
        floor, color = pave(work, name, rgb, mask, sheet, cover_sheet, way == DIRT)
        out[floor] = color
        mask = mask | floor
    out = np.array(post.avoid_special(Image.fromarray(out.astype(np.uint8))))
    out[~mask] = CLEAR
    return out


def cursor_sign(road, sheet, speed):
    dat = way_icons.read_dat(os.path.join(ROOT, road + ".dat"))
    if int(dat["topspeed"]) != speed:
        raise SystemExit("道と速さが違うので、札を写せない")
    r, c = way_icons.cell_of(dat["cursor"])
    out = np.empty((CELL, CELL, 3), np.uint8)
    out[:] = CLEAR
    out[:A.CURSOR_SIGN] = sheet[r * CELL:r * CELL + A.CURSOR_SIGN, c * CELL:(c + 1) * CELL]
    return out


def dat_text(style):
    """手本の dat_text に、この橋の名前と値を入れて読む（手本の変数は元に戻す。検査が同じプロセスで手本も読むため）。"""
    name, _, values, _ = STYLES[style]
    keep = A.TARGET, A.VALUES
    A.TARGET, A.VALUES = f"{name}/{name}", values
    try:
        return A.dat_text()
    finally:
        A.TARGET, A.VALUES = keep


def assemble(work, style, folder):
    name, way, values, _ = STYLES[style]
    text = dat_text(style)
    dat = dict(ln.split("=", 1) for ln in text.split("\n") if "=" in ln)
    road, cover = load(way), load(CONCRETE)
    sheet = np.empty_like(load(A.SOURCE))
    sheet[:] = CLEAR

    def at(key):
        r, c = way_icons.cell_of(dat[key])
        return np.s_[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
    for key in dat:
        part = A.variant_of(key) if key.startswith(("back", "front")) else None
        if part:
            sheet[at(key)] = art(work, style, part, road, cover)
    cursor = cursor_sign(way, road, values["topspeed"])
    for key in ("backimage[ns][0]", "frontimage[ns][0]"):
        cell = sheet[at(key)]
        cursor[opaque(cell)] = cell[opaque(cell)]
    sheet[at("cursor")] = cursor
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".png")
    Image.fromarray(ami_way_hooks.bridge_wall_front(sheet, text)).save(path, optimize=True)
    with open(os.path.join(folder, name + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {name}: objects/bridge/road_deck/blender/render_road_bridges.py が書き出す。手で直さない\n" + text)
    way_icons.write(path, name, {name: os.path.join(folder, "way.json")})
    print(f"[road_bridges] {path} を書いた", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--style", nargs="+", choices=list(STYLES), default=list(STYLES), help="描く橋（省くと全部）")
    ap.add_argument("--draw", nargs="+", metavar="語", help="名前にどれかの語を含む変種だけ描く（組まない）")
    ap.add_argument("--season", choices=("summer", "snow"), help="--draw でこの季節だけ描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵から組む")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "road_bridges"), help="途中の絵とログの置き場")
    ap.add_argument("--out", default=os.path.join(ROOT, "infra", "road"), help="この下に <obj 名>/ を作る")
    a = ap.parse_args(argv)
    if a.draw and a.assemble:
        ap.error("--draw と --assemble は一緒に使わない")
    if a.season and not a.draw:
        ap.error("--season は --draw と一緒に使う（片方の季節だけ描いて組むと、古い途中の絵が混ざる）")
    work = os.path.abspath(a.work)
    if not a.assemble:
        picked = [f"{s}_{v}" for s in a.style for v in A.names() if not a.draw or any(w in v for w in a.draw)]
        picked = [v for v in picked if not a.season or v.endswith(a.season)]
        if not picked:
            ap.error(f"当たる変種が無い: {a.draw}")
        draw(work, picked, a.blender)
    if not a.draw:
        for s in a.style:
            assemble(work, s, os.path.join(os.path.abspath(a.out), STYLES[s][0]))


if __name__ == "__main__":
    main()
