"""アドオン作者向けの仕様の寸法の図を描く（MIT）。

使い方（リポジトリの直下で。Pillow が要る）:
    python -X utf8 site/figures/draw_spec_figures.py
出力は site/public/spec/ の PNG で、コミットする（CI では描かない）。
文字の書体は環境の日本語の書体を使うので、環境が違うと文字の画素は変わる。
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "spec")
FONTS = (
    "C:/Windows/Fonts/meiryo.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
)

TILE_M = 26.4
HEIGHT_PX_PER_M = 5.94

BG = (250, 250, 248)
INK = (30, 30, 30)
CELL = (110, 110, 120)
GROUND = (170, 205, 150)
MARK = (200, 40, 40)
DIM = (30, 80, 170)


def font(size):
    for path in FONTS:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise SystemExit("日本語の書体が見つからない。FONTS に足す。")


def text(d, xy, s, size=15, fill=INK, anchor="la"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor)


def dim_line(d, a, b, fill=DIM):
    """両端に短い縦線の付いた寸法線。"""
    d.line([a, b], fill=fill, width=2)
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    ox, oy = -(b[1] - a[1]) / n * 6, (b[0] - a[0]) / n * 6
    for x, y in (a, b):
        d.line([(x - ox, y - oy), (x + ox, y + oy)], fill=fill, width=2)


def cell(d, ox, oy, size, k):
    """左上が (ox, oy) の size px のセルを k 倍で描き、基準点を返す。"""
    shift = (size - 256) // 2

    def p(x, y):
        return (ox + (x + shift) * k, oy + (y + shift) * k)

    d.rectangle([ox, oy, ox + size * k, oy + size * k], fill=(255, 255, 255), outline=CELL, width=2)
    if size == 512:
        for i in range(0, 16, 2):
            # 中央の 256 の枠は破線
            a, b = shift + 256 * i / 16, shift + 256 * (i + 1) / 16
            for y in (shift, shift + 256):
                d.line([(ox + a * k, oy + y * k), (ox + b * k, oy + y * k)], fill=CELL)
            for x in (shift, shift + 256):
                d.line([(ox + x * k, oy + a * k), (ox + x * k, oy + b * k)], fill=CELL)
    top, right, bottom, left = p(128, 128), p(256, 192), p(128, 256), p(0, 192)
    d.polygon([top, right, bottom, left], fill=GROUND, outline=INK)
    base = p(128, 192)
    d.line([(base[0] - 10, base[1]), (base[0] + 10, base[1])], fill=MARK, width=2)
    d.line([(base[0], base[1] - 10), (base[0], base[1] + 10)], fill=MARK, width=2)
    return base


def tile_and_cell():
    img = Image.new("RGB", (1300, 720), BG)
    d = ImageDraw.Draw(img)

    k = 1.5
    ox, oy = 130, 90
    text(d, (ox, 30), "256 のセル（1 タイル。自前の物の既定）", 20)
    base = cell(d, ox, oy, 256, k)
    text(d, (base[0] + 14, base[1] - 24), "基準点 (128, 192)", 15, MARK)
    for xy, label, anchor in (
        ((128, 128), "上 (128, 128)", "md"),
        ((0, 192), "左 (0, 192)", "rd"),
        ((256, 192), "右 (256, 192)", "ld"),
        ((128, 256), "下 (128, 256)", "ld"),
    ):
        text(d, (ox + xy[0] * k, oy + xy[1] * k - 6), label, 14, INK, anchor)
    y = oy + 256 * k + 20
    dim_line(d, (ox, y), (ox + 256 * k, y))
    text(d, (ox + 128 * k, y + 8), "タイルの幅 256px（= 26.4m の正方形の対角線）", 15, DIM, "ma")
    x = ox - 82
    dim_line(d, (x, oy + 128 * k), (x, oy + 256 * k))
    text(d, (x - 6, oy + 192 * k), "128px", 15, DIM, "rm")

    k = 1.0
    ox, oy = 710, 90
    text(d, (ox, 30), "512 のセル（大きな建物・長い車両）", 20)
    base = cell(d, ox, oy, 512, k)
    text(d, (base[0] + 14, base[1] - 24), "基準点 (256, 320)", 15, MARK)
    text(d, (ox + 132, oy + 134), "破線 = 中央の 256 のセル", 14, CELL)
    text(d, (ox + 256, oy + 400), "256 のセルの座標に +128（位置合わせ ,-128,-128）", 15, INK, "ma")
    y = oy + 512 + 20
    dim_line(d, (ox, y), (ox + 512, y))
    text(d, (ox + 256, y + 8), "512px", 15, DIM, "ma")
    img.save(os.path.join(OUT, "tile-and-cell.png"), optimize=True)


def scale():
    img = Image.new("RGB", (1000, 660), BG)
    d = ImageDraw.Draw(img)
    k = 2.5
    # タイルの画面の座標。(u, v) はタイルの 2 辺に沿った 0..1 の位置。
    cx, top = 400, 230

    def p(u, v, h=0.0):
        return (cx + (u - v) * 128 * k, top + (u + v) * 64 * k - h * HEIGHT_PX_PER_M * k)

    text(d, (30, 24), "1 タイル = 16 単位 = 26.4m 四方（1 単位 = 1.65m）", 20)
    text(d, (30, 56), "画面の px は 256px のタイルでの値（図は 2.5 倍）", 15)
    d.polygon([p(0, 0), p(1, 0), p(1, 1), p(0, 1)], fill=GROUND, outline=INK)

    # 例の建物: 9m × 7m、高さ 6m の箱
    u0, v0 = 0.28, 0.34
    u1, v1 = u0 + 9 / TILE_M, v0 + 7 / TILE_M
    h = 6.0
    d.polygon([p(u0, v1), p(u1, v1), p(u1, v1, h), p(u0, v1, h)], fill=(225, 215, 200), outline=INK)
    d.polygon([p(u1, v0), p(u1, v1), p(u1, v1, h), p(u1, v0, h)], fill=(185, 175, 162), outline=INK)
    d.polygon([p(u0, v0, h), p(u1, v0, h), p(u1, v1, h), p(u0, v1, h)], fill=(160, 90, 70), outline=INK)
    text(d, (p(u1, v1)[0] - 4, p(u1, v1)[1] + 46), "例: 9m × 7m、高さ 6m の箱", 15, INK, "ma")

    # 辺の長さ
    a, b = p(0, 1), p(1, 1)
    a, b = (a[0] - 10, a[1] + 18), (b[0] - 10, b[1] + 18)
    dim_line(d, a, b)
    _, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    text(d, (30, my + 50), "辺 26.4m", 16, DIM, "la")
    text(d, (30, my + 76), "辺に沿った 1m ≒ 横 4.85px・縦 2.42px", 15, DIM, "la")

    # 対角線
    y = p(1, 1)[1] + 60
    dim_line(d, (p(0, 1)[0], y), (p(1, 0)[0], y))
    text(d, (cx, y + 10), "対角線 256px ≒ 37.3m（この向きは 1m ≒ 6.86px）", 15, DIM, "ma")

    # 高さの目盛り
    x = 800
    ground = p(1, 0)[1]
    for m in range(0, 21, 5):
        yy = ground - m * HEIGHT_PX_PER_M * k
        d.line([(x - 6, yy), (x + 6, yy)], fill=DIM, width=2)
        text(d, (x + 12, yy), "%dm = %dpx" % (m, round(m * HEIGHT_PX_PER_M)), 15, DIM, "lm")
    d.line([(x, ground), (x, ground - 20 * HEIGHT_PX_PER_M * k)], fill=DIM, width=2)
    text(d, (x - 20, ground + 20), "高さ 1m ≒ 5.94px", 16, DIM, "la")
    img.save(os.path.join(OUT, "scale.png"), optimize=True)


def vehicle_position():
    """線路の車両（length=12）を、タイルの基準点から後ろへ伸ばした図。向きは e（右下へ進む）と ne（右へ進む）。"""
    img = Image.new("RGB", (1040, 500), BG)
    d = ImageDraw.Draw(img)
    length = 12 / 16  # タイルの単位
    half = 3.9 / TILE_M / 2  # 幅 3.9m（2.8m × 1.40）
    for ox, title, heading, label in (
        (20, "e（右下へ進む。軸の向き）", (1.0, 0.0), "length 12 = 19.8m"),
        (520, "ne（右へ進む。横の斜め）", (math.sqrt(0.5), -math.sqrt(0.5)), "length 12 = 画面で約 136px（図は 0.75 倍）"),
    ):
        k = 0.75  # 3×2 のタイルが半分の幅に収まる倍率
        cx, cy = ox + 300, 300  # 基準点（タイルの中心）

        def p(x, y):
            return (cx + (x - y) * 128 * k, cy + (x + y) * 64 * k)

        # 周りの 3×3 のタイル
        for tx in (-1, 0):
            for ty in (-1, 0, 1):
                corners = [p(tx - 0.5 + a, ty - 0.5 + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                d.polygon(corners, fill=GROUND if (tx, ty) == (0, 0) else (214, 228, 200), outline=CELL)
        hx, hy = heading
        rx, ry = -hy, hx
        box = [(hx * a + rx * s, hy * a + ry * s) for a, s in ((0, half), (0, -half), (-length, -half), (-length, half))]
        d.polygon([p(*q) for q in box], fill=(214, 196, 150), outline=INK)
        d.line([p(*box[0]), p(*box[1])], fill=DIM, width=4)
        d.line([(cx - 10, cy), (cx + 10, cy)], fill=MARK, width=3)
        d.line([(cx, cy - 10), (cx, cy + 10)], fill=MARK, width=3)
        text(d, (ox + 10, 20), title, 18)
        text(d, (cx + 14, cy + 14), "基準点", 15, MARK)
        text(d, (ox + 10, 52), "青の辺 = 車体の前の端（基準点を通る）", 15, DIM)
        text(d, (ox + 10, 76), label, 15)
        a = p(0, 0)
        b = p(-hx * 0.9, -hy * 0.9)
        d.line([a, b], fill=MARK, width=1)
        text(d, (b[0], b[1] - 8), "後ろへ", 14, MARK, "md")
    img.save(os.path.join(OUT, "vehicle-position.png"), optimize=True)


def vehicle_directions():
    """pak256 の気動車のシート（objects/vehicle/rail/railcar/railcar.png）の 8 方向に、キーと基準点を書き足す。"""
    sheet = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                    "objects", "vehicle", "rail", "railcar", "railcar.png")).convert("RGBA")
    keys = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
    ways = ("左下", "左上", "左（真横）", "下（手前）", "右上", "右下", "右（真横）", "上（奥）")
    w, h = 320, 280  # 1 枠。512 のセルの基準点 (256, 320) を (160, 170) に置く
    img = Image.new("RGB", (w * 4, h * 2), BG)
    d = ImageDraw.Draw(img)
    for i, (key, way) in enumerate(zip(keys, ways)):
        ox, oy = (i % 4) * w, (i // 4) * h
        bx, by = ox + 160, oy + 170
        d.rectangle([ox, oy, ox + w - 1, oy + h - 1], outline=CELL)
        d.polygon([(bx, by - 64), (bx + 128, by), (bx, by + 64), (bx - 128, by)], fill=GROUND)
        car = sheet.crop((i * 512 + 256 - 160, 320 - 170, i * 512 + 256 + 160, 320 + 110))
        img.paste(car, (ox, oy), car)
        d.line([(bx - 10, by), (bx + 10, by)], fill=MARK, width=2)
        d.line([(bx, by - 10), (bx, by + 10)], fill=MARK, width=2)
        text(d, (ox + 10, oy + 8), "%s: 画面の%sへ進む" % (key, way), 17)
    img.save(os.path.join(OUT, "vehicle-directions.png"), optimize=True)


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402


def road_tile(d, cx, cy, k):
    """基準点が (cx, cy) の平らなタイルに、東西（画面の左上から右下）の pak256 の街の道路を描き、地面の座標の変換を返す。

    舗装は中心から 8.8m、縁石は 9.0m まで、その外は歩道（地面の絵）。寸法は site/spec/road.md の「断面」。
    """

    def p(x, y):
        return (cx + (x - y) * 128 * k, cy + (x + y) * 64 * k)

    def band(u, fill):
        y = u / TILE_M
        d.polygon([p(-0.5, -y), p(0.5, -y), p(0.5, y), p(-0.5, y)], fill=fill)

    band(TILE_M / 2, (196, 194, 188))
    band(9.0, (160, 158, 154))
    band(8.8, (120, 120, 125))
    d.line([p(-0.5, 0), p(0.5, 0)], fill=(245, 245, 245), width=2)
    return p


def cross(d, xy, fill=MARK, r=9):
    x, y = xy
    d.line([(x - r, y), (x + r, y)], fill=fill, width=3)
    d.line([(x, y - r), (x, y + r)], fill=fill, width=3)


def road_lane():
    """東へ進む車両（e）の、右側の車線の点と、左側通行で本体がずらした点。"""
    img = Image.new("RGB", (640, 900), BG)
    d = ImageDraw.Draw(img)
    k = 1.9
    length, half = 9 / 16, 3.1 / TILE_M / 2  # バス
    for oy, title, shift in ((90, "右側通行: 絵のとおり", (0, 0)), (450, "左側通行: 本体が (48, -24) ずらす", (48, -24))):
        cx, cy = 330, oy + 190
        p = road_tile(d, cx, cy, k)
        # e の右側の車線の点 (-24, 12) は、地面では (0, 3/16)
        front, side = 0.0, 3 / 16
        box = [p(front, side - half), p(front, side + half), p(front - length, side + half), p(front - length, side - half)]
        box = [(x + shift[0] * k, y + shift[1] * k) for x, y in box]
        d.polygon(box, fill=(214, 196, 150), outline=INK)
        d.line([box[0], box[1]], fill=DIM, width=4)
        cross(d, (cx, cy))
        point = (cx + (V.lane_offset_px("e")[0] + shift[0]) * k, cy + (V.lane_offset_px("e")[1] + shift[1]) * k)
        cross(d, point, DIM)
        d.line([(cx, cy), point], fill=MARK, width=1)
        text(d, (20, oy), title, 22)
        text(d, (cx + 14, cy + 14), "基準点", 19, MARK)
    text(d, (20, 16), "例: 東へ進む車両（キー e）", 22)
    text(d, (20, 50), "青の十字 = 車体の前の端の中央、青の辺 = 前の端", 18, DIM)
    text(d, (20, 820), "絵の点は基準点から (-24, 12)。左側通行では (48, -24) が", 19)
    text(d, (20, 846), "足され、基準点の反対側 (24, -12) に出る", 19)
    text(d, (20, 874), "道は pak256 の街の道路。濃い灰色が舗装、薄い灰色が歩道、白い線が中央線", 16, CELL)
    img.save(os.path.join(OUT, "road-lane.png"), optimize=True)


def pedestrian_foot():
    """offset=18 の歩行者の足元の点（東へ進む e と西へ進む w）。"""
    img = Image.new("RGB", (900, 560), BG)
    d = ImageDraw.Draw(img)
    k = 2.0
    cx, cy = 450, 300
    p = road_tile(d, cx, cy, k)
    o = 18 / 256
    y = 0.5 - o
    for sign, key, offset in ((1, "e", (-55, 27.5)), (-1, "w", (55, -27.5))):
        foot = (cx + offset[0] * k, cy + offset[1] * k)
        d.line([p(-0.5, sign * y), p(0.5, sign * y)], fill=DIM, width=1)
        cross(d, foot, DIM)
        d.line([(cx, cy), foot], fill=MARK, width=1)
    cross(d, (cx, cy))
    a, b = p(0.25, 0.5), p(0.25, 0.5 - o)
    d.line([a, b], fill=INK, width=3)
    text(d, (a[0] + 10, a[1]), "道路の端（タイルの端）から offset/256", 15)
    text(d, (cx + 14, cy - 24), "基準点", 15, MARK)
    text(d, (20, 20), "offset=18 の足元の点（青の十字）。進む向きの右側に描く", 20)
    text(d, (20, 56), "東へ進む（e）: 基準点から (-55, 27.5)　西へ進む（w）: (55, -27.5)", 16, DIM)
    text(d, (20, 520), "pak256 の街の道路。濃い灰色が舗装、薄い灰色が歩道（地面の絵）。足元は歩道に来る", 14, CELL)
    img.save(os.path.join(OUT, "pedestrian-foot.png"), optimize=True)


def road_directions():
    """pak256 のバスと石炭のトラックのシートの 8 方向に、キーと基準点を書き足す。"""
    keys = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
    w, h = 256, 180  # 1 枠。256 のセルの基準点 (128, 192) を (128, 112) に置く
    img = Image.new("RGB", (w * 4, h * 4), BG)
    d = ImageDraw.Draw(img)
    for row, name in enumerate(("bus", "coal_truck")):
        sheet = Image.open(os.path.join(ROOT, "objects", "vehicle", "road", name, name + ".png")).convert("RGBA")
        for i, key in enumerate(keys):
            ox, oy = (i % 4) * w, (row * 2 + i // 4) * h
            bx, by = ox + 128, oy + 112
            d.rectangle([ox, oy, ox + w - 1, oy + h - 1], outline=CELL)
            d.polygon([(bx, by - 64), (bx + 127, by), (bx, by + 64), (bx - 128, by)], fill=GROUND)
            car = sheet.crop((i * 256, 192 - 112, i * 256 + 256, 192 - 112 + h))
            img.paste(car, (ox, oy), car)
            cross(d, (bx, by), MARK, 7)
            text(d, (ox + 10, oy + 8), key, 17)
    img.save(os.path.join(OUT, "road-directions.png"), optimize=True)


def station_position():
    """軸に直交する位置 c（0〜1）で、線路の駅と道路の停留所の設備を置く帯を示す。上から見た 1 タイル。"""
    img = Image.new("RGB", (1260, 560), BG)
    d = ImageDraw.Draw(img)
    size = 360

    def band(ox, oy, c0, c1, fill, label, color=INK):
        d.rectangle([ox, oy + c0 * size, ox + size, oy + c1 * size], fill=fill)
        text(d, (ox + size + 10, oy + (c0 + c1) / 2 * size), label, 15, color, "lm")

    def mark(ox, oy, c, label):
        text(d, (ox - 8, oy + c * size), label, 13, DIM, "rm")
        d.line([(ox - 5, oy + c * size), (ox, oy + c * size)], fill=DIM)

    oy = 110
    ox = 90
    text(d, (ox - 60, 20), "線路の駅", 20)
    d.rectangle([ox, oy, ox + size, oy + size], fill=GROUND, outline=CELL)
    band(ox, oy, 0.405, 0.595, (150, 130, 110), "線路（道床の上の面 幅 5.0m）")
    band(ox, oy, 0.58, 1.0, (200, 198, 190), "ホーム・待合")
    for c in (0.0, 0.405, 0.58, 1.0):
        mark(ox, oy, c, ("%.3f" if c == 0.405 else "%.2f") % c)

    ox = 690
    text(d, (ox - 60, 20), "道路・路面電車の停留所", 20)
    d.rectangle([ox, oy, ox + size, oy + size], fill=(150, 150, 154), outline=CELL)
    band(ox, oy, 0.015, 0.14, (200, 198, 190), "高い物（待合・小屋）")
    band(ox, oy, 0.86, 0.985, (225, 222, 214), "空ける（手前の待合室は別）")
    for c in (0.159, 0.841):
        d.line([(ox, oy + c * size), (ox + size, oy + c * size)], fill=(245, 245, 245), width=3)
        mark(ox, oy, c, "%.3f" % c)
    text(d, (ox + size + 10, oy + 0.5 * size), "車が通る所（空ける）", 15, INK, "lm")
    for ox in (90, 690):
        text(d, (ox, oy - 12), "奥の側（画面の上の側）", 15, DIM, "ls")
        text(d, (ox, oy + size + 22), "手前の側（画面の下の側）", 15, DIM, "ls")
        text(d, (ox - 60, 52), "縦の数は軸に直交する位置 c（タイルの幅を 1）", 14, CELL)
    text(d, (30, 524), "上から見た図。0.159・0.841 は pak256 の街の道路の縁石の外端で、道路が変わると変わる", 15, CELL)
    img.save(os.path.join(OUT, "station-position.png"), optimize=True)


def cell_art(path, row, col):
    """シートの 256 のセル (row, col) を、透明色を抜いた RGBA にする。"""
    im = Image.open(path).convert("RGBA").crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))
    px = im.load()
    for y in range(256):
        for x in range(256):
            if px[x, y][:3] == (231, 255, 255):
                px[x, y] = (0, 0, 0, 0)
    return im


def ground_frame(img, d, i, cols, label):
    """i 番目の枠（256 × 220）に地面の菱形と見出しを描き、セルを貼る左上を返す。"""
    w, h = 256, 220
    ox, oy = (i % cols) * w, (i // cols) * h
    d.rectangle([ox, oy, ox + w - 1, oy + h - 1], outline=CELL)
    bx, by = ox + 128, oy + 150
    d.polygon([(bx, by - 64), (bx + 127, by), (bx, by + 64), (bx - 128, by)], fill=GROUND)
    text(d, (ox + 10, oy + 8), label, 16)
    return ox, by - 192


def station_layouts():
    """線路の駅の 16 通りの向き（objects/station/rail_stops/train_station.png）。0〜7（奥のホーム）は、絵が全部後ろ（0 行）にある。シートの列は向きの番号と逆（#1550）。"""
    path = os.path.join(ROOT, "objects", "station", "rail_stops", "train_station.png")
    labels = ("0: NS 中ほど", "1: EW 中ほど", "2: NS 南端", "3: EW 東端", "4: NS 北端", "5: EW 西端", "6: NS 両端", "7: EW 両端")
    labels = tuple(s + "（奥）" for s in labels) + tuple("%d: %s（手前）" % (i + 8, s.split(": ")[1]) for i, s in enumerate(labels))
    img = Image.new("RGB", (256 * 4, 220 * 4), BG)
    d = ImageDraw.Draw(img)
    for i, label in enumerate(labels):
        ox, top = ground_frame(img, d, i, 4, label)
        for row in (0, 1):
            art = cell_art(path, row, i ^ 8)
            img.paste(art, (ox, top), art)
    img.save(os.path.join(OUT, "station-layouts.png"), optimize=True)


