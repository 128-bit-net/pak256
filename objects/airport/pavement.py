"""滑走路・誘導路・エプロンの舗装の質感を描く部品（numpy と Pillow。docs/airport.md の「舗装の絵」・#940）。MIT License。
draw_airport.py・draw_airport_large.py が読む。単独では何も書かない。

- 形（舗装の幅・線・番号・路肩の境）は持たない。描く側の関数 colour(u, v)（升の点の色。舗装の外は None）を呼び、色から材料を決める。
  塗る画素は、画素の中心が舗装の中にある所（draw_airport.py の ground_cell と同じ）。
- 質感は 1 升（26.4m）で一周する面から取る。どの物・どの向きも同じ面の同じ位置を読むので、升の辺で必ずつながる。
- 真っすぐの升は同じ 1 枚が何十升も並ぶ。模様に見えないように、線に沿って一様な物（舗装の帯・タイヤの跡）と細かい粒だけを置き、
  染みや補修のように形の分かる物は置かない。
- 本体は色を 8 段きざみに落とす。灰色は、R と G が必ず同じ段、B はアスファルトが同じ段・コンクリートと路肩が 1 段下になるようにそろえるので、
  明るさの粒がどこで段をまたいでも、赤紫や緑のまだらが出ない。
- 計算は float64 でする（float32 だと、CPU の違いで足す順が変わったときに、丸めた画素が変わりうる）。
座標は draw_airport.py と同じ（u = 東、v = 南。1 升 = 26.4m）。
"""
import functools
import hashlib
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from specialcolors import SPECIAL  # noqa: E402
from ami_way_hooks import grain_table  # noqa: E402

N, E, S, W = 1, 2, 4, 8
M = 26.4                 # 1 升の m
Q = 528                  # 升の細かさ（1 目 = 5cm）
BLOCKS = (8, 4, 1)       # 形を調べるときの目の大きさ（shape）
SS = 4                   # 画面の 1 画素を SS × SS 点で読む
CELL = 256
CLEAR = (231, 255, 255)
SPECIALS = np.array(sorted(SPECIAL))

# 材料の番号（エプロンの目地は pavement.py が引くので、材料はエプロンのまま）
NONE, ASPHALT, SHOULDER, TAXI, APRON, WHITE, YELLOW, RED, BASE = range(9)
C = (np.arange(Q) + 0.5) / Q
V, U = np.meshgrid(C, C, indexing="ij")     # 配列の並びは [v][u]

# ---- 値 ----
# 灰色の明るさは、粒の 1〜3 割が 8 段の境目をまたぐ所に置く（段の真ん中に置くと、ゲームの色では粒が全部消えて平らな面になる）。
TONE = {ASPHALT: 85.6, TAXI: 133.2, APRON: 172.6, SHOULDER: 157.0, BASE: 124.0}
GRAIN, MOTTLE = 2.7, 0.9                    # 細かい粒と、ゆるいむらの強さ（標準偏差）
TAXI_N, APRON_N, LANE_N = 4, 3, 6           # 1 升の目地の数: 誘導路 6.6m・エプロン 8.8m（駅の舗装と同じ）。滑走路の舗装の帯は 4.4m
LANES = np.array([0.24, -0.8, 0.5, 0.5, -0.8, 0.24])   # 舗装の帯ごとの明るさの差（中心線で左右対称。曲がりの升ともつながる）
SEAM, JOINT_TAXI, JOINT_APRON, EDGE = 5.0, 20.0, 24.0, 8.0   # 帯の継ぎ目・目地・外の縁の暗さ
SLAB_TAXI = 0.6
# 使い込みの強さ。(エプロンの全体の暗さ, 板ごとの差, 目地ぎわの汚れ, タイヤの跡)。案 B（#930）の値は (1.4, 1.7, 3.0, 17.0)。
# 全体の暗さは、弱めた差が 8 段きざみの色でも残るように、粒の一部が下の段（168 未満）へ落ちる所まで下げる（1 段の真ん中の 172 だと、全部消えて平らになる）。
# 3 段階を 20 升続けて並べて比べた（docs/records/2026-12-22_airport-pavement-redraw.md）
WORN_STEPS = {"weak": (1.6, 0.57, 1.0, 6.0), "middle": (1.9, 0.72, 1.25, 8.5), "strong": (2.2, 0.85, 1.5, 10.2)}
WORN = WORN_STEPS["strong"]
WHITE_V, YELLOW_RGB, RED_RGB = 228, (232, 194, 50), (216, 52, 42)
SNOW_RGB = (190, 200, 215)                  # 雪の地面（平均 (187, 197, 212)）より少し明るい
# ゲームの色でも残る、画面の 1 画素の粒（#1202）。升の面の粒は、画面へ縮めるときに平均されて消えるので、縮めた後の画素に入れる。
# 明るいコンクリート（緑が 160・168 の段で、青が 1 段下）の画素を、粒で 1 段上下する（それぞれ約 1 割。アスファルトの粒より弱い）。
CONCRETE_CUT = 1.28                          # 1 段上下にする、粒の表（標準偏差 1）の境
CONCRETE_LEVELS, CONCRETE_TOP = (160, 168), 176
FLOOR_AMP = 2.5                              # 大型の格納庫の床の、粒の強さ（明るさ 0〜255 の値）


