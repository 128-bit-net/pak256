"""公開した版の物の表 tools/released_objects.json を作り、足す（docs/layout.md の「物を消す・名前を変えるとき」）。MIT License。

表は、公開した全部の版（プレリリースも。下書きと vendor-* は除く）の pak にある物の、名前と形の値。
check_names.py が、今の build/pak/ とこの表を比べる。zip を毎回全部取らないために、ファイル 1 つにまとめて持つ。

使い方（gh のログインか GH_TOKEN が要る。版を公開した後に 1 回流して、表の差分をコミットする）:
    python -X utf8 tools/released_objects.py            表に無い版の zip を取って足す
    python -X utf8 tools/released_objects.py --rebuild  全部の版の zip を取って作り直す
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pak_meta  # noqa: E402
import pakimage  # noqa: E402

TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "released_objects.json")
REPO = "128-bit-net/pak256"
VERSION_TAG = re.compile(r"^v(\d+(?:\.\d+)*)(-.*)?$")


def version_key(tag):
    """並べる順の鍵。同じ番号なら、プレリリース（接尾辞つき）が正式版より前。版のタグでなければ None。"""
    m = VERSION_TAG.match(tag)
    return (tuple(int(n) for n in m[1].split(".")), m[2] is None, m[2] or "") if m else None


def version_tags(tags, current=None):
    """版の Release のタグを、番号の小さい順に。current（今のタグ。タグの CI のとき）より前だけにする。"""
    limit = version_key(current) if current else None
    found = [t for t in tags if version_key(t) and (limit is None or version_key(t) < limit)]
    return sorted(found, key=version_key)


def gh(args):
    try:
        r = subprocess.run(["gh"] + args, capture_output=True, timeout=600)
    except FileNotFoundError:
        raise ValueError("gh が無い（GitHub CLI を入れて gh auth login する。CI は GH_TOKEN を渡す）")
    except subprocess.TimeoutExpired:
        raise ValueError(f"gh {' '.join(args[:2])} が 600 秒で終わらない")
    if r.returncode != 0:
        raise ValueError(f"gh {' '.join(args[:2])} が失敗: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout.decode("utf-8", errors="replace")


def release_tags(repo, current=None):
    """公開済み（下書きでない。プレリリースは入る）の版のタグ。"""
    out = gh(["release", "list", "-R", repo, "--exclude-drafts", "--limit", "300", "--json", "tagName"])
    return version_tags([r["tagName"] for r in json.loads(out)], current)


def release_objects(repo, tag):
    with tempfile.TemporaryDirectory() as d:
        name = f"pak256-{tag}.zip"
        gh(["release", "download", tag, "-R", repo, "-p", name, "-D", d])
        return pak_meta.read_zip(os.path.join(d, name))


def empty_table():
    return {"versions": [], "objects": {}}


def add_version(table, tag, objects):
    """版の物を表に足す。"shapes" は形の違いを並べ、"last"・"extra"・"shapes" の終わりは番号のいちばん大きい版の物。

    表の版より前の番号（古い系列の直しの版）を後から足してもよい。
    """
    if tag in table["versions"]:
        raise ValueError(f"{tag} は表にある")
    if not objects:
        raise ValueError(f"{tag} の pak から物を 1 つも読めない")
    for (kind, name), (shape, extra) in objects.items():
        entry = table["objects"].setdefault(f"{kind} {name}", {"first": tag, "last": tag, "shapes": []})
        if version_key(tag) < version_key(entry["first"]):
            entry["first"] = tag
        if version_key(tag) < version_key(entry["last"]):
            if shape not in entry["shapes"]:
                entry["shapes"].insert(0, shape)
            continue
        entry["last"] = tag
        if shape in entry["shapes"]:
            entry["shapes"].remove(shape)
        entry["shapes"].append(shape)
        entry.pop("extra", None)
        if extra:
            entry["extra"] = extra
    table["versions"] = sorted(table["versions"] + [tag], key=version_key)


def save(table, path=TABLE):
    """物 1 つを 1 行にして書く（版を足した差分が読めるように）。"""
    objects = ",\n".join(f"{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False, sort_keys=True)}"
                         for k, v in sorted(table["objects"].items()))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"versions": ' + json.dumps(table["versions"]) + ',\n"objects": {\n' + objects + "\n}}\n")


def load(path=TABLE):
    with open(path, encoding="utf-8") as f:
        table = json.load(f)
    if not table["versions"] or not table["objects"]:
        raise ValueError(f"{os.path.basename(path)} が空")
    return table


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rebuild", action="store_true", help="全部の版の zip を取って作り直す")
    ap.add_argument("--repo", default=REPO)
    a = ap.parse_args(argv)
    try:
        table = empty_table() if a.rebuild or not os.path.isfile(TABLE) else load()
        new = [t for t in release_tags(a.repo) if t not in table["versions"]]
        for tag in new:
            add_version(table, tag, release_objects(a.repo, tag))
            print(f"[released_objects] {tag} を足した（物の合計 {len(table['objects'])}）", flush=True)
        save(table)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, pakimage.PakError) as e:
        sys.exit(f"[released_objects] {e}")
    if not new:
        print("[released_objects] 足す版は無い")


if __name__ == "__main__":
    main()
