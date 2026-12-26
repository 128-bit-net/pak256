"""道路の信号機と標識の表（.yaml）を書き出す（docs/signals.md・#1278）。MIT License。

絵（PNG）は ../blender/render_road_signs.py が Blender で描く（このスクリプトは書かない）。値と並びは ../road_sign_layout.py。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/signal/road_sign/draw_road_sign.py
  カーソルの高さは PNG から計算するので、render_road_signs.py で描き直した後にも流す。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIGNAL_ROOT = os.path.dirname(HERE)
sys.path.insert(0, SIGNAL_ROOT)
sys.path.insert(0, os.path.join(SIGNAL_ROOT, "..", "..", "tools"))
from PIL import Image  # noqa: E402

import tool_art  # noqa: E402
import road_sign_layout as L  # noqa: E402


def placed_cells(spec):
    """置く絵の全部 (行, 列, 横のずれ, 縦のずれ)。右側通行と左側通行の両方。"""
    out = []
    for row, col, what in L.cells(spec):
        shift = [(0, 0)]
        if spec["kind"] not in ("light", "private"):
            d = L.DIRS[what[1]][0] if what[0] == "straight" else L.DIAGONALS[what[1]][1]
            du, dv = L.LEFT_UV[d]
            shift.append((round((du - dv) * 128), round((du + dv) * 64)))
        elif spec["kind"] == "light" and what[1] < 4:
            du, dv = L.LEFT_UV[("n", "s", "w", "e")[what[1]]]   # 本体は番号 0 を北向きの標識と同じ量だけずらす（1〜3 も同じ順）
            shift.append((round((du - dv) * 128), round((du + dv) * 64)))
        out += [(row, col, x, y) for x, y in shift]
    return out


def cursor_value(spec):
    key = spec["key"]
    (_, _), (row, col) = L.icon_cells(spec)
    with Image.open(os.path.join(HERE, f"{key}.png")) as sheet:
        return f"{key}.{row}.{col},0,{tool_art.cursor_above(sheet.convert('RGB'), placed_cells(spec))}"


def table(spec):
    key = spec["key"]
    (icon_row, icon_col), _ = L.icon_cells(spec)
    lines = [
        f"# {spec['title']}（docs/signals.md）。この表は draw_road_sign.py、PNG は ../blender/render_road_signs.py が書き出す。",
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。並びの意味は ../road_sign_layout.py。",
        "obj: roadsign",
        f"name: {L.name(spec)}",
        "copyright: pak256.LongScale チーム",
        "waytype: road",
    ]
    lines += [f"{k}: 1" for k in spec["keys"]]
    if "min_speed" in spec:
        lines.append(f"min_speed: {spec['min_speed']}")
    if spec["kind"] != "private":
        lines.append(f"offset_left: {L.OFFSET_LEFT}")
    lines += [
        f"intro_year: {spec['intro']}",
        f"cost: {spec['cost']}",
        f"maintenance: {spec['cost']}",
        f'icon: "> {key}.{icon_row}.{icon_col}"',
        f"cursor: {cursor_value(spec)}",
        "image:",
    ]
    cells = L.cells(spec)
    straight = [(r, c) for r, c, w in cells if spec["kind"] in ("light", "private") or w[0] == "straight"]
    lines += [f"  {i}: {key}.{r}.{c}" for i, (r, c) in enumerate(straight)]
    diagonal = [(r, c) for r, c, w in cells if spec["kind"] not in ("light", "private") and w[0] == "diagonal"]
    if diagonal:
        lines.append("diagonal:")
        lines += [f"  {i}: {key}.{r}.{c}" for i, (r, c) in enumerate(diagonal)]
    return "\n".join(lines) + "\n"


def main():
    for spec in L.SIGNS:
        with open(os.path.join(HERE, f"{spec['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(spec))


if __name__ == "__main__":
    main()
