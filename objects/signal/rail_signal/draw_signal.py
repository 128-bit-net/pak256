"""信号と、選択の終わりの標識の表（.yaml）を書き出す（docs/signals.md）。MIT License。

絵（PNG）は ../blender/render_signals.py が Blender で描く（このスクリプトは書かない）。
種類・値・位置・シートの並びは ../signal_layout.py。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/signal/rail_signal/draw_signal.py
  rail_signal/・rail_semaphore/・tram_signal/・monorail_signal/・narrow_signal/・wide_signal/ の 6 つのフォルダに書く。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIGNAL_ROOT = os.path.dirname(HERE)
sys.path.insert(0, SIGNAL_ROOT)
from signal_layout import DIAGONALS, DIRS, KINDS, SIGNALS  # noqa: E402


def table(spec):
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
        lines.append("# image[向き]。向きの順は n・s・w・e")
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
        f"cursor: {key}.1.1",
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
