"""objects/ の物を dat にして、makeobj で pak に組む（docs/layout.md の「組み方」）。

物のフォルダ（objects/ の下で、.yaml か .dat を直に持つフォルダ）ごとに:
1. build/dat/<物のフォルダ>/ に、PNG を写し、.yaml を dat にし（tools/datgen.py）、手で書いた .dat を写す。
2. `makeobj pak256 build/pak/<種類>.<物>.pak build/dat/<物のフォルダ>/<名前>.dat ...` で組む
   （.dat を名前の順に並べて渡す。フォルダを渡すと Linux では読み出し順になり、pak の中の物の並びが組むたびに変わる）。
   256 より大きいセルに描いた物は、表に cell_size を書く（makeobj が物ごとに読む）。
3. makeobj が警告（Warning）か誤り（ERROR）を出したら、止める。

自前のインフラ（infra/<種類>/<物>/。docs/layout.md の「自前のインフラ」）も同じ build/pak/ に組む。

使い方（リポジトリのどこからでも）:
    python -X utf8 tools/build.py
"""
import argparse
import os
import shutil
import subprocess
import sys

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
    print(f"[build] {rel} → {os.path.relpath(pak, ROOT)}")
    for ln in shown_lines(out):
        print("    " + ln)
    if r.returncode != 0 or bad:
        sys.exit(f"[build] makeobj が警告か誤りを出した: {rel}")


def build_infra():
    """自前のインフラを build/pak/ に組む。"""
    dirs = object_dirs(INFRA)
    for d in dirs:
        rel, dst = stage(d, INFRA, INFRA_DAT_OUT)
        makeobj(rel, dst)
    print(f"[build] 自前のインフラ {len(dirs)} 個のフォルダを組んだ")


def main():
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()

    for d in (DAT_OUT, PAK_OUT, INFRA_DAT_OUT):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(PAK_OUT)
    dirs = object_dirs()
    try:
        staged = [stage(d) for d in dirs]
        for rel, dst in staged:
            makeobj(rel, dst)
        print(f"[build] 自前の物 {len(staged)} 個のフォルダを組んだ")
        build_infra()
    except datgen.DatError as e:
        sys.exit(f"[build] {e}")


if __name__ == "__main__":
    main()
