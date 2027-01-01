"""坑口の上を、草の盛りかコンクリートの覆いにする（#1353・#1420・#1615）。numpy だけ（Blender の中からは形だけを読む）。MIT License。

描いた坑口のシート（箱の形）の、上の面・側面・壁の上の端を、正面の低い壁と、坂へ続く土かコンクリートに塗り替える。
- 口の中・線路・正面の壁の下の方は、描いた画素のまま。新しく塗るのは今の外形の内側だけ
- 上の面は壁の上の縁の高さのまま奥へ続け、へこんで見えないようにする（#1615）。草地（低規格）は枠の高さまで満たした盛り（Shape・Mouth）、
  コンクリート（中〜高規格）は平らな覆い板と笠石・換気口・まっすぐな擁壁（Slab・Concrete）
- 手前を向く口（n・w）は、坂の下を通る車両（hidden）を隠すため、坂の上の端まで手前の絵に必ず入れる。坂の上の端の直線もこのため
- 草地の色と雪の色は、画面の位置で決まる模様（雪は地面の絵、草と土は描いた坑口の上の面の明暗と温帯の草の模様）に、形の向きから出した明るさを掛ける
- 草地の雪は、下の坂の雪の明るさを基準にした段（上の面・横の斜面）と、積もった端の影と明るい縁で描く。ぼかさない（#1723）
- 両脇の裾は不ぞろいに抜いて、本体が描く坂の地面を見せる。ただし本体が地面を切り抜くことのある所（unground）は抜かない
way.json の "mound"（"grass" か "concrete"）がある坑口だけに使う。素材（壁の色と座標）は ami_way_mound_parts.py が描く。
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
ROAD_BORE = 4.66  # 道路の口の穴の半幅（コンクリートの覆いの幅を決める）
RUN = 8.8      # 奥を向く口の升で、車両が届く奥行き
FAR = 16.0     # 手前を向く口で車両を隠す奥行き（口の面から。坂の上の端より先は、奥の升の地面が隠す）
CELL = 512
CLEAR = (231, 255, 255)
DIRS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}  # 口の向き（dat のキー）→ 高い側
SEEN = "nw"    # 口の面が手前を向く口
VISIBLE = {"n": -1, "s": 1, "e": -1, "w": 1}  # 画面に見える側面の、横の座標の符号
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

    def height(self, s, t, x, y, opened=()):
        """土の面の高さ。壁の上の縁の高さまで満たして奥へ沈まず、両脇は坂の面へ落ち、奥は坂の面（と上の平地）につながる"""
        s, t = np.asarray(s, float), np.asarray(t, float)
        bend = 0.75 * (field(x, y, 5, 81) - 0.5) + 0.45 * (field(x, y, 11, 82) - 0.5)
        k, back = np.ones_like(t), np.ones_like(t)
        for u in (1, -1):
            if u not in opened:
                k = k * (1 - ease(t * u + bend, self.wing - 0.7, 5.15))
                back = back * (1 - ease(t * u + 0.5 * bend, 3.9, 4.98))
        base = slope(s)
        above = (TOP - 0.02 - 0.07 * field(x, y, 7, 83) * ease(s, 0.6, 2.4) - base) * k
        fill = np.maximum(self.wall_top(t, opened) - 0.03 - base, 0) * back
        mix = ease(s, 0.5, 3.4)  # 壁の裏の土が、山の形へ移る奥行き
        return base + fill * (1 - mix) + above * mix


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
    grid = shape.height(ss, tt, *world(face, ss, tt), opened)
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


def joined(m, start):
    """m のうち、start につながる所（離れた小さい島を消す）"""
    reach = m & start
    while True:
        more = grow(reach) & m
        if (more == reach).all():
            return reach
        reach = more


class Paint:
    """平らな所の色（0〜255）の模様。sheet は描いた坑口のシート（土の模様の明暗を取る）、ground は texture-climate の絵"""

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
        # くすんだ黄緑の草（#1615）。雪でない絵は全部の気候で 1 枚なので、濃い緑にはしない（砂漠と岩で緑の塊になる。#1353）。
        # 土の模様は明暗だけ残す
        self.tiles["soil"] = np.array((138, 130, 84)) + 0.64 * (soil - soil.mean((0, 1)))
        # 草: 温帯の草の模様の明暗だけを使い、色は黄緑の濃淡にする
        light = self.tiles["temperate"] @ (0.30, 0.59, 0.11)
        light = (light / light.mean())[..., None]
        self.tiles["dry"] = np.array((128, 132, 78)) * light ** 0.9
        self.tiles["deep"] = np.array((106, 116, 66)) * light

    def __call__(self, kind):
        """升に置いた模様（256 の地面の升は (128, 64) から）"""
        return self.tiles[kind][(ROW - 64).astype(int) % 256, (COL - 128).astype(int) % 256]

    def snow(self, shade):
        """雪の地面に、本体と同じ計算（8 段きざみの色 × 光 ÷ 16 の切り捨て）で明るさを掛ける。同じ明るさなら、本体の描く坂の雪と同じ色になる"""
        steps = self("arctic") // 8
        return np.clip(np.floor(steps * np.asarray(shade)[..., None] + 1e-6), 0, 31) * 8 + 4

    def earth(self, x, y, bare, fringe):
        """土に、濃淡 2 色の草を株のまとまりで混ぜる。bare は土を残す度合い、fringe は草の度合い（0〜1）。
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
        self._mound(hill)
        seen = face in SEEN
        # 手前を向く口は、やや広い範囲の傾きで光を決める（壁のすぐ後ろが、急な明暗の帯に見えないように）
        self.shade = relief(lambda a, b: shape.height(*along(face, a, b), a, b, opened), self.x, self.y, 0.35 if seen else 0.06)
        self.shade = calm(self.shade, self.earth if seen else hill | self.earth)
        dx, dy = DIRS[face]
        n = np.hypot(TILE, TOP)
        self.ground = float(daylight(-dx * TOP / n, -dy * TOP / n, TILE / n))  # 下の坂の光
        if seen:  # 盛りの丸みが分かる程度に、下の坂の光へ少し寄せる
            self.shade = self.ground + 0.85 * (self.shade - self.ground)

    def _blades(self, tries, least, step):
        """土の裾から、草の葉先を縦に出して、輪郭をほぐした形（夏だけに使う）"""
        blades, tall = self.earth, field(self.x, self.y, 83, 96)
        for i in range(tries):
            blades = blades | ((np.roll(blades, -1, 0) | np.roll(blades, 1, 0)) & (tall > least + step * i))
        return blades

    def _tufts(self, hill):
        """見える側の裾の、抜いた所に散らす草の株（夏だけ）。隣が崖のとき、明るい坂の地面が三角の斑点に見えないように（#1697）"""
        u = VISIBLE[self.face]
        if u in self.opened:
            return np.zeros_like(hill)
        grain = 0.5 * field(self.x, self.y, 31, 121) + 0.5 * field(self.x, self.y, 67, 122)
        near = ease(self.t * u, 3.4, 4.6) * (1 - ease(self.s, 5.0, 8.0))
        return hill & (near > 0.1) & (grain < 0.25 + 0.4 * near)

    def _mound(self, hill):
        """土の範囲: 盛りの厚みのある所。薄い裾から不ぞろいに抜ける"""
        s, t, opened = self.s, self.t, self.opened
        soft = self.shape.height(s, t, self.x, self.y, opened) - slope(s) + 0.55 * self.rag
        for u in (1, -1):  # 両脇の端は、奥ほど細くなるように削る
            if u not in opened:
                soft = soft - 0.45 * ease(t * u, 3.4, 4.9) * ease(s, 3.0, 7.0)
        # 上の平地が手前に来るので、平地の縁まで土を続ける（坂の地面が細い線で残らないように）。升の角まで埋めないと、
        # 別の種類の口を隣に置いたとき、奥の角に暗い坂の地面が三角に残る（#1615）
        self.soft = soft = np.where(s > 8.7 + 0.5 * ease(np.abs(t), 3.0, 5.0), np.maximum(soft, 0.3), soft)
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
        self.grass |= self._tufts(hill) & self.outer & ~self.wall & ~grow(self.wall, 2)
        # 株の間に閉じた 1 画素単位の穴が残ると、並べた口に隙間が見えるので、外につながらない所はふさぐ
        clear = ~(self.grass | self.wall)
        edge = np.zeros_like(clear)
        edge[0], edge[-1], edge[:, 0], edge[:, -1] = True, True, True, True
        self.grass |= clear & ~joined(clear, edge) & self.outer
        self.thick = calm(ease(soft, 0.16, 1.5), hill | self.earth)

    def _edge(self):
        """雪の盛りの縁からの画素数（0〜12）。下向きの縁（地面に付く所）と、坂の上の端の先・隣の口との境には、縁を付けない（#1723）"""
        inside = (self.earth | self.wall) | (self.s > 9.0)
        for u in self.opened:
            inside |= self.t * u > 4.6
        dist = np.zeros_like(COL)
        for _ in range(12):  # 下の画素は見ないで削る
            inside = inside & np.roll(inside, 1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1)
            dist += inside
        return dist

    def _snow(self, paint):
        """雪の盛り。本体が同じ明るさの面に使う雪の色の段で塗る（色味を坂とそろえる。#1723）:
        上の面は坂より平らな雪に 2/16 寄せ、横の斜面は側ごとに坂の段の ±1/16。縁は、外に影、内に少し明るい帯（雪の積もった端）。
        帯は坂の段の 1.2 倍で、平らな雪の明るさ程度（17/16）まで。明るい向きの坂では上の面より暗い（白い線に見えないように）"""
        s, t = self.s, self.t
        level = round(self.ground * 16)  # 下の坂の明るさ（2 段の坂は 12 か 20。平らは 16）
        tone = lambda k: paint.snow(np.full_like(s, k / 16))
        faces = np.full_like(s, level + 2 * np.sign(16 - level))
        for u in (1, -1):
            if u not in self.opened:
                side = t * u > self.shape.wing - 0.5 + 0.05 * self.rag
                part = side & self.earth
                lit = part.any() and np.median(self.shade[part]) > self.ground + 0.05
                faces = np.where(side, level + (1 if lit else -1), faces)
        out = paint.snow(faces / 16)
        dist = self._edge()
        k = dist + field(self.x, self.y, 41, 111) * 3 - 1.5  # 縁の幅の揺れ
        edge = self.earth & (s <= 9.0) & (dist < 12)
        if self.face not in SEEN:  # 画面で北・西を向く口の地面に付く下の縁は、線なしで坂につなげる（下に外がある画素は縁にしない）
            body = self.earth | self.wall
            for i in range(1, 13):
                edge &= np.roll(body, -i, 0)
        out = np.where((edge & (k < 7.5))[..., None], tone(min(level * 1.2, 17.0)), out)
        # 縁の影は、下の坂が日陰なら 1 段だけ暗くする。3 段暗いと、濃い灰色の線に見える（#1697）
        self.rim = edge & (k < 2.5)  # 縁の影（テストが見る）
        return np.where(self.rim[..., None], tone(level * 0.76 if level >= 16 else level - 1), out)

    def color(self, paint, snow, now):
        """(色, 元の画素のままにする所)。now は描いた奥の絵"""
        face, shape, opened, s, t, x, y = self.face, self.shape, self.opened, self.s, self.t, self.x, self.y
        # 草地の夏は、薄い裾の光を下の坂の光に寄せる
        base = 0.5 * (self.ground + 1)
        shade = base + (self.shade - base) * (0.4 + 0.6 * self.thick)
        # 壁の後ろのきわは、わずかに暗い
        shade = shade * (1 - 0.12 * (1 - ease(s, DEEP, 1.3)) * (self.z < shape.wall_top(t, opened) + 0.1))
        near = 1 - ease(s + 0.5 * self.rag, 0.5, 1.5)
        fringe = np.maximum(1 - ease(self.soft, 0.35, 2.3), 0.75 * near)
        fringe = np.maximum(fringe, 0.60 * ease(field(x, y, 9, 95), 0.48, 0.75))  # 上にも草をまばらに
        fringe = np.maximum(fringe, 0.70 * ease(1 - shade, 0.10, 0.26))  # 日陰の面は草を多くして、土の暗い塊に見せない
        bare = np.maximum(0.5 * near, 0.8 * ease(field(x, y, 19, 94), 0.62, 0.8))
        if snow:
            earth = self._snow(paint)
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


