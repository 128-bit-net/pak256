"""tools の検査（test_*.py）を、ファイルごとの別のプロセスで並べて流す。MIT License。

    python -X utf8 tools/run_tests.py
    python -X utf8 tools/run_tests.py --jobs 1
    python -X utf8 tools/run_tests.py --shard 1/3   # 3 組に分けた 1 組目（CI の test はジョブを分けて流す）
    python -X utf8 tools/run_tests.py --docs        # 文書を読む検査だけ（文書だけの変更の CI が流す）

- 流すのは tools/test_*.py の全部（unittest discover -s tools と同じ検査）。1 ファイルを 1 プロセスで流すので、
  モジュールの共有の状態（sys.modules など）はファイルをまたがない。
- --shard i/n は、ファイルを n 組に分けた i 組目だけを流す。組は見つかった全部のファイルから作るので、新しいファイルもどれか 1 組に必ず入る。
- --docs は、文書（.md）を読みそうなファイルだけを流す。手書きの一覧は持たず、コードから拾う（reads_docs: 検査とその検査が import する
  tools の部品に、"docs"・"site"・"….md" などの文字列があるか。説明文は数えない）。読まない物が混じるのはかまわない。
- 拾い漏れは、流すときに止める: 開いた .md を tools/ci/doc_trace/sitecustomize.py で記録し、拾っていないファイルが開いていたら失敗にする
  （--docs を付けない CI は全部を流すので、文書を読む検査を足した PR で落ちる）。
- 検査は並べて流すので、git が追跡しているファイルに書いた検査も失敗にする（同じ記録。書いている間は空なので、同時に読んだ別の検査が
  落ちる。中身が同じに戻ると git の差分には出ない。#1672）。書く先は一時フォルダにする。
- 並べる数は --jobs（既定は CPU の数）。出力はファイルごとに、終わってから出す。
- 最後の行に、流した検査の数と飛ばした数の合計を出す。検査が 0 件のファイル・失敗・時間切れ・文書の拾い漏れ・追跡しているファイルへの書き込みがあれば終了コード 1。
- CI では、秒の表（WEIGHTS）に無いのに UNLISTED 秒以上掛かったファイルがあると、注意を 1 行出す（失敗にはしない）。
"""
import argparse
import ast
import functools
import glob
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TIMEOUT = 600  # 1 ファイルの上限の秒
TRACE_DIR = os.path.join(HERE, "ci", "doc_trace")  # 開いた .md と書いたファイルを記録する sitecustomize の置き場
# 時間の掛かるファイルのおよその秒（CI の 4 並列のログの値）。先に流す順と、--shard の組の分け方に使う
# （載せ忘れても検査は流れ、組にも入る。12 秒以上の物を載せる。2027-01-02、#1810 で、全部の検査を流した CI 53 回の中央値に測り直した。
# #1810 で分けた test_stations*.py・test_ami_way*.py の 4 本は、分けた後の 1 回の値を、同じジョブのほかのファイルの秒でならした値）
WEIGHTS = {"test_ami_way.py": 150, "test_vehicle_road.py": 148, "test_redraw_select.py": 141,
           "test_stations.py": 127, "test_stations_lights_ports.py": 119, "test_air_large.py": 102,
           "test_ami_way_mound_trim.py": 101, "test_greys.py": 93, "test_special_colors.py": 83,
           "test_dat_cells.py": 69, "test_signals.py": 69, "test_vehicle_art.py": 64, "test_air.py": 59,
           "test_tool_art.py": 59, "test_way_surface.py": 57, "test_checkmap.py": 55, "test_industry.py": 53,
           "test_scenery.py": 45, "test_gui.py": 43, "test_station_cursors.py": 40, "test_headquarters.py": 38,
           "test_bridge_wall.py": 36, "test_way_icons.py": 36, "test_trestle.py": 33, "test_vehicle_rail.py": 33,
           "test_vehicle_ship.py": 33, "test_deck_art.py": 32, "test_blender_art.py": 31, "test_pavement.py": 29,
           "test_playercolor.py": 29, "test_crossing_art.py": 21, "test_rail_art.py": 21, "test_cells.py": 18,
           "test_road_deck.py": 17, "test_trees.py": 16, "test_ground.py": 15, "test_left_traffic.py": 15,
           "test_redraw_check.py": 15, "test_vehicle_shot.py": 15, "test_cost_sim.py": 14, "test_frames.py": 14,
           "test_large_buildings.py": 13, "test_game.py": 12}
