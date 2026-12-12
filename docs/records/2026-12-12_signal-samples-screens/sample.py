"""#500 信号の見本の絵（選んでもらうための合成。pak には入れない）。MIT License。

pak256 の今の道具（draw_buildings.py の Canvas と投影）で描き、道床と車両の絵は pak256 の物を重ねる。
使い方: python -X utf8 sample.py <pak256 の worktree> <出力先>
"""
import importlib.util
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

REPO, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, *rel.split("/")))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


db = load("draw_buildings", "objects/city/town_buildings/draw_buildings.py")
P, T = db.P, db.m2t

POST = (96, 100, 108)
FOOT = (150, 148, 142)
CASE = (34, 36, 42)
EDGE = (70, 74, 84)
WHITE = (236, 236, 232)
LIT = {"R": (240, 40, 34), "Y": (250, 196, 20), "G": (34, 214, 108)}
OFF = {"R": (86, 34, 34), "Y": (88, 72, 26), "G": (26, 72, 48)}
ARM_RED = (214, 46, 36)
ARM_YEL = (236, 180, 30)

# 向き: (記号, 軸, 進む向きが +, 手前の側)。draw_signal.py と同じ
DIRS = [("n", "NS", False, True), ("s", "NS", True, False), ("w", "EW", False, False), ("e", "EW", True, True)]
DIR_LABEL = {"n": "北へ（右上へ）進む列車向け", "s": "南へ（左下へ）進む列車向け",
             "w": "西へ（左上へ）進む列車向け", "e": "東へ（右下へ）進む列車向け"}
# 信号の面がこちらを向くのは n（左下の面）と w（右下の面）。s と e は背中が見える
FRONT = {"n": True, "w": True, "s": False, "e": False}


def pos(d, side=0.18):
    _, axis, plus, near = DIRS["nswe".index(d)]
    c = 0.5 + side if near else 0.5 - side - 0.02
    a = 0.86 if plus else 0.14
    return (c, a) if axis == "NS" else (a, c)


def axis_of(d):
    return "NS" if d in "ns" else "EW"


class Face:
    """列車の進む軸に直交する面。x は面に沿う横（m、画面の右が +）、z は高さ（m）。
    NS の軸なら左下を向く面（v 一定）、EW の軸なら右下を向く面（u 一定）。"""

    def __init__(self, u, v, axis, depth):
        self.u, self.v, self.axis, self.depth = u, v, axis, depth

    def pt(self, x, z, out=0.0):
        d = T(self.depth / 2 + out)
        if self.axis == "NS":
            return P(self.u + T(x), self.v + d, z)
        return P(self.u + d, self.v - T(x), z)

    def poly(self, cv, pts, rgb, out=0.0):
        k = 1.0 if self.axis == "NS" else 0.85
        cv.poly([self.pt(x, z, out) for x, z in pts], db.shade(rgb, k))

    def disc(self, cv, x, z, r, rgb, out=0.0, a0=0, a1=360):
        pts = [self.pt(x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)), out)
               for a in range(a0, a1 + 1, 15)]
        cv.poly(pts, rgb)

    def lamp(self, cv, x, z, r, rgb, hood=True):
        self.disc(cv, x, z, r, rgb)
        if hood:  # 灯りの上のひさし
            pts = []
            for a in range(45, 136, 15):
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                pts.append(self.pt(x + (r + 0.12) * c, z + (r + 0.12) * s, 0.0))
            for a in range(135, 44, -15):
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                pts.append(self.pt(x + (r + 0.12) * c, z + (r + 0.12) * s, 0.2))
            cv.poly(pts, EDGE)


def box(cv, u, v, w, depth, axis, z0, z1, wall, roof):
    """横 w（軸に直交）、奥行き depth（軸の向き）の箱。"""
    if axis == "NS":
        du, dv = T(w) / 2, T(depth) / 2
    else:
        du, dv = T(depth) / 2, T(w) / 2
    db.flat_box(cv, u - du, u + du, v - dv, v + dv, z0, z1, wall, roof)


