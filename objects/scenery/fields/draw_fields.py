"""地面の飾りの畑（畝の向き 2 つ）のシートと表を書き出す（docs/scenery.md）。MIT License。

絵は field_art.py の模様を ../decor/ground_decor.py で平地と 1 段の坂 14 種に投影する（夏と雪）。

使い方（書き出した表と PNG は git に入れる）:
    python -X utf8 objects/scenery/fields/draw_fields.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "decor"))
import field_art  # noqa: E402
import ground_decor  # noqa: E402

# 描き方の選び（field_art.py）
OPTIONS = {"light": 2, "join": 1, "edge": 1, "vary": 2, "snow": 1, "leaf": 1, "soil": 2}
CROP = "greens"                # 名前の作物の部分。後で足す作物は別の語にする
COST = 500                     # 置くときと撤去のときの費用
CLIMATES = "temperate,mediterran,tropic,desert,tundra,rocky,arctic"
AXES = {"rise": "葉物・右上がりの畝", "fall": "葉物・右下がりの畝"}


def main():
    for axis, label in AXES.items():
        name = f"pak256_field_{CROP}_{axis}"
        stem = f"field_{CROP}_{axis}"
        image = ground_decor.sheet(lambda snow: field_art.pattern(axis, snow, OPTIONS),
                                   lambda snow: field_art.light(axis, snow, OPTIONS), fray=OPTIONS["edge"] > 0)
        image.save(os.path.join(HERE, stem + ".png"))
        header = f"# 畑（{label}）。この表と PNG は draw_fields.py が書き出す。直すときはスクリプトを直して流し直す。"
        with open(os.path.join(HERE, stem + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ground_decor.table(name, stem, COST, CLIMATES, header))


if __name__ == "__main__":
    main()
