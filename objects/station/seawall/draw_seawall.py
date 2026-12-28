"""港の護岸の部品（停留所の付属の建物。1×1。#1392）の表（.yaml）を書き出す。MIT License。

PNG は blender/render_seawall.py（Blender）が描く。物の一覧とシートの行は seawall_layout.py を両方が読む。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/station/seawall/draw_seawall.py

- 仕組みは港の荷さばき場（../cargo_yard/draw_yard.py）と同じ `type: extension`・`waytype: water`。縁石の物は貨物、柵の物と散歩道の舗装は旅客を受け持つ。
- シートの列 = 向き。行 = 0・1 建物（夏・雪）、灯りのある物は 2・3 が夜の灯り（夏・雪。frontimage）、その次の行の 0 列 = 道具の絵。
"""
import os

import seawall_layout as D

HERE = os.path.dirname(os.path.abspath(__file__))


def images(key, row):
    out = []
    for i in range(D.LAYOUTS):
        seasons = ", ".join(f"{s}: {key}.{row + s}.{i}" for s in range(len(D.SEASONS)))
        out += [f"  {i}:", f"    0: {{0: {{0: {{0: {{{seasons}}}}}}}}}"]
    return out


def table(key):
    back, front, icon = D.rows(key)
    o = D.SEAWALLS[key]
    facing = {None: "どの向きも無地の床", False: "向きは水のある側（0 南・1 東・2 北・3 西）",
              True: "向きは水のある側（0 南と東・1 東と北・2 北と西・3 西と南）"}[o["corner"]]
    lines = [
        "# 港の護岸の部品（#1392）。この表は draw_seawall.py、PNG は blender/render_seawall.py が書き出す。",
        "obj: building",
        f"name: pak256_{key}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
        "type: extension",
        "waytype: water",
        "enables_ware: 1" if o["kind"] == "quay" else "enables_pax: 1",
        f"level: {D.LEVEL}",
        f"intro_year: {D.INTRO_YEAR}",
        "needs_ground: 1",
        "noinfo: 1",
        f"dims: 1,1,{D.LAYOUTS}",
        *([f"icon: \"> {key}.{icon}.0\""] if o.get("tool", True) else []),  # icon の無い物は道具の並びに出ない
        f"cursor: {key}_cursor.0.0,0,-16",
        f"backimage:        # backimage[向き][y][x][高さ][コマ][季節]。{facing}",
        *images(key, back)]
    if front is not None:
        lines += ["frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ", *images(key, front)]
    return "\n".join(lines) + "\n"


def main():
    for key in D.SEAWALLS:
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key))


if __name__ == "__main__":
    main()
