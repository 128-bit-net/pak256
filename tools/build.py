"""objects/ の物を dat にして、makeobj で pak に組む（docs/layout.md の「組み方」）。

物のフォルダ（objects/ の下で、.yaml か .dat を直に持つフォルダ）ごとに:
1. build/dat/<物のフォルダ>/ に、PNG を写し、.yaml を dat にし（tools/datgen.py）、手で書いた .dat を写す。
2. `makeobj pak256 build/pak/<種類>.<物>.pak build/dat/<物のフォルダ>/<名前>.dat ...` で組む
   （.dat を名前の順に並べて渡す。フォルダを渡すと Linux では読み出し順になり、pak の中の物の並びが組むたびに変わる）。
   256 より大きいセルに描いた物は、表に cell_size を書く（makeobj が物ごとに読む）。
3. makeobj が警告（Warning）か誤り（ERROR）を出したら、止める。

1 は全部の物を終えてから 2 に進む。1 も 2 も、物ごとに --jobs の数（既定は CPU の数、多くて 8）まで並べて流す。
pak は物ごとに別のファイルで、並べる数を変えても中身は変わらない。ログの物の順は、終わった順になる。

自前のインフラ（infra/<種類>/<物>/。docs/layout.md の「自前のインフラ」）も同じ build/pak/ に組む。

同じ作業ツリーで同時に組むと、片方が消した物をもう片方が使って落ちるので、build/build.lock に OS のファイルの鍵をかけて
1 つずつ組む（別の作業ツリーは待たない。鍵はプロセスが途中で切れても残らない）。

使い方（リポジトリのどこからでも）:
    python -X utf8 tools/build.py
    python -X utf8 tools/build.py --jobs 1   # 1 つずつ組む
"""
import argparse
import contextlib
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait

if os.name == "nt":
    import msvcrt
else:
    import fcntl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datgen  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJECTS = os.path.join(ROOT, "objects")
BUILD = os.path.join(ROOT, "build")
DAT_OUT = os.path.join(BUILD, "dat")
PAK_OUT = os.path.join(BUILD, "pak")
INFRA = os.path.join(ROOT, "infra")  # 自前のインフラ（道・橋・高架・トンネル・車庫・架線・踏切）
INFRA_DAT_OUT = os.path.join(BUILD, "dat_infra")  # objects/ の物と同じ名前のフォルダが混ざらないように分ける
CELL = 256  # 自前の物の既定のセル（1 タイル）。docs/layout.md の「セルの大きさ」
MAKEOBJ = os.environ.get("MAKEOBJ", "makeobj")
JOBS = min(8, os.cpu_count() or 1)  # 並べる数の既定。手元ではほかの描画と CPU を分け合うので、8 で止める
LOCK_TIMEOUT = 900  # 鍵を待つ上限の秒。1 回の組み立ては約 3 分、ほかの作業と重なると約 5 分（2026-12-30 の手元の実測）
LOCK_AT = 1 << 30  # 鍵をかける位置。先頭には持ち主を書く（Windows は、鍵をかけた範囲を他のプロセスが読めない）


def _lock(f, on):
    """f の鍵をかける（on が偽なら外す）。ほかが持っていれば OSError。"""
    if os.name == "nt":
        f.seek(LOCK_AT)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK if on else msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB if on else fcntl.LOCK_UN)


