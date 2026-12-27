"""坑口の上を、枯れ草の生えた土の斜面にする（#1353・#1420）。numpy だけ（Blender の中からは形だけを読む）。MIT License。

描いた坑口のシート（箱の形）の、上の面・側面・壁の上の端を、正面の低い壁と、坂へ続く土に塗り替える。
- 口の中・線路・正面の壁の下の方は、描いた画素のまま。新しく塗るのは今の外形の内側だけ
- 手前を向く口（n・w）は、壁のすぐ後ろから坂の面へなじむ低い盛り。奥を向く口（s・e）は、口の升の車両が坂の面より上に出るので、
  壁の上の高さのまま奥へ続く盛り
- 土は坂の上の端まで続け、手前の絵に必ず入れる。坂の下を通る車両（hidden）を、端まで隠すため。坂の上の端の直線もこのため
- 土と雪の色は、画面の位置で決まる模様（雪は地面の絵、土は描いた坑口の上の面と枯れ草）に、形の向きから出した明るさを掛ける
- 両脇の裾は不ぞろいに抜いて、本体が描く坂の地面を見せる。ただし本体が地面を切り抜くことのある所（unground）は抜かない
way.json に "mound": true のある坑口だけに使う。素材（壁の色と座標）は ami_way_mound_parts.py が描く。
長さは描く単位（1 = 2.64m、升の 1 辺 = 10）。s は口の面から奥へ（0〜10）、t は横（−5〜5）。坂の面は s = 0 で高さ 0、s = 10 で TOP。
むら（field）は升の 1 辺を周期にするので、並べた口の境で切れない。
"""
import dataclasses
import json
import os

import numpy as np

import greys
from specialcolors import SPECIAL

TILE = 10.0
TOP = 4.0826   # 2 段の高さ（sheetlib の 2 × H）
SHIFT = 20.0   # 座標の絵に足して描く数（負の色は 0 に切られるため）
BEYOND = 9.0   # 隣に坑口のある側で、境の向こうの続きを置く所（中心から）
DEEP = 0.42    # 正面の壁の奥行き（ami_way_deck.portal の笠石と同じ）
COPING = 0.24  # 低い壁の笠石の厚み
RUN = 8.8      # 奥を向く口の升で、車両が届く奥行き
FAR = 16.0     # 手前を向く口で車両を隠す奥行き（口の面から。坂の上の端より先は、奥の升の地面が隠す）
SPREAD = 2.05  # 手前を向く口の土の半幅: 壁のきわで、壁の上の縁が下がり始める所（wing）から外へ
COVER = 2.1    # 同じく坂の上の端で、車両の空間の半幅（car_half）から外へ
WIDEST = (4.75, 4.5)  # 上の 2 つの半幅の上限（広い口でも、不ぞろいな裾が升の内側に見えるように）
CELL = 512
CLEAR = (231, 255, 255)
DIRS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}  # 口の向き（dat のキー）→ 高い側
SEEN = "nw"    # 口の面が手前を向く口
CLIMATE = {"temperate": 4, "arctic": 7}  # texture-climate.png の列
GROUND = os.path.join("objects", "ground", "temperate", "texture-climate.png")  # 読む地面の絵（リポジトリの直下から）
WINDOW = (slice(96, 352), slice(112, 400))  # 升の絵のうち、坑口の外の面が入る範囲（縦・横）。計算はこの中だけでする
COL, ROW = np.meshgrid(np.arange(CELL)[WINDOW[1]] + 0.5, np.arange(CELL)[WINDOW[0]] + 0.5)


# ---------------------------------------------------------------- 形
def field(x, y, cells, seed):
    """升の 1 辺を cells 個に割った、なめらかなむら（0〜1）。ami_way_portal_look.field と同じ（あちらは bpy を読む）"""
    grid = np.random.default_rng(seed).random((cells, cells))
    u, v = (np.asarray(x) / TILE + 0.5) * cells, (np.asarray(y) / TILE + 0.5) * cells
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, g = u - i, v - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    at = lambda a, b: grid[a % cells, b % cells]
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g


def ease(v, lo, hi):
    k = np.clip((np.asarray(v, float) - lo) / (hi - lo), 0, 1)
    return k * k * (3 - 2 * k)


