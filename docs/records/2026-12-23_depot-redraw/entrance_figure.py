"""サイトの「運河・モノレール・車庫」の入口の図（depot-entrance.png）を、描き直した車庫の値で作り直す（#956）。MIT License。

図の描き方は docs/records/2026-12-03_canal-mono-depot-screens/compose.py のまま使い、建物の高さ・幅・壁の厚みだけを
objects/station/depots/blender/ の各モデルの値に替える。
リポジトリの直下で: python -X utf8 docs/records/2026-12-23_depot-redraw/entrance_figure.py
"""
import importlib.util
import os

from PIL import ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "entrance_base", os.path.join(HERE, "..", "2026-12-03_canal-mono-depot-screens", "compose.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

TOP = 9.18  # parts_depot.py の TOP（上を通る高架の床の下面）
# 図の車庫 → (庫の幅, 壁の厚み)。各モデルの W・H と T
SIZES = {"road": (25.4, 0.40), "rail": (25.4, 0.42), "tram": (25.4, 0.42), "canal": (22.6, 0.36), "mono": (21.2, 0.35)}


def panel(kind):
    width, wall = SIZES[kind]
    base.BUILD_HALF, base.WALL = width / 2, wall
    notes = base.Panel.notes

    def renamed(self, lines):
        h = base.ENTRANCE[kind][1]
        kept = [ln for ln in lines if not ln[0].startswith("屋根の上面")]
        kept.append((f"高さの上限 {TOP}。庫の幅 {width}、壁の厚み {wall}", base.DIM))
        kept.append((f"高さの上限と入口の上端の間 {TOP - h:.2f}m", base.DIM))
        notes(self, kept)

    base.Panel.notes = renamed
    try:
        return base.depot_panel(kind, TOP)
    finally:
        base.Panel.notes = notes


def main():
    base.SITE = True
    panels = [panel(k) for k in ("road", "rail", "tram", "canal", "mono")]
    out = base.sheet(f"4 向き・行き止まりだけ・一番高い所は {TOP} より低い", panels, head=150)
    dr = ImageDraw.Draw(out)
    base.top_view(dr, out.width - 130, 76, False)
    for y, s in ((40, "上から見た図（タイルの菱形）"), (60, "口は 1 つだけ。道は行き止まり（赤い点）"), (80, "4 向き（橙の丸が口）")):
        dr.text((out.width - 560, y), s, font=base.FS, fill=base.BLACK)
    dr.text((10, 44), "4 向き・行き止まりだけ。庫の幅と壁の厚みは種類ごとに違う。屋根の形も種類ごとに違う（灰色は、一番高い所の上限までの枠）",
            font=base.F, fill=base.BLACK)
    dr.text((10, 72), "入口の正面（入口の側から見た立面）。中に車両の断面を置いた。入口の上端は黄の点線", font=base.FS, fill=base.BLACK)
    path = os.path.normpath(os.path.join(HERE, "..", "..", "..", "site", "public", "spec", "depot-entrance.png"))
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    main()
