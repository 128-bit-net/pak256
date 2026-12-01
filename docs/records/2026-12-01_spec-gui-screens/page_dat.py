"""#211: gui.md の dat の例を、仮の画像で makeobj で組む。MIT License。

リポジトリの直下で `python -X utf8 docs/records/2026-12-01_spec-gui-screens/page_dat.py`（Pillow と、PATH の makeobj が要る）。
組んだ物は一時フォルダに置く。終了コード・Warning と ERROR の行・組んだ物を出し、番号を抜いた menu の画像の数も出す。
`icon=`・`cursor=` の 2 行だけの例は、物の dat の一部なので組まない。
"""
import os
import re
import subprocess
import tempfile

from PIL import Image

out = tempfile.mkdtemp()


def png(name, size, cols):
    img = Image.new("RGBA", (size * cols, size), (0, 0, 0, 0))
    for c in range(cols):
        img.paste((60, 120, 60, 255), (c * size, 0, c * size + size // 2 + c, size // 2))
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


png("menu", 128, 2)
png("builder", 256, 1)
png("seasons", 16, 4)
png("sidewalk", 256, 3)
with open("site/spec/gui.md", encoding="utf-8") as f:
    blocks = [b for b in re.findall(r"^```\n(.*?)^```", f.read(), re.S | re.M) if b.startswith("obj=")]
for i, block in enumerate(blocks):
    build("gui%d" % i, block)

build("gap", "obj=menu\nname=BarTools\ncopyright=x\ncell_size=128\nImage[0]=> menu.0.0\nImage[2]=> menu.0.1\n")
code, log = run("dump", "gap.pak")
print("番号 1 を抜いた menu の画像の数:", len([ln for ln in log.splitlines() if "IMG-node" in ln]), "（書いたのは 0・2）")
code, log = run("dump", "gap.pak")
print(log[-600:])
