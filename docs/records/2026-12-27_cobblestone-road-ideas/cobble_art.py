"""石畳の路面の、升を真上から見た平面の絵（numpy だけ。Blender の中でも外でも使う）。MIT License。#1329。

tools/ami_way_surface.py の road_image と同じ座標（描く単位。1 = 2.64m、升の 1 辺 = 10、画面では横 12.8px・縦 6.4px）と縁の計算を使い、
舗装の所だけを石に替える。道の幅・側溝・縁石・行き止まり・角は今の街の道路のまま。

- 石の列は、道に直角。列の数は升の 1 辺（斜めは対角の半分）を割り切るので、隣の升と切れない。
- 画面での列の間隔は 4px（1/32 升）。目地は 1px、石の面は 2〜3px。1 個の石は実寸で約 0.8m で、本物（10〜20cm）より大きい記号の絵。
- 1/2・1/4 に縮めたときに縞が出ないように、目地の濃さは弱く、石 1 個ごとの明るさの差を主にする。
"""
import functools
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import ami_way_surface as S  # noqa: E402

X, Y, M, HALF, TILE = S.X, S.Y, S.M, S.HALF, S.TILE
ramp, noise, tint, blend = S.ramp, S.noise, S.tint, S.blend

# 案。base は石の地の明るさ（線形）、flat は歩いて渡る所の平らな石のいちばん暗い色（描いた後の緑の値）、tones は石 1 個ごとの色（倍率の R・G・B）と割合、vary は石ごとの明るさの差、joint は目地の暗さ、
# relief は石の左（日の当たる側）と右の明るさの差、worn は車輪の通る帯の明るさ（すり減って目地が浅くなる）
LOOKS = {
    # 案 A: 四角く切った石を、道に直角の列に並べる。目地は列ごとにずらす
    "a": dict(flat=116, lay="rows", rows=32, long=0.50, base=0.232, vary=0.17, joint=0.47, relief=0.11, worn=0.06,
              tones=(((1.0, 1.0, 1.0), 0.66), ((1.0, 1.0, 0.86), 0.34))),
    # 案 B: 丸みのある大小の石を、すき間なく敷き詰める。色は茶と灰の混ざり
    "b": dict(flat=116, lay="round", cells=25, base=0.205, vary=0.22, joint=0.54, relief=0.16, worn=0.06,
              tones=(((1.0, 1.0, 0.86), 0.42), ((1.12, 1.0, 0.74), 0.20), ((1.0, 1.0, 1.0), 0.38))),
    # 案 C: 小さな角石を、弓形の列に並べる。濃い灰色
    "c": dict(flat=100, lay="arcs", rows=28, long=0.36, base=0.180, vary=0.14, joint=0.50, relief=0.09, worn=0.04, arcs=3, sag=0.46, bands=0.13,
              tones=(((1.0, 1.0, 1.0), 0.82), ((1.0, 1.0, 0.86), 0.18))),
}
SEED = 1329


@functools.cache
def _table():
    return np.random.default_rng(SEED).random((8, 128, 128))


def rand(k, i, j):
    """石の番号 (i, j) ごとの 0〜1 の乱数。k は種類"""
    return _table()[k, np.mod(i, 128), np.mod(j, 128)]


def courses(s, u, pitch, count, long, lean=0.0):
    """道に沿う距離 s・横の位置 u に、間隔 pitch の列を並べ、列の中を長さ long の石に分ける。
    lean は列の傾き（弓形の列で、石の横の目地を列に直角にする）。
    返すのは (目地までの距離, 石の番号 2 つ, 石の中の位置 -1〜1 が 2 つ)。count 列で一回り"""
    row = np.floor(s / pitch).astype(int)
    key = np.mod(row, count)
    v = s - row * pitch
    q = (u + lean * v / (1 + lean ** 2)) / long + 0.5 * np.mod(key, 2) + 0.30 * rand(0, key, 0 * key) + 40
    j = np.floor(q).astype(int)
    cut = lambda n: n + 0.34 * (rand(1, key, n) - 0.5)  # 石の長さをそろえすぎない
    j = np.where(q < cut(j), j - 1, np.where(q >= cut(j + 1), j + 1, j))
    lo, hi = cut(j), cut(j + 1)
    thin = 1 / np.sqrt(1 + np.asarray(lean) ** 2)
    gap = np.minimum(np.minimum(v, pitch - v) * thin, np.minimum(q - lo, hi - q) * long / thin)
    return gap, key, j, 2 * v / pitch - 1, 2 * (q - lo) / (hi - lo) - 1


