"""滑走路・誘導路・エプロンの舗装の案（#930）を描く部品（numpy と Pillow）。MIT License。

- 形（舗装の幅・線・番号・路肩の境）は、今の描く関数（objects/airport/draw_airport.py・draw_airport_large.py）を呼んで、
  どの点が何の材料かを調べて決める。写し直さないので、今の絵と必ず同じになる。絵が塗る画素も今の絵と同じ。
- 質感は 1 升（26.4m）で一周する面から取る。どの物・どの向きも同じ面の同じ位置を読むので、升の辺で必ずつながる。
- 1 升の絵が並んでも繰り返しが目立たないように、真っすぐの升には「線に沿って一様な物」（舗装の帯・タイヤの跡・油の帯）と細かい粒だけを置き、
  形の分かる物（補修の四角・染み）は、並ばない升（端・曲がり・分かれ目・隅）にだけ置く。
- 灰色は、8 段きざみに落としたときに R と G が必ず同じ段、B が決まった段だけ下になるようにそろえる（アスファルトは同じ段、コンクリートと路肩は 1 段下）。
  明るさの粒がどこで段をまたいでも、赤紫や緑のまだらが出ない。
座標は draw_airport.py と同じ（u = 東、v = 南。1 升 = 26.4m）。
"""
import functools
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools")]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


large = _load("draw_airport_large", os.path.join(ROOT, "objects", "airport", "draw_airport_large.py"))
small = large.da
from specialcolors import SPECIAL  # noqa: E402

N, E, S, W = 1, 2, 4, 8
M = 26.4                 # 1 升の m
Q = 528                  # 升の細かさ（1 目 = 5cm）
SS = 4                   # 画面の 1 画素を SS × SS 点で読む
CELL = 256
SPECIALS = np.array(sorted(SPECIAL))
CACHE = os.path.join(ROOT, "build", "pavement_ideas")

# 材料の番号
NONE, ASPHALT, SHOULDER, TAXI, APRON, WHITE, YELLOW, RED, JOINT, BASE = range(10)
C = (np.arange(Q) + 0.5) / Q
V, U = np.meshgrid(C, C, indexing="ij")     # 配列の並びは [v][u]


# ---------- 形（今の描く関数から） ----------
@functools.lru_cache(maxsize=None)
def _function(key, r):
    """物 key の、つながる向き r の升の (u, v) → 今の色。"""
    if key in small.WAYS:
        return lambda u, v: small.way_colour(key, r, u, v)
    if key in large.WAYS:
        return lambda u, v: large.way_colour(key, r, u, v)
    o = large.BUILDINGS[key]                # 端の飾り。r は (向き, x, y)
    rot, x, y = r
    f = large._frames(o["width"], o["length"])[rot][2]
    return lambda u, v: o["colour"](*f(x + u, y + v))


def _classes(key):
    """今の色 → 材料。"""
    out = {large.WHITE: WHITE, small.EDGE_LINE: WHITE, large.YELLOW: YELLOW, large.RED: RED, large.LIGHT_BASE: BASE,
           large.SHOULDER: SHOULDER, large.CONCRETE: APRON, large.JOINT: JOINT, small.ASPHALT_TAXI: TAXI, small.ASPHALT: ASPHALT}
    out[large.ASPHALT] = TAXI if key == "taxiway_large" else ASPHALT   # 大型の誘導路は、案では滑走路と違う材料にする
    return out


@functools.lru_cache(maxsize=None)
def material(key, r):
    """[v][u] の材料の番号。"""
    path = os.path.join(CACHE, f"mat_{key}_{'_'.join(map(str, r)) if isinstance(r, tuple) else r}.npy")
    if os.path.isfile(path):
        return np.load(path)
    f, cls = _function(key, r), _classes(key)
    out = np.array([[NONE if (c := f(u, v)) is None else cls[c] for u in C] for v in C], np.uint8)
    os.makedirs(CACHE, exist_ok=True)
    np.save(path, out)
    return out