# ---------------------------------------------------------------- コンクリートの覆い（中〜高規格。#1615）
class Slab(Shape):
    """平らな覆い板。両脇の縁は、正面の壁の袖と同じ形に面を取り、側面はまっすぐな擁壁。穴の狭い口（線路など）も、道路の口と同じ幅にする
    （袖が長く下がると、覆いの両脇が大きな斜面になる。#1615）"""

    @classmethod
    def around(cls, bore_half, car_half, car_tall):
        return super().around(max(bore_half, ROAD_BORE), car_half, car_tall)

    def top(self, s, t, opened=()):
        """覆いの上の面の高さ。正面の壁の面取りは奥へまっすぐ戻して、坂の上の端の角でぴったり合わせる
        （面取りを奥まで続けると、坂の地面が覆いの角の手前で上の面に達し、雪で三角に食い込んで見える。#1615）"""
        wall = self.wall_top(t, opened)
        return wall + (TOP - wall) * np.clip((np.asarray(s, float) - DEEP) / (TILE - DEEP), 0, 1)

    def height(self, s, t, x, y, opened=()):
        return np.maximum(self.top(s, t, opened), slope(s))


def light(nx, ny, nz):
    """コンクリートの明るさ。描いた壁を測った値（上の面 180・左下を向く面 150・右下を向く面 100）を通る"""
    v = 60 + 40 * np.maximum(nx, 0) + 90 * np.maximum(-ny, 0) + 120 * np.maximum(nz, 0)
    return np.where(v > 180, 180 + 0.4 * (v - 180), v)  # 日なたへ傾いた縁だけが白く光らないように


