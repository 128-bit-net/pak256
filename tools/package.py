"""build/ の pak と、config/・text/・sound/・許諾の文を、配布の zip にまとめる（docs/layout.md の「配布の zip」）。

zip の中身（先頭のフォルダ名は pak256。本体の pak のフォルダにそのまま置ける）:
    pak256/*.pak              build/pak/ の pak
    pak256/config/            config/ の中身（.gitkeep は除く）
    pak256/text/              text/ の中身（同上）
    pak256/sound/             sound/ の中身（音。docs/sound.md）
    pak256/tool/              tool/ の中身（スクリプトの道具。本体が pak のフォルダから読む。#1632）
    pak256/compat.tab         前の版の地図にある消した物の読み替え（本体は pak のフォルダから読む。docs/layout.md の「物を消す・名前を変えるとき」）
    pak256/demo.sve           demo/demo.sve（保存データが無いときに本体が読む初期マップ。docs/layout.md の「初期マップ」）
    pak256/readme.txt         遊ぶ人向けの短い説明（tools/zip_readme.txt の {version} を版の名前にして、BOM と CRLF で書く）
    pak256/LICENSE.md
    pak256/LICENSES/          許諾の本文（CC BY-SA 4.0・MIT）
    pak256/CREDITS.md

先に tools/build.py を流しておく。pak が 1 つも無ければ止まる。

使い方:
    python -X utf8 tools/package.py <版の名前>     例: v0.1.0。dist/pak256-<版の名前>.zip を作る
"""
import glob
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
DIST = os.path.join(ROOT, "dist")
TOP = "pak256"
SKIP = {".gitkeep"}
SETTING_DIRS = ("config", "text", "sound", "tool")  # build/pak/ の pak と一緒に入れるフォルダ（tool/ はスクリプトの道具。#1632）
LICENSE_FILES = ("LICENSE.md", "CREDITS.md")  # 配布の zip の pak256/ 直下に入る許諾の文
LICENSE_DIR = "LICENSES"  # 許諾の本文（LICENSE.md が相対リンクで引く）
DEMO = "demo.sve"  # 本体が pak のフォルダから読む初期マップの名前。元はリポジトリの demo/demo.sve
COMPAT = "compat.tab"  # 本体が pak のフォルダから読む、消した物の読み替え
README = "readme.txt"  # zip の説明。元は README_TEMPLATE
README_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zip_readme.txt")
FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # 同じ中身なら同じ zip になるように


def collect_runtime(root=ROOT, build=BUILD):
    """(zip の中の名前, 元のファイル) のうち、ゲームが読む物（pak・config・text・sound・読み替え・初期マップ）だけ。許諾の文の検査はしない。

    配布の zip（collect）も、ゲームに入れる道具（game.install_pak・install_local.py。#38）も、ここから取る。
    pak が 1 つも無ければ止まる。
    """
    files = []
    paks = sorted(glob.glob(os.path.join(build, "pak", "*.pak")))
    if not paks:
        sys.exit("[package] build/pak/ に pak が無い（先に tools/build.py を流す）")
    for p in paks:
        files.append((f"{TOP}/{os.path.basename(p)}", p))
    files += collect_settings(root)
    compat = os.path.join(root, COMPAT)
    if os.path.isfile(compat):
        files.append((f"{TOP}/{COMPAT}", compat))
    demo = os.path.join(root, "demo", DEMO)
    if os.path.isfile(demo):
        files.append((f"{TOP}/{DEMO}", demo))
    return files


def collect_settings(root):
    """(zip の中の名前, 元のファイル) のうち、root の config/・text/・sound/ の物。"""
    files = []
    for sub in SETTING_DIRS:
        base = os.path.join(root, sub)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for name in sorted(filenames):
                if name in SKIP:
                    continue
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                files.append((f"{TOP}/{rel}", path))
    return files


def collect_license(root=ROOT):
    """(zip の中の名前, 元のファイル) のうち、許諾の文（LICENSE.md・CREDITS.md・LICENSES/）。有る物だけで、検査はしない。

    ゲームに入れる道具（install_local.py。#244）が使う。配布の zip（collect）は検査つきで自分で集める。
    """
    files = []
    for name in LICENSE_FILES:
        if os.path.isfile(os.path.join(root, name)):
            files.append((f"{TOP}/{name}", os.path.join(root, name)))
    lic_dir = os.path.join(root, LICENSE_DIR)
    if os.path.isdir(lic_dir):
        for name in sorted(os.listdir(lic_dir)):
            if os.path.isfile(os.path.join(lic_dir, name)):
                files.append((f"{TOP}/{LICENSE_DIR}/{name}", os.path.join(lic_dir, name)))
    return files


def collect(root=ROOT, build=BUILD):
    """配布の zip に入れる (zip の中の名前, 元のファイル) の一覧を返す。"""
    files = collect_runtime(root, build)
    if f"{TOP}/{COMPAT}" not in (arc for arc, _ in files):  # 配布物から黙って抜けないように
        sys.exit(f"[package] {COMPAT} が無い")
    if f"{TOP}/{DEMO}" not in (arc for arc, _ in files):  # 配布物から黙って抜けないように
        sys.exit(f"[package] demo/{DEMO} が無い")
    for name in LICENSE_FILES:
        files.append((f"{TOP}/{name}", os.path.join(root, name)))
    # LICENSE.md が相対リンクで引く許諾の本文。zip の中でリンクが切れないように入れる
    for name in sorted(os.listdir(os.path.join(root, LICENSE_DIR))):
        files.append((f"{TOP}/{LICENSE_DIR}/{name}", os.path.join(root, LICENSE_DIR, name)))
    return files


def readme(version):
    """zip の説明のバイト列。Windows のメモ帳で読めるように、UTF-8 の BOM と CRLF で書く。"""
    with open(README_TEMPLATE, encoding="utf-8") as f:  # 改行は読むときに LF にそろう
        text = f.read()
    return text.replace("{version}", version).replace("\n", "\r\n").encode("utf-8-sig")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    version = sys.argv[1]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", version):
        sys.exit(f"[package] 版の名前に使えない文字がある: {version}")
    files = collect()
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, f"pak256-{version}.zip")
    entries = []
    for arc, path in files:
        with open(path, "rb") as f:
            entries.append((arc, f.read()))
    entries.append((f"{TOP}/{README}", readme(version)))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, data in entries:
            info = zipfile.ZipInfo(arc, FIXED_TIME)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    print(f"[package] {os.path.relpath(out, ROOT)}（{len(entries)} ファイル）")
    for arc, _ in entries:
        print("    " + arc)


if __name__ == "__main__":
    main()
