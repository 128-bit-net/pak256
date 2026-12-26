"""素材（draw_ideas.py）と置き場の絵から、案ごとの坑口のシートを作る（numpy と Pillow）。MIT License。

    python -X utf8 docs/records/2026-12-27_tunnel-top-ideas/make_sheets.py [案 ...]

build/tunnel_top/<案>.png に、置き場のシートと同じ並び（1 本・l・r の 12 行）で書く。真ん中の m は作らない（2 本並びまで）。
- 正面の壁・口の中・線路は、置き場の絵の画素をそのまま使う。替えるのは上の面・縁・側面だけ。
- 土と草は、画面の位置で決まる模様（地面の絵と同じ置き方）に、形の向きから出した明るさを掛ける。明るさの式は、本体の地面の光
  （平ら 16・日なたの坂 20・日陰の坂 11。16 分の 1 単位）に合わせてあるので、地面と同じ模様を使えば、坂の地面と続いて見える。
- どの案も、今の手前の絵が隠している車両の空間（半幅 4.0m・高さ 7.6m・口から 8.8 まで）は、手前の絵で隠したままにする（need）。
"""
import functools
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

import scene as S
import shape as F

CLEAR = (231, 255, 255)
DIRS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
CAR_W, CAR_H, CAR_S = 4.0 / 2.64, 7.6 / 2.64, 8.8  # 車両の空間（tools/ami_way_blender.py の TUNNEL_CLEARANCE）と、口の升で車両が届く奥行き
LOOKS = {"a": ("a", "soil"), "b": ("b", "soil"), "c": ("c", "soil"), "c_green": ("c", "green"), "a_green": ("a", "green"), "b_green": ("b", "green")}
COL, ROW = np.meshgrid(np.arange(512) + 0.5, np.arange(512) + 0.5)


# ---------------------------------------------------------------- 画面と形の対応
def point(z):
    """画素を通る線の、高さ z での座標 (x, y)"""
    a, b = (COL - 256) / 12.8, (ROW - 256 + 64 / F.TOP * z) / 6.4
    return (a + b) / 2, (a - b) / 2


def along(face, x, y):
    dx, dy = DIRS[face]
    return x * dx + y * dy + F.TILE / 2, y * dx - x * dy


def car(face, s0, s1, tall=CAR_H):
    """画素ごとの、車両の空間のいちばん手前の点の高さ（当たらなければ −1）"""
    lo, hi = np.zeros_like(COL), np.full_like(COL, tall)
    (s_a, t_a), (s_b, t_b) = along(face, *point(0.0)), along(face, *point(1.0))
    for a, k, v0, v1 in ((s_a, s_b - s_a, s0, s1), (t_a, t_b - t_a, -CAR_W, CAR_W)):
        p, q = (v0 - a) / k, (v1 - a) / k
        lo, hi = np.maximum(lo, np.minimum(p, q)), np.minimum(hi, np.maximum(p, q))
    return np.where(hi > lo, hi, -1.0)


# ---------------------------------------------------------------- 模様と光
def lattice(cell, mask):
    """菱形の一部だけの絵を、地面の周期 (128, 64) で 256×256 に広げる"""
    out, have = np.zeros((256, 256, 3)), np.zeros((256, 256), bool)
    for c, m in zip(cell, mask):
        for dx, dy in ((0, 0), (128, 64), (128, 192), (0, 128)):
            rc, rm = np.roll(c, (dy, dx), (0, 1)), np.roll(m, (dy, dx), (0, 1)) & ~have
            out[rm], have = rc[rm], have | rm
    while not have.all():  # 升の境の細い所は、隣の画素で埋める
        near = np.roll(have, 1, 0) & ~have
        out[near], have = np.roll(out, 1, 0)[near], have | near
    return out


@functools.lru_cache(maxsize=None)
def raw_sheet():
    v = np.asarray(Image.open(os.path.join(S.ROOT, S.TUNNEL + ".png")).convert("RGB"))
    return np.dstack([v, np.where((v == CLEAR).all(-1), 0, 255).astype(np.uint8)])


def raw_cell(row, face):
    c = S.COLUMN[face]
    return raw_sheet()[row * 512:row * 512 + 512, c * 512:c * 512 + 512]