def ragged(x, y):
    """縁を不ぞろいにするむら（−1〜1）。大きい出入りに、草の葉先の細かさを足す"""
    return 2 * (0.42 * field(x, y, 9, 71) + 0.33 * field(x, y, 23, 72) + 0.25 * field(x, y, 61, 73)) - 1


def slope(s):
    return TOP * np.asarray(s) / TILE


@dataclasses.dataclass(frozen=True)
class Shape:
    """口の大きさで変わる寸法。wing: 壁の上の縁が下がり始める所（中心から）。wing_end: 壁の端の高さ（TOP に対する割合）
    car_half・car_tall: 車両の通る空間の半幅と高さ"""
    wing: float
    wing_end: float
    car_half: float
    car_tall: float

    @classmethod
    def around(cls, bore_half, car_half, car_tall):
        """穴の半幅から決める。縁は口の縁の外で下がり始める。広い穴（道路・運河）では袖が短くなる分、端を高くして急にしすぎない"""
        wing = min(bore_half + 0.85, 4.3)
        return cls(wing, 1 - 0.54 * min(1.0, (TILE / 2 - wing) / 2.45), car_half, car_tall)

    def wall_top(self, t, opened=()):
        """正面の壁の上の縁の高さ。隣に坑口のある側は下げない"""
        t = np.asarray(t, float)
        k = np.ones_like(t)
        for u in (1, -1):
            if u not in opened:
                k = np.minimum(k, 1 - (1 - self.wing_end) * np.clip((t * u - self.wing) / (TILE / 2 - self.wing), 0, 1))
        return TOP * k

    def height(self, s, t, x, y, opened=(), seen=False):
        """土の面の高さ。中ほどは壁の上と同じ高さで、両脇は坂の面へ落ち、奥は坂の面（と上の平地）につながる。
        seen（手前を向く口）では、壁の後ろからすぐ坂の面へなじませる（台に見せない）"""
        s, t = np.asarray(s, float), np.asarray(t, float)
        bend = 0.75 * (field(x, y, 5, 81) - 0.5) + 0.45 * (field(x, y, 11, 82) - 0.5)
        k, back = np.ones_like(t), np.ones_like(t)
        for u in (1, -1):
            if u not in opened:
                k = k * (1 - ease(t * u + bend, self.wing - 0.8, 5.15))
                back = back * (1 - ease(t * u + 0.5 * bend, min(self.wing + 0.55, 3.9), 4.95))
        crown = TOP - 0.02 - (0.12 + 0.09 * field(x, y, 7, 83)) * ease(s, 0.6, 2.4) * (1 - ease(s, 7.0, 9.6))
        base = slope(s)
        above = (crown - base) * k
        wall = self.wall_top(t, opened) - base
        # 壁のすぐ後ろは、壁の上の縁に沿って盛る（笠石を半分埋め、袖の裏も埋める）。奥へなだらかに山の形へ移す
        low = 0.5 * (above + wall - np.hypot(above - wall, 0.25)) + 0.13  # 角を丸めた小さい方
        sleeve = (wall - 0.30) * back
        near = 0.5 * (low + sleeve + np.hypot(low - sleeve, 0.20)) - 0.02  # 大きい方も角を丸める（折れ目が光の筋に見えないように）
        mix = ease(s, 0.4, 3.2)
        rise = near * (1 - mix) + above * mix
        return base + rise * (1 - 0.80 * ease(s, 0.3, 5.5)) if seen else base + rise

    def half(self, s):
        """手前を向く口の、土の半幅（不ぞろいにする前）。穴と車両の空間の幅に合わせて広がる"""
        near, far = min(self.wing + SPREAD, WIDEST[0]), min(self.car_half + COVER, WIDEST[1])
        return near + (far - near) * ease(s, 3.0, TILE)


# ---------------------------------------------------------------- 画面と形の対応
def point(z):
    """画素を通る視線の、高さ z での座標 (x, y)"""
    a, b = (COL - 256) / 12.8, (ROW - 256 + 64 / TOP * z) / 6.4
    return (a + b) / 2, (a - b) / 2


