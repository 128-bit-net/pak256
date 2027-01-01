"""茂みと下草の 1 升ぶんの形。葉の小さな塊を 3D の位置に置き、光を付ける。坂・投影・シートは ../decor/ground_decor.py に任せる。MIT License。

高さの面（畑の方法）は、1 つの場所に 1 つの高さしか持てず、枝の下の透けと、反り返る葉を描けない。
株が 10px ほどしか無いので、輪郭の切れ込みと葉の間の暗がりが形の決め手になり、点を置く方法を選んだ。

種類（kind）。茂みと草むらは密と、同じ形で位置の違うまばら（_sparse）があり、混ぜて置くと 1 升ごとのくり返しが目立たない。
    bush_broadleaf     丸く茂った常緑の低木。大きい株に小さい株が寄り添い、重なって 1 つの塊に見える
    undergrowth_grass  丈の高い草むら。細い葉の束が同じ方向へなびき、薄い所と端は芝に溶ける
    undergrowth_flowers  同じ色の野の花が数輪ずつ寄って咲き、間は地面が透ける草地。雪の季節は、花の寄せた所に枯れた茎だけが残る（まばらの版は無い）
密の茂みの場所は両方向に 1 周期のむらの濃い所（grove）、まばらの茂みの群れ（flock）と草むらの濃い所は PLANS に手で並べる。密の茂みと草は升の辺をまたいで隣の升へ続き、まばらの茂みは升の中に収まる。
密の茂みと草は、どの升が描くかの境を、升の辺でなく 1m ほど曲がりくねった線にする（settle。辺がまっすぐな筋に見えず、1 升だけでも菱形に見えない）。
株は 1 つの升が全部を描く（升の外へ 3m ほど出る）。
"""
import functools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "decor"))
import palette as P  # noqa: E402
from ground_decor import F, PX_M, SKY_TINT  # noqa: E402

TILE_M = 26.4
GRID = 264                    # 影の計算の升目（10cm）
KINDS = ("bush_broadleaf", "bush_broadleaf_sparse", "undergrowth_grass", "undergrowth_grass_sparse", "undergrowth_flowers")
SOLID = {"bush": 0.5, "undergrowth": 0.36}     # 画素を塗る埋まり具合
SNOW_CAP = (226, 231, 238)    # 葉に積もった雪。下の雪の地面（平均 (187, 197, 212)）より明るくして、株を浮かせる
STRAW = (192, 160, 110)       # 雪の季節の、枯れた草の葉（くすんだ黄土色）
# 夏の葉の明るさ（輝度）。前の値から抑え始め、後の値を超えない。木の葉の明るい所（上位 1% がケヤキ 133・アカシア 141・シラカバ 151）に合わせる
BRIGHT = {"bush": (104, 138), "undergrowth": (114, 146)}
smooth = F.smooth
RISE = F.SUN[2] / -F.SUN[0]   # 太陽へ水平に 1m 進むと上がる高さ


class Points:
    """葉の点をためる入れ物。長さは m。x は u の向き、y は v の向き。"""

    def __init__(self):
        self.parts = []
        self.plant = (0, 0, 0)     # 株の番号・半径・高さ

    def add(self, root, x, y, z, r, normal, t, hue, top):
        """root: 株の根元、x・y・z: 根元からの位置、r: 半径、normal: 面の向き (x, y, z)、t: 葉の明るさの段（0 裾の陰〜1 葉先）、
        hue: 株の色味 -1〜1、top: 雪の積もりやすさ 0〜1。"""
        n = len(x)
        nx, ny, nz = np.broadcast_to(normal, (n, 3)).T
        cols = (root[0], root[1], x, y, np.maximum(z, 0.02), r, nx, ny, nz, t, hue, top, *self.plant)
        self.parts.append(np.stack([np.broadcast_to(c, n) for c in cols], 1))

    def table(self):
        return np.concatenate(self.parts)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def family(kind):
    return kind.split("_")[0]


def on_ground(place):
    """画面の px の場所 (X, Y) を、升の (x, y)（m）にする。"""
    p, q = place[0] / 128, place[1] / 64
    return np.array((q + p, q - p)) * TILE_M / 2