@functools.lru_cache(maxsize=None)
def texture(kind):
    """平らな所の色（0〜255）の 256×256 の模様"""
    if kind == "soil":  # 今の上の面の土（並べた真ん中の口の絵から、笠石のきわを除いて集める）
        cells, masks = [], []
        for face in ("n", "s"):
            s, t = along(face, *point(F.TOP + 0.08))
            cells.append(raw_cell(13, face)[64:320, 128:384, :3])
            masks.append(((s > F.DEEP + 0.55) & (s < 9.9) & (abs(t) < 5.02) & (raw_cell(13, face)[..., 3] > 0))[64:320, 128:384])
        return lattice(cells, masks)
    if kind == "dry":  # 縁の草: 温帯の草の模様を、どの気候でも浮きにくい枯れた黄緑へ寄せる
        g = texture("temperate")
        light = g @ (0.30, 0.59, 0.11)
        tone = np.array((137, 127, 88)) * (light / light.mean())[..., None] ** 0.9
        return 0.16 * g + 0.84 * tone
    return S.W.texture("new", kind) * 8.0 + 4


def pattern(kind):
    """512 の升に置いた模様（256 の地面の升は (128, 64) から）"""
    return texture(kind)[(ROW - 64).astype(int) % 256, (COL - 128).astype(int) % 256]


def daylight(nx, ny, nz):
    """面の向きから明るさの倍率。平ら 1.0・日なたの 2 段の坂 1.25・日陰の坂 0.69 を通る式。急な面は端を丸める"""
    v = 0.58 + 0.42 * nz - 0.744 * (nx + ny)
    return np.where(v > 1.2, 1.2 + 0.10 * np.tanh((v - 1.2) / 0.10), np.where(v < 0.72, 0.72 - 0.17 * np.tanh((0.72 - v) / 0.17), v))


def relief(height, x, y, e=0.06):
    """height(x, y) の面の明るさ"""
    gx, gy = (height(x + e, y) - height(x - e, y)) / (2 * e), (height(x, y + e) - height(x, y - e)) / (2 * e)
    n = np.sqrt(gx * gx + gy * gy + 1)
    return daylight(-gx / n, -gy / n, 1 / n)


def grow(m, n=1):
    for _ in range(n):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


# ---------------------------------------------------------------- 1 升
class Cell:
    def __init__(self, face, end):
        self.face, self.end, self.row = face, end, S.ROWS[end]
        with np.load(os.path.join(S.OUT, "parts", f"{face}{end}.npz")) as f:
            self.p = {k: f[k].astype(float) for k in f.files}
        for k in ("old_pos", "c_wall_pos", "c_earth_pos"):
            self.p[k][..., :3] -= F.SHIFT
        self.opened = tuple(int(v) for v in self.p["opened"])
        self.x, self.y, self.z = (self.p["old_pos"][..., i] for i in range(3))
        self.s, self.t = along(face, self.x, self.y)
        solid = self.p["old_pos"][..., 3] > 0.5
        side = np.zeros_like(solid)
        for u in (1, -1):
            if u not in self.opened:
                side |= self.t * u > 4.97
        self.face_px = solid & (self.s < 0.06) & (self.z < F.TOP + 0.10)
        self.outer = solid & ((self.z > F.TOP - 0.02) | side | self.face_px)
        # 今の手前の絵が隠している、車両の届く画素
        front = raw_cell(self.row + 1, face)[..., 3] > 0
        self.need = (car(face, 0.0, CAR_S) > 0) & front
        self.lane = car(face, -5.0, 10.0)  # 手前と奥に分けるときの車両の空間（AMI の _split_portal と同じ）

    def write(self, out, snow, color, shown, z):
        """color・shown（新しく塗る画素）・z（その面の高さ）を、置き場の絵の外の面と入れ替えて out に書く"""
        c = S.COLUMN[self.face]
        for k in (0, 1):
            cell = raw_cell(self.row + 2 * snow + k, self.face).copy()
            old = cell[..., 3] > 0
            swap = old & (self.outer | (raw_cell(self.row + 2 * snow + 1, self.face)[..., 3] > 0))
            cell[swap, 3] = 0
            put = swap & shown
            if k:
                put &= ~(self.lane > z + 0.02)
            cell[put, :3], cell[put, 3] = np.clip(color[put], 0, 255), 255
            rgb = cell[..., :3].copy()
            rgb[cell[..., 3] == 0] = CLEAR
            r = self.row + 2 * snow + k
            out[r * 512:r * 512 + 512, c * 512:c * 512 + 512] = rgb


def mixed(tone, snow, x, y, bare, fringe):
    """土と草の模様を混ぜる。bare は土の見える度合い、fringe は縁の草の度合い（0〜1）。混ぜ目は半透明にせず、画素ごとにどちらかにする"""
    if snow:
        return pattern("arctic")
    grain = 0.5 * F.field(x, y, 47, 91) + 0.5 * F.field(x, y, 97, 92)
    main, other, share = ("temperate", "soil", bare) if tone == "green" else ("soil", "dry", fringe)
    return np.where((grain < 0.5 + (share - 0.5) * 0.9)[..., None], pattern(other), pattern(main))


