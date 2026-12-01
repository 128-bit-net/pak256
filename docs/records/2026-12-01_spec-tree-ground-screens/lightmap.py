"""#209: 台地と丘の角・辺の升が使う LightTexture の番号の、不透明な画素の色と数を出す。MIT License。

リポジトリの直下で `python -X utf8 docs/records/2026-12-01_spec-tree-ground-screens/lightmap.py`（Pillow が要る）。
シートは 9×9 で、番号 i の画像は i // 9 行・i % 9 列の 256px のセル。
"""
from PIL import Image

sheet = Image.open("objects/ground/temperate/texture-lightmap.png").convert("RGBA")
for i in (2, 6, 18, 54, 3, 27):
    x, y = (i % 9) * 256, (i // 9) * 256
    colors = sheet.crop((x, y, x + 256, y + 256)).getcolors(70000)
    print(i, [(c[0], n) for n, c in colors if c[3]])
