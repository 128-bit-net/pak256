"""描いた絵を、ゲームの色（R・G・B を 8 段きざみに落とす）の見た目と数字で確かめる（#1192）。MIT License。
ほかのリポジトリへは、このファイル 1 つを写せば使える（Pillow と numpy だけ）。

使い方（リポジトリの中で流す）:
    python -X utf8 tools/game_colors.py                       # 基点（origin/main との分かれ目）から変わった絵
    python -X utf8 tools/game_colors.py <シート.png>... --base <コミット> --max 71
    python -X utf8 tools/game_colors.py --survey infra objects  # ゲームの色でのっぺりする面の多い絵の順

面の選び方: 透明でない画素のうち、--spread（R・G・B の差の上限）・--min・--max（緑の明るさ）、または --near RRGGBB --tol、--rect x,y,w,h。
半透明（α 8〜254）の画素は、下地と混ざって画面の色が決まらないので面に入れない（図では下地と混ぜずに描く）。git が無視する絵は自動で拾えない。
数字: 横の隣と色が違う画素の割合（元の色・ゲームの色）、ゲームの色の緑の段の内訳、色ずれ（赤紫・黄緑）の画素の割合。
元の色では濃淡があるのにゲームの色でほとんど消えた面には「平ら」の印を付ける（平らでよい面もあるので、止めない）。
--survey は、絵のフォルダと --dat（既定 build/dat。ビルドで作る dat の置き場）の dat から各コマの季節を引き、消えた面のうち雪の絵の割合を出す。
図は夏の絵に消えた面があれば、そこを切り抜く。dat に無い絵の季節は「-」。
図は --out（既定 build/game_colors/）に、左から 前の元の色・前のゲームの色・今の元の色・今のゲームの色、上が等倍、下が 4 倍。
"""
import argparse
import io
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # シートは大きい（自分のリポジトリの絵だけを読む）

CLEAR = "E7FFFF"
FLAT_ORIGINAL, FLAT_GAME = 30.0, 15.0  # 元の色の割合がこれ以上で、ゲームの色がこれ以下なら「平ら」
BLOCK = 8        # --survey の升目（px）
VARIED = 4       # 升目の中の元の色がこれ以上の種類で、ゲームの色が 1 色なら、濃淡が消えた升目


def rgb_of(text):
    v = int(text, 16)
    return np.array([v >> 16, v >> 8 & 255, v & 255], np.int32)


def game(rgb):
    """ゲームの色（本体の 16 ビットの色のうち、赤・緑・青の上 5 ビット）"""
    return rgb & ~7


def load(source, clear=CLEAR):
    """(高さ, 幅, 3) の色と、不透明な画素の真偽。source はパスかファイル。α の境は本体の image_writer.cc と同じ"""
    with Image.open(source) as image:
        v = np.asarray(image.convert("RGBA"), np.int32)
    alpha = v[..., 3]
    rgb = np.where(alpha[..., None] > 7, v[..., :3], rgb_of(clear))  # α 7 以下は画面に出ないので、透明色にする
    return rgb, (alpha == 255) & (rgb != rgb_of(clear)).any(axis=2)


def select(rgb, opaque, spread=255, low=0, high=255, near=None, tol=24, rect=None, exclude=()):
    mask = opaque & (rgb.max(axis=2) - rgb.min(axis=2) <= spread) & (rgb[..., 1] >= low) & (rgb[..., 1] <= high)
    if near:
        mask &= (np.abs(rgb - rgb_of(near)) <= tol).all(axis=2)
    if rect:
        x, y, w, h = rect
        inside = np.zeros_like(mask)
        inside[y:y + h, x:x + w] = True
        mask &= inside
    for x, y, w, h in exclude:
        mask[y:y + h, x:x + w] = False
    return mask


def differ(rgb, mask):
    """横の隣と色が違う画素の割合（%）。両方が面の画素の組だけを数える"""
    both = mask[:, 1:] & mask[:, :-1]
    n = int(both.sum())
    return 100.0 * int(((rgb[:, 1:] != rgb[:, :-1]).any(axis=2) & both).sum()) / n if n else 0.0


