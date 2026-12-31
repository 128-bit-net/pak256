"""変えたファイルから、push の前に流すテストと検査を選んで並べて流す（#1501）。MIT License。

    python -X utf8 tools/pick_tests.py                  # origin/main との分岐点からの差分（未コミット・未追跡も）
    python -X utf8 tools/pick_tests.py --list           # 選んだ物と理由だけを出す（流さない）
    python -X utf8 tools/pick_tests.py --files a b ...  # 差分の代わりに、ファイルを名指しする
    python -X utf8 tools/pick_tests.py --record         # 全部のテストを流して、表（pick_tests_reads.json）を作り直す（約 6 分）
    オプション: --base <比べる先>（既定 origin/main）、--jobs <並べる本数>

手元の早い気付きのための道具で、CI の代わりにしない。CI は全部を流す。redraw と、画面なしの本体に読ませる確かめ（load_check.py の --sim）はここでは流さない。
1 つでも落ちたら終了コード 1。

選び方:
  1. 変えたテスト自身と、名前（foo.py → test_foo.py・test_foo_*.py）。
  2. 表（pick_tests_reads.json）: テストが開いたファイルを --record で実際に記録した物。フォルダの中を広く読むテストは、
     「そのフォルダの下の、その拡張子の全部」、ほかは開いたファイルそのもの。import も開くので、ここに入る。
     足した・消した・移したファイルは、テストが中身の一覧を取ったフォルダ（表の lists）の下で、読む拡張子と同じなら当たる。
     子プロセスの git ls-files で作る一覧は記録できないので、そこは漏れる。
  3. 表に無いテスト（記録の後に足した物）は、中身に変えたファイルの名前か、直下のフォルダの名前が書いてあれば選ぶ。
  4. いつも流す物（ALWAYS）。
  5. ほかの検査: 足した記録の画像の大きさ（record_image と同じ上限）、docs-lint（文書・その設定）、初期マップの街の車の値、
     組んだ pak の検査（PAK_CHECKS。物の表・dat、初期マップ、simuconf.tab、それを読む道具を変えたとき。pak は 1 回だけ組む）。
     way.json は build.py が読まない（pak になるのは隣の .dat と .png）ので、pak の検査は選ばない。dat との食い違いは test_ami_way.py が見る。
"""
import argparse
import contextlib
import fnmatch
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

import record_image
import run_tests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
READS = os.path.join(HERE, "pick_tests_reads.json")
TRACE = os.path.join(HERE, "ci", "read_trace")  # --record が使う sitecustomize
ALWAYS = ("test_doc_code.py", "test_text.py")  # 軽くて、何を変えても落ちうる
PICK_VERSION = "pick-tests"  # 検査のために作る zip の版の名前。見終わったら消す
# CI の build ジョブが、組んだ pak で流す検査。中の並びは順に流し、組どうしは並べて流す
PAK_CHECKS = (
    (("check_names.py",),),
    (("check_demo.py",),),
    (("package.py", PICK_VERSION), ("check_zip.py", f"dist/pak256-{PICK_VERSION}.zip")),
    (("source_zip.py", PICK_VERSION),),
    (("load_check.py",),),  # --sim（Linux の本体）を渡さないので、pak を直に読む方だけ
)
PAK_ZIPS = (f"dist/pak256-{PICK_VERSION}.zip", f"dist/source/pak256-{PICK_VERSION}-source.zip")
PAK_FILES = ("demo/demo.sve", "config/simuconf.tab") + tuple("tools/" + n for n in (
    "build.py", "datgen.py", "pak_meta.py", "pakimage.py", "released_objects.py", "released_objects.json", "removed_names.txt",
    "check_names.py", "check_demo.py", "package.py", "check_zip.py", "source_zip.py", "load_check.py"))
PAK_JOB = "pak を組む検査"
PAK_SECONDS = 40  # build.py が 33 秒、並べた検査が 7 秒（2026-12-31 の手元）
USES_TABLE = ("test_pick_tests.py",)  # 表そのものの検査。見本のファイル名が中身にあるだけなので、中身の一致では選ばない
SWEEP = 0.6  # フォルダの下の同じ拡張子のこの割合以上を開くテストは、フォルダの全部を読むと数える


def git(*args, root=ROOT):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, check=True).stdout.decode("utf-8")


