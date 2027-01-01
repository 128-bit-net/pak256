"""車庫 9 種の絵を Blender で描いて、infra/<種類>/<物>/<物>.png のシートに組む（#956）。MIT License。

モデルはこのフォルダの <種類>.py、共通の部品は parts_depot.py。dat と way.json は書かない（dat は今の物のまま。docs/layout.md の「自前のインフラ」）。

    python -X utf8 objects/station/depots/blender/render_depots.py                      # 全部（9 種 × 16 枚）
    python -X utf8 objects/station/depots/blender/render_depots.py rail road            # 種類を絞る
    python -X utf8 objects/station/depots/blender/render_depots.py --jobs 3             # 3 本の Blender を並べる（GPU の無い機械で、メモリに余裕があるとき）
    python -X utf8 objects/station/depots/blender/render_depots.py rail --variants f0   # その変種だけを描く（シートは書かない）
    python -X utf8 objects/station/depots/blender/render_depots.py --assemble           # 描かずに、途中の絵からシートを組む

シート（セルは 512。前の絵と同じ並び。列 0〜3 = 入口が南・東・北・西）:
- 行 0 = 奥の絵（夏）、1 = 手前の絵（夏）、2 = 奥の絵（雪）、3 = 手前の絵（雪）。奥の絵の、手前の絵に隠れる画素は手前の絵と同じ（cover。#992）。その後、入口が南・東の向きでは、手前の絵の線路より奥の側を消す（behind。#1793）。モデルの 256 のセルを、512 のセルの (128, 192) に置く。
- 列 4 の行 0 = アイコン（48px。tools/way_icons.py が、組んだシートから描く）、行 1 = カーソル（入口が南の夏の絵と、車庫の印の札）。
途中の絵とログは build/blender/depots/<種類>/（git 無視）。CI では流さない（Blender が要る）。
"""
import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import ami_way  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import way_icons  # noqa: E402
import playercolor  # noqa: E402
from greys import level_greys  # noqa: E402

CELL, CLEAR = 256, post.CLEAR
SHEET_CELL, PUT = 512, (128, 192)       # シートのセルと、その中の、モデルのセルの左上
VARIANTS = tuple(f"{k}{i}{w}" for w in ("", "w") for k in "bf" for i in range(4))
NEAR = tuple(f"{i}{w}" for w in ("", "w") for i in range(2))   # 入口が手前の向き（南・東）
VARIANTS += tuple("m" + v for v in NEAR)                          # 手前の絵の、線路より奥の側の印（#1793）
# 種類（モデルの名前）→ 物の名前
THINGS = {
    "rail": "pak256_rail_depot",
    "road": "pak256_road_depot",
    "road_brick": "pak256_road_depot_brick",
    "tram": "pak256_tram_depot",
    "canal": "pak256_canal_depot",
    "monorail": "pak256_monorail_depot",
    "narrow": "pak256_narrow_rail_depot",
    "wide": "pak256_wide_rail_depot",
    "wide_brick": "pak256_wide_rail_depot_1900",
}
NIGHT_MARK, NIGHT_WINDOW = playercolor.PC2[0], (0x57, 0x65, 0x6F)    # 窓の目印に借りた色（parts_depot.py の night_lit）と、夜に灯る窓の色（site/spec/drawing.md）
PLATE_SIZE, PLATE_AT = (32, 28), (240, 156)     # カーソルの札の大きさと、セルの中の左上（前のカーソルと同じ）


def draw(key, names, work, blender=None):
    """変種を描く。向きごとに Blender を分ける（途中で止めても、描けた絵が残る）。"""
    exe = render.find_blender(blender)
    os.makedirs(work, exist_ok=True)
    t = time.time()
    render.run_blender(render.command(exe, os.path.join(HERE, key + ".py"), work, names), os.path.join(work, f"blender_{names[0]}.log"))
    print(f"[depots] {key} {' '.join(names)}: {time.time() - t:.0f} 秒", flush=True)


