"""起動のロゴの絵（objects/gui/logo_scene.png）を Blender で描き直す（#807）。MIT License。

車両・建物のモデルが変わっても、ロゴは勝手に変わらない（絵を固定して git に入れてある）。ロゴを新しくしたいときだけ、手で流す:
    python -X utf8 objects/gui/make_logo_scene.py [--blender <Blender の実行ファイル>]
GPU で描くので、描き直すたびに画素が少し変わる。CI では流さない（Blender が無い）。流した後は draw_gui.py を流し直し、
起動の画面で確かめる（docs/gui.md の「起動のロゴ」）。blender/ の外に置き、名前を render_ で始めないのは、tools/redraw_check.py の描き直しの検査
（blender/ の render_*.py を流して git の絵と比べる）に入れないため。
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import render  # noqa: E402
import specialcolors  # noqa: E402  # tools/blender の隣の tools/ は sys.path に足す
from PIL import Image  # noqa: E402


def avoid_special_colors(path):
    """3 倍の絵にも、特別な色に当たる画素があると検査（tools/test_special_colors.py）が落ちる。当たる画素の青を 1 ずらす。"""
    im = Image.open(path).convert("RGBA")
    data = [p[:3] + (p[3],) if (p[0] << 16 | p[1] << 8 | p[2]) not in specialcolors.SPECIAL else specialcolors.safe(p[:3]) + (p[3],)
            for p in im.getdata()]
    im.putdata(data)
    im.save(path)


def main():
    blender = sys.argv[sys.argv.index("--blender") + 1] if "--blender" in sys.argv else None
    work = os.path.join(ROOT, "build", "blender", "logo")
    os.makedirs(os.path.dirname(work), exist_ok=True)  # render.run_blender がログを書く先
    cmd = render.command(render.find_blender(blender), os.path.join(HERE, "blender", "logo_scene.py"), work, ["scene"])
    render.run_blender(cmd, os.path.join(work + ".log"))
    out = os.path.join(ROOT, "objects", "gui", "logo_scene.png")
    shutil.copyfile(os.path.join(work, "scene_raw.png"), out)
    avoid_special_colors(out)
    print("書いた: objects/gui/logo_scene.png")


if __name__ == "__main__":
    main()