def grain_at(shape, origin=(0, 0)):
    """shape（高さ, 幅）の画素の、粒の表の値。origin は、どれか 1 つのセルの左上 (x, y)。
    表は升の並び（横 128px・縦 64px ずれ）で同じ値になるので、どの升のセルも、隣の物と同じ粒になる。"""
    table = grain_table()
    y = (np.arange(shape[0]) - origin[1]) % table.shape[0]
    x = (np.arange(shape[1]) - origin[0]) % table.shape[1]
    return table[y[:, None], x[None, :]]


def grain_concrete(rgb, ground=None, origin=(0, 0)):
    """明るいコンクリートの画素に粒を入れた写しを返す（#1202）。rgb は (高さ, 幅, 3) の uint8。ground（真偽）を渡すと、その中だけ。
    3 色を同じだけ動かすので、色みは変わらない。目地・線・雪・建物の色は段が違うので変わらない。"""
    v = rgb.astype(np.int32)
    level = v & ~7
    hit = (level[..., 0] == level[..., 1]) & (level[..., 1] - level[..., 2] == 8) & np.isin(level[..., 1], CONCRETE_LEVELS)
    if ground is not None:
        hit &= ground
    t = grain_at(v.shape[:2], origin)
    step = np.where(t > CONCRETE_CUT, 8, np.where(t < -CONCRETE_CUT, -8, 0))
    step = np.where(level[..., 1] + step > CONCRETE_TOP, 0, step)
    return (v + np.where(hit, step, 0)[..., None]).astype(np.uint8)


def grain_floor(rgb, floor, origin=(0, 0)):
    """格納庫の床（floor の中）の明るさを、粒で段の境をまたがせて、暖かい灰にそろえる（#1202）。灯りの丸い明るみは残り、段の輪郭と
    青みの斑は出ない。"""
    tone = rgb[..., 1].astype(float) + FLOOR_AMP * grain_at(rgb.shape[:2], origin)
    level = (np.clip(np.floor(tone / 8), 2, 30) * 8).astype(np.int32)
    out = rgb.copy()
    out[floor] = (np.stack([level, level, level - 8], -1) + 2)[floor]
    return out


class Look:
    """1 升の絵を決める物。
    colour: (u, v) -> 色か None、classes: 色 -> 材料、ribi: つながる向き、
    axis: 舗装の帯の向き（"ns"・"ew"・"bend"（曲がり。直角に折る）・"arc"（曲がり。弧）・None）、
    under: 線の下の材料、branch: 黄色の線の下の材料（省くと under）、
    rubber: タイヤの跡の (中心線からの位置（升）, 帯の半分の幅（升）, 端の升で消え始める所, 消える所（つながる辺から））、
    guard: 縁の線の外側の幅（升。ここだけを雪にして、線は隠さない）と舗装の半分の幅。"""

    def __init__(self, colour, classes, ribi=0, axis=None, under=ASPHALT, branch=None, rubber=None, guard=None):
        self.colour, self.classes, self.ribi, self.axis = colour, classes, ribi, axis
        self.under, self.branch, self.rubber, self.guard = under, under if branch is None else branch, rubber, guard


