"""駅舎（線路の駅に付属する建物。小 = 1×1・大 = 1×2。#1086）の表（.yaml）を書き出す（docs/stations.md）。MIT License。

PNG は blender/render_houses.py（Blender）が描く。大きさ・向き・升の並びは house_layout.py を両方が読む。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/station/station_houses/draw_houses.py

- `type: extension`（駅の隣に建てる）。軌間に依らず 1 つずつ。waytype は track で、鉄道の道具の窓に出る（本体の hausbauer.cc の fill_menu）。狭軌・広軌の駅の隣にも建てられる見込み（simtool.cc の
  tool_station_building_aux は、隣の停留所の軌間を、同じ軌間を優先するためだけに見る。コードの読み）。
- 向きは 4 つ（0 = 線路の駅が北、1 = 西、2 = 南、3 = 東）。向きを選ばずに置くと、本体が隣の駅の側で選ぶ。
- シートの列 = 向き × 升の数 + 升。行 = 0・1 建物（夏・雪）、2・3 夜の灯り（夏・雪。半透明の光る色。frontimage）、4 行 0 列 = 道具の絵。
"""
import os

import house_layout as D

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUTS = 4
BACK, FRONT, ICON = 0, 2, 4      # シートの行（BACK・FRONT は + 季節）
NOTES = {
    "station_house_small": "小さい駅舎（1×1）。クリームの壁と赤茶の瓦の切妻に、時計と車寄せ",
    "station_house_large": "大きい駅舎（1×2。線路に沿って 2 升）。れんがと石のかまぼこ屋根の広間と、両脇の店",
    "station_shelter": "無人駅の待合（1×1）。野石の台に載る板張りの切妻の小屋と、裏の草地を抜ける踏み跡",
}


def images(key, row):
    out = []
    for i in range(LAYOUTS):
        nx, ny = D.size(key, i)
        out.append(f"  {i}:")
        for y in range(ny):
            cells = ", ".join("{x}: {{0: {{0: {{{s}}}}}}}".format(x=x, s=", ".join(f"{s}: {key}.{row + s}.{D.cell(key, i, x, y)}" for s in range(len(D.SEASONS)))) for x in range(nx))
            out.append(f"    {y}: {{{cells}}}")
    return out


def table(key):
    o = D.HOUSES[key]
    return "\n".join([
        "# 駅舎（docs/stations.md）。この表は draw_houses.py、PNG は blender/render_houses.py が書き出す。",
        "obj: building",
        f"name: pak256_{key}",
        "copyright: pak256.LongScale チーム",
        f"# {NOTES[key]}",
        "type: extension",
        "waytype: track",
        "enables_pax: 1",
        "enables_post: 1",
        f"level: {o['level']}",
        "intro_year: 1900",
        "needs_ground: 1",
        "noinfo: 1",
        f"dims: {o['tiles']},1,{LAYOUTS}",
        f"icon: \"> {key}.{ICON}.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きは線路の駅のある側（0 北・1 西・2 南・3 東）",
        *images(key, BACK),
        "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ",
        *images(key, FRONT),
    ]) + "\n"


def main():
    for key in D.HOUSES:
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key))


if __name__ == "__main__":
    main()