UNLISTED = 30  # WEIGHTS に無いのにこの秒以上掛かったファイルは、CI のログに注意を出す（1 秒と数えるので、3 組の長さが偏る。#1762）
WROTE = "追跡しているファイルに書いた。並べて流す別の検査が書きかけを読むので、一時フォルダに書く"
RAN_RE = re.compile(r"^Ran (\d+) tests? in ", re.M)
SKIP_RE = re.compile(r"^(?:OK|FAILED) \(.*?skipped=(\d+)", re.M)


def modules(folder=HERE):
    """流すファイル名。時間の掛かる物が先。"""
    names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(folder, "test_*.py")))
    return sorted(names, key=lambda n: -WEIGHTS.get(n, 1))


def _parse(path):
    """(文書を指しそうな文字列があるか, import する名前)。説明文（docstring）の文字列は数えない。"""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    nodes = list(ast.walk(tree))
    docstrings = {id(n.body[0].value) for n in nodes
                  if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                  and n.body and isinstance(n.body[0], ast.Expr)}
    hit = any(isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings
              and (n.value in ("docs", "site") or n.value.startswith(("docs/", "site/")) or n.value.lower().endswith(".md"))
              for n in nodes)
    imports = {a.name for n in nodes if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in nodes if isinstance(n, ast.ImportFrom) and n.module}
    return hit, imports


def reads_docs(name, folder=HERE):
    """検査のファイル name が文書を読みそうか。自分と、直に import する folder の部品を見る。読めないときは真（流す側）。"""
    try:
        hit, imports = _parse(os.path.join(folder, name))
        helpers = (os.path.join(folder, f"{m}.py") for m in imports)
        return hit or any(_parse(p)[0] for p in helpers if os.path.isfile(p))
    except (OSError, SyntaxError, ValueError):
        return True


def shard(names, index, count):
    """names を count 組に分けた index 組目（1 から）。重い物から順に、それまでの秒が一番少ない組へ入れる。"""
    groups, loads = [[] for _ in range(count)], [0] * count
    for name in names:
        i = loads.index(min(loads))
        groups[i].append(name)
        loads[i] += WEIGHTS.get(name, 1)
    return groups[index - 1]


def parse_shard(text):
    m = re.fullmatch(r"(\d+)/(\d+)", text)
    if not m or not 1 <= int(m[1]) <= int(m[2]):
        raise argparse.ArgumentTypeError(f"--shard は i/n（1 <= i <= n）: {text}")
    return int(m[1]), int(m[2])


def _lines(path):
    """path の行（重なりを除いて並べた物）。無ければ空。"""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return sorted(set(f.read().splitlines()))


@functools.cache
def tracked():
    """git が追跡しているファイル（根からのパス）。"""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, stdout=subprocess.PIPE, check=True).stdout
    return frozenset(out.decode("utf-8").split("\0"))


def python_path(inherited):
    """子の PYTHONPATH。記録の置き場は TRACE_DIR の 1 つだけにする。

    pick_tests.py --record の中の検査が run_module を呼ぶと read_trace を引き継ぎ、開いた全部のファイルが「開いた .md」に混じる（#1718）。
    """
    traces = {os.path.normcase(os.path.join(HERE, "ci", n)) for n in ("doc_trace", "read_trace")}
    rest = [p for p in inherited.split(os.pathsep) if p and os.path.normcase(os.path.abspath(p)) not in traces]
    return os.pathsep.join([TRACE_DIR, *rest])