def settle(at, wander, margin):
    """升の中の場所 at (n, 2)（m）を、この升が描く場所にする。返すのは (場所, 根元の地面を見る場所)。

    並べた中では、升 1 つぶんずれた場所はどれも同じ物になる。そこで、wander（場所ごとのずれ、m）で曲げた境の内側に来る場所を選ぶ。
    絵のマスの左右と下の端から margin（m）より近い所は選ばない（切れるので、奥の角の側で描く）。"""
    best, out = np.full(len(at), np.inf), at.copy()
    for step in ((0, 0), (0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, 1), (1, -1), (-1, 1)):
        to = at + np.array(step) * TILE_M
        bent = to + wander
        far = np.maximum(np.maximum(-bent, bent - TILE_M), 0).max(1)
        cut = (abs(to[:, 0] - to[:, 1]) > TILE_M - 1.42 * margin) | (to.sum(1) > 2 * TILE_M - 1.42 * margin)
        far = far + 100 * cut
        win = far < best - 1e-9
        best[win], out[win] = far[win], to[win]
    return out, np.clip(out, 0, TILE_M - 0.01)


def grove(rng, share):
    """茂みの株の並び [(場所, 根元の地面を見る場所, 半径, 高さ)]。むらの濃い方から share の割合に、株をすき間なく置く。

    地面で丸いむらは、画面では横長に見える。むらの真ん中ほど株が大きく高く、縁は低く小さい。"""
    rng.standard_normal((2, GRID, GRID))    # 乱数を 2 面ぶん空ける（株の並びは、この順で選んだ）
    f = 0.45 * level(cloud_screen(rng, 1.3)) + 0.9 * level(cloud(rng, 1.3)) + 0.10 * cloud(rng, 0.5)     # 向きと大きさの違うむらを重ねて、塊の形を崩す
    f = f / f.std()
    low = np.quantile(f, 1 - share)
    at = rng.random((6000, 2)) * TILE_M
    deep = f[grid_index(at[:, 0], at[:, 1])] - low
    at, deep = at[deep > 0], deep[deep > 0]
    rng.random(len(at))    # 上と同じく、使わない乱数を空ける
    radius = np.clip((0.45 + 1.35 * smooth(0, 1.6, deep)) * rng.uniform(0.62, 1.38, len(at)), 0.42, 1.85)
    kept = []
    for n in np.argsort(-radius, kind="stable"):
        gap = abs(at[kept] - at[n])
        gap = np.minimum(gap, TILE_M - gap)
        if (np.hypot(*gap.T) > 0.66 * (radius[kept] + radius[n])).all():
            kept.append(n)
    at, radius = at[kept], radius[kept]
    gap = abs(at[:, None] - at[None])
    gap = np.hypot(*np.moveaxis(np.minimum(gap, TILE_M - gap), 2, 0))
    beside = ((gap < 1.1 * (radius[:, None] + radius)) & (radius >= 0.95)).any(1)      # 大きめの株に寄り添わない小さい株は、点に見えるので除く
    at, radius = at[beside], radius[beside]
    place, foot = settle(at, wander(rng, at), 1.30 * radius)
    return list(zip(place, foot, radius, np.maximum(0.45, radius * rng.uniform(0.90, 1.20, len(at)))))


def flock(rng, plan):
    """手で並べた株の群れ。返す形は grove と同じ。群れは 1 つの升がまとめて描く。"""
    at, radius = np.array([on_ground(p[:2]) for p in plan]), np.array([p[2] for p in plan])
    foot = np.clip(at, 0, TILE_M - 0.01)
    return list(zip(at, foot, radius, np.maximum(0.45, radius * rng.uniform(0.90, 1.20, len(at)))))


def wander(rng, at):
    """升の境の曲がり（m）。"""
    i, j = grid_index(at[:, 0], at[:, 1])
    return np.stack([1.0 * np.clip(cloud(rng, 1.3), -1.6, 1.6)[i, j] for _ in range(2)], 1)


