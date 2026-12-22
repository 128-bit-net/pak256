"""#911 の比べの絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

使い方: python -X utf8 docs/records/2026-12-22_ground-river-redraw/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部を並べて描く）
- 「今」は、描き直す前の main（BEFORE の版）の絵を git から取り出して使う。「新」は、作業中の objects/ の絵。
- 坂: 模様を LightTexture の形に切り、各色 5 ビットで「光 × 模様 // 16」（31 で頭打ち。tools/test_ground.py の white_share と同じ）。
- 海岸と気候の境: ShoreTrans・SlopeTrans と同じ式（draw_ground.py の _field）で重ねる。本体の絵の回し方は、まねない。
"""
import functools
import io
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OBJ = os.path.join(ROOT, "objects")
sys.path.insert(0, os.path.join(OBJ, "ground", "temperate"))
sys.path.insert(0, os.path.join(OBJ, "river"))
import draw_ground as gr  # noqa: E402
import draw_river as dr  # noqa: E402
import ground_art as art  # noqa: E402

BEFORE = "886f075"
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
LOOKS = (("now", "今の絵"), ("new", "新しい絵"))
CLIMATE = {"desert": (1, "砂漠"), "tropic": (2, "熱帯"), "mediterran": (3, "地中海"), "temperate": (4, "温帯"),
           "tundra": (5, "ツンドラ"), "rocky": (6, "岩"), "arctic": (7, "雪")}
TRIALS = (0.46, 0.36, 0.27)      # 草の濃淡の試し（案 A は 0.62）
N, E, S, W = dr.N, dr.E, dr.S, dr.W


# ---------------------------------------------------------------- 絵を読む

def five(rgb):
    return np.asarray(rgb).astype(np.int32) >> 3


def eight(c5):
    return (c5 << 3 | c5 >> 2).astype(np.uint8)


def load(path, look="new"):
    """絵を RGBA の配列にする（透明色 #E7FFFF は α 0、色は 5 ビット）。path は リポジトリの直下から。"""
    src = os.path.join(ROOT, path)
    if look == "now":
        src = io.BytesIO(subprocess.run(["git", "show", f"{BEFORE}:{path}"], cwd=ROOT, check=True, capture_output=True).stdout)
    v = np.asarray(Image.open(src).convert("RGBA")).copy()
    v[(v[..., 0] == 231) & (v[..., 1] == 255) & (v[..., 2] == 255), 3] = 0
    v[..., :3] = eight(five(v[..., :3]))
    return v


@functools.lru_cache(maxsize=None)
def sheet(path, look="new"):
    return load(path, look)


def sprite(path, col, row, cell=256, look="new"):
    return sheet(path, look)[row * cell:row * cell + cell, col * cell:col * cell + cell]


@functools.lru_cache(maxsize=None)
def light(corners):
    """(灰色の 5 ビットの値, 形)。corners は (sw, se, ne, nw)。"""
    v = np.asarray(gr.lightmap(*corners))
    return v[..., 0].astype(np.int32) >> 3, v[..., 3] > 0


@functools.lru_cache(maxsize=None)
def texture(look, kind):
    """256×256 の模様（5 ビット）。look が数のときは、草の濃淡の試し。"""
    if isinstance(look, float) and kind == "temperate":
        return five(art.F.square(art.F.finish(art.temperate(look))))
    return five(sprite("objects/ground/temperate/texture-climate.png", CLIMATE[kind][0], 0, look="now" if look == "now" else "new")[..., :3])


def cut(rgb5, mask):
    out = np.zeros((256, 256, 4), np.uint8)
    out[..., :3][mask] = eight(rgb5)[mask]
    out[..., 3] = mask * 255
    return out


