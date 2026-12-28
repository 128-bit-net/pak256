"""正方形でない街の建物（店の列・L 字の角地）の表（.yaml）を書き出す（#1092）。MIT License。

絵（PNG）は Blender で描く（blender/render_town_blocks.py）。大きさ・登場年・シートの並びは、ここの BUILDINGS と ref を両方が読む。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/city/town_blocks/draw_town_blocks.py

シートの並び: 1 行 = 配置 1 つ × 季節 1 つ、列 = 敷地の中の升の順（y の行ごとに x。配置 1 は 90 度回った敷地の升）。
上の 4 行（配置 0 の夏・雪、配置 1 の夏・雪）が back、下の 4 行が同じ並びの front（夜の灯り。tools/lights.py）。

L 字の角地は、1 枚のシートから配置の順を入れ替えた dat を 2 つ作る（DIRECTIONS。#1092）。正方形の建物は道の向きで配置が決まり、
実測ではほぼ 1 つの配置に偏るので、配置 0 の絵が違う物を 2 つ持つと、描く絵を増やさずに街に 2 つの向きが出る。
店の列は 1 つだけ。長方形の建物は敷地の形で向きが決まるので入れ替えても向きは増えず、縦長（1×3）の dat は、建て替えのときに
敷地の外の升まで使って隣の建物を壊すことがある（simcity.cc の renovate_city_building のコードの読み）。名前は保存データに残るので変えない。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUTS = 2   # 配置の数の既定（0 と 1。本体は 2→0、3→1 と読み替える。descriptor/building_desc.cc の adjust_layout）。4 向きの物は BUILDINGS の layouts
SEASONS = ("summer", "winter")

# dims はシートの配置 0 の (幅 x, 奥行き y)。cell はセルの px。段と chance（向き違いの合計）は町の数え（#1092）で決めた
BUILDINGS = (
    {"key": "row_shops", "dims": (3, 1), "layouts": 4, "cell": 256, "level": 2, "chance": 100, "intro": 1900, "height_clearance": 1,
     "note": "3 階建ての店が 7 軒、壁を接して並ぶ店の列。長い 2 面はどちらも店先で、両端の妻にも窓と看板"},
    {"key": "corner_l", "dims": (2, 2), "cell": 512, "level": 4, "chance": 100, "intro": 1920,
     "note": "5 階建ての 2 棟が噴水の広場を囲む L 字の角地。折れ目に円い塔と緑青の円屋根"},
)


# (名前の後ろ, dat の配置 0・1 が使うシートの配置)。後ろの名前は、配置 0 の広場の角が向く画面の方角（1 つだけの物は付けない）
DIRECTIONS = {"row_shops": (("", (0, 1, 2, 3)),),
              "corner_l": (("s", (0, 1)), ("e", (1, 0)))}


def size(b, layout):
    """シートの配置 layout の敷地の (幅 x, 奥行き y)"""
    x, y = b["dims"]
    return (x, y) if layout % 2 == 0 else (y, x)


def columns(b):
    return b["dims"][0] * b["dims"][1]


def layouts(b):
    return b.get("layouts", LAYOUTS)


def clearance_lines(b):
    """回して上に空ける段数（height_clearance）が増える物は、配置 0・1 の段数を書く（高架の下に建つ条件を変えない。#1433）"""
    if "height_clearance" not in b:
        return []
    return [f"height_clearance: {b['height_clearance']}"]


def layout_note(b):
    return "0・1" if layouts(b) == 2 else "0〜3"


def row(b, layout, winter, front=False):
    return (front * layouts(b) + layout) * len(SEASONS) + winter


def ref(b, art, y, x, winter, front=False):
    """絵の参照（<シート>.<行>.<列> と、512 のセルは位置合わせ）。art はシートの配置"""
    offset = ",-128,-128" if b["cell"] == 512 else ""
    return f'"{b["key"]}.{row(b, art, winter, front)}.{y * size(b, art)[0] + x}{offset}"'


def images(b, order, front=False):
    """backimage か frontimage の中身の行。order は dat の配置 0・1 が使うシートの配置"""
    out = []
    for d, art in enumerate(order):
        w, h = size(b, art)
        out.append(f"  {d}:")
        for y in range(h):
            out.append(f"    {y}:")
            for x in range(w):
                out.append(f"      {x}: {{0: {{0: {{" + ", ".join(f"{s}: {ref(b, art, y, x, s == 1, front)}" for s in range(2)) + "}}}")
    return out


def name_of(b, suffix):
    """dat と表のファイルの名前（pak256_ を除く）"""
    return f"{b['key']}_{suffix}" if suffix else b["key"]


def table(b, suffix, order):
    w, h = size(b, order[0])
    return "\n".join([
        "# 正方形でない街の建物。この表は draw_town_blocks.py が、PNG は blender/render_town_blocks.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。",
        "obj: building",
        f"name: pak256_{name_of(b, suffix)}",
        "copyright: pak256.LongScale チーム",
        f"# {b['note']}",
        "type: com",
        f"level: {b['level']}",
        f"chance: {b['chance'] // len(DIRECTIONS[b['key']])}",
        f"intro_year: {b['intro']}",
        *clearance_lines(b),
        "# 下の地面（気候・雪）は本体に描かせる（docs/buildings.md）",
        "needs_ground: 1",
        *([f"cell_size: {b['cell']}"] if b["cell"] != 256 else []),
        f"dims: {w},{h},{layouts(b)}",
        f"backimage:        # backimage[配置 {layout_note(b)}][y][x][高さ][コマ][季節 0 = 夏、1 = 雪]",
        *images(b, order),
        "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ",
        *images(b, order, front=True)]) + "\n"


def main():
    for b in BUILDINGS:
        for suffix, order in DIRECTIONS[b["key"]]:
            with open(os.path.join(HERE, f"{name_of(b, suffix)}.yaml"), "w", encoding="utf-8", newline="\n") as f:
                f.write(table(b, suffix, order))
            print(f"[town_blocks] {name_of(b, suffix)}.yaml を書いた", flush=True)


if __name__ == "__main__":
    main()
