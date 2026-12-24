"""再開発の塔（3×3）と長い集合住宅（3×1）の表（.yaml）を書き出す（#1094）。MIT License。

絵（PNG）は Blender で描く（blender/render_town_towers.py）。シートの並びと参照の書き方は、店の列・L 字の角地と同じ
（../town_blocks/draw_town_blocks.py の row・ref・images を使う）。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/city/town_towers/draw_town_towers.py

塔は正方形なので、店の列の L 字と同じく、配置の順を入れ替えた dat を 2 つ作る。長い集合住宅は横長の dat 1 つ
（縦長の 1×3 は、建て替えで敷地の外の升まで使うことがある。向きは敷地の形で決まる）。名前は保存データに残るので変えない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "town_blocks"))
import draw_town_blocks as T  # noqa: E402

# dims はシートの配置 0 の (幅 x, 奥行き y)。chance は向き違いの合計。値は町の数え（#1094）で決めた
BUILDINGS = (
    {"key": "twin_towers", "dims": (3, 3), "cell": 512, "type": "com", "level": 4, "chance": 20, "intro": 1985,
     "note": "店と石の門の低層部の上に事務所の塔と住宅の塔が立ち、広場を持つ再開発の塔"},
    {"key": "slab_flats", "dims": (3, 1), "cell": 512, "type": "res", "level": 3, "chance": 10, "intro": 1970,
     "note": "1 階に店を持つ 7〜9 階の長い集合住宅"},
)

# (名前の後ろ, dat の配置 0・1 が使うシートの配置)。後ろの名前は、配置 0 の正面が向く画面の方角（1 つだけの物は付けない）
DIRECTIONS = {"twin_towers": (("s", (0, 1)), ("e", (1, 0))),
              "slab_flats": (("", (0, 1)),)}


def table(b, suffix, order):
    w, h = T.size(b, order[0])
    return "\n".join([
        "# 再開発の塔と長い集合住宅。この表は draw_town_towers.py が、PNG は blender/render_town_towers.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。",
        "obj: building",
        f"name: pak256_{T.name_of(b, suffix)}",
        "copyright: pak256.LongScale チーム",
        f"# {b['note']}",
        f"type: {b['type']}",
        f"level: {b['level']}",
        f"chance: {b['chance'] // len(DIRECTIONS[b['key']])}",
        f"intro_year: {b['intro']}",
        "# 下の地面（気候・雪）は本体に描かせる（docs/buildings.md）",
        "needs_ground: 1",
        f"cell_size: {b['cell']}",
        f"dims: {w},{h},{T.LAYOUTS}",
        "backimage:        # backimage[配置 0・1][y][x][高さ][コマ][季節 0〜3。0・1・3 = 夏、2 = 雪]",
        *T.images(b, order),
        "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ",
        *T.images(b, order, front=True)]) + "\n"


def main():
    for b in BUILDINGS:
        for suffix, order in DIRECTIONS[b["key"]]:
            with open(os.path.join(HERE, f"{T.name_of(b, suffix)}.yaml"), "w", encoding="utf-8", newline="\n") as f:
                f.write(table(b, suffix, order))
            print(f"[town_towers] {T.name_of(b, suffix)}.yaml を書いた", flush=True)


if __name__ == "__main__":
    main()
