"""地面の飾りの茂みと下草（密とまばら）のシートと表を書き出す（docs/scenery.md）。MIT License。

形は shrub_art.py の葉の点を ../decor/ground_decor.py で平地と 1 段の坂 14 種に投影する（夏と雪。地面は透ける）。

使い方（書き出した表と PNG は git に入れる）:
    python -X utf8 objects/scenery/shrubs/draw_shrubs.py [種類の名前 ...]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "decor"))
import ground_decor  # noqa: E402
import shrub_art  # noqa: E402

COST = 300                     # 置くときと撤去のときの費用
CLIMATES = "temperate,mediterran,tropic,desert,tundra,rocky,arctic"
LABELS = {"bush_broadleaf": "茂み（密）", "bush_broadleaf_sparse": "茂み（まばら）",
          "undergrowth_grass": "下草・丈の高い草（密）", "undergrowth_grass_sparse": "下草・丈の高い草（まばら）"}


def main(kinds):
    for kind in kinds:
        image = ground_decor.open_sheet(lambda snow: shrub_art.pattern(kind, snow), shrub_art.SOLID[shrub_art.family(kind)])
        image.save(os.path.join(HERE, kind + ".png"))
        header = f"# {LABELS[kind]}。この表と PNG は draw_shrubs.py が書き出す。直すときはスクリプトを直して流し直す。"
        with open(os.path.join(HERE, kind + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ground_decor.table(f"pak256_{kind}", kind, COST, CLIMATES, header, trees_on_top=1))


if __name__ == "__main__":
    main(sys.argv[1:] or shrub_art.KINDS)