def changed_files(base):
    merge_base = git("merge-base", base, "HEAD").strip()
    names = git("diff", "--name-only", "--no-renames", "-z", merge_base).split("\0")
    names += git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return sorted({n for n in names if n})


def base_files(base):
    """基点にも手元にもあるファイル（これ以外の変わったファイルは、足したか消した物）。"""
    merge_base = git("merge-base", base, "HEAD").strip()
    old = git("ls-tree", "-r", "--name-only", "-z", merge_base).split("\0")
    return {p for p in old if p and os.path.exists(os.path.join(ROOT, p))}


def parents(path):
    while path:
        path = posixpath.dirname(path)
        yield path or "."


def compress_dirs(listed, tracked):
    """一覧を取ったフォルダ。下の全部のフォルダも取っていれば "dir/**" にまとめる。"""
    dirs = {d for p in tracked for d in parents(p)}
    listed = listed & dirs
    full = {d for d in listed if all(s in listed for s in dirs if s.startswith(d + "/"))}
    out = []
    for d in sorted(listed):
        if any(a in full and a != "." for a in parents(d)):
            continue
        out.append(f"{d}/**" if d in full and d != "." else d)
    return out


def listed_above(path, lists, old_dirs):
    """path の親から、基点にもあるフォルダまでのどれかを、テストが一覧に取っていたか。"""
    for d in parents(path):
        if any(d == p or (p.endswith("/**") and (d == p[:-3] or d.startswith(p[:-2]))) for p in lists):
            return d
        if d in old_dirs:
            return None
    return None


def compress(opened, tracked):
    """開いたファイル（git の物だけ）を、パターンの並びにする。"dir/*.ext" は下の全部（fnmatch の * は / もまたぐ）。"""
    def ext_of(p):
        return os.path.splitext(p)[1]

    out = []
    for ext in sorted({ext_of(p) for p in opened}):
        every = [p for p in tracked if ext_of(p) == ext]
        read = {p for p in opened if ext_of(p) == ext}

        def walk(prefix, files):
            hit = [p for p in files if p in read]
            if not hit:
                return
            # 直下（""）はまとめない。深い所ほど、少ない数でもまとめる
            if prefix and len(hit) >= SWEEP * len(files) and (len(hit) > 1 or prefix.count("/") >= 3):
                out.append(f"{prefix}*{ext}")
                return
            subs = {}
            for p in files:
                rest = p[len(prefix):]
                if "/" in rest:
                    subs.setdefault(prefix + rest.split("/")[0] + "/", []).append(p)
                elif p in read:
                    out.append(p)
            for sub in sorted(subs):
                walk(sub, subs[sub])

        walk("", every)
    return out


def test_names(folder=HERE):
    return run_tests.modules(folder)


def load_reads():
    with open(READS, encoding="utf-8") as f:
        return json.load(f)


def select(files, reads=None, folder=HERE, known=None):
    """(選んだテスト {名前: 理由}, どれにも当たらないファイル)。known は基点にも手元にもあるファイル（None は全部がそう）。"""
    reads = load_reads() if reads is None else reads
    old_dirs = {d for p in known or () for d in parents(p)}
    names = test_names(folder)
    tests, hit = {}, set()
    for f in files:
        name = f.rsplit("/", 1)[-1]
        stem = os.path.splitext(name)[0]
        for test in names:
            why = None
            if f == f"tools/{test}":
                why = "変えた"
            elif f.endswith(".py") and (test == f"test_{stem}.py" or test.startswith(f"test_{stem}_")):
                why = f"名前: {name}"
            elif test in reads:
                pattern = next((p for p in reads[test]["reads"] if fnmatch.fnmatchcase(f, p)), None)
                if pattern:
                    why = f"読む（{pattern}）: {f}"
                elif known is not None and f not in known:
                    ext = os.path.splitext(f)[1]
                    if any(p.endswith(ext) for p in reads[test]["reads"]) and ext:
                        d = listed_above(f, reads[test].get("lists", ()), old_dirs)
                        if d:
                            why = f"{d} の一覧を取る: {f}"
            elif test not in USES_TABLE:
                with open(os.path.join(folder, test), encoding="utf-8") as fh:
                    text = fh.read()
                top = f.split("/")[0]
                if name in text or stem in text or ("/" in f and re.search(rf"[\"']{re.escape(top)}[\"'/]", text)):
                    why = f"表に無いテスト: {f}"
            if why:
                tests.setdefault(test, why)
                hit.add(f)
    for test in ALWAYS:
        if files and test in names:
            tests.setdefault(test, "いつも")
    return tests, [f for f in files if f not in hit]


