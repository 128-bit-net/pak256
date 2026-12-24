"""観光地（`cur`）の表（.yaml）を書き出す（#1093）。今は競技場（4×4）の 1 件。MIT License。

絵（PNG）は Blender で描く（blender/render_stadium.py）。シートの並びは、ここの ref と render_stadium.py の先頭の説明が同じ。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/city/attraction/draw_attraction.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUTS = 4
SEASONS = ("summer", "winter")
N = 4       # 敷地の一辺（タイル）
CELL = 512  # セルの px

# build_time: 街の成長の値がこの値に一致した時に 1 回だけ建つかを試す（本体の stadt_t::check_bau_spezial）。chance はその試しの確率（%）。
# passengers: 旅客の数の元（建物の level になる。docs/buildings.md の「観光地」）
BUILDINGS = (
    {"key": "stadium", "build_time": 8000, "chance": 100, "intro": 1950, "passengers": 40,
     "note": "競技場。芝と赤い走路を 2 段の客席が囲み、奥の客席に白い膜の屋根。手前に並木の広場かバスの乗り場（4×4）"},
)


def ref(b, layout, y, x, winter, front=False):
    """絵の参照（<シート>.<行>.<列> と、512 のセルの位置合わせ）"""
    return f'"{b["key"]}.{(len(SEASONS) * front + winter) * N + y}.{layout * N + x},-128,-128"'


def images(b, front=False):
    """backimage か frontimage の中身の行"""
    out = []
    for d in range(LAYOUTS):
        out.append(f"  {d}:")
        for y in range(N):
            out.append(f"    {y}:")
            for x in range(N):
                out.append(f"      {x}: {{0: {{0: {{" + ", ".join(f"{s}: {ref(b, d, y, x, s == 2, front)}" for s in range(4)) + "}}}")
    return out


def table(b):
    return "\n".join([
        "# 観光地。この表は draw_attraction.py が、PNG は blender/render_stadium.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。",
        "obj: building",
        f"name: pak256_{b['key']}",
        "copyright: pak256.LongScale チーム",
        f"# {b['note']}",
        "type: cur",
        f"build_time: {b['build_time']}",
        f"chance: {b['chance']}",
        f"passengers: {b['passengers']}",
        f"intro_year: {b['intro']}",
        "# 下の地面（気候・雪）は本体に描かせる（docs/buildings.md）",
        "needs_ground: 1",
        f"cell_size: {CELL}",
        f"dims: {N},{N},{LAYOUTS}",
        "backimage:        # backimage[配置 0 南・1 東・2 北・3 西][y][x][高さ][コマ][季節 0〜3。0・1・3 = 夏、2 = 雪]",
        *images(b),
        "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ",
        *images(b, front=True),
    ]) + "\n"


def main():
    for b in BUILDINGS:
        with open(os.path.join(HERE, f"{b['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(b))
        print(f"[attraction] {b['key']}.yaml を書いた", flush=True)


if __name__ == "__main__":
    main()
