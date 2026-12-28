"""濃淡の無い広い面（のっぺりした面）があるシートを挙げる。警告だけで、超えても失敗にしない。MIT License。

    python -X utf8 tools/grain_check.py                 # 基点（origin/main との分岐点）から変えたシート
    python -X utf8 tools/grain_check.py --base v0.23.0  # 基点を替える
    python -X utf8 tools/grain_check.py --all           # 全部のシート（種類ごとの分布も出す）
    python -X utf8 tools/grain_check.py --all --verbose # 全部のシートの値を 1 枚ずつ

使い方と読み方は docs/blender-art.md の「のっぺりした面の検査」。

- 5x5 の窓が全部不透明（透明色 #E7FFFF でなく、アルファが 255）で、明るさ（R・G・B の平均）の幅が 60 以下の所を「面」とし、
  面の窓のうち、明るさの標準偏差が 1.5 未満の窓の割合を出す。
- 面の窓の明るさの平均が 190 以下（夏）の割合を、置き場のフォルダで決めた種類のしきい値と比べる。190 を超える窓（雪。白いコンクリートや
  白い壁も入る）の割合は、値を出すだけ。
- シートに同居しているメニューのアイコンとカーソルの升は、同じフォルダの dat・表（.yaml）の icon・cursor が指す升として除く。
- 夏と雪は別々に数え、面の窓が 1500 に満たない側は値を出さない（細い物・小さい物）。
- 測らない絵: glow（*_glow.png）・カーソル（*_cursor.png）・画面の絵（objects/gui/）・blender/ の中の画像。
- 終了コードは、超えても 0。引数や git の誤りは 2。GitHub Actions の中では、超えた物を警告の注記（::warning）でも出す。
"""
import argparse
import glob
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

import redraw_select

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TRANSPARENT = (231, 255, 255)
WINDOW = 5
FACE_RANGE = 60   # 面とみなす、窓の中の明るさの幅の上限
FLAT_STD = 1.5    # これ未満の標準偏差の窓が「平ら」
SNOW_MEAN = 190   # 窓の明るさの平均がこれを超えたら雪の側
MIN_WINDOWS = 1500
BLOCK = 256  # 1 回に数える四角の辺
Image.MAX_IMAGE_PIXELS = None  # 自分のリポジトリの大きなシートを読む（大きすぎる画像の警告を出さない）

# 種類ごとのしきい値（夏の割合がこれを超えたら挙げる）。None は値を出すだけ。値を変えるときは、この表と docs/blender-art.md の表を直す。
# 決め方は docs/blender-art.md の「のっぺりした面の検査」
LIMITS = {
    "街": 0.25,
    "道": 0.25,
    "産業": 0.35,
    "線路": 0.35,
    "車両": 0.45,
    "駅と港": 0.65,
    "空港": 0.60,
    "空港の建物": 0.25,
    "その他": None,
}
# 置き場の先頭の 2 つで種類を決める。ここに無いフォルダは「その他」
FOLDERS = {
    "objects/city": "街",
    "objects/industry": "産業",
    "objects/vehicle": "車両",
    "objects/citycar": "車両",
    "objects/station": "駅と港",
    "objects/airport": "空港",
    "infra/road": "道",
    "infra/crossing": "道",
    "infra/canal": "道",
    "infra/rail": "線路",
    "infra/narrow": "線路",
    "infra/monorail": "線路",
    "infra/tram": "線路",
    "infra/wide": "線路",
}
# 舗装ではなく建物として見る、空港の物の置き場の名前の一部
AIRPORT_BUILDINGS = ("terminal", "tower")


def category(path):
    """リポジトリの中のパス（/ 区切り）の種類。測らない絵は None。"""
    parts = path.split("/")
    name = parts[-1].lower()
    if parts[0] not in ("objects", "infra") or not name.endswith(".png"):
        return None
    if "blender" in parts[:-1] or path.startswith("objects/gui/") or name.endswith(("_glow.png", "_cursor.png")):
        return None
    kind = FOLDERS.get("/".join(parts[:2]), "その他")
    if kind == "空港" and any(word in part for word in AIRPORT_BUILDINGS for part in (*parts[2:-1], name)):
        kind = "空港の建物"
    return kind


