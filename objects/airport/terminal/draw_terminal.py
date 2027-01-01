"""空港のターミナル（本館 2×1・ウイング 1×1。#1450。両側の搭乗棟 1×1。#1468）の表（.yaml）を書き出す（docs/airport.md）。MIT License。

PNG は blender/render_terminal.py（Blender）が描く。大きさ・向き・升の並びは terminal_layout.py を両方が読む。
    python -X utf8 objects/airport/terminal/draw_terminal.py
シートの列 = 向き × 升の数 + 升。行 = 0・1 建物（夏・雪）、2・3 夜の灯り（夏・雪。半透明の光る色。frontimage）、4 行 0 列 = 道具の絵。
"""
import os

import terminal_layout as D

HERE = os.path.dirname(os.path.abspath(__file__))
BACK, FRONT, ICON = 0, 2, 4
LEVEL, INTRO = 4, 1960
NOTES = {
    "air_terminal": "空港のターミナルの本館（2×1）。中央が吹き抜けのホール（高さ 13m）、両脇は 2 階建て",
    "air_terminal_wing": "空港のターミナルのウイング（1×1）。本館の横へ続けて、好きな形に並べる",
    "air_terminal_pier": "空港のターミナルの両側の搭乗棟（1×1）。両側が駐機場の側。駐機場の列の間へ突き出して並べる",
    "air_terminal_end_left": "ターミナルの車寄せの端（左）（1×1。建物は無い。#1692）。道の側から建物を見て左の端に置き、車寄せと歩道を丸く閉じる",
    "air_terminal_end_right": "ターミナルの車寄せの端（右）（1×1。建物は無い。#1692）。道の側から建物を見て右の端に置き、車寄せと歩道を丸く閉じる",
}
# 端の部品の値は、舗装の升（pak256_airport_paving）に合わせる（建物の無い付属の建物）
VALUES = {k: (1, 1950) for k in ("air_terminal_end_left", "air_terminal_end_right")}


def images(key, row):
    out = []
    for i in range(D.LAYOUT_COUNT[key]):
        nx, ny = D.size(key, i)
        out.append(f"  {i}:")
        for y in range(ny):
            cells = ", ".join("{x}: {{0: {{0: {{{s}}}}}}}".format(x=x, s=", ".join(f"{s}: {key}.{row + s}.{D.cell(key, i, x, y)}" for s in range(len(D.SEASONS)))) for x in range(nx))
            out.append(f"    {y}: {{{cells}}}")
    return out


def table(key):
    return "\n".join([
        "# 空港のターミナル（docs/airport.md）。この表は draw_terminal.py、PNG は blender/render_terminal.py が書き出す。",
        "obj: building",
        f"name: pak256_{key.replace('air_', 'airport_')}",
        "copyright: pak256.LongScale チーム",
        f"# {NOTES[key]}",
        "type: extension",
        "waytype: air",
        "enables_pax: 1",
        "enables_post: 1",
        f"level: {VALUES.get(key, (LEVEL, INTRO))[0]}",
        f"intro_year: {VALUES.get(key, (LEVEL, INTRO))[1]}",
        "needs_ground: 1",
        "noinfo: 1",
        f"dims: {D.THINGS[key]},1,{D.LAYOUT_COUNT[key]}",
        f"icon: \"> {key}.{ICON}.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きは" + ("棟の長さの向き（0 南北・1 東西）" if D.LAYOUT_COUNT[key] == 2 else "表（道の側）の向き（0 北・1 西・2 南・3 東）"),
        *images(key, BACK),
        "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ",
        *images(key, FRONT),
    ]) + "\n"


def main():
    for key in D.THINGS:
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key))


if __name__ == "__main__":
    main()
