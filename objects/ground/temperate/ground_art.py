"""地面の絵の模様（気候・水・壁）を作る。絵の形とシートは draw_ground.py。MIT License。

- 気候の模様（CLIMATES）と水（water_torus）は、斜め格子の周期の輪（128 行 × 256 列。ground_field.py）で作る。
- 温帯の草だけは、Blender で描いた草の房（blender/grass_base.png。blender/render_grass.py が書く）を元にする。ほかは全部、数式。
- 見た目は案 A（docs/records/2026-12-22_ground-river-ideas.md）。草だけ、房の濃淡を弱めた（GRASS_CONTRAST）。
- どの気候も、波長 40px より長いむらを弱める（タイルごとに同じ染みが並んで見えるのを防ぐ）。
"""
import functools
import os

import numpy as np
from PIL import Image

import ground_field as F
from ground_field import band, mix, smooth

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES, DEPTHS = 8, 6


# ---------------------------------------------------------------- 気候

GRASS = (93, 124, 60)
GRASS_CONTRAST = 0.36       # 草の房の濃淡（案 A は 0.62）。小さいほど静か


def temperate(contrast=GRASS_CONTRAST):
    """草の房。Blender の絵の長い波のむらを抑え、明暗の差を弱める。
    Blender の絵には同じ草が (128, 64) ずれて 2 回写り、描画の粒だけが違うので、2 つの平均を取って周期を合わせる。"""
    with Image.open(os.path.join(HERE, "blender", "grass_base.png")) as im:
        t = np.asarray(im.convert("RGB")).astype(float)
    t = (t + np.roll(t, (F.H // 2, F.W // 2), (0, 1))) / 2
    t = F.flatten(F.match_mean(t, GRASS), 40, 0.3)
    return GRASS + (t - GRASS) * contrast


SAND = (193, 168, 118)      # 光の当たる坂（×1.19・×1.25）で赤が頭打ちにならない明るさ


def desert():
    """風の波（さざ波）。山の風下が急な波を、太陽の向きの陰で見せる。波はところどころで途切れて枝分かれする。"""
    x, y = F.grid()
    a, b = F.lattice(x, y)
    bend = band(21, 34, 100, tilt=0.6)
    phase = 2 * np.pi * (17 * a + 9 * b) + 1.5 * bend
    s = np.sin(phase)
    ripple = s + 0.28 * np.sin(2 * phase + 0.8)
    strength = 0.75 + 0.25 * np.clip(band(22, 16, 60), -2, 2)
    grit = band(23, 0.7, 2.2)
    h = 0.40 * strength * ripple + 0.10 * grit
    light = F.lit(h, ambient=0.5)
    c = mix((176, 150, 106), (200, 178, 132), 0.5 + 0.16 * ripple * strength + 0.12 * band(24, 12, 40))
    c = c * (1 + 0.62 * (light - light.mean()) + 0.035 * grit)[..., None]
    return F.flatten(F.match_mean(F.shrink(c), SAND), 40, 0.35)


SNOW = (187, 197, 212)


def snow_limit(rgb):
    """2 段の坂の明るい面で白く飛ぶ画素（赤が 200 以上）が 1 割に収まるように、明るい側だけを詰める。"""
    top = 204.0
    r = rgb[..., :1]
    return np.where(r > top - 12, rgb - (r - (top - 12)) * 0.55, rgb)


def arctic():
    """風が削った雪（風と直角に並ぶ、うろこ状の浅い段）と、ざらめの粒。段の陰は青い。"""
    drift = band(41, 9, 32, angle=58, stretch=2.4, tilt=0.2)
    grit = band(43, 0.7, 2.4)
    h = 0.62 * np.tanh(1.2 * drift) + 0.10 * band(42, 3.5, 10, angle=62, stretch=2.0) + 0.09 * grit
    light = F.lit(h, ambient=0.55)
    c = mix((140, 160, 192), (214, 219, 226), 0.64 + 1.0 * (light - light.mean()))
    return snow_limit(F.even(F.flatten(F.match_mean(F.shrink(c), SNOW), 40, 0.4)))


def calm(c, mean, contrast, keep=0.3):
    """縮めて、平均の色を合わせ、長いむらを抑え、明暗の差を contrast 倍にする（草と同じ仕上げ）。"""
    c = F.flatten(F.match_mean(F.shrink(c), mean), 40, keep)
    return np.asarray(mean, float) + (c - np.asarray(mean, float)) * contrast


def pick(seed, index, lo=0.0, hi=1.0):
    """細胞雑音の点ごとの乱数。"""
    return lo + (hi - lo) * np.random.default_rng(seed).random(int(index.max()) + 1)[index]


def dome(d, size):
    """中心からの距離 d の、丸い盛り上がり（0〜1）。"""
    return np.sqrt(np.clip(1 - (d / size) ** 2, 0, 1))


TROPIC = (62, 104, 50)


def tropic():
    """茂った下草。大小の丸い株が隙間なく重なり、株ごとに緑が違う。葉の粒が見え、株の間は暗い。"""
    d1, _, i, _, _ = F.cells(190, 101)
    d2, _, j, _, _ = F.cells(620, 102)
    leaf = band(104, 2.0, 5.5)
    h1 = dome(d1, pick(103, i, 6.5, 11.0)) * pick(105, i, 2.6, 5.0)
    h2 = dome(d2, pick(109, j, 3.2, 5.2)) * pick(106, j, 1.0, 2.8)
    h = np.maximum(h1, h2) + 0.42 * leaf
    tone = np.where(h1 > h2, pick(107, i), pick(108, j))
    c = mix((50, 92, 44), (82, 118, 50), tone + 0.16 * leaf)
    c = c * (0.60 + 0.40 * smooth(0.0, 3.0, h))[..., None]        # 株の間は光が届かない
    c = c * F.lit(h, ambient=0.5)[..., None]
    return calm(F.seen(h, c)[0], TROPIC, 0.42)


MEDITERRAN = (150, 142, 88)


def mediterran():
    """乾いた草。草の房は温帯と同じ絵を枯れ草の色に替え、房のまばらな所に赤茶の土と、石灰岩のかけらが見える。"""
    t = temperate(1.0)
    v = (t - t.mean((0, 1))).mean(-1)
    v = np.repeat(np.repeat(v / v.std(), F.SS, 0), F.SS, 1)
    d1, _, i, _, _ = F.cells(150, 112)
    d2, _, j, _, _ = F.cells(420, 113)
    grit = band(116, 0.8, 2.6)
    bare = smooth(0.35, 1.0, band(117, 7, 22) + 0.35 * band(118, 2, 6))
    grass = mix((136, 136, 82), (168, 156, 98), 0.5 + 0.25 * band(119, 6, 20)) * (1 + 0.062 * v)[..., None]
    soil = np.array((164, 130, 94.)) * (1 + 0.040 * grit + 0.02 * v)[..., None]
    c = grass + bare[..., None] * (soil - grass)
    size = np.where(pick(120, i) > 0.80, pick(121, i, 1.6, 2.6), 0.01)
    chip = np.where(pick(122, j) > 0.84, pick(123, j, 0.9, 1.5), 0.01)
    h = np.maximum(dome(d1, size) * 0.9, dome(d2, chip) * 0.6)
    lime = np.array((180, 170, 144.)) * F.lit(h, ambient=0.5)[..., None]
    c = np.where((h > 0)[..., None], lime, c * F.lit(h, ambient=0.6)[..., None])
    return F.flatten(F.match_mean(F.shrink(c), MEDITERRAN), 40, 0.3)


TUNDRA = (112, 120, 86)
MOSS, PEAT = np.array((90, 116, 66.)), np.array((136, 128, 96.))   # こけの緑の所と、枯れた所


def tundra():
    """低いこけの塊と、灰色の地衣類の斑点、間の湿った暗い土。こけの緑と枯れ草色の色むら（岩の地面と見分ける）。"""
    fuzz = band(133, 1.0, 3.2)
    lump = band(134, 5, 14, tilt=0.3) + 0.35 * band(135, 2.5, 6)
    d1, _, i, _, _ = F.cells(300, 132)
    wet = smooth(-0.55, -1.15, lump)
    h = 0.75 * np.tanh(0.9 * lump) + 0.16 * fuzz
    c = mix((98, 110, 72), (140, 126, 88), 0.5 + 0.35 * band(136, 7, 20) + 0.12 * fuzz)
    c = c + wet[..., None] * (np.array((86, 74, 60.)) - c) * 0.8
    size = np.where(pick(138, i) > 0.45, pick(137, i, 1.6, 4.2), 0.01)
    lichen = smooth(0.0, 0.5, dome(d1 + 0.7 * band(139, 1.5, 5), size)) * (1 - wet)
    c = c + lichen[..., None] * (np.array((166, 168, 148.)) - c) * 0.6
    c = c * F.lit(h, ambient=0.5)[..., None]
    c = calm(F.seen(h, c)[0], TUNDRA, 0.42)
    # 色むらは、静かにする仕上げ（calm）の後に足す（前に足すと、色の違いも弱まる）
    n = F.shrink(band(140, 14, 30) + 0.35 * band(141, 4, 9))
    patch = PEAT + smooth(-0.9, 0.9, n / n.std())[..., None] * (MOSS - PEAT)
    # 升の幅で緑の濃い所がくり返すと縦の縞に見えるので、長いむらを消す
    return F.match_mean(F.flatten(c + 0.55 * (patch - patch.mean((0, 1))), 28, 0.0), TUNDRA)


ROCKY = (132, 126, 116)


def rocky():
    """砕けた岩。大小の角ばった石が重なり、石ごとに向きと色が違う。"""
    d1, d2, i, dp, dq = F.cells(230, 151)
    e1, e2, j, ep, eq = F.cells(900, 152)
    rough = band(153, 1.0, 4.0)

    def slab(gap, index, up, vp, vq, seed, lean):
        """石 1 つの上の面（傾いた平面）。縁は落ちる。"""
        top = pick(seed, index, 0.5, 1.0) * up + vp * pick(seed + 1, index, -lean, lean) + vq * pick(seed + 2, index, -lean, lean)
        return top * smooth(0.0, 1.5, gap)

    big = slab(d2 - d1, i, 2.8, dp, dq, 154, 0.20)
    small = slab(e2 - e1, j, 1.7, ep, eq, 157, 0.25)
    use = pick(160, i) > 0.35                       # 大きい石の無い所は、小さい石が見える
    h = np.where(use, big, small) + 0.09 * rough
    tone = np.where(use, pick(161, i), pick(162, j))
    c = mix((112, 106, 98), (148, 142, 130), tone + 0.10 * rough)
    c = c * (0.55 + 0.45 * smooth(0.0, 1.2, h))[..., None]
    c = c * F.lit(h, ambient=0.5)[..., None]
    return F.even(calm(F.seen(h, c)[0], ROCKY, 0.34, 0.2))


# ---------------------------------------------------------------- 水

#          浅い → 深い（本体が使うのは 0〜4）
BODY = [(64, 116, 142), (50, 100, 134), (40, 85, 122), (32, 71, 109), (26, 58, 95), (22, 49, 84)]
HORIZON, ZENITH = np.array((196, 212, 224.)), np.array((104, 146, 188.))


@functools.lru_cache(maxsize=None)
def wave_set(seed, lo, hi, count, wind, spread, slope):
    """さざ波の組 (m, n, コマの回数, 傾き, 位相)。m・n は斜め格子の整数の波数なので周期が合い、
    コマの回数も整数なので 8 コマで元に戻る。wind は波の進む向き（度。画面の右から手前へ）。"""
    rng = np.random.default_rng(seed)
    found = []
    while len(found) < count:
        lam = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        ang = np.radians(wind + rng.normal(0, spread))
        kp, kq = np.cos(ang) / lam, np.sin(ang) / lam            # 1 / 横の px
        # x の周波数 = (m + n) / 256、y の周波数 = (m - n) / 128。q は画面の縦の 2 倍
        m, n = round((kp * 256 + kq * 2 * 128) / 2), round((kp * 256 - kq * 2 * 128) / 2)
        if (m, n) != (0, 0) and all((m, n) != f[:2] for f in found):
            found.append((m, n, 1 if lam > 11 else int(rng.integers(1, 3)), slope * rng.uniform(0.6, 1.3), rng.uniform(0, 2 * np.pi)))
    return found


def surface(waves, frame, x, y):
    """波の組の傾き (hp, hq) と高さ。"""
    a, b = F.lattice(x, y)
    hp = hq = h = 0.0
    for m, n, turns, s, ph in waves:
        kp, kq = (m + n) / 256, (m - n) / 256
        k = np.hypot(kp, kq)
        t = 2 * np.pi * (m * a + n * b - turns * frame / FRAMES) + ph
        cos = np.cos(t)
        hp, hq, h = hp + s * kp / k * cos, hq + s * kq / k * cos, h + s / (2 * np.pi * k) * np.sin(t)
    return hp, hq, h


def reflect(body, hp, hq, gain=1.0):
    """水の色に、空の映りを足す。手前へ傾いた面は水の中が見え、奥へ傾いた面は地平に近い明るい空を映す。"""
    n = np.stack([-hp, -hq, np.ones_like(hp)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    cos = np.clip(n @ F.VIEW, 0.02, 1)
    fres = np.clip(0.02 + 0.98 * (1 - cos) ** 5, 0, 1) * gain
    up = np.clip(2 * cos * n[..., 2] - F.VIEW[2], 0, 1)
    sky = HORIZON + (ZENITH - HORIZON) * np.sqrt(up)[..., None]
    fres = (0.34 * np.tanh(fres / 0.34))[..., None]        # 空の映りが白い筋にならないように頭を丸める
    return np.asarray(body, float) * (1 - fres) + sky * fres


def ripples(slope, frame, x, y):
    """海と川の水の波（波長 8〜24px）。"""
    return surface(wave_set(61, 8, 24, 34, 62, 42, slope), frame, x, y)


def water_colour(depth, waves):
    """小さな波の立つ水。波の背に空が映る。waves は ripples の値。"""
    hp, hq, h = waves
    crest = smooth(1.2, 3.2, h / h.std())
    return reflect(BODY[depth], hp, hq, 2.0) + crest[..., None] * np.array((14, 15, 14.))


@functools.lru_cache(maxsize=FRAMES)      # どの深さも同じ波を使う
def _frame(frame):
    return ripples(0.036, frame, *F.grid())


def water_raw(depth, frame):
    """水 1 コマの、輪の色（小数）。"""
    return F.even(F.shrink(water_colour(depth, _frame(frame))))


def water_torus(depth, frame):
    return F.finish(water_raw(depth, frame))


def water_base():
    """気候番号 0（水）の下絵。深さ 0 の水と同じ絵。"""
    return water_raw(0, 0)


# 本体の気候の番号の順（温帯が 4）
CLIMATES = [water_base, desert, tropic, mediterran, temperate, tundra, rocky, arctic]


def climate(index):
    """気候の模様（256×256×3 の整数）。"""
    return F.square(F.finish(CLIMATES[index]()))


# ---------------------------------------------------------------- 壁

WALL_W, WALL_H = 128, 32    # 壁の模様の 1 周期（画面の px。縦は 1 段）
WALL_LIGHT = {0: 0.78, 1: 1.0}   # 左の壁（右下を向く。日陰）と奥の壁（左下を向く。日なた）。建物の光と同じ


def wall_noise(seed, lo, hi, stretch=1.0):
    """壁の輪の雑音（細かさ SS）。stretch は横に伸ばす割合。"""
    ss = F.SS
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((WALL_H * ss, WALL_W * ss)))
    k = np.hypot(np.fft.fftfreq(WALL_W * ss, 1 / ss)[None, :] * stretch, np.fft.fftfreq(WALL_H * ss, 1 / ss)[:, None])
    k[0, 0] = 1e9
    g = np.fft.ifft2(f * np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))).real
    return g / g.std()


def _wall_grid():
    y, x = np.mgrid[0:WALL_H * F.SS, 0:WALL_W * F.SS]
    return (x + 0.5) / F.SS, (y + 0.5) / F.SS


def cliff():
    """自然の壁（Slopes）。岩の混じった土の崖: 横の割れ目で段になり、段ごとに出入りがある。上の段の下に影が落ちる。"""
    _, y = _wall_grid()
    bend = 2.2 * wall_noise(91, 12, 60, 0.6) + 0.6 * wall_noise(92, 3, 10)
    phase = (y + bend) / WALL_H * 4                  # 1 段に地層 4 つ
    layer = np.floor(phase).astype(int) % 4
    t = phase - np.floor(phase)
    out = np.array((0.9, 0.2, 0.7, 0.0))[layer] + 0.45 * wall_noise(93, 5, 18, 0.7)
    crack = smooth(0.16, 0.02, t)
    rough = wall_noise(94, 1.5, 5)
    v = 0.86 + 0.14 * out + 0.07 * rough - 0.34 * crack + 0.10 * smooth(0.16, 0.32, t) * smooth(0.6, 0.3, t)
    return mix((104, 92, 74), (146, 134, 112), 0.5 + 0.3 * wall_noise(95, 8, 30)) * v[..., None]


def concrete():
    """人工の壁（Basement）。コンクリートの擁壁: 横 32px（3.3m）ごとの継ぎ目と、縦に垂れた薄い汚れ。"""
    x, y = _wall_grid()
    joint = np.minimum(x % 32, 32 - x % 32)
    lift = np.minimum(y % 16, 16 - y % 16)           # 型枠の横の継ぎ目（16px ごと）
    panel = np.array((0.4, -0.5, 0.1, -0.2))[(x // 32).astype(int)]
    streak = wall_noise(171, 1.5, 9, 5.0)
    v = 1 + 0.012 * panel + 0.018 * wall_noise(172, 1.2, 4) + 0.022 * wall_noise(173, 8, 40) + 0.016 * streak
    v = v - 0.30 * smooth(1.0, 0.4, joint) - 0.11 * smooth(0.8, 0.2, lift)
    return np.array((158, 154, 145.)) * v[..., None]


WALLS = {"slope": cliff, "basement": concrete}


@functools.lru_cache(maxsize=None)
def wall_pattern(name):
    return F.shrink(WALLS[name]())


def wall(name, kind, mask):
    """壁 1 枚（256×256×4）。kind は 0 = 左、1 = 奥。mask は壁の形（draw_ground.py の wall_shape）。
    模様は、壁に沿って 128px・縦に 32px（1 段）の周期。

    上の縁には陰を付けない。2 段を超える壁は本体が 2 段の絵を積むので、縁の陰が壁の途中に暗い線になって出る。"""
    y, x = np.mgrid[0:256, 0:256]
    row = (y + x // 2 if kind == 0 else y - x // 2) % WALL_H
    c = wall_pattern(name)[row, x % WALL_W] * WALL_LIGHT[kind]
    out = np.zeros((256, 256, 4), np.uint8)
    out[mask, :3] = F.to_bytes(c, np.tile(F.dither_mask(), (2, 1)))[mask]
    out[mask, 3] = 255
    return out
