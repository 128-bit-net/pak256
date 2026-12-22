"""カーソルの中身・送電の印・地面の模様の絵（#552）。画面の記号は gui_symbols.py（#943）。MIT License。draw_gui.py から使う。

システムのフォントは使わない（どの環境でも同じ絵になるように、図形と点の絵だけで描く）。
makeobj の特別な色は、書き出す draw_gui が draw_ground.rgba で避ける。
"""
import random

from PIL import Image, ImageDraw, ImageFilter

import icon_parts as ip

T = 256


# ---------------------------------------------------------------- 道具のカーソルの中身（部品と座標は icon_parts。画面の 48px の座標）

def _remove(c):
    ip.cross(c, ip.RED, ip.RED2)


def _climate(c):
    """気候: 太陽と雪の結晶。"""
    for i in range(8):
        c.line([ip.rot((17, 2), (17, 17), i * 45), ip.rot((17, 5.4), (17, 17), i * 45)], 3, ip.YEL)
    c.sell(17, 17, 7.8, ip.YEL, ip.YEL2, 1.4)
    ip.snowflake(c.at(18.6, 18.6, 0.6))


def _stop(c, x, y):
    c.ell(x, y, 6, ip.W)
    c.ell(x, y, 4.2, ip.ORG)


def _schedule_add(c):
    """ダイヤの編集の「駅を追加」: 経路の先に +。"""
    c.sline([(9, 38), (21, 16)], 4.4, ip.W, ip.W2)
    _stop(c, 9, 38)
    _stop(c, 21, 16)
    ip.badge(c, "plus")


def _schedule_insert(c):
    """ダイヤの編集の「駅を挿入」: 2 つの駅の間へ下りる矢印。"""
    c.sline([(9, 37), (39, 37)], 4.4, ip.W, ip.W2)
    _stop(c, 9, 37)
    _stop(c, 39, 37)
    ip.arrow(c, 24, 17, 180, 28, 7, 10, 10.5, (92, 196, 100), (48, 132, 62))


# カーソルの番号（menuconf.tab の general_tool の 2 つめ）→ 中身。ここに無い番号は枠だけ
CURSORS = {0: ip.query, 1: _remove, 2: ip.raise_land, 3: ip.lower_land, 4: ip.landform, 5: ip.flag, 7: ip.padlock, 8: ip.big_house, 9: ip.big_tree,
           11: _climate, 12: _schedule_add, 13: ip.buy_house, 14: _schedule_insert}
CURSOR_SIZE = 84    # 中身の一辺（px）


