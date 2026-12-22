"""木 8 種の描き直し（#896）の大きさ・明るさ・ざらつきを測る（Pillow・PyYAML）。MIT License。

使い方（リポジトリの直下で）: python -X utf8 docs/records/2026-12-22_tree-redraw/measure.py
- 高さ・幅: 全部の見た目と育ちで、表の値（成木の値 × 育ち）からの外れの最大。5% か 1px の半分を超えた物は並べる（tools/test_trees.py が見るのは、全部の高さと成木の幅）。
- 明るさ・ざらつき（となり 3×3 の中央値との差の平均。縁の画素は除く）: 成木の夏の、今の絵（now_summer.png）と新しい絵。
"""
import os
import statistics
import sys

from PIL import Image, ImageFilter

import compose as C

sys.path.insert(0, os.path.join(C.ROOT, "tools"))
import test_trees as T  # noqa: E402


def tone(img):
    alpha = img.getchannel("A")
    g = img.convert("RGB").convert("L")
    v, md = list(g.get_flattened_data()), list(g.filter(ImageFilter.MedianFilter(3)).get_flattened_data())
    on, inner = list(alpha.get_flattened_data()), list(alpha.filter(ImageFilter.MinFilter(3)).get_flattened_data())
    return statistics.fmean(a for a, k in zip(v, on) if k), statistics.fmean(abs(a - b) for a, b, k in zip(v, md, inner) if k)


def main():
    now = Image.open(os.path.join(C.HERE, "now_summer.png")).convert("RGB")
    for i, (sp, jp) in enumerate(C.NAMES.items()):
        s, far, worst = C.SPECIES[sp], [], [0.0, 0.0]
        for look in s["looks"]:
            for age in range(5):
                b = C.cell(sp, look, age).getchannel("A").getbbox()
                for j, (got, want) in enumerate(((b[3] - b[1], s["height"] * (age + 1) / 5 * T.PX_H), (b[2] - b[0], s["width"] * (age + 1) / 5 * T.PX_W))):
                    if abs(got - want) > max(0.5, want * 0.05):
                        far.append(f"{C.LOOKS[look]} age {age} の{'高さ幅'[j * 2:j * 2 + 2 - j]} {got}px（{want:.1f}px）")
                    worst[j] = max(worst[j], abs(got - want) / want)
        a, b = tone(C.to_rgba(now.crop((i * 256, 0, i * 256 + 256, 256)))), tone(C.cell(sp, "summer", 4))
        print(f"{jp}: 外れの最大 高さ {worst[0]:.1%}・幅 {worst[1]:.1%}。明るさ {a[0]:.1f} → {b[0]:.1f}、ざらつき {a[1]:.1f} → {b[1]:.1f}。{'、'.join(far) or '外れ無し'}")


if __name__ == "__main__":
    main()
