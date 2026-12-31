"""tool_build_factory に渡す生産量を、産業の表から出す（#1660）。MIT License。

道具に渡した数は、そのまま月の生産量になる（本体の simtool.cc）。表の productivity をそのまま渡すと、自然に建つ産業の半分以下になる。
自然に建つ産業の月の量は、（productivity + range の乱数 + 始めの農地の分）を bits_per_month に合わせて伸ばした値（simfab.cc の
fabrik_t・build・simworld.h の scale_with_month_length）。ここでは乱数の平均を使う。
"""
import glob
import os
import re


def tables(root):
    """objects/industry の表から、産業の名前 → 数値の項目。"""
    out = {}
    for path in glob.glob(os.path.join(root, "objects", "industry", "*", "*.yaml")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        name = re.search(r"(?m)^name:\s*(\S+)", text)
        values = {k: int(v) for k, v in re.findall(r"(?m)^(productivity|range|production_per_field|min_fields|start_fields):\s*(\d+)", text)}
        if name and "productivity" in values:
            out[name[1]] = values
    return out


def bits_per_month(root):
    """config/simuconf.tab の値。ゲームで効くのは保存データの値で、検証の地図（flat_512_left_v64・flat_1024_left_3）は同じ 19。"""
    with open(os.path.join(root, "config", "simuconf.tab"), encoding="utf-8") as f:
        return int(re.search(r"(?m)^\s*bits_per_month\s*=\s*(\d+)", f.read())[1])


def base_mean(table):
    """自然に建つ産業の基本の生産量（本体の prodbase）の平均。simrand(n) は 0..n-1。"""
    base = table["productivity"] + max(table.get("range", 0) - 1, 0) / 2
    if "production_per_field" in table:  # 農地は min_fields + simrand(start_fields - min_fields) 枚
        fields = table["min_fields"] + max(table["start_fields"] - table["min_fields"] - 1, 0) / 2
        base += fields * table["production_per_field"]
    return base


def monthly(root):
    """産業の名前 → 道具に渡す月の生産量（自然に建つ産業の平均と同じ）。"""
    shift = bits_per_month(root) - 18
    return {name: round(base_mean(t) * 2 ** shift) for name, t in tables(root).items()}
