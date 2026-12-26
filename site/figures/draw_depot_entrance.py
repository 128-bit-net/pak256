"""車庫の入口の図（site/public/spec/depot-entrance.png）を、今の車庫の名前で描く（#1287）。MIT License。

図の描き方は docs/records/2026-12-23_depot-redraw/entrance_figure.py のまま使い、見出しの名前だけを替える。
使い方（リポジトリの直下で。Pillow が要る）:
    python -X utf8 site/figures/draw_depot_entrance.py
"""
import importlib.util
import os

from PIL import ImageDraw

RENAMES = {"運河の車庫": "船の車庫"}
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "entrance_figure",
    os.path.join(HERE, "..", "..", "docs", "records", "2026-12-23_depot-redraw", "entrance_figure.py"))
figure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(figure)

_text = ImageDraw.ImageDraw.text


def renamed_text(self, xy, text, *args, **kwargs):
    return _text(self, xy, RENAMES.get(text, text), *args, **kwargs)


if __name__ == "__main__":
    ImageDraw.ImageDraw.text = renamed_text
    figure.main()