def line(v, gap, start, width=0.09):
    """gap おきの目地の濃さ（0〜1）"""
    d = np.abs((np.asarray(v) - start + gap / 2) % gap - gap / 2)
    return np.clip(1.4 * (1 - d / width), 0, 1)


class Concrete(Mouth):
    def _lay(self):
        face, shape, opened = self.face, self.shape, self.opened
        pos = self.parts["wall_pos"].astype(float)
        self.wx, self.wy, self.wz = pos[..., 0], pos[..., 1], pos[..., 2]
        self.ws, self.wt = along(face, self.wx, self.wy)
        z = hit(face, shape, opened)
        # まっすぐな側面（見える側だけ）
        (sa, ta), (sb, tb) = along(face, *point(0.0)), along(face, *point(1.0))
        u, k = VISIBLE[face], TOP / TILE
        zs = (u * TILE / 2 - ta) / (tb - ta)
        ss = sa + (sb - sa) * zs
        self.side = (np.isnan(z) | (z < zs + 0.10)) & (ss < TILE) & (u not in opened) & (ss > DEEP * 0.5) & (zs > slope(ss) - 0.09) & (zs < shape.top(ss, u * TILE / 2, opened) + 0.03)
        z = np.where(self.side, zs, z)
        found = np.isfinite(z)
        self.wall = (pos[..., 3] > 0.5) & (self.parts["wall"][..., 3] > 0.35) & ~(found & (z > self.wz + 0.04))
        self.z = np.where(found, z, k * sa / (1 - k * (sb - sa)))
        self.x, self.y = point(self.z)
        s, t = self.s, self.t = along(face, self.x, self.y)
        self.rag = ragged(self.x, self.y)
        top = shape.top(s, t, opened)
        self.apron = found & ~self.side & (top <= slope(s) + 0.02) & ((s < TILE - 0.1) | (top < TOP - 0.15))  # 擁壁の足元の、坂に沿う犬走り
        keep = (t * u > 0) & (s > 8.3) | self.need | self.bare  # 向こう側の犬走りは、要る所だけ（地面を見せる）
        self.body = body = found & (~self.apron | keep) & self.outer & ~self.wall
        lost = spread = (self.need | self.bare) & self.outer & ~self.wall & ~body
        for i in range(2):  # 覆いの外で必ず塗る所は、土にして裾を不ぞろいに広げる
            spread = grow(spread)
            lost = lost | (spread & (self.rag > -0.4 + 0.5 * i))
        rest = self.outer & ~self.wall & ~body
        self.lost = lost & rest | rest & (s > 9.5) & np.roll(body, -1, 0)  # 奥の縁に 1 画素おきに残る隙間も塞ぐ（坂の光が点線に見える）
        self.earth = self.grass = body | self.lost
        dx, dy = DIRS[face]
        n = np.hypot(TILE, TOP)
        self.ground = float(daylight(-dx * TOP / n, -dy * TOP / n, TILE / n))

    def _tone(self):
        """(コンクリートの明るさ, 上を向く度合い nz)"""
        shape, s, t, z, x, y = self.shape, self.s, self.t, self.z, self.x, self.y
        dx, dy = DIRS[self.face]
        e = 0.03
        q = np.where(t < 0, -1.0, 1.0)
        # 傾きは外側の折れ線で測る（折れ目をまたいで測ると、間の向きが光って点線になる）
        g = (shape.top(s, t + 2 * e * q, self.opened) - shape.top(s, t, self.opened)) / (2 * e) * q
        n = np.sqrt(1 + g * g)
        u = VISIBLE[self.face]
        nt, nz = np.where(self.side, u, -g / n), np.where(self.side, 0.0, 1 / n)
        v = light(-dy * nt, dx * nt, nz)
        flat = nz > 0.95
        away = np.min([TILE - t * q if q in self.opened else TILE / 2 - t * q for q in (1, -1)], axis=0)  # 脇の縁から内側へ
        grain = 0.5 * field(x, y, 97, 11) + 0.5 * field(x, y, 61, 12) - 0.5
        blot = 0.6 * field(x, y, 6, 13) + 0.4 * field(x, y, 17, 14) - 0.5
        # 上の面: 縁の笠石は明るく、中の床板は一段暗い。床板は 1 枚ごとにわずかに色が違う
        rim = 0.70
        kerb = away < rim + 0.42
        panel = np.random.default_rng(15).random((8, 8))[np.floor(s / 2.5).astype(int) % 8, np.floor((t + 1.25) / 2.5).astype(int) % 4]
        deck = 0.86 + 0.07 * (panel - 0.5) + 0.10 * blot + 0.08 * grain
        deck = deck - 0.11 * np.maximum(line(s, 5.0, 0.0), line(t, 5.0, 0.0))
        groove = np.clip(1.3 * (1 - np.abs(away - rim - 0.50) / 0.11), 0, 1)  # 笠石の内側の溝
        deck = deck - 0.17 * groove
        self.drift = np.where(kerb, 1.05, 1 - 0.10 * (np.abs(away - rim - 0.58) < 0.17))  # 雪の明るさ。縁の笠石の段を残す
        # 換気口の格子（床とそろえた高さ。街の歩道にある物）
        ds, dt = np.abs(s - 2.6), np.abs(np.abs(t) - 2.3)
        deck = np.where((ds < 0.66) & (dt < 1.26), 0.98, deck)
        self.vent = flat & ~self.apron & (ds < 0.50) & (dt < 1.10)  # 暖かい風が出るので、雪が積もらない
        deck = np.where((ds < 0.50) & (dt < 1.10), 0.50 + 0.16 * (np.floor(t / 0.22) % 2), deck)
        curb = 1.0 + 0.05 * grain - 0.12 * line(s, 2.5, 0.0, 0.07)
        top = np.where(kerb, curb, deck)
        # 側面: 縦の目地、上から垂れる水の跡、足元の汚れ、水抜きの穴
        streak = field(s * 1.0, 0 * s, 53, 16) * ease(field(s, 0 * s, 9, 17), 0.35, 0.8)
        lip = shape.top(s, np.full_like(t, u * TILE / 2), self.opened)
        drop = lip - z
        foot = z - slope(s)
        face = 1.0 + 0.06 * grain + 0.06 * blot - 0.16 * line(s, 2.5, 0.0) - 0.20 * streak * (1 - ease(drop, 0.6, 3.2)) - 0.12 * (1 - ease(foot, 0.0, 0.7))
        face = np.where(drop < 0.26, 1.16, face - 0.22 * (np.abs(drop - 0.33) < 0.08))
        hole = (np.abs((s % 2.5) - 1.25) < 0.10) & (np.abs(foot - 0.75) < 0.12) & (drop > 0.8)
        face = np.where(hole, 0.62, face)
        v = v * np.where(flat, top, np.where(nz > 0.5, curb, face))
        v = v * (1 - 0.10 * (1 - ease(s, DEEP, 0.9)) * flat)
        n = np.hypot(TILE, TOP)
        sloped = light(-dx * TOP / n, -dy * TOP / n, TILE / n) * (0.84 + 0.10 * blot + 0.08 * grain - 0.12 * line(s, 2.5, 0.0))
        v, nz = np.where(self.apron, sloped, v), np.where(self.apron, 1.0, nz)
        # 面の境の 1 画素の歯こぼれ・点を、まわりの中央値でならす
        part = self.apron + 8 * self.side
        around = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        border = self.body & np.any([(np.roll(part, d, (0, 1)) != part) & np.roll(self.body, d, (0, 1)) for d in around], axis=0)
        ok = np.stack([np.roll(self.body, d, (0, 1))[border] for d in around])
        smooth = lambda a: np.nanmedian(np.where(ok, np.stack([np.roll(a, d, (0, 1))[border] for d in around]), np.nan), axis=0)
        v, nz = v.copy(), nz.copy()
        v[border], nz[border] = smooth(v), smooth(nz)
        return v, nz

    def color(self, paint, snow, now):
        v, nz = self._tone()
        s, t, x, y = self.s, self.t, self.x, self.y
        out = v[..., None] * (1.0, 1.006, 0.97)
        one = np.ones_like(s)
        if snow:
            white = (nz > 0.5) & ~self.vent
            for q in (1, -1):  # 面を取った縁の外側は、雪が落ちてコンクリートが出る
                if q not in self.opened:
                    white &= (t * q < 4.80 + 0.10 * self.rag) | self.apron
            out = np.where(white[..., None], paint.snow(np.where(self.apron, self.ground, self.drift)), out)
        done = self.body
        for _ in range(4):  # 端に残る細い隙間は、すぐ下のコンクリート（雪）の色で埋める
            fill = self.lost & ~done & np.roll(done, -1, 0)
            out, done = np.where(fill[..., None], np.roll(out, -1, 0), out), done | fill
        g = self.ground
        soil = paint.snow(g * one) if snow else paint.earth(x, y, 0.3 * one, 0.8 * one) * (1 + 0.85 * (g - 1))
        soil = np.where((s > 9.0)[..., None], paint.snow(one) if snow else 172 * np.array((1.0, 1.006, 0.97)), soil)  # 奥の縁は床の続き
        out = np.where((self.lost & ~done)[..., None], soil, out)
        wall = greys.level_steps(np.clip(self.parts["wall_snow" if snow else "wall"][..., :3] * 255 + 0.5, 0, 255).astype(np.uint8))
        edge = self.shape.wall_top(self.wt, self.opened)
        same = self.wall & self.front & (self.wz < edge - COPING - 0.10)
        final = np.where(self.wall[..., None], wall, out)
        final = np.where((same & solid(now))[..., None], now, final)
        if self.face not in SEEN:  # 笠石の裏の角の暗い点の線を、すぐ下の色で覆う（草地と同じ）
            corner = self.wall & (edge > TOP - 0.01) & (self.wz > TOP - 0.4) & np.roll(self.body, -1, 0)
            final, same = np.where(corner[..., None], np.roll(out, -1, 0), final), same & ~corner
        return final, same


