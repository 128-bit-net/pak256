"""カーソルの中身の絵（#552）。画面の記号は gui_symbols.py（#943）、地面の絵と送電の印は tile_art.py。MIT License。draw_gui.py から使う。

システムのフォントは使わない（どの環境でも同じ絵になるように、図形と点の絵だけで描く）。
makeobj の特別な色は、書き出す draw_gui が draw_ground.rgba で避ける。
"""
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


# カーソルの番号（menuconf.tab の general_tool の 2 つめ）→ 菱形の真ん中の中身。ここにも CORNER_CURSORS にも無い番号は枠だけ
CURSORS = {0: ip.query, 1: _remove, 4: ip.landform, 5: ip.flag, 6: ip.transformer, 7: ip.padlock, 8: ip.big_house, 9: ip.big_tree,
           11: _climate, 12: _schedule_add, 13: ip.buy_house, 14: _schedule_insert}
CURSOR_SIZE = 84    # 中身の一辺（px）
# 土地を上げる（2）・下げる（3）。升ではなく 1 つの角を動かすので、中身を置かず、動く角に印を付ける（#1162）。値は矢印の向き（度。0 = 上）
CORNER_CURSORS = {2: 0, 3: 180}
CORNER = (128, 129)  # 動く角（升の画面の上の頂点。地図をどう回しても同じ）の、カーソルの絵の中の位置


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


def corner_cursor(n):
    """土地を上げる・下げるの印を描いた TILE 四方の絵。動く角に橙の点と、動く向きの矢印（下向きは、下がった角の地面に重なる）。"""
    im = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    turn, span = CORNER_CURSORS[n], 192  # 下地の一辺（px）。at の倍率で、下の座標は 1 = 1px

    def put(draw):
        cv = ip.Cv()
        draw(cv.at(24, 24, 48 / span))
        sym = ip.shrink(cv.im, span)
        a, (x, y) = sym.getchannel("A"), (CORNER[0] - span // 2, CORNER[1] - span // 2)
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if dx * dx + dy * dy <= 10:
                    im.paste((24, 24, 24, 255), (x + dx, y + dy), a)
        im.paste(sym, (x, y), a)

    def dot(c):
        c.ell(0, 0, 8.5, ip.W)
        c.sell(0, 0, 5.5, ip.ORG, ip.ORG2, 0.35)

    put(lambda c: ip.arrow(c, 0, 35 if turn else -35, turn, 42, 13, 17, 19, ip.W, ip.W2))
    put(dot)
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