@functools.lru_cache(maxsize=None)
def outline(key, r):
    """今の絵が舗装を塗る画素（下半分の 128 × 256。画素の中心が舗装の中にある所。灯の柱は数えない）。"""
    return (np.asarray(small.ground_cell(_function(key, r)))[128:] != np.array(small.CLEAR)).any(-1)


@functools.lru_cache(maxsize=None)
def now(key, r):
    """今の絵（objects/ の PNG。RGBA）。"""
    folder = key if key in small.WAYS else large.FOLDER[key]
    im = Image.open(os.path.join(ROOT, "objects", "airport", folder, key + ".png")).convert("RGB")
    if isinstance(r, tuple):                # 端の飾り: 向き 0〜3 の列は 3・4・3・4 升
        rot, x, y = r
        col, row = (0, 3, 7, 10)[rot] + x, y
    else:
        col, row = r % 4, r // 4
    art = np.asarray(im.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)))
    return Image.fromarray(np.dstack([art, ((art != np.array(small.CLEAR)).any(-1) * 255).astype(np.uint8)]))


LIGHTS = ((2, 1), (3, 0), (3, 1), (3, 2))   # 進入灯のある升（lights.py の PIECES）


def lights_sheet(work):
    """Blender で描いた灯（lights.py）を 1 枚に組む。行 0 = 夏・1 = 雪。"""
    sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
    import post
    out = Image.new("RGBA", (CELL * len(LIGHTS), CELL * 2))
    for row, w in enumerate(("", "w")):
        for i, (x, y) in enumerate(LIGHTS):
            out.paste(post.cell(os.path.join(work, f"t{x}_{y}{w}_raw.png"), CELL, rgba=True), (i * CELL, row * CELL))
    out.save(os.path.join(HERE, "lights.png"), optimize=True)


@functools.lru_cache(maxsize=None)
def lights():
    return Image.open(os.path.join(HERE, "lights.png")).convert("RGBA")


def distance(where, limit):
    """where（真偽の面）の一番近い点までの距離（m）。limit（m）より遠い所は limit。升の外は見ない。"""
    out = np.full(where.shape, limit, np.float32)
    if not where.any():
        return out
    n = int(limit / M * Q) + 1
    # 縦に近い点までの距離を求め、横へ広げる
    gap = np.full(where.shape, 1e6, np.float32)
    for axis_flip in (1, -1):
        w = where[::axis_flip]
        idx = np.where(w, np.arange(Q)[:, None], -10 ** 6)
        d = np.arange(Q)[:, None] - np.maximum.accumulate(idx, 0)
        gap = np.minimum(gap, d[::axis_flip])
    best = np.full(where.shape, 1e12, np.float32)
    for k in range(-n, n + 1):
        a, b = max(0, k), min(Q, Q + k)
        best[:, a:b] = np.minimum(best[:, a:b], gap[:, a - k:b - k] ** 2 + k * k)
    return np.minimum(np.sqrt(best) * M / Q, limit)


# ---------- 1 升で一周する面 ----------
@functools.lru_cache(maxsize=None)
def noise(seed, lo, hi, along=None, stretch=1.0):
    """波長 lo〜hi（m）の雑音。平均 0・標準偏差 1。along（"u" か "v"）の向きに stretch 倍に伸ばす。1 升で一周する。"""
    white = np.fft.fft2(np.random.default_rng(seed).standard_normal((Q, Q)))
    f = np.fft.fftfreq(Q, M / Q)
    fv, fu = np.meshgrid(f, f, indexing="ij")
    if along == "u":
        fu = fu * stretch
    elif along == "v":
        fv = fv * stretch
    k = np.hypot(fu, fv)
    k[0, 0] = 1e-9
    g = np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))
    g[0, 0] = 0
    out = np.fft.ifft2(white * g).real
    return (out / out.std()).astype(np.float32)


@functools.lru_cache(maxsize=None)
def stripes(seed, lo, hi, axis):
    """軸 axis（"ns"・"ew"）に沿って一様な、横の位置だけで変わる雑音（1 升で一周）。"""
    w = np.fft.fft(np.random.default_rng(seed).standard_normal(Q))
    k = np.abs(np.fft.fftfreq(Q, M / Q))
    k[0] = 1e-9
    g = np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))
    g[0] = 0
    s = np.fft.ifft(w * g).real
    s = s / s.std()
    return np.broadcast_to(s[None, :] if axis == "ns" else s[:, None], (Q, Q)).astype(np.float32)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def across(axis):
    return U if axis == "ns" else V


