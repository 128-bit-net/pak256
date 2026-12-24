"""道具の絵（停留所・駅・港・信号・空港のアイコンとカーソル）を組む部品。MIT License。

絵は 256 のセルの RGB（透明は透明色）。道具の絵の元は縮めるので、会社の色にせず描いた色で作って渡す
（docs/player-color.md）。道具の絵の地と縁は、ツールバーのアイコンと同じ部品（objects/gui/icon_parts.py）で描き、
物は FOCUS の所を大きく切り出す（#926）。
"""
import os
import sys

from PIL import Image

import specialcolors

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "objects", "gui"))
import icon_parts  # noqa: E402

CELL = 256
CLEAR = (231, 255, 255)  # 透明色（specialcolors.TRANSPARENT）
ICON_SIZE = 192  # 本体はアイコンを表示の高さ（48）に収まる倍率で縮める。192 なら 1/4 でちょうど 48 になる
CURSOR_RAISE = 16  # カーソルを上げる量（px）。本体はカーソルを 16px 下に描くので、上げた絵は置く絵と同じ位置に出る
CURSOR_APART = 44  # 同じ升を続けて押す物（信号・一方通行の標識）のカーソルを、置く絵から下へずらす量（px。#610）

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
    "train_station_elev": (0.60, 0.755, 0.545),
    "freight_station_elev": (0.605, 0.75, 0.50),
    "monorail_station": (0.645, 0.75, 0.70),
    "monorail_station_elev": (0.645, 0.755, 0.70),
    # 停留所: 屋根（小屋）1 つ
    "bus_stop": (0.350, 0.584, 0.354),
    "truck_stop": (0.335, 0.590, 0.400),
    "tram_stop": (0.400, 0.543, 0.256),
    # 港
    "quay": (0.635, 0.674, 0.635),
    "pier": (0.370, 0.745, 0.52),
    "canal_wharf": (0.325, 0.580, 0.370),
    # 空港の建物: 管制塔・照明の柱まで
    "air_stop": (0.342, 0.532, 0.645),
    "air_stop_large": (0.340, 0.520, 0.640),
    "heliport_stop": (0.344, 0.586, 0.630),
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
    """
    rgba = art.convert("RGBA")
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


def raised_apart(art):
    """同じ升を続けて押す物のカーソル: 置く絵から下へ CURSOR_APART だけずらした絵（本体の 16px 下げを引いた量で動かす）。"""
    return shifted(art, CURSOR_APART - CURSOR_RAISE)
