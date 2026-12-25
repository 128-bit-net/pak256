"""#1144 の数え。基点のコミットの中身を数える。使い方: python -X utf8 count.py [コミット]

画像の決まりの計算は全部を読み直すので、数分かかる。
"""
import ast, collections, io, re, subprocess, sys
from multiprocessing import Pool

REV = sys.argv[1] if len(sys.argv) > 1 else "8c9c45e6"
M = 1 << 20


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def tree():
    """{パス: (blob, 大きさ)}。"""
    out = {}
    for line in git("ls-tree", "-r", "-l", "-z", REV).split(b"\0"):
        if line:
            meta, path = line.split(b"\t", 1)
            out[path.decode("utf-8")] = (meta.split()[2].decode(), int(meta.split()[3]))
    return out


def text(path):
    return git("show", f"{REV}:{path}").decode("utf-8", "replace")


def rule(item):
    """1 枚に、幅の上限と 256 色を当てた後の大きさ（元より大きくなる物は元のまま）。"""
    from PIL import Image
    path, blob, size = item
    im = Image.open(io.BytesIO(git("cat-file", "blob", blob)))
    wide = im.width > 1600
    if wide:
        small = im.convert("RGB").resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    else:
        small = im.convert("RGB")
    png = path.endswith(".png")

    def saved(x, **kw):
        b = io.BytesIO()
        x.save(b, "PNG" if png else "JPEG", **kw)
        return min(size, b.tell())

    kw = {"optimize": True} if png else {"quality": 90}
    width_only = saved(small, **kw) if wide else size
    both = saved(small.quantize(256, method=Image.Quantize.MEDIANCUT), **kw) if png else width_only
    return size, wide, width_only, both


def main():
    files = tree()
    images = [p for p in files if p.startswith("docs/records/") and p.endswith((".png", ".jpg"))]
    print("追跡ファイル", len(files), "合計 MiB", round(sum(s for _, s in files.values()) / M))
    print("記録の画像 枚", len(images), "MiB", round(sum(files[p][1] for p in images) / M))

    py = {p: text(p) for p in files if p.endswith(".py") and not p.startswith("docs/records/")}
    print("py（記録を除く）本", len(py), "行", sum(s.count("\n") for s in py.values()))
    print("長いファイル", sorted(((s.count("\n"), p) for p, s in py.items()), reverse=True)[:3])
    same = collections.defaultdict(list)
    for p, s in py.items():
        if p.startswith(("objects/", "tools/", "site/")):
            for node in ast.walk(ast.parse(s)):
                if isinstance(node, ast.FunctionDef) and node.end_lineno - node.lineno >= 3:
                    same[ast.dump(node)].append((p, node.end_lineno - node.lineno + 1))
    dup = [v for v in same.values() if len({p for p, _ in v}) > 1]
    print("別のファイルにある同じ中身の関数（4 行以上） 組", len(dup), "余分な行", sum(sum(n for _, n in v[1:]) for v in dup))
    print("ImageDraw を使う objects/ の py", [p for p, s in py.items() if p.startswith("objects/") and "ImageDraw" in s])
    print("getdata の呼び出し", sum(s.count(".getdata(") for s in py.values()))

    for p in ("docs/art-style.md", "docs/game-check.md", "docs/layout.md", "docs/vehicles.md", "docs/blender-art.md"):
        lines = text(p).splitlines()
        past = sum(len(x.encode()) for x in lines if re.search(r"#\d+|20\d\d-\d\d-\d\d", x))
        print(p, "KiB", round(files[p][1] / 1024), "行", len(lines), "issue 番号か日付を含む行 KiB", round(past / 1024))
    for p, first, last in (("docs/layout.md", "## 道具", "## "), ("docs/blender-art.md", "## 置き場", "## ")):
        lines = text(p).splitlines()
        at = next((i for i, x in enumerate(lines) if x.startswith(first)), None)
        if at is None:
            continue
        end = next((i for i in range(at + 1, len(lines)) if lines[i].startswith(last)), len(lines))
        print(p, first, "の節 KiB", round(sum(len(x.encode()) for x in lines[at:end]) / 1024))

    recent = [(p, *files[p]) for p in images if re.match(r"docs/records/2026-12-(2\d|3\d)", p)]
    with Pool(12) as pool:
        res = pool.map(rule, recent, chunksize=4)
    print("12-20 以降の画像 枚", len(res), "MiB", round(sum(r[0] for r in res) / M), "幅 1600 超", sum(r[1] for r in res))
    print("幅だけ MiB", round(sum(r[2] for r in res) / M), "幅と 256 色（PNG） MiB", round(sum(r[3] for r in res) / M))
    dirs = collections.defaultdict(list)
    for (p, _, size) in recent:
        dirs[p.split("/")[2]].append(size)
    counts = sorted(len(v) for v in dirs.values())
    print("フォルダ", len(counts), "枚数の中央値", counts[len(counts) // 2], "20 枚超", sum(n > 20 for n in counts),
          "5MiB 超", sum(sum(v) > 5 * M for v in dirs.values()))


if __name__ == "__main__":
    main()