def cursor_symbol(n, center):
    """番号 n の中身に濃い縁取りを付けた TILE 四方の絵。center は中身の中心。"""
    im = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    if n not in CURSORS:
        return im
    cv = ip.Cv()
    CURSORS[n](cv)
    sym = ip.shrink(cv.im, CURSOR_SIZE)
    a = sym.getchannel("A")
    pos = (center[0] - CURSOR_SIZE // 2, center[1] - CURSOR_SIZE // 2)
    mask = Image.new("L", (T, T), 0)
    mask.paste(a, pos)
    im.paste((24, 24, 24, 255), mask=mask.filter(ImageFilter.MaxFilter(7)))
    im.paste(sym, pos, a)
    return im


def corner_marks(thick, keep):
    """枠の太い輪郭 thick から 4 隅のかぎだけを残し、濃い縁取りを付ける（縁取りは菱形の外へ 2px 出る）。

    keep（菱形の外の端の細い枠）には縁取りを重ねない。
    """
    corners = Image.new("L", (T, T), 0)
    d = ImageDraw.Draw(corners)
    for cx, cy, rx, ry in ((0, 192, 54, 34), (255, 192, 54, 34), (128, 128, 50, 34), (128, 255, 50, 34)):
        d.rectangle((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    empty = Image.new("L", (T, T), 0)
    a = Image.composite(thick.getchannel("A"), empty, corners)
    edge = Image.composite(empty, a.filter(ImageFilter.MaxFilter(5)), keep.getchannel("A"))
    out = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    out.paste((24, 24, 24, 255), mask=edge)
    out.paste(thick, mask=a)
    return out


# ---------------------------------------------------------------- 送電の印

def power_mark(frame, source):
    """稲妻の印。source は発電所（右下の三角が上向き）、違えば使う側（下向き）。frame 0 は止まっている（くすんだ色）。"""
    im = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    col = (255, 214, 0) if source else (90, 200, 255)
    if not frame:
        col = tuple(v // 2 for v in col)
    mask = Image.new("L", (T, T), 0)
    ImageDraw.Draw(mask).polygon([(138, 158), (108, 198), (126, 198), (116, 232), (152, 186), (132, 186), (150, 158)],
                                 fill=255)
    im.paste((20, 20, 20, 255), mask=mask.filter(ImageFilter.MaxFilter(9)))
    im.paste((*col, 255), mask=mask)
    tri = [(168, 196), (180, 214), (156, 214)] if source else [(168, 214), (180, 196), (156, 196)]
    ImageDraw.Draw(im).polygon(tri, fill=(*col, 255), outline=(20, 20, 20, 255))
    return im


# ---------------------------------------------------------------- 地面の模様（平らなタイルの座標で描く）

def uv(u, v):
    """タイルの面の座標（0..1）→ 画面。"""
    return (128 + (u - v) * 128, 128 + (u + v) * 64)


def noise(im, seed, amp):
    """絵のある画素の明るさを少しずつ散らす（決まった乱数）。"""
    rnd = random.Random(seed)
    px = im.load()
    for y in range(T):
        for x in range(T):
            r, g, b, a = px[x, y]
            if a:
                n = rnd.randint(-amp, amp)
                px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)), a)
    return im


def site_overlay():
    """建てた直後の地面に重ねる、土の塊と黄色い柵。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(5)
    for _ in range(26):
        x, y = uv(rnd.uniform(.15, .85), rnd.uniform(.15, .85))
        r = rnd.randint(2, 5)
        d.ellipse((x - r, y - r / 2, x + r, y + r / 2), fill=(118, 86, 54, 255))
    pts = [uv(.08, .08), uv(.92, .08), uv(.92, .92), uv(.08, .92)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        d.line((a[0], a[1] - 9, b[0], b[1] - 9), fill=(240, 180, 30, 255), width=4)
        for k in range(5):
            x, y = a[0] + (b[0] - a[0]) * k / 4, a[1] + (b[1] - a[1]) * k / 4
            d.line((x, y - 9, x, y), fill=(60, 60, 60, 255), width=4)
    return lay


def grid_overlay(color, n=4):
    """面を n×n に分ける薄い線。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(1, n):
        d.line((*uv(k / n, .06), *uv(k / n, .94)), fill=(*color, 255), width=2)
        d.line((*uv(.06, k / n), *uv(.94, k / n)), fill=(*color, 255), width=2)
    return lay


def paving_overlay(joint, n=10):
    """敷石の目地（段ごとに半分ずらす）。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(n):
        d.line((*uv(k / n, 0), *uv(k / n, 1)), fill=(*joint, 255), width=2)
        for j in range(n):
            v = (j + (0.5 if k % 2 else 0)) / n
            d.line((*uv(k / n, v), *uv((k + 1) / n, v)), fill=(*joint, 255), width=2)
    return lay


def rock_overlay():
    """岩肌の石の散らばり。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(7)
    for _ in range(90):
        x, y = uv(rnd.uniform(0, 1), rnd.uniform(0, 1))
        r = rnd.randint(4, 12)
        col = rnd.choice([(92, 80, 72), (66, 56, 52), (100, 90, 82), (58, 50, 46)])
        d.polygon([(x - r, y), (x - r // 3, y - r // 2), (x + r, y - r // 4), (x + r // 2, y + r // 2)],
                  fill=(*col, 255), outline=(46, 38, 34, 255))
    return lay


def on_slope(lay, flat, slope):
    """平らな面に描いた模様を、列ごとに坂の面（column_span の上端と下端）へ移す。"""
    out = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    src, dst = lay.load(), out.load()
    for x, ((t0, b0), (t, b)) in enumerate(zip(flat, slope)):
        if b <= t:
            continue
        for y in range(max(0, int(t)), min(T, int(b) + 1)):
            v = int(t0 + (y - t) / (b - t) * (b0 - t0))
            if 0 <= v < T:
                dst[x, y] = src[x, v]
    return out


def clip_over(base, lay):
    """lay を base の絵のある所にだけ重ねる（地面の形は変えない）。"""
    a = Image.composite(lay.getchannel("A"), Image.new("L", (T, T), 0), base.getchannel("A"))
    lay = lay.copy()
    lay.putalpha(a)
    out = base.copy()
    out.alpha_composite(lay)
    return out