def box_wall(cell, snow):
    """今の壁と側面（置き場の絵）。笠石のあった所は、笠石を外して描いた壁にする"""
    old = np.where((raw_cell(cell.row + 2 * snow + 1, cell.face)[..., 3] > 0)[..., None], raw_cell(cell.row + 2 * snow + 1, cell.face)[..., :3],
                   raw_cell(cell.row + 2 * snow, cell.face)[..., :3]).astype(float)
    new = cell.p["a_wall"][..., :3] * 255
    return np.where((cell.z > F.TOP - 0.36)[..., None], new, old)


def idea_a(cell, tone, snow):
    """枠を消す: 笠石をやめ、縁を不ぞろいに崩して壁へ垂らす"""
    x, y = point(F.TOP)
    s, t = along(cell.face, x, y)
    top = cell.outer & (cell.z > F.TOP - 0.02) & (s > -0.02) & (s < 10.02) & (abs(t) < 5.02)
    wall = cell.outer & ~top
    # 壁の画素の、上の縁からの深さと、縁に沿った場所の垂れる長さ
    fx, fy = cell.x, cell.y
    hang = 0.16 + 0.62 * F.ease(F.field(fx, fy, 13, 61), 0.30, 0.85) + 0.42 * (F.field(fx, fy, 53, 62) - 0.35) + 0.30 * (F.field(fx, fy, 97, 63) - 0.5)
    depth = F.TOP - cell.z
    drape = wall & (depth < hang)
    under = wall & ~drape & (depth < hang + 0.20)
    edge = s.copy()
    for u in (1, -1):
        if u not in cell.opened:
            edge = np.minimum(edge, 5 - t * u)
    near = [u for u in (1, -1) if u * (-DIRS[cell.face][1] - DIRS[cell.face][0]) > 0]  # 手前を向く側面
    height = lambda a, b: F.cap(*along(cell.face, a, b), a, b, cell.opened, cell.face in "nw", near)
    shade = relief(height, x, y)
    out = np.where(cell.s < 0.06, daylight(-0.80 * DIRS[cell.face][0], -0.80 * DIRS[cell.face][1], 0.6), 0)
    sx = np.sign(cell.t) * -DIRS[cell.face][1], np.sign(cell.t) * DIRS[cell.face][0]
    lean = np.where(cell.s < 0.06, out, daylight(0.80 * sx[0], 0.80 * sx[1], 0.6))
    shade = np.where(drape, lean * (1 - 0.18 * np.clip(depth / 0.7, 0, 1)), shade)
    rag = F.ragged(x, y)
    fringe = np.where(drape, 1.0, 1 - F.ease(edge + 0.9 * rag, 0.2, 1.5))
    soil = mixed(tone, snow, np.where(drape, fx, x), np.where(drape, fy, y), np.where(drape, 0.55, 0.9 * (1 - F.ease(edge + rag, 0.1, 1.0))), fringe)
    color = np.where((top | drape)[..., None], soil * shade[..., None], box_wall(cell, snow) * np.where(under, 0.72, 1.0)[..., None])
    back = 10 - s + 0.55 * rag < 0.30  # 奥の縁は、坂の地面の側へ不ぞろいに抜く
    shown = (top & ~(back & ~cell.need)) | wall
    return color, shown, np.where(top, F.TOP, cell.z)


def patch(cell, need, size):
    """画素の範囲 need を、不ぞろいに size 画素ほど広げる"""
    x, y = point(F.TOP)
    rag = F.ragged(x, y)
    out = need.copy()
    m = need
    for k in range(size):
        m = grow(m)
        out |= m & (rag > -0.55 + 1.5 * k / size)
    return out


def idea_b(cell, tone, snow):
    """下の地面を見せる: 正面の壁と笠石だけを残し、上は車両を隠すのに要る画素だけを土で塗る"""
    x, y = point(F.TOP)
    s, t = along(cell.face, x, y)
    keep = cell.outer & (cell.s < F.DEEP + 0.02)
    if cell.face in "se":
        inner = np.ones_like(keep)
        for u in (1, -1):
            if u not in cell.opened:
                inner &= cell.t * u < CAR_W + 0.95
        keep &= inner & (cell.z > F.TOP - 0.35)
    # 奥を向く口では、笠石が宙に浮かないように、壁の高さまでを土でふさぐ
    need = (cell.need | ((car(cell.face, 0.0, CAR_S, F.TOP) > 0) & cell.outer & (cell.face in "se"))) & ~keep
    earth = patch(cell, need, 9) & ~keep & cell.outer & ~cell.face_px
    core = need & ~grow(~need & ~keep, 5)
    fringe = np.where(core, 0.15, 0.9)
    soil = mixed(tone, snow, x, y, np.where(core, 0.1, 0.5), fringe)
    a, b = DIRS[cell.face]
    shade = 0.5 + 0.5 * daylight(-0.378 * a, -0.378 * b, 0.926)
    old = raw_cell(cell.row + 2 * snow, cell.face)[..., :3].astype(float)
    front = raw_cell(cell.row + 2 * snow + 1, cell.face)
    old = np.where((front[..., 3] > 0)[..., None], front[..., :3], old)
    return np.where(keep[..., None], old, soil * shade), keep | earth, np.where(keep, cell.z, F.TOP)


