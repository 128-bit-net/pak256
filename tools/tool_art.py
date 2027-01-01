"""道具の絵（停留所・駅・港・信号・空港のアイコンとカーソル）を組む部品。MIT License。

絵は 256 のセルの RGB（透明は透明色）。道具の絵の元は、建物の絵と同じく会社の色を入れて渡す
（縮めた後に、画面の 1px ごとに会社の色を置き直す。docs/player-color.md）。道具の絵の地と縁は、ツールバーのアイコンと同じ部品（objects/gui/icon_parts.py）で描き、
物は FOCUS の所を大きく切り出す（#926）。
"""
import os
import sys

from PIL import Image, ImageChops

import icon_color
import specialcolors

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "objects", "gui"))
import icon_parts  # noqa: E402

CELL = 256
CLEAR = (231, 255, 255)  # 透明色（specialcolors.TRANSPARENT）
SCREEN = 48  # 画面に出るアイコンの大きさ（config/menuconf.tab の icon_height）
ICON_SIZE = 192  # 本体はアイコンを表示の高さ（48）に収まる倍率で縮める。192 なら 1/4 でちょうど 48 になる
CURSOR_RAISE = 16  # カーソルを上げる量（px）。本体はカーソルを 16px 下に描くので、上げた絵は置く絵と同じ位置に出る
CURSOR_APART = 44  # 同じ升を続けて押す物（信号・一方通行の標識）の、カーソルのセルの絵を置く絵から下へずらす量（px。#610）
CURSOR_GAP = 16  # その物の、カーソルの絵の下の端と置く絵の上の端の間（px。#1162。cursor_above）

# 物 → (中心 x, 中心 y, 一辺)。道具の絵の元の幅に対する割合。一辺の四角が、道具の絵の四角いっぱいになる（外は切れる）
# 無い物（信号・標識・舗装・格納庫・車庫・大きい岸壁と桟橋）は、絵のある範囲いっぱいに収める
FOCUS = {
    # 鉄道の駅: 屋根を大きく。高架は土台の側面、モノレールは脚が入る
    "train_station": (0.637, 0.762, 0.559),
    "narrow_train_station": (0.637, 0.762, 0.559),
    "wide_train_station": (0.637, 0.762, 0.559),
    "freight_station": (0.645, 0.765, 0.53),
    "narrow_freight_station": (0.645, 0.765, 0.53),
    "wide_freight_station": (0.645, 0.765, 0.53),
    **{f"{g}train_station_wood": (0.637, 0.755, 0.559) for g in ("", "narrow_", "wide_")},      # 1900〜1949 年の古い姿（#1520）
    **{f"{g}freight_station_brick": (0.645, 0.755, 0.53) for g in ("", "narrow_", "wide_")},
    "train_station_elev": (0.60, 0.755, 0.545),
    "freight_station_elev": (0.605, 0.75, 0.50),
    "monorail_station": (0.645, 0.75, 0.70),
    "monorail_station_elev": (0.645, 0.755, 0.70),
    # 停留所: 1 升に建つ数の屋根（小屋）。バス停・荷役所は 1 つ
    "bus_stop": (0.350, 0.584, 0.354),
    "truck_stop": (0.335, 0.590, 0.400),
    "tram_stop": (0.290, 0.615, 0.470),            # 路面電車の停留所は 1 升に 2 つ建つので、2 つと間の標識（#1637）
    "bus_stop_wood": (0.350, 0.575, 0.354),      # 1900〜1949 年の古い姿（#1476）
    "truck_stop_brick": (0.335, 0.585, 0.400),
    "tram_stop_wood": (0.290, 0.607, 0.470),
    # 港
    "quay_brick": (0.635, 0.680, 0.635),
    "quay": (0.635, 0.692, 0.635),
    "quay_busy": (0.575, 0.703, 0.66),
    "quay_moor": (0.500, 0.716, 0.920),
    "pier": (0.370, 0.745, 0.52),
    "canal_wharf": (0.325, 0.580, 0.370),
    "canal_wharf_brick": (0.325, 0.580, 0.370),
    "cargo_yard_crane": (0.500, 0.503, 0.910),   # 腕の先と枠の間を空ける
    # 空港の建物: 管制塔・照明の柱まで
    "air_stop": (0.342, 0.532, 0.645),
    "air_stop_no_tower": (0.342, 0.532, 0.645),
    "air_stop_large": (0.340, 0.520, 0.640),
    "air_stop_large_busy": (0.420, 0.620, 0.560),   # 大きく置いた階段車と手荷物の列（#1494）
    "air_terminal": (0.535, 0.545, 0.500),          # ガラスのホール
    "air_terminal_pier": (0.500, 0.600, 0.800),     # 棟と両側の駐機場
    "heliport_single": (0.410, 0.630, 0.700),     # 丸と H の全体と小屋
    # 進入灯: 右下の「L」の印が灯の柱にかからないように、左上へ寄せる
    "approach_lights": (0.515, 0.745, 0.268),
}


def mask(im):
    """透明色以外を不透明にするマスク。"""
    px = im.load()
    m = Image.new("L", im.size, 0)
    mp = m.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            if px[x, y] != CLEAR:
                mp[x, y] = 255
    return m


