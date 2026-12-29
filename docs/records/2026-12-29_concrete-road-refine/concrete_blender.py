"""コンクリートの道の案のシートを描く（Blender の中で動く。draw_rounds.py が呼ぶ）。MIT License。#1530。

本番の tools/ami_way_blender.py をそのまま流し、MIDS["concrete"] の値だけを、ラウンドの土台（picks.BASE）に環境変数 CONCRETE_PICKS（例 "1=2,5=1"）の案を重ねた値に替える。
CONCRETE_CELLS（例 "ns,ew,diag_nw,nse"）があれば、その名前のセルだけを描く（AMI の SHEET_ONLY は曲がりのセルを描けないため、こちらで絞る）。
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "..", "tools")
sys.path[:0] = [HERE, TOOLS]
import ami_way_surface as S  # noqa: E402
import picks  # noqa: E402

S.MIDS["concrete"] = picks.look(os.environ.get("CONCRETE_PICKS", ""))
CELLS = {c for c in os.environ.get("CONCRETE_CELLS", "").split(",") if c}
_install = S.install_road


def install_road(R, name, least=30):
    check = _install(R, name, least)
    if CELLS:
        import sheetlib.cells as cells
        scope = R.road_sheet.__globals__
        draw, prefix = scope["render_cell"], name_of_sheet() + "_"

        def some(cell, *args, **kw):
            shape = cell.removeprefix(prefix).removeprefix("snow_").removesuffix("_snow")
            return draw(cell, *args, **kw) if shape in CELLS or cell.endswith(("icon", "cursor")) else cells.save_empty_cell(cells.WORK, cell)
        scope["render_cell"] = some
    return check


def name_of_sheet():
    return sys.argv[sys.argv.index("--") + 1]


S.install_road = install_road
runpy.run_path(os.path.join(TOOLS, "ami_way_blender.py"), run_name="__main__")