def arms(r):
    return [b for b in (N, E, S, W) if r & b]


def axis_of(key, r):
    """滑走路の長い向き。"""
    if key in large.BUILDINGS:
        return "ns" if r[0] % 2 == 0 else "ew"
    if key.startswith("runway_shoulder"):
        return large.WAYS[key]["axis"]
    if (r & (N | S)) == (N | S) or (r & (E | W)) != (E | W) and r & (N | S):
        return "ns"
    return "ew"


def grid_lines(n):
    """1 升を n × n に割る目地までの距離（m）。升の辺も目地。"""
    du, dv = (np.abs((t * n + 0.5) % 1 - 0.5) / n * M for t in (U, V))
    return np.minimum(du, dv)


def slabs(n, amount):
    """n × n の板ごとの明るさの差（平均 0）。1 枚だけ目立つ板があると升ごとに並ぶので、同じ差の板を斜めに散らす。"""
    t = np.array({3: (-1.0, 0.3, 0.7), 4: (-1.0, 0.6, -0.4, 0.8)}[n], np.float32) * amount
    return t[((U * n).astype(int) + 2 * (V * n).astype(int)) % n]


# ---------- 案の値 ----------
# 灰色の明るさは、粒の 1〜3 割が 8 段の境目をまたぐ所に置く（真ん中に置くと、ゲームの色では粒が全部消えて平らな面になる）。
IDEAS = {
    "a": dict(asphalt=85.6, taxi=133.2, apron=172.6, shoulder=157.0, grain=2.7, mottle=0.9, slab=0.6, lanes=0.8, seam=5.0,
              joint_taxi=20, joint_apron=24, wear=0.0, rubber=0.0, oil=0.0, patch=0, edge=8.0),
    "b": dict(asphalt=87.0, taxi=132.0, apron=171.2, shoulder=155.5, grain=3.0, mottle=1.2, slab=1.7, lanes=2.4, seam=8.0,
              joint_taxi=26, joint_apron=28, wear=0.32, rubber=17.0, oil=9.0, patch=1, edge=14.0),
}
IDEAS["a2"] = dict(IDEAS["a"], dark_taxi=1)  # 案 A で、大型の誘導路だけ今と同じく滑走路の材料にした物（分かれ目の比べだけに使う）
TAXI_N, APRON_N, LANE_N = 4, 3, 6           # 目地の数（1 升に）: 誘導路 6.6m・エプロン 8.8m（駅の舗装と同じ）。滑走路の舗装の帯は 4.4m
WHITE_RGB, YELLOW_RGB, RED_RGB = 228, (232, 194, 50), (216, 52, 42)
SNOW_RGB = np.array((190, 200, 215), float)      # 雪の地面（平均 (187, 197, 212)）より少し明るい


def rubber(key, r, axis):
    """タイヤの跡の強さ（0〜1）。横は 2 本の帯、縦は端の升だけ変わる。"""
    c = across(axis)
    big = key != "runway"
    if big and key != "runway_large":
        return np.zeros((Q, Q), np.float32)
    off, half = (0.17, 0.085) if big else (0.105, 0.055)
    band = np.exp(-(np.abs(np.abs(c - 0.5) - off) / half) ** 2.4) + 0.30 * np.exp(-(np.abs(c - 0.5) / 0.22) ** 4)
    streak = np.clip(0.72 + 0.34 * stripes(31, 0.25, 2.2, axis) + 0.10 * noise(32, 0.3, 1.6, "v" if axis == "ns" else "u", 9), 0.1, 1.5)
    out = band * streak
    a = arms(r)
    level = 0.62
    if len(a) == 1:
        d = large.dist_from(a[0], U, V)     # つながる辺からの距離（升）
        if big:                             # 端の升は番号と横断帯で埋まる。末端の線の手前で消える
            gain = level * (1 - smooth(0.05, 0.42, d))
        else:
            gain = level + (1 - level) * smooth(0.02, 0.25, d) - smooth(0.46, 0.80, d)
        out = out * np.clip(gain, 0, 1)
    else:
        out = out * level
    return out.astype(np.float32)