def _window(a, f):
    """WINDOW 四方の窓ごとに f（np.maximum・np.minimum・np.add）で畳んだ配列。縦と横に分けて畳むので、窓を作るより速い。"""
    for axis in (0, 1):
        n = a.shape[axis] - WINDOW + 1
        cut = [a[(slice(None),) * axis + (slice(i, i + n),)] for i in range(WINDOW)]
        a = cut[0].copy()
        for c in cut[1:]:
            f(a, c, out=a)
    return a


def shares(rgba):
    """RGBA の配列の (夏の割合, 雪の割合)。面の窓が MIN_WINDOWS に満たない側は None。"""
    faces, flats = [0, 0], [0, 0]  # 夏、雪
    count = WINDOW * WINDOW
    # 大きなシート（9000 万画素超）でも記憶と時間を使い過ぎないよう、BLOCK 四方ずつ数える（窓の分だけ重ねる）。
    # 窓は全部不透明な物だけを数えるので、各区画は不透明な画素を囲む四角に切り詰めてよい（シートの大半は透明）
    for top in range(0, rgba.shape[0] - WINDOW + 1, BLOCK):
        for left in range(0, rgba.shape[1] - WINDOW + 1, BLOCK):
            part = rgba[top:top + BLOCK + WINDOW - 1, left:left + BLOCK + WINDOW - 1]
            solid = part[..., 3] == 255
            if not solid.any():
                continue
            opaque = solid & (part[..., :3] != TRANSPARENT).any(-1)
            rows, cols = np.flatnonzero(opaque.any(1)), np.flatnonzero(opaque.any(0))
            if not rows.size or rows[-1] - rows[0] < WINDOW - 1 or cols[-1] - cols[0] < WINDOW - 1:
                continue
            box = (slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1))
            opaque = opaque[box]
            total = part[box][..., :3].sum(-1, dtype=np.int32)  # 明るさの 3 倍。整数のまま数えるので、窓の和に丸めの誤りが出ない
            face = _window(opaque, np.logical_and) & (_window(total, np.maximum) - _window(total, np.minimum) <= FACE_RANGE * 3)
            s = _window(total, np.add)
            flat = (count * _window(total * total, np.add) - s * s) < (FLAT_STD * 3 * count) ** 2
            snow = s > SNOW_MEAN * 3 * count
            for i, mask in enumerate((face & ~snow, face & snow)):
                faces[i] += int(mask.sum())
                flats[i] += int((flat & mask).sum())
    return tuple(flats[i] / faces[i] if faces[i] >= MIN_WINDOWS else None for i in (0, 1))


CELL = 256  # dat・表に cell_size が無いときの升の大きさ
ICON_REF = re.compile(r'''^[ \t]*(?:icon|cursor)[ \t]*[:=][ \t]*["']?(?:>[ \t]*)?([^\s"',#]+?)\.(\d+)\.(\d+)''', re.M | re.I)
CELL_SIZE = re.compile(r"^[ \t]*cell_size[ \t]*[:=][ \t]*(\d+)", re.M | re.I)


def icon_cells(path, root=ROOT):
    """path のシートの中で、dat・表の icon・cursor が指す升 [(左, 上, 大きさ), ...]。"""
    sheet = os.path.normcase(os.path.abspath(os.path.join(root, path)))
    folder = os.path.dirname(sheet)
    cells = set()
    # シートは、表の隣か、その下のフォルダ（img/ など）にある
    for base in (folder, os.path.dirname(folder)):
        for table in glob.glob(os.path.join(glob.escape(base), "*.dat")) + glob.glob(os.path.join(glob.escape(base), "*.yaml")):
            with open(table, encoding="utf-8", errors="replace") as f:
                text = f.read()
            for block in re.split(r"^-.*$", text, flags=re.M):  # 1 つの dat の物は - の行で区切る
                size = CELL_SIZE.search(block)
                size = int(size.group(1)) if size else CELL
                for name, row, col in ICON_REF.findall(block):
                    if os.path.normcase(os.path.abspath(os.path.join(base, name + ".png"))) == sheet:
                        cells.add((int(col) * size, int(row) * size, size))
    return sorted(cells)