def idea_c(cell, tone, snow):
    """坂に沿わせる: 正面の壁と短い袖だけを見せ、後ろの土は坂から盛り上げる。坂との境は不ぞろいに抜いて、本体の描く地面を見せる"""
    wall = cell.p["c_wall_snow" if snow else "c_wall"]
    wp = cell.p["c_wall_pos"]
    is_wall = (wp[..., 3] > 0.5) & (wall[..., 3] > 0.35)
    ws, wt = along(cell.face, wp[..., 0], wp[..., 1])
    ep = cell.p["c_earth_pos"]
    hill = (ep[..., 3] > 0.5) & ~is_wall
    # 盛り土の無い所も含めて、坂の面で位置を決める（車両を隠すために塗る所の模様と光に使う）
    (s0, _), (s1, _) = along(cell.face, *point(0.0)), along(cell.face, *point(1.0))
    k = F.TOP / F.TILE
    x0, y0 = point(k * s0 / (1 - k * (s1 - s0)))
    x, y = np.where(hill, ep[..., 0], x0), np.where(hill, ep[..., 1], y0)
    z = np.where(hill, ep[..., 2], F.slope(along(cell.face, x0, y0)[0]))
    s, t = along(cell.face, x, y)
    height = lambda a, b: F.mound(*along(cell.face, a, b), a, b, cell.opened)[0]
    _, above = F.mound(s, t, x, y, cell.opened)
    rag = F.ragged(x, y)
    soft = above + 0.55 * rag
    earth = hill & (soft > 0.16)
    lost = cell.need & cell.outer & ~is_wall & ~earth
    earth |= patch(cell, lost, 3) & cell.outer & ~is_wall
    shade = relief(height, x, y)
    # 壁の後ろのきわと、土の裾はわずかに暗い
    top = F.wall_top(t, cell.opened)
    shade = shade * (1 - 0.16 * (1 - F.ease(s, F.DEEP, 1.3)) * (z < top + 0.1))
    if not snow:
        shade = shade * (0.93 + 0.14 * F.field(x, y, 15, 93))
    near = 1 - F.ease(s + 0.5 * rag, 0.5, 1.5)
    fringe = np.maximum(1 - F.ease(soft, 0.2, 1.5), 0.75 * near)
    bare = np.maximum(0.85 * near, 0.55 * F.ease(F.field(x, y, 19, 94), 0.62, 0.8))
    soil = mixed(tone, snow, x, y, bare, fringe) * shade[..., None]
    color = np.where(is_wall[..., None], wall[..., :3] * 255, soil)
    # 正面の壁の、上の縁より下は、置き場の絵の画素のまま
    same = is_wall & cell.face_px & (wp[..., 2] < F.wall_top(wt, cell.opened) - 0.34)
    now = raw_cell(cell.row + 2 * snow, cell.face)
    color = np.where((same & (now[..., 3] > 0))[..., None], now[..., :3], color)
    # 笠石に、後ろから草がまばらにかぶる
    spill = is_wall & (ws > 0.02) & (wp[..., 2] > F.wall_top(wt, cell.opened) - 0.05) & (F.ragged(wp[..., 0], wp[..., 1]) + 1.6 * (ws - F.DEEP) > -0.02)
    grass = mixed(tone, snow, wp[..., 0], wp[..., 1], np.full_like(s, 0.4), np.full_like(s, 1.0))
    color = np.where(spill[..., None], grass, color)
    return color, is_wall | earth, np.where(is_wall, wp[..., 2], z)


def main(names):
    cells = [Cell(face, end) for face in S.COLUMN for end in S.ROWS if os.path.exists(os.path.join(S.OUT, "parts", f"{face}{end}.npz"))]
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(functools.partial(build, cells), names))


def build(cells, name):
    idea, tone = LOOKS[name]
    out = np.array(raw_sheet()[:12 * 512, ..., :3])
    for cell in cells:
        for snow in (False, True):
            cell.write(out, snow, *{"a": idea_a, "b": idea_b, "c": idea_c}[idea](cell, tone, snow))
    Image.fromarray(out).save(os.path.join(S.OUT, name + ".png"), compress_level=1)
    print(name, flush=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(LOOKS)))