def path_distance(key, r):
    """誘導の黄色い線までの距離（m）。"""
    return distance(material(key, r) == YELLOW, 6.0)


def patches(key, r, mat):
    """形の分かる補修（案 B）。並ばない升だけに置く。[(u0, u1, v0, v1, 明るさの差)]。"""
    if key in large.BUILDINGS:
        return [(0.12, 0.45, 0.17, 0.50, 7)] if r[1:] in ((1, 0), (0, 2)) else []
    a = arms(r)
    rng = np.random.default_rng((930, sum(map(ord, key)), r))
    straight = r in (N | S, E | W, N | E | S | W, 0)
    if straight:
        return []
    if key in ("runway", "runway_large"):
        axis = axis_of(key, r)
        if len(a) == 1:
            p = large.dist_from(a[0], 0, 0), large.dist_from(a[0], 1, 1)
            lo, hi = ((0.08, 0.40) if p[0] < p[1] else (0.60, 0.92)) if key == "runway" else (0.0, 0.0)
        else:
            lo, hi = 0.24, 0.80
        k = 3 if key == "runway" else 4
        c0, c1 = k / LANE_N, (k + 1) / LANE_N
        return [] if lo == hi else [((c0, c1, lo, hi) if axis == "ns" else (lo, hi, c0, c1)) + (-8,)]
    if key in ("taxiway", "taxiway_large", "apron", "apron_line"):
        n = TAXI_N if key.startswith("taxiway") else APRON_N
        cells = [(i, j) for i in range(n) for j in range(n)
                 if (mat[int((j + 0.5) / n * Q), int((i + 0.5) / n * Q)] != NONE)]
        take = rng.permutation(len(cells))[:1 if len(a) < 3 else 2]
        return [(cells[t][0] / n, (cells[t][0] + 1) / n, cells[t][1] / n, (cells[t][1] + 1) / n, (9, -8)[q % 2]) for q, t in enumerate(take)]
    return []


def spots(key, r):
    """油の染み（案 B）。並ばない升だけに置く。0〜1。"""
    if key not in ("apron", "apron_line", "taxiway") or r in (N | S, E | W, N | E | S | W, 0):
        return None
    rng = np.random.default_rng((931, sum(map(ord, key)), r))
    out = np.zeros((Q, Q), np.float32)
    wob = noise(41, 0.6, 3.0)
    lo, hi = (0.12, 0.88) if key != "taxiway" else (0.38, 0.62)
    for _ in range(4 if key != "taxiway" else 2):
        cu, cv = rng.uniform(lo, hi, 2)
        rad = rng.uniform(0.35, 1.0)
        d = np.hypot(U - cu, V - cv) * M / rad + 0.22 * wob
        out = np.maximum(out, (1 - smooth(0.55, 1.25, d)) * rng.uniform(0.6, 1.0))
    return out