def post(cv, u, v, top):
    box(cv, u, v, 1.6, 1.6, "NS", 0, 0.4, FOOT, FOOT)
    box(cv, u, v, 0.55, 0.55, "NS", 0.4, top, POST, POST)


def colors_of(lamps, state):
    """lamps は上から下の色の並び（例 'GYR'）。state の色だけを点ける。"""
    return [LIT[c] if c == state else OFF[c] for c in lamps]


def head_color_light(cv, d, lamps, state, shape, r, back):
    """色灯式の頭。shape='box'（角型の縦長の筐体）か 'disc'（白縁の丸い背板）。
    back='black' は背中を真っ黒に（実物どおり）、'peek' は背中に今の色の小窓を出す。"""
    u, v = pos(d)
    ax = axis_of(d)
    n = len(lamps)
    step = 2 * r + 0.28
    w = 2 * r + 0.55
    h = step * n + 0.3
    z0 = 2.6
    post(cv, u, v, z0 + 0.2)
    depth = 0.55
    face = Face(u, v, ax, depth)
    if shape == "box":
        box(cv, u, v, w, depth, ax, z0, z0 + h, CASE, EDGE)
    else:
        # 背板（角を丸めた縦長の円盤）。面のある側にも背中の側にも同じ形を出す
        R = r + 0.75

        def capsule(rad):
            top, bot = z0 + h - r - 0.3, z0 + r + 0.3
            pts = [(rad * math.cos(math.radians(a)), top + rad * math.sin(math.radians(a))) for a in range(0, 181, 15)]
            pts += [(rad * math.cos(math.radians(a)), bot + rad * math.sin(math.radians(a))) for a in range(180, 361, 15)]
            return pts

        box(cv, u, v, 0.55, depth, ax, z0, z0 + h, CASE, EDGE)
        face.poly(cv, capsule(R), WHITE if FRONT[d] else EDGE)
        face.poly(cv, capsule(R - 0.28), CASE)
    cols = colors_of(lamps, state)
    for i, col in enumerate(cols):
        z = z0 + h - 0.15 - step / 2 - step * i
        if FRONT[d]:
            face.lamp(cv, 0, z, r, col, hood=shape == "box")
    if not FRONT[d] and back == "peek":
        i = lamps.index(state)
        z = z0 + h - 0.15 - step / 2 - step * i
        face.disc(cv, 0, z, r * 0.75, LIT[state])
    return z0, z0 + h, face


def head_semaphore(cv, d, arms, state):
    """腕木式。arms は上から ('R',) か ('R','Y') など。腕が水平で止まれ（注意）、45 度上で進め。"""
    u, v = pos(d)
    ax = axis_of(d)
    top = 5.6
    post(cv, u, v, top)
    face = Face(u, v, ax, 0.55)
    for i, kind in enumerate(arms):
        z = top - 0.7 - i * 1.9
        if len(arms) == 1:
            up = state == "G"
        elif kind == "R":
            up = state in "GY"
        else:
            up = state == "G"
        a = math.radians(45 if up else 0)
        # 腕は柱から線路の側へ出る。こちらから見て線路は、手前の側の信号なら左（NS）か右（EW）
        toward = -1 if DIRS["nswe".index(d)][3] else 1
        if ax == "EW":
            toward = -toward
        length, width = 3.4, 0.9
        ex, ez = toward * math.cos(a), math.sin(a)
        nx, nz = -ez * toward, ex * toward

        def q(s, t):
            return (s * ex + t * nx, z + s * ez + t * nz)

        base = ARM_RED if kind == "R" else ARM_YEL
        stripe = WHITE if kind == "R" else CASE
        body = base if FRONT[d] else WHITE
        band = stripe if FRONT[d] else CASE
        pts = [q(0, -width / 2), q(length, -width / 2), q(length, width / 2), q(0, width / 2)]
        if kind == "Y":  # 予告の腕は先が魚の尾の形
            pts = [q(0, -width / 2), q(length, -width / 2), q(length - 0.7, 0), q(length, width / 2), q(0, width / 2)]
        face.poly(cv, pts, body)
        face.poly(cv, [q(length - 1.35, -width / 2), q(length - 0.8, -width / 2),
                       q(length - 0.8, width / 2), q(length - 1.35, width / 2)], band)
        lamp = LIT["G"] if up else LIT["R" if kind == "R" else "Y"]
        face.disc(cv, 0, z, 0.55, CASE)
        face.disc(cv, 0, z, 0.36, lamp)


