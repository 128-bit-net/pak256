"""#209: tree.md・ground.md の dat の例を、仮の形の画像で makeobj で組む。ほかに、dat のキーを省いた物を組んで pak の中身を見る。MIT License。

リポジトリの直下で `python -X utf8 docs/records/2026-12-01_spec-tree-ground-screens/page_dat.py`（Pillow と、PATH の makeobj が要る）。
組んだ物は一時フォルダに置く。
- 各ページの例: 終了コード・Warning と ERROR の行・組んだ物
- 木の climates を省いた物と書いた物の、pak の木のノードの 6 バイト（版 2・気候・重み・季節の数）
- 地面の番号を 1 つ抜いた物の、画像の列の数
"""
import os
import re
import subprocess
import tempfile

from PIL import Image

out = tempfile.mkdtemp()


def png(name, cols, rows):
    img = Image.new("RGBA", (256 * cols, 256 * rows), (0, 0, 0, 0))
    for r in range(rows):
        for c in range(cols):
            x, y = c * 256 + 100 + 4 * c, r * 256 + 150 + 4 * r
            img.paste((60, 120, 60, 255), (x, y, x + 56, y + 42))
    img.save(os.path.join(out, name + ".png"))


def run(*args):
    r = subprocess.run(["makeobj", *args], cwd=out, capture_output=True)
    return r.returncode, (r.stdout + r.stderr).decode(errors="replace")


def build(label, text):
    with open(os.path.join(out, label + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    code, log = run("pak256", label + ".pak", label + ".dat")
    bad = [ln for ln in log.splitlines() if "warning" in ln.lower() or "error" in ln.lower()]
    print(label, code, bad, [ln.strip() for ln in log.splitlines() if "packing" in ln])


png("tree", 5, 2)
png("climate", 8, 1)
for page in ("tree", "ground"):
    with open("site/spec/%s.md" % page, encoding="utf-8") as f:
        blocks = [b for b in re.findall(r"^```\n(.*?)^```", f.read(), re.S | re.M) if b.startswith("obj=")]
    for i, block in enumerate(blocks):
        build("%s%d" % (page, i), block)

base = "obj=tree\nname=example_nc\ncopyright=x\n" + "".join("image[%d][0]=tree.0.%d\n" % (a, a) for a in range(5))
for label, text in (("tree_no_climates", base), ("tree_temperate", base + "climates=temperate\n")):
    build(label, text)
    with open(os.path.join(out, label + ".pak"), "rb") as f:
        print(label, "木のノード", [m.hex() for m in re.findall(rb"\x02\x80..\x03\x01", f.read(), re.S)])

build("tree_missing_age4", base.replace("image[4][0]=tree.0.4\n", "") + "climates=temperate\n")

gap = "obj=ground\nname=ClimateTexture\ncopyright=x\n" + "".join("Image[%d][0]=climate.0.%d\n" % (i, i) for i in (0, 1, 3, 4))
build("ground_gap", gap)
code, log = run("dump", "ground_gap.pak")
print("番号 2 を抜いた地面の画像の列:", len([ln for ln in log.splitlines() if "IMG1-node" in ln]), "（書いたのは 0・1・3・4）")