def bush_round(pts, rng, at, foot, radius, tall, hue, tone):
    """丸く茂った株。大きさの違うこぶの表面に、葉の塊を散らす。"""
    ox, oy = at - foot
    lobes = int(4 + 2.6 * radius + rng.random())
    turn = rng.uniform(0, 2 * np.pi)
    for k in range(lobes):
        a = turn + 2 * np.pi * k / (lobes - 1) + rng.normal(0, 0.35)
        out = 0 if k == 0 else radius * rng.uniform(0.45, 0.72)
        size = radius * (rng.uniform(0.50, 0.62) if k == 0 else rng.uniform(0.34, 0.52))
        high = tall * (1 if k == 0 else rng.uniform(0.55, 0.88))
        half = min(size * 0.95, high * 0.55)                       # こぶの縦の半径
        d = unit(rng.standard_normal((int(150 * (size / 0.6) ** 2) + 30, 3)))
        d = d[d[:, 2] > -0.55]
        n = len(d)
        puff = 0.95 + np.abs(rng.normal(0, 0.10, n))               # 輪郭から葉が飛び出す
        x, y = np.cos(a) * out + d[:, 0] * size * puff, np.sin(a) * out + d[:, 1] * size * puff
        z = high - half + d[:, 2] * half * puff
        normal = unit(d + 0.38 * rng.standard_normal((n, 3)))
        t = 0.46 + 0.07 * tone + 0.24 * d[:, 2] + rng.normal(0, 0.13, n)
        pts.add(foot, ox + x, oy + y, z, rng.uniform(0.09, 0.17, n), normal, t, hue, np.clip(z / tall, 0, 1) * (0.4 + 0.6 * d[:, 2]))
    # 裾の暗い枝葉。こぶの下のすき間をふさぐ
    n = int(70 * radius ** 2) + 20
    a, q = rng.uniform(0, 2 * np.pi, n), np.sqrt(rng.random(n)) * radius * 0.85
    pts.add(foot, ox + np.cos(a) * q, oy + np.sin(a) * q, rng.uniform(0.05, 0.4, n) * tall, 0.15, (0, 0, 1), 0.02, hue, 0)


def twigs(pts, rng, off, foot, radius, tall):
    """雪の上に出る細い枝。hue=9 が枝の印。"""
    s = np.linspace(0, 1, 14)
    for _ in range(int(1.4 * radius)):
        a, q = rng.uniform(0, 2 * np.pi), radius * rng.uniform(0.1, 0.6)
        out, up = rng.uniform(0.15, 0.50), rng.uniform(0.35, 0.65)
        d = q + out * s
        pts.add(foot, off[0] + np.cos(a) * d, off[1] + np.sin(a) * d, tall * (1 - 0.45 * q / radius) - 0.15 + up * s,
                0.075 - 0.02 * s, (0, 0, 1), 0.5, 9, 0)


def cloud(rng, size):
    """なだらかなむら（GRID 四方、平均 0・標準偏差 1）。size はむらの大きさ（m）。両方向に 1 周期。"""
    f = soften(rng.standard_normal((GRID, GRID)), size)
    return (f - f.mean()) / f.std()


def cloud_screen(rng, size):
    """画面で丸く見えるむら（地面では奥行きへ長い）。両方向に 1 周期、平均 0・標準偏差 1。"""
    fy, fx = np.fft.fftfreq(GRID, 0.1)[:, None], np.fft.fftfreq(GRID, 0.1)[None, :]
    k = ((fx - fy) * 0.71) ** 2 / 2 + ((fx + fy) * 1.41) ** 2 / 2
    f = np.fft.ifft2(np.fft.fft2(rng.standard_normal((GRID, GRID))) * np.exp(-2 * (np.pi * size) ** 2 * k)).real
    return (f - f.mean()) / f.std()


def level(f):
    """並べたとき 1 升ごとの模様に見える、画面で 64px より大きいむらを弱める（平均は残す）。"""
    k, m = np.meshgrid(np.fft.fftfreq(GRID, 1 / GRID), np.fft.fftfreq(GRID, 1 / GRID))
    wave = np.hypot((k - m) / 256, (k + m) / 128)
    return np.fft.ifft2(np.fft.fft2(f) * np.where(wave == 0, 1, smooth(1 / 150, 1 / 64, wave))).real


