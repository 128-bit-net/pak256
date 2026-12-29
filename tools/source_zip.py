"""build/ の dat と PNG を、makeobj だけで pak を組める zip にまとめる（docs/layout.md の「makeobj だけで組む zip」）。

zip の中身（先頭のフォルダ名は pak256-source）:
    pak256-source/objects/     build/dat/ の中身（物のフォルダごとの dat と PNG）
    pak256-source/infra/       build/dat_infra/ の中身（同上）
    pak256-source/build.bat    全部の pak を pak/ に組む（Windows）
    pak256-source/build.sh     全部の pak を pak/ に組む（Linux・macOS）
    pak256-source/readme.txt   使い方（tools/source_readme.txt の {version} を版の名前にして、BOM と CRLF で書く）
    pak256-source/LICENSE.md・LICENSES/・CREDITS.md

config/・text/・sound/・demo.sve は pak に組まないので入れない（配布の zip にある）。

先に tools/build.py を流しておく。

使い方:
    python -X utf8 tools/source_zip.py <版の名前>           dist/source/pak256-<版の名前>-source.zip を作る
    python -X utf8 tools/source_zip.py <版の名前> --check   作った後、空のフォルダに広げて組み、build/pak/ とバイトで比べる
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import package  # noqa: E402

TOP = "pak256-source"
DIST = os.path.join(package.DIST, "source")  # dist/ の直下に置くと、配布の zip の成果物（dist/*.zip）に混ざる
README_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source_readme.txt")
SAFE_NAME = re.compile(r"[A-Za-z0-9_./-]+")  # .bat と .sh にそのまま書ける名前

SH_HEAD = """#!/bin/sh
# Builds every pak of pak256 into pak/ with makeobj only. See readme.txt.
cd "$(dirname "$0")" || exit 1
if [ -z "$MAKEOBJ" ]; then
    if [ -x ./makeobj ]; then MAKEOBJ=./makeobj; else MAKEOBJ=makeobj; fi
fi
mkdir -p pak

one() {
    name=$1
    shift
    echo "$name"
    "$MAKEOBJ" pak{cell} "pak/$name" "$@" >makeobj.out 2>makeobj.err
    rc=$?
    if [ "$rc" -ne 0 ] || grep -qE '^(Warning|ERROR)' makeobj.out makeobj.err; then
        cat makeobj.out makeobj.err
        echo "FAILED: $name"
        exit 1
    fi
}

"""

BAT_HEAD = """@echo off
rem Builds every pak of pak256 into pak\\ with makeobj only. See readme.txt.
setlocal
cd /d "%~dp0"
if not defined MAKEOBJ if exist "%~dp0makeobj.exe" set "MAKEOBJ=%~dp0makeobj.exe"
if not defined MAKEOBJ set "MAKEOBJ=makeobj"
if not exist pak mkdir pak

"""

BAT_TAIL = """del makeobj.out makeobj.err
echo OK: {count} paks are in pak\\
pause
exit /b 0