def doc_checks(files, known=None):
    """(名前, 理由, 流す手) の並び。テストでない検査で、CI と同じ物を呼ぶ。"""
    jobs = []
    images = [f for f in files if f.startswith("docs/records/") and f.lower().endswith(record_image.SUFFIXES)
              and os.path.isfile(os.path.join(ROOT, f)) and (known is None or f not in known)]  # CI は足した画像だけを見る
    if images:
        jobs.append(("記録の画像の大きさ", f"{len(images)} 枚", lambda: image_sizes(images)))
    gone = [f for f in files if not os.path.exists(os.path.join(ROOT, f))]
    docs = ([f for f in files if f.endswith(".md") or f in ("tools/docs-policy.json", "ci.env")] or gone or images)
    if docs:
        jobs.append(("docs-lint", docs[0], docs_lint))
    car = [f for f in files if f in ("config/simuconf.tab", "demo/demo.sve")]
    if car:
        jobs.append(("demo_citycar", car[0], demo_citycar))
    pak = [f for f in files if f in PAK_FILES or (f.startswith(("objects/", "infra/")) and f.endswith((".yaml", ".dat")))]
    if pak:
        scripts = "・".join(c[0] for chain in PAK_CHECKS for c in chain)
        jobs.append((PAK_JOB, f"build.py → {scripts}: {pak[0]}", pak_checks))
    return jobs


def run_tool(script, *args):
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, script), *args], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode == 0, r.stdout.decode("utf-8", errors="replace")


def run_chain(chain):
    """順に流し、落ちた所で止める。落ちた物のログだけを返す（package.py などは中身の一覧が長い）。"""
    for script, *args in chain:
        ok, out = run_tool(script, *args)
        if not ok:
            return False, f"--- {script}\n{out}"
    return True, ""


def pak_checks():
    """CI の build ジョブと同じく、pak を 1 回組んでから、組んだ pak を見る検査を全部流す（1 つ落ちても、ほかの組は流す）。"""
    ok, out = run_chain((("build.py",),))
    if not ok:
        return False, out
    try:
        with ThreadPoolExecutor(len(PAK_CHECKS)) as pool:
            results = list(pool.map(run_chain, PAK_CHECKS))
    finally:
        for path in PAK_ZIPS:  # 残すと、引数なしの check_zip.py が dist/ の zip を 1 つに決められない
            with contextlib.suppress(FileNotFoundError):
                os.remove(os.path.join(ROOT, path))
    return all(ok for ok, _ in results), "".join(out for _, out in results)


def image_sizes(images):
    """CI は HEAD の足した画像を見る。ここは手元のファイル（コミット前も）を同じ上限で見る。"""
    big = [(f, os.path.getsize(os.path.join(ROOT, f))) for f in images]
    big = [(f, s) for f, s in big if s > record_image.MAX_BYTES]
    out = "".join(f"大きすぎる記録の画像: {f} {s / 1024 / 1024:.1f}MiB（tools/record_image.py で縮める）\n" for f, s in big)
    return not big, out