def plate(name, dat):
    """カーソルの札: アイコンと同じ地の色のぼかしに、車庫の印（tools/icons_config.json の symbols の depot）を 2 倍で置く。"""
    config = way_icons.json.load(open(way_icons.ICONS_CONFIG, encoding="utf-8"))
    c0, c1 = config["colors"][way_icons.resolve(name, dat)["color"]]
    rows = config["symbols"]["depot"]
    w, h = PLATE_SIZE
    out = Image.new("RGB", PLATE_SIZE)
    px = out.load()
    for y in range(h):
        for x in range(w):
            t = (x + y) / (w + h - 2)
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(c0, c1))
    on = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"}
    edge = {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on
    x0, y0 = (w - 2 * len(rows[0])) // 2, (h - 2 * len(rows)) // 2 - 1
    for points, color in ((edge, way_icons.INK), (on, way_icons.WHITE)):
        for x, y in points:
            out.paste(color, (x0 + 2 * x, y0 + 2 * y, x0 + 2 * x + 2, y0 + 2 * y + 2))
    return post.avoid_special(out)


def paste_over(out, img, at):
    """透明色の所を除いて重ねる（カーソル用。会社の色や夜の色に変わらないよう、特別な色は 1 だけずらす）。"""
    mask = Image.new("L", img.size)
    mask.putdata([0 if p == CLEAR else 255 for p in zip(*[iter(img.tobytes())] * 3)])
    out.paste(post.avoid_special(img), at, mask)


def light(img):
    """目印の画素を、夜に灯る窓の色にする。"""
    data = [NIGHT_WINDOW if p == NIGHT_MARK else p for p in zip(*[iter(img.tobytes())] * 3)]
    out = Image.new("RGB", img.size)
    out.putdata(data)
    return out


def cover(back, front):
    """手前の絵に隠れる奥の絵の画素を、手前の絵と同じにする（#992）。
    上を高架が通る升は本体が高架の高さで切るが、道がつながる北・西の隣の升は奥の絵を切らずに描き足すので、
    高架の向こうに奥の絵が見える。奥の絵の壁の上の面（屋根の影で黒い）は、そこで黒い線になる。
    手前の絵が不透明な所は、ふだんは手前の絵しか見えないので、高架の無いときの見た目は変わらない。"""
    out = back.copy()
    mask = Image.new("L", front.size)
    mask.putdata([0 if p == CLEAR else 255 for p in zip(*[iter(front.tobytes())] * 3)])
    out.paste(front, (0, 0), mask)
    return out


def behind(front, mask):
    """手前の絵から、線路より奥の側の画素（mask の白）を消す（#1793）。口を出た車両の後ろにある戸や壁は、奥の絵だけに残す。
    cover の後に流すので、奥の絵は同じ画素を持ち、車両がいないときの見た目は変わらない。"""
    far = Image.new("L", mask.size)
    far.putdata([255 if p != CLEAR and p[0] > 127 else 0 for p in zip(*[iter(mask.tobytes())] * 3)])
    out = front.copy()
    out.paste(CLEAR, (0, 0), far)
    return out


def assemble(key, work, sheet_path):
    """途中の絵からシートを組んで、sheet_path に書く。"""
    name = THINGS[key]
    found = ami_way.specs()
    dat = way_icons.read_dat(os.path.join(os.path.dirname(found[name]), name + ".dat"))
    cells = {}
    for v in VARIANTS:
        raw = os.path.join(work, f"{v}_raw.png")
        if not os.path.isfile(raw):
            sys.exit(f"[depots] {key}: 途中の絵が無い: {raw}")
        cells[v] = light(level_greys(post.cell(raw, CELL, os.path.join(work, f"{v}_mask.png"))))
    for w in ("", "w"):
        for i in range(4):
            cells[f"b{i}{w}"] = cover(cells[f"b{i}{w}"], cells[f"f{i}{w}"])
    for v in NEAR:
        cells["f" + v] = behind(cells["f" + v], cells["m" + v])
    n = SHEET_CELL
    out = Image.new("RGB", (n * 5, n * 4), CLEAR)
    for r, (k, w) in enumerate((("b", ""), ("f", ""), ("b", "w"), ("f", "w"))):
        for i in range(4):
            out.paste(cells[f"{k}{i}{w}"], (i * n + PUT[0], r * n + PUT[1]))
    cursor = Image.new("RGB", (n, n), CLEAR)
    for k in "bf":
        paste_over(cursor, cells[f"{k}0"], PUT)
    cursor.paste(plate(name, dat), PLATE_AT)
    out.paste(cursor, (4 * n, n))
    out.save(sheet_path)
    way_icons.write(sheet_path, name, found)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く種類（既定は全部: {' '.join(THINGS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "depots"), help="途中の絵とログの置き場")
    ap.add_argument("--jobs", type=int, default=1, help="並べて流す Blender の数（既定 1）")
    ap.add_argument("--variants", nargs="+", help="この変種だけを描く（シートは書かない）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵からシートを組む")
    a = ap.parse_args(argv)
    keys = a.keys or list(THINGS)
    unknown = [k for k in keys if k not in THINGS] + [v for v in a.variants or () if v not in VARIANTS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（種類 {list(THINGS)}・変種 {list(VARIANTS)}）")
    if a.jobs < 1:
        ap.error("--jobs は 1 以上")
    works = {k: os.path.join(os.path.abspath(a.work), k) for k in keys}
    if not a.assemble:
        names = a.variants or VARIANTS
        groups = [(k, g) for k in keys for i in range(4) if (g := tuple(v for v in names if v[1] == str(i)))]
        with ThreadPoolExecutor(a.jobs) as pool:
            for f in [pool.submit(draw, k, g, works[k], a.blender) for k, g in groups]:
                f.result()
    if a.variants:
        return
    for k in keys:
        name = THINGS[k]
        path = os.path.join(os.path.dirname(ami_way.specs()[name]), name + ".png")
        assemble(k, works[k], path)
        print(f"[depots] {os.path.relpath(path, ROOT)} を書いた", flush=True)


if __name__ == "__main__":
    main()