# ---------- 形 ----------
def _uneven(grid):
    """まわり 8 つに違う値がある目。"""
    wide = np.pad(grid, 1, "edge")
    out = np.zeros(grid.shape, bool)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            out |= wide[dy:dy + grid.shape[0], dx:dx + grid.shape[1]] != grid
    return out


def shape(look):
    """(升の面 [v][u] の材料の番号, 塗る画素（centres の順の真偽。画素の中心が舗装の中にある所）)。
    粗い目（40cm、20cm）で調べ、まわりが全部同じ所はその材料で埋め、境目のそばだけを細かく調べる。線と印は一番細い物でも幅 60cm なので、
    落とさない（tools/test_pavement.py が、全部の点を調べた物と比べる）。"""
    f, cls = look.colour, look.classes

    def at(u, v):
        c = f(u, v)
        return NONE if c is None else cls[c]

    n = Q // BLOCKS[0]
    grid, mixed = np.zeros((n, n), np.uint8), np.ones((n, n), bool)
    for size, smaller in zip(BLOCKS, BLOCKS[1:]):
        for j, i in zip(*(a.tolist() for a in np.nonzero(mixed))):
            grid[j, i] = at(C[i * size + size // 2], C[j * size + size // 2])
        mixed = _uneven(grid)
        for k in range(len(grid)):           # 升の辺: 端の点も見る（辺に触れる丸みの、細い隙間を落とさない）
            for j, i in ((0, k), (len(grid) - 1, k), (k, 0), (k, len(grid) - 1)):
                y, x = (0 if j == 0 else (j + 1) * size - 1), (0 if i == 0 else (i + 1) * size - 1)
                mixed[j, i] |= at(C[x], C[y]) != grid[j, i]
        k = size // smaller
        grid, mixed = grid.repeat(k, 0).repeat(k, 1), mixed.repeat(k, 0).repeat(k, 1)
    for y, x in zip(*(a.tolist() for a in np.nonzero(mixed))):
        grid[y, x] = at(C[x], C[y])
    near, value = mixed.tolist(), grid.tolist()
    mask = [f(u, v) is not None if near[int(v * Q)][int(u * Q)] else value[int(v * Q)][int(u * Q)] != NONE for _, _, u, v in centres()]
    return grid, np.array(mask)


@functools.lru_cache(maxsize=None)
def centres():
    """升の菱形の中にある画素の (行, 列, u, v)。行は 128 からの数。"""
    out = []
    for y in range(128):
        for x in range(CELL):
            a, b = (x + 0.5 - 128) / 128, (y + 0.5) / 64
            u, v = (b + a) / 2, (b - a) / 2
            if 0 <= u < 1 and 0 <= v < 1:
                out.append((y, x, u, v))
    return tuple(out)


def distance(where, limit):
    """where（真偽の面）の一番近い点までの距離（m）。limit（m）より遠い所は limit。升の外は見ない。"""
    if not where.any():
        return np.full(where.shape, limit, float)
    # 同じ面を何度も調べる（形が同じで向きや種類の違う升）ので、距離の 2 乗を覚えて使い回す
    key = hashlib.sha256(where.tobytes()).digest(), where.shape, limit
    best = _NEAR.get(key)
    if best is None:
        best = _NEAR[key] = _squared(where, int(limit / M * Q) + 1)
    return np.minimum(np.sqrt(best, dtype=float) * M / Q, limit)     # 型を指定しないと、uint16 の根は float32 になる


_NEAR = {}


def _squared(where, n):
    """where の一番近い点までの距離（升の目の数）の 2 乗。n * n より遠い所は n * n（distance の limit を超えるので、どれも同じ）。"""
    far = 10 ** 6
    gap = np.full(where.shape, far)
    for flip in (1, -1):                     # 縦に近い点までの距離
        w = where[::flip]
        last = np.maximum.accumulate(np.where(w, np.arange(Q)[:, None], -far), 0)
        gap = np.minimum(gap, (np.arange(Q)[:, None] - last)[::flip])
    gap = (np.minimum(gap, 2 * Q) ** 2).astype(np.int32)
    best = gap.copy()
    for k in range(1, n + 1):                # 横へ広げる
        if k % 8 == 0 and k * k >= best.max():   # これより先の k は、どの値も下げない
            break
        np.minimum(best[:, k:], gap[:, :-k] + k * k, out=best[:, k:])
        np.minimum(best[:, :-k], gap[:, k:] + k * k, out=best[:, :-k])
    return np.minimum(best, n * n).astype(np.uint16 if n * n < 1 << 16 else np.int32)   # 覚える分を小さくする


# ---------- 1 升で一周する面 ----------
def _band(k, lo, hi):
    g = np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))
    g.flat[0] = 0
    return g