def measure(rgb, mask):
    """面の数字。色ずれは灰色の面のためのもの（色のある面では意味が無い）"""
    g = game(rgb)
    n = int(mask.sum())
    levels = g[mask] >> 3
    r, gr, b = levels[:, 0], levels[:, 1], levels[:, 2]
    magenta = (r > gr) | (b > gr)
    green = ~magenta & ((gr > r) | (gr - b > 1))   # 青の 1 段下は、暖かい灰色として数えない
    steps = {int(k): 100.0 * int(c) / n for k, c in zip(*np.unique(gr, return_counts=True))}
    return {"pixels": n, "original": differ(rgb, mask), "game": differ(g, mask), "steps": steps,
            "magenta": 100.0 * int(magenta.sum()) / n if n else 0.0,
            "green": 100.0 * int(green.sum()) / n if n else 0.0}


def is_flat(m):
    return m["original"] >= FLAT_ORIGINAL and m["game"] <= FLAT_GAME


def describe(m):
    steps = " ".join(f"{k}:{v:.0f}%" for k, v in sorted(m["steps"].items()) if v >= 1)
    return (f"画素 {m['pixels']}・隣と違う 元 {m['original']:.0f}% / ゲーム {m['game']:.0f}%・色ずれ 赤紫 {m['magenta']:.0f}% 黄緑 "
            f"{m['green']:.0f}%・段 {steps}{'　★平ら' if is_flat(m) else ''}")


def window(mask, size):
    """面の画素が一番多い size 四方の左上"""
    h, w = mask.shape
    total = np.zeros((h + 1, w + 1), np.int64)
    total[1:, 1:] = mask.cumsum(axis=0).cumsum(axis=1)
    sx, sy = min(size, w), min(size, h)
    count = total[sy:, sx:] - total[:-sy, sx:] - total[sy:, :-sx] + total[:-sy, :-sx]
    y, x = np.unravel_index(int(count.argmax()), count.shape)
    return int(x), int(y), sx, sy


def figure(before, now, box, zoom=4, clear=CLEAR):
    """前（無ければ None）と今の、元の色とゲームの色。上が等倍、下が zoom 倍"""
    x, y, w, h = box
    tiles = []
    for rgb in (before, now):
        for convert in (lambda v: v, lambda v: np.where((v == rgb_of(clear)).all(axis=2, keepdims=True), v, game(v))):
            tile = np.full((h, w, 3), 255, np.uint8)
            if rgb is not None:
                part = convert(rgb[y:y + h, x:x + w]).astype(np.uint8)
                tile[:part.shape[0], :part.shape[1]] = part
            tiles.append(Image.fromarray(tile))
    gap = 8
    out = Image.new("RGB", ((w * zoom + gap) * 4 - gap, h + gap + h * zoom), (255, 255, 255))
    for i, tile in enumerate(tiles):
        out.paste(tile, ((w * zoom + gap) * i, 0))
        out.paste(tile.resize((w * zoom, h * zoom), Image.NEAREST), ((w * zoom + gap) * i, h + gap))
    return out


def flattened(rgb, opaque):
    """濃淡が消えた升目（BLOCK 四方の全部に絵があり、元の色は VARIED 種類以上、ゲームの色は 1 色）の真偽の表"""
    h, w = opaque.shape[0] // BLOCK, opaque.shape[1] // BLOCK

    def blocks(a):
        return a[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK).swapaxes(1, 2).reshape(h, w, BLOCK * BLOCK)

    def key(v):
        return v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2]

    full = blocks(opaque).all(axis=2)
    original = np.sort(blocks(key(rgb)), axis=2)
    colors = blocks(key(game(rgb)))
    kinds = 1 + (original[..., 1:] != original[..., :-1]).sum(axis=2)
    return full & (kinds >= VARIED) & (colors == colors[..., :1]).all(axis=2)


def survey(rgb, opaque):
    """(濃淡の消えた面の画素数, その面の mask)"""
    found = flattened(rgb, opaque)
    mask = np.zeros_like(opaque)
    mask[:found.shape[0] * BLOCK, :found.shape[1] * BLOCK] = np.repeat(np.repeat(found, BLOCK, 0), BLOCK, 1)
    return int(mask.sum()), mask