def surface(key, r, idea, season):
    """1 升の (明るさ v, 青のずれ k, 上に塗る色, その割合)。"""
    o = IDEAS[idea]
    mat = material(key, r)
    dark = o.get("dark_taxi") and key == "taxiway_large"
    if dark:
        mat = np.where(mat == TAXI, ASPHALT, mat)
    ground = mat.copy()
    # 線の下の材料: 近い舗装の材料で埋める
    if key in ("runway", "runway_large", "runway_overrun") or key.startswith("runway_shoulder") or dark:
        under = ASPHALT
    elif key in ("apron", "apron_line"):
        under = APRON
    else:
        under = TAXI
    marks = np.isin(mat, (WHITE, YELLOW, RED, JOINT))
    ground[marks] = under
    if key == "runway":                     # 脇へ出る枝の黄色の線
        ground[mat == YELLOW] = TAXI

    grain = noise(1, 0.22, 0.75) * o["grain"]
    mottle = noise(2, 1.2, 6.0) * o["mottle"]
    v = np.zeros((Q, Q), np.float32)
    k = np.full((Q, Q), -1.0, np.float32)

    # --- アスファルト（滑走路） ---
    m = ground == ASPHALT
    if m.any():
        axis = axis_of(key, r)
        c = across(axis)
        lane = np.array([0.3, -1.0, 0.6, 1.0, -0.6, -0.3])[(c * LANE_N).astype(int)] * o["lanes"]
        wiggle = 0.0 if idea == "a" else 0.10 * noise(33, 1.5, 9.0, "v" if axis == "ns" else "u", 1.0)
        seam = np.abs((c * LANE_N + 0.5) % 1 - 0.5) / LANE_N * M + wiggle
        x = o["asphalt"] + grain + mottle + lane - o["seam"] * (1 - smooth(0.05, 0.20, np.abs(seam)))
        if o["rubber"]:
            x = x - o["rubber"] * rubber(key, r, axis)
        v[m], k[m] = x[m], 0
    # --- コンクリートの板（誘導路・エプロン） ---
    for which, base, n, depth in ((TAXI, o["taxi"], TAXI_N, o["joint_taxi"]), (APRON, o["apron"], APRON_N, o["joint_apron"])):
        m = ground == which
        if not m.any():
            continue
        gl = grid_lines(n)
        x = base + grain * 0.8 + mottle + slabs(n, o["slab"])
        x = x - depth * (1 - smooth(0.07, 0.13, gl))
        if idea == "b":                      # 目地のまわりの薄い汚れ
            x = x - 3.0 * (1 - smooth(0.1, 0.9, gl + 0.25 * noise(42, 0.5, 2.5)))
        v[m] = x[m]
    # --- 路肩（目の粗い、明るい舗装。目地は無い） ---
    m = ground == SHOULDER
    if m.any():
        x = o["shoulder"] + grain * 1.15 + mottle * 1.1
        v[m] = x[m]
    m = ground == BASE
    v[m] = 124

    # --- 補修・染み・油 ---
    if o["patch"]:
        for u0, u1, v0, v1, d in patches(key, r, mat):
            inside = np.minimum(np.minimum(U - u0, u1 - U), np.minimum(V - v0, v1 - V)) * M
            m = np.isin(ground, (ASPHALT, TAXI, APRON))
            v += np.where(m, d * smooth(-0.02, 0.04, inside) - 10 * (1 - smooth(0.05, 0.16, np.abs(inside))) * (inside > -0.2), 0)
        s = spots(key, r)
        if s is not None:
            v -= np.where(np.isin(ground, (APRON, TAXI)), 20 * s, 0)
    if o["oil"] and (key.startswith("taxiway") or key == "apron_line") and "shoulder" not in key:
        d = path_distance(key, r)
        band = np.exp(-(d / 1.25) ** 2) * (0.8 + 0.16 * noise(43, 0.5, 3.0))
        v -= np.where(np.isin(ground, (APRON, TAXI)), o["oil"] * np.clip(band, 0, 1.3), 0)

    # --- 舗装の外の縁と、路肩の境 ---
    edge = distance(mat == NONE, 3.0)
    v -= o["edge"] * (1 - smooth(0.10, 0.34, edge))
    if idea == "b":                          # 縁に寄った土
        soil = 1 - smooth(0.25, 0.95, edge + 0.32 * noise(44, 0.6, 4.0))
        v -= 9 * soil
        k -= 1.0 * (soil > 0.5)
    if (ground == SHOULDER).any() and np.isin(ground, (ASPHALT, TAXI)).any():
        d = distance(np.isin(ground, (ASPHALT, TAXI)), 1.0)
        v -= np.where(ground == SHOULDER, 14 * (1 - smooth(0.06, 0.18, d)), 0)

    # --- 線 ---
    paint = np.zeros((Q, Q, 3), np.float32)
    w = np.zeros((Q, Q), np.float32)
    fade = np.ones((Q, Q), np.float32)
    if o["wear"]:
        fade = 1 - np.clip(o["wear"] * (0.85 + 0.17 * noise(45, 0.6, 2.6) + 0.15 * noise(46, 1.5, 6.0)), 0.05, 0.85)
        if np.isin(ground, (ASPHALT,)).any() and o["rubber"]:
            fade = fade - 0.28 * np.clip(rubber(key, r, axis_of(key, r)), 0, 1)
    m = mat == WHITE
    v[m] = (v + (WHITE_RGB + grain * 0.8 - v) * fade)[m]
    k[m & (fade > 0.45)] = 0
    for c, rgb in ((YELLOW, YELLOW_RGB), (RED, RED_RGB)):
        m = mat == c
        paint[m] = rgb
        w[m] = fade[m] if c == YELLOW else 1.0

    if season == "winter":
        s = snow(key, r, idea, mat, ground, edge)
        t = s * 0.94
        total = t + w * (1 - t)
        with np.errstate(invalid="ignore", divide="ignore"):
            paint = np.where(total[..., None] > 0, (paint * (w * (1 - t))[..., None] + (SNOW_RGB + grain[..., None] * 1.2) * t[..., None]) / total[..., None], 0)
        w = total
    return v, k, paint, w, mat


