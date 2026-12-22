"""歩行者の絵と表を書き出す（docs/pedestrians.md・#172）。MIT License。

絵は 1 画素ずつ決めた点の絵（#939。案は docs/records/2026-12-22_street-ideas.md の案 B）。1 文字 = 1 画素、9 列で、足元の中心は 5 列目。
光は左上から（左の列が明るい）。描くのは左を向く 3 つ（side = 真横、front34 = 斜め手前、back34 = 斜め奥）と正面・背面で、
右を向く絵は左右を返し、明るい色と暗い色を入れ替える。縁の画素は少し暗くする（EDGE）。
背丈（行数）は大人 16px・女性 15px・子ども 12px。大人の頭は 4px、子どもは 5px。

足元の位置は、本体の歩行者の動き（vehicle/pedestrian.cc の get_screen_offset）に合わせる。本体は、道路の左側を歩くときだけ
絵を (256 − 2 × offset)/256 タイル左へずらすので、絵は進む向きの右側の、道路の端から offset/256 タイルの所に足元を描く
（道路の車両と違い、左側通行のずれは足されない）。

8 方向を 256px のセルに横に並べ、種類を縦に並べたシート（2048x768）を `walkers.png` に、表を `walkers.yaml` に書く。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/pedestrian/walkers/draw_pedestrians.py
位置を確かめる試験（別の場所に書く。git に入れない）:
    ... --marker --out build/walkers_marker     向きごとに違う色の人形にする
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicles as V  # noqa: E402
from specialcolors import SPECIAL, safe  # noqa: E402

ADULT_PX = 16   # 大人の背丈（px）。実物の大きさ（約 10px）と手本の 2 倍（24px）の間。比べと理由は docs/pedestrians.md

# 向きごとの試験の色（--marker）
MARKER_COLORS = {
    "s": (230, 0, 0), "w": (0, 200, 0), "sw": (0, 80, 255), "se": (255, 220, 0),
    "n": (230, 0, 230), "e": (0, 220, 220), "ne": (255, 140, 0), "nw": (150, 90, 20),
}

# 歩行者の表。offset は道路の端から歩く線までの距離（1/256 タイル）。pak256 の街の道路の歩道は端から 0〜約 0.156 タイル（0〜40。site/spec/pedestrian.md）。
# 種類ごとに offset を変え、同じ所に重ならないようにする。height は大人に対する背丈の割合。
WALKERS = [
    {
        "name": "pak256_pedestrian_man", "title": "男性", "offset": 18, "weight": 8, "height": 1.0,
        "key": "man",
        "colors": dict(hair=(66, 48, 40), skin=(232, 184, 146), coat=(96, 134, 196), legs=(108, 104, 116), shoes=(62, 46, 40), shirt=(232, 232, 224)),
    },
    {
        "name": "pak256_pedestrian_woman", "title": "女性", "offset": 24, "weight": 8, "height": 0.92,
        "key": "woman",
        "colors": dict(hair=(124, 72, 42), skin=(240, 194, 158), coat=(204, 58, 66), legs=(224, 172, 138), shoes=(110, 42, 46), shirt=(236, 224, 200)),
    },
    {
        "name": "pak256_pedestrian_child", "title": "子ども", "offset": 12, "weight": 4, "height": 0.75,
        "key": "child",
        "colors": dict(hair=(240, 198, 48), skin=(238, 190, 152), coat=(60, 154, 100), legs=(74, 92, 142), shoes=(60, 50, 50), shirt=(232, 232, 224)),
    },
]


def shade(color, k):
    c = tuple(max(0, min(255, int(v * k))) for v in color)
    if (c[0] << 16 | c[1] << 8 | c[2]) in SPECIAL:
        c = (c[0] + 1 if c[0] < 255 else c[0] - 1, c[1], c[2])
    return c


def foot_offset_px(direction, offset):
    """セルの基準点（タイルの中心）から足元までのずれ（px）。進む向きの右側、道路の端から offset/256 タイル。"""
    # 車線のずれ（道路の中心から 3/16 タイル = 48/256）を、道路の中心から (128 - offset)/256 タイルに引き伸ばす
    k = (128 - offset) / 48
    x, y = V.lane_offset_px(direction)
    return x * k, y * k


def foot_point(direction, offset):
    """足元の画素（靴の下の行の中央）。"""
    dx, dy = foot_offset_px(direction, offset)
    return int(round(V.ORIGIN[0] + dx)), int(round(V.ORIGIN[1] + dy))


# 文字 → (部分, 明るさ)。左右を返すときは明るさの 1 番目と 3 番目を入れ替える（靴は入れ替えない）
LETTERS = {c: (part, k) for part, letters in (("hair", "abc"), ("skin", "def"), ("coat", "gij"), ("legs", "klm"))
           for k, c in enumerate(letters)}
LETTERS.update(s=("shoes", 1), t=("shoes", 2), w=("shirt", 1))
TONE = (1.18, 1.0, 0.74)
EDGE = 0.86
# 向き → (絵, 左右を返すか)
VIEWS = {"s": ("front34", 0), "w": ("back34", 0), "sw": ("side", 0), "se": ("front", 0), "n": ("back34", 1), "e": ("front34", 1), "ne": ("side", 1), "nw": ("back", 0)}

FIGURES = {
    "man": {
        "side": """
