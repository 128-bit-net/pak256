"""歩行者 3 人の案 B（整えた点の絵）と、男性の歩く 4 コマを書き出す（#929）。Pillow だけで動く。MIT License。

    python -X utf8 docs/records/2026-12-22_street-ideas/pixel_people.py

- 1 文字 = 1 画素。9 列で、足元の中心は 5 列目。光は左上から（左の列が明るい）。
- 描くのは左を向く 3 つ（side = 真横、front34 = 斜め手前、back34 = 斜め奥）と、正面・背面。右を向く絵は左右を返し、明るい色と暗い色を入れ替える。
- 縁の画素は少し暗くする（EDGE）。書くのは `person_<人>_b.png`・`walk_b.png`（48x48 のセル。足元は (24, 36)。案 A と同じ並び）。
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicles as V  # noqa: E402
from specialcolors import safe  # noqa: E402

CELL, FOOT = 48, (24, 36)
EDGE = 0.86
# 文字 → (部分, 明るさ)。左右を返すときは明るさの 1 番目と 3 番目を入れ替える
LETTERS = {c: (part, k) for part, letters in (("hair", "abc"), ("skin", "def"), ("coat", "gij"), ("legs", "klm"), ("shoes", "sst"), ("shirt", "www"))
           for k, c in enumerate(letters)}
LETTERS.update(s=("shoes", 1), w=("shirt", 1))
TONE = (1.18, 1.0, 0.74)
COLORS = {
    "man": dict(hair=(66, 48, 40), skin=(232, 184, 146), coat=(96, 134, 196), legs=(108, 104, 116), shoes=(62, 46, 40), shirt=(232, 232, 224)),
    "woman": dict(hair=(124, 72, 42), skin=(240, 194, 158), coat=(204, 58, 66), legs=(224, 172, 138), shoes=(110, 42, 46), shirt=(236, 224, 200)),
    "child": dict(hair=(240, 198, 48), skin=(238, 190, 152), coat=(60, 154, 100), legs=(74, 92, 142), shoes=(60, 50, 50), shirt=(232, 232, 224)),
}
MAN_TOP = """
...abb...
..abbbc..
..debbc..
..deebc..
...def...
"""
MAN_SIDE = MAN_TOP + """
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
"""
FIGURES = {
    "man": {
        "side": MAN_SIDE,
        "front34": """
...abb...
..abbbc..
..deebc..
..deefc..
...eef...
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
...abb...
..abbbc..
..abbbc..
..ebbbc..
...ebc...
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
...abb...
..abbbc..
..deeef..
..deeef..
...eef...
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
...abb...
..abbbc..
..abbbc..
..abbbc..
...bbc...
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
...abb...
..abbbc..
..debbc..
..deebc..
...dbbc..
...gibc..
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
...abb...
..abbbc..
..deebc..
..deebc..
..aefbc..
..giibc..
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
...abb...
..abbbc..
..abbbc..
..ebbbc..
..abbbc..
..abbbc..
.gibbcij.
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
...abb...
..abbbc..
..deeef..
..aeeec..
..aeefc..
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
...abb...
..abbbc..
..abbbc..
..abbbc..
..abbbc..
..abbbc..
.gibbcij.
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
..abbbc..
..aaabb..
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
# 向き → (絵, 左右を返すか)
VIEWS = {"s": ("front34", 0), "w": ("back34", 0), "sw": ("side", 0), "se": ("front", 0), "n": ("back34", 1), "e": ("front34", 1), "ne": ("side", 1), "nw": ("back", 0)}

# 男性の歩く 4 コマ（左向き）。0・2 = 両足が開く（前に出る腕と脚が入れ替わる）、1・3 = 片足で立ち、もう片足を後ろへ上げる
WALK = [MAN_TOP + body for body in ("""
...gij...
..wgiij..
..giijj..
..giijj..
.gjiiijf.
.ejiiij..
...klm...
..kllmm..
..kl.mm..
.kl...mm.
.ss...tt.
""", """
...gij...
..wgiij..
..giijj..
..gijij..
..gijij..
..gijfj..
...klm...
...klm...
...klmm..
...kl.tt.
..sss....
""", """
...gij...
..wgiij..
..gijjj..
..gjijj..
.gjiiij..
.eijijf..
...klm...
..mmllm..
..mm.lm..
.mm...lm.
.tt...ss.
""", """
...gij...
..wgiij..
..giijj..
..gijij..
..gijij..
..gijfj..
...klm...
...mlm...
...mmlm..
...mm.ss.
..ttt....
""")]


def draw(text, colors, mirror=0):
    rows = [r for r in text.split("\n") if r]
    assert all(len(r) == 9 for r in rows), rows
    px = {}
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                part, k = LETTERS[c]
                px[(8 - x if mirror else x, y)] = (part, 2 - k if mirror and part != "shoes" else k)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    for (x, y), (part, k) in px.items():
        edge = any((x + a, y + b) not in px for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        rgb = safe([v * TONE[k] * (EDGE if edge else 1) for v in colors[part]])
        img.putpixel((FOOT[0] - 4 + x, FOOT[1] + 1 - len(rows) + y), rgb + (255,))
    return img


def strip(cells, name):
    out = Image.new("RGBA", (CELL * len(cells), CELL), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        out.paste(c, (CELL * i, 0))
    out.save(os.path.join(HERE, name), optimize=True)


def main():
    for who, figs in FIGURES.items():
        strip([draw(figs[VIEWS[d][0]], COLORS[who], VIEWS[d][1]) for d in V.DIRECTIONS], f"person_{who}_b.png")
    strip([draw(t, COLORS["man"]) for t in WALK], "walk_b.png")


if __name__ == "__main__":
    main()