def snow(key, r, idea, mat, ground, edge):
    """除雪した後に残る雪（0〜1）。舗装の外の縁の低い帯と、路肩の外寄り。飛行機の通る面と線には載せない。"""
    rough = 0.80 * noise(61, 1.6, 7.0) + 0.25 * noise(62, 0.6, 2.0)
    width, swing = (0.42, 0.20) if idea == "a" else (0.62, 0.34)
    s = 1 - smooth(-0.14, 0.14, edge - width - swing * np.clip(rough, -1.6, 1.6))
    if (ground == SHOULDER).any():           # 路肩: 外へ向かって雪が増える
        x = distance(mat == NONE, 9.0)
        in_ = distance(np.isin(ground, (ASPHALT, TAXI)), 9.0)
        reach = 3.2 if idea == "a" else 4.2
        t = 1 - smooth(-0.30, 0.30, x - reach - 0.85 * np.clip(rough, -1.8, 1.8))
        s = np.where(ground == SHOULDER, np.maximum(s, t * smooth(0.6, 1.2, in_)), s)
    if idea == "b":                          # 目地と継ぎ目に残る薄い雪
        thin = smooth(0.35, 1.3, noise(63, 0.5, 2.5))
        if (ground == TAXI).any() or (ground == APRON).any():
            gl = grid_lines(TAXI_N if (ground == TAXI).any() else APRON_N)
            s = np.maximum(s, np.where(np.isin(ground, (TAXI, APRON)), 0.55 * thin * (1 - smooth(0.12, 0.40, gl)), 0))
    if key == "runway":                      # 小さい滑走路は、縁の線の外側だけを雪にして、線は隠さない
        side = small.WAYS[key]["half"] - np.abs(across(axis_of(key, r)) - 0.5)
        s = np.where((side >= 0) & (side < 0.015), 1.0, s)
    s = np.where(np.isin(mat, (WHITE, YELLOW, RED)), 0, s)
    return np.where(mat == NONE, 0, s).astype(np.float32)


# ---------- 画面へ ----------
@functools.lru_cache(maxsize=None)
def _screen():
    """画面の細かい点 → 升の面の番号。"""
    y, x = np.mgrid[0:128 * SS, 0:CELL * SS]
    a, b = ((x + 0.5) / SS - 128) / 128, ((y + 0.5) / SS) / 64
    u, v = (b + a) / 2, (b - a) / 2
    return tuple(np.clip((t * Q).astype(np.int64), 0, Q - 1) for t in (v, u))


