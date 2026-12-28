"""変えたファイルから、push の前に流すテストと検査を選んで並べて流す（#1501）。MIT License。

    python -X utf8 tools/pick_tests.py                  # origin/main との分岐点からの差分（未コミット・未追跡も）
    python -X utf8 tools/pick_tests.py --list           # 選んだ物と理由だけを出す（流さない）
    python -X utf8 tools/pick_tests.py --files a b ...  # 差分の代わりに、ファイルを名指しする
    python -X utf8 tools/pick_tests.py --record         # 全部のテストを流して、表（pick_tests_reads.json）を作り直す（約 6 分）
    オプション: --base <比べる先>（既定 origin/main）、--jobs <並べる本数>

手元の早い気付きのための道具で、CI の代わりにしない。CI は全部を流す。pak 作り・makeobj を使う検査・redraw はここでは流さない。
1 つでも落ちたら終了コード 1。

選び方:
  1. 変えたテスト自身と、名前（foo.py → test_foo.py・test_foo_*.py）。
  2. 表（pick_tests_reads.json）: テストが開いたファイルを --record で実際に記録した物。フォルダの中を広く読むテストは、
     「そのフォルダの下の、その拡張子の全部」（足したファイルも当たる）、ほかは開いたファイルそのもの。import も開くので、ここに入る。
  3. 表に無いテスト（記録の後に足した物）は、中身に変えたファイルの名前か、直下のフォルダの名前が書いてあれば選ぶ。
  4. いつも流す物（ALWAYS）。
  5. 文書の検査: 足した・直した記録の画像の大きさ（record_image.too_large と同じ判定）と、docs-lint。
"""
import argparse
import fnmatch
import json
import os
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
USES_TABLE = ("test_pick_tests.py",)  # 表そのものの検査。見本のファイル名が中身にあるだけなので、中身の一致では選ばない
SWEEP = 0.6  # フォルダの下の同じ拡張子のこの割合以上を開くテストは、フォルダの全部を読むと数える


def git(*args, root=ROOT):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, check=True).stdout.decode("utf-8")


def changed_files(base):
    merge_base = git("merge-base", base, "HEAD").strip()
    names = git("diff", "--name-only", "--no-renames", "-z", merge_base).split("\0")
    names += git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return sorted({n for n in names if n})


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


def select(files, reads=None, folder=HERE):
    """(選んだテスト {名前: 理由}, どれにも当たらないファイル)。"""
    reads = load_reads() if reads is None else reads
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


def doc_checks(files):
    """(名前, 理由, 流す手) の並び。CI の docs-lint.yml と同じ物を呼ぶ。"""
    jobs = []
    images = [f for f in files if f.startswith("docs/records/") and f.lower().endswith(record_image.SUFFIXES)
              and os.path.isfile(os.path.join(ROOT, f))]
    if images:
        jobs.append(("記録の画像の大きさ", f"{len(images)} 枚", lambda: image_sizes(images)))
    gone = [f for f in files if not os.path.exists(os.path.join(ROOT, f))]
    docs = [f for f in files if f.endswith(".md")] or gone or images
    if docs:
        jobs.append(("docs-lint", docs[0], docs_lint))
    return jobs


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


def run_test(name):
    result = run_tests.run_module(name)
    return result[1], result[5]


def record(jobs):
    """全部のテストを流して、開いたファイルを表にする。落ちたテストがあれば、書かずに 1。"""
    tracked = [p for p in git("ls-files", "-z").split("\0") if p]
    known = set(tracked)
    run_tests.TRACE_DIR = TRACE  # run_module が PYTHONPATH の先頭に置くフォルダ
    names = sorted(test_names(), key=lambda n: -run_tests.WEIGHTS.get(n, 1))
    table, failed = {}, []
    with ThreadPoolExecutor(jobs) as pool:
        for name, ok, _, _, seconds, out, seen in pool.map(run_tests.run_module, names):
            print(f"  {name} {'ok' if ok else '失敗'} {seconds:.1f} 秒", flush=True)
            if not ok and name not in USES_TABLE:  # 表を見る検査は、作り直す前の表で落ちてよい
                failed.append(name)
                print(out)
            table[name] = {"seconds": round(seconds), "reads": compress(set(seen) & known, tracked)}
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
    files = [f.replace("\\", "/") for f in args.files] if args.files else changed_files(args.base)
    if not files:
        print(f"{args.base} からの差分が無い")
        return 0
    reads = load_reads()
    tests, unknown = select(files, reads)
    jobs = [(n, why, lambda n=n: run_test(n)) for n, why in tests.items()] + doc_checks(files)
    seconds = {n: reads.get(n, {}).get("seconds", 0) for n, _, _ in jobs}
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
    print(f"{len(jobs)} 本を {time.monotonic() - start:.1f} 秒で流した。全部のテスト・pak 作り・redraw は CI が流す")
    print(f"FAILED: {' '.join(failed)}" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