def along(face, x, y):
    dx, dy = DIRS[face]
    return x * dx + y * dy + TILE / 2, y * dx - x * dy


def world(face, s, t):
    dx, dy = DIRS[face]
    return (s - TILE / 2) * dx - t * dy, (s - TILE / 2) * dy + t * dx


def unground(face):
    """本体が、口の升の坂の地面を描かないことのある画素。奥を向く口（s・e）の、上の平地にも口の外にも届く三角（奥の角・横の角・その間）。
    本体は、道のある升の地面を、道が北か西へつながるとき升の北・西の辺で切り抜く（boden/grund.cc の clip_way_background）。運河は隣の運河と
    横にもつながるので、並んだ口では、奥の角より横の辺がこの線の外に出て、前の画面の色が残る（#1353）。n・w の口は、辺が坂の上の端なので欠けない。
    地面の範囲は、升の真ん中を原点に (0, −64)・(∓128, 0)・(0, 0)・(±128, −64) の平行四辺形"""
    if face in SEEN:
        return np.zeros_like(COL, bool)
    x, y = (COL - 256) * (1 if face == "e" else -1), ROW - 256
    return (y > -64) & (y < -64 + x / 2 + 1) & (y < -x / 2 + 1)


def vehicle(face, shape, s0, s1):
    """画素ごとの、車両の空間のいちばん手前の点の高さ（当たらなければ −1）"""
    lo, hi = np.zeros_like(COL), np.full_like(COL, shape.car_tall)
    (s_a, t_a), (s_b, t_b) = along(face, *point(0.0)), along(face, *point(1.0))
    for a, k, v0, v1 in ((s_a, s_b - s_a, s0, s1), (t_a, t_b - t_a, -shape.car_half, shape.car_half)):
        p, q = (v0 - a) / k, (v1 - a) / k
        lo, hi = np.maximum(lo, np.minimum(p, q)), np.minimum(hi, np.maximum(p, q))
    return np.where(hi > lo, hi, -1.0)


def hidden(face, shape):
    """手前の絵で隠さなければならない、車両の空間の画素（坂の上の端より手前）"""
    return (vehicle(face, shape, 0.0, FAR) > 0) & (along(face, *point(TOP))[0] < TILE)


def hit(face, shape, opened, step=0.05, dz=0.05):
    """画素ごとの、視線が土の面に当たる高さ（当たらなければ nan）。上から降りながら、面の下へ入る所を探す"""
    s0, t0, t1 = DEEP * 0.55, -BEYOND if -1 in opened else -TILE / 2, BEYOND if 1 in opened else TILE / 2
    ss, tt = np.meshgrid(np.arange(s0, TILE + step / 2, step), np.arange(t0, t1 + step / 2, step), indexing="ij")
    grid = shape.height(ss, tt, *world(face, ss, tt), opened, face in SEEN)
    n, m = grid.shape

    def gap(z):
        """視線の高さ − 土の高さ（土の無い所は nan）"""
        s, t = along(face, *point(z))
        u, v = (s - s0) / step, (t - t0) / step
        inside = (u >= 0) & (u <= n - 1) & (v >= 0) & (v <= m - 1)
        i, j = np.clip(u.astype(int), 0, n - 2), np.clip(v.astype(int), 0, m - 2)
        f, g = u - i, v - j
        h = (grid[i, j] * (1 - f) + grid[i + 1, j] * f) * (1 - g) + (grid[i, j + 1] * (1 - f) + grid[i + 1, j + 1] * f) * g
        return np.where(inside, z - h, np.nan)

    found, last = np.full_like(COL, np.nan), np.full_like(COL, np.nan)
    for z in np.arange(TOP + 0.4, -0.2, -dz):
        now = gap(z)
        # 前の点が土の外だったら、切り口（面の下）から入った所。面のすぐ下のときだけ当たりにする
        new = np.isnan(found) & (now <= 0) & (np.isfinite(last) | (now > -0.08))
        back = np.where(np.isfinite(last), last / np.maximum(last - now, 1e-9), 1.0)
        found = np.where(new, z + dz * (1 - back), found)
        last = np.where(np.isfinite(now), np.maximum(now, 0), np.nan)
    return found