...ab....
..abbc...
..debc...
..deec...
...ef....
...gij...
..wgiij..
..giijj..
..gijij..
..gijij..
..gijfj..
...klm...
..klllm..
..kl.lm..
.kl...lm.
.ss...tt.
""",
        "front34": """
...ab....
..abbc...
..deec...
..defc...
...ef....
..giwij..
.giwwiij.
.gjiwiij.
.gjiiijj.
.gjiiijj.
.ejiiijf.
..kllmm..
..kl.lm..
..kl.lm..
..kl.lm..
.ss..tt..
""",
        "back34": """
...ab....
..abbc...
..abbc...
..ebbc...
...ec....
..giiij..
.giiiiij.
.gjiiijj.
.gjiiijj.
.gjiiijj.
.ejiiijf.
..kllmm..
..kl.lm..
..kl.lm..
..kl.tt..
..ss.....
""",
        "front": """
...ab....
..abbc...
..deef...
..deef...
...ef....
..giwij..
.giwwwij.
.gjiwijj.
.gjiiijj.
.gjiiijj.
.ejiiijf.
..kllmm..
..kl.lm..
..kl.lm..
..kl.tt..
..ss.....
""",
        "back": """
...ab....
..abbc...
..abbc...
..abbc...
...bc....
..giiij..
.giiiiij.
.gjiiijj.
.gjiiijj.
.gjiiijj.
.ejiiijf.
..kllmm..
..kl.lm..
..kl.lm..
..ss.lm..
.....tt..
""",
    },
    "woman": {
        "side": """
...ab....
..abbc...
..debc...
..debc...
...dbc...
...gic...
..giij...
..gijj...
..gijj...
..gijfj..
..giiij..
.giiiijj.
...k.lm..
..kl..m..
..ss..tt.
""",
        "front34": """
...ab....
..abbc...
..deec...
..deec...
..aefc...
..gibc...
.giiiij..
.gjiiij..
.gjiiijj.
.ejiiijf.
..giiij..
.giiiiij.
..kl.lm..
..kl.lm..
.ss..tt..
""",
        "back34": """
...ab....
..abbc...
..abbc...
..ebbc...
..abbc...
..abbc...
.gibciij.
.gjiiijj.
.gjiiijj.
.ejiiijf.
..giiij..
.giiiiij.
..kl.lm..
..kl.tt..
..ss.....
""",
        "front": """
...ab....
..abbc...
..deef...
..aeec...
..aefc...
..gieij..
.giiiiij.
.gjiiijj.
.gjiiijj.
.ejiiijf.
..giiij..
.giiiiij.
..kl.lm..
..kl.tt..
..ss.....
""",
        "back": """
...ab....
..abbc...
..abbc...
..abbc...
..abbc...
..abbc...
.gibciij.
.gjiiijj.
.gjiiijj.
.ejiiijf.
..giiij..
.giiiiij.
..kl.lm..
..ss.lm..
.....tt..
""",
    },
    "child": {
        "side": """