# 種類ごとの目印（頭の下か横に付ける）
def mark(cv, d, kind, z0, face):
    u, v = pos(d)
    ax = axis_of(d)
    if kind == "priority":  # 白い下向きの三角の板
        face.poly(cv, [(-0.95, z0 - 0.15), (0.95, z0 - 0.15), (0, z0 - 1.65)], WHITE if FRONT[d] else EDGE, out=0.05)
        if FRONT[d]:
            face.poly(cv, [(-0.5, z0 - 0.4), (0.5, z0 - 0.4), (0, z0 - 1.15)], CASE, out=0.08)
    elif kind == "long":  # 白地に黒い帯の四角い板
        face.poly(cv, [(-0.85, z0 - 1.9), (0.85, z0 - 1.9), (0.85, z0 - 0.2), (-0.85, z0 - 0.2)],
                  WHITE if FRONT[d] else EDGE, out=0.05)
        if FRONT[d]:
            face.poly(cv, [(-0.85, z0 - 1.3), (0.85, z0 - 1.3), (0.85, z0 - 0.8), (-0.85, z0 - 0.8)], CASE, out=0.08)
    elif kind == "choose":  # 進路表示器（白い灯の点が「∧」に並ぶ箱）
        box(cv, u, v, 2.3, 0.55, ax, z0 - 1.9, z0 - 0.15, CASE, EDGE)
        if FRONT[d]:
            for x, z in ((0, -0.6), (-0.42, -1.0), (0.42, -1.0), (-0.8, -1.45), (0.8, -1.45)):
                face.disc(cv, x, z0 + z, 0.24, WHITE, out=0.02)


def end_of_choose(cv, d):
    """選択の終わりの標識（灯りなし）。"""
    u, v = pos(d)
    post(cv, u, v, 4.0)
    face = Face(u, v, axis_of(d), 0.55)
    face.poly(cv, [(-1.3, 3.6), (1.3, 3.6), (1.3, 6.2), (-1.3, 6.2)], CASE, out=0.02)
    face.poly(cv, [(-1.1, 3.8), (1.1, 3.8), (1.1, 6.0), (-1.1, 6.0)], WHITE if FRONT[d] else EDGE, out=0.04)
    if FRONT[d]:
        for s in (1, -1):
            face.poly(cv, [(-1.0 * s, 3.95), (-0.65 * s, 3.95), (1.0 * s, 5.85), (0.65 * s, 5.85)], CASE, out=0.06)


def cell(d, state, shape="box", kind="block", r=0.55, back="black", lamps=None):
    cv = db.Canvas()
    if kind == "end":
        end_of_choose(cv, d)
    elif shape == "semaphore":
        arms = ("R", "Y") if kind in ("pre", "priority") else ("R",)
        head_semaphore(cv, d, arms, state)
    else:
        if lamps is None:
            lamps = "GYR" if kind in ("pre", "priority") else "GR"
        z0, _, face = head_color_light(cv, d, lamps, state, shape, r, back)
        mark(cv, d, kind, z0, face)
    return cv.finish()


# ---- 並べて見せる ----
GRASS = (92, 130, 56)
BG = (248, 248, 246)
FONT = "C:/Windows/Fonts/meiryo.ttc"
F = ImageFont.truetype(FONT, 17)
FB = ImageFont.truetype(FONT, 22)
CROP_W, CROP_H, SCALE = 64, 80, 3