@functools.cache
def cobbles(cells):
    """升の 1 辺を周期にした、丸い石の敷き詰め。返すのは courses と同じ並び（石の中の位置は x と y）"""
    size = TILE / cells
    rnd = np.random.default_rng(SEED)
    jitter = 0.5 + 0.62 * (rnd.random((cells, cells, 2)) - 0.5)
    x = X + HALF
    y = Y + HALF
    i, j = np.floor(x / size).astype(int), np.floor(y / size).astype(int)
    px, py, ids = [], [], []
    for di in range(-2, 3):
        for dj in range(-2, 3):
            a, b = (i + di) % cells, (j + dj) % cells
            o = jitter[a, b]
            shift = 0.5 * np.mod(j + dj, 2) if cells % 2 == 0 else 0.0
            px.append((i + di + shift + o[..., 0]) * size - x)
            py.append((j + dj + o[..., 1]) * size - y)
            ids.append(a * 1000 + b)
    px, py, ids = map(np.stack, (px, py, ids))
    far = np.hypot(px, py)
    first = far.argmin(axis=0)[None]
    qx, qy, near, me = (np.take_along_axis(v, first, 0) for v in (px, py, far, ids))
    span = np.hypot(px - qx, py - qy)
    border = np.where(span > 1e-6, (far ** 2 - near ** 2) / (2 * np.maximum(span, 1e-6)), 1e9).min(axis=0)
    return border, me[0] // 1000, me[0] % 1000, -qx[0] / (size / 2), -qy[0] / (size / 2)


def frame(paths):
    """1 本の道の (沿う距離 s, 横の位置 u, 沿う向きの単位ベクトル, 1 升の長さ)。s は升の辺で 0。向きは画面の上で決まった側へそろえる"""
    a, b = np.array(paths[0][0][:2], float), np.array(paths[0][-1][:2], float)
    d = (b - a) / math.hypot(*(b - a))
    if d[0] < -1e-6 or (abs(d[0]) < 1e-6 and d[1] < 0):
        d = -d
    diag = abs(d[0]) > 0.1 and abs(d[1]) > 0.1
    c = (a + b) / 2 if diag else np.zeros(2)
    if diag:  # 道の中心の線の上で、升の辺の中点の間の真ん中
        n = np.array((-d[1], d[0]))
        c = n * float(n @ a)
    long = TILE / math.sqrt(2) if diag else TILE
    return (X - c[0]) * d[0] + (Y - c[1]) * d[1] + long / 2, (Y - c[1]) * d[0] - (X - c[0]) * d[1], d, long


def arc_sag(u, width, height):
    """弓形の列の、横の位置 u での張り出し（0〜height）"""
    t = np.mod(u / width + 0.5, 1.0) * 2 - 1
    r = (1 + (2 * height / width) ** 2) / (2 * (2 * height / width))  # 幅の半分を 1 とした円の半径
    return (np.sqrt(np.maximum(r * r - t * t, 0)) - (r - 2 * height / width)) * width / 2


def laid(look, s, u, long, k=1.0):
    """列に並べる案の石。long は升の 1 辺に当たる長さ、k は横の倍率（斜めは 1/√2）"""
    n = look["rows"] if long == TILE else round(look["rows"] * 0.75)
    pitch = long / n
    if look["lay"] == "arcs":
        w = 2 * 8.3 * M * k / look["arcs"]
        lift = lambda q: arc_sag(q, w, look["sag"] * k)
        return courses(s - lift(u) + TILE * 3, u, pitch, n, look["long"], (lift(u + 0.02) - lift(u - 0.02)) / 0.04)
    return courses(s, u, pitch, n, look["long"])


def stones(look, paths, ends):
    """升の石: (目地までの距離, 番号 2 つ, 石の中の位置 2 つ（画面の左が負になる向き）)"""
    if look["lay"] == "round":
        return cobbles(look["cells"])
    if len(paths) == 1:
        s, u, d, long = frame(paths)
        gap, i, j, a, b = laid(look, s, u, long, 1.0 if long == TILE else 1 / math.sqrt(2))
        return gap, i, j, a * d[0] - b * d[1], a * d[1] + b * d[0]
    # 丁字・十字: 通り抜ける道の列を升の中へ通し、交わる道の列は、口から車道の端までで受ける
    ns = {(0, HALF), (0, -HALF)} <= set(ends) and not {(HALF, 0), (-HALF, 0)} <= set(ends)
    main = laid(look, (Y if ns else X) + HALF, (-X if ns else Y), TILE)
    side = laid(look, (X if ns else Y) + HALF, (Y if ns else -X), TILE)
    half = 9.0 * M
    if len(ends) in (0, 4):  # 十字: 対角の線で分け、どの口からも列がそのまま入る
        pick = np.abs(X) < np.abs(Y)
    else:
        arm = next(e for e in ends if (-e[0], -e[1]) not in ends)
        pick = X * arm[0] / HALF + Y * arm[1] / HALF > half
    out = []
    for q in range(3):
        out.append(np.where(pick, side[q], main[q]))
    turn = lambda v, flip: (-v[4], v[3]) if flip else (v[3], v[4])
    (ma, mb), (sa, sb) = turn(main, ns), turn(side, not ns)
    return (*out, np.where(pick, sa, ma), np.where(pick, sb, mb))