...abb...
.aabbbc..
..deec...
..deef...
...gij...
..giij...
..gijj...
..gijf...
...klm...
..kl.lm..
..d...f..
.ss...tt.
""",
        "front34": """
...abb...
.aabbbc..
..deefc..
..deef...
..giij...
.giiiij..
.gjiiij..
.ejiiif..
..kllm...
..kl.lm..
..d..f...
.ss..tt..
""",
        "back34": """
...abb...
..abbbc..
..abbbc..
..ebbc...
..giij...
.giiiij..
.gjiiij..
.ejiiif..
..kllm...
..kl.lm..
..d..tt..
..ss.....
""",
        "front": """
...abb...
..aaabb..
..deeef..
..deeef..
..giiij..
.giiiiij.
.gjiiijj.
.ejiiijf.
..kllmm..
..kl.lm..
..d..tt..
..ss.....
""",
        "back": """
...abb...
..abbbc..
..abbbc..
..bbbcc..
..giiij..
.giiiiij.
.gjiiijj.
.ejiiijf.
..kllmm..
..kl.lm..
..ss.f...
.....tt..
""",
    },
}


def figure_pixels(spec, direction):
    """{(x, y): 色}。原点は足元の中心、x は画面の右が正、y は上が正（靴の下の行が 0）。"""
    view, mirror = VIEWS[direction]
    rows = [r for r in FIGURES[spec["key"]][view].split("\n") if r]
    cells = {}
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                part, k = LETTERS[c]
                if mirror and part != "shoes":
                    k = 2 - k
                cells[(8 - x if mirror else x, y)] = (part, k)
    out = {}
    for (x, y), (part, k) in cells.items():
        edge = any((x + a, y + b) not in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        rgb = safe([v * TONE[k] * (EDGE if edge else 1) for v in spec["colors"][part]])
        out[(x - 4, len(rows) - 1 - y)] = tuple(rgb)
    return out


def draw_cell(spec, direction, marker=False):
    """1 方向のセル（256x256、RGBA）。"""
    cell = Image.new("RGBA", (V.CELL, V.CELL), (0, 0, 0, 0))
    fx, fy = foot_point(direction, spec["offset"])
    put = cell.load()
    for (x, y), color in figure_pixels(spec, direction).items():
        put[fx + x, fy - y] = (MARKER_COLORS[direction] if marker else color) + (255,)
    return cell


def draw_sheet(marker=False):
    """行 = WALKERS の順、列 = 向き（V.DIRECTIONS の順）。"""
    sheet = Image.new("RGBA", (V.CELL * len(V.DIRECTIONS), V.CELL * len(WALKERS)), (0, 0, 0, 0))
    for row, spec in enumerate(WALKERS):
        for col, direction in enumerate(V.DIRECTIONS):
            sheet.paste(draw_cell(spec, direction, marker), (col * V.CELL, row * V.CELL))
    return sheet


def yaml_text():
    lines = [
        "# 歩行者。この表と PNG は draw_pedestrians.py が書き出す。直すときはスクリプトを直して流し直す。",
        "# offset は道路の端から歩く線までの距離（1/256 タイル）で、絵の足元の位置と組になる（docs/pedestrians.md）。",
    ]
    for row, spec in enumerate(WALKERS):
        lines += [
            "- obj: pedestrian",
            f"  name: {spec['name']}   # {spec['title']}",
            "  copyright: pak256.LongScale チーム",
            f"  distributionweight: {spec['weight']}",
            f"  offset: {spec['offset']}",
            "  image:",
        ]
        for col, direction in enumerate(V.DIRECTIONS):
            lines.append(f"    {direction}: walkers.{row}.{col}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--marker", action="store_true", help="向きごとに違う色にする（試験用）")
    ap.add_argument("--out", default=HERE, help="書き出す場所")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    draw_sheet(args.marker).save(os.path.join(args.out, "walkers.png"))
    with open(os.path.join(args.out, "walkers.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_text())
    print("wrote", os.path.join(args.out, "walkers.png"))


if __name__ == "__main__":
    main()
