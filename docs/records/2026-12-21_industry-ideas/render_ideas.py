"""#790 の案を Blender で描き、敷地の全体の 1 枚（RGB・透明色 #E7FFFF）にする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る）:
    python -X utf8 docs/records/2026-12-21_industry-ideas/render_ideas.py plant a b c
    python -X utf8 docs/records/2026-12-21_industry-ideas/render_ideas.py sawmill a
途中の絵（3 倍）とログは build/industry_ideas/（git 無視）。縮め方は本番と同じ tools/blender/post.py（BOX・α ≥ 0.5・特別な色を避ける）。
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
from PIL import Image  # noqa: E402

import post  # noqa: E402

# 物: (モデル, セル, 切る高さ)
MODELS = {"plant": ("plant.py", 768, 512), "sawmill": ("sawmill.py", 512, 384)}


def main(argv):
    key, *variants = argv
    model, cell, height = MODELS[key]
    work = os.path.join(ROOT, "build", "industry_ideas", key)
    os.makedirs(work, exist_ok=True)
    for v in variants:
        t = time.time()
        log = os.path.join(work, f"{v}.log")
        with open(log, "w") as f:
            r = subprocess.run(["blender", "-b", "-P", os.path.join(ROOT, "tools", "blender", "run.py"), "--",
                                os.path.join(HERE, model), work, v], stdout=f, stderr=subprocess.STDOUT)
        if r.returncode:
            sys.exit(f"失敗: {key} {v}（{log}）")
        img = post.cell(os.path.join(work, f"{v}_raw.png"), cell)
        img.crop((0, 0, cell, height)).save(os.path.join(HERE, f"{key}_{v}.png"))
        print(f"{key}_{v}.png {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
