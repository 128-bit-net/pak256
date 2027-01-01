"""地面の飾りの畑（葉物と刈り跡は畝の向き 2 つ、麦は 1 つ）のシートと表を書き出す（docs/scenery.md）。MIT License。

絵は field_art.py の模様を ../decor/ground_decor.py で本体で作れる坂 65 種に投影する（夏と雪）。

使い方（書き出した表と PNG は git に入れる）:
    python -X utf8 objects/scenery/fields/draw_fields.py [greens_rise などの名前 ...]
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
COST = 500                     # 置くときと撤去のときの費用
# 名前（pak256_field_ の後）: (説明, 模様の関数, 光の関数)。どちらの関数も snow を受け取る
FIELDS = {
    "greens_rise": ("葉物・右上がりの畝", lambda snow: field_art.pattern("rise", snow, OPTIONS),
                    lambda snow: field_art.light("rise", snow, OPTIONS)),
    "greens_fall": ("葉物・右下がりの畝", lambda snow: field_art.pattern("fall", snow, OPTIONS),
                    lambda snow: field_art.light("fall", snow, OPTIONS)),
    "wheat": ("熟れた麦", field_art.wheat, lambda snow: {} if snow else {"ambient": 0.74}),
    "stubble_rise": ("刈り跡・右上がりの畝", lambda snow: field_art.stubble("rise", snow),
                     lambda snow: field_art.light("rise", snow, OPTIONS)),
    "stubble_fall": ("刈り跡・右下がりの畝", lambda snow: field_art.stubble("fall", snow),
                     lambda snow: field_art.light("fall", snow, OPTIONS)),
}


def main(kinds):
    for kind in kinds:
        label, pattern, light = FIELDS[kind]
        stem = f"field_{kind}"
        image = ground_decor.sheet(pattern, light, fray=OPTIONS["edge"] > 0)
        image.save(os.path.join(HERE, stem + ".png"))
        header = f"# 畑（{label}）。この表と PNG は draw_fields.py が書き出す。直すときはスクリプトを直して流し直す。"
        with open(os.path.join(HERE, stem + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ground_decor.table(f"pak256_{stem}", stem, COST, header))


if __name__ == "__main__":
    main(sys.argv[1:] or FIELDS)