def road_signs():
    """道路の標識の道具の絵（objects/signal/road_sign/*.png の 1 行 0 列）と、働き。"""
    items = (("oneway", "一方通行", "矢印の向きにだけ通れる"),
             ("choose", "停留所の選択", "空いた停留所を選んで入る（「曲がれ」ではない）"),
             ("end_of_choose", "選択の終わり", "空きを探す範囲はここまで"),
             ("min_speed_60", "最低速度 60", "60 km/h に満たない車は通れない"),
             ("private", "私道の門", "持ち主の会社（と許した会社）の車だけ通れる"))
    img = Image.new("RGB", (760, 96 * len(items)), BG)
    d = ImageDraw.Draw(img)
    for i, (key, name, what) in enumerate(items):
        y = i * 96
        d.rectangle([0, y, 759, y + 95], outline=CELL)
        art = cell_art(os.path.join(ROOT, "objects", "signal", "road_sign", "road_%s.png" % key), 1, 0)
        art = art.crop(art.getbbox())
        art.thumbnail((80, 80))
        img.paste(art, (16 + (80 - art.width) // 2, y + 8 + (80 - art.height) // 2), art)
        text(d, (120, y + 26), name, 20)
        text(d, (120, y + 58), what, 16)
    img.save(os.path.join(OUT, "road-signs.png"), optimize=True)


def signal_sheet():
    """信号のシート（objects/signal/rail_signal/rail_signal.png）の向き 4 つと状態 2 つ。矢印は列車の進む向き。"""
    path = os.path.join(ROOT, "objects", "signal", "rail_signal", "rail_signal.png")
    # (キー, 画面で進む向き)。矢印は菱形の中心から、進む向きへ
    dirs = (("n", (1, -0.5)), ("s", (-1, 0.5)), ("w", (-1, -0.5)), ("e", (1, 0.5)))
    img = Image.new("RGB", (256 * 4, 220 * 2), BG)
    d = ImageDraw.Draw(img)
    for i in range(8):
        key, (dx, dy) = dirs[i % 4]
        ox, top = ground_frame(img, d, i, 4, "image[%d]: %s、%s" % (i, key, "赤" if i < 4 else "青"))
        bx, by = ox + 128, top + 192
        a, b = (bx - dx * 40, by - dy * 40), (bx + dx * 40, by + dy * 40)
        d.line([a, b], fill=DIM, width=3)
        for side in (-1, 1):
            d.line([b, (b[0] - dx * 14 + side * dy * 14, b[1] - dy * 14 - side * dx * 3)], fill=DIM, width=3)
        art = cell_art(path, 0, i)
        img.paste(art, (ox, top), art)
    img.save(os.path.join(OUT, "signal-sheet.png"), optimize=True)


def sheet_directions(path, name, w, h, base, title):
    """512 のセルの 8 方向のシート（1 行）に、キーと基準点を書き足す。w × h の枠の base に、セルの基準点 (256, 320) を置く。"""
    sheet = Image.open(os.path.join(ROOT, *path)).convert("RGBA")
    keys = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
    ways = ("左下", "左上", "左（真横）", "下（手前）", "右上", "右下", "右（真横）", "上（奥）")
    img = Image.new("RGB", (w * 2, h * 4 + 34), BG)
    d = ImageDraw.Draw(img)
    text(d, (10, 6), title, 17)
    bx0, by0 = base
    for i, (key, way) in enumerate(zip(keys, ways)):
        ox, oy = (i % 2) * w, (i // 2) * h + 34
        bx, by = ox + bx0, oy + by0
        d.rectangle([ox, oy, ox + w - 1, oy + h - 1], outline=CELL)
        d.polygon([(bx, by - 64), (bx + 128, by), (bx, by + 64), (bx - 128, by)], fill=GROUND)
        art = sheet.crop((i * 512 + 256 - bx0, 320 - by0, i * 512 + 256 - bx0 + w, 320 - by0 + h))
        img.paste(art, (ox, oy), art)
        cross(d, (bx, by), MARK, 8)
        text(d, (ox + 10, oy + 8), "%s: 画面の%sへ進む" % (key, way), 17)
    img.save(os.path.join(OUT, name), optimize=True)


def ship_directions():
    sheet_directions(("objects", "vehicle", "water", "ferry", "ferry.png"), "ship-directions.png", 480, 300, (240, 160),
                     "pak256 の旅客船（30m、length 18）。緑の菱形が 1 タイル")


def air_directions():
    sheet_directions(("objects", "vehicle", "air", "airliner", "airliner.png"), "air-directions.png", 440, 320, (220, 180),
                     "pak256 の旅客機（Ju 52 級。18.9m、length 11）。緑の菱形が 1 タイル")


def port_layouts():
    """桟橋と岸壁の 4 通りの向き。青い線が水のある側の辺。"""
    labels = ("0: 水が南", "1: 水が東", "2: 水が北", "3: 水が西")
    img = Image.new("RGB", (256 * 4, 220 * 2), BG)
    d = ImageDraw.Draw(img)
    for row, (name, title) in enumerate((("pier", "桟橋"), ("quay", "岸壁"))):
        path = os.path.join(ROOT, "objects", "station", "ports", name + ".png")
        for i, label in enumerate(labels):
            ox, top = ground_frame(img, d, row * 4 + i, 4, "%s %s" % (title, label))
            art = cell_art(path, 0, i)
            img.paste(art, (ox, top), art)
            bx, by = ox + 128, top + 192
            up, right, down, left = (bx, by - 64), (bx + 127, by), (bx, by + 64), (bx - 128, by)
            edge = ((left, down), (down, right), (up, right), (left, up))[i]
            d.line(list(edge), fill=DIM, width=5)
    img.save(os.path.join(OUT, "port-layouts.png"), optimize=True)


def air_widths():
    """上から見た滑走路・誘導路の幅と、駅の停止線とターミナルの位置。"""
    img = Image.new("RGB", (1040, 440), BG)
    d = ImageDraw.Draw(img)
    size = 260
    asphalt, taxi, apron = (110, 110, 114), (146, 144, 140), (172, 170, 164)

    def tile(ox, oy, title):
        d.rectangle([ox, oy, ox + size, oy + size], fill=GROUND, outline=CELL)
        text(d, (ox, oy - 14), title, 20, INK, "ls")

    for ox, title, width, colour in ((40, "滑走路", 0.72, asphalt), (380, "誘導路", 0.40, taxi)):
        oy = 90
        tile(ox, oy, title)
        lo, hi = ox + (0.5 - width / 2) * size, ox + (0.5 + width / 2) * size
        d.rectangle([lo, oy + 1, hi, oy + size - 1], fill=colour)
        dim_line(d, (lo, oy + size + 22), (hi, oy + size + 22))
        text(d, ((lo + hi) / 2, oy + size + 32), "%.2f タイル（約 %.1fm）" % (width, width * TILE_M), 16, DIM, "ma")
    ox, oy = 720, 90
    tile(ox, oy, "駅（下につながる＝北向き）")
    d.rectangle([ox + 1, oy + 1, ox + size - 1, oy + size - 1], fill=apron)
    d.rectangle([ox + 0.01 * size, oy + 0.10 * size, ox + 0.15 * size, oy + 0.90 * size], fill=(60, 96, 140))
    text(d, (ox + 0.17 * size, oy + 0.80 * size), "ターミナル\n（脇の奥の辺）", 15)
    stop_y = oy + size - 0.50 * size
    d.line([(ox + size / 2, oy + size), (ox + size / 2, stop_y)], fill=(232, 196, 48), width=4)
    d.line([(ox + 0.30 * size, stop_y), (ox + 0.70 * size, stop_y)], fill=(232, 196, 48), width=6)
    text(d, (ox + 0.52 * size, stop_y + 10), "停止線（升の真ん中）", 15)
    x = ox + size + 18
    dim_line(d, (x, stop_y), (x, oy + size))
    text(d, (ox + size / 2, oy + size + 32), "つながる辺から 0.50（どの向きも同じ）", 16, DIM, "ma")
    text(d, (40, 14), "上から見た図。幅はタイルの幅（26.4m）を 1", 17, CELL)
    img.save(os.path.join(OUT, "air-widths.png"), optimize=True)


def air_layout():
    """tools/vehicle_check/air.nut の空港の並びを、上から見た升目で描く。"""
    k = 40
    ox, oy = 60, 60
    img = Image.new("RGB", (ox * 2 + 19 * k, oy + 6 * k + 90), BG)
    d = ImageDraw.Draw(img)
    runway = [(x, 0) for x in range(19)]
    taxi = [(x, 3) for x in range(2, 17)] + [(x, y) for x in (2, 16) for y in (1, 2)]
    taxi += [(x, 4) for x in (5, 6, 7, 11)]
    stops = [(x, 5) for x in (5, 6, 7)]
    hangar = [(11, 5)]

    def tiles(cells, fill):
        for x, y in cells:
            d.rectangle([ox + x * k, oy + y * k, ox + (x + 1) * k, oy + (y + 1) * k], fill=fill, outline=(255, 255, 255))

    d.rectangle([ox, oy, ox + 19 * k, oy + 6 * k], fill=GROUND)
    tiles(runway, (110, 110, 114))
    tiles(taxi, (156, 154, 150))
    tiles(stops, (60, 96, 140))
    tiles(hangar, (142, 76, 62))
    text(d, (ox, oy - 12), "滑走路（東西に 19 升）", 18, INK, "ls")
    text(d, (ox + 8.5 * k, oy + 2 * k), "平行な誘導路（滑走路の 3 升南）", 17, INK, "mm")
    text(d, (ox + 6.5 * k, oy + 6 * k + 12), "駅 3 つ（1 つの駅になる）", 17, INK, "ma")
    text(d, (ox + 11.5 * k, oy + 6 * k + 40), "格納庫", 17, INK, "ma")
    text(d, (ox, oy + 6 * k + 66), "上から見た図。上が北。駅と格納庫は、誘導路から南へ出た行き止まり", 15, CELL)
    img.save(os.path.join(OUT, "air-layout.png"), optimize=True)


def river_widths():
    """pak256 の川 3 段の、東西の直線の絵と水面の幅。"""
    tiers = (("pak256_river_30", "大きな川", 0.68), ("pak256_river_20", "川", 0.54), ("pak256_river_10", "小川", 0.40))
    img = Image.new("RGB", (256 * 3, 220), BG)
    d = ImageDraw.Draw(img)
    for i, (name, title, width) in enumerate(tiers):
        ox, top = ground_frame(img, d, i, 3, "%s: %.2f（約 %dm）" % (title, width, round(width * TILE_M)))
        # ribi の番号 10（東西）は、8 列のシートの 1 行 2 列
        art = Image.open(os.path.join(ROOT, "objects", "river", name + ".png")).convert("RGBA").crop((2 * 256, 256, 3 * 256, 512))
        img.paste(art, (ox, top), art)
    img.save(os.path.join(OUT, "river-widths.png"), optimize=True)


def building_position():
    """256 のセルの中の、タイルの (u, v) と画面の座標の対応。9m × 7m、高さ 6m の箱を例にする。"""
    img = Image.new("RGB", (900, 560), BG)
    d = ImageDraw.Draw(img)
    k = 1.8
    ox, oy = 210, 20  # 256 のセルの左上

    def p(u, v, h=0.0):
        return (ox + (128 + (u - v) * 128) * k, oy + (128 + (u + v) * 64 - h * HEIGHT_PX_PER_M) * k)

    d.rectangle([ox, oy, ox + 256 * k, oy + 256 * k], outline=CELL, width=2)
    d.polygon([p(0, 0), p(1, 0), p(1, 1), p(0, 1)], fill=GROUND, outline=INK)
    u0, v0, h = 0.3, 0.35, 6.0
    u1, v1 = u0 + 9 / TILE_M, v0 + 7 / TILE_M
    d.polygon([p(u0, v1), p(u1, v1), p(u1, v1, h), p(u0, v1, h)], fill=(225, 215, 200), outline=INK)
    d.polygon([p(u1, v0), p(u1, v1), p(u1, v1, h), p(u1, v0, h)], fill=(185, 175, 162), outline=INK)
    d.polygon([p(u0, v0, h), p(u1, v0, h), p(u1, v1, h), p(u0, v1, h)], fill=(160, 90, 70), outline=INK)
    for (u, v), label, anchor, dx, dy in (
        ((0, 0), "(0, 0) = 画面 (128, 128)", "md", 0, -8),
        ((1, 0), "(1, 0) = (256, 192)", "lm", 10, 0),
        ((0, 1), "(0, 1) = (0, 192)", "rm", -10, 0),
        ((1, 1), "(1, 1) = (128, 256)", "ma", 0, 10),
    ):
        x, y = p(u, v)
        text(d, (x + dx, y + dy), label, 16, INK, anchor)
    for (u, v), label in (((0.55, 0.0), "u（右下の向き）"), ((0.0, 0.55), "v（左下の向き）")):
        x, y = p(u, v)
        text(d, (x + (14 if v == 0 else -14), y - 14), label, 16, DIM, "ls" if v == 0 else "rs")
    text(d, (20, 500), "画面の x = 128 + (u − v) × 128", 18)
    text(d, (20, 528), "画面の y = 128 + (u + v) × 64 − 高さ（m）× 5.94", 18)
    text(d, (560, 500), "箱の例: 9m × 7m、高さ 6m", 16, CELL)
    img.save(os.path.join(OUT, "building-position.png"), optimize=True)


def industry_sheet():
    """2×2 の産業のタイルの位置 (x, y) と、PNG の列と行。"""
    img = Image.new("RGB", (1060, 430), BG)
    d = ImageDraw.Draw(img)
    colours = {(0, 0): (214, 196, 150), (1, 0): (170, 200, 220), (0, 1): (200, 170, 200), (1, 1): (190, 215, 160)}
    cx, top = 330, 70

    def p(x, y):
        return (cx + (x - y) * 100, top + (x + y) * 50)

    text(d, (20, 16), "地図の上（画面で見た形）", 20)
    for (x, y), fill in colours.items():
        d.polygon([p(x, y), p(x + 1, y), p(x + 1, y + 1), p(x, y + 1)], fill=fill, outline=INK)
        text(d, p(x + 0.5, y + 0.5), "(x=%d, y=%d)" % (x, y), 16, INK, "mm")
    text(d, (p(2, 0)[0] + 4, p(2, 0)[1] - 2), "x: 右下の向き", 16, DIM, "la")
    text(d, (p(0, 2)[0] - 4, p(0, 2)[1] - 2), "y: 左下の向き", 16, DIM, "ra")
    text(d, (660, 16), "PNG（列 = x、行 = y）", 20)
    size, ox, oy = 150, 690, 70
    for (x, y), fill in colours.items():
        a = (ox + x * size, oy + y * size)
        d.rectangle([a, (a[0] + size, a[1] + size)], fill=fill, outline=INK)
        text(d, (a[0] + size / 2, a[1] + size / 2), "mine.%d.%d\nx=%d, y=%d" % (y, x, x, y), 16, INK, "mm")
    text(d, (660, 412), "画像の名前は <名前>.<行>.<列>", 16, CELL, "ls")
    img.save(os.path.join(OUT, "industry-sheet.png"), optimize=True)


def building_season():
    """pak256 の商店の PNG の 2 枚（夏・雪）と、backimage の末尾の季節の番号。"""
    path = os.path.join(ROOT, "objects", "city", "town_buildings", "shop.png")
    img = Image.new("RGB", (256 * 2, 220 + 40), BG)
    d = ImageDraw.Draw(img)
    for i, label in enumerate(("0 = 夏（左の絵）", "1 = 雪（右の絵）")):
        ox, top = ground_frame(img, d, i, 2, label)
        art = cell_art(path, 0, i)
        img.paste(art, (ox, top), art)
    text(d, (10, 234), "番号は backimage の最後の添字。1 は雪の気候と雪線の上", 16, CELL)
    img.save(os.path.join(OUT, "building-season.png"), optimize=True)


TREES = os.path.join(ROOT, "objects", "scenery", "trees")
GRASS_SPECIES = (("zelkova", "ケヤキ", 18), ("cedar", "スギ", 24), ("birch", "シラカバ", 14), ("pine", "カサマツ", 16),
                 ("palm", "ヤシ", 14), ("kapok", "パンヤ", 22), ("acacia", "アカシア", 8), ("spruce", "トウヒ", 12))


def tree_frame(img, d, ox, oy, art, label, height_m=None):
    """256 × 270 の枠に、地面の菱形、セル（根元 (128, 192)）、根元の十字を描く。高さを渡すと寸法線も描く。"""
    d.rectangle([ox, oy, ox + 255, oy + 269], outline=CELL)
    bx, by = ox + 128, oy + 200
    d.polygon([(bx, by - 64), (bx + 127, by), (bx, by + 64), (bx - 128, by)], fill=GROUND)
    img.paste(art, (ox, by - 192), art)
    cross(d, (bx, by), MARK, 7)
    text(d, (ox + 8, oy + 6), label, 16)
    if height_m:
        top = by - height_m * HEIGHT_PX_PER_M
        dim_line(d, (ox + 28, by), (ox + 28, top))
        text(d, (ox + 36, top), "%gm" % height_m, 14, DIM, "lm")


def tree_species():
    """pak256 の 8 種の成木（夏）。高さの寸法線は根元から。"""
    img = Image.new("RGB", (256 * 4, 270 * 2 + 30), BG)
    d = ImageDraw.Draw(img)
    for i, (name, title, height) in enumerate(GRASS_SPECIES):
        art = cell_art(os.path.join(TREES, name + ".png"), 0, 4)
        tree_frame(img, d, (i % 4) * 256, (i // 4) * 270, art, title, height)
    text(d, (10, 546), "緑の菱形が 1 タイル（26.4m 四方）。赤い十字がセルの根元の点 (128, 192)", 16, CELL)
    img.save(os.path.join(OUT, "tree-species.png"), optimize=True)


def tree_ages():
    """ケヤキの育ちの 5 段（age 0〜4）と、本体がその段を引く樹齢。"""
    img = Image.new("RGB", (256 * 5, 270 + 30), BG)
    d = ImageDraw.Draw(img)
    spans = ("0〜5年3か月", "5年4か月〜", "10年8か月〜", "16年〜", "48年〜58年8か月")
    for age in range(5):
        art = cell_art(os.path.join(TREES, "zelkova.png"), 0, age)
        tree_frame(img, d, age * 256, 0, art, "age %d: %s" % (age, spans[age]), 18 * (age + 1) / 5)
    text(d, (10, 276), "pak256 のケヤキ。高さは成木の 0.2・0.4・0.6・0.8・1.0 倍（手本の値）", 16, CELL)
    img.save(os.path.join(OUT, "tree-ages.png"), optimize=True)


def tree_seasons():
    """season の番号と、pak256 のケヤキ（seasons=5）・カサマツ（seasons=2）の絵。"""
    img = Image.new("RGB", (256 * 5, 270 * 2), BG)
    d = ImageDraw.Draw(img)
    labels = ("0 夏", "1 秋", "2 冬", "3 春", "4 雪")
    for i, label in enumerate(labels):
        tree_frame(img, d, i * 256, 0, cell_art(os.path.join(TREES, "zelkova.png"), i, 4), "seasons=5: " + label)
    for i, label in enumerate(("0 ふだん", "1 雪")):
        tree_frame(img, d, i * 256, 270, cell_art(os.path.join(TREES, "pine.png"), i, 4), "seasons=2: " + label)
    img.save(os.path.join(OUT, "tree-seasons.png"), optimize=True)


def ground_corners():
    """平らなタイルと、角を上げたタイルの、4 隅の画面の座標（256 のセル）。"""
    img = Image.new("RGB", (1360, 460), BG)
    d = ImageDraw.Draw(img)
    k = 1.2
    for ox, title, heights in ((190, "平らなタイル", (0, 0, 0, 0)), (870, "北西の角だけ 1 段上げた例", (0, 0, 0, 1))):
        oy = 40
        d.rectangle([ox, oy, ox + 256 * k, oy + 256 * k], fill=(255, 255, 255), outline=CELL, width=2)
        sw, se, ne, nw = heights
        pts = [(0, 192 - 32 * sw), (128, 256 - 32 * se), (256, 192 - 32 * ne), (128, 128 - 32 * nw)]
        d.polygon([(ox + x * k, oy + y * k) for x, y in pts], fill=GROUND, outline=INK)
        for (x, y), label, anchor, dx, dy in zip(
                pts,
                ("南西 (0, 192−32h)", "南東 (128, 256−32h)", "北東 (256, 192−32h)", "北西 (128, 128−32h)"),
                ("rm", "ma", "lm", "md"), (-6, 0, 6, 0), (0, 8, 0, -8)):
            text(d, (ox + x * k + dx, oy + y * k + dy), label, 15, INK, anchor)
        text(d, (ox, 12), title, 18)
    text(d, (190, 400), "h は、その角の高さの段（0〜2）。1 段は 32px", 17, DIM)
    img.save(os.path.join(OUT, "ground-corners.png"), optimize=True)


def ground_climates():
    """pak256 の ClimateTexture の 8 枚と番号。"""
    path = os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")
    names = ("0 水", "1 砂漠", "2 熱帯", "3 地中海", "4 温帯", "5 ツンドラ", "6 岩", "7 雪")
    sheet = Image.open(path).convert("RGBA")
    img = Image.new("RGB", (256 * 4, 286 * 2), BG)
    d = ImageDraw.Draw(img)
    for i, name in enumerate(names):
        ox, oy = (i % 4) * 256, (i // 4) * 286
        img.paste(sheet.crop((i * 256, 0, i * 256 + 256, 256)), (ox, oy + 28))
        d.rectangle([ox, oy, ox + 255, oy + 285], outline=CELL)
        text(d, (ox + 8, oy + 4), "Image[%s][0]（%s）" % tuple(name.split(" ")), 16)
    img.save(os.path.join(OUT, "ground-climates.png"), optimize=True)


# SlopeTrans の番号ごとの四隅の高さ（南西, 南東, 北東, 北西）。objects/ground/temperate/draw_ground.py と同じ
sys.path.insert(0, os.path.join(ROOT, "objects", "ground", "temperate"))
from draw_ground import SLOPE_TRANS_CORNERS  # noqa: E402


def ground_transitions():
    """SlopeTrans の 15 枚と、絵の四隅がどの角か。数は、その隅に重ねる絵が出る段。"""
    path = os.path.join(ROOT, "objects", "ground", "temperate", "texture-slope.png")
    sheet = Image.open(path).convert("RGB")
    w, h = 340, 300
    img = Image.new("RGB", (w * 4, h * 4), BG)
    d = ImageDraw.Draw(img)
    for i, (sw, se, ne, nw) in enumerate(SLOPE_TRANS_CORNERS):
        ox, oy = (i % 4) * w, (i // 4) * h
        x, y = ox + 42, oy + 26
        img.paste(sheet.crop(((i % 4) * 256, (i // 4) * 256, (i % 4) * 256 + 256, (i // 4) * 256 + 256)), (x, y))
        text(d, (ox + 8, oy + 4), "Image[%d][0]" % i, 15)
        for (px, py), name, v, anchor in (((x, y), "南西", sw, "rm"), ((x + 256, y), "北西", nw, "lm"),
                                          ((x, y + 256), "南東", se, "rm"), ((x + 256, y + 256), "北東", ne, "lm")):
            label = "全" if i == 14 else str(v)  # 14 は段でなく「四隅すべて」
            text(d, (px + (-4 if anchor == "rm" else 4), py + (10 if py == y else -10)), "%s\n%s" % (name, label), 13, DIM, anchor)
        d.rectangle([ox, oy, ox + w - 1, oy + h - 1], outline=CELL)
    ox, oy = 3 * w, 3 * h
    text(d, (ox + 16, oy + 40), "数は、その角に重ねる絵が\n出る段（0 は出ない）。\n黒い所には出ない。\n緑（緑の値だけ）と水色\n（緑と青の値）の所に出る。\n14（全）は四隅すべてに重ねる", 17, INK)
    img.save(os.path.join(OUT, "ground-transitions.png"), optimize=True)


def gui_icon_scale():
    """128px と 192px の見えている絵が、どちらも 48px になる。256px いっぱいの絵は 32px。"""
    menu = Image.open(os.path.join(ROOT, "objects", "gui", "menu_bar.png")).convert("RGBA").crop((0, 0, 128, 128))
    stop = Image.open(os.path.join(ROOT, "objects", "station", "rail_stops", "train_station.png")).convert("RGBA")
    stop = stop.crop((0, 512, 192, 704))
    px = stop.load()
    for y in range(stop.height):
        for x in range(stop.width):
            if px[x, y][:3] == (231, 255, 255):  # makeobj の透明の色
                px[x, y] = (0, 0, 0, 0)
    full = Image.new("RGBA", (256, 256), (84, 104, 134, 255))
    img = Image.new("RGB", (960, 420), BG)
    d = ImageDraw.Draw(img)
    for ox, art, label, factor, size in ((20, menu, "128px の絵", "3/8 倍", 48), (330, stop, "192px の絵", "1/4 倍", 48),
                                         (640, full, "256px いっぱいの絵", "1/8 倍", 32)):
        text(d, (ox, 12), label, 18)
        d.rectangle([ox, 44, ox + 256, 300], fill=(255, 255, 255), outline=CELL, width=2)
        img.paste(art, (ox, 44), art)
        text(d, (ox, 314), "↓ " + factor, 18, DIM)
        small = art.resize((size, size), Image.LANCZOS)
        d.rectangle([ox, 348, ox + 47, 395], fill=(200, 200, 200))
        img.paste(small, (ox, 348), small)
        text(d, (ox + 60, 360), "画面で %dpx（枠は 48px）" % size, 16)
    text(d, (20, 400), "白い枠は 256px のセル。見えている範囲は、セルの左上の角から置く", 14, DIM)
    img.save(os.path.join(OUT, "gui-icon-scale.png"), optimize=True)


def gui_cursor_position():
    """道具のカーソルは 16px 下に描かれる。絵を 16px 上に描くと、タイルに重なる。Builder と Marked は地面と同じ位置の基準。"""
    img = Image.new("RGB", (900, 400), BG)
    d = ImageDraw.Draw(img)
    for ox, title, dy, note in ((30, "道具のカーソル・物の cursor=", -16, "絵は 16px 上に描く → 画面でタイルに重なる"),
                                (480, "Builder", 0, "絵は地面の菱形と同じ位置に描く")):
        text(d, (ox, 10), title, 18)
        oy = 48
        d.rectangle([ox, oy, ox + 256, oy + 256], fill=(255, 255, 255), outline=CELL, width=2)
        tile = [(ox + x, oy + y) for x, y in ((128, 128), (256, 192), (128, 256), (0, 192))]
        d.polygon(tile, fill=GROUND, outline=INK)
        art = [(x, y + dy) for x, y in tile]
        d.line(art + [art[0]], fill=MARK, width=4)
        if dy:
            dim_line(d, (ox + 272, oy + 128 + dy), (ox + 272, oy + 128))
            text(d, (ox + 282, oy + 118), "16px", 16, DIM, "lm")
        text(d, (ox, 318), note, 16)
    text(d, (30, 356), "緑は地面の菱形（256 のセルの行 128〜256）、赤は PNG に描く線の位置", 15, DIM)
    img.save(os.path.join(OUT, "gui-cursor-position.png"), optimize=True)


SMOKE_DIR = os.path.join(ROOT, "objects", "smoke")


def smoke_position():
    """車両の煙は基準点の 32px 上。産業の煙は、タイルのセルの左上から smokeoffset × 4px ずらして置く。"""
    img = Image.new("RGB", (940, 520), BG)
    d = ImageDraw.Draw(img)

    def tile(ox, oy):
        d.polygon([(ox + x, oy + y) for x, y in ((128, 128), (256, 192), (128, 256), (0, 192))], fill=GROUND, outline=INK)

    def grain(x, y, r=20):
        d.ellipse([x - r, y - r, x + r, y + r], outline=MARK, width=3)

    # 車両
    ox, oy = 40, 160
    text(d, (ox, 12), "車両の煙", 18)
    d.rectangle([ox, oy, ox + 256, oy + 256], fill=(255, 255, 255), outline=CELL, width=2)
    tile(ox, oy)
    cross(d, (ox + 128, oy + 192), INK, 8)
    grain(ox + 128, oy + 160)
    dim_line(d, (ox + 168, oy + 160), (ox + 168, oy + 192))
    text(d, (ox + 178, oy + 176), "32px", 16, DIM, "lm")
    text(d, (ox + 12, oy + 262), "＋ は基準点。赤い丸は、粒を (128, 192) に", 15)
    text(d, (ox + 12, oy + 284), "描いたときに煙が出る所", 15)
    # 産業
    ox, oy = 600, 160
    text(d, (ox - 110, 12), "産業の煙（smokeoffset=2,-26 の例）", 18)
    dx, dy = 2 * 4, -26 * 4
    d.rectangle([ox, oy, ox + 256, oy + 256], outline=CELL, width=2)
    tile(ox, oy)
    sx, sy = ox + dx, oy + dy
    for a in range(0, 256, 12):  # ずらした煙のセル（破線）
        for p, q in (((sx + a, sy), (sx + a + 6, sy)), ((sx + a, sy + 256), (sx + a + 6, sy + 256)),
                     ((sx, sy + a), (sx, sy + a + 6)), ((sx + 256, sy + a), (sx + 256, sy + a + 6))):
            d.line([p, q], fill=DIM, width=2)
    grain(sx + 128, sy + 128)
    d.line([(ox, oy), (sx, sy)], fill=MARK, width=3)
    cross(d, (ox, oy), INK, 8)
    cross(d, (sx, sy), MARK, 8)
    text(d, (ox - 12, oy), "タイルの\nセルの左上", 14, INK, "rm")
    text(d, (sx - 12, sy + 16), "煙のセルの左上\n(+8px, -104px)", 14, DIM, "rm")
    text(d, (ox - 110, oy + 262), "実線の枠がタイル、破線の枠が煙の絵。", 15)
    text(d, (ox - 110, oy + 284), "赤い丸は煙の粒（煙の絵の (128, 128)）", 15)
    img.save(os.path.join(OUT, "smoke-position.png"), optimize=True)


def smoke_frames():
    """pak256 の煙の 4 つの絵。地面の色の上に、コマの順に並べる。"""
    rows = (("chimney.png", "pak256_smoke_chimney", 10), ("diesel.png", "pak256_smoke_diesel", 8),
            ("steam.png", "pak256_smoke_steam", 8), ("ship.png", "pak256_smoke_ship", 8))
    img = Image.new("RGB", (128 * 10 + 20, 4 * 160), BG)
    d = ImageDraw.Draw(img)
    for r, (name, label, n) in enumerate(rows):
        sheet = Image.open(os.path.join(SMOKE_DIR, name)).convert("RGBA")
        oy = r * 160
        text(d, (10, oy + 6), label, 16)
        for i in range(n):
            frame = sheet.crop((i * 256, 0, i * 256 + 256, 256))
            cy = (128, 192, 176, 180)[r]  # 粒の中心の行
            part = frame.crop((64, cy - 64, 192, cy + 64))
            ground = Image.new("RGBA", (128, 128), GROUND + (255,))
            ground.alpha_composite(part)
            img.paste(ground, (10 + i * 128, oy + 28))
            d.rectangle([10 + i * 128, oy + 28, 10 + i * 128 + 127, oy + 155], outline=CELL)
            text(d, (14 + i * 128, oy + 32), "image[%d]" % i, 13)
    img.save(os.path.join(OUT, "smoke-frames.png"), optimize=True)


# 画面の辺の中点。菱形の半分の幅を 1 とした向き（n=右上、e=右下、s=左下、w=左上）
EDGE = {"n": (0.5, -0.25), "e": (0.5, 0.25), "s": (-0.5, 0.25), "w": (-0.5, -0.25)}
CORNERS = {"n": ((0, -0.5), (1, 0)), "e": ((1, 0), (0, 0.5)), "s": ((0, 0.5), (-1, 0)), "w": ((-1, 0), (0, -0.5))}


def sheet_frame(cols, rows, title):
    """シートと同じ並びの枠。列と行の番号を外側に書き、(img, d, セルの左上を返す関数) を返す。"""
    size, left, top = 132, 46, 66
    img = Image.new("RGB", (left + size * cols + 8, top + size * rows + 8), BG)
    d = ImageDraw.Draw(img)
    text(d, (8, 8), title, 17)
    for c in range(cols):
        text(d, (left + size * c + size // 2, top - 8), "列 %d" % c, anchor="md")
    for r in range(rows):
        text(d, (left - 6, top + size * r + size // 2), "行 %d" % r, anchor="rm")

    def at(r, c):
        x, y = left + size * c, top + size * r
        d.rectangle([x, y, x + size, y + size], fill=(255, 255, 255), outline=CELL, width=1)
        return x, y

    return img, d, at


def sheet_tile(d, x, y, label, links="", high=None, arrow=None):
    """1 セル。links は線がつながる辺、high は高い側、arrow は橋が伸びる向き。"""
    cx, cy, a = x + 66, y + 70, 54

    def p(v):
        return (cx + v[0] * a, cy + v[1] * a)

    d.polygon([p((0, -0.5)), p((1, 0)), p((0, 0.5)), p((-1, 0))], fill=GROUND, outline=INK)
    if high:
        d.line([p(v) for v in CORNERS[high]], fill=MARK, width=6)
    for k in links:
        d.line([p((0, 0)), p(EDGE[k])], fill=INK, width=7)
    if arrow:
        dx, dy = EDGE[arrow]
        tip = p((dx, dy))
        d.line([p((0, 0)), tip], fill=DIM, width=5)
        ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
        for side in (-1, 1):
            d.line([tip, (tip[0] - ux * 13 - side * uy * 8, tip[1] - uy * 13 + side * ux * 8)], fill=DIM, width=4)
    text(d, (x + 66, y + 8), label, 15, anchor="ma")


def sheet_note(d, x, y, lines):
    for i, line in enumerate(lines):
        text(d, (x + 66, y + 48 + i * 22), line, 15, anchor="ma")


def way_sheet():
    """線路・道路の dat の例の PNG の並び（8 列 × 4 行）。"""
    img, d, at = sheet_frame(8, 4, "黒い線は道がつながる辺、赤い辺は坂の高い側")
    sheet_note(d, *at(0, 0), ["道具の絵", "（左上の", "48×48）"])
    x, y = at(0, 1)
    sheet_tile(d, x, y, "カーソル", "ns")
    sheet_note(d, x, y + 58, ["16px 上"])
    for c in range(2, 8):
        sheet_note(d, *at(0, c), ["空き"])
    keys = "- n e ne s ns se nse w nw ew new sw nsw sew nsew".split()
    for i, k in enumerate(keys):
        x, y = at(1 + i // 8, i % 8)
        sheet_tile(d, x, y, "image[%s]" % k, "" if k == "-" else k)
        if k == "-":
            d.line([(x + 54, y + 76), (x + 78, y + 64)], fill=INK, width=7)
            sheet_note(d, x, y + 58, ["短い線路"])
    for two in (0, 1):
        for i, (n, high) in enumerate(((3, "s"), (6, "e"), (9, "w"), (12, "n"))):
            x, y = at(3, two * 4 + i)
            links = "ns" if high in "ns" else "ew"
            sheet_tile(d, x, y, "imageup%s[%d]" % ("2" if two else "", n), links, high=high)
            sheet_note(d, x, y + 58, ["2 段" if two else "1 段"])
    img.save(os.path.join(OUT, "way-sheet.png"), optimize=True)


def bridge_sheet():
    """橋の dat の例の PNG の並び（8 列 × 3 行）。"""
    img, d, at = sheet_frame(8, 3, "黒い線は橋の床、青い矢印は橋が伸びる向き、赤い辺は上る側")
    sheet_note(d, *at(0, 0), ["道具の絵", "（左上の", "48×48）"])
    x, y = at(0, 1)
    sheet_tile(d, x, y, "カーソル", "ns")
    sheet_note(d, x, y + 58, ["16px 上"])
    sheet_tile(d, *at(0, 2), "backimage[ns]", "ns")
    sheet_tile(d, *at(0, 3), "backimage[ew]", "ew")
    for c, k in ((4, "s"), (5, "w")):
        x, y = at(0, c)
        sheet_tile(d, x, y, "backpillar[%s]" % k)
        d.rectangle([x + 58, y + 36, x + 74, y + 70], fill=(120, 110, 100), outline=INK)
    sheet_note(d, *at(0, 6), ["空のセル", "（front… が", "指す）"])
    sheet_note(d, *at(0, 7), ["空き"])
    for r, two in ((1, ""), (2, "2")):
        for i, k in enumerate("nsew"):
            sheet_tile(d, *at(r, i), "backstart%s[%s]" % (two, k), "ns" if k in "ns" else "ew", arrow=k)
            sheet_tile(d, *at(r, 4 + i), "backramp%s[%s]" % (two, k), "ns" if k in "ns" else "ew", high=k)
    img.save(os.path.join(OUT, "bridge-sheet.png"), optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    smoke_position()
    smoke_frames()
    gui_icon_scale()
    gui_cursor_position()
    tree_species()
    tree_ages()
    tree_seasons()
    ground_corners()
    ground_climates()
    ground_transitions()
    building_position()
    industry_sheet()
    building_season()
    ship_directions()
    air_directions()
    port_layouts()
    air_widths()
    air_layout()
    river_widths()
    station_position()
    station_layouts()
    signal_sheet()
    road_signs()
    road_lane()
    pedestrian_foot()
    road_directions()
    tile_and_cell()
    scale()
    vehicle_position()
    vehicle_directions()
    way_sheet()
    bridge_sheet()
    print("OK:", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
