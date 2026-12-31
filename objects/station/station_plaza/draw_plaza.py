"""駅前広場の部品（線路の駅に付属する 1×1 の建物。#1302）の表（.yaml）を書き出す。MIT License。

PNG は blender/render_plaza.py（Blender）が描く。物の一覧とシートの行は plaza_layout.py を両方が読む。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/station/station_plaza/draw_plaza.py

- 仕組みは駅舎（../station_houses/draw_houses.py）と同じ `type: extension`・`waytype: track`。向きは 4 つ（0 = 線路の駅が北、1 = 西、2 = 南、3 = 東）。
- シートの列 = 向き。行 = 0・1 建物（夏・雪）、灯りのある物は 2・3 が夜の灯り（夏・雪。frontimage）、その次の行の 0 列 = 道具の絵。
"""
import os

import plaza_layout as D

HERE = os.path.dirname(os.path.abspath(__file__))


def images(key, row):
    out = []
    for i in range(D.LAYOUTS):
        seasons = ", ".join(f"{s}: {key}.{row + s}.{i}" for s in range(len(D.SEASONS)))
        out += [f"  {i}:", f"    0: {{0: {{0: {{0: {{{seasons}}}}}}}}}"]
    return out


def table(key):
    back, front, icon = D.rows(key)
    lines = [
        "# 駅前広場の部品（#1302）。この表は draw_plaza.py、PNG は blender/render_plaza.py が書き出す。",
        "obj: building",
        f"name: pak256_{key}",
        "copyright: pak256.LongScale チーム",
        f"# {D.PLAZAS[key]['note']}",
        "type: extension",
        "waytype: track",
        "enables_pax: 1",
        "enables_post: 1",
        f"level: {D.LEVEL}",
        f"intro_year: {D.PLAZAS[key].get('intro_year', 1900)}",
        "needs_ground: 1",
        "noinfo: 1",
        f"dims: 1,1,{D.LAYOUTS}",
        f"icon: \"> {key}.{icon}.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きは線路の駅のある側（0 北・1 西・2 南・3 東）",
        *images(key, back)]
    if front is not None:
        lines += ["frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ", *images(key, front)]
    return "\n".join(lines) + "\n"


def main():
    for key in D.PLAZAS:
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key))


if __name__ == "__main__":
    main()
