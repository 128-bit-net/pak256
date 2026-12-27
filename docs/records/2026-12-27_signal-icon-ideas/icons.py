"""信号と標識の道具の絵の案（#1365）を描く部品。MIT License。Pillow と numpy で動く。

今の道具の絵（objects/signal/ のシートの 192px のセル）から信号機だけを切り出し、札の印を道具のアイコンの部品
（objects/gui/icon_parts.py）で大きく描いて組み直す。座標は画面の 48px。今の絵・表・道具は書き換えない。
"""
import functools
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "objects", "gui"), os.path.join(ROOT, "objects", "signal")]
import icon_parts as ip  # noqa: E402
import signal_layout as L  # noqa: E402
import specialcolors  # noqa: E402
import tool_art  # noqa: E402

SPECS = {s["key"]: s for s in L.SIGNALS}
TRACKS = ("rail", "monorail", "narrow", "wide")
SIZE, UP = tool_art.ICON_SIZE, ip.BIG // tool_art.ICON_SIZE     # 192px と、下地への倍率
WHITE, SHADE = (244, 244, 240), (206, 210, 216)     # 札の白い面と、その陰
BLACK, EDGE = (28, 30, 35), (66, 70, 79)            # 札の黒と縁（blender/parts_signal.py の black・edge）
BLUE, RED = (24, 88, 200), (208, 40, 32)
SUFFIX = {"block": "signal", "pre": "presignal", "priority": "prioritysignal", "long": "longblocksignal", "choose": "choosesignal",
          "end": "end_of_choose", "oneway": "oneway"}


def now(key):
    """今の道具の絵（192px。RGB。角の外は透明色）。"""
    with Image.open(os.path.join(ROOT, "objects", "signal", SPECS[key]["folder"], key + ".png")) as im:
        return im.convert("RGB").crop((0, 256, SIZE, 256 + SIZE))


def plate(draw, bg):
    """地の色 bg の角の丸い地に draw(cv) の絵を重ねた、192px の道具の絵（今の tool_icon と同じ地・縁・影）。"""
    big = ip.shrink(ip.compose(draw, tool_art.ground(bg)), SIZE)
    out = Image.new("RGB", (SIZE, SIZE), tool_art.CLEAR)
    src, dst = big.load(), out.load()
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b, a = src[x, y]
            if a:
                dst[x, y] = specialcolors.safe((r, g, b))
    return out


def edge_of(shadow, reach=2):
    """影の縁から reach px の内か。"""
    pad = np.pad(shadow, reach)
    near = np.stack([pad[y:y + SIZE, x:x + SIZE] for y in range(2 * reach + 1) for x in range(2 * reach + 1)])
    return (near.max(0) > 0) & (near.min(0) < 1)


