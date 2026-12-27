"""本社 3 段（objects/city/headquarters/）の表と絵の検査（docs/buildings.md の「本社」。#920）。MIT License。

- 表（.yaml）が draw_headquarters.py の出力と同じ。hq_level が 0 から抜けなく並ぶ。登場年・引退年が無い。値段が段ごとに上がる。
- 4 つの配置 × 敷地の全部の升 × 季節 2 枚の絵がそろい、シートの大きさが足跡・セルと合う。引く絵が空でない。
- 冬の絵が夏と違い、4 つの配置の絵が互いに違う。
- 特別な色は会社の色1・色2 だけで、どの配置・季節にも、両方が十分に出る。
- 絵が敷地の菱形より下・左右へ出ない（足跡）。
- 夜の灯りのある段は front を持ち、どの向き・季節にも灯りがある。タイルの継ぎ目で切れない（#965）。
    python -X utf8 -m unittest tools/test_headquarters.py
"""
import functools
import os
import sys
import tempfile
import unittest

import numpy as np
import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FOLDER = os.path.join(ROOT, "objects", "city", "headquarters")
sys.path[:0] = [HERE, os.path.join(HERE, "blender"), FOLDER, os.path.join(FOLDER, "blender")]
import cells  # noqa: E402
import motion  # noqa: E402
import draw_headquarters as D  # noqa: E402
import lights  # noqa: E402
import render_headquarters  # noqa: E402
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402

CLEAR = (TRANSPARENT >> 16, TRANSPARENT >> 8 & 255, TRANSPARENT & 255)
HEIGHT = {1: 192, 2: 320, 3: 448}   # 全体の絵の中の、敷地の中心の y（blender/headquarters.py の frame）
MIN_LIT = {"hq_1": 450, "hq_2": 1400, "hq_3": 2300}   # 1 つの向き・季節の front の灯りの画素の下限
LIT = {st["key"] for st in D.STAGES if st.get("lit")}   # 夜の灯りのある段（front を持つ。#965）