@functools.lru_cache(maxsize=None)
def ground(look, kind, corners=(0, 0, 0, 0)):
    g, mask = light(corners)
    return cut(np.minimum(31, g[..., None] * texture(look, kind) // 16), mask)


@functools.lru_cache(maxsize=None)
def uv(corners):
    """地面の画素ごとの点 (u, v)。"""
    sw, se, ne, nw = corners
    _, mask = light(corners)
    ys, xs = np.nonzero(mask)
    pts = [gr.solve_uv(x, y, lambda u, v: nw * (1 - u) * (1 - v) + ne * u * (1 - v) + sw * (1 - u) * v + se * u * v) for x, y in zip(xs, ys)]
    return ys, xs, np.array(pts)


@functools.lru_cache(maxsize=None)
def blend(look, base, over, corners, high):
    """気候の境の升。high は重ねる気候の隅 (sw, se, ne, nw)（1 が重ねる）。"""
    h = np.array(gr._field(high)).reshape(256, 256)
    out = ground(look, base, corners).copy()
    top = ground(look, over, corners)
    ys, xs, pts = uv(corners)
    v = h[np.minimum(255, (pts[:, 0] * 256).astype(int)), np.minimum(255, ((1 - pts[:, 1]) * 256).astype(int))]
    a = np.clip((v - 0.42) / 0.16, 0, 1)[:, None]
    mixed = five(out[ys, xs, :3]) * (1 - a) + five(top[ys, xs, :3]) * a
    out[ys, xs, :3] = eight(mixed.astype(np.int32))
    return out


def water(look, depth=0, frame=0):
    return sprite("objects/ground/temperate/water.png", frame, depth, look=look)


@functools.lru_cache(maxsize=None)
def shore(look, corners, land, frame=0):
    """海岸の坂に重ねる水。land は (sw, se, ne, nw) の陸の隅（1 が陸）。"""
    h = np.array(gr._field(land, wiggle=0.22, seed=17, radial=(1.6, 0.5))).reshape(256, 256)
    c = water(look, 0, frame)
    sq = np.zeros((256, 256, 3), np.uint8)       # 菱形の水を、周期を使って 256×256 に広げる
    for dx, dy in ((0, 0), (128, 64), (128, -64), (0, 128)):
        r = np.roll(c, (dy, dx), (0, 1))
        sq[r[..., 3] > 0] = r[r[..., 3] > 0][:, :3]
    out = np.zeros((256, 256, 4), np.uint8)
    ys, xs, pts = uv(corners)
    wet = h[np.minimum(255, (pts[:, 0] * 256).astype(int)), np.minimum(255, ((1 - pts[:, 1]) * 256).astype(int))] < 0.3
    out[ys[wet], xs[wet], :3], out[ys[wet], xs[wet], 3] = sq[ys[wet], xs[wet]], 255
    return out


def river(look, name, ribi, slope=0, steps=1, snow=0):
    r, c = (2, list(dr.SLOPES).index(slope) + 4 * (steps - 1)) if slope else divmod(ribi, 8)
    return sprite(f"objects/river/pak256_river_{name}.png", c, r + 3 * snow, look=look)


def wall(look, name, kind, h1, h2):
    return sprite(f"objects/ground/temperate/{name}.png", gr.WALL_SHAPES.index((h1, h2)), kind, look=look)


# ---------------------------------------------------------------- 並べる

class Canvas:
    """升 (i, j) と高さ（段）で絵を置く。i は画面の右下、j は左下へ進む。"""

    def __init__(self, w, h, ox, oy, bg=(28, 32, 44)):
        self.im = np.zeros((h, w, 3), np.uint8)
        self.im[:] = bg
        self.ox, self.oy = ox, oy

    def put(self, cell, i, j, z=0, dx=0, dy=0):
        x, y = self.ox + int((i - j) * 128) + dx - 128, self.oy + int((i + j) * 64) - 32 * z + dy - 128
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.im.shape[1], x + cell.shape[1]), min(self.im.shape[0], y + cell.shape[0])
        if x0 >= x1 or y0 >= y1:
            return
        src = cell[y0 - y:y1 - y, x0 - x:x1 - x]
        m = src[..., 3] >= 128
        self.im[y0:y1, x0:x1][m] = src[..., :3][m]


def label(img, xy, text, size=16):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def write(img, name):
    """256 色以下なら色の表を使い、軽くする（画素の色は変わらない）。"""
    if img.getcolors(256):
        img = indexed(img)
    img.save(os.path.join(HERE, name + ".png"), optimize=True)


def indexed(img):
    v = np.asarray(img).astype(np.int32)
    code = v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2]
    keys, idx = np.unique(code, return_inverse=True)
    p = Image.fromarray(idx.reshape(code.shape).astype(np.uint8))
    p.putpalette([int(c) for k in keys for c in (k >> 16, k >> 8 & 255, k & 255)])
    return p


