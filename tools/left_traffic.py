"""左側通行で遊ぶ人向けの、腕木式の信号の差し替え pak を組んで zip にする（docs/layout.md の「左側通行の差し替え pak」。#1553）。MIT License。

pak256 の腕木式の信号（線路・狭軌・広軌）の絵は右側通行に合わせてあり、信号を左に立てる地図（signals_on_left）では腕が線路の側へ出る。
腕を反対へ出した絵（left_traffic/<物のフォルダ>/。objects/signal/blender/render_signals.py が描く）を、今の信号と同じ名前で組み、
`addons/pak256/` に置く形の zip にする。表は、今の信号の表と同じ物（rail_signal/draw_signal.py）から組むときに作るので、値はずれない。
配布の zip（tools/package.py）には入れない。

使い方（Pillow・PyYAML と makeobj が要る。build/ の pak は要らない）:
    python -X utf8 tools/left_traffic.py <版の名前>     例: v0.25.0。dist/left_traffic/pak256-<版の名前>-left-traffic.zip を作る
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "objects", "signal"))
sys.path.insert(0, os.path.join(ROOT, "objects", "signal", "rail_signal"))
import build  # noqa: E402
import datgen  # noqa: E402
import draw_signal  # noqa: E402
import package  # noqa: E402
import signal_layout  # noqa: E402
import source_zip  # noqa: E402

ART = os.path.join(ROOT, "left_traffic")   # 左用の絵（物のフォルダごと）
WORK = os.path.join(ROOT, "build", "left_traffic")
DIST = os.path.join(ROOT, "dist", "left_traffic")   # dist/ の直下に置かない（CI の artifact pak256-zip は dist/*.zip）
NAME = "pak256_left_traffic_signals"   # pak のファイル名（拡張子なし）
TOP = "addons/pak256"   # zip の中の置き場。addons フォルダのある場所に展開する
DOCS = f"{TOP}/pak256_left_traffic"   # 説明と許諾の文。本体はアドオンの下のフォルダを読まない
README_TEMPLATE = os.path.join(HERE, "left_traffic_readme.txt")
SPECS = tuple(s for s in signal_layout.SIGNALS if s["shape"] == "arm")   # 差し替える物（腕木式の全部）


def art_path(spec):
    return os.path.join(ART, spec["folder"], f"{spec['key']}.png")


def stage(work=WORK):
    """左用の絵と表から作った dat を work/dat/ に置き、そのフォルダを返す。"""
    dst = os.path.join(work, "dat")
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    for spec in SPECS:
        key = spec["key"]
        png = art_path(spec)
        shutil.copyfile(png, os.path.join(dst, f"{key}.png"))
        table = os.path.join(dst, f"{key}.yaml")
        with open(table, "w", encoding="utf-8", newline="\n") as f:
            f.write(draw_signal.table(spec, png))   # カーソルの高さは、左用の絵から測る
        with open(os.path.join(dst, f"{key}.dat"), "w", encoding="utf-8", newline="\n") as f:
            f.write(datgen.yaml_to_dat(table))
        os.remove(table)
    return dst


def make_pak(work=WORK):
    """pak を組んで、そのパスを返す。"""
    dat_dir = stage(work)
    pak_dir = os.path.join(work, "pak")
    shutil.rmtree(pak_dir, ignore_errors=True)
    os.makedirs(pak_dir)
    build.makeobj(NAME, dat_dir, pak_dir)
    return os.path.join(pak_dir, build.pak_name(NAME))


def readme(version):
    with open(README_TEMPLATE, encoding="utf-8") as f:
        text = f.read()
    return text.replace("{version}", version).replace("\n", "\r\n").encode("utf-8-sig")


def write(version, pak, out_dir=DIST):
    """zip を作って、そのパスを返す。"""
    files = [(f"{TOP}/{os.path.basename(pak)}", pak)]
    files += [(arc.replace(f"{package.TOP}/", f"{DOCS}/", 1), path) for arc, path in package.collect_license(ROOT)]
    found = [(f"{DOCS}/readme.txt", readme(version), 0o644)]
    for arc, path in files:
        with open(path, "rb") as f:
            found.append((arc, f.read(), 0o644))
    out = os.path.join(out_dir, f"pak256-{version}-left-traffic.zip")
    source_zip.write_zip(out, found)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("version", help="版の名前")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.version):
        sys.exit(f"[left_traffic] 版の名前に使えない文字がある: {a.version}")
    out = write(a.version, make_pak())
    print(f"[left_traffic] {os.path.relpath(out, ROOT)}（{os.path.getsize(out)} バイト）")


if __name__ == "__main__":
    main()