def matte(pics, bgs):
    """道具の絵（192px）から、地と影を引いた物だけの絵（RGBA）。pics は同じ物が違う地の色 bgs に載った絵の並び。

    地が 2 つ以上あれば、地の色の違いから透け具合を解く。1 つなら、地と影の色から離れた画素を絵とする
    （同じ地にだけ載せ直すので、縁に残る地の色は見えない）。
    """
    pics = np.stack([np.asarray(p, float) for p in pics])
    bare = np.stack([np.asarray(plate(lambda c: None, bg), float) for bg in bgs])
    dark = np.stack([np.full(bare.shape[1:], [int(v * 0.72) for v in tool_art.ground(bg)[1]], float) for bg in bgs])
    inside = np.zeros((SIZE, SIZE))
    inside[6:-6, 6:-6] = 1       # 地の縁と角は絵ではない
    for y in range(24):
        for x in range(24 - y):
            inside[[y, y, -1 - y, -1 - y], [x, -1 - x, x, -1 - x]] = 0
    alpha = np.zeros((SIZE, SIZE))
    for _ in range(SIZE // 5):      # 影は絵の形を右下へ 5.5px ずらした物。左上から順に決まるので、端まで届く回数だけ繰り返す
        shadow = np.zeros_like(alpha)
        for sy in (5, 6):
            for sx in (5, 6):
                shadow[sy:, sx:] += alpha[:-sy, :-sx] / 4
        back = bare + (dark - bare) * shadow[None, ..., None]
        if len(pics) > 1:
            # 絵 = aF + (1 - a)B。地どうしの差を取ると F が消える
            db, di = back - back.mean(0), pics - pics.mean(0)
            alpha = np.clip(1 - (db * di).sum((0, 3)) / np.maximum((db * db).sum((0, 3)), 1), 0, 1)
            alpha[alpha < 0.08] = 0
        else:
            # 影の縁では、地から影までの途中の色も地とみなす
            line = dark[0] - bare[0]
            t = np.clip(((pics[0] - bare[0]) * line).sum(-1) / np.maximum((line * line).sum(-1), 1), 0, 1)
            off = np.abs(pics[0] - back[0]).max(-1)
            far = np.abs(pics[0] - bare[0] - line * t[..., None]).max(-1)
            alpha = (np.where(edge_of(shadow), far, off) > 12).astype(float)
        alpha *= inside
    a = alpha[..., None]
    color = np.where(a > 0, (pics[0] - (1 - a) * back[0]) / np.maximum(a, 0.08), 0)
    return Image.fromarray(np.dstack([color.clip(0, 255), alpha * 255]).round().astype(np.uint8), "RGBA")


@functools.lru_cache(maxsize=None)
def sprite(key):
    """今の道具の絵の信号機だけ。モノレール・狭軌・広軌の絵は線路の色灯式と同じなので、4 つの地から切り出した 1 つを使う
    （路面電車の信号も形が同じ）。腕木式は線路にしか無いので、1 つの地から切り出す。"""
    spec = SPECS[key]
    group = [key] if spec["shape"] == "arm" else [f"{t}_{SUFFIX[spec['kind']]}" for t in TRACKS]
    return matte([now(k) for k in group], [SPECS[k]["bg"] for k in group])


def lit_yellow(im):
    """3 灯の信号の、点いた灯を緑から黄に替える（先行の信号に出る黄の現示）。"""
    a = np.asarray(im).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = np.clip((g - np.maximum(r, b) - 30) / 76, 0, 1)[..., None]     # (34, 214, 108) で 1
    amber = np.clip((r - b - 22) / 26, 0, 1) * (r < 130) * (g > r * 0.62)
    amber = amber[..., None]                                                  # 消えた黄の灯 (88, 72, 26) で 1
    rgb = a[..., :3]
    rgb = rgb + (np.array(L.LIT_RGB["Y"], float) - rgb) * amber
    rgb = rgb + (np.array((26, 72, 48), float) - rgb) * green
    return Image.fromarray(np.dstack([rgb, a[..., 3:]]).round().clip(0, 255).astype(np.uint8), "RGBA")


def put(c, im, x, y, k):
    """im（192px の絵の切り出し）を k 倍にし、絵の左上が画面の (x, y) に来るように置く。"""
    box = im.getbbox()
    part = im.crop(box).convert("RGBa")
    w, h = (round(v * k * UP) for v in part.size)
    c.im.alpha_composite(part.resize((w, h), Image.LANCZOS).convert("RGBA"), (round(x * ip.U), round(y * ip.U)))
    return w / ip.U, h / ip.U


# ---------------------------------------------------------------- 札の印（置いた物の札を正面から見た形。寸法の比は blender/parts_signal.py の mark・end_board・one_way_board）

def mark(c, kind, x, y, w):
    """札 kind を、左上 (x, y)・幅 w の大きさで描く。高さは札の比で決まる（mark_height）。"""
    h = mark_height(kind, w)
    if kind == "priority":      # 白い下向きの三角に、黒い三角
        s = w / 1.9

        def tri(half, top, bottom):
            return [(x + w / 2 - half * s, y + top * s), (x + w / 2 + half * s, y + top * s), (x + w / 2, y + bottom * s)]
        c.poly([(x - 1.5, y - 1), (x + w + 1.5, y - 1), (x + w / 2, y + h + 1.8)], EDGE)
        c.spoly(tri(0.95, 0, 1.5), WHITE, SHADE, 0.9)
        c.poly(tri(0.5, 0.25, 1.0), BLACK)
    elif kind == "long":        # 白地に黒い帯
        c.rect(x - 1, y - 1, x + w + 1, y + h + 1, EDGE)
        c.srect(x, y, x + w, y + h, WHITE, SHADE, 1)
        band = round(h * 0.33)
        top = y + round((h - band) / 2)
        c.rect(x - 1, top, x + w + 1, top + band, BLACK)
    elif kind == "choose":      # 黒い箱に、白い灯が「∧」に並ぶ
        c.rect(x - 1, y - 1, x + w + 1, y + h + 1, EDGE)
        c.rect(x, y, x + w, y + h, BLACK)
        s = w / 2.3
        for dx, dy in ((0, 0.45), (-0.42, 0.85), (0.42, 0.85), (-0.8, 1.30), (0.8, 1.30)):
            c.sell(x + w / 2 + dx * s, y + dy * s, 0.25 * s, (255, 255, 255), SHADE, 0.6)
    elif kind == "end":         # 白い角板に黒い ×
        c.rect(x, y, x + w, y + h, BLACK)
        c.srect(x + 2, y + 2, x + w - 2, y + h - 2, WHITE, SHADE, 0.9)
        m = w * 0.2
        for p, q in (((x + m, y + m), (x + w - m, y + h - m)), ((x + w - m, y + m), (x + m, y + h - m))):
            c.line([p, q], w * 0.125, BLACK)
    elif kind == "oneway":      # 青地に白い矢印
        c.srect(x, y, x + w, y + h, WHITE, SHADE, 0.9)
        c.rect(x + 2, y + 2, x + w - 2, y + h - 2, BLUE)
        pts = [(-0.11, 0.38), (-0.11, 0.02), (-0.33, 0.02), (0, -0.38), (0.33, 0.02), (0.11, 0.02), (0.11, 0.38)]
        c.poly([(x + w / 2 + a * w, y + h / 2 + b * h) for a, b in pts], (255, 255, 255))


def mark_height(kind, w):
    return {"priority": round(w * 1.5 / 1.9), "choose": round(w * 1.75 / 2.3)}.get(kind, w)


def post(c, y0, x=24):
    """標識の柱と台座（正面）。"""
    c.srect(x - 2, y0, x + 2, 42, ip.STN, ip.STN2, 1.2)
    c.srect(x - 6, 41, x + 6, 45, (168, 166, 160), (130, 128, 122), 1.2, 0.8)


def bare_key(spec):
    """札の付かない、同じ灯と腕の信号（札を大きく描く案で、小さい札が重なって出ないように使う）。"""
    if spec["kind"] in ("long", "choose"):
        return "rail_semaphore" if spec["shape"] == "arm" else "rail_signal"
    if spec["kind"] == "priority" and spec["shape"] != "arm":
        return "rail_presignal"
    return spec["key"]


@functools.lru_cache(maxsize=None)
def machine(key):
    """札を除いた信号機。腕木式の優先は腕の先の形が先行と違うので、腕の所だけ優先の絵、柱の下は先行の絵を使う。"""
    spec = SPECS[key]
    im = sprite(bare_key(spec))
    if key == "rail_semaphore_prioritysignal":
        low, at = sprite("rail_semaphore_presignal"), 104
        im = im.copy()
        im.paste(low.crop((0, at, SIZE, SIZE)), (0, at))
    return im


# ---------------------------------------------------------------- 案

def plan_now(key):
    return now(key)


def plan_a(key):
    """案 A: 信号機を小さく左へ寄せ、札の印を右に大きく並べる。札の無い信号は真ん中に頭を大きく置く。標識は札そのものを大きくする。"""
    spec, kind = SPECS[key], SPECS[key]["kind"]
    arm = spec["shape"] == "arm"

    def draw(c):
        if kind in ("end", "oneway"):
            post(c, 30)
            mark(c, kind, 9, 3, 30)
        elif kind in ("block", "pre"):
            im = sprite(key)
            if kind == "pre" and not arm:
                im = lit_yellow(im)
            box, k = im.getbbox(), 1.25 if arm else 1.45      # 灯の数と色が読めるように頭を大きくし、柱の下は地の縁で切る
            put(c, im, 24 - (box[2] - box[0]) * k / 8, 3, k)
        else:
            w = {"priority": 25, "long": 23, "choose": 26}[kind] - (2 if arm and kind == "priority" else 0)
            h = mark_height(kind, w)
            put(c, machine(key), 3, 4, 0.92)
            mark(c, kind, 44 - w, (42 - h) if arm else 24 - h // 2, w)
    return plate(draw, spec["bg"])


PIXEL = {     # 案 B の隅の印（1 文字 = 画面の 1px。# は白、o は黒）
    "priority": ["###################", ".#################.", ".#################.", "..##ooooooooooo##..", "...##ooooooooo##...",
                 "...###ooooooo###...", "....###ooooo###....", ".....##ooooo##.....", ".....###ooo###.....", "......#######......",
                 "......#######......", ".......#####.......", "........###........", "........###........", ".........#........."],
    "long": ["#" * 16] * 5 + ["o" * 16] * 5 + ["#" * 16] * 5,
    "choose": ["o" * 19, "oooooooo###oooooooo", "oooooooo###oooooooo", "oooooooo###oooooooo", "o" * 19, "oooo###ooooo###oooo", "oooo###ooooo###oooo", "oooo###ooooo###oooo",
               "o" * 19, "###ooooooooooooo###", "###ooooooooooooo###", "###ooooooooooooo###", "o" * 19],
    "end": ["#" * 15, "#oo#########oo#", "#ooo#######ooo#", "##ooo#####ooo##", "###ooo###ooo###", "####ooo#ooo####", "#####ooooo#####", "######ooo######", "#####ooooo#####",
            "####ooo#ooo####", "###ooo###ooo###", "##ooo#####ooo##", "#ooo#######ooo#", "#oo#########oo#", "#" * 15],
}
PIXEL["choose"] = ["o" * 21] + ["o" + r + "o" for r in PIXEL["choose"][1:-1]] + ["o" * 21]


def plan_b(key):
    """案 B: 今の道具の絵のまま、右下の隅に、道の道具の隅の印と同じ作風（白い点に 1px の縁取り）で札の印を重ねる。"""
    spec, out = SPECS[key], now(key)
    rows = PIXEL.get(spec["kind"])
    if not rows:
        return out
    u, (w, h) = SIZE // 48, (len(rows[0]), len(rows))
    x0, y0 = 48 - 3 - w, 48 - 3 - h
    on = {(x, y): ch for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."}
    ring = {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(on)
    for (x, y), ch in [*((p, "o") for p in ring), *on.items()]:
        out.paste((255, 255, 255) if ch == "#" else (12, 12, 12), ((x0 + x) * u, (y0 + y) * u, (x0 + x + 1) * u, (y0 + y + 1) * u))
    return out


def plan_c(key):
    """案 C: 札だけを大きく切り出し、信号機は上の灯（腕木は腕）だけを後ろから見せる。札の無い閉塞と先行は成り立たないので、今の絵のまま。"""
    spec, kind = SPECS[key], SPECS[key]["kind"]
    arm = spec["shape"] == "arm"
    if kind in ("block", "pre"):
        return now(key)

    def draw(c):
        if kind in ("end", "oneway"):
            mark(c, kind, 6, 6, 36)
            return
        w = {"priority": 35, "long": 28, "choose": 36}[kind]
        h = mark_height(kind, w)
        im = machine(key)
        if arm:
            im = im.crop((0, 0, SIZE, 80))
            put(c, im, 16, 2, 1.0)
        else:
            im = im.crop((0, 0, SIZE, 100))
            box = im.getbbox()
            put(c, im, 24 - (box[2] - box[0]) * 1.15 / 8, 2, 1.15)
        mark(c, kind, 24 - w / 2, 45 - h - 1, w)
    return plate(draw, spec["bg"])


PLANS = (("今", plan_now), ("案 A", plan_a), ("案 B", plan_b), ("案 C", plan_c))


# ---------------------------------------------------------------- 空港の舗装と港への当てはめ（例）

AIR, WATER = (92, 150, 80), (84, 104, 134)      # 地の色（draw_airport.py の WAY_ICON_BG、render_ports.py の ICON_BG）


def other(path, row):
    """信号のほかの物の、今の道具の絵（192px）。path は objects/ からの道。"""
    with Image.open(os.path.join(ROOT, "objects", *path.split("/"))) as im:
        return im.convert("RGB").crop((0, row * 256, SIZE, row * 256 + SIZE))


def without_l(im, bg):
    """右下の「L」の印を地で埋める（舗装だけを切り出すため）。"""
    out = im.copy()
    box = (144, 144, 180, 180)
    out.paste(plate(lambda c: None, bg).crop(box), box)
    return out


def shoulder_example(path, side):
    """路肩の例: 舗装を左上へ寄せ、右下の L を残して、路肩の付く側だけを塗った升の印を左下に大きく置く。side は "nw" か "se"。"""
    now_icon = other(path, 4)
    pave = matte([without_l(now_icon, AIR)], [AIR])

    def draw(c):
        put(c, pave, 7, 3, 0.80)
        x, y, a = 18, 34, 14     # 升の真ん中と、横の半分
        left, up, right, down = (x - a, y), (x, y - a / 2), (x + a, y), (x, y + a / 2)
        c.poly([(x - a - 2.4, y), (x, y - a / 2 - 1.3), (x + a + 2.4, y), (x, y + a / 2 + 1.3)], WHITE)
        c.poly([left, up, right, down], BLACK)
        t = 0.42
        if side == "nw":         # 路肩は画面の左上の辺
            c.poly([left, up, ip.mix(up, right, t), ip.mix(left, down, t)], ip.YEL)
        else:                    # 右下の辺
            c.poly([right, down, ip.mix(down, left, t), ip.mix(right, up, t)], ip.YEL)
    out = plate(draw, AIR)
    out.paste(now_icon.crop((144, 144, 180, 180)), (144, 144))
    return out


def crate(c, x, y, w):
    """木箱（正面。大きい岸壁に置いてある箱と同じ、斜めの筋交いの付いた板の箱）。"""
    c.srect(x, y, x + w, y + w * 0.86, ip.BRN, ip.BRN2, 1.2, 0.6)
    h, m = w * 0.86, w * 0.17
    c.line([(x + m, y + h - m), (x + w - m, y + m)], w * 0.13, ip.BRN2)
    for a, b in (((x + 1, y + 1), (x + w - 1, y + 1)), ((x + 1, y + h - 1.4), (x + w - 1, y + h - 1.4))):
        c.line([a, b], 1.8, (206, 156, 104))


def berth_example():
    """荷のある大きい岸壁の例: 岸壁を左上へ寄せ、置いてある荷（木箱）を右下に大きく出す。"""
    pave = matte([other("station/ports/large_berth_busy.png", 2)], [WATER])

    def draw(c):
        put(c, pave, 3, 4, 0.80)
        crate(c, 19, 30, 13)
        crate(c, 31, 30, 13)
        crate(c, 25, 19, 13)
    return plate(draw, WATER)