def strip(panels, name, scale=1, gap=6, columns=None):
    """名前を焼き込んで並べる。panels は [(名前, 配列)]。columns は 1 行の数（省くと全部を横に）。scale は画素をそのまま広げる倍率。"""
    ims = [(t, Image.fromarray(p).resize((p.shape[1] * scale, p.shape[0] * scale), 0)) for t, p in panels]
    n = columns or len(ims)
    w, h = max(i.width for _, i in ims), max(i.height for _, i in ims)
    out = Image.new("RGB", (n * (w + gap) - gap, -(-len(ims) // n) * (h + gap) - gap), (20, 20, 22))
    for k, (t, i) in enumerate(ims):
        x, y = k % n * (w + gap), k // n * (h + gap)
        out.paste(i, (x, y))
        label(out, (x + 10, y + 8), t, 14 + 2 * scale)
    write(out, name)


def terrain(c, look, kind, height, size, sea=None, rivers=None, name="20", snow=None):
    """height(x, y) は格子の点の高さ（段）。sea(i, j) は海の升なら深さ、でなければ None。rivers は {(i, j): ribi}。
    kind は気候の名前か、格子の点の気候を返す関数（境は、番号の大きい気候を重ねる）。snow は、この高さ以上を雪にする。"""
    sea = sea or (lambda i, j: None)
    at = kind if callable(kind) else (lambda x, y: kind)
    for i, j in sorted(((i, j) for i in range(size[0], size[1]) for j in range(size[2], size[3])), key=sum):
        depth = sea(i, j)
        if depth is not None:
            c.put(water(look, depth), i, j)
            continue
        pts = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]                 # sw se ne nw
        hs = [height(*p) for p in pts]
        z = min(hs)
        corners = tuple(h - z for h in hs)
        ks = [("arctic" if snow is not None and h >= snow else at(*p)) for p, h in zip(pts, hs)]
        order = sorted(set(ks), key=lambda k: CLIMATE[k][0])
        if len(order) == 1:
            c.put(ground(look, order[0], corners), i, j, z)
        else:
            c.put(blend(look, order[0], order[-1], corners, tuple(int(k == order[-1]) for k in ks)), i, j, z)
        if z == 0 and any(corners):
            touch = [any(sea(i + a, j + b) is not None for a, b in n) for n in
                     (((-1, 0), (0, 1), (-1, 1)), ((1, 0), (0, 1), (1, 1)), ((1, 0), (0, -1), (1, -1)), ((-1, 0), (0, -1), (-1, -1)))]
            land = tuple(0 if h == 0 and t else 1 for h, t in zip(corners, touch))
            if 0 in land:
                c.put(shore(look, corners, land), i, j, z)
        if rivers and (i, j) in rivers:
            steps = max(corners)
            key = next((k for k, q in dr.SLOPES.items() if steps and tuple(a * steps for a in q) == corners), 0)
            r = rivers[i, j]
            c.put(river(look, r[1] if isinstance(r, tuple) else name, r[0] if isinstance(r, tuple) else r, key, max(1, steps), int(order[0] == "arctic")), i, j, z)


def hill(x, y, x0, y0, w, step):
    """上が w × w 升の平らな丘の、格子の点の高さ。まわりの 1 升が坂で、step 段上がる。"""
    return step if x0 <= x <= x0 + w and y0 <= y <= y0 + w else 0


# ---------------------------------------------------------------- 絵の種類

def job_climates():
    """7 気候の「今・新」。左の丘は 1 段、右の丘は 2 段。"""
    one, two = [], []
    for kind, (_, t) in CLIMATE.items():
        for look, n in LOOKS:
            c = Canvas(880, 330, 440, 26)
            terrain(c, look, kind, lambda x, y: max(hill(x, y, 0, 2, 1, 1), hill(x, y, 2, 0, 1, 2)), (-4, 9, -4, 9))
            one.append((f"{t}　{n}（等倍）", c.im))
            two.append((f"{t}　{n}（2 倍）", c.im[176:320, 250:610]))
    strip(one[:8], "climates_1x_1", columns=2)
    strip(one[8:], "climates_1x_2", columns=2)
    strip(two, "climates_2x", 2, columns=2)


def job_wide(kinds=CLIMATE):
    """20 × 20 升。等倍。"""
    for kind in kinds:
        n = 20
        c = Canvas(n * 256, n * 128, n * 128, 0)
        for i in range(n):
            for j in range(n):
                c.put(ground("new", kind), i, j)
        im = Image.fromarray(c.im)
        label(im, (20, 16), f"{CLIMATE[kind][1]} 20 × 20 升（等倍）　新しい絵", 24)
        write(im, f"wide_{kind}")


def job_small():
    """20 × 20 升を 1/4 に縮めた物。縮め方は箱（ゲームの縮小表示とは違うことがある）。"""
    ps = []
    for kind in (*CLIMATE, "water"):
        for look, n in LOOKS:
            c = Canvas(2560, 1280, 1280, -640)
            for i in range(20):
                for j in range(20):
                    c.put(water(look, 1) if kind == "water" else ground(look, kind), i, j)
            t = "水" if kind == "water" else CLIMATE[kind][1]
            ps.append((f"{t}　{n}（1/4）", np.asarray(Image.fromarray(c.im).reduce(4))[:200, :640]))
    strip(ps, "wide_small", columns=2)


def town(look):
    """道路（東西）の両側の街と、手前の線路の列車。木は今の main の絵。"""
    houses = {(0, 1): "house_small", (1, 1): "shop", (2, 1): "office", (3, 1): "apartment", (4, 1): "house_wide", (5, 1): "row_house",
              (0, 3): "workshop", (1, 3): "house_wide", (3, 3): "store", (4, 3): "house_small", (6, 3): "factory", (6, 1): "house_small"}
    trees = {(2, 3): "zelkova", (5, 3): "birch", (1, 4): "birch", (2, 4): "zelkova", (6, 4): "zelkova", (1, 0): "zelkova", (3, 0): "birch",
             (2, 6): "zelkova", (4, 6): "birch", (5, 6): "zelkova", (3, 7): "zelkova", (5, 0): "zelkova", (-1, 3): "zelkova", (0, 4): "zelkova"}
    c = Canvas(1500, 860, 700, -10)
    for i in range(-7, 14):
        for j in range(-7, 14):
            c.put(ground(look, "temperate"), i, j)
    for i in range(-7, 14):
        c.put(sprite("infra/road/pak256_road_city/pak256_road_city.png", 3, 0, 512), i, 2, dx=-128, dy=-64)
        c.put(sprite("infra/rail/pak256_rail/pak256_rail.png", 3, 0, 512), i, 5, dx=-128, dy=-64)
    things = [(i + j, sprite(f"objects/city/town_buildings/{n}.png", 0, 0), i, j, 0, 0) for (i, j), n in houses.items()]
    for k, ((i, j), n) in enumerate(trees.items()):
        for m in range(3):
            dx, dy = ((-52, 4), (40, -12), (6, 26))[m]
            things.append((i + j + dy / 64, sprite(f"objects/scenery/trees/{n}.png", 4 - (k + m) % 2, 0), i, j, dx, dy))
    pos = 4.2
    for n, length in (("diesel_loco", 8), ("passenger_coach", 12), ("passenger_coach", 12)):   # 基準点は車体の前の端（docs/vehicles.md）
        things.append((pos + 5, sprite(f"objects/vehicle/rail/{n}/{n}.png", 5, 0, 512), 0, 5, int(pos * 128) - 128, int(pos * 64) - 128))
        pos -= length / 16
    for n, col, at in (("bus", 5, 0.7), ("coal_truck", 1, 4.3)):
        things.append((at + 2, sprite(f"objects/vehicle/road/{n}/{n}.png", col, 0), 0, 2, int(at * 128), int(at * 64)))
    for _, im, i, j, dx, dy in sorted(things, key=lambda q: q[0]):
        c.put(im, i, j, dx=dx, dy=dy)
    return c.im


def job_town():
    for look, n in LOOKS:
        im = Image.fromarray(town(look))
        label(im, (12, 10), f"街・木・道路・線路と列車（等倍）　{n}", 18)
        write(im, f"town_{look}")


def job_grass():
    """草の濃淡の試し。案 A（0.62）と 3 段階。"""
    ps = [(f"草の濃淡 {k}" + ("（案 A）" if k == 0.62 else ""), town(k)) for k in (0.62, *TRIALS)]
    strip([(t, p[60:560, 380:1130]) for t, p in ps], "grass_trials_1x", columns=2)
    strip([(t, p[180:360, 380:760]) for t, p in ps], "grass_trials_2x", 2, columns=2)


def job_coast():
    """入り江のある海岸。陸は水ぎわの 1 升が坂で、水は岸から離れるほど深い。"""
    sea = {(i, j) for i in range(-9, 14) for j in range(-9, 14) if j >= 4 + (1 if i < 1 else 0) - (2 if 3 <= i <= 5 else 0)}

    def height(x, y):
        return 0 if any((x + a, y + b) in sea for a in (-1, 0) for b in (-1, 0)) else 1

    def depth(i, j):
        if (i, j) not in sea:
            return None
        return min(max(abs(i - a), abs(j - b)) for a in range(i - 5, i + 6) for b in range(j - 5, j + 6) if (a, b) not in sea or max(abs(i - a), abs(j - b)) == 5) - 1
    ps = []
    for look, n in LOOKS:
        c = Canvas(1240, 520, 560, -120)
        terrain(c, look, "temperate", height, (-7, 13, -7, 13), depth)
        ps.append((f"海岸（等倍。沖ほど深い）　{n}", c.im))
    strip(ps, "coast", columns=1)
    ps = []
    for f in range(8):
        c = Canvas(384, 192, 192, -150)
        for i in range(-1, 7):
            for j in range(-1, 7):
                c.put(water("new", 1, f), i, j)
        ps.append((f"水　コマ {f}", c.im))
    strip(ps, "water_frames", columns=4)


def job_junction():
    """2 段と 1 段の坂を下りてきた川に、曲がった細い支流が合流する所。夏と雪。"""
    rivers = {(2, j): N | S for j in range(-6, 12)}
    rivers[2, 3] = N | S | E
    rivers.update({(3, 3): (W | E, "10"), (4, 3): (W | N, "10"), (4, 2): (S | E, "10"), **{(i, 2): (W | E, "10") for i in range(5, 11)}})

    def height(x, y):
        return 3 if y < 0 else 1 if y < 1 else 0
    ps = []
    for kind, t in (("temperate", "夏"), ("arctic", "雪")):
        for look, n in LOOKS:
            c = Canvas(1000, 560, 380, 40)
            terrain(c, look, kind, height, (-7, 13, -7, 13), rivers=rivers)
            ps.append((f"川の 2 段・1 段の坂と、小川の合流（等倍）　{t}　{n}", c.im))
    strip(ps, "river_junction", columns=2)


def job_tiers():
    """川 3 段の、夏と雪。直線・曲がり・合流・行き止まりをつないだ形。"""
    path = {(0, 0): E | S, (1, 0): W | E, (2, 0): W | S, (2, 1): N | S | E, (0, 1): N | S, (0, 2): N | E, (1, 2): W | E, (2, 2): N | S | W,
            (2, 3): N, (3, 1): W}
    ps = []
    for kind, s in (("temperate", "夏"), ("arctic", "雪")):
        for tier, t in (("30", "大きな川"), ("20", "川"), ("10", "小川")):
            c = Canvas(900, 460, 420, 40)
            terrain(c, "new", kind, lambda x, y: 0, (-4, 9, -4, 9), rivers={k: (v, tier) for k, v in path.items()})
            ps.append((f"{t}（pak256_river_{tier}）　{s}", c.im))
    strip(ps, "river_tiers", columns=3)
    strip([(t, p[180:330, 300:600]) for t, p in ps], "river_tiers_2x", 2, columns=3)
    ps = []
    for kind, s in (("temperate", "夏"), ("arctic", "雪")):
        for key, corners in dr.SLOPES.items():
            for steps in (1, 2):
                c = Canvas(256, 230, 128, 78)
                ribi = dr.SLOPE_RIBI[key]
                q = tuple(a * steps for a in corners)
                c.put(ground("new", kind, q), 0, 0)
                c.put(river("new", "20", ribi, key, steps, int(kind == "arctic")), 0, 0)
                ps.append((f"{s} {steps} 段の坂 {key}", c.im))
    strip(ps, "river_slopes", columns=8)


def job_borders():
    """気候の境。1 列に 3 つずつ、となり合う気候を帯に並べる。"""
    order = ("desert", "mediterran", "temperate", "tropic", "tundra", "rocky", "arctic")
    ps = []
    for look, n in LOOKS:
        c = Canvas(1900, 560, 330, -60)
        terrain(c, look, lambda x, y: order[min(6, max(0, (x + (1 if (y * 7) % 3 == 1 else 0)) // 2))], lambda x, y: 0, (-7, 18, -10, 12))
        ps.append((f"気候の境（左から砂漠・地中海・温帯・熱帯・ツンドラ・岩・雪。等倍）　{n}", c.im))
    strip(ps, "climate_borders", columns=1)
    ps = []
    for look, n in LOOKS:
        c = Canvas(1100, 560, 520, 170)
        terrain(c, look, "temperate", lambda x, y: max(0, min(4, 4 - max(abs(x - 2), abs(y - 2)) + 1)), (-6, 11, -6, 11), snow=3)
        ps.append((f"雪線を越える丘（1 段の坂。等倍）　{n}", c.im))
    strip(ps, "snowline", columns=2)


def job_walls():
    """自然の壁と人工の壁。奥の台が 1・2 段、いちばん奥が 4 段（2 段の壁を 2 つ重ねる）。"""
    def level(i, j):
        m = min(i, j)
        return 7 if m < -2 else 3 if m < -1 else 1 if m < 0 else 0
    ps = []
    for name, t in (("slope", "自然の壁"), ("basement", "人工の壁")):
        for look, n in LOOKS:
            c = Canvas(900, 560, 450, 330)
            for i, j in sorted(((i, j) for i in range(-6, 6) for j in range(-6, 6)), key=sum):
                z = level(i, j)
                c.put(ground(look, "temperate"), i, j, z)
                for kind, up in ((0, level(i - 1, j)), (1, level(i, j - 1))):
                    at = z
                    while at < up:
                        h = min(2, up - at)
                        c.put(wall(look, name, kind, h, h), i, j, at)
                        at += h
            ps.append((f"{t}（下から 1 段・2 段・4 段。等倍）　{n}", c.im))
    strip(ps, "walls_1x", columns=2)
    strip([(t.replace("（下から 1 段・2 段・4 段。等倍）", ""), p[180:400, 270:630]) for t, p in ps], "walls_2x", 2, columns=2)
    # 坂に建つ建物の下の、人工の壁
    ps = []
    for look, n in LOOKS:
        c = Canvas(760, 400, 380, 150)
        for i, j in sorted(((i, j) for i in range(-3, 5) for j in range(-3, 5)), key=sum):
            c.put(ground(look, "temperate"), i, j, 1 if (i, j) in ((-1, -1), (0, -1), (-1, 0), (-2, -1), (-1, -2), (-2, 0), (0, -2), (-2, -2)) or min(i, j) < -1 else 0)
            for kind, back in ((0, (i - 1, j)), (1, (i, j - 1))):
                high = lambda q: 1 if min(q) < -1 or q in ((-1, -1), (0, -1), (-1, 0)) else 0   # noqa: E731
                if high(back) > high((i, j)):
                    c.put(wall(look, "basement", kind, 1, 1), i, j)
            for (a, b), h in {(0, 0): "shop", (1, 0): "house_small", (0, 1): "workshop", (0, -1): "office"}.items():
                if (a, b) == (i, j):
                    c.put(sprite(f"objects/city/town_buildings/{h}.png", 0, 0), i, j, 1 if b < 0 else 0)
        ps.append((f"建物と人工の壁（等倍）　{n}", c.im))
    strip(ps, "basement_town", columns=2)


JOBS = {"climates": job_climates, "small": job_small, "town": job_town, "grass": job_grass, "coast": job_coast, "junction": job_junction,
        "tiers": job_tiers, "borders": job_borders, "walls": job_walls, **{f"wide_{k}": functools.partial(job_wide, (k,)) for k in CLIMATE}}


def run(name):
    JOBS[name]()
    return name


if __name__ == "__main__":
    names = sys.argv[1:] or list(JOBS)
    with ProcessPoolExecutor(max_workers=min(len(names), os.cpu_count())) as pool:
        for done in pool.map(run, names):
            print("compose", done, flush=True)
