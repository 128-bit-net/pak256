"""斜面に置く転石 2 種のシートと表を書き出す（docs/scenery.md）。MIT License。

形と描き方は rock_art.py。シートの並びは ../decor/ground_decor.py の open_sheet と同じ（夏と雪の 15 の形、RGBA）。

使い方（書き出した表と PNG は git に入れる）:
    python -X utf8 objects/scenery/rocks/draw_rocks.py                     # シートと表
    --only boulders|boulders_scattered で 1 つだけ流す
    --shade 1|2 で陰の明るさ、--root 1|2 で根元の埋め方の案を選ぶ（既定は rock_art.py の SHADE・ROOT）
    --out <フォルダ> は比べ用。シートだけをそこへ出す
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")     # プロセスで分けるので、行列の計算は 1 本ずつ
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "decor"))
import ground_decor as G  # noqa: E402
import rock_art  # noqa: E402

LABELS = {"boulders": "転石のかたまり", "boulders_scattered": "散らばった転石"}
COST = 500                     # 置くときと撤去のときの費用
CLIMATES = "temperate,mediterran,tropic,desert,tundra,rocky,arctic"


def draw(job):
    kind, slope, snow, shade, root = job
    return rock_art.cell(rock_art.SHAPES[kind](), slope, snow, shade=shade, root=root)


def sheets(kinds, shade, root):
    """{物: シート}。"""
    jobs = [(k, s, snow, shade, root) for k in kinds for snow in (False, True) for s in G.SLOPES]
    out = {k: Image.new("RGBA", (G.CELL * G.COLUMNS, G.CELL * G.SLOPE_ROWS * 2), G.CLEAR + (0,)) for k in kinds}
    with ProcessPoolExecutor(min(16, os.cpu_count() or 1)) as pool:
        for (kind, slope, snow, *_), image in zip(jobs, pool.map(draw, jobs)):
            row, col = divmod(G.SLOPES.index(slope), G.COLUMNS)
            out[kind].paste(image, (col * G.CELL, (snow * G.SLOPE_ROWS + row) * G.CELL))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=list(LABELS))
    ap.add_argument("--shade", type=int, choices=sorted(rock_art.SHADES), default=rock_art.SHADE)
    ap.add_argument("--root", type=int, choices=sorted(rock_art.ROOTS), default=rock_art.ROOT)
    ap.add_argument("--out", metavar="フォルダ")
    args = ap.parse_args()
    folder = args.out or HERE
    os.makedirs(folder, exist_ok=True)
    for kind, image in sheets([args.only] if args.only else list(LABELS), args.shade, args.root).items():
        stem = f"rock_{kind}"
        image.save(os.path.join(folder, stem + ".png"))
        if args.out:
            continue
        header = f"# 斜面に置く岩（{LABELS[kind]}）。この表と PNG は draw_rocks.py が書き出す。直すときはスクリプトを直して流し直す。"
        with open(os.path.join(HERE, stem + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(G.table(f"pak256_rock_{kind}", stem, COST, CLIMATES, header, trees_on_top=1))


if __name__ == "__main__":
    main()
