"""見本と今の岸壁を、草・海・船の絵に重ねて 9 升の岸を作り、記録の画像を書く（#1316）。MIT License。ゲームは起動しない。

    python -X utf8 docs/records/2026-12-26_plain-quay-ideas/compose.py --cells <render_plain.py が書いた cells> --out <置き場>
升の置き方は本体と同じ（x が画面の右下、y が左下。1 升で横 128・縦 64px）。色は、ことわりが無ければ元のまま（8 段の図だけ切り捨てる）。
夜の色は tools/art_history.py（本体の光る色の表と、夜の暗さの目安）。縮めた図は 2×2 の平均で、ゲームの縮小とは少し違う。
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import art_history  # noqa: E402
from zoom_preview import cell  # noqa: E402

OBJ = os.path.join(ROOT, "objects")
PORTS = os.path.join(OBJ, "station", "ports")
GROUND = os.path.join(OBJ, "ground", "temperate")
FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "C:/Windows/Fonts/meiryo.ttc") if os.path.isfile(p)), None)
N = 9
PAPER = (246, 247, 249)      # 草も海も敷かない所
# A = 今の岸壁、B = 荷役中、a・b = 見本 1・2。③と④は、混ぜる所をそろえて見本だけを替える
ROWS = (("①", "今の岸壁だけ", "AAAAAAAAA"), ("②", "今の岸壁と荷役中", "AABAAABAA"), ("③", "②に見本1を混ぜる", "AAaBAaaAB"),
        ("④", "②に見本2を混ぜる", "AAbBAbbAB"), ("⑤", "見本1だけ", "aaaaaaaaa"), ("⑥", "見本2だけ", "bbbbbbbbb"))
BEST = "AbaBAabAB"          # 勧める案（2 つとも足す）
WAYS = ((0, "海が左下"), (3, "海が左上"))


class Art:
    def __init__(self, cells):
        self.cells, self.memo = cells, {}

    def sheet(self, path, col, row, size=256):
        key = (path, col, row)
        if key not in self.memo:
            with Image.open(path) as im:
                self.memo[key] = cell(im, col, row, size).convert("RGBA")
        return self.memo[key]

    def quay(self, kind, way, snow):
        if kind in "AB":
            return self.sheet(os.path.join(PORTS, "quay.png" if kind == "A" else "quay_busy.png"), way, 3 if snow else 0)
        path = os.path.join(self.cells, f"{kind[0]}{way}{kind[1:]}{'_snow' if snow else ''}.png")
        return self.sheet(path, 0, 0)

    def flat(self, name, col):
        """平らな地面・水面の 1 升。シートは四角いので、升のひし形（site/spec/ground.md の「平らな菱形」）に切り抜く。"""
        key = ("flat", name, col)
        if key not in self.memo:
            im = self.sheet(os.path.join(GROUND, name), col, 0).copy()
            mask = Image.new("L", im.size, 0)
            for k in range(1, 128):
                w = 4 * min(k, 128 - k)
                mask.paste(255, (128 - w // 2, 128 + k, 128 + w // 2, 129 + k))
            im.putalpha(mask)
            self.memo[key] = im
        return self.memo[key]

    def land(self, snow):
        return self.flat("texture-climate.png", 7 if snow else 4)

    def water(self):
        return self.flat("water.png", 0)

    def ship(self, col, row):
        return self.sheet(os.path.join(OBJ, "vehicle", "water", "cargo_ship", "cargo_ship.png"), col, row, 512)


def scene(art, kinds, way, snow=False, night=False, ship=None, margin=(40, 70)):
    """岸に沿って kinds を並べた絵（RGB）。向き 0 は x に沿い海が +y、向き 3 は y に沿い海が -x。"""
    n = len(kinds)
    quays = {((i, 0) if way == 0 else (0, i)): k for i, k in enumerate(kinds)}
    pos = lambda x, y: ((x - y) * 128, (x + y) * 64)      # noqa: E731
    xs, ys = zip(*(pos(*q) for q in quays))
    x0, y0 = min(xs) - margin[0], min(ys) + 128 - margin[1]
    size = (max(xs) + 256 + margin[0] - x0, max(ys) + 256 + margin[1] - 20 - y0)
    out = Image.new("RGBA", size, PAPER + (255,))
    # 岸のまわりだけ草と海を敷く（陸 1 升・海 1 升、船があれば 2 升、両端は 1 升先まで）
    sea = 2 if ship else 1
    along, across = range(-1, n + 1), (range(-1, sea + 1) if way == 0 else range(-sea, 2))
    tiles = sorted(((x, y) for x in (along if way == 0 else across) for y in (across if way == 0 else along)), key=lambda q: (q[0] + q[1], q[1]))
    put = lambda im, q, d=0: paste(out, im, pos(*q)[0] - x0 + d, pos(*q)[1] - y0 + d)      # noqa: E731
    for x, y in tiles:
        wet = y > 0 if way == 0 else x < 0
        put(art.water() if wet else art.land(snow), (x, y))
    for q in tiles:
        if q in quays:
            put(art.quay(quays[q], way, snow), q)
        if ship and q == ship[0]:
            put(art.ship(*ship[1]), q, -128)
    out = out.convert("RGB")
    if night:
        out = art_history.recolor(out, lambda p: p if p == PAPER else art_history.NIGHT_LIGHTS.get(p) or art_history.darken(p))
    return out


def paste(out, im, x, y):
    if x < out.width and y < out.height and x + im.width > 0 and y + im.height > 0:
        out.paste(im, (x, y), im)


def label(im, text, size=22):
    """上に白い帯と題を付ける。"""
    band = size + 14
    out = Image.new("RGB", (im.width, im.height + band), (255, 255, 255))
    out.paste(im, (0, band))
    ImageDraw.Draw(out).text((10, 6), text, fill=(0, 0, 0), font=ImageFont.truetype(FONT, size))
    return out


def stack(images, across=1, gap=8):
    w, h = max(i.width for i in images), max(i.height for i in images)
    rows = -(-len(images) // across)
    out = Image.new("RGB", (w * across + gap * (across - 1), h * rows + gap * (rows - 1)), (255, 255, 255))
    for n, im in enumerate(images):
        out.paste(im, ((n % across) * (w + gap), (n // across) * (h + gap)))
    return out


def on_ground(art, im, way, snow=False, night=False, land=True):
    """1 升の見本を、まわりに草と海を敷いて見せる（256 × 176）。land=False なら海だけを敷く。"""
    out = Image.new("RGBA", (256, 176), PAPER + (255,))
    for dx, dy in ((-1, -1), (0, -1), (-1, 0), (1, -1), (0, 0), (-1, 1), (1, 0), (0, 1), (1, 1)):
        wet = {0: dy > 0, 1: dx > 0, 2: dy < 0, 3: dx < 0}[way]
        if not (wet or land or dx == dy == 0):      # 岸壁の升の下の地面は、いつも敷く
            continue
        g = art.water() if wet else art.land(snow)
        paste(out, g, (dx - dy) * 128, (dx + dy) * 64 - 90)
    paste(out, im, 0, -90)
    out = out.convert("RGB")
    return art_history.recolor(out, lambda p: art_history.NIGHT_LIGHTS.get(p) or art_history.darken(p)) if night else out


def enlarge(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def sample(art, kind, title):
    """4 つの向きの等倍（上）と 3 倍（下）。"""
    cells = [on_ground(art, art.quay(kind, w, False), w, land=False) for w in range(4)]
    big = stack([enlarge(c, 3) for c in cells], 2)
    small = stack(cells, 4)
    out = Image.new("RGB", (big.width, small.height + 8 + big.height), (255, 255, 255))
    out.paste(small, (0, 0))
    out.paste(big, (0, small.height + 8))
    return label(out, title)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cells", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", help="書く画像の名前（省くと全部）")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    art = Art(a.cells)
    half = lambda im: im.resize((im.width // 2, im.height // 2), Image.BOX)      # noqa: E731
    game = lambda im: im.point(lambda v: v & ~7)      # noqa: E731
    jobs = {
        "sample-1": lambda: sample(art, "a", "見本1 舗装だけ（上 等倍、下 3倍。海は 左下・右下・右上・左上）"),
        "sample-2": lambda: sample(art, "b", "見本2 少しの部品入り（上 等倍、下 3倍。海は 左下・右下・右上・左上）"),
        "snow-night": lambda: label(stack([enlarge(on_ground(art, art.quay(k, w, s), w, s, nt), 2) for k in "ab" for s, nt in ((True, False), (False, True)) for w in (0, 3)], 2),
                                    "見本1・見本2 の雪と夜（2倍。上から 見本1の雪、見本1の夜、見本2の雪、見本2の夜。海は 左下・左上）"),
        "row-ship": lambda: label(scene(art, BEST, 0, ship=((5, 1), (1, 1)), margin=(40, 100)), "勧める案（見本1と見本2の両方を混ぜる）に貨物船"),
        "row-snow": lambda: stack([label(scene(art, BEST, w, snow=True), f"勧める案の雪（{d}）") for w, d in WAYS]),
        "row-night": lambda: stack([label(scene(art, BEST, w, night=True), f"勧める案の夜（{d}）") for w, d in WAYS]),
        "lamp": lambda: stack([label(half(scene(art, [k + end if k == "a" else k for k in ROWS[2][2]], 0, night=nt)), f"③ 見本1の灯 {t}（{d}、1/2）", 20)
                               for nt, d in ((False, "昼"), (True, "夜")) for t, end in (("無し", ""), ("あり", "_lamp"))], 2),
        "row-8steps": lambda: label(game(scene(art, "aabbAaBbA", 0)), "8段きざみの色（見本1・見本1・見本2・見本2・今・見本1・荷役中・見本2・今）"),
    }
    jobs["overview"] = lambda: stack([label(half(scene(art, k, 0)), f"{m} {t}（海が左下、1/2）", 20) for m, t, k in ROWS], 2)
    for n, (m, t, k) in enumerate(ROWS, 1):
        jobs[f"row-{n}"] = lambda m=m, t=t, k=k: stack([label(scene(art, k, w), f"{m} {t}（{d}、等倍）") for w, d in WAYS])
    for name in a.only or jobs:
        jobs[name]().save(os.path.join(a.out, f"{name}.png"))
        print(name, flush=True)


if __name__ == "__main__":
    main()
