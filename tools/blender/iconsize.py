"""道具の絵の元（`icon` の変種）を描く解像度の決まり。MIT License。Blender の中（run.py）と外（render.py）の両方が読む。

道具の絵は物を大きく切り出して地に置くので（tools/tool_art.py）、256 のセルの道具の絵の元は SCALE 倍の解像度で描く（カメラは同じで、構図は変わらない）。
3×3 の建物のように元が 256 より大きい物は、1 倍のまま。
"""
SCALE = 4


def scale(variant, cell):
    icon = variant.startswith("icon") or variant.endswith("-icon")
    return SCALE if icon and cell == 256 else 1
