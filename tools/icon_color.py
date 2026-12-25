"""会社の色の入った絵を、会社の色を残してアイコンの大きさに縮める部品（#1162。決まりは docs/player-color.md）。MIT License。

tool_art.py（192px のアイコン）と way_icons.py（48px の車庫のアイコン）が使う。
"""
from PIL import Image

from playercolor import PALETTE

SHRINK_SHARE = 0.3   # 縮めた絵で会社の色にする画素の、会社の色の割合の下限。0.5 だと細い帯（屋根の縁）が点々に途切れる（#1162）

_STEP_OF = {c: i + 1 for i, c in enumerate(PALETTE)}
_GREY = tuple(round(0.299 * r + 0.587 * g + 0.114 * b) for r, g, b in PALETTE)


def split(art):
    """会社の色の入った絵（RGB か RGBA）を、(会社の色を同じ明るさの灰にした絵, 段のマスク) に分ける（#1162）。

    会社の色の画素をそのまま縮めると、縁に混ざった青と黄が、どの会社でも変わらない色で残る。灰にした絵を縮め、`shrunk` の画素を上から置く。
    マスクは L で、値は Mask と同じ（0 = 会社の色でない、1〜8 = 色1 の段 + 1、9〜16 = 色2 の段 + 9）。会社の色が無ければ、絵は元のまま。
    """
    steps = Image.new("L", art.size)
    steps.putdata([_STEP_OF.get(c[:3], 0) for c in art.get_flattened_data()])
    if not steps.getbbox():
        return art, steps
    grey = Image.merge("RGB", [steps.point([0] + list(_GREY) + [0] * (255 - len(_GREY)))] * 3)
    plain = art.copy()
    plain.paste(grey.convert(art.mode) if art.mode != "RGBA" else Image.merge("RGBA", (*grey.split(), art.getchannel("A"))),
                mask=steps.point(lambda v: 255 if v else 0))
    return plain, steps


def shrunk(steps, view, n):
    """段のマスク steps の四角 view（絵の外へ出てよい）を n × n に縮めたとき、会社の色にする画素 {(x, y): 色}。

    縮めた 1 画素の SHRINK_SHARE 以上が会社の色の所で、一番多い段の色。
    """
    ss = 8
    big = steps.crop(view).resize((n * ss, n * ss), Image.NEAREST)
    out = {}
    if not big.getbbox():
        return out
    for y in range(n):
        for x in range(n):
            counts = big.crop((x * ss, y * ss, (x + 1) * ss, (y + 1) * ss)).histogram()[1:len(PALETTE) + 1]
            if sum(counts) >= ss * ss * SHRINK_SHARE:
                out[(x, y)] = PALETTE[counts.index(max(counts))]
    return out