def seasons(folders):
    """folders の下の dat から {(絵の名前, 行, 列): 雪の絵か}。雪でない季節も指すコマは雪にしない。
    雪の番号は、道の image[向き][季節] では 1。建物の backimage・frontimage[向き][y][x][高さ][コマ][季節] では、
    その dat の季節の数が 2・3 なら 1、4（夏・秋・冬・春）なら 2、5 なら 4（本体の obj/gebaeude.cc の effective_season）"""
    found = {}
    for folder in folders:
        for top, _, names in os.walk(folder):
            for name in names:
                if not name.endswith(".dat"):
                    continue
                refs = []
                with open(os.path.join(top, name), encoding="utf-8", errors="replace") as f:
                    for line in f:
                        m = re.match(r"\s*(\w*image)((?:\[[^\]]*\])+)\s*=\s*>?\s*(?:[^,]*/)?([^/,.\s]+)\.(\d+)\.(\d+)", line, re.I)
                        if m:
                            refs.append((re.findall(r"\[([^\]]*)\]", m[2]), (m[3], int(m[4]), int(m[5]))))
                count = 1 + max((int(index[-1]) for index, _ in refs if len(index) == 6), default=0)
                for index, cell in refs:
                    if len(index) == 6:
                        snow = int(index[-1]) == {2: 1, 3: 1, 4: 2, 5: 4}.get(count)
                    else:
                        snow = len(index) == 2 and not index[0].isdigit() and index[1] == "1"
                    found[cell] = found.get(cell, True) and snow
    return found


def split_snow(mask, stem, table, cell):
    """(夏の絵の mask, 雪の絵の画素数)。dat にコマが 1 つも無ければ雪は None"""
    if not any(k[0] == stem for k in table):
        return mask, None
    summer = mask.copy()
    for (name, row, col), snow in table.items():
        if name == stem and snow:
            summer[row * cell:(row + 1) * cell, col * cell:(col + 1) * cell] = False
    return summer, int(mask.sum()) - int(summer.sum())