# ---------------------------------------------------------------- 模様と光
def lattice(cells, masks):
    """菱形の一部だけの絵を、地面の周期 (128, 64) で 256×256 に広げる"""
    out, have = np.zeros((256, 256, 3)), np.zeros((256, 256), bool)
    for c, m in zip(cells, masks):
        for dx, dy in ((0, 0), (128, 64), (128, 192), (0, 128)):
            rc, rm = np.roll(c, (dy, dx), (0, 1)), np.roll(m, (dy, dx), (0, 1)) & ~have
            out[rm], have = rc[rm], have | rm
    if not have.any():
        raise SystemExit("[ami_way] 坑口の上の面から、土の模様を取れない")
    # 升の境の細い所は上下の画素で、角の広い所は離れた所の模様で埋める
    for move in [(1, 0), (-1, 0)] * 2 + [(29 * k, 53 * k) for k in range(1, 256)]:
        gap = ~have & np.roll(have, move, (0, 1))
        out[gap] = np.roll(out, move, (0, 1))[gap]
        have = have | gap
    return out


def daylight(nx, ny, nz):
    """面の向きから明るさの倍率。平ら 1.0・日なたの 2 段の坂 1.25・日陰の 2 段の坂 0.75 を通る（本体が地面の絵に掛ける光。
    LightTexture の 134・160・102 を 8 段に切った 16・20・12。docs/ground.md）。急な面は両端を丸める"""
    v = 0.42 * (nz - 1) - 0.744 * (nx + ny)
    return np.where(v > 0, 1 + 0.30 * np.tanh(v / 0.245), 1 - 0.31 * np.tanh(-v / 0.28))


def relief(height, x, y, e=0.06):
    """height(x, y) の面の明るさ"""
    gx, gy = (height(x + e, y) - height(x - e, y)) / (2 * e), (height(x, y + e) - height(x, y - e)) / (2 * e)
    n = np.sqrt(gx * gx + gy * gy + 1)
    return daylight(-gx / n, -gy / n, 1 / n)


def grow(m, n=1):
    for _ in range(n):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


def calm(v, m):
    """m の中だけで v をならす（3×3 の平均を 2 回）。急な面で 1 画素おきに変わる値をそろえる"""
    for _ in range(2):
        around = lambda a: sum(np.roll(a, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1))
        v = np.where(m, around(np.where(m, v, 0.0)) / np.maximum(around(m.astype(float)), 1), v)
    return v


def tidy(m, keep):
    """1〜2 画素の飛び地と穴、細い舌を消す（7×7 の多数決を 2 回）。keep は残す画素"""
    for _ in range(2):
        n = sum(np.roll(m, (i, j), (0, 1)).astype(int) for i in range(-3, 4) for j in range(-3, 4))
        m = np.where(m, n >= 22, n >= 29) | keep
    # 小さい穴をふさぐ: 絵から 3 画素より離れた所と、そこから 14 画素のうちにつながる所だけを外とみなす
    free, out = ~m, ~grow(m, 3)
    for _ in range(14):
        out = grow(out) & free
    return ~out


def enclosed(m):
    """m に囲まれて、絵の端につながらない所"""
    free = ~m
    out = free.copy()
    out[1:-1, 1:-1] = False
    while True:
        more = grow(out) & free
        if (more == out).all():
            return free & ~out
        out = more


def joined(m, start):
    """m のうち、start につながる所（離れた小さい島を消す）"""
    reach = m & start
    while True:
        more = grow(reach) & m
        if (more == reach).all():
            return reach
        reach = more


