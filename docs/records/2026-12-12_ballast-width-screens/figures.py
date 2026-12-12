"""規格の頁の図（rail-section.png・rail-station.png）を、道床の幅を C 案（#497、判断 301）にして描き直す。MIT License。

2026-12-03 の compose.py の図を使い、道床の幅だけ替える。駅の絵はその後に線路へ寄せて描き直してあるので、ずらさない。

使い方（Pillow と、Windows の書体 meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-12_ballast-width-screens/figures.py
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("rail_spec_compose", os.path.join(HERE, "..", "2026-12-03_rail-spec-screens", "compose.py"))
compose = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compose)
compose.OPTIONS["C"].update(bed_top=2.5, bed_foot=3.1, title="線路の断面（車両の倍率 幅 ×1.40・高さ ×1.20、道床 ±2.5・±3.1）")
compose.shift_station = lambda img, o: (img, (0, 0))
compose.site_images("C")