def docs_lint():
    with open(os.path.join(ROOT, "ci.env"), encoding="utf-8") as f:
        ref = re.search(r"(?m)^DOCS_LINT_REF=(\S+)", f.read())[1]
    npx = shutil.which("npx")
    if not npx:
        return False, "npx が無い（Node.js を入れる）"
    r = subprocess.run([npx, "--yes", "-p", f"github:128na/docs-lint#{ref}", "docs-lint"], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode == 0, r.stdout.decode("utf-8", errors="replace")


def demo_citycar():
    return run_tool("demo_citycar.py")


def run_test(name):
    _, ok, _, _, _, out, docs, writes = run_tests.run_module(name)
    if docs and not run_tests.reads_docs(name):  # run_tests.py と同じく、CI で落ちる
        return False, out + f"文書を開いたのに run_tests.py --docs で流す物に入らない（{', '.join(docs)}）\n"
    if writes:
        return False, out + f"{run_tests.WROTE}（{', '.join(writes)}）\n"
    return ok, out


def record(jobs):
    """全部のテストを流して、開いたファイルを表にする。落ちたテストがあれば、書かずに 1。"""
    tracked = [p for p in git("ls-files", "-z").split("\0") if p]
    known = set(tracked)
    run_tests.TRACE_DIR = TRACE  # run_module が PYTHONPATH の先頭に置くフォルダ
    names = sorted(test_names(), key=lambda n: -run_tests.WEIGHTS.get(n, 1))
    table, failed = {}, []
    with ThreadPoolExecutor(jobs) as pool:
        for name, ok, _, _, seconds, out, seen, _ in pool.map(run_tests.run_module, names):
            print(f"  {name} {'ok' if ok else '失敗'} {seconds:.1f} 秒", flush=True)
            if not ok and name not in USES_TABLE:  # 表を見る検査は、作り直す前の表で落ちてよい
                failed.append(name)
                print(out)
            listed = {s[2:] for s in seen if s.startswith("D:")}
            table[name] = {"seconds": round(seconds), "reads": compress(set(seen) & known, tracked),
                           "lists": compress_dirs(listed, tracked)}
    if failed:
        print(f"失敗したテストがあるので、表は書かない: {' '.join(failed)}")
        return 1
    with open(READS, "w", encoding="utf-8", newline="\n") as f:
        rows = [f"{json.dumps(k)}: {json.dumps(table[k], ensure_ascii=False)}" for k in sorted(table)]
        f.write("{\n" + ",\n".join(rows) + "\n}\n")
    print(f"{READS} を書いた（{len(table)} 本）")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="変えたファイルから、流すテストと検査を選んで流す")
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--files", nargs="+", help="差分の代わりに見るファイル（リポジトリの直下からのパス）")
    ap.add_argument("--list", action="store_true", help="選んだ物を出すだけ")
    ap.add_argument("--record", action="store_true", help="表を作り直す")
    ap.add_argument("--jobs", type=int, default=max(1, min(8, (os.cpu_count() or 2) // 2)))
    args = ap.parse_args(argv)
    if args.jobs < 1:
        ap.error("--jobs は 1 以上")
    sys.stdout.reconfigure(encoding="utf-8")
    if args.record:
        return record(args.jobs)
    if args.files:
        files = [posixpath.normpath(f.replace("\\", "/")) for f in args.files]
    else:
        files = changed_files(args.base)
    if not files:
        print(f"{args.base} からの差分が無い")
        return 0
    reads = load_reads()
    # --files は基点を見ない（CI の浅い clone には origin/main が無い）。消したファイルだけを「足したか消した物」にする
    known = {p for p in git("ls-files", "-z").split("\0") if p and os.path.exists(os.path.join(ROOT, p))} if args.files else base_files(args.base)
    tests, unknown = select(files, reads, known=known)
    jobs = [(n, why, lambda n=n: run_test(n)) for n, why in tests.items()] + doc_checks(files, None if args.files else known)
    seconds = {n: PAK_SECONDS if n == PAK_JOB else reads.get(n, {}).get("seconds", 0) for n, _, _ in jobs}
    jobs.sort(key=lambda j: -seconds[j[0]])  # 長い物を先に始める
    print(f"変えたファイル {len(files)} 本 -> 流す物 {len(jobs)} 本（テストは全部で {len(test_names())} 本）")
    for name, why, _ in sorted(jobs):
        print(f"  {name}  （{why}）")
    if unknown:
        print(f"どのテストも読まないファイル {len(unknown)} 本（手で確かめる）:")
        print("".join(f"  ? {f}\n" for f in unknown), end="")
    slow = [f"{n} {seconds[n]} 秒" for n, _, _ in jobs if seconds[n] >= 30]
    if slow:
        print("長い物（記録のときの秒）: " + "、".join(slow))
    if args.list:
        return 0
    sys.stdout.flush()
    start = time.monotonic()
    failed = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for (name, _, _), (ok, out) in zip(jobs, pool.map(lambda j: j[2](), jobs)):
            if not ok:
                failed.append(name)
                print(f"FAILED {name}\n{out}", flush=True)
    print(f"{len(jobs)} 本を {time.monotonic() - start:.1f} 秒で流した。全部のテスト・redraw・本体に読ませる確かめは CI が流す")
    print(f"FAILED: {' '.join(failed)}" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
