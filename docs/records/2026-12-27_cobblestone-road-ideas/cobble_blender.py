"""石畳の案のシートを描く（Blender の中で動く。draw_ideas.py が呼ぶ）。MIT License。#1329。

今の街の道路を描く tools/ami_way_blender.py をそのまま流し、路面の絵を描く関数（ami_way_surface.road_image）だけを cobble_art の石に替える。
形（舗装の幅・側溝・縁石・角・坂・行き止まり）は今の街の道路の部品のまま。環境変数 COBBLE_LOOK が案の名前（a・b・c）。
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "..", "tools")
sys.path[:0] = [HERE, TOOLS]
import ami_way_surface as S  # noqa: E402
import cobble_art  # noqa: E402

LOOK = cobble_art.LOOKS[os.environ["COBBLE_LOOK"]]
S.road_image = lambda city, *args: cobble_art.road_image(LOOK, city, *args)
_install = S.install_road
S.install_road = lambda R, name, least=30: _install(R, name, 1 if os.environ.get("SHEET_ONLY") else least)  # セルを絞ると、路面の数が足りずに止まるため

runpy.run_path(os.path.join(TOOLS, "ami_way_blender.py"), run_name="__main__")
