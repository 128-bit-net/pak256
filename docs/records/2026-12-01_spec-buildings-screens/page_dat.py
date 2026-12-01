"""#208: building.md・industry.md・goods.md のコードブロックをそのまま dat にし、仮の形の画像を作って makeobj で組む。MIT License。

リポジトリの直下で `python -X utf8 docs/records/2026-12-01_spec-buildings-screens/page_dat.py`（Pillow と、PATH の makeobj が要る）。
組んだ物は一時フォルダに置く。各行は「ページ・例の番号・終了コード・Warning と ERROR の行・組んだ物」。
画面の名前の例（翻訳の 2 行）は dat ではないので飛ばす。
最後に、2×2 の産業を 256 のセルで組んだ pak と、同じ絵を 512 のセルの中ほどに置いて組んだ pak が同じかを比べる。
"""
import os
import re
import subprocess
import tempfile

from PIL import Image

out = tempfile.mkdtemp()


def block_png(name, cols, rows, cell, offset=0):
    img = Image.new("RGBA", (cell * cols, cell * rows), (0, 0, 0, 0))
    for r in range(rows):
        for i in range(cols):
            x, y = i * cell + offset + 60 + 8 * i, r * cell + offset + 150 + 8 * r
            img.paste((200, 100, 50, 255), (x, y, x + 60, y + 40))
    img.save(os.path.join(out, name + ".png"))


def makeobj(pak, dat, text):
    with open(os.path.join(out, dat), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    r = subprocess.run(["makeobj", "pak256", pak, dat], cwd=out, capture_output=True)
    log = (r.stdout + r.stderr).decode(errors="replace")
    bad = [ln for ln in log.splitlines() if "warning" in ln.lower() or "error" in ln.lower()]
    packed = [ln.strip() for ln in log.splitlines() if "packing" in ln]
    return r.returncode, bad, packed


for name, cols, rows in (("house", 2, 1), ("townhall", 2, 1), ("mine", 2, 2), ("station", 1, 1)):
    block_png(name, cols, rows, 256)
for page in ("building", "industry", "goods"):
    text = open("site/spec/%s.md" % page, encoding="utf-8").read()
    blocks = [b for b in re.findall(r"^```\n(.*?)^```", text, re.S | re.M) if b.startswith("obj=")]
    for i, block in enumerate(blocks):
        print(page, i, *makeobj("x.%s%d.pak" % (page, i), "%s_%d.dat" % (page, i), block))

# 2×2 の産業: 256 のセルと、512 のセルの中ほど（位置合わせ ,-128,-128）
industry = [b for b in re.findall(r"^```\n(.*?)^```", open("site/spec/industry.md", encoding="utf-8").read(), re.S | re.M)
            if "name=example_coal_mine" in b][0]
paks = []
for cell in (256, 512):
    block_png("mine", 2, 2, cell, 0 if cell == 256 else 128)
    text = industry
    if cell == 512:
        text = "cell_size=512\n" + re.sub(r"=(mine\.\d\.\d)", r"=\1,-128,-128", industry)
        text = text.replace("cell_size=512\nobj=factory\n", "obj=factory\ncell_size=512\n")
    pak = "x.cell%d.pak" % cell
    print("cell", cell, *makeobj(pak, "mine_cell.dat", text))
    with open(os.path.join(out, pak), "rb") as f:
        paks.append(f.read())
print("256 と 512 の pak は同じ:", paks[0] == paks[1], len(paks[0]), len(paks[1]))