def paving(look, paths, ends, ruts, snow=False):
    """石を敷いた面の色（線形の RGB）。ruts は車輪の通る帯の濃さ（0〜1）"""
    gap, i, j, a, b = stones(look, paths, ends)
    seam = ramp(gap, 0.085, 0.030)
    tone = 1 + look["vary"] * (2 * rand(2, i, j) - 1) + 0.10 * (noise(3, 71) - 0.5) + 0.10 * (noise(7, 72) - 0.5)
    lit = 1 - look["relief"] * np.clip(a + b, -1.2, 1.2) * (1 - 0.5 * ruts)  # 光は画面の左（x も y も負の側）から
    if look["lay"] == "arcs":  # 列ごとの濃淡で、弓形の筋を見せる
        tone = tone * (1 + look["bands"] * (2 * rand(5, i, 0 * i) - 1 + 0.5 * (2 * np.mod(i, 2) - 1)))
    k = look["base"] * tone * lit * (1 + look["worn"] * ruts)
    pick, at = rand(3, i, j), 0.0
    rgb = np.zeros((*X.shape, 3))
    for color, share in look["tones"]:
        rgb = np.where(((pick >= at) & (pick < at + share))[..., None], np.asarray(color), rgb)
        at += share
    rgb = rgb * k[..., None] * np.asarray(S.WARM)  # 空の光の青みを打ち消す（ami_way_surface.WARM）
    deep = look["joint"] * (1 - 0.45 * ruts)
    if snow:  # 濡れて暗い石（黄みは抜く。雪のそばだと土色に濁って見える）と、目地に残る雪
        rgb = (0.80 * k)[..., None] * np.asarray(S.WARM)
        return blend(rgb, S.SNOW_LO, 0.34 * seam * (1 - 0.7 * ruts))
    return rgb * (1 - deep * seam)[..., None]


def shown(value):
    """描いた後に緑が value（0〜255）になる、平らな面の色（線形）。0.727 は今の街の道路の舗装から測った、光の倍率"""
    v = value / 255
    return np.where(v > 0.04045, ((v + 0.055) / 1.055) ** 2.4, v / 12.92) / 0.727 / S.WARM[1]


def crossing_stones(ends, half):
    """丁字・十字の口の、歩いて渡る所の平らな石（帯の濃さ, 目地, 石ごとの乱数）。今の街の道路の横断歩道と同じ場所・同じ幅"""
    cover, seam, tone = np.zeros_like(X), np.zeros_like(X), np.zeros_like(X)
    for n, (ex, ey) in enumerate(ends):
        along = np.abs((X * ex + Y * ey) / HALF - (half + S.CROSS_AT * M) * np.sign((X * ex + Y * ey) + 1e-9))
        front = (X * ex + Y * ey) > 0
        across = (Y * ex - X * ey) / HALF
        wide = half - 0.72 * M
        reach = S.CROSS_HALF * M
        on = ramp(along, reach + 0.02, reach - 0.02) * ramp(np.abs(across), wide + 0.02, wide - 0.02) * front
        unit = 2 * wide / 12
        q = across / unit + 40
        j = np.floor(q).astype(int)
        gap = np.minimum(np.minimum(q - j, j + 1 - q) * unit, np.abs(along - reach))
        new = on > cover
        cover = np.maximum(cover, on)
        seam = np.where(new, ramp(gap, 0.085, 0.03), seam)
        tone = np.where(new, rand(4, j, 0 * j + n), tone)
    return cover, seam, tone


