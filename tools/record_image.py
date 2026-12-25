"""記録（docs/records/）に残す画像を決まりの形にする道具（docs/layout.md の「記録の画像」。#1147）。

    python -X utf8 tools/record_image.py 画像 ...                横 1600px まで。小さくなるなら PNG を JPEG にする（名前が変わる）
    python -X utf8 tools/record_image.py --full-color 画像 ...   色を 1 画素まで見る絵。PNG のまま
    python -X utf8 tools/record_image.py --check <基点>          基点の後に足した画像に、大きすぎる物が無いか（CI の docs-lint）
"""
import argparse
import io
import os
import subprocess
import sys

MAX_WIDTH = 1600
MAX_BYTES = 3 * 512 * 1024  # 1.5MiB。決まりの形にした 2026-12-20〜25 の画像で1624 枚のうち超えるのは 9 枚
SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp")


def encode(path, full_color=False):
    """決まりの形にした中身。(拡張子, バイト列) を返す。元のままでよいときは None。

    色は減らさない（256 色にすると、面積の小さい色が別の色に化ける）。
    横 MAX_WIDTH まで縮め、PNG は可逆の PNG と JPEG の小さい方にする。透けのある絵と full_color の絵は PNG のまま。
    """
    from PIL import Image

    suffix = os.path.splitext(path)[1].lower()
    if suffix not in (".png", ".jpg", ".jpeg"):
        return None
    with Image.open(path) as opened:
        if getattr(opened, "is_animated", False):
            return None
        opened.load()
        alpha = opened.has_transparency_data and opened.convert("RGBA").getchannel("A").getextrema()[0] < 255
        im = opened.convert("RGBA" if alpha else "RGB")
    wide = im.width > MAX_WIDTH
    if wide:
        im = im.resize((MAX_WIDTH, max(1, round(im.height * MAX_WIDTH / im.width))), Image.LANCZOS)
    elif suffix != ".png":
        return None  # JPEG を保存し直すと画質だけが落ちる

    def saved(fmt, **kw):
        out = io.BytesIO()
        im.save(out, fmt, **kw)
        return out.getvalue()

    jpeg = {"quality": 90, "subsampling": 0}
    if suffix != ".png":
        return suffix, saved("JPEG", **jpeg)
    choices = [(".png", saved("PNG", optimize=True))]
    if not full_color and not alpha:
        choices.append((".jpg", saved("JPEG", **jpeg)))
    new_suffix, data = min(choices, key=lambda c: len(c[1]))
    if not wide and len(data) >= os.path.getsize(path):
        return None
    return new_suffix, data


def shrink(path, full_color=False):
    """path を決まりの形に書き換える。(書いたパス, 前の大きさ, 後の大きさ) を返す。拡張子が変わるときは元を消す。"""
    before = os.path.getsize(path)
    made = encode(path, full_color)
    if made is None:
        return path, before, before
    suffix, data = made
    stem, old = os.path.splitext(path)
    target = path if suffix == old.lower() else stem + suffix
    if target != path and os.path.exists(target):
        raise FileExistsError(f"{target} がある。{path} は書き換えない")
    with open(target, "wb") as f:
        f.write(data)
    if target != path:
        os.remove(path)
    return target, before, len(data)


def too_large(base, root="."):
    """基点の後に足した（名前を変えた物は除く）docs/records/ の画像のうち、MAX_BYTES を超える物。[(パス, 大きさ)]。"""
    def git(*args):
        return subprocess.run(["git", "-C", root, *args], capture_output=True, check=True).stdout

    names = git("diff", "--name-only", "-z", "-M", "--diff-filter=A", base, "HEAD", "--", "docs/records")
    found = []
    for name in names.decode("utf-8").split("\0"):
        if name.lower().endswith(SUFFIXES):
            size = int(git("cat-file", "-s", f"HEAD:{name}"))
            if size > MAX_BYTES:
                found.append((name, size))
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("images", nargs="*")
    parser.add_argument("--full-color", action="store_true", help="JPEG にしない（決まりの例外の絵）")
    parser.add_argument("--check", metavar="基点")
    args = parser.parse_args(argv)
    if args.check:
        found = too_large(args.check)
        for name, size in found:
            print(f"大きすぎる記録の画像: {name} {size / 1024 / 1024:.1f}MiB（上限 {MAX_BYTES / 1024 / 1024:.1f}MiB）")
        if found:
            print("tools/record_image.py で縮めるか、見せる所を切り出す（docs/layout.md の「記録の画像」）。")
        return 1 if found else 0
    if not args.images:
        parser.error("画像か --check を指定する")
    for path in args.images:
        target, before, after = shrink(path, args.full_color)
        print(f"{path}: {before // 1024}KiB → {after // 1024}KiB" + (f"（{target}。文書のリンクを直す）" if target != path else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