:failed
type makeobj.out
type makeobj.err
echo FAILED
pause
exit /b 1
"""


def targets(dat_out=None, infra_out=None):
    """(pak のファイル名, zip の中の dat のパスの並び) を、build.py が組む順に返す。"""
    found = []
    for base, sub in ((dat_out or build.DAT_OUT, "objects"), (infra_out or build.INFRA_DAT_OUT, "infra")):
        if not os.path.isdir(base):
            sys.exit(f"[source_zip] {base} が無い（先に tools/build.py を流す）")
        for d in build.object_dirs(base):
            rel = os.path.relpath(d, base).replace(os.sep, "/")
            dats = [f"{sub}/{rel}/{n}" for n in build.dat_files(d)]
            pak = build.pak_name(rel)
            for name in [pak] + dats:
                if not SAFE_NAME.fullmatch(name):
                    sys.exit(f"[source_zip] スクリプトに書けない文字がある名前: {name}")
            found.append((pak, dats))
    return found


def sh_script(items):
    lines = [f"one {pak} {' '.join(dats)}\n" for pak, dats in items]
    return SH_HEAD.replace("{cell}", str(build.CELL)) + "".join(lines) + f'rm -f makeobj.out makeobj.err\necho "OK: {len(items)} paks are in pak/"\n'


def bat_script(items):
    lines = []
    for pak, dats in items:
        lines.append(f"echo {pak}\n")
        lines.append(f'"%MAKEOBJ%" pak{build.CELL} pak/{pak} {" ".join(dats)} >makeobj.out 2>makeobj.err || goto :failed\n')
        lines.append('findstr /b "Warning ERROR" makeobj.out makeobj.err >nul && goto :failed\n')
    text = BAT_HEAD + "".join(lines) + BAT_TAIL.format(count=len(items))
    return text.replace("\n", "\r\n")


def readme(version):
    with open(README_TEMPLATE, encoding="utf-8") as f:
        text = f.read()
    return text.replace("{version}", version).replace("\n", "\r\n").encode("utf-8-sig")


def entries(version, root=build.ROOT, dat_out=None, infra_out=None):
    """zip に入れる (zip の中の名前, バイト列, 権限) の並びを返す。"""
    dat_out = dat_out or build.DAT_OUT
    infra_out = infra_out or build.INFRA_DAT_OUT
    items = targets(dat_out, infra_out)
    found = [
        (f"{TOP}/readme.txt", readme(version), 0o644),
        (f"{TOP}/build.bat", bat_script(items).encode("ascii"), 0o644),
        (f"{TOP}/build.sh", sh_script(items).encode("ascii"), 0o755),
    ]
    licenses = [(arc.replace(f"{package.TOP}/", f"{TOP}/", 1), path) for arc, path in package.collect_license(root)]
    names = {arc for arc, _ in licenses}
    for need in package.LICENSE_FILES:
        if f"{TOP}/{need}" not in names:
            sys.exit(f"[source_zip] {need} が無い")
    if not any(n.startswith(f"{TOP}/{package.LICENSE_DIR}/") for n in names):
        sys.exit(f"[source_zip] {package.LICENSE_DIR}/ が空")
    files = list(licenses)
    for base, sub in ((dat_out, "objects"), (infra_out, "infra")):
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for name in sorted(filenames):
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, base).replace(os.sep, "/")
                files.append((f"{TOP}/{sub}/{rel}", path))
    for arc, path in files:
        with open(path, "rb") as f:
            found.append((arc, f.read(), 0o644))
    return found


def write_zip(out, found):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, data, mode in found:
            info = zipfile.ZipInfo(arc, package.FIXED_TIME)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = mode << 16
            z.writestr(info, data)


def pak_files(folder):
    """フォルダ直下の pak を {名前: バイト列} で返す。"""
    found = {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".pak"):
            with open(os.path.join(folder, name), "rb") as f:
                found[name] = f.read()
    return found


def check(zip_path, pak_dir=None):
    """zip を空のフォルダに広げ、中のスクリプトで組んで、pak_dir の pak とバイトで比べる。違えば止まる。"""
    expected = pak_files(pak_dir or build.PAK_OUT)
    if not expected:
        sys.exit("[source_zip] 比べる pak が無い（先に tools/build.py を流す）")
    # makeobj は環境変数の指定が PATH の名前でなければ、広げた先から引けるように絶対パスにする
    env = dict(os.environ)
    if os.path.dirname(env.get("MAKEOBJ", "")):
        env["MAKEOBJ"] = os.path.abspath(env["MAKEOBJ"])
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(tmp)
        folder = os.path.join(tmp, TOP)
        script = "build.bat" if os.name == "nt" else "build.sh"
        command = ["cmd", "/c", os.path.join(folder, script)] if os.name == "nt" else ["sh", script]
        r = subprocess.run(command, cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True)
        if r.returncode != 0:
            sys.stdout.write((r.stdout + r.stderr).decode("utf-8", errors="replace")[-4000:])
            sys.exit(f"[source_zip] {script} が失敗した（終了コード {r.returncode}）")
        built = pak_files(os.path.join(folder, "pak"))
    differ = sorted(n for n in set(expected) | set(built) if expected.get(n) != built.get(n))
    if differ:
        sys.exit(f"[source_zip] build/pak/ と違う pak が {len(differ)} 個: {' '.join(differ[:20])}")
    print(f"[source_zip] zip の {script} で組んだ {len(built)} 個の pak は、build/pak/ とバイトまで同じ")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("version", help="版の名前（例: v0.25.0）")
    ap.add_argument("--check", action="store_true", help="作った zip を広げて組み、build/pak/ と比べる")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.version):
        sys.exit(f"[source_zip] 版の名前に使えない文字がある: {a.version}")
    out = os.path.join(DIST, f"pak256-{a.version}-source.zip")
    found = entries(a.version)
    write_zip(out, found)
    size = os.path.getsize(out) / 1024 / 1024
    print(f"[source_zip] {os.path.relpath(out, build.ROOT)}（{len(found)} ファイル、{size:.1f}MB）")
    if a.check:
        check(out)


if __name__ == "__main__":
    main()
