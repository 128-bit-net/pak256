"""配布の zip の実物と、起動に要る道・simuconf.tab の道路名を調べる（docs/layout.md の「配布の zip の検査」）。MIT License。

見るもの:
- 中身: 全部が pak256/ の下で、build/pak/ の pak・config/・text/・sound/・初期マップ・許諾の文が過不足なくあり、
  バイトが元のファイルと同じ。説明（readme.txt）は tools/zip_readme.txt の版の番号を zip の名前の版にしたものと同じ。
  あるはずの一覧は package.py に頼らず、リポジトリのファイルから作る（package.py の壊れを見つけるため）。
- 道: zip の中の pak に、地上の普通の道路と線路の道（本体がツールバーに出せるアイコンを持つ物）がある。無いと本体が起動しない。
- 道路名: zip の中の simuconf.tab の city_road[n]・intercity_road[n] の名前の道路が pak にある。
  無いと本体は代わりの道路を選ぶ。

見ないもの: 道が無いときの本体の代わり（高架や路面軌道だけでも本体は起動するが、ここでは失敗にする）、
道の登場・退役の年、道路と線路のほかの道、build/pak/ に初めから無い物（物の名前は check_demo.py・check_names.py）。

使い方（先に tools/build.py を流し、tools/package.py で zip を作る）:
    python -X utf8 tools/check_zip.py              dist/ の pak256-*.zip（1 つだけのとき）
    python -X utf8 tools/check_zip.py <zip>
"""
import argparse
import glob
import os
import re
import struct
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
import pakimage  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = "pak256/"
SIMUCONF = TOP + "config/simuconf.tab"
README = TOP + "readme.txt"
README_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zip_readme.txt")

# makeobj 60.12 が書く道の節の版と、その中の waytype の位置（次の 1 バイトが system_type）。
# 本体の descriptor/reader/way_reader.cc の版 8
WAY_VERSION = 0x8008
WAY_WTYP_AT = 32
ROAD_WT, TRACK_WT, MONORAIL_WT, TRAM_WT = 1, 2, 5, 7  # 本体の simtypes.h の waytype_t
TYPE_FLAT, TYPE_TRAM = 0, 7  # 本体の way_desc.h の systemtype_t
CURSOR_CHILD = 5  # 道の節の子のうちカーソルとアイコン（way_desc_t::get_cursor）


def way_type(body):
    """道の節の中身から (waytype, system_type)。本体が読むときの読み替えもする。"""
    if len(body) < WAY_WTYP_AT + 2 or struct.unpack_from("<H", body, 0)[0] != WAY_VERSION:
        raise pakimage.PakError(f"道の節の版が {WAY_VERSION:#x} でない（makeobj を上げたら check_zip.py の読む位置を直す）")
    wtyp, styp = body[WAY_WTYP_AT], body[WAY_WTYP_AT + 1]
    if wtyp == TRAM_WT:
        return TRACK_WT, TYPE_TRAM
    if wtyp == TRACK_WT and styp == MONORAIL_WT:
        return MONORAIL_WT, TYPE_FLAT
    return wtyp, styp


def has_icon(way):
    """アイコン（カーソルの 2 枚目の画像）があるか。無い道は、本体が既定の道に選ばない（way_builder_t::weg_search）。"""
    if len(way.children) <= CURSOR_CHILD:
        return False
    found = [node for _, node in pakimage.images(way.children[CURSOR_CHILD])]
    return len(found) > 1 and not pakimage.Picture(found[1].body).empty


def zip_ways(z):
    """zip の pak256/ 直下の pak にある道の {名前: (waytype, system_type, アイコンの有無)}。"""
    ways = {}
    for name in z.namelist():
        if not (name.startswith(TOP) and name.endswith(".pak") and name.count("/") == 1):
            continue
        try:
            for obj in pakimage.parse_pak(z.read(name)).children:
                if obj.kind == "WAY":
                    ways[pakimage.object_name(obj)] = (*way_type(obj.body), has_icon(obj))
        except pakimage.PakError as e:
            raise pakimage.PakError(f"{name}: {e}") from None
    return ways


