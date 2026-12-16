"""tools の検査（test_*.py）を、ファイルごとの別のプロセスで並べて流す。MIT License。

    python -X utf8 tools/run_tests.py
    python -X utf8 tools/run_tests.py --jobs 1

- 流すのは tools/test_*.py の全部（unittest discover -s tools と同じ検査）。1 ファイルを 1 プロセスで流すので、
  モジュールの共有の状態（sys.modules など）はファイルをまたがない。
- 並べる数は --jobs（既定は CPU の数）。出力はファイルごとに、終わってから出す。
- 最後の行に、流した検査の数と飛ばした数の合計を出す。検査が 0 件のファイル・失敗・時間切れがあれば終了コード 1。
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TIMEOUT = 600  # 1 ファイルの上限の秒
# 時間の掛かるファイルを先に流す（並べたときの全体の時間を縮めるためだけで、載せ忘れても検査は流れる）
SLOW_FIRST = ("test_air_large.py", "test_ami_way.py", "test_game.py", "test_stations.py", "test_trees.py")
RAN_RE = re.compile(r"^Ran (\d+) tests? in ", re.M)
SKIP_RE = re.compile(r"^(?:OK|FAILED) \(.*?skipped=(\d+)", re.M)


def modules(folder=HERE):
    """流すファイル名。時間の掛かる物が先。"""
    names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(folder, "test_*.py")))
    return sorted(names, key=lambda n: SLOW_FIRST.index(n) if n in SLOW_FIRST else len(SLOW_FIRST))


def run_module(name, folder=HERE, timeout=TIMEOUT):
    """1 ファイルを流して (名前, 成功したか, 検査の数, 飛ばした数, 秒, 出力) を返す。"""
    cmd = [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", folder, "-p", name]
    start = time.monotonic()
    try:
        r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        code, out = r.returncode, r.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as e:
        code, out = None, (e.stdout or b"").decode(errors="replace") + f"\n{timeout} 秒で終わらない"
    ran = RAN_RE.search(out)
    skipped = SKIP_RE.search(out)
    count = int(ran.group(1)) if ran else 0
    return name, code == 0 and count > 0, count, int(skipped.group(1)) if skipped else 0, time.monotonic() - start, out


def main(argv=None, folder=HERE):
    ap = argparse.ArgumentParser(description="tools の検査をファイルごとに並べて流す")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="並べる数（既定は CPU の数）")
    args = ap.parse_args(argv)
    if args.jobs < 1:
        ap.error("--jobs は 1 以上")
    start = time.monotonic()
    names = modules(folder)
    total, skipped, failed = 0, 0, []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for future in as_completed([pool.submit(run_module, n, folder) for n in names]):
            name, ok, count, skip, seconds, out = future.result()
            total += count
            skipped += skip
            print(f"[run_tests] {name}: {'ok' if ok else '失敗'} {count} 件（飛ばした {skip}） {seconds:.1f} 秒", flush=True)
            if not ok:
                failed.append(name)
                print(out, flush=True)
    print(f"[run_tests] {len(names)} ファイル、{total} 件（飛ばした {skipped}）、{args.jobs} 並列、{time.monotonic() - start:.1f} 秒")
    if failed or not names:
        print(f"[run_tests] 失敗: {', '.join(sorted(failed)) or '検査のファイルが無い'}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