def measure(path, root=ROOT):
    """(パス, 夏の割合, 雪の割合)。"""
    with Image.open(os.path.join(root, path)) as im:
        rgba = np.array(im.convert("RGBA"))
    for left, top, size in icon_cells(path, root):
        rgba[top:top + size, left:left + size, 3] = 0
    return (path, *shares(rgba))


def over(rows):
    """しきい値を超えた行 [(パス, 種類, 夏の割合, しきい値, 雪の割合), ...]。超えた幅の大きい順。"""
    found = []
    for path, summer, snow in rows:
        kind = category(path)
        limit = LIMITS[kind]
        if summer is not None and limit is not None and summer > limit:
            found.append((path, kind, summer, limit, snow))
    return sorted(found, key=lambda x: (x[3] - x[2], x[0]))


def all_sheets(root=ROOT):
    """測る絵の全部（追跡している物と、無視されていない新しい物）。"""
    return [p for p in redraw_select.repo_files(root) if category(p) and os.path.isfile(os.path.join(root, p))]


def changed_sheets(root=ROOT, base=None):
    """(基点の SHA, 基点から変わった測る絵)。"""
    base, changed = redraw_select.changed_files(root, base)
    return base, [p for p in changed if category(p) and os.path.isfile(os.path.join(root, p))]


def fmt(value):
    return "-" if value is None else f"{value:.2f}"


def report(rows, verbose=False, distribution=False, annotate=False):
    """結果の行。annotate は GitHub Actions の警告の注記も足す。"""
    lines = []
    if distribution:
        lines.append("種類ごとの夏の値（測った枚数 / 中央 / 上位 1 割の境 / 最大 / しきい値）")
        for kind, limit in LIMITS.items():
            values = [s for p, s, _ in rows if s is not None and category(p) == kind]
            if values:
                lines.append(f"  {kind}: {len(values)} 枚 / {np.median(values):.2f} / {np.quantile(values, 0.9):.2f} / "
                             f"{max(values):.2f} / {fmt(limit)}")
        lines.append("種類ごとの雪の値（値を出すだけ。測った枚数 / 中央 / 上位 1 割の境 / 最大）")
        for kind in LIMITS:
            values = [w for p, _, w in rows if w is not None and category(p) == kind]
            if values:
                lines.append(f"  {kind}: {len(values)} 枚 / {np.median(values):.2f} / {np.quantile(values, 0.9):.2f} / {max(values):.2f}")
    if verbose:
        for path, summer, snow in sorted(rows):
            lines.append(f"{path}: {category(path)} 夏 {fmt(summer)} 雪 {fmt(snow)}")
    found = over(rows)
    skipped = sum(summer is None for _, summer, _ in rows)
    lines.append(f"{len(rows)} 枚を見た（面が小さく夏を測らない物 {skipped} 枚）。しきい値を超えた物 {len(found)} 枚")
    for path, kind, summer, limit, snow in found:
        text = f"{path}: {kind} {summer:.2f}（しきい値 {limit:.2f}。雪 {fmt(snow)}）"
        lines.append("  " + text)
        if annotate:
            lines.append(f"::warning file={path},title=のっぺりした面::{text}。docs/blender-art.md の「のっぺりした面の検査」")
    if found:
        lines.append("超えた物は等倍で開いて見る（落ちる検査ではない）。値を通すために粒や汚れを足さない。")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="全部のシートを測る")
    group.add_argument("--base", help="変えたシートを選ぶ基点（既定は origin/main との分岐点）")
    ap.add_argument("--verbose", action="store_true", help="1 枚ずつ値を出す")
    ap.add_argument("--jobs", type=int, default=os.cpu_count(), help="並べて測る数")
    args = ap.parse_args(argv)
    if args.all:
        files = all_sheets()
    else:
        base, files = changed_sheets(base=args.base)
        print(f"基点 {base[:8]} から変えたシート {len(files)} 枚")
    if len(files) > 8 and args.jobs > 1:
        with ProcessPoolExecutor(min(args.jobs, 8)) as ex:
            rows = list(ex.map(measure, files))
    else:
        rows = [measure(f) for f in files]
    if rows:
        annotate = os.environ.get("GITHUB_ACTIONS") == "true"
        print("\n".join(report(rows, args.verbose, args.all, annotate)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
