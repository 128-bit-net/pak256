"""Blender の 3 倍の絵を、ゲームのセル（RGB・透明色 #E7FFFF）にする後処理。MIT License。

Blender の外（Pillow だけ。CI の requirements と同じ）で動く。tools/blender/run.py が書いた `<変種>_raw.png`（RGBA）と `<変種>_mask.png`（会社の色の段のマスク）から、
`cell()` が 1 セルの絵を作り、`sheet()` が横に並べる。決まりは docs/blender-art.md。

- 縮める: 乗算済み（Pillow の RGBa）の α で BOX 縮小（縁に暗い輪や明るい輪が出ない）→ α ≥ 0.5 を不透明、それ以外を透明色にする（半透明を残さない。本体は半透明の画素を別の色で描くため。docs/player-color.md）。
- 特別な色: 縮めた色が会社の色・光る色の RGB に完全に一致したら、青を 1 ずらす（tools/specialcolors.py の `safe` と同じ）。
- 会社の色: マスクを縮めるときの多数決は tools/playercolor.py の `Mask.apply` に任せる。その画素は 8 段の色1 か色2 になる。
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import playercolor  # noqa: E402
from specialcolors import SPECIAL, TRANSPARENT  # noqa: E402

CLEAR = (TRANSPARENT >> 16, TRANSPARENT >> 8 & 255, TRANSPARENT & 255)


def avoid_special(img):
    """RGB の絵で、特別な色に完全に一致した画素の青を 1 ずらす。新しい画像を返す（Pillow だけ。CI は numpy を持たない）。"""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b = px[x, y]
            if (r << 16 | g << 8 | b) in SPECIAL:
                px[x, y] = (r, g, b + 1 if b < 255 else b - 1)
    return out


def downsample(img, cell, rgba=False):
    """RGBA の絵（cell の整数倍の正方形）を cell × cell にする。(画像, 不透明な画素の数) を返す。
    画像は、既定は RGB（透明な所は透明色 #E7FFFF。建物）、rgba=True なら RGBA（透明な所は (0, 0, 0, 0)。車両）。
    乗算済み（Pillow の RGBa）にして BOX で縮める。α は 0〜255 で丸めるので、α ≥ 128（0.5 以上）を不透明にする。"""
    img = img.convert("RGBA")
    if img.width != img.height or img.width % cell:
        raise ValueError(f"絵の大きさ {img.size} が cell {cell} の整数倍の正方形でない")
    small = img.convert("RGBa").reduce(img.width // cell).convert("RGBA")
    opaque = small.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    colour = avoid_special(small.convert("RGB"))  # 透明色は特別な色なので、避けるのは絵の色だけ
    out = Image.new("RGBA", small.size, (0, 0, 0, 0)) if rgba else Image.new("RGB", small.size, CLEAR)
    out.paste(colour.convert("RGBA") if rgba else colour, mask=opaque)
    return out, sum(1 for v in opaque.getdata() if v)


def apply_mask(img, mask_path, ss):
    """マスクの画像（値 0 = 塗らない、1〜8 = 色1 の段 + 1、9〜16 = 色2 の段 + 9）の所を会社の色1 か色2 にする。img（RGB か RGBA）を書き換えて返す。"""
    mask = playercolor.Mask()
    mask.im = Image.open(mask_path).convert("RGBA").getchannel("R")
    return mask.apply(img, ss, None if img.mode == "RGBA" else CLEAR)


def cell(raw_path, cell_px=256, mask_path=None, rgba=False):
    """`<変種>_raw.png`（と、あれば `<変種>_mask.png`）から 1 セルの絵を作る（rgba は downsample と同じ）。"""
    raw = Image.open(raw_path)
    img, _ = downsample(raw, cell_px, rgba)
    if mask_path and os.path.isfile(mask_path):
        apply_mask(img, mask_path, raw.width // cell_px)
    return img


def sheet(cells):
    """セルの絵（同じ大きさ・同じモード）を左から順に並べた 1 枚。"""
    w, h = cells[0].size
    out = Image.new(cells[0].mode, (w * len(cells), h), (0, 0, 0, 0) if cells[0].mode == "RGBA" else CLEAR)
    for i, c in enumerate(cells):
        out.paste(c, (w * i, 0))
    return out
