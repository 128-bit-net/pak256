"""Blender の 3 倍の絵を、ゲームのセル（RGB・透明色 #E7FFFF）にする後処理。MIT License。

Blender の外（Pillow・numpy だけ）で動く。tools/blender/run.py が書いた `<変種>_raw.png`（RGBA）と `<変種>_mask.png`（会社の色の段のマスク）から、
`cell()` が 1 セルの絵を作り、`sheet()` が横に並べる。決まりは docs/blender-art.md。

- 縮める: 乗算済みの α で BOX 縮小（縁に暗い輪や明るい輪が出ない）→ α ≥ 0.5 を不透明、それ以外を透明色にする（半透明を残さない。本体は半透明の画素を別の色で描くため。docs/player-color.md）。
- 特別な色: 縮めた色が会社の色・光る色の RGB に完全に一致したら、青を 1 ずらす（tools/specialcolors.py の `safe` と同じ）。
- 会社の色: マスクを縮めるときの多数決は tools/playercolor.py の `Mask.apply` に任せる。その画素は 8 段の色1 になる。
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import playercolor  # noqa: E402
from specialcolors import SPECIAL, TRANSPARENT  # noqa: E402

CLEAR = (TRANSPARENT >> 16, TRANSPARENT >> 8 & 255, TRANSPARENT & 255)
_SPECIAL_ARRAY = np.array(sorted(SPECIAL), dtype=np.int64)


def avoid_special(rgb):
    """RGB の配列（H, W, 3、uint8）で、特別な色に完全に一致した画素の青を 1 ずらす。新しい配列を返す。"""
    out = rgb.copy()
    key = (out[..., 0].astype(np.int64) << 16) | (out[..., 1].astype(np.int64) << 8) | out[..., 2].astype(np.int64)
    hit = np.isin(key, _SPECIAL_ARRAY)
    blue = out[..., 2]
    out[..., 2] = np.where(hit, np.where(blue < 255, blue + 1, blue - 1), blue)
    return out


def downsample(img, cell):
    """RGBA の絵（cell の整数倍の正方形）を cell × cell の RGB にする。(RGB 画像, 不透明の真偽の配列) を返す。"""
    img = img.convert("RGBA")
    if img.width != img.height or img.width % cell:
        raise ValueError(f"絵の大きさ {img.size} が cell {cell} の整数倍の正方形でない")
    ss = img.width // cell
    a = np.asarray(img).astype(np.float32) / 255.0
    pm = a.copy()
    pm[..., :3] *= a[..., 3:4]
    r = pm.reshape(cell, ss, cell, ss, 4).mean(axis=(1, 3))
    alpha = r[..., 3:4]
    rgb = np.where(alpha > 1e-4, r[..., :3] / np.maximum(alpha, 1e-4), 0.0)
    opaque = alpha[..., 0] >= 0.5
    out = np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8)
    out = avoid_special(out)
    out[~opaque] = CLEAR
    return Image.fromarray(out, "RGB"), opaque


def apply_mask(img, mask_path, ss):
    """マスクの画像（L。値 0 = 塗らない、1〜8 = 段 + 1）の所を会社の色1 にする。img を書き換えて返す。"""
    mask = playercolor.Mask()
    mask.im = Image.open(mask_path).convert("RGBA").getchannel("R")
    return mask.apply(img, ss, CLEAR)


def cell(raw_path, cell_px=256, mask_path=None):
    """`<変種>_raw.png`（と、あれば `<変種>_mask.png`）から 1 セルの RGB の絵を作る。"""
    raw = Image.open(raw_path)
    img, _ = downsample(raw, cell_px)
    if mask_path and os.path.isfile(mask_path):
        apply_mask(img, mask_path, raw.width // cell_px)
    return img


def sheet(cells):
    """セルの絵（同じ大きさ）を左から順に並べた 1 枚（RGB）。"""
    w, h = cells[0].size
    out = Image.new("RGB", (w * len(cells), h), CLEAR)
    for i, c in enumerate(cells):
        out.paste(c, (w * i, 0))
    return out