@functools.lru_cache(maxsize=None)
def noise(seed, lo, hi):
    """波長 lo〜hi（m）の雑音。平均 0・標準偏差 1。1 升で一周する。"""
    f = np.fft.fftfreq(Q, M / Q)
    white = np.fft.fft2(np.random.default_rng(seed).standard_normal((Q, Q)))
    out = np.fft.ifft2(white * _band(np.hypot(f[:, None], f[None, :]), lo, hi)).real
    return out / out.std()


@functools.lru_cache(maxsize=None)
def streaks():
    """タイヤの跡の細い筋。中心線からの横の位置だけで変わる（滑走路に沿って一様）。"""
    white = np.fft.fft(np.random.default_rng(31).standard_normal(Q))
    s = np.fft.ifft(white * _band(np.abs(np.fft.fftfreq(Q, M / Q)), 0.25, 2.2)).real
    return s / s.std()


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def across(look):
    """舗装の帯に直交する位置（升）。"""
    r = look.ribi
    if look.axis == "ns":
        return U
    if look.axis == "ew":
        return V
    if look.axis == "arc":                   # 曲がりの内側の角からの距離
        return np.minimum(np.hypot(U - (1.0 if r & E else 0.0), V - (0.0 if r & N else 1.0)), 1 - 0.5 / Q)
    along_v = 0.5 - V if r & N else V - 0.5  # 直角の曲がり: 角の斜めの線で、南北の帯と東西の帯に分ける
    along_u = U - 0.5 if r & E else 0.5 - U
    return np.where(along_v > along_u, U, V)


def grid_lines(n):
    """1 升を n × n に割る目地までの距離（m）。升の辺も目地。"""
    du, dv = (np.abs((t * n + 0.5) % 1 - 0.5) / n * M for t in (U, V))
    return np.minimum(du, dv)


def slabs(n, amount):
    """n × n の板ごとの明るさの差（平均 0）。1 枚だけ目立つ板があると升ごとに並ぶので、同じ差の板を斜めに散らす。"""
    t = np.array({3: (-1.0, 0.3, 0.7), 4: (-1.0, 0.6, -0.4, 0.8)}[n]) * amount
    return t[((U * n).astype(int) + 2 * (V * n).astype(int)) % n]


def rubber(look, c):
    """タイヤの跡の強さ（0〜1）。中心線の両側の 2 本の帯。滑走路の全長で同じ濃さにして、端の升の印の手前で消す。"""
    off, half, near, far = look.rubber
    out = np.exp(-(np.abs(np.abs(c - 0.5) - off) / half) ** 2.4) + 0.30 * np.exp(-(np.abs(c - 0.5) / 0.22) ** 4)
    out = out * np.clip(0.72 + 0.34 * streaks()[(c * Q).astype(int)], 0.1, 1.5) * 0.62
    d = {N: V, S: 1 - V, W: U, E: 1 - U}.get(look.ribi)      # 端の升: つながる辺からの距離
    return out if d is None else out * (1 - smooth(near, far, d))