def git(*args, cwd):
    done = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=cwd, capture_output=True)
    if done.returncode:
        raise SystemExit(f"git {' '.join(args)} が失敗した: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def committed(root, ref, path):
    """ref の版の絵。その版に無ければ None"""
    name = os.path.relpath(path, root).replace(os.sep, "/")
    if not git("ls-tree", ref, "--", name, cwd=root):
        return None
    return io.BytesIO(git("show", f"{ref}:{name}", cwd=root))


def changed(root, ref, skip):
    """ref から変わった PNG と、まだ追跡していない PNG。skip（図の置き場）の下は除く"""
    names = git("diff", "--name-only", "--diff-filter=AMR", ref, "--", "*.png", cwd=root) \
        + git("ls-files", "--others", "--exclude-standard", "--", "*.png", cwd=root)
    skip = os.path.normcase(os.path.abspath(skip)) + os.sep
    paths = [os.path.join(root, n) for n in names.decode("utf-8").splitlines()]
    return [p for p in paths if not os.path.normcase(os.path.abspath(p)).startswith(skip)]


def pngs(paths):
    for path in paths:
        if os.path.isdir(path):
            for folder, _, names in sorted(os.walk(path)):
                yield from (os.path.join(folder, n) for n in sorted(names) if n.endswith(".png"))
        else:
            yield path


def numbers(text):
    return tuple(int(v) for v in text.split(","))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sheets", nargs="*", help="絵かフォルダ。省くと基点から変わった PNG")
    ap.add_argument("--base", help="前の絵のコミット（省くと origin/main との分かれ目）")
    ap.add_argument("--survey", action="store_true", help="濃淡の消えた面の多い順に並べ、--top 件の図を出す")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--dat", action="append", help="季節を引く dat の置き場（省くと <リポジトリ>/build/dat。絵のフォルダの dat も読む）")
    ap.add_argument("--cell", type=int, default=512, help="季節を引くときのコマの px")
    ap.add_argument("--spread", type=int, default=255, help="R・G・B の差の上限（灰色の面は 24）")
    ap.add_argument("--min", type=int, default=0, dest="low")
    ap.add_argument("--max", type=int, default=255, dest="high")
    ap.add_argument("--near", help="この色 RRGGBB に近い画素だけ")
    ap.add_argument("--tol", type=int, default=24)
    ap.add_argument("--rect", type=numbers, help="x,y,幅,高さ")
    ap.add_argument("--exclude", type=numbers, action="append", default=[], help="除く四角（アイコンなど）")
    ap.add_argument("--clear", default=CLEAR, help="透明色")
    ap.add_argument("--size", type=int, default=96, help="図に切り抜く大きさ")
    ap.add_argument("--out", help="図の置き場（省くと <リポジトリ>/build/game_colors）")
    a = ap.parse_args(argv)
    root = git("rev-parse", "--show-toplevel", cwd=os.getcwd()).decode("utf-8").strip()
    out = a.out or os.path.join(root, "build", "game_colors")
    base = a.base
    if not base and not (a.survey and a.sheets):  # 絵を名指しした survey は、前の版を読まない
        base = git("merge-base", "HEAD", "origin/main", cwd=root).decode().strip()
    paths = list(pngs(a.sheets)) if a.sheets else changed(root, base, out)
    if not paths:
        print("見る絵が無い")
        return 0
    os.makedirs(out, exist_ok=True)

    def save(path, before, rgb, box):
        name = os.path.splitext(os.path.relpath(os.path.abspath(path), root))[0].replace(os.sep, "_").replace("..", "up")
        figure(before, rgb, box, clear=a.clear).save(os.path.join(out, name + ".png"))
        return os.path.join(out, name + ".png")

    if a.survey:
        folders = set(a.dat or [os.path.join(root, "build", "dat")])
        table = seasons(folders | {os.path.dirname(os.path.abspath(p)) for p in paths})

        def look(path):
            rgb, opaque = load(path, a.clear)
            count, mask = survey(rgb, select(rgb, opaque, a.spread, a.low, a.high, a.near, a.tol, a.rect, a.exclude))
            summer, snow = split_snow(mask, os.path.splitext(os.path.basename(path))[0], table, a.cell)
            return rgb, opaque, count, mask, summer, snow

        found = []
        for path in paths:
            rgb, opaque, count, mask, _, snow = look(path)
            if count:
                found.append((count, 100.0 * count / int(opaque.sum()), path, measure(rgb, mask),
                              "-" if snow is None else f"{100.0 * snow / count:.0f}%"))
        found.sort(key=lambda f: (-f[0], f[2]))
        print("順\t絵\t消えた面の画素\t絵の中の割合\t隣と違う(元)\t隣と違う(ゲーム)\tうち雪の絵")
        for i, (count, share, path, m, snow) in enumerate(found, 1):
            print(f"{i}\t{os.path.relpath(path, root)}\t{count}\t{share:.0f}%\t{m['original']:.0f}%\t{m['game']:.0f}%\t{snow}")
        for _, _, path, _, _ in found[:a.top]:
            rgb, _, _, mask, summer, snow = look(path)
            x, y, w, h = box = window(summer if summer.any() else mask, a.size)
            season = "" if snow is None else "夏の絵・" if summer.any() else "雪の絵・"
            print(f"図: {save(path, None, rgb, box)}（{season}コマの行 {(y + h // 2) // a.cell} 列 {(x + w // 2) // a.cell}）")
        return 0

    for path in paths:
        rgb, opaque = load(path, a.clear)
        mask = select(rgb, opaque, a.spread, a.low, a.high, a.near, a.tol, a.rect, a.exclude)
        name = os.path.relpath(path, root)
        if not mask.any():
            print(f"{name}: 面の画素が無い")
            continue
        old = committed(root, base, os.path.abspath(path))
        before = None
        print(name)
        if old:
            before, old_opaque = load(old, a.clear)
            old_mask = select(before, old_opaque, a.spread, a.low, a.high, a.near, a.tol, a.rect, a.exclude)
            if old_mask.any():
                print("  前:", describe(measure(before, old_mask)))
        print("  今:", describe(measure(rgb, mask)))
        print("  図:", save(path, before, rgb, window(mask, a.size)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