def scatter(rng, n, kinds=None, tries=60):
    """升の中に、画面での間隔をそろえて散らした n 個の場所（m。升の反対の端へも続く）。初めの何個かだけを使っても、均一に散る。

    候補のうち、今ある場所から一番遠い物を順に選ぶ（tries は候補の数。少ないほど間隔が不ぞろいになる）。kinds（場所ごとの番号）があれば、同じ番号どうしの間隔もそろえる。"""
    out, wrap = np.zeros((n, 2)), np.array([(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]) * TILE_M
    for k in range(1, n):
        at = rng.random((tries, 2)) * TILE_M
        d = at[:, None, None] - out[None, :k, None] + wrap
        far = np.hypot(d[..., 0] - d[..., 1], (d[..., 0] + d[..., 1]) / 2).min(2)
        score = far.min(1)
        if kinds is not None and (same := kinds[:k] == kinds[k]).any():
            score = np.minimum(score, far[:, same].min(1) * np.sqrt((kinds == kinds[k]).mean()))
        out[k] = at[score.argmax()]
    return out


def meadow(pts, rng, patches, snow):
    """草むら。patches は濃い所の (X, Y, 半径)。細い葉の束を濃さに応じてまき、どれも画面の右へなびかせる。"""
    y, x = (np.mgrid[0:GRID, 0:GRID] + 0.5) / 10
    thick = np.zeros((GRID, GRID))
    for *place, r in patches:                                      # 升の反対の端へも続く
        px, py = on_ground(place)
        dx, dy = (x - px + TILE_M / 2) % TILE_M - TILE_M / 2, (y - py + TILE_M / 2) % TILE_M - TILE_M / 2
        thick = np.maximum(thick, 1.25 - (dx ** 2 + dy ** 2) / r ** 2 * 0.9)
    thick = level(np.maximum(thick, -0.4) + 0.24 * cloud(rng, 1.1)) + 0.10 + 0.13 * cloud(rng, 0.35)
    thick = smooth(0.05, 1.05, thick)
    warm, bend = level(cloud(rng, 1.2)), cloud(rng, 1.8)

    n = int(3.6 * TILE_M ** 2)                                     # 束の数（一番濃い所で 1 平方 m に 3.6）
    root = rng.random((n, 2)) * TILE_M
    i, j = grid_index(root[:, 0], root[:, 1])
    dense = thick[i, j]
    keep = rng.random(n) < dense ** 1.2
    place, ground = settle(root, wander(rng, root), 1.4)
    if snow:                                                       # 夏の束のうち、雪のむらの濃い所だけが残る（場所は夏と同じ）
        dense = drift(thick)[i, j]
        keep &= dense > SNOW_GRASS["low"]
        keep[keep] = company(root[keep]) >= SNOW_GRASS["company"]  # 離れた束は点に見えるので除く
    gy, gx = np.gradient(soften(thick, 0.30), 0.1)                 # 草むらの盛り上がりの向き（日なたの側と陰の側を分ける）
    face = unit(np.stack([0.1 - 0.4 * gx, -0.1 - 0.4 * gy, np.full(gx.shape, 0.99)], -1))[i, j]
    seeds = rng.integers(0, 2 ** 31, n)                            # 束ごとの乱数。夏と雪で同じ束になる（高さは雪の濃さで決まるので違う）
    s = np.linspace(0, 1, 16)
    for k in np.nonzero(keep)[0]:
        own_rng = np.random.default_rng(seeds[k])
        at, stem, d = ground[k], place[k] - ground[k], dense[k]
        tall = (0.40 + 1.00 * d) * own_rng.uniform(0.80, 1.20)      # 薄い所ほど低い
        wind = np.pi * -0.25 + 0.30 * bend[i[k], j[k]]             # 画面の右。場所ごとに少し振れる
        for blade in range(own_rng.integers(3, 6)):
            a = wind + own_rng.normal(0, 0.45)
            lean = tall * own_rng.uniform(0.30, 0.75)
            up = tall * own_rng.uniform(0.65, 1.10)
            hue, own = 0.30 * warm[i[k], j[k]] + own_rng.normal(0.2, 0.3), own_rng.normal(0, 0.17)
            foot = stem + own_rng.normal(0, 0.16, 2)
            if own_rng.random() < SNOW_GRASS["buried"] and snow:   # 雪の重みで寝て、多くは埋もれる
                continue
            spear = blade == 0 and not snow                        # 束に 1 本、まっすぐ抜け出す明るい葉。輪郭が丸くならず、草に見える
            if snow:
                lean, up = lean * 1.5, up * 0.50
            elif spear:
                lean, up = lean * 0.85, up * 1.35
            bow = 0.15 * lean * s + 0.85 * lean * s ** 1.8
            if snow:
                t = (0.16 + 0.22 * d) * (1 - s) + (0.60 + 0.26 * d) * s + own
            else:                                                  # 薄い所は葉先を暗くして、芝となじむ
                t = 0.20 * (1 - s) + (0.61 + 0.31 * d) * s ** 0.9 + own + 0.10 * spear * s
            pts.add(at, foot[0] + np.cos(a) * bow, foot[1] + np.sin(a) * bow, up * np.sin(np.pi * 0.54 * s),
                    0.076 * (1 - 0.40 * s), (0.1, -0.1, 0.99) if snow else face[k], t, hue, 0.62 * s)


def near_by(rng, n, wide, gap):
    """寄せた所の真ん中から、画面で横 wide px・縦 0.55 wide px の中に、gap px 以上離して並べた n 個のずれ（m）。"""
    out = []
    while len(out) < n:
        a, q = rng.uniform(0, 2 * np.pi), rng.random() ** 0.8 * (wide if out else 0.2 * wide)     # 真ん中ほど混む（輪に見えない）
        at = np.array((np.cos(a), 0.55 * np.sin(a))) * q
        if all(np.hypot(*(at - b)) >= gap for b in out):
            out.append(at)
        else:
            gap *= 0.99                                            # 入りきらないときは、少しずつ詰める
    return np.array([on_ground(at) for at in out])


def tuft(pts, rng, at, tall, blades):
    """低い草の株。雪の季節は、立ったまま枯れた茎。"""
    foot, s = np.clip(at, 0, TILE_M - 0.01), np.linspace(0, 1, 12)
    for _ in range(blades):
        a = np.pi * -0.25 + rng.normal(0, 0.9)                     # 画面の右へなびく
        lean, up = tall * rng.uniform(0.2, 0.7), tall * rng.uniform(0.7, 1.1)
        x, y = at - foot + rng.normal(0, 0.16, 2)
        bow = lean * s ** 1.6
        pts.add(foot, x + np.cos(a) * bow, y + np.sin(a) * bow, up * s, 0.078 * (1 - 0.35 * s), (0.1, -0.1, 0.99),
                0.25 + 0.60 * s + rng.normal(0, 0.10), rng.normal(0, 0.3), 0.35 * s)


def flower_meadow(pts, rng, plan, snow):
    """野の花の草地。同じ色の花を 3〜6 輪ずつ寄せ、寄せた所どうしは（同じ色どうしも）離す。

    草は、寄せた所の株と、間にまばらに立つ株だけで、地面を塗りつぶさない。"""
    kinds = rng.permutation(np.repeat(np.arange(len(PETALS)), plan["clumps"]))
    at = scatter(rng, len(kinds), kinds, plan["tries"])
    place = settle(at, wander(rng, at), 1.8)[0]
    for (centre, kind, seed) in zip(place, kinds, rng.integers(0, 2 ** 31, len(kinds))):
        own = np.random.default_rng(seed)
        count = own.integers(3, 7)
        wide = plan["wide"] * np.sqrt(count / 4.5)
        for d in near_by(own, count, wide, 3.8):
            if snow:
                break
            to = centre + d
            foot = np.clip(to, 0, TILE_M - 0.01)
            (x, y), z = to - foot, own.uniform(0.45, 0.70)
            pts.add(foot, np.full(2, x), np.full(2, y), np.array((0.35, 0.7)) * z, 0.05, (0, 0, 1), 0.3, 0, 0)     # 茎
            # 花びらの陰の側（画面の右下）と、日の当たる側
            pts.add(foot, x + np.array((0.05, -0.01)), y + np.array((0.02, 0.02)), z + np.array((-0.03, 0.03)),
                    np.array((0.235, 0.185)), (0.1, -0.1, 0.99), np.array((0.15, 0.9)) + own.uniform(-0.1, 0.1), BLOOM + kind, 0)
        for d in near_by(own, own.integers(*plan["snow_tufts"]) if snow else count + 1, wide * (0.8 if snow else 1.15), 3.0):
            tuft(pts, own, centre + d, own.uniform(0.65, 1.0) if snow else own.uniform(0.40, 0.70), own.integers(2, 4) if snow else 4)
    if not snow:
        at = scatter(rng, plan["loose"])
        for to in settle(at, wander(rng, at), 1.0)[0]:
            tuft(pts, rng, to, rng.uniform(0.35, 0.70), rng.integers(4, 7))


def drift(thick):
    """雪の草の濃さ。夏の濃さに、輪にならない、画面で丸いむらを重ねる。"""
    rng = np.random.default_rng(SNOW_GRASS["seed"])
    f = level(0.45 * (thick - thick.mean()) / thick.std() + 0.55 * cloud_screen(rng, 0.7) + 0.65 * cloud(rng, 0.7) + 0.20 * cloud(rng, 0.3))
    return smooth(-0.1, 1.5, f / f.std())


def company(at):
    """束ごとの、1m 以内にある別の束の数（升の反対の端へも続く）。"""
    gap = abs(at[:, None] - at[None])
    return (np.hypot(*np.moveaxis(np.minimum(gap, TILE_M - gap), 2, 0)) < 1.0).sum(1) - 1


# 雪の草: low はこれより薄い所を埋もれさせる濃さ、company は残す束の近くに要る束の数、buried は埋もれる葉の割合
SNOW_GRASS = dict(seed=77, low=0.20, company=3, buried=0.24)
# 花の色（陰・日なた）。白・黄・薄紫・桃。寄せた所の数は PLANS の clumps。点の hue が BLOOM + 番号の物が花
PETALS = (((188, 188, 168), (238, 236, 220)), ((206, 172, 54), (240, 216, 98)), ((150, 114, 196), (206, 174, 240)),
          ((182, 124, 136), (222, 170, 176)))
BLOOM = 20
# 茂み: 密は share（むらの濃い方から株を置く割合）。まばらは株を手で並べる。
# 下草: 濃い所の場所。X は升の真ん中から右へ、Y は升の奥の角から手前へ、どちらも平地の画面の px（升は横 -128〜128、縦 0〜128 の菱形）。
# 並べると (±128, 64) ずれた所に同じ物が来る。目立つ 1 つの塊や、升の角・辺にそろった抜けがあると、それが列に見える。
PLANS = {
    "bush_broadleaf": dict(seed=23, share=0.38),
    "bush_broadleaf_sparse": dict(seed=611, at=(          # (X, Y, 半径 m)。親の株に子が寄る群れを 3 つ
        (-44, 34, 1.95), (-27, 40, 1.45), (-60, 41, 1.10), (-41, 46, 0.92), (-17, 46, 0.68),
        (48, 50, 1.62), (34, 56, 1.10), (59, 58, 0.84),
        (-10, 94, 1.30), (3, 98, 0.82))),
    # (X, Y, 半径 m)
    "undergrowth_grass": dict(seed=6, at=(
        (-21, 11, 5.0), (-44, 95, 4.4), (-20, 48, 4.0), (59, 57, 3.6), (23, 14, 3.2), (8, 99, 2.8), (68, 87, 2.4), (-73, 49, 2.0),
        (8, 68, 1.7))),
    "undergrowth_grass_sparse": dict(seed=15, at=(
        (22, 51, 3.8), (73, 57, 3.3), (-23, 57, 2.8), (-11, 16, 2.4), (-78, 68, 2.0), (-50, 25, 1.6))),
    # clumps は色（PETALS の順）ごとの、花を寄せた所の数、wide は寄せた所の半径（画面の px）、tries は寄せた所の間隔のそろい方（scatter）、loose は間に立つ草の株の数、
    # snow_tufts は雪の季節に、寄せた所ごとに残る枯れた茎の株の数（以上・未満）
    "undergrowth_flowers": dict(seed=128, clumps=(7, 5, 2, 2), wide=9.0, tries=25, loose=60, snow_tufts=(3, 7)),
}
# 葉の色の段（裾の陰・暗い葉・葉・葉先）。今の木の葉（緑の平均 (86, 119, 54)〜(97, 127, 61)）と草の地面（(93, 124, 60)）に寄せる
LEAVES = {
    "bush": ((38, 58, 29), (66, 99, 43), (102, 141, 59), (152, 184, 91)),
    "undergrowth": ((60, 86, 40), (86, 115, 50), (122, 149, 62), (184, 198, 102)),
    "undergrowth_flowers": ((68, 96, 42), (86, 116, 54), (110, 143, 68), (142, 172, 90)),     # 草の地面に溶けるように、明暗の幅を狭くする
}


@functools.lru_cache(maxsize=None)
def plants(kind, snow):
    """葉の点の表（列は Points.add の順）。"""
    plan = PLANS[kind]
    rng = np.random.default_rng(plan["seed"])
    pts = Points()
    if "clumps" in plan:
        flower_meadow(pts, rng, plan, snow)
    elif family(kind) == "undergrowth":
        meadow(pts, rng, plan["at"], snow)
    else:
        shrubs = flock(rng, plan["at"]) if "at" in plan else grove(rng, plan["share"])
        for who, (at, foot, radius, tall) in enumerate(shrubs):
            pts.plant = (who, radius, tall)
            bush_round(pts, rng, at, foot, radius, tall, rng.uniform(-0.6, 0.6), rng.uniform(-0.7, 0.7))
            if snow and radius > 1.0:
                twigs(pts, np.random.default_rng(500 + who), at - foot, foot, radius, tall)
    return pts.table()


def soften(f, radius):
    """半径 radius（m）のぼかし。端は反対の端と続く。"""
    k = np.hypot(np.fft.fftfreq(f.shape[0], 0.1)[:, None], np.fft.fftfreq(f.shape[1], 0.1)[None, :])
    return np.fft.ifft2(np.fft.fft2(f) * np.exp(-2 * (np.pi * radius * k) ** 2)).real


def soften_alone(f, radius):
    """端を反対の端と続けないぼかし（端の外は、端と同じ値とみなす）。"""
    return soften(np.pad(f, 20, "edge"), radius)[20:-20, 20:-20]


def grid_index(x, y):
    return np.floor(y * 10).astype(int), np.floor(x * 10).astype(int)


def crowns(x, y, z):
    """10cm の升目ごとの、葉の一番高い所（m）。隣の升には株が無いかもしれないので、光と影はこの升の株だけで決める
    （隣の株も数えると、1 升だけ置いたとき、端の株が何も無い所の影で黒くなる）。"""
    i, j = grid_index(x, y)
    ok = (i >= 0) & (i < GRID) & (j >= 0) & (j < GRID)
    top = np.zeros((GRID, GRID))
    np.maximum.at(top, (i[ok], j[ok]), z[ok])
    return top


def blocked(top, x, y, z, soft):
    """太陽の側の葉が落とす影（0〜1）。"""
    out = np.zeros(np.shape(x))
    for s in np.arange(0.2, 2.6, 0.1):                             # 太陽は画面の左（-u, +v）
        i, j = grid_index(x - s * 0.7071, y + s * 0.7071)
        ok = (i >= 0) & (i < GRID) & (j >= 0) & (j < GRID)
        out = np.maximum(out, smooth(0, soft, np.where(ok, top[i % GRID, j % GRID], 0) - z - s * RISE))
    return out


def ramp(stops, t):
    t = np.clip(t, 0, 1) * (len(stops) - 1)
    return np.stack([np.interp(t, np.arange(len(stops)), [c[i] for c in stops]) for i in range(3)], -1)


@functools.lru_cache(maxsize=None)
def pattern(kind, snow):
    """種類 kind の (葉の点の辞書, 地面の影の濃さ)。ground_decor.open_sheet に渡す形。"""
    rx, ry, dx, dy, z, r, nx, ny, nz, t, hue, top, who, big, tall = plants(kind, snow).T
    grass = family(kind) == "undergrowth"
    x, y = rx + dx, ry + dy
    sun = np.clip((nx - ny) * F.SUN[0] * 0.7071 + nz * F.SUN[2], 0, None)
    crown = crowns(x, y, z)
    lit = sun * (1 - ((0.30 if snow else 0.37) if grass else 0.80) * blocked(crown, x, y, z + 0.08, 0.30))     # 細い草は光を通す
    i, j = np.clip(grid_index(x, y), 0, GRID - 1)
    sky = 1 - ((0.25 if snow else 0.33) if grass else 0.55) * smooth(-0.15, 0.55, soften_alone(crown, 0.35)[i, j] - z)     # まわりの葉より低い所は、空の光が届かない
    c = ramp(LEAVES.get(kind, LEAVES[family(kind)]), t) * (1 + hue[:, None] * np.array((0.06, 0.01, -0.07)))
    if snow:
        dry, dim = (0.92, 0.90) if grass else (0.55, 0.70)
        c = (1 - dry) * c + dry * np.array(STRAW if grass else P.LEAF_WINTER) * (dim + (1.15 - dim) * np.clip(t, 0, 1))[:, None]
        c = np.where((hue > 5)[:, None], np.array((104, 86, 70)), c)
        sky = 0.45 + 0.55 * sky                                  # 雪の照り返しで、裾は夏ほど暗くならない
        if grass:
            load = top * (0.55 + 0.45 * nz) + np.random.default_rng(9).normal(0, 0.09, len(t))
            load = smooth(0.12, 0.46, load - 0.10)
        else:                                                    # 上の面でも、まだらに葉が出る
            spot = cloud(np.random.default_rng(21), 0.26)[grid_index((x + 0.7 * z) % TILE_M, (y - 0.4 * z) % TILE_M)]
            load = np.minimum(top * (0.55 + 0.45 * nz), 0.60) + np.random.default_rng(9).normal(0, 0.05, len(t))
            load = smooth(0.12, 0.36, load + (0.14 + 0.13 * smooth(0.6, 1.2, big)) * spot - 0.09) * (hue < 5)
        c = c + load[:, None] * (np.array(SNOW_CAP) - c)
        z = z + 0.06 * load
        r = r * (1 + 0.25 * load)
        light = 0.62 * SKY_TINT * sky[:, None] + 0.46 * lit[:, None]
    else:
        light = 0.50 * SKY_TINT * sky[:, None] + 0.78 * lit[:, None]
    c = np.clip(c * light, 0, 250)
    if not snow:
        lum, (knee, cap) = c @ np.array((0.299, 0.587, 0.114)), BRIGHT[family(kind)]
        c = c * np.where(lum > knee, (knee + (cap - knee) * (1 - np.exp((knee - lum) / (cap - knee)))) / np.maximum(lum, 1), 1)[:, None]
    bloom = hue >= BLOOM
    if bloom.any():                                              # 花は葉の明るさの頭打ちを受けない
        dim, bright = np.moveaxis(np.array(PETALS, float)[(hue[bloom] - BLOOM).astype(int)], 1, 0)
        petal = dim + np.clip(t[bloom], 0, 1)[:, None] * (bright - dim)
        c[bloom] = np.clip(petal * (0.72 + 0.28 * lit[bloom] / F.SUN[2])[:, None], 0, 250)
    points = {"u": x / TILE_M, "v": y / TILE_M, "z": z, "root": np.stack([rx, ry], 1) / TILE_M, "r": r * PX_M,
              "colour": c}
    # 地面に落ちる影と、株の下の暗がり
    gy, gx = (np.mgrid[0:GRID, 0:GRID] + 0.5) / 10
    cast = soften_alone(blocked(crown, gx, gy, 0.0, 0.4), 0.12)
    under = soften_alone((crown > 0.1).astype(float), 0.25)
    edge = np.minimum(np.minimum(gx, TILE_M - gx), np.minimum(gy, TILE_M - gy))      # 升の端で消す（影がまっすぐ切れて見えないように。広く消すと、並べたとき升の境が明るい格子になる）
    return points, (0.30 * cast + 0.16 * smooth(0.15, 0.8, under)) * smooth(0, 0.4, edge) * (0.7 if snow else 1) * ((0.45 if snow else 0.30 if "clumps" in PLANS[kind] else 0.53) if grass else 1)