def ground(bg):
    """地の色 bg を、色味を保った左上（明るい）から右下（暗い）への組にする。"""
    return tuple(min(255, int(v * 1.18 + 8)) for v in bg), tuple(int(v * 0.78) for v in bg)


def tool_icon(art, bg, key=None):
    """道具の絵: 地の色の角丸の四角（192px）に、物を大きく切り出して置く。

    art は道具の絵の元（大きさは自由。透明は透明色）。key が FOCUS にあれば、そこに書いた四角を切り出して四角いっぱいに置く（外は切れる）。
    無ければ、絵のある範囲を縁から 2px（48px の画面で）空けて収める。
    絵に透明な所があると、本体は絵の見える範囲だけを縮めて置くので、アイコンの枠がずれて灰色の空きに見える（#71）。
    四角を左上の角（0, 0）から置き、見える範囲の始まりを 0 にする。四角の外と角は透明色。
    会社の色の所は、画面の 1px（4 × 4 画素）をそろえて 1 つの段の色にする。本体は縮めるとき、4 × 4 の中に会社の色が 1 画素でもあれば
    その色だけを使うので、そろえないと隣の画素へ太る。地の縁（1px）には置かない。
    """
    plain, steps = icon_color.split(art)
    rgba = plain.convert("RGBA")
    rgba.putalpha(mask(art))
    box = rgba.getbbox()
    if key in FOCUS:
        cx, cy, side = (v * art.width for v in FOCUS[key])
    elif box:
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        side = max(box[2] - box[0], box[3] - box[1]) * 48 / 44
    else:
        cx, cy, side = art.width / 2, art.width / 2, art.width
    view = tuple(round(v) for v in (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2))
    pic = rgba.convert("RGBa").crop(view).resize((icon_parts.BIG, icon_parts.BIG), Image.LANCZOS).convert("RGBA")
    plate = icon_parts.shrink(icon_parts.compose(lambda c: c.im.alpha_composite(pic), ground(bg)), ICON_SIZE)
    out = Image.new("RGB", (CELL, CELL), CLEAR)
    src, dst = plate.load(), out.load()
    for y in range(ICON_SIZE):
        for x in range(ICON_SIZE):
            r, g, b, a = src[x, y]
            if a:
                dst[x, y] = specialcolors.safe((r, g, b))
    unit = ICON_SIZE // SCREEN
    inside = icon_parts._rounded(1).resize((SCREEN, SCREEN), Image.BOX).load()
    for (x, y), color in icon_color.shrunk(steps, view, SCREEN).items():
        if inside[x, y] == 255:
            out.paste(color, (x * unit, y * unit, (x + 1) * unit, (y + 1) * unit))
    return out


def shifted(art, dy):
    """セルの絵を dy（下が正）だけ動かす。動かして端から出る行に絵があれば、切れるので止める。"""
    out = Image.new("RGB", (CELL, CELL), CLEAR)
    if dy <= 0:
        lost = art.crop((0, 0, CELL, -dy))
        out.paste(art.crop((0, -dy, CELL, CELL)), (0, 0))
    else:
        lost = art.crop((0, CELL - dy, CELL, CELL))
        out.paste(art.crop((0, 0, CELL, CELL - dy)), (0, dy))
    assert dy == 0 or lost.getcolors() == [(CELL * abs(dy), CLEAR)], "カーソルを動かすと絵が切れる"
    return out


def raised(art):
    """セルの絵を CURSOR_RAISE だけ上げる。上の端の行に絵があれば、切れるので止める。"""
    return shifted(art, -CURSOR_RAISE)


def visible_box(cell):
    """セルの絵の、透明の色でない画素を囲む四角。"""
    rgb = cell.convert("RGB")
    return ImageChops.difference(rgb, Image.new("RGB", rgb.size, CLEAR)).getbbox()


def cursor_above(sheet, placed, cursor=(1, 1)):
    """カーソルの絵を置く絵の上へ逃がす位置指定の y（#1162）。cursor= の値に `,0,<これ>` を足す。

    sheet はシート（RGB。透明は CLEAR）、placed は置く絵の全部 (行, 列, 横のずれ, 縦のずれ)（ずれは地図に置くときの px）、
    cursor はカーソルのセル。本体はカーソルを CURSOR_RAISE だけ下に描くので、横の位置がカーソルと重なる置く絵の一番高い
    上の端より、カーソルの絵の下の端を CURSOR_GAP px 上にする。横に重ならない絵（反対の脇の信号）は数えない。
    """
    def box(row, col):
        return visible_box(sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)))

    left, _, right, bottom = box(*cursor)
    tops = []
    for row, col, dx, dy in placed:
        b = box(row, col)
        if b[0] + dx < right and b[2] + dx > left:
            tops.append(b[1] + dy)
    return min(tops) - CURSOR_GAP - CURSOR_RAISE - bottom


def raised_apart(art):
    """同じ升を続けて押す物のカーソル: 置く絵から下へ CURSOR_APART だけずらした絵（本体の 16px 下げを引いた量で動かす）。"""
    return shifted(art, CURSOR_APART - CURSOR_RAISE)
