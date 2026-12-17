"""道具の絵（停留所・駅・港・信号・空港のアイコンとカーソル）を組む部品。MIT License。

絵は 256 のセルの RGB（透明は透明色）。道具の絵の元は縮めるので、会社の色にせず描いた色で作って渡す
（docs/player-color.md）。
"""
from PIL import Image, ImageDraw

import specialcolors

CELL = 256
CLEAR = (231, 255, 255)  # 透明色（specialcolors.TRANSPARENT）
ICON_SIZE = 192  # 本体はアイコンを表示の高さ（48）に収まる倍率で縮める。192 なら 1/4 でちょうど 48 になる
CURSOR_RAISE = 16  # カーソルを上げる量（px）。本体はカーソルを 16px 下に描くので、上げた絵は置く絵と同じ位置に出る
CURSOR_APART = 44  # 同じ升を続けて押す物（信号・一方通行の標識）のカーソルを、置く絵から下へずらす量（px。#610）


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


def tool_icon(art, bg):
    """道具の絵: 地の色の角丸の四角（192px）に、絵を収めて置く。

    絵に透明な所があると、本体は絵の見える範囲だけを縮めて置くので、アイコンの枠がずれて灰色の空きに見える（#71）。
    四角を左上の角（0, 0）から置き、見える範囲の始まりを 0 にする。四角の外と角は透明色。
    """
    safe = specialcolors.safe
    box = Image.new("RGB", (CELL, CELL), CLEAR)
    plate_mask = Image.new("L", (ICON_SIZE, ICON_SIZE), 0)
    ImageDraw.Draw(plate_mask).rounded_rectangle((0, 0, ICON_SIZE - 1, ICON_SIZE - 1), 24, fill=255)
    dark = safe(tuple(int(v * 0.65) for v in bg))
    plate = Image.new("RGB", (ICON_SIZE, ICON_SIZE), safe(bg))
    ImageDraw.Draw(plate).rounded_rectangle((0, 0, ICON_SIZE - 1, ICON_SIZE - 1), 24, outline=dark, width=4)
    box.paste(plate, (0, 0), plate_mask)
    bbox = mask(art).getbbox()
    if bbox:
        part = art.crop(bbox)
        k = min(150 / part.width, 150 / part.height)
        size = (max(1, round(part.width * k)), max(1, round(part.height * k)))
        alpha = mask(part).resize(size, Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)
        small = part.resize(size, Image.LANCZOS)
        px = small.load()
        for y in range(size[1]):
            for x in range(size[0]):
                px[x, y] = safe(px[x, y])
        box.paste(small, ((ICON_SIZE - size[0]) // 2, (ICON_SIZE - size[1]) // 2), alpha)
    return box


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