def _shrink(f):
    s = f.shape
    return f.reshape(s[0] // SS, SS, s[1] // SS, SS, *s[2:]).sum((1, 3))


def finish(rgb, mask):
    """(128, 256, 3) の色と、塗る所 → 256 のセル（RGBA）。特別な色は青を 1 ずらす（specialcolors.safe と同じ）。"""
    c = np.clip(np.rint(rgb), 0, 255).astype(np.int64)
    hit = np.isin(c[..., 0] << 16 | c[..., 1] << 8 | c[..., 2], SPECIALS)
    c[..., 2] += np.where(hit, np.where(c[..., 2] < 255, 1, -1), 0)
    out = np.zeros((CELL, CELL, 4), np.uint8)
    out[128:, :, :3] = np.where(mask[..., None], c, 0)
    out[128:, :, 3] = mask * 255
    return Image.fromarray(out)


@functools.lru_cache(maxsize=None)
def tile(key, r, idea, season="summer"):
    """1 升の絵（RGBA）。idea は now・a・b。now は季節で変わらない（今の道に雪の絵は無い）。"""
    if idea == "now":
        return now(key, r)
    mask = outline(key, r)
    v, k, paint, w, mat = surface(key, r, idea, season)
    iv, iu = _screen()
    on = (mat[iv, iu] != NONE).astype(np.float32)
    n = np.maximum(_shrink(on), 1e-6)
    vv, kk, ww = (_shrink(f[iv, iu] * on) / n for f in (v, k, w))
    pp = _shrink((paint * w[..., None])[iv, iu] * on[..., None]) / n[..., None]
    vv = np.rint(vv)
    kk = np.rint(kk)
    low = np.floor(vv / 8) * 8              # コンクリートは、段を変えない範囲で G と B を下げて、駅の舗装 (170, 168, 160) と同じ暖かい灰にする
    warm = np.where(kk < 0, np.maximum(vv - 2, low), vv)
    grey = np.stack([vv, warm, np.where(kk < 0, np.maximum(vv - 10, low - 8) + 8 * (kk + 1), vv + 8 * kk)], -1)
    out = finish(grey * (1 - ww[..., None]) + pp, mask)
    if key == "runway_overrun" and r[0] == 3 and r[1:] in LIGHTS:
        i, row = LIGHTS.index(r[1:]), int(season == "winter")
        out.alpha_composite(lights().crop((i * CELL, row * CELL, (i + 1) * CELL, (row + 1) * CELL)))
    return out


# ---------- 書き出し ----------
# 代表の升。(物, つながる向き)。向きは 北 1・東 2・南 4・西 8 の和、端の飾りは (向き, x, y)
SHEETS = {
    "small": [("runway", E), ("runway", E | W), ("runway", W), ("runway", N | E | W),
              ("taxiway", N | S), ("taxiway", E | W), ("taxiway", N | E | S), ("taxiway", S | W),
              ("apron", N | E | S | W), ("apron", E | S | W), ("apron", N | E), ("apron", E | S)],
    "large": [("runway_shoulder_ew_n", E | W), ("runway_shoulder_ew_n", W), ("runway_shoulder_ew_n", N | W), ("runway_shoulder_ew_n", N | E),
              ("runway_large", E | W), ("runway_large", W), ("runway_large", N | E | W), ("runway_large", E),
              ("runway_shoulder_ew_s", E | W), ("runway_shoulder_ew_s", W), ("taxiway_shoulder_nw", N | S), ("taxiway_shoulder_se", N | S),
              ("taxiway_large", N | S), ("taxiway_large", E | W), ("taxiway_large", N | E | W), ("taxiway_large", S | W)],
    "overrun": [("runway_overrun", (3, x, y)) for y in range(3) for x in range(4)],
}


def main():
    if "lights" in sys.argv[1:]:
        lights_sheet(CACHE)
    for name, cells in SHEETS.items():
        for idea in ("a", "b"):
            out = Image.new("RGBA", (CELL * 4, CELL // 2 * (len(cells) // 4) * 2))
            for i, (key, r) in enumerate(cells):
                for half, season in enumerate(("summer", "winter")):
                    y = i // 4 * CELL // 2 + half * out.height // 2
                    out.paste(tile(key, r, idea, season).crop((0, 128, 256, 256)), (i % 4 * CELL, y))
            out.save(os.path.join(HERE, f"tiles_{name}_{idea}.png"), optimize=True)
            print("wrote", name, idea, flush=True)


if __name__ == "__main__":
    main()
