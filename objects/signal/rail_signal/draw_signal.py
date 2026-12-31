"""信号と標識の表（.yaml）を書き出す（docs/signals.md）。MIT License。

絵（PNG）は ../blender/render_signals.py が Blender で描く（このスクリプトは書かない）。
種類・値・位置・シートの並びは ../signal_layout.py。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/signal/rail_signal/draw_signal.py
  カーソルの高さは PNG から計算するので、render_signals.py で描き直した後にも流す。
  rail_signal/・rail_semaphore/・tram_signal/・monorail_signal/・narrow_signal/・wide_signal/・narrow_semaphore/・wide_semaphore/ の 8 つのフォルダに書く。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIGNAL_ROOT = os.path.dirname(HERE)
sys.path.insert(0, SIGNAL_ROOT)
sys.path.insert(0, os.path.join(SIGNAL_ROOT, "..", "..", "tools"))
from PIL import Image  # noqa: E402

import tool_art  # noqa: E402
from signal_layout import DIAGONALS, DIRS, KINDS, SIGNALS  # noqa: E402


# 信号を左に立てる設定の地図で、本体が絵をずらす向き（offset_left 1 につきの px。../signal_layout.py の offset_left の説明）
LEFT_SHIFT = {"n": (-8, -4), "s": (8, 4), "e": (8, -4), "w": (-8, 4)}
# 斜めの絵の曲がり（NE・SE・NW・SW の順）の中の向き（添字の順）
BENDS = (("n", "e"), ("e", "s"), ("n", "w"), ("s", "w"))


def placed_cells(spec):
    """置く絵の全部 (行, 列, 横のずれ, 縦のずれ)。右に立てる地図と左に立てる地図の両方。"""
    states = KINDS[spec["kind"]]["states"]
    cells = [(0, i, DIRS[i % len(DIRS)][0]) for i in range(states * len(DIRS))]
    cells += [(2 + i // len(DIAGONALS), i % len(DIAGONALS), BENDS[i % len(DIAGONALS) // 2][i % 2])
              for i in range(states * len(DIAGONALS))]
    left = spec["offset_left"]
    return [(row, col, k * left * LEFT_SHIFT[d][0], k * left * LEFT_SHIFT[d][1]) for row, col, d in cells for k in (0, 1)]


def cursor_value(spec, sheet_path=None):
    """`cursor:` の値。カーソルの絵が置く絵に重ならないように上へ逃がす（tool_art.cursor_above。#1162）。"""
    key = spec["key"]
    with Image.open(sheet_path or os.path.join(SIGNAL_ROOT, spec["folder"], f"{key}.png")) as sheet:
        return f"{key}.1.1,0,{tool_art.cursor_above(sheet.convert('RGB'), placed_cells(spec))}"


def table(spec, sheet_path=None):
    """sheet_path は、カーソルの高さを測るシート（既定は物のフォルダの PNG。左側通行用の差し替えは tools/left_traffic.py）。"""
    key, kind = spec["key"], KINDS[spec["kind"]]
    states = kind["states"]
    script = "" if spec["folder"] == "rail_signal" else "../rail_signal/"
    blender = "../blender/"
    lines = [
        f"# {spec['title']}（docs/signals.md）。この表は {script}draw_signal.py、PNG は {blender}render_signals.py が書き出す。",
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。",
        "obj: roadsign",
        f"name: {spec['name']}",
        "copyright: pak256.LongScale チーム",
    ]
    if states > 1:
        names = "0 = 赤・1 = 青" + ("・2 = 黄" if states == 3 else "")
        lines.append(f"# image[状態 × 4 + 向き]。状態は {names}。向きの順は n・s・w・e")
    else:
        lines.append("# image[向き]。向きの順は n・s・w・e" + ("（標識の向き。通れるのは反対の向き）" if spec["kind"] == "oneway" else ""))
    lines.append(f"waytype: {spec['waytype']}")
    lines += [f"{k}: 1" for k in kind["keys"]]
    lines.append(f"offset_left: {spec['offset_left']}")  # 信号を左に立てる設定の地図で、反対の脇へ移す量（本体の既定は 14）
    lines.append(f"intro_year: {spec['intro']}")
    if spec["retire"]:
        lines.append(f"retire_year: {spec['retire']}")
    lines += [
        f"cost: {kind['cost']}",
        f"maintenance: {kind['cost']}",
        f'icon: "> {key}.1.0"',
        f"cursor: {cursor_value(spec, sheet_path)}",
        "image:",
    ]
    for i in range(states * len(DIRS)):
        lines.append(f"  {i}: {key}.0.{i}")
    lines.append("diagonal:")
    for i in range(states * len(DIAGONALS)):
        lines.append(f"  {i}: {key}.{2 + i // len(DIAGONALS)}.{i % len(DIAGONALS)}")
    return "\n".join(lines) + "\n"


def main():
    for spec in SIGNALS:
        folder = os.path.join(SIGNAL_ROOT, spec["folder"])
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"{spec['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(spec))


if __name__ == "__main__":
    main()