def cut(img, d):
    """信号の足元を基準に切り出して、最近傍で 3 倍にする。透明色は草の色にする。"""
    u, v = pos(d)
    x, y = P(u, v, 0)
    box_ = (int(x) - CROP_W // 2, int(y) - CROP_H + 10, int(x) + CROP_W // 2, int(y) + 10)
    part = img.crop(box_).convert("RGB")
    px = part.load()
    for j in range(part.height):
        for i in range(part.width):
            if px[i, j] == db.CLEAR or px[i, j] == (0, 0, 0):
                px[i, j] = GRASS
    return part.resize((CROP_W * SCALE, CROP_H * SCALE), Image.NEAREST)


def grid(title, notes, cols, rows, fn, name):
    """rows 行 × cols 列。fn(row, col) は (画像, 向き) を返す。各パネルに行と列の名前を焼き込む。"""
    pw, ph = CROP_W * SCALE, CROP_H * SCALE
    cap = 46
    head = 44 + 24 * len(notes)
    W = max(12 + len(cols) * (pw + 8), 1000)
    H = head + len(rows) * (ph + cap + 10) + 8
    out = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(out)
    dr.text((12, 8), title, font=FB, fill=(20, 20, 20))
    for i, t in enumerate(notes):
        dr.text((12, 42 + 24 * i), t, font=F, fill=(60, 60, 60))
    for j, row in enumerate(rows):
        for i, col in enumerate(cols):
            x, y = 12 + i * (pw + 8), head + j * (ph + cap + 10)
            dr.text((x, y), row[0], font=F, fill=(160, 40, 30))
            dr.text((x, y + 21), col[0], font=F, fill=(20, 20, 20))
            img, d = fn(row[1], col[1])
            out.paste(cut(img, d), (x, y + cap))
    out.save(os.path.join(OUT, name))


DCOLS = [("n（面が見える）", "n"), ("w（面が見える）", "w"), ("s（背中）", "s"), ("e（背中）", "e")]
ST = {"R": "赤（止まれ）", "Y": "黄", "G": "緑（進め）"}

# 1. 形の 3 案 × 向き × 状態（3 つの状態を持つ種類で）
for key, shape, title in (("A", "box", "案A 縦型の色灯（角型の黒い筐体とひさし。灯の並びは英国の地上信号: 上から緑・黄・赤）"),
                          ("B", "disc", "案B 白縁の丸い背板の色灯（丸い背板と白縁で輪郭が目立つ）"),
                          ("C", "semaphore", "案C 腕木式（上へ上がる腕。腕の角度で背中からも分かる）")):
    rows = [(ST[s], s) for s in "RYG"]
    grid(title, ["3 つの状態を持つ種類（先行・優先）の場合。3 倍に拡大。閉塞・選択などは黄を使わない（赤と緑の 2 つ）",
                 "面がこちらを向くのは n と w だけ。s と e は列車の側を向くので、背中が見える"],
         DCOLS, rows, lambda s, d, shape=shape: (cell(d, s, shape=shape, kind="pre"), d), f"1{key}_shape.png")

# 2. 背中の扱い（案A・B）
grid("背中の扱い: 黒いまま（実物どおり）か、色の小窓を出す（読めるようにする）か",
     ["s と e の信号（背中が見える向き）。黒いままだと、この 2 向きは赤か緑かが画面で分からない"],
     [("s 赤", ("s", "R")), ("s 緑", ("s", "G")), ("e 赤", ("e", "R")), ("e 緑", ("e", "G"))],
     [("案A・黒いまま", ("box", "black")), ("案A・小窓あり", ("box", "peek")),
      ("案B・黒いまま", ("disc", "black")), ("案B・小窓あり", ("disc", "peek"))],
     lambda row, col: (cell(col[0], col[1], shape=row[0], back=row[1]), col[0]), "2_back.png")

# 3. 灯りの大きさ
grid("灯りの大きさ（案A、3 灯、n の向き）", ["灯りの直径。実物（0.2〜0.3m ほど。未確認の目安）は 2px ほどで見えないので大きくする"],
     [("赤", "R"), ("黄", "Y"), ("緑", "G")],
     [("小 灯0.8m 高さ6.1m", 0.40), ("中 灯1.1m 高さ7.0m", 0.55), ("大 灯1.4m 高さ7.9m", 0.70)],
     lambda r, s: (cell("n", s, kind="pre", r=r), "n"), "3_size.png")

# 4. 種類の見分け方（案A）
KINDS = [("閉塞（今の物）", "block"), ("先行", "pre"), ("優先", "priority"),
         ("長閉塞", "long"), ("選択（振り分け）", "choose"), ("選択の終わり", "end")]


def kind_cell(state_key, kind):
    d = "n"
    if kind == "end":
        return cell(d, "R", kind="end"), d
    s = state_key
    if kind not in ("pre", "priority") and s == "Y":
        return Image.new("RGB", (256, 256), db.CLEAR), d
    return cell(d, s, kind=kind), d


grid("種類ごとの目印の案（案A の形、n の向き）",
     ["先行と優先は 3 灯、ほかは 2 灯。下の板や箱で見分ける（黄が無い種類の「黄」の欄は空き）"],
     KINDS, [("赤", "R"), ("黄", "Y"), ("緑", "G")], kind_cell, "4_kinds.png")


# 5. 線路と車両に重ねた等倍と 2 倍
def scene(shape, r):
    W, H = 768, 420
    out = Image.new("RGB", (W, H), GRASS)
    rail = Image.open(os.path.join(REPO, "infra/rail/pak256_rail/pak256_rail.png")).convert("RGB")
    raw = Image.open(os.path.join(REPO, "objects/vehicle/rail/diesel_loco/diesel_loco.png")).convert("RGBA")
    loco = Image.new("RGB", raw.size, db.CLEAR)
    loco.paste(raw, (0, 0), raw)

    def paste(src, box_, xy):
        part = src.crop(box_)
        mask = Image.new("L", part.size, 255)
        px, m = part.load(), mask.load()
        for j in range(part.height):
            for i in range(part.width):
                if px[i, j] == db.CLEAR:
                    m[i, j] = 0
        out.paste(part, xy, mask)

    def origin(k):  # 東西に並ぶ k 枚目のタイルのセルの左上
        return (64 + 128 * k, -20 + 64 * k)

    for k in range(-1, 4):
        ox, oy = origin(k)
        paste(rail, (3 * 512 + 128, 64, 3 * 512 + 384, 320), (ox, oy))
    far = cell("w", "R", shape=shape, r=r, kind="pre")
    near = cell("e", "G", shape=shape, r=r, kind="pre")
    paste(far, (0, 0, 256, 256), origin(2))
    ox, oy = origin(0)
    paste(loco, (5 * 512 + 128, 128, 5 * 512 + 384, 384), (ox + 64, oy + 32))
    paste(near, (0, 0, 256, 256), origin(1))
    return out


def now_scene():
    """今の信号を同じ場面に置く。"""
    ds = load("draw_signal", "objects/signal/rail_signal/draw_signal.py")
    global cell
    keep = cell
    cell = lambda d, state, **kw: ds.cell(ds.straight_pos("nswe".index(d), 0.18), 1 if state == "G" else 0)
    out = scene("box", 0.55)
    cell = keep
    return out


panels = [("今の信号", now_scene()), ("案A 中の灯り", scene("box", 0.55)),
          ("案B 中の灯り", scene("disc", 0.55)), ("案C 腕木式", scene("semaphore", 0.55))]
S = Image.new("RGB", (768 * 2 + 24, 2 * (420 + 34) + 44), BG)
dr = ImageDraw.Draw(S)
dr.text((12, 8), "線路と機関車に重ねた見え方（ゲームの等倍。左の手前の側が e の緑（背中が見える向き）、右の奥の側が w の赤（面が見える向き）。合成で、ゲームの画面ではない）",
        font=F, fill=(20, 20, 20))
for i, (name, img) in enumerate(panels):
    x, y = 8 + (i % 2) * 776, 40 + (i // 2) * 454
    dr.text((x, y), name, font=FB, fill=(160, 40, 30))
    S.paste(img, (x, y + 32))
S.save(os.path.join(OUT, "5_scene.png"))
print("done")
