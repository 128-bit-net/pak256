"""港の荷さばき場の部品（停留所の付属の建物。1×1。#1391）の表（.yaml）を書き出す。MIT License。

PNG は blender/render_yard.py（Blender）が描く。物の一覧とシートの行は yard_layout.py を両方が読む。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/station/cargo_yard/draw_yard.py

- 仕組みは駅前広場（../station_plaza/draw_plaza.py）と同じ `type: extension`。貨物だけを受け持つ。`waytype: water` なので、船の道具の並びに出る（付くのは隣の停留所で、軌間は問わない）。
- シートの列 = 向き。行 = 0・1 建物（夏・雪）、灯りのある物は 2・3 が夜の灯り（夏・雪。frontimage）、その次の行の 0 列 = 道具の絵。背の高い物は、道具の絵の次の 2 行が上の段（backimage の高さ 1。夏・雪）。
"""
import os

import yard_layout as D

HERE = os.path.dirname(os.path.abspath(__file__))


def images(key, row, upper=None):
    out = []
    for i in range(D.LAYOUTS):
        seasons = ", ".join(f"{s}: {key}.{row + s}.{i}" for s in range(len(D.SEASONS)))
        top = "" if upper is None or i not in D.TALL_UPPER else ", 1: {0: {" + ", ".join(f"{s}: {key}.{upper + s}.{i}" for s in range(len(D.SEASONS))) + "}}"
        out += [f"  {i}:", f"    0: {{0: {{0: {{0: {{{seasons}}}}}{top}}}}}"]
    return out


def table(key):
    back, front, icon = D.rows(key)
    o = D.YARDS[key]
    lines = [
        "# 港の荷さばき場の部品（#1391）。この表は draw_yard.py、PNG は blender/render_yard.py が書き出す。",
        "obj: building",
        f"name: pak256_{key}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
        "type: extension",
        "waytype: water",
        "enables_ware: 1",
        f"level: {D.LEVEL}",
        f"intro_year: {o['intro_year']}",
        "needs_ground: 1",
        "noinfo: 1",
        *([f"height_clearance: {D.TALL_CLEARANCE}  # 上に空けておく段数。指定しないと本体は上の段の絵の分まで数える"] if D.upper_row(key) is not None else []),
        f"dims: 1,1,{D.LAYOUTS}",
        f"icon: \"> {key}.{icon}.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きは停留所のある側（0 北・1 西・2 南・3 東）",
        *images(key, back, D.upper_row(key))]
    if front is not None:
        lines += ["frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ", *images(key, front)]
    return "\n".join(lines) + "\n"


def main():
    for key in D.YARDS:
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key))


if __name__ == "__main__":
    main()