COVERS = {"grass": (Shape, Mouth), "concrete": (Slab, Concrete)}  # way.json の mound の値


def apply(sheet, ground, folder, at, ends, cover):
    """坑口のシート（RGB の配列）を cover（COVERS のキー）で塗り替えた配列を返す。ground は texture-climate.png の RGB、folder は素材の置き場、
    at(向き, 端, 季節, 0 奥・1 手前) はシートの (行, 列)、ends は端の添字の並び"""
    with open(os.path.join(folder, "shape.json"), encoding="utf-8") as f:
        shape = COVERS[cover][0](**json.load(f))
    out = sheet.copy()
    paint = Paint(sheet, ground, at, "m" if "m" in ends else "")
    for face in DIRS:
        for end in ends:
            with np.load(os.path.join(folder, f"{face}{end}.npz")) as f:
                mouth = COVERS[cover][1](face, shape, {k: f[k] if k == "opened" else f[k][WINDOW] for k in f.files},
                              solid(take(sheet, at(face, end, 0, 1))) | solid(take(sheet, at(face, end, 1, 1))))
            for season in (0, 1):
                back, front = (at(face, end, season, k) for k in (0, 1))
                color, same = mouth.color(paint, bool(season), take(sheet, back))
                mouth.put(take(out, back), color, same, bool(season), False)
                mouth.put(take(out, front), color, same, bool(season), True)
    return out