class Paint:
    """平らな所の色（0〜255）の模様。sheet は描いた坑口のシート（土の色を取る）、ground は texture-climate の絵"""

    def __init__(self, sheet, ground, at, end):
        self.tiles = {k: (ground[:256, c * 256:c * 256 + 256] >> 3) * 8.0 + 4 for k, c in CLIMATE.items()}  # 本体と同じ 8 段きざみ
        cells, masks = [], []
        for face in ("n", "s") if end == "m" else DIRS:  # 並べた真ん中の口の上の面から、笠石のきわを除いて集める。真ん中の口が無ければ、1 本の口の 4 つの向きで補い合う
            s, t = along(face, *point(TOP + 0.08))
            cell = take(sheet, at(face, end, 0, 1))
            area = (s > DEEP + 0.55) & (s < 9.9) & (abs(t) < (5.02 if end == "m" else 4.4)) & solid(cell)
            whole, inside = np.zeros((CELL, CELL, 3)), np.zeros((CELL, CELL), bool)
            whole[WINDOW], inside[WINDOW] = cell, area
            cells.append(whole[64:320, 128:384])
            masks.append(inside[64:320, 128:384])
        soil = lattice(cells, masks)
        mean = soil.mean((0, 1))
        self.tiles["soil"] = mean * (0.98, 0.93, 0.86) + 0.8 * (soil - mean)  # 灰色の斑をおさえて、草の黄土色に寄せる
        # 枯れ草: 温帯の草の模様の明暗だけを使い、色は黄土色の濃淡にする（緑を残すと、砂漠で浮く）
        light = self.tiles["temperate"] @ (0.30, 0.59, 0.11)
        light = (light / light.mean())[..., None]
        self.tiles["dry"] = np.array((153, 132, 93)) * light ** 0.9
        self.tiles["deep"] = np.array((141, 121, 84)) * light

    def __call__(self, kind):
        """升に置いた模様（256 の地面の升は (128, 64) から）"""
        return self.tiles[kind][(ROW - 64).astype(int) % 256, (COL - 128).astype(int) % 256]

    def snow(self, shade):
        """雪の地面に、本体と同じ計算（8 段きざみの色 × 光 ÷ 16 の切り捨て）で明るさを掛ける。裾が、本体の描く坂の雪とつながる"""
        steps = self("arctic") // 8
        return np.clip(np.floor(steps * np.asarray(shade)[..., None] + 1e-6), 0, 31) * 8 + 4

    def earth(self, x, y, bare, fringe):
        """土に、濃淡 2 色の枯れ草を株のまとまりで混ぜる。bare は土を残す度合い、fringe は草の度合い（0〜1）。
        混ぜ目は半透明にせず、画素ごとにどれかにする"""
        grain = 0.5 * field(x, y, 47, 91) + 0.5 * field(x, y, 97, 92)
        clump = 0.6 * field(x, y, 8, 51) + 0.4 * field(x, y, 21, 52)
        cover = np.clip(0.30 + 1.5 * (clump - 0.42) + 0.6 * fringe - 0.35 * bare, 0, 1)
        deep = np.clip(0.5 + 2.2 * (0.6 * field(x, y, 10, 53) + 0.4 * field(x, y, 27, 54) - 0.5), 0, 1)
        blade = 0.5 * field(x, y, 61, 55) + 0.5 * field(x, y, 113, 56)
        herb = np.where((blade < 0.2 + 0.6 * deep)[..., None], self("deep"), self("dry"))
        return np.where((grain < 0.2 + 0.6 * cover)[..., None], herb, self("soil"))


# ---------------------------------------------------------------- 1 升
def take(sheet, at):
    """升 at（行, 列）の WINDOW の範囲（写しではない）"""
    r, c = at
    return sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL][WINDOW]


def solid(cell):
    return (cell != CLEAR).any(-1)


