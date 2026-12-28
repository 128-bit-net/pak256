"""空港の舗装（pak256_airport_paving）のモデル: 大型の駐機場と同じ舗装だけの升（#1449）。MIT License。"""
from parts_airport import PLACE_EDGE, Site, apron_full, variants

CELL, ORIGIN_Y = 256, 192
VARIANTS = variants("a")


def build(variant):
    sc = Site(variant, PLACE_EDGE)
    apron_full(sc)
    return sc.finish()