# ---------- 舗装 ----------
def surface(look, mat):
    """升の (明るさ v, 青の段のずれ k, 地の材料, 外の縁までの距離)。線の白は v に入れ、黄と赤は後で塗る（screen）。"""
    dark, slab, dirt, tyre = WORN
    ground = mat.copy()
    ground[np.isin(mat, (WHITE, RED))] = look.under
    ground[mat == YELLOW] = look.branch
    grain, mottle = noise(1, 0.22, 0.75) * GRAIN, noise(2, 1.2, 6.0) * MOTTLE
    v, k = np.zeros((Q, Q)), np.full((Q, Q), -1.0)

    m = ground == ASPHALT
    if m.any():
        x = TONE[ASPHALT] + grain + mottle
        if look.axis:
            c = across(look)
            seam = np.abs((c * LANE_N + 0.5) % 1 - 0.5) / LANE_N * M
            x = x + LANES[(c * LANE_N).astype(int)] - SEAM * (1 - smooth(0.05, 0.20, seam))
            if look.rubber:
                x = x - tyre * rubber(look, c)
        v[m], k[m] = x[m], 0
    for which, n, depth, step in ((TAXI, TAXI_N, JOINT_TAXI, SLAB_TAXI), (APRON, APRON_N, JOINT_APRON, slab)):
        m = ground == which
        if m.any():
            joint = grid_lines(n)
            x = TONE[which] + grain * 0.8 + mottle + slabs(n, step) - depth * (1 - smooth(0.07, 0.13, joint))
            if which == APRON:               # 目地ぎわの薄い汚れ
                x = x - dark - dirt * (1 - smooth(0.1, 0.9, joint + 0.25 * noise(42, 0.5, 2.5)))
            v[m] = x[m]
    m = ground == SHOULDER                   # 路肩: 目の粗い、明るい舗装。目地は無い
    v[m] = (TONE[SHOULDER] + grain * 1.15 + mottle * 1.1)[m]
    v[ground == BASE] = TONE[BASE]

    edge = distance(mat == NONE, 1.2)        # 外の縁と、路肩の境
    v -= EDGE * (1 - smooth(0.10, 0.34, edge))
    if (ground == SHOULDER).any() and (ground == ASPHALT).any():
        d = distance(ground == ASPHALT, 0.3)
        v -= np.where(ground == SHOULDER, 14 * (1 - smooth(0.06, 0.18, d)), 0)

    m = mat == WHITE
    v[m], k[m] = (WHITE_V + grain * 0.8)[m], 0
    return v, k, ground, edge


def snow(look, mat, ground, edge):
    """除雪した後に残る雪（0〜1）。舗装の外の縁の細い帯と、路肩の外寄り。飛行機の通る面と線には載せない。"""
    rough = 0.80 * noise(61, 1.6, 7.0) + 0.25 * noise(62, 0.6, 2.0)
    s = 1 - smooth(-0.14, 0.14, edge - 0.42 - 0.20 * np.clip(rough, -1.6, 1.6))
    if (ground == SHOULDER).any():           # 路肩: 外へ向かって雪が増える
        x = distance(mat == NONE, 5.2)
        inside = distance(ground == ASPHALT, 1.3)
        t = 1 - smooth(-0.30, 0.30, x - 3.2 - 0.85 * np.clip(rough, -1.8, 1.8))
        s = np.where(ground == SHOULDER, np.maximum(s, t * smooth(0.6, 1.2, inside)), s)
    if look.guard:                           # 小さい滑走路: 縁の線の外側だけを雪にして、線は隠さない
        width, half = look.guard
        side = half - np.abs(across(look) - 0.5)
        s = np.where((side >= 0) & (side < width) & (edge < width * M + 0.1), 1.0, s)
    return np.where(np.isin(mat, (NONE, WHITE, YELLOW, RED)), 0, s)


# ---------- 画面へ ----------
@functools.lru_cache(maxsize=None)
def _points():
    """升の菱形の中の画素（centres の順）ごとの、SS × SS 個の細かい点 → 升の面の [v][u] の番号。"""
    y, x = np.array([p[:2] for p in centres()]).T
    j, i = (t.ravel() for t in np.mgrid[0:SS, 0:SS])
    a = (x[:, None] + (i + 0.5) / SS - 128) / 128
    b = (y[:, None] + (j + 0.5) / SS) / 64
    at = [np.clip(np.floor(t / 2 * Q).astype(np.int64), 0, Q - 1) for t in (b - a, b + a)]
    return at[0] * Q + at[1]