class Mouth:
    """1 つの向き × 端の口。parts は ami_way_mound_parts の書いた素材、drawn は描いた手前の絵のある画素
    （夏と雪のどちらか。雪の絵だけ縁に数画素多い所も塗り替える）"""

    def __init__(self, face, shape, parts, drawn):
        self.face, self.shape = face, shape
        self.opened = tuple(int(v) for v in parts["opened"])
        self.parts = parts
        x, y, z = (parts["box"][..., i].astype(float) for i in range(3))
        s, t = along(face, x, y)
        body = parts["box"][..., 3] > 0.5
        side, joint = np.zeros_like(body), np.zeros_like(body)
        for u in (1, -1):
            if u not in self.opened:
                side |= t * u > 4.97
            else:  # 隣との境の切り口（屋根の厚み）。描いた絵では、隣の上の面の続きが写る
                joint |= (t * u > 4.97) & (z > 3.0)
        self.front = body & (s < 0.06) & (z < TOP + 0.10)  # 口の面
        side = body & side & (z < TOP - 0.02) & ~self.front
        top = ((body & ((z > TOP - 0.02) | (s > 9.97) | joint)) | (drawn & ~body)) & ~self.front & ~side
        self.outer = top | side | self.front  # 塗り替えてよい画素（穴の中と線路は入らない）
        if face in SEEN:  # 手前の絵で必ず隠す画素
            self.need = hidden(face, shape) & drawn & self.outer
        else:  # 描いた手前の絵が隠している、車両の届く画素
            self.need = (vehicle(face, shape, 0.0, RUN) > 0) & drawn
        self.bare = unground(face) & self.outer  # 地面が無いことがあるので、必ず塗る
        self.lane = vehicle(face, shape, -TILE / 2, TILE)  # 奥と手前に分けるときの車両の空間（AMI の _split_portal と同じ）
        self._lay()

    def _lay(self):
        """画素ごとに、壁か土か（どちらでもない所は坂の地面が見える）と、その点の座標・光"""
        face, shape, opened = self.face, self.shape, self.opened
        pos = self.parts["wall_pos"].astype(float)
        self.wx, self.wy, self.wz = pos[..., 0], pos[..., 1], pos[..., 2]
        self.ws, self.wt = along(face, self.wx, self.wy)
        z = hit(face, shape, opened)
        hill = np.isfinite(z)
        self.wall = (pos[..., 3] > 0.5) & (self.parts["wall"][..., 3] > 0.35) & ~(hill & (z > self.wz + 0.01))
        hill &= ~self.wall
        # 土の無い所は、坂の面で位置を決める（車両を隠すために塗る所の模様と光に使う）
        (sa, _), (sb, _) = along(face, *point(0.0)), along(face, *point(1.0))
        k = TOP / TILE
        self.z = np.where(hill, z, k * sa / (1 - k * (sb - sa)))
        self.x, self.y = point(self.z)
        s, t = self.s, self.t = along(face, self.x, self.y)
        self.rag = ragged(self.x, self.y)
        if face in SEEN:
            self._bank()
        else:
            self._mound(hill)
        # 手前を向く口は、広い範囲の傾きで光を決める（壁のすぐ後ろの盛りが、急な明暗の帯に見えないように）
        self.shade = relief(lambda a, b: shape.height(*along(face, a, b), a, b, opened, face in SEEN), self.x, self.y, 0.9 if face in SEEN else 0.06)
        self.shade = calm(self.shade, hill | self.earth)
        dx, dy = DIRS[face]
        n = np.hypot(TILE, TOP)
        self.ground = float(daylight(-dx * TOP / n, -dy * TOP / n, TILE / n))  # 下の坂の光
        if face in SEEN:  # 低い盛りの明暗は、下の坂の光へ半分ほど寄せる（日陰の坂で、壁のきわだけが明るい帯にならないように）
            self.shade = self.ground + 0.55 * (self.shade - self.ground)

    def _blades(self, tries, least, step):
        """土の裾から、草の葉先を縦に出して、輪郭をほぐした形（夏だけに使う）"""
        blades, tall = self.earth, field(self.x, self.y, 83, 96)
        for i in range(tries):
            blades = blades | ((np.roll(blades, -1, 0) | np.roll(blades, 1, 0)) & (tall > least + step * i))
        return blades

    def _bank(self):
        """手前を向く口の土の範囲: 車両を隠す帯を含む、坂の上の端まで続く斜面。両脇だけを不ぞろいにする"""
        s, t = self.s, self.t
        half = self.shape.half(s) + 0.9 * self.rag + 0.9 * (field(self.x, self.y, 5, 61) - 0.5)
        inside, edge = (s > 0) & (s < TILE + 0.08), np.full_like(s, BEYOND)  # edge: 裾から内側への距離
        for u in (1, -1):
            inside &= t * u < (BEYOND if u in self.opened else TILE / 2)
            if u not in self.opened:
                edge = np.minimum(edge, half - t * u)
        area = tidy(inside & (edge > 0) & self.outer, self.wall | self.need)
        self.earth = joined((area | self.need) & self.outer & ~self.wall, self.need | grow(self.wall))
        tufts = (edge > -0.9) & (field(self.x, self.y, 53, 57) > 0.66 - 0.22 * edge)  # 裾の外に、草の株をまばらに散らす
        grass = (self._blades(3, 0.48, 0.10) | tufts) & inside & self.outer & ~self.wall & ~grow(self.wall, 2) | self.earth
        # 葉先と草の株に囲まれた小さい穴をふさぐ: 切れ込みを狭めてから、外につながらない所を埋める（並べた口でも隙間を残さない）
        grass |= ~grow(~grow(grass)) & self.outer & ~self.wall
        self.grass = grass | enclosed(grass | self.wall) & self.outer
        self.soft = np.clip(edge, 0, 3) * 0.9
        self.thick = self.blend = ease(edge, 0, 1.6)

    def _mound(self, hill):
        """奥を向く口の土の範囲: 盛りの厚みのある所。薄い裾から不ぞろいに抜ける"""
        s, t, opened = self.s, self.t, self.opened
        soft = self.shape.height(s, t, self.x, self.y, opened) - slope(s) + 0.55 * self.rag
        for u in (1, -1):  # 両脇の端は、奥ほど細くなるように削る
            if u not in opened:
                soft = soft - 0.45 * ease(t * u, 3.4, 4.9) * ease(s, 3.0, 7.0)
        # 上の平地が手前に来るので、平地の縁まで土を続ける（坂の地面が細い線で残らないように）
        mid = np.all([t * u < 3.0 for u in (1, -1) if u not in opened], axis=0)
        self.soft = soft = np.where((s > 8.7) & mid, np.maximum(soft, 0.3), soft)
        earth = tidy(hill & (soft > 0.16), self.wall)
        lost = (self.need | self.bare) & self.outer & ~self.wall & ~earth
        spread = lost
        for i in range(3):  # 車両を隠すために塗る所は、不ぞろいに広げて裾になじませる
            spread = grow(spread)
            lost = lost | (spread & (self.rag > -0.55 + 0.5 * i))
        self.earth = joined(tidy(earth | lost, self.wall | self.need | self.bare) & self.outer & ~self.wall, self.need | self.bare | grow(self.wall))
        blades = self._blades(2, 0.52, 0.12)
        for _ in range(2):  # 葉先に囲まれた 1 画素の穴をふさぐ
            blades = blades | (sum(np.roll(blades, d, a).astype(int) for a in (0, 1) for d in (1, -1)) >= 3)
        self.grass = blades & self.outer & ~self.wall & ~grow(self.wall, 2) | self.earth
        self.thick = calm(ease(soft, 0.16, 1.5), hill | self.earth)
        # 雪は、下の縁から 8 画素のうちも下の坂の光に寄せる（急な脇で、裾が線や櫛の歯に見えないように）
        body, depth = self.earth | self.wall, np.zeros_like(COL)
        for _ in range(8):
            body = body & np.all([np.roll(body, (-1, i), (0, 1)) for i in (-1, 0, 1)], axis=0)
            depth += body
        self.blend = self.thick * ease(depth, 0, 8)

    def color(self, paint, snow, now):
        """(色, 元の画素のままにする所)。now は描いた奥の絵"""
        face, shape, opened, s, t, x, y = self.face, self.shape, self.opened, self.s, self.t, self.x, self.y
        # 薄い裾の光は、下の坂の光に寄せる（雪は地面と同じ模様なので、裾の境が消える）
        base = self.ground if snow else 0.5 * (self.ground + 1)
        shade = base + (self.shade - base) * (self.blend if snow else 0.4 + 0.6 * self.thick)
        # 壁の後ろのきわは、わずかに暗い
        shade = shade * (1 - 0.12 * (1 - ease(s, DEEP, 1.3)) * (self.z < shape.wall_top(t, opened) + 0.1))
        near = 1 - ease(s + 0.5 * self.rag, 0.5, 1.5)
        fringe = np.maximum(1 - ease(self.soft, 0.35, 2.3), 0.75 * near)
        fringe = np.maximum(fringe, 0.60 * ease(field(x, y, 9, 95), 0.48, 0.75))  # 上にも枯れ草をまばらに
        fringe = np.maximum(fringe, 0.70 * ease(1 - shade, 0.10, 0.26))  # 日陰の面は草を多くして、土の暗い塊に見せない
        bare = np.maximum(0.5 * near, 0.8 * ease(field(x, y, 19, 94), 0.62, 0.8))
        if snow:
            earth = paint.snow(shade)
        else:
            shade = 1 + np.where(shade < 1, 0.86, 0.8) * (shade - 1)
            shade = shade * (0.95 + 0.12 * field(x, y, 15, 93))
            earth = paint.earth(x, y, bare, fringe) * shade[..., None]
        wall = greys.level_steps(np.clip(self.parts["wall_snow" if snow else "wall"][..., :3] * 255 + 0.5, 0, 255).astype(np.uint8))
        out = np.where(self.wall[..., None], wall, earth)
        edge = shape.wall_top(self.wt, opened)
        same = self.wall & self.front & (self.wz < edge - COPING - 0.10)  # 正面の壁の、笠石より下
        out = np.where((same & solid(now))[..., None], now, out)
        # 笠石の平らな所に、後ろから草（雪）がまばらにかぶる
        spill = self.wall & (edge > TOP - 0.01) & (self.ws > 0.02) & (self.wz > edge - 0.05)
        spill &= ragged(self.wx, self.wy) + 1.6 * (self.ws - DEEP) > -0.02
        one = np.ones_like(s)
        cover = paint.snow(one) if snow else paint.earth(self.wx, self.wy, 0.3 * one, one)
        out = np.where(spill[..., None], cover, out)
        if face not in SEEN:  # 笠石の裏の角は、壁の裏の暗い色がまじって点の線になるので、すぐ下の土（雪）の色で覆う
            corner = self.wall & (edge > TOP - 0.01) & (self.wz > TOP - 0.4) & np.roll(self.earth, -1, 0)
            out, same = np.where(corner[..., None], np.roll(earth, -1, 0), out), same & ~corner
        return out, same

    def put(self, cell, color, same, snow, front):
        """描いた升 cell（書き換える）の、外の面を塗り替える。front は手前の絵（車両より奥になる画素は塗らない。
        ただし手前を向く口の土は、坂の面の上に出る車両を隠すので必ず入れる）"""
        swap = solid(cell) & self.outer & ~same
        shown = swap & (self.wall | (self.earth if snow else self.grass))
        if front and self.face in SEEN:
            shown &= ~self.wall | self.need | self.bare | (self.lane <= self.wz + 0.02)
        elif front:
            shown &= (self.lane <= np.where(self.wall, self.wz, self.z) + 0.02) | self.bare
        cell[swap] = CLEAR
        rgb = greys.level_steps(np.clip(color, 0, 255).astype(np.uint8))[shown].astype(int)
        for _ in range(2):  # 本体が読み替える色は、青を 1 だけ外す（見える色は同じ）
            code = rgb[..., 0] << 16 | rgb[..., 1] << 8 | rgb[..., 2]
            rgb[..., 2] ^= np.isin(code, list(SPECIAL))
        cell[shown] = rgb


def apply(sheet, ground, folder, at, ends):
    """坑口のシート（RGB の配列）を塗り替えた配列を返す。ground は texture-climate.png の RGB、folder は素材の置き場、
    at(向き, 端, 季節, 0 奥・1 手前) はシートの (行, 列)、ends は端の添字の並び"""
    with open(os.path.join(folder, "shape.json"), encoding="utf-8") as f:
        shape = Shape(**json.load(f))
    out = sheet.copy()
    paint = Paint(sheet, ground, at, "m" if "m" in ends else "")
    for face in DIRS:
        for end in ends:
            with np.load(os.path.join(folder, f"{face}{end}.npz")) as f:
                mouth = Mouth(face, shape, {k: f[k] if k == "opened" else f[k][WINDOW] for k in f.files},
                              solid(take(sheet, at(face, end, 0, 1))) | solid(take(sheet, at(face, end, 1, 1))))
            for season in (0, 1):
                back, front = (at(face, end, season, k) for k in (0, 1))
                color, same = mouth.color(paint, bool(season), take(sheet, back))
                mouth.put(take(out, back), color, same, bool(season), False)
                mouth.put(take(out, front), color, same, bool(season), True)
    return out