def expected_files(root):
    """zip にあるはずの {zip の中の名前: 元のファイル}。"""
    build = os.path.join(root, "build")
    paks = glob.glob(os.path.join(glob.escape(build), "pak", "*.pak"))
    if not paks:
        raise ValueError("build/pak/ に pak が無い（先に tools/build.py を流す）")
    files = {TOP + os.path.basename(p): p for p in paks}
    for sub in ("config", "text", "sound", "tool", "LICENSES"):
        found = {}
        for dirpath, _, filenames in os.walk(os.path.join(root, sub)):
            for name in filenames:
                if name != ".gitkeep":
                    path = os.path.join(dirpath, name)
                    found[TOP + os.path.relpath(path, root).replace(os.sep, "/")] = path
        if not found:  # フォルダごと消えたときに、黙って通さない
            raise ValueError(f"{sub}/ にファイルが無い")
        files.update(found)
    for name in ("LICENSE.md", "CREDITS.md"):
        files[TOP + name] = os.path.join(root, name)
    files[TOP + "compat.tab"] = os.path.join(root, "compat.tab")
    files[TOP + "demo.sve"] = os.path.join(root, "demo", "demo.sve")
    return files


def check_readme(z, path):
    """説明の有無と、版の番号（zip の名前 pak256-<版>.zip の版）・BOM・CRLF を見る。"""
    found = re.fullmatch(r"pak256-(.+)\.zip", os.path.basename(path))
    if not found:
        return [f"zip の名前が pak256-<版>.zip でないので、{README} の版の番号を確かめられない"]
    if README not in z.namelist():
        return [f"zip に無い: {README}"]
    with open(README_TEMPLATE, encoding="utf-8") as f:
        lines = f.read().replace("{version}", found.group(1)).splitlines()
    want = "".join(line + "\r\n" for line in lines).encode("utf-8-sig")
    if z.read(README) != want:
        return [f"{README} が元（zip_readme.txt。版の番号 {found.group(1)}・BOM・CRLF）と違う"]
    return []


def check_files(z, expected):
    """中身の食い違いを文の一覧で返す。"""
    names = z.namelist()
    have = set(names) - {README}  # 説明は check_readme が見る
    problems = []
    if len(names) != len(set(names)):
        problems.append("同じ名前のファイルが 2 つ以上ある")
    problems += [f"pak256/ の外にある: {n}" for n in sorted(have) if not n.startswith(TOP)]
    problems += [f"zip に無い: {n}" for n in sorted(set(expected) - have)]
    problems += [f"zip に余分にある: {n}" for n in sorted(have - set(expected)) if n.startswith(TOP)]
    for name in sorted(have & set(expected)):
        with open(expected[name], "rb") as f:
            if z.read(name) != f.read():
                problems.append(f"中身が元のファイルと違う: {name}")
    return problems


def check_roads(z):
    """道と道路名の食い違いを文の一覧で返す。"""
    ways = zip_ways(z)
    problems = []
    for wtyp, label in ((ROAD_WT, "道路"), (TRACK_WT, "線路")):
        if not any(w == wtyp and s == TYPE_FLAT and icon for w, s, icon in ways.values()):
            problems.append(f"地上の普通の{label}の道が pak に無い（本体が起動しない。tools/build.py を確かめる）")
    if SIMUCONF not in z.namelist():
        return problems + [f"{SIMUCONF} が無いので、道路名を確かめられない"]
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "simuconf.tab")
        with open(path, "wb") as f:
            f.write(z.read(SIMUCONF))
        settings = game.road_settings(path)
    for key in game.ROAD_KEYS:
        if not settings.get(key):
            problems.append(f"simuconf.tab に {key}[0] の道路名が無い")
            continue
        for road, _, _ in settings[key]:
            if road not in ways or ways[road][0] != ROAD_WT:
                problems.append(f"simuconf.tab の {key} の道路 {road} が pak に無い（本体は代わりの道路を選ぶ）")
    return problems


def check(path, root=ROOT):
    """zip の問題を全部、文の一覧で返す。"""
    expected = expected_files(root)
    with zipfile.ZipFile(path) as z:
        return check_files(z, expected) + check_readme(z, path) + check_roads(z)


def default_zip(root=ROOT):
    found = glob.glob(os.path.join(glob.escape(root), "dist", "pak256-*.zip"))
    if len(found) != 1:
        raise ValueError(f"dist/ の pak256-*.zip が {len(found)} 個ある（1 つでないときは、引数で zip を指定する）")
    return found[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("zip", nargs="?", help="調べる配布の zip（省くと dist/ の 1 つ）")
    a = ap.parse_args(argv)
    try:
        path = a.zip or default_zip()
        problems = check(path)
    except (OSError, ValueError, zipfile.BadZipFile, pakimage.PakError) as e:
        sys.exit(f"[check_zip] {e}")
    if problems:
        sys.exit(f"[check_zip] {os.path.basename(path)} に問題がある（{len(problems)} 件）:\n"
                 + "\n".join("    " + p for p in problems))
    print(f"[check_zip] {os.path.basename(path)} の中身・道・道路名に問題は無い")


if __name__ == "__main__":
    main()