@contextlib.contextmanager
def build_lock(path, timeout, poll=1.0):
    """path の鍵を持つ間だけ中を流す。取れなければ、持ち主を 1 行出して待ち、timeout 秒を過ぎたら 0 以外で終わる。

    待つ知らせは標準エラーに出す（checkmap.py は build.py の標準出力を捨てる）。
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with os.fdopen(os.open(path, os.O_RDWR | os.O_CREAT), "r+b", buffering=0) as f:
        deadline = time.monotonic() + timeout
        waiting = False
        while True:
            try:
                _lock(f, True)
                break
            except OSError:
                f.seek(0)
                owner = f.read(200).decode("utf-8", "replace").strip() or "持ち主は不明"
                if time.monotonic() >= deadline:
                    sys.exit(f"[build] 同じ作業ツリーのほかの組み立てが {timeout} 秒たっても終わらない（{owner}）。"
                             "そのプロセスが止まっていないかを確かめる")
                if not waiting:
                    print(f"[build] 同じ作業ツリーでほかが組んでいるので待つ（{owner}）", file=sys.stderr, flush=True)
                    waiting = True
                time.sleep(poll)
        try:
            f.seek(0)
            f.truncate()
            f.write(f"PID {os.getpid()}、{time.strftime('%Y-%m-%d %H:%M:%S')} に開始".encode("utf-8"))
            yield
        finally:
            _lock(f, False)


def object_dirs(base=None):
    """base（既定は objects/）の下の、物のフォルダ（.yaml か .dat を直に持つ）を並べる。"""
    found = []
    for dirpath, dirnames, filenames in os.walk(base or OBJECTS):
        dirnames.sort()
        if any(f.lower().endswith((".yaml", ".dat")) for f in filenames):
            found.append(dirpath)
    return found


def stage(src, base=None, dat_out=None):
    """物のフォルダを build/dat/ に写し、写した先を返す。base と dat_out は自前のインフラのとき。"""
    rel = os.path.relpath(src, base or OBJECTS)
    dst = os.path.join(dat_out or DAT_OUT, rel)
    os.makedirs(dst, exist_ok=True)
    # PNG は下のフォルダ（img/ など）にあっても、同じ形で写す（dat から `img/a.0.0` と引けるように）
    for dirpath, _, filenames in os.walk(src):
        for name in filenames:
            if name.lower().endswith(".png"):
                sub = os.path.relpath(dirpath, src)
                os.makedirs(os.path.join(dst, sub), exist_ok=True)
                shutil.copyfile(os.path.join(dirpath, name), os.path.join(dst, sub, name))
    # dat と表は物のフォルダの直下だけ
    for name in sorted(os.listdir(src)):
        path = os.path.join(src, name)
        low = name.lower()
        if low.endswith(".dat"):
            shutil.copyfile(path, os.path.join(dst, name))
        elif low.endswith(".yaml"):
            text = datgen.yaml_to_dat(path)
            out = os.path.join(dst, name[: -len(".yaml")] + ".dat")
            if os.path.exists(out):
                raise datgen.DatError(f"{rel}: {name} と同じ名前の .dat がある")
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    return rel, dst


def bad_lines(out):
    """makeobj のログの、警告（Warning）と誤り（ERROR）の行。終了コードは 0 のことがあるので、ログで見る。"""
    return [ln for ln in out.splitlines() if ln.startswith(("Warning", "ERROR"))]


def shown_lines(out):
    """makeobj のログから、毎回同じ版と著作権の表示と空行を除いた行。表示だけに使い、警告は全部のログで見る。

    版は、CI では makeobj を用意する段に 1 回出る（tools/ci/setup_makeobj.sh）。
    """
    return [ln for ln in out.splitlines() if ln.strip() and not ln.startswith(("Makeobj version ", "(c) 2002-"))]


def dat_files(dat_dir):
    """物のフォルダ直下の .dat を、名前の順に並べる。

    makeobj にフォルダを渡すと、Linux ではフォルダの読み出し順（readdir）で .dat を読み、並べ替えない。
    順は組むたびに変わり、pak の中の物の並びが変わる。ファイルを名前の順に渡して固定する。
    """
    return sorted(n for n in os.listdir(dat_dir) if n.lower().endswith(".dat") and os.path.isfile(os.path.join(dat_dir, n)))


def pak_name(rel):
    """物のフォルダ（objects/ か infra/ からの相対）の pak のファイル名。"""
    return rel.replace(os.sep, ".").replace("/", ".") + ".pak"


def makeobj(rel, dat_dir, pak_dir=None):
    """pak_dir は pak の置き場（既定は build/pak/。左側通行の差し替えは別の場所。tools/left_traffic.py）。"""
    pak = os.path.join(pak_dir or PAK_OUT, pak_name(rel))
    # 相対のパスで渡す（makeobj の出力に手元の絶対パスを出さないため）
    rel_dir = os.path.relpath(dat_dir, ROOT).replace(os.sep, "/")
    dats = dat_files(dat_dir)
    if not dats:
        sys.exit(f"[build] .dat が無い（makeobj がフォルダを探し回る）: {rel}")
    args = [MAKEOBJ, f"pak{CELL}", os.path.relpath(pak, ROOT)] + [f"{rel_dir}/{n}" for n in dats]
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, errors="replace")
    # 警告は標準エラーに出る。標準出力が改行で終わらないと行頭から外れて見落とすので、改行を挟んでつなぐ
    out = "\n".join(s.strip("\n") for s in (r.stdout, r.stderr) if s).rstrip()
    bad = bad_lines(out)
    # 並べて流しても物ごとのログが混ざらないように、1 回で書く
    lines = [f"[build] {rel} → {os.path.relpath(pak, ROOT)}"] + ["    " + ln for ln in shown_lines(out)]
    print("\n".join(lines) + "\n", end="")
    if r.returncode != 0 or bad:
        sys.exit(f"[build] makeobj が警告か誤りを出した: {rel}")


def run_all(func, items, jobs):
    """func(*item) を jobs 個まで並べて流し、結果を items の順に返す。

    1 つでも失敗したら、まだ始めていない物は流さず、流している物が終わるのを待って、その失敗を投げる。
    """
    pool = ThreadPoolExecutor(max_workers=jobs)
    try:
        futures = [pool.submit(func, *item) for item in items]
        wait(futures, return_when=FIRST_EXCEPTION)
    finally:
        pool.shutdown(cancel_futures=True)
    for f in futures:
        if not f.cancelled() and f.exception():
            raise f.exception()
    return [f.result() for f in futures]


def png_bytes(folder):
    """folder の下の PNG の大きさの合計。makeobj の時間の目安に使う。"""
    return sum(os.path.getsize(os.path.join(d, n)) for d, _, names in os.walk(folder)
               for n in names if n.lower().endswith(".png"))


def build_all(jobs=JOBS):
    """objects/ の物と自前のインフラを build/pak/ に組む。"""
    own = [(d,) for d in object_dirs()]
    infra = [(d, INFRA, INFRA_DAT_OUT) for d in object_dirs(INFRA)]
    staged = run_all(stage, own + infra, jobs)
    names = [pak_name(rel) for rel, _ in staged]
    same = sorted({n for n in names if names.count(n) > 1})
    if same:  # 並べて流すと、どちらの中身が残るかが組むたびに変わる
        sys.exit(f"[build] 同じ名前の pak になる物が 2 つある: {', '.join(same)}")
    # 時間の掛かる物を先に流す（最後に大きい物が 1 つ残ると、並べた分が縮まない）
    run_all(makeobj, sorted(staged, key=lambda item: -png_bytes(item[1])), jobs)
    print(f"[build] 自前の物 {len(own)} 個と自前のインフラ {len(infra)} 個のフォルダを組んだ（{jobs} 並列）")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", type=int, default=JOBS, help=f"並べて組む数（既定 {JOBS}。1 は 1 つずつ）")
    args = ap.parse_args()
    if args.jobs < 1:
        ap.error("--jobs は 1 以上")

    # 鍵は消すフォルダ（build/dat・build/pak・build/dat_infra）の外に置き、消す前から組み終わりまで持つ
    with build_lock(os.path.join(os.path.dirname(PAK_OUT), "build.lock"), LOCK_TIMEOUT):
        for d in (DAT_OUT, PAK_OUT, INFRA_DAT_OUT):
            shutil.rmtree(d, ignore_errors=True)
        os.makedirs(PAK_OUT)
        try:
            build_all(args.jobs)
        except datgen.DatError as e:
            sys.exit(f"[build] {e}")


if __name__ == "__main__":
    main()
