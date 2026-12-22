"""案 A（実物の絵）の 16 枚とカーソル 2 つを描く（#912）。MIT License。

    python -X utf8 docs/records/2026-12-22_icon-ideas/plan_a.py [--no-render] [名前 ...]

記号・地面・乗り物は model_a.py を Blender で描き（途中の絵は build/icon-ideas/）、線路と道路は置き場のシートの絵を切り、地の色の上に重ねる。
名前を渡すと、その物だけを描き直す。--no-render は、途中の絵を使って重ねるところだけを流す。
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

import icon_game as ig
from icon_game import BIG, ROOT, U, WORK

sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import ami_way  # noqa: E402
import render  # noqa: E402
import way_icons as wi  # noqa: E402

BG = {   # 種類ごとの地の色（左上 → 右下。道のアイコンと同じ形）
    "general": ((58, 150, 128), (24, 84, 70)),
    "simple": ((222, 140, 48), (142, 78, 16)),
    "dialog": ((76, 132, 212), (32, 68, 136)),
    "bar": ((152, 96, 190), (86, 46, 118)),
    "remove": ((206, 74, 62), (124, 32, 28)),
}
# 物ごとに要る、model_a.py の場面
SCENES = {n: (n,) for n in ("query", "remove", "map", "raise", "slope", "under", "money", "gear", "pause", "halt", "tram", "plane")}
SCENES["remove"] = ("remove", "remove_red")      # 赤い × はカーソル用（cursors.py）
SCENES.update(tree=("tree", "badge_plus"), railx=("badge_x",), rail=(), road=())
GAIN = {"tree": 1.3, "tram": 1.12, "halt": 1.12, "money": 1.1, "road": 1.15}   # 小さく縮めると沈む物を明るくする倍率
TREE_REF = "origin/claude/issue-896-tree-redraw"   # 木のモデル（PR 902）。main に入った後は objects/ の物を使う


def draw_map(path):
    """地図の絵（水・陸・道・印）。4 枚に折る。"""
    k = 16
    im = Image.new("RGB", (41 * k, 30 * k), (120, 190, 236))
    d = ImageDraw.Draw(im)
    P = lambda *pts: [(x * k, y * k) for x, y in pts]  # noqa: E731
    d.polygon(P((0, 0), (17, 0), (19, 6), (14, 11), (16, 17), (9, 21), (0, 19)), fill=(120, 184, 84))
    d.polygon(P((41, 8), (31, 9), (26, 15), (28, 22), (22, 26), (23, 30), (41, 30)), fill=(120, 184, 84))
    d.rectangle((*P((12.5, 8))[0], *P((27, 21))[0]), outline=(60, 60, 50), width=int(3.4 * k))
    d.rectangle((*P((13.2, 8.7))[0], *P((26.3, 20.3))[0]), outline=(255, 220, 60), width=int(2.0 * k))
    d.rectangle((0, 0, 41 * k - 1, 30 * k - 1), outline=(250, 250, 244), width=int(1.6 * k))
    im.save(path)


def way_picture(name, region, dx=0, dy=0):
    """置き場のシートの直線の道を、tools/way_icons.py と同じ重ね方で長くして、region px 四方を切る。"""
    found = ami_way.specs()
    sheet, dat = wi.load_thing(name, found)
    big = wi.repeated(wi.layer(sheet, dat))
    cx, cy = wi.deck_center(dat)
    h = region // 2
    return big.crop((cx + dx - h, cy + dy - h, cx + dx - h + region, cy + dy - h + region)).resize((BIG, BIG), Image.NEAREST)


def rendered(name):
    return Image.open(os.path.join(WORK, "a", f"{name}_raw.png")).convert("RGBA")


def compose(name, kind):
    im = ig.grad(*BG[kind])
    layers = []
    if name == "rail":
        layers = [way_picture("pak256_rail", 64)]
    elif name == "railx":
        layers = [way_picture("pak256_rail", 64, 8, 10), rendered("badge_x")]
    elif name == "road":
        layers = [way_picture("pak256_road_inter", 176)]
    elif name == "tree":
        layers = [rendered("tree"), rendered("badge_plus")]
    else:
        layers = [rendered(name)]
    for pic in layers:
        pic = ig.lift(pic, GAIN.get(name, 1.06))
        im.alpha_composite(ig.drop_shadow(pic))
        im.alpha_composite(pic)
    if name == "slope":
        im.alpha_composite(ig.dots(ig.LETTER["S"], 3, 31))
    return im


def fetch_trees():
    """木のモデルを、PR 902 のブランチから build/icon-ideas/trees/ に取り出す（main に入っていないとき）。"""
    src = "objects/scenery/trees/"
    if os.path.isfile(os.path.join(ROOT, src, "blender", "trees.py")):
        return
    for f in ("draw_trees.py", "blender/trees.py", "blender/parts_tree.py"):
        out = os.path.join(WORK, "trees", f)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        data = subprocess.run(["git", "-C", ROOT, "show", f"{TREE_REF}:{src}{f}"], check=True, capture_output=True).stdout
        with open(out, "wb") as fp:
            fp.write(data)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    os.makedirs(os.path.join(WORK, "a"), exist_ok=True)
    draw_map(os.path.join(WORK, "map.png"))
    names = args or list(SCENES)
    todo = sorted({s for n in names for s in SCENES[n]})
    if todo and "--no-render" not in sys.argv:
        if "tree" in todo:
            fetch_trees()
        render.run_blender(render.command(render.find_blender(), os.path.join(ig.HERE, "model_a.py"), os.path.join(WORK, "a"), todo),
                           os.path.join(WORK, f"a_{todo[0]}.log"))
    os.makedirs(os.path.join(ig.HERE, "a"), exist_ok=True)
    for name, kind, _, _ in ig.ICONS:
        if name in names:
            ig.master(compose(name, kind)).save(os.path.join(ig.HERE, "a", name + ".png"))


if __name__ == "__main__":
    main()