def run_module(name, folder=HERE, timeout=TIMEOUT):
    """1 ファイルを流して (名前, 成功したか, 検査の数, 飛ばした数, 秒, 出力, 開いた .md, 書いた追跡中のファイル) を返す。"""
    cmd = [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", folder, "-p", name]
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        log, written = os.path.join(tmp, "docs.txt"), os.path.join(tmp, "writes.txt")
        path = python_path(os.environ.get("PYTHONPATH", ""))
        env = dict(os.environ, PYTHONPATH=path, PAK256_DOC_TRACE=log, PAK256_WRITE_TRACE=written)
        try:
            r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
            code, out = r.returncode, r.stdout.decode(errors="replace")
        except subprocess.TimeoutExpired as e:
            code, out = None, (e.stdout or b"").decode(errors="replace") + f"\n{timeout} 秒で終わらない"
        docs, writes = _lines(log), [p for p in _lines(written) if p in tracked()]
    ran = RAN_RE.search(out)
    skipped = SKIP_RE.search(out)
    count = int(ran.group(1)) if ran else 0
    return name, code == 0 and count > 0, count, int(skipped.group(1)) if skipped else 0, time.monotonic() - start, out, docs, writes


def main(argv=None, folder=HERE):
    ap = argparse.ArgumentParser(description="tools の検査をファイルごとに並べて流す")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="並べる数（既定は CPU の数）")
    ap.add_argument("--shard", type=parse_shard, default=(1, 1), help="i/n: n 組に分けた i 組目だけを流す")
    ap.add_argument("--docs", action="store_true", help="文書を読む検査だけを流す")
    args = ap.parse_args(argv)
    if args.jobs < 1:
        ap.error("--jobs は 1 以上")
    start = time.monotonic()
    names = modules(folder)
    if args.docs:
        names = [n for n in names if reads_docs(n, folder)]
    names = shard(names, *args.shard)
    total, skipped, failed, unlisted = 0, 0, [], []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for future in as_completed([pool.submit(run_module, n, folder) for n in names]):
            name, ok, count, skip, seconds, out, docs, writes = future.result()
            total += count
            skipped += skip
            print(f"[run_tests] {name}: {'ok' if ok else '失敗'} {count} 件（飛ばした {skip}） {seconds:.1f} 秒", flush=True)
            if seconds >= UNLISTED and name not in WEIGHTS:
                unlisted.append(f"{name} {seconds:.0f} 秒")
            if not ok:
                failed.append(name)
                print(out, flush=True)
            if docs and not reads_docs(name, folder):
                print(f"[run_tests] {name}: 文書を開いたのに --docs で流す物に入らない（{', '.join(docs)}）。"
                      "パスは \"docs\" や \"….md\" の文字列で書くか、reads_docs を直す", flush=True)
                failed.append(name)
            if writes:
                print(f"[run_tests] {name}: {WROTE}（{', '.join(writes)}）", flush=True)
                failed.append(name)
    if unlisted and os.environ.get("GITHUB_ACTIONS"):   # 表は CI の秒。手元の秒は混み具合で変わるので出さない
        print(f"::warning::[run_tests] WEIGHTS に無い重い検査: {', '.join(sorted(unlisted))}。tools/run_tests.py の WEIGHTS に載せる")
    part = "" if args.shard == (1, 1) else f"組 {args.shard[0]}/{args.shard[1]}: "
    print(f"[run_tests] {part}{len(names)} ファイル、{total} 件（飛ばした {skipped}）、{args.jobs} 並列、{time.monotonic() - start:.1f} 秒")
    if failed or not names:
        print(f"[run_tests] 失敗: {', '.join(sorted(set(failed))) or '検査のファイルが無い'}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
