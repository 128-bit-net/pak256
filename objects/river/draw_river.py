"""川（水の道。system_type=255）の絵と表を書き出す（docs/config.md の「川」・#158・#911）。MIT License。
絵は全部、数式で描く（numpy）。他の pak の絵は使わない。

- 地面の形は objects/ground/temperate/draw_ground.py の column_span と同じ。水は海（ground_art.py）と同じ波（コマ 0）。
  u は右下（東）、v は左下（南）。北の辺は v = 0（右上）、西の辺は u = 0（左上）。
- 川の中心線は、まっすぐ・行き止まりは直線、角（隣り合う 2 辺）はタイルの角を中心にした半径 0.5 の円弧。
- 岸の細かい凸凹・小石・波は、斜め格子の周期の面（ground_field.py）なので、辺の上でも隣の升と同じ値になり、つながる。
- 坂の岸は、まわりの地面の坂と同じ明るさ（LightTexture の光 ÷ 16）を掛ける。
- 夏の絵は季節 0、雪の絵は季節 1。雪の岸は、水ぎわまで雪が積もり、外の端は雪の地面の模様（気候 7）と同じ色になる。

使い方（numpy と Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/river/draw_river.py
"""
import functools
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OBJECTS = os.path.dirname(HERE)


def _load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(OBJECTS, *path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gr = _load("draw_ground", "ground", "temperate", "draw_ground.py")
sys.path.insert(0, os.path.join(OBJECTS, "ground", "temperate"))
import ground_art as art  # noqa: E402
import ground_field as F  # noqa: E402
from ground_field import band, mix, smooth  # noqa: E402

CELL = gr.CELL
COPYRIGHT = gr.COPYRIGHT

# 太い順（simuconf.tab の river_type[0]〜 と同じ順）。half は水面の半分の幅（タイル）。
# topspeed が 0 より大きい川だけを船が通れる（本体の water_vehicle_t::check_next_tile）。どの段も通れる。
TIERS = [
    dict(name="pak256_river_30", half=0.34, topspeed=30),
    dict(name="pak256_river_20", half=0.27, topspeed=20),
    dict(name="pak256_river_10", half=0.20, topspeed=10),
]

RIBI = ["-", "n", "e", "ne", "s", "ns", "se", "nse", "w", "nw", "ew", "new", "sw", "nsw", "sew", "nsew"]
N, E, S, W = 1, 2, 4, 8
MID = {N: (0.5, 0.0), E: (1.0, 0.5), S: (0.5, 1.0), W: (0.0, 0.5)}
CORNER = {N | E: (1.0, 0.0), S | E: (1.0, 1.0), S | W: (0.0, 1.0), N | W: (0.0, 0.0)}

# 坂の絵の番号（imageup の添字）と、四隅の高さ (sw, se, ne, nw)。本体の slope_t の north・west・east・south の順
SLOPES = {3: (1, 1, 0, 0), 6: (0, 1, 1, 0), 9: (1, 0, 0, 1), 12: (0, 0, 1, 1)}
# 坂を流れる向き（坂の上の辺と下の辺をつなぐ ribi）
SLOPE_RIBI = {3: N | S, 6: E | W, 9: E | W, 12: N | S}

BANK = 0.045  # 土の岸の幅（タイル）


def distance(ribi, u, v):
    """(u, v) から川の中心線までの距離（タイル）。u・v は配列か数。"""
    def seg(a, b):
        ax, ay = a
        dx, dy = b[0] - ax, b[1] - ay
        t = np.clip(((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.hypot(u - ax - t * dx, v - ay - t * dy)

    def arc(c):
        return np.abs(np.hypot(u - c[0], v - c[1]) - 0.5)

    sides = [s for s in (N, E, S, W) if ribi & s]
    if not sides:
        return np.hypot(u - 0.5, v - 0.5)
    if ribi in CORNER:
        return arc(CORNER[ribi])
    # 3・4 方向: 中央への直線と、隣り合う 2 辺の円弧（合流の内側を丸くする）
    best = np.minimum.reduce([seg(MID[s], (0.5, 0.5)) for s in sides])
    for pair, c in CORNER.items():
        if ribi & pair == pair:
            best = np.minimum(best, arc(c))
    return best


SUB = 3          # 1 画素を 3 × 3 の点で描いて縮める
WOBBLE = 0.035   # 岸の凸凹の上限（タイル）
FADE = 0.3           # 坂の白い筋を弱める、流れの両端の長さ（タイル）
FADE_FLOOR = 0.2     # 端に残す筋の割合（0 にすると、坂が続く所のつなぎ目が帯に見える）
FADE_STAGGER = 0.1   # 弱める長さを筋ごとにずらす幅（雑音の標準偏差あたりのタイル）


@functools.lru_cache(maxsize=None)
def fields():
    """岸の凸凹（edge・fine）・小石（clod・grit）と、坂の流れの筋（川の向きごと）と、筋の切れる所をずらす値（stagger）。どれも周期つき。"""
    return dict(edge=band(81, 9, 40, tilt=0.4), fine=band(82, 3, 9), clod=band(83, 2.0, 6), grit=band(84, 0.8, 2.4),
                streak={N | S: band(85, 2.2, 7, angle=135, stretch=7.0), E | W: band(86, 2.2, 7, angle=45, stretch=7.0)},
                stagger={N | S: band(87, 4, 12, angle=135, stretch=10.0), E | W: band(88, 4, 12, angle=45, stretch=10.0)})


def sample(torus, x, y):
    """輪の面（細かさ F.SS）を、画面の座標 (x, y) で引く。"""
    h, w = torus.shape[:2]
    return torus[np.floor(y * F.SS).astype(int) % h, np.floor(x * F.SS).astype(int) % w]


@functools.lru_cache(maxsize=None)
def ground(corners):
    """地面の形（四隅の高さ corners）の画素の、中の点 9 個ずつの地面の点と、そこの雑音・水の波。川の向き・太さ・季節によらない。"""
    sw, se, ne, nw = corners
    spans = gr.column_span(*corners)
    land = np.array([[gr.covered(spans, x, y) for x in range(CELL)] for y in range(CELL)])
    py, px = np.nonzero(land)
    sub = (np.arange(SUB * SUB) % SUB + 0.5) / SUB, (np.arange(SUB * SUB) // SUB + 0.5) / SUB
    x, y = px[:, None] + sub[0], py[:, None] + sub[1]
    # 坂は平面なので、画面の点から地面の点 (u, v) が 1 回で求まる: y = 128 + 64(u + v) - 32 × 高さ
    d, gu, gv = (x - 128) / 128, ne - nw, sw - nw
    s = (y - 128 + 32 * nw + (gu - gv) * 16 * d) / (64 - 16 * (gu + gv))
    u, v = (s + d) / 2, (s - d) / 2
    # 模様は地面の点で引く（平らなときは画面と同じ場所。坂でも隣とつながる）
    gx, gy = 128 + 128 * (u - v), 128 + 64 * (u + v)
    f = fields()
    hp, hq, _ = art.ripples(0.030, 0, gx, gy)
    return dict(px=px, py=py, u=u, v=v, gx=gx, gy=gy, hp=hp, hq=hq,
                **{k: sample(f[k], gx, gy) for k in ("edge", "fine", "clod", "grit")})


@functools.lru_cache(maxsize=None)
def course(ribi, corners):
    """(中心線からの距離（岸の凸凹を足した値）, 岸が川の右側にある度合い)。後ろは、正なら岸の面が左の太陽を向く。"""
    g = ground(corners)
    u, v = g["u"], g["v"]
    dist = distance(ribi, u, v) + np.clip(0.012 * g["edge"] + 0.006 * g["fine"], -WOBBLE, WOBBLE)
    eps = 1 / 256
    du = distance(ribi, u + eps, v) - distance(ribi, u - eps, v)
    dv = distance(ribi, u, v + eps) - distance(ribi, u, v - eps)
    return dist, (du - dv) / np.maximum(np.hypot(du, dv), 1e-6) / np.sqrt(2)


@functools.lru_cache(maxsize=None)
def snow_ground():
    """雪の地面の模様（気候 7。256×256×3）。"""
    return art.climate(7).astype(float)


def bank_colour(g, k, right, snow):
    """岸の色。k は水ぎわ 0 → 外の端 1。水ぎわへ下がる斜面なので、太陽（左）を向く側が明るい。"""
    clod, grit, fine = g["clod"], g["grit"], g["fine"]
    # 土と小石の岸: 水ぎわは濡れた砂利、上ほど乾いた土。小石の粒が見える
    bank = mix((92, 80, 60), (142, 126, 94), smooth(0.05, 0.75, k))
    stones = smooth(0.7, 1.3, clod) * (1 - 0.6 * k)
    bank = bank * (1 + 0.10 * clod + 0.05 * grit)[..., None]
    bank = bank + stones[..., None] * (np.array((168, 162, 146.)) - bank) * 0.55
    bank = bank * (1 + 0.20 * right * smooth(0.0, 0.3, k) * smooth(1.05, 0.6, k))[..., None]
    if not snow:
        return bank
    # 雪の岸: 土と石を出さず、水ぎわまで雪。雪の縁が水へ向けて丸く落ちる（日なたは白く、日陰は薄い青灰）
    flat = snow_ground()[g["py"], g["px"]][:, None, :]
    edge = smooth(1.0, 0.35, k)
    shade = np.where((right > 0)[..., None], np.array((222, 227, 234.)), np.array((168, 186, 211.)))
    drift = flat + (edge * np.abs(right) * 0.75)[..., None] * (shade - flat) + (1.0 * edge * grit)[..., None]
    lip = smooth(0.55, 0.05, k) * np.where(right > 0, 0.85, 0.5)       # 水ぎわに盛り上がった雪の白い縁
    return drift + lip[..., None] * (np.array((228, 233, 240.)) - drift)


#        浅い所の底   中ほど
BED = (((112, 112, 84), (52, 96, 112)), ((92, 122, 144), (46, 84, 106)))     # 夏・雪


def foam_fade(t, noise):
    """坂の白い筋の強さ。t は流れに沿った升の中の位置（0〜1）。両端（t = 0・1）はどの筋も FADE_FLOOR で、同じ段数の
    坂どうしはつながる（平らな升や、段数の違う坂との境には弱い差が残る）。弱める長さは筋ごとに noise でずらす（境に沿って端がそろわないように）。"""
    length = np.clip(FADE + FADE_STAGGER * noise, 0.12, 0.5)
    return FADE_FLOOR + (1 - FADE_FLOOR) * smooth(0.0, length, t) * smooth(1.0, 1.0 - length, t)


def water_colour(g, deep, ribi, steps, snow):
    """水の色。deep は水ぎわ 0 → 中心 1。底は岸の近くで透ける。坂は流れの向きの白い筋。"""
    clod, fine = g["clod"], g["fine"]
    shallow, mid = BED[snow]
    body = mix(shallow, mid, smooth(0.0, 0.42, deep)) * (1 + 0.07 * clod * smooth(0.4, 0.0, deep))[..., None]
    water = art.reflect(body, g["hp"], g["hq"], 1.8)
    water = water + smooth(0.030, 0.0, deep)[..., None] * smooth(-0.2, 1.2, fine)[..., None] * 34   # 水ぎわの細い白
    if snow:                                              # 岸に張った薄い氷
        ice = smooth(0.16, 0.05, deep + 0.05 * g["edge"]) * (0.55 if not steps else 0.25)
        water = water + ice[..., None] * (np.array((168, 188, 202.)) - water)
        rim = smooth(0.11, 0.04, deep + 0.02 * g["edge"]) * (0.9 if not steps else 0.55)   # 水ぎわまで積もった雪
        water = water + rim[..., None] * (np.array((214, 223, 235.)) - water)
    if steps:
        flow = sample(fields()["streak"][ribi], g["gx"], g["gy"])
        foam = smooth(*((0.35, 1.5) if steps == 1 else (0.0, 1.2)), flow) * smooth(0.0, 0.10, deep)
        # 升の境で筋が一直線に切れないように、流れの両端を弱める
        foam = foam * foam_fade(g["v"] if ribi == N | S else g["u"], sample(fields()["stagger"][ribi], g["gx"], g["gy"]))
        water = water + foam[..., None] * (np.array((206, 218, 224.)) - water) * (0.72 if steps == 1 else 0.80)
    return water


@functools.lru_cache(maxsize=None)
def slope_light(corners):
    """坂の地面の明るさ（5 ビット。平らが 16）。"""
    return gr.lightmap(*corners).getchannel("R").getextrema()[1] >> 3


def cell(ribi, half, snow, corners=(0, 0, 0, 0)):
    """地面の形（corners の坂）に川を塗った 1 マス。"""
    steps = max(corners)
    dist, right = course(ribi, corners)
    near = (dist < half + BANK).any(1)            # 川に掛かる画素だけを計算する
    g = {k: v[near] for k, v in ground(corners).items()}
    dist, right = dist[near], right[near]
    bank = bank_colour(g, np.clip((dist - half) / BANK, 0, 1), right, snow)
    if steps:
        bank = bank * slope_light(corners) / 16
    water = water_colour(g, np.clip((half - dist) / half, 0, 1), ribi, steps, snow)
    wet = smooth(-0.0025, 0.0025, half - dist)[..., None]
    inside = (dist < half + BANK).astype(float)
    # 縮める。半分以上が川の画素だけを残す
    share = inside.mean(1)
    rgb = ((bank * (1 - wet) + water * wet) * inside[..., None]).mean(1) / np.maximum(share, 1e-6)[..., None]
    keep = share >= 0.5
    y, x = g["py"][keep], g["px"][keep]
    out = np.zeros((CELL, CELL, 4), np.uint8)
    out[y, x, :3] = F.to_bytes(rgb[keep], F.dither_mask()[y % F.H, x])
    out[y, x, 3] = 255
    return Image.fromarray(out)


COLS = 8


def sheet(tier):
    """8 列。行 0・1 は ribi の番号順（16 枚）、行 2 は坂 4 枚と 2 段の坂 4 枚。行 3〜5 は同じ並びの雪。"""
    out = Image.new("RGBA", (CELL * COLS, CELL * 6), (0, 0, 0, 0))
    for snow in (0, 1):
        row = snow * 3
        for ribi in range(16):
            out.paste(cell(ribi, tier["half"], snow), ((ribi % COLS) * CELL, (row + ribi // COLS) * CELL))
        for i, (key, corners) in enumerate(SLOPES.items()):
            for step in (1, 2):
                col = i + (step - 1) * 4
                out.paste(cell(SLOPE_RIBI[key], tier["half"], snow, tuple(c * step for c in corners)),
                          (col * CELL, (row + 2) * CELL))
    return out


def table(tier):
    n = tier["name"]
    lines = [
        "- obj: way",
        f"  name: {n}",
        f"  copyright: {COPYRIGHT}",
        "  waytype: water",
        "  system_type: 255",
        "  cost: 0",
        "  maintenance: 0",
        f"  topspeed: {tier['topspeed']}",
        "  max_weight: 999",
        "  intro_year: 1",
        "  draw_as_ding: 1",
        "  image:            # つながる向き（n 北・e 東・s 南・w 西）ごとの絵。[0] 夏・[1] 雪",
    ]
    for i, r in enumerate(RIBI):
        lines.append(f"    \"{r}\": {{0: {n}.{i // COLS}.{i % COLS}, 1: {n}.{3 + i // COLS}.{i % COLS}}}")
    for key_name, col0, comment in (("imageup", 0, "1 段の坂"), ("imageup2", 4, "2 段の坂")):
        lines.append(f"  {key_name}:          # {comment}。3 北・6 西・9 東・12 南の坂")
        for i, key in enumerate(SLOPES):
            lines.append(f"    {key}: {{0: {n}.2.{col0 + i}, 1: {n}.5.{col0 + i}}}")
    return "\n".join(lines) + "\n"


def main():
    head = ("# 川。この表と PNG は draw_river.py が書き出す（docs/config.md の「川」）。\n"
            "# 太い順。simuconf.tab の river_type[0]〜 に同じ順で並べる。どの段も船が通れる。\n")
    for tier in TIERS:
        sheet(tier).save(os.path.join(HERE, tier["name"] + ".png"))
    with open(os.path.join(HERE, "river.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "".join(table(t) for t in TIERS))


if __name__ == "__main__":
    main()