def road_image(look, city, paths, corners, half, wear, lane, snow):
    """tools/ami_way_surface.py の road_image と同じ引数（city は今の街の道路の look）。舗装を石に替えた平面の絵"""
    edge = S.road_edge(paths, corners, half)
    into = edge.into
    ends = S.exits(paths)
    rut = np.zeros_like(X)
    wide = 0.36
    for path in wear:
        fade = 1.0
        if len(paths) == 1 and max(abs(path[0][0]), abs(path[0][1])) < HALF - 0.01:
            (ax, ay), (bx, by) = path[0][:2], path[-1][:2]
            fade = ramp(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / math.hypot(bx - ax, by - ay), 0.0, 1.6)
        rut = np.maximum(rut, fade * S.wheel_marks(S.distance(path) / lane, wide))
    if len(ends) > 2:
        rut = S.junction_ruts(tuple(ends), wide)
    rgb = paving(look, paths, ends, rut, snow)
    if look.get("cross", True) and len(ends) > 2:
        cover, seam, tone = crossing_stones(ends, half)
        flat = shown(look["flat"] + 8 * np.floor(tone * 3)) * (1 - 0.34 * seam)  # 明るさは 8 段きざみの段の真ん中に置く（境だと面がまだらになる）
        rgb = blend(rgb, tint(flat), cover)
    # 側溝: 場所・幅・石の並びは今の街の道路と同じ（境でつながる）
    gutter, tone, joint = city["gutter"]
    b = (0.2 + gutter) * M * half / (9.0 * M)
    gap, block = edge.blocks(988)
    dirt = ramp(into - b, 0.42, 0.0) * (0.55 + 0.45 * noise(23, 73))  # 側溝のきわにたまる土
    rgb = rgb * (1 - 0.20 * dirt[..., None])
    g = tone * (1 + 0.10 * block + 0.16 * (noise(17, 51) - 0.5)) * (1 - joint * ramp(gap, 0.075, 0.03))
    rgb = blend(rgb, tint(g), ramp(into, b + 0.012, b - 0.012))
    rgb *= (1 - 0.40 * ramp(np.abs(into - b), 0.045, 0.01))[..., None]
    if len(paths) > 1 or len(ends) < 2:  # マンホールも今と同じ場所
        d = np.hypot(X - S.MANHOLE[0], Y - S.MANHOLE[1])
        rgb = blend(rgb, tint(0.105 + 0 * X), ramp(d, 0.27, 0.23))
        rgb = blend(rgb, tint(0.028 + 0.034 * (np.mod(np.floor((X - S.MANHOLE[0]) / 0.13) + np.floor((Y - S.MANHOLE[1]) / 0.13), 2))), ramp(d, 0.20, 0.17))
    if snow:  # 路肩に残る雪は今の街の道路と同じ形
        w = into / lane + 0.20 * (noise(7, 61) - 0.5) + 0.12 * (noise(19, 62) - 0.5)
        cover = 0.20 * ramp(w, 1.02, 0.86) + 0.22 * ramp(w, 0.62, 0.46) + 0.24 * ramp(w, 0.32, 0.18)
        flake = noise(26, 63)[..., None]
        rgb = blend(rgb, S.SNOW_LO + (S.SNOW_HI - S.SNOW_LO) * flake, cover)
    return rgb


def level_stones(rgb, clear=(231, 255, 255)):
    """描いた後の色を、本体の 8 段きざみの色にそろえる。明るさは緑の段で決め、赤・青は緑との差を段に丸めて足す。
    赤だけが 1 段上の赤紫と、青・水色に寄る点を出さない（夜は本体の切り捨てで、さらに目立つため）。
    雪の行（下の半分）の明るい所は、今の街の道路と同じ level_track にして、雪の青みを残す"""
    import ami_way_hooks

    v = rgb.astype(np.int32)
    keep = (v == clear).all(axis=2)
    g = v[..., 1] >> 3
    dr = np.clip(np.floor((v[..., 0] - v[..., 1]) / 8 + 0.5), 0, 1).astype(int)
    db = np.clip(np.floor((v[..., 2] - v[..., 1]) / 8 + 0.5), -2, 0).astype(int)
    dr = np.where((dr > 0) & (db > -2), 0, dr)
    out = np.dstack([g + dr, g, g + db]).clip(0, 31) * 8
    bright = (g >= 17) & (np.arange(len(v)) >= len(v) // 2)[:, None]
    snow = ami_way_hooks.level_track(rgb, clear).astype(np.int32)
    snow[..., 0] = np.minimum(snow[..., 0], snow[..., 1])  # 雪の縁が桃色に寄らないように
    out = np.where(bright[..., None], snow, out)
    return np.where(keep[..., None], v, out).astype(np.uint8)