@functools.lru_cache(maxsize=None)
def _load(key):
    with open(os.path.join(FOLDER, f"{key}.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def load(st):
    """表の中身。読むだけで、書き換えない。"""
    return _load(st["key"])


@functools.lru_cache(maxsize=None)
def png(key):
    """シートの絵を RGB で返す（灯りのある段は RGBA で、透明な画素を透明色にする）"""
    with Image.open(os.path.join(FOLDER, f"{key}.png")) as im:
        assert im.mode == ("RGBA" if key in LIT else "RGB"), im.mode
        out = Image.new("RGB", im.size, CLEAR)
        out.paste(im, (0, 0), im.getchannel("A") if im.mode == "RGBA" else None)
        return out


def refs(st, d, image="backimage"):
    """{(配置, y, x, 季節): (行, 列)}。参照の形が違えば止まる"""
    out = {}
    for layout, rows in d[image].items():
        for y, cols in rows.items():
            for x, leaf in cols.items():
                for s, name in leaf[0][0].items():
                    name, *offset = name.split(",")
                    assert offset == ([] if st["cell"] == 256 else ["-128", "-128"]), (name, offset)
                    stem, r, c = name.split(".")
                    assert stem == st["key"], name
                    out[(layout, y, x, s)] = (int(r), int(c))
    return out


def packed_rgb(c):
    """(r, g, b) を 1 つの数にする。c は (3 以上の行, ...) の配列か、3 つ組。"""
    return (np.uint32(c[0]) << 16) | (np.uint32(c[1]) << 8) | np.uint32(c[2])


def level_problems(levels):
    return [] if sorted(levels) == list(range(len(levels))) else [f"hq_level が 0 から抜けなく並んでいない: {sorted(levels)}"]


def site_image(st, layout, winter):
    """シートのセルを敷地の位置に戻した 1 枚（中心は (幅 / 2, HEIGHT)）"""
    n, cell = st["n"], st["cell"]
    size = {1: 256, 2: 512, 3: 768}[n]
    got = {}
    for (d, y, x, s), (r, c) in refs(st, load(st)).items():
        if d == layout and s == (1 if winter else 0):
            got[(x, y)] = with_front(st, st["key"]).crop((c * cell, r * cell, (c + 1) * cell, (r + 1) * cell))
    return cells.reassemble(got, size, n, n, (size // 2, HEIGHT[n]), cell, {256: (128, 192), 512: (256, 320)}[cell])


def phases_of(st):
    return st["anim"]["phases"] if st.get("anim") else 1


def with_front(st, key):
    """back に front のコマ 0（旗はここ）を重ねた絵を RGB で返す。読むだけで、書き換えない。"""
    return _with_front(key, st["n"], st["cell"], bool(st.get("anim")))


@functools.lru_cache(maxsize=None)
def _with_front(key, n, cell, animated):
    """タイルを切り出すたびにシート全体を作り直さないよう、段ごとに 1 回だけ作る。"""
    im = png(key).copy()
    if not animated:
        return im
    with Image.open(os.path.join(FOLDER, f"{key}.png")) as sheet:
        half = cell * n * len(D.SEASONS)
        front = sheet.crop((0, half, sheet.width, 2 * half))
        moving = front.getchannel("A").point(lambda a: 255 if a == 255 else 0)
        im.paste(front.convert("RGB"), (0, 0), moving)
    return im


def flag_blobs(st, sheet, layout, phase):
    """段 st の配置 layout のコマ phase で、front の会社の色の画素（旗の布）の塊の並び。塊は {敷地の位置の画素: タイル} で、6 画素未満は数えない"""
    n, cell = st["n"], st["cell"]
    size = {1: 256, 2: 512, 3: 768}[n]
    player = {(c >> 16, c >> 8 & 255, c & 255) for c in (*PLAYER1, *PLAYER2)}
    left = {}
    for y in range(n):
        for x in range(n):
            r, c = 2 * n * (1 + phase) + y, layout * n + x
            tile = sheet.crop((c * cell, r * cell, (c + 1) * cell, (r + 1) * cell))
            box = tile.getchannel("A").point(lambda a: 255 if a == 255 else 0).getbbox()
            if not box:
                continue
            wx, wy = cells.window(x, y, n, n, (size // 2, HEIGHT[n]), cell, {256: (128, 192), 512: (256, 320)}[cell])
            px = tile.load()
            left |= {(wx + i, wy + j): (x, y) for j in range(box[1], box[3]) for i in range(box[0], box[2]) if px[i, j][3] == 255 and px[i, j][:3] in player}
    out = []
    while left:
        at, tile = left.popitem()
        stack, blob = [at], {at: tile}
        while stack:
            x, y = stack.pop()
            for q in ((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                if q in left:
                    blob[q] = left.pop(q)
                    stack.append(q)
        out.append(blob)
    return [b for b in out if len(b) >= 6]


def blob_gap(a, b):
    """2 つの塊の間の、空いている画素の数（斜めも 1 と数える）"""
    return min(max(abs(x - u), abs(y - v)) for x, y in a for u, v in b) - 1


class HeadquartersTableTest(unittest.TestCase):
    def test_tables_match_the_script(self):
        self.assertEqual({f for f in os.listdir(FOLDER) if f.endswith((".yaml", ".png"))}, {f"{st['key']}{e}" for st in D.STAGES for e in (".yaml", ".png")})
        for i, st in enumerate(D.STAGES):
            with open(os.path.join(FOLDER, f"{st['key']}.yaml"), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), D.table(i, st), st["key"])

    def test_levels_and_values(self):
        ds = [load(st) for st in D.STAGES]
        self.assertEqual(level_problems([d["hq_level"] for d in ds]), [])
        cost = []
        for st, d in zip(D.STAGES, ds):
            self.assertEqual((d["obj"], d["type"], d["name"]), ("building", "hq", f"pak256_{st['key']}"))
            self.assertFalse({"intro_year", "retire_year", "passengers"} & set(d))   # passengers を書くと、level の代わりに使われる
            x, y, layouts = map(int, d["dims"].split(","))
            self.assertEqual((x, y, layouts), (st["n"], st["n"], 4))
            cost.append((d["level"] - 1) * x * y)
        self.assertTrue(0 < cost[0] < cost[1] < cost[2], cost)
        # ユーザーが決めた値（2026-12-22。建設費 5 万・36 万・126 万）
        self.assertEqual([d["level"] for d in ds], [6, 10, 15])
        self.assertEqual(cost, [5, 36, 126])

    def test_gap_in_levels_fails(self):
        self.assertTrue(level_problems([0, 2]))
        self.assertTrue(level_problems([1, 2, 3]))
        self.assertTrue(level_problems([0, 1, 1]))

    def test_flags_do_not_merge(self):
        """旗が並ぶ 2 段・3 段は、どの向き・コマでも旗の布が帯につながらず（隣との間に 2px 以上）、1 枚の布が 1 タイルに収まる（#1018）"""
        flags = {"hq_2": 4, "hq_3": 6}
        for st in D.STAGES:
            if st["key"] not in flags:
                continue
            with Image.open(os.path.join(FOLDER, f"{st['key']}.png")) as im:
                sheet = im.convert("RGBA")
            for layout in range(4):
                for phase in range(phases_of(st)):
                    blobs = flag_blobs(st, sheet, layout, phase)
                    where = (st["key"], layout, phase)
                    self.assertEqual(len(blobs), flags[st["key"]], where)
                    self.assertEqual([len(set(b.values())) for b in blobs], [1] * len(blobs), where)
                    self.assertGreaterEqual(min(blob_gap(a, b) for i, a in enumerate(blobs) for b in blobs[i + 1:]), 2, where)

    def test_blob_gap_counts_empty_pixels(self):
        a, b, c = [(0, 0)], [(2, 0)], [(3, 0)]
        self.assertEqual((blob_gap(a, b), blob_gap(a, c)), (1, 2))

    def test_every_tile_layout_and_season(self):
        for st in D.STAGES:
            n = st["n"]
            got = refs(st, load(st))
            self.assertEqual(set(got), {(d, y, x, s) for d in range(4) for y in range(n) for x in range(n) for s in range(2)})
            for (d, y, x, s), at in got.items():
                self.assertEqual(at, ((n if s == 1 else 0) + y, d * n + x), (st["key"], d, y, x, s))
            lit = st["key"] in LIT
            self.assertEqual(png(st["key"]).size, (st["cell"] * n * 4, st["cell"] * n * 2 * (1 + phases_of(st) if lit else 1)))
            self.assertEqual("frontimage" in load(st), lit, st["key"])
            if lit:   # front は、back と同じ並びで 2n 行下
                self.assertEqual(refs(st, load(st), "frontimage"), {k: (r + 2 * n, c) for k, (r, c) in got.items()})

    def test_names_are_translated(self):
        for lang in ("ja", "en"):
            with open(os.path.join(ROOT, "text", f"{lang}.tab"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            for st in D.STAGES:
                self.assertIn(f"pak256_{st['key']}", lines, lang)


class HeadquartersPictureTest(unittest.TestCase):
    def test_pictures(self):
        for st in D.STAGES:
            n = st["n"]
            seen = set()
            for d in range(4):
                for winter in (False, True):
                    with self.subTest(stage=st["key"], layout=d, winter=winter):
                        im = site_image(st, d, winter)
                        seen.add(im.tobytes())
                        count = {c: k for k, c in im.getcolors(1 << 24)}
                        total = sum(k for c, k in count.items() if c != CLEAR)
                        packed = {r << 16 | g << 8 | b: k for (r, g, b), k in count.items()}
                        self.assertEqual({c for c in packed if c in SPECIAL} - PLAYER1 - PLAYER2 - {TRANSPARENT}
                                         - set(lights.LIGHTS["lamp_head"][0]), set())   # 街灯の頭は夜に光る色（#1028）
                        self.assertGreater(sum(packed.get(c, 0) for c in PLAYER1), total * 0.008)
                        self.assertGreater(sum(packed.get(c, 0) for c in PLAYER2), 25)
                        self.check_footprint(im, n)
            self.assertEqual(len(seen), 8, st["key"])

    def test_street_lamp_glow(self):
        """どの段も、4 つの向き × 夏・雪の front に、街灯の足元の淡い光がある（#1126）。窓の灯りの段は lights.MIN_LEVEL より下がらないので、それより薄い画素で見分ける。"""
        for st in D.STAGES:
            n, cell = st["n"], st["cell"]
            with Image.open(os.path.join(FOLDER, f"{st['key']}.png")) as im:
                im = im.convert("RGBA")
            h = n * cell
            front = 2 * h        # 0 = back、次の 2 行（夏・雪）が front のコマ 0
            for d in range(4):
                for season in range(2):
                    with self.subTest(stage=st["key"], layout=d, season=season):
                        part = im.crop((d * h, front + season * h, (d + 1) * h, front + (season + 1) * h))
                        faint = sum(1 for p in part.get_flattened_data()
                                    if p[3] and p[:3] == lights._rgb(lights.GLOW_COLOR) and lights.level(p[3]) < lights.MIN_LEVEL)
                        self.assertGreater(faint, 20)

    def check_footprint(self, im, n):
        """菱形の下の 2 辺より外に絵が無く、下の角と左右の角まで届いている（ずれは 2px まで）"""
        w, cy = im.width, HEIGHT[n]
        drawn = (np.asarray(im)[cy - 40:] != CLEAR).any(axis=2)
        lowest = im.height - 1 - drawn[::-1].argmax(axis=0)   # 列ごとの一番下の絵の y
        r = 128 * n
        for x in range(w):
            edge = cy + (r - abs(x + 0.5 - w // 2)) / 2
            if not drawn[:, x].any():
                self.assertLessEqual(edge, cy + 2, x)
            else:
                low = int(lowest[x])
                self.assertLessEqual(abs(low + 1 - edge), 2.5, (x, low, edge))

    def test_no_empty_cell(self):
        for st in D.STAGES:
            for at in set(refs(st, load(st)).values()):
                r, c = at
                box = png(st["key"]).crop((c * st["cell"], r * st["cell"], (c + 1) * st["cell"], (r + 1) * st["cell"]))
                self.assertGreater(len(box.getcolors(1 << 20)), 50, (st["key"], at))

    def test_flags_move(self):
        """旗の段は、表に書いたタイルだけコマの間で絵が違う（タイルごとに始めのコマが違うので、旗が 2 つのタイルにまたがると割れる）。"""
        for st in D.STAGES:
            n, cell, phases = st["n"], st["cell"], phases_of(st)
            self.assertEqual(phases, 4, st["key"])
            with Image.open(os.path.join(FOLDER, f"{st['key']}.png")) as im:
                half = cell * n * len(D.SEASONS)
                fronts = [im.crop((0, half * (1 + p), im.width, half * (2 + p))) for p in range(phases)]
            for d in range(4):
                for winter in range(2):
                    with self.subTest(stage=st["key"], layout=d, winter=winter):
                        box = (d * n * cell, winter * n * cell, (d + 1) * n * cell, (winter + 1) * n * cell)
                        got = motion.moving_tiles([f.crop(box) for f in fronts], n, n, cell)
                        self.assertEqual(got, sorted(st["anim"]["tiles"][d], key=lambda t: (t[1], t[0])))

    def test_lights(self):
        """灯りのある段は、どの配置・季節にも灯りがあり、front の灯りは夜に暖色になる色の半透明で、back の絵の上にだけある。
        窓・入口・時計の文字盤（C1B1D1。#1028）が front で、街灯の頭（C9C9C9）は back の不透明。"""
        allowed = {packed_rgb(lights._rgb(c)) for c in lights._WARM + lights.LIGHTS["dial"][0]}
        dial = packed_rgb(lights._rgb(lights.LIGHTS["dial"][0][0]))
        head = packed_rgb(lights._rgb(lights.LIGHTS["lamp_head"][0][0]))
        for st in D.STAGES:
            if st["key"] not in LIT:
                continue
            with Image.open(os.path.join(FOLDER, f"{st['key']}.png")) as im:
                sheet = np.asarray(im.convert("RGBA"))
            w = h = st["cell"] * st["n"]
            for d in range(4):
                for s in range(2):
                    with self.subTest(stage=st["key"], layout=d, season=s):
                        back, front = (sheet[r * h:(r + 1) * h, d * w:(d + 1) * w] for r in (s, s + 2))
                        lit = (front[..., 3] > 0) & (front[..., 3] < 255)   # 255 は動く旗
                        self.assertGreater(int(lit.sum()), MIN_LIT[st["key"]])   # 1 階の窓が消えると下回る（#1028）
                        colors = set(np.unique(packed_rgb(front[lit].T)).tolist())
                        self.assertEqual(colors - allowed, set())
                        self.assertIn(dial, colors)       # 時計の文字盤
                        opaque = back[..., 3] == 255
                        self.assertTrue((packed_rgb(back[opaque].T) == head).any())
                        self.assertTrue(opaque[lit].all())
                        for p in range(1, phases_of(st)):   # どのコマにも同じ灯りがある（抜けると夜に点滅する）。旗（不透明）が隠す画素は除く
                            other = sheet[(s + 2 + 2 * p) * h:(s + 3 + 2 * p) * h, d * w:(d + 1) * w]
                            seen = (front[..., 3] != 255) & (other[..., 3] != 255) & ((front[..., 3] > 0) | (other[..., 3] > 0))
                            self.assertEqual(int((front[seen] != other[seen]).any(axis=1).sum()), 0, p)

    def test_light_mask_drops_specks(self):
        """4 画素以下の front の灯りは消し、5 画素（斜めにつながる物）と不透明の灯りは残す（#1028）。"""
        over, opaque, ss = lights.value("warm_dim"), lights.value("lamp_head"), 4
        small = [(1, 1), (2, 1), (3, 1), (4, 1)]
        diagonal = [(1, 5), (2, 6), (3, 7), (4, 8), (5, 9)]
        head = [(12, 2)]
        mask = Image.new("RGBA", (16 * ss, 16 * ss), (0, 0, 0, 255))
        for pixels, v in ((small, over), (diagonal, over), (head, opaque)):
            for x, y in pixels:
                mask.paste((v, 0, 0, 255), (x * ss, y * ss, (x + 1) * ss, (y + 1) * ss))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "light.png")
            mask.save(path)
            got = render_headquarters.light_mask(path, 16)
        at = lambda x, y: got.getpixel((x * ss, y * ss))
        self.assertEqual([at(*q) for q in small], [0] * 4)
        self.assertEqual([at(*q) for q in diagonal], [over] * 5)
        self.assertEqual(at(*head[0]), opaque)

    def test_lights_do_not_break_at_tile_seams(self):
        """2x2 の敷地の継ぎ目をまたぐ灯りも、タイルに切って戻すと、全体の絵に置いた灯りと同じ。"""
        full = Image.new("RGB", (512, 512), CLEAR)
        full.paste((60, 70, 80), (156, 270, 356, 370))
        parts = {(x, y): Image.new("RGB", (512, 512), CLEAR) for x in range(2) for y in range(2)}
        for (x, y), part in parts.items():   # 絵を十字に 4 つのタイルへ分ける
            wx, wy = cells.window(x, y, 2, 2, (256, 320), 512, (256, 320))
            box = (156 + 100 * x, 270 + 50 * y, 256 + 100 * x, 320 + 50 * y)
            part.paste((60, 70, 80), tuple(v - o for v, o in zip(box, (wx, wy, wx, wy))))
        mask = Image.new("RGB", (1536, 1536))
        mask.paste((lights.value("warm"),) * 3, (600, 900, 960, 1020))
        want = lights.apply(full, mask.getchannel("R"), 3)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "light.png")
            mask.save(path)
            got = render_headquarters.lit_parts(full, parts, path, 2, 512)
        for sheet, whole in zip(got, want):
            joined = Image.new("RGBA", (512, 512))
            for x, y in parts:
                cell = sheet.crop((x * 512, y * 512, (x + 1) * 512, (y + 1) * 512))
                joined.paste(cell, cells.window(x, y, 2, 2, (256, 320), 512, (256, 320)), cell.getchannel("A").point(lambda a: 255 if a else 0))
            self.assertEqual(joined.tobytes(), whole.tobytes())
            # どの画素も 1 つのタイルだけが持つ（二重に持つと、ゲームで灯りが重なる）
            self.assertEqual(sum(map(bool, sheet.getchannel("A").getdata())), sum(map(bool, whole.getchannel("A").getdata())))

    def test_glow_is_added_over_the_flags(self):
        """動く旗のある段（motion.split）でも、街灯の足元の光が front に乗り、旗の画素には置かない（#1126）。"""
        import motion
        base = Image.new("RGB", (64, 64), CLEAR)
        base.paste((150, 148, 140), (8, 32, 56, 56))
        flag = base.copy()
        flag.paste((200, 40, 40), (20, 36, 28, 44))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "glow.png")
            Image.new("RGB", (192, 192), (255, 255, 255)).save(path)
            _, _, fronts = motion.split(base, [flag, base], Image.new("L", (192, 192), 0), path)
        glow = lights._rgb(lights.GLOW_COLOR)
        self.assertEqual(fronts[0].getpixel((24, 40))[:3], (200, 40, 40))
        self.assertEqual(fronts[0].getpixel((48, 48))[:3], glow)
        self.assertEqual(fronts[1].getpixel((24, 40))[:3], glow)     # 旗の無いコマは、旗の通り道にも光がある

    def test_light_under_moving_part_is_dropped_up_to_a_limit(self):
        """動く所に覗く置き換え型の灯りは少しなら置かず（#1418 の炭鉱）、多ければ止まる。"""
        import motion
        base = Image.new("RGB", (64, 64), CLEAR)
        base.paste((150, 148, 140), (8, 8, 56, 56))
        part = base.copy()
        part.paste((60, 60, 60), (20, 20, 44, 44))
        window = next(i for i in range(1, 256) if lights.pick([i] * 9) == "window")
        for size, ok in ((1, True), (6, False)):
            mask = Image.new("L", (192, 192), 0)
            mask.paste(window, (90, 90, 90 + 3 * size, 90 + 3 * size))     # size×size 画素の灯り
            if not ok:
                with self.assertRaises(SystemExit):
                    motion.split(base, [part, base], mask)
                continue
            _, back, _ = motion.split(base, [part, base], mask)
            self.assertEqual(back.getpixel((30, 30))[:3], (150, 148, 140))


if __name__ == "__main__":
    unittest.main()