def shrink(f):
    """升の面 [v][u]（か [v][u][色]）を、画面の画素（centres の順）ごとの合計にする。"""
    return f.reshape(Q * Q, *f.shape[2:])[_points()].sum(1)


def finish(rgb, mask):
    """画素（centres の順）の色と、塗る画素（同じ順の真偽） → 256 のセル（RGB。外は透明色）。特別な色は青を 1 ずらす（specialcolors.safe と同じ）。"""
    c = np.clip(np.rint(rgb + 1e-6), 0, 255).astype(np.int64)
    hit = np.isin(c[..., 0] << 16 | c[..., 1] << 8 | c[..., 2], SPECIALS)
    c[..., 2] += np.where(hit, np.where(c[..., 2] < 255, 1, -1), 0)
    out = np.empty((CELL, CELL, 3), np.uint8)
    out[:] = CLEAR
    y, x = np.array([p[:2] for p in centres()])[mask].T
    out[128 + y, x] = c[mask]
    return Image.fromarray(out)


def screen(v, k, paint, w, on, mask):
    """升の面の値 → セルの絵。paint は上に塗る色、w はその割合。"""
    n = np.maximum(shrink(on), 1e-9)
    vv, kk = (np.rint(shrink(f * on) / n + 1e-6) for f in (v, k))
    ww = shrink(w * on) / n
    pp = shrink(paint * (w * on)[..., None]) / n[..., None]
    low = np.floor(vv / 8) * 8              # コンクリートは、段を変えない範囲で G と B を下げて、駅の舗装 (170, 168, 160) と同じ暖かい灰にする
    warm = np.where(kk < 0, np.maximum(vv - 2, low), vv)
    grey = np.stack([vv, warm, np.where(kk < 0, np.maximum(vv - 10, low - 8), vv)], -1)
    rgb = np.rint(grey * (1 - ww[..., None]) + pp + 1e-6)
    # 線・雪の縁の混ざりで、灰色の G だけが R より下の段に落ちると、ゲームで赤紫の点になる。G を R の段の下限へ上げる
    level = np.floor(rgb[..., 0] / 8) * 8
    fix = (np.ptp(rgb, -1) <= 18) & (rgb[..., 1] < level)
    rgb[..., 1] = np.where(fix, level, rgb[..., 1])
    return finish(rgb, mask)


def tiles(look):
    """1 升の絵 (夏, 雪)。"""
    mat, mask = shape(look)
    if not mask.any():
        blank = Image.new("RGB", (CELL, CELL), CLEAR)
        return blank, blank
    # 形が同じ升（路肩は、つながる向きが違っても同じ形が多い）は、1 度だけ描く
    turn = look.ribi if look.rubber or look.axis in ("bend", "arc") else None
    key = hashlib.sha256(mat.tobytes() + mask.tobytes() + repr((look.axis, turn, look.under, look.branch, look.rubber, look.guard, WORN)).encode()).digest()
    if key not in _DONE:
        _DONE[key] = _paint(look, mat, mask)
    return _DONE[key]


_DONE = {}


def _paint(look, mat, mask):
    v, k, ground, edge = surface(look, mat)
    on = (mat != NONE).astype(float)
    paint, w = np.zeros((Q, Q, 3)), np.zeros((Q, Q))
    for c, rgb in ((YELLOW, YELLOW_RGB), (RED, RED_RGB)):
        paint[mat == c], w[mat == c] = rgb, 1.0
    summer = screen(v, k, paint, w, on, mask)
    if look.under == APRON:
        summer = Image.fromarray(grain_concrete(np.asarray(summer)))
    s = snow(look, mat, ground, edge) * 0.94
    if not s.any():
        return summer, summer
    m = s > 0
    paint[m], w[m] = (np.array(SNOW_RGB) + noise(1, 0.22, 0.75)[..., None] * GRAIN * 1.2)[m], s[m]
    winter = screen(v, k, paint, w, on, mask)
    if look.under == APRON:
        winter = Image.fromarray(grain_concrete(np.asarray(winter)))
    return summer, winter
