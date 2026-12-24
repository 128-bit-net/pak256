"""両側にホームのある駅の案 A（#1072）: 手前のホームは屋根なし（外の縁に小さい待合・植え込み・名板・街灯だけ）。MIT License。

奥のホームは今の駅の奥の向き（8〜15）と同じ物。変種は b0〜b7・f0〜f7（今の駅の向き 0〜7）と雪（`_snow`）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402

VARIANTS = V.SN.with_snow(tuple(f"{k}{i}" for i in range(8) for k in "bf"))
CELL, ORIGIN_Y = 256, 192


def build(variant):
    s = V.Stop(variant)
    V.far_platform(s)
    V.near_open(s)
    return s.finish()
