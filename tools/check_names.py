"""前の版の Release と、組んだ pak の物の名前を比べる（docs/layout.md の「物を消す・名前を変えるとき」）。MIT License。

保存データは物を名前で引くので、物を消す・名前を変えると、前の版の保存データでその物が欠ける。
前の版の zip の pak と build/pak/ を makeobj list で読み、(種類, 名前) が無くなっていれば終了コード 1。
消してよい物は tools/removed_names.txt に理由と一緒に書くと通る。

前の版は、公開済み（下書き・プレリリースでない）の v* の Release のうち番号がいちばん大きい物。
タグの CI では、そのタグより小さい番号から選ぶ。
当てはまる Release が 1 つも無いときは、比べる相手が無いので通す。
一覧や zip が取れないとき・zip を読めないときは失敗する（黙って通さない）。

見ないもの: 名前を変えない中身の変更（大きさ・way の種類など）、前の版より前の版にだけある名前、
makeobj list の表に行が出ない物（地面・GUI・煙の pak）。

使い方（先に tools/build.py を AMI も入れて流す。gh のログインか GH_TOKEN が要る）:
    python -X utf8 tools/check_names.py
    python -X utf8 tools/check_names.py --prev <前の版の zip か pak のフォルダ>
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
import check_demo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOW = os.path.join(ROOT, "tools", "removed_names.txt")
REPO = "128-bit-net/pak256"
VERSION_TAG = re.compile(r"^v(\d+(?:\.\d+)*)(-.*)?$")


def version_key(tag):
    m = VERSION_TAG.match(tag)
    return tuple(int(n) for n in m[1].split(".")) if m else None


def pick_previous(tags, current=None):
    """公開済みの Release のタグから、比べる前の版を選ぶ。無ければ None。current は今のタグ（タグの CI のとき）。"""
    limit = version_key(current) if current else None
    found = [t for t in tags if version_key(t) and (limit is None or version_key(t) < limit)]
    return max(found, key=version_key, default=None)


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


def release_tags(repo):
    out = gh(["release", "list", "-R", repo, "--exclude-drafts", "--exclude-pre-releases",
              "--limit", "200", "--json", "tagName"])
    return [r["tagName"] for r in json.loads(out)]


def zip_objects(path, makeobj=check_demo.MAKEOBJ):
    """配布の zip の pak256/ 直下の pak にある (種類, 名前)。"""
    with tempfile.TemporaryDirectory() as d:
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                parts = info.filename.split("/")
                if len(parts) == 2 and parts[0] == "pak256" and parts[1].endswith(".pak"):
                    with open(os.path.join(d, os.path.basename(parts[1])), "wb") as f:
                        f.write(z.read(info))
        return check_demo.pak_objects(d, makeobj)


def previous_objects(repo, tag):
    with tempfile.TemporaryDirectory() as d:
        name = f"pak256-{tag}.zip"
        gh(["release", "download", tag, "-R", repo, "-p", name, "-D", d])
        return zip_objects(os.path.join(d, name))


def read_allow(path=ALLOW):
    """消してよい物の一覧 {(種類, 名前): 理由}。1 行は「種類 名前 # 理由」。# で始まる行と空の行は飛ばす。"""
    allow = {}
    if not os.path.isfile(path):
        return allow
    with open(path, encoding="utf-8-sig") as f:
        for number, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            head, _, reason = line.partition("#")
            words = head.split(None, 1)
            if len(words) != 2 or not reason.strip():
                raise ValueError(f"{os.path.basename(path)} の {number} 行目が「種類 名前 # 理由」の形でない: {line}")
            allow[(words[0], words[1].strip())] = reason.strip()
    return allow


def compare(old, new, allow):
    """(止める物, 一覧で通した物, 今は効いていない一覧の行) を返す。どれも並べた一覧。"""
    removed = old - new
    return sorted(removed - set(allow)), sorted(removed & set(allow)), sorted(set(allow) - removed)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prev", help="前の版の zip か pak のフォルダ（省くと Release から取る）")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY") or REPO)
    a = ap.parse_args(argv)
    try:
        allow = read_allow()
        if a.prev:
            label = a.prev
            old = check_demo.pak_objects(a.prev) if os.path.isdir(a.prev) else zip_objects(a.prev)
        else:
            current = os.environ.get("GITHUB_REF_NAME") if os.environ.get("GITHUB_REF_TYPE") == "tag" else None
            label = pick_previous(release_tags(a.repo), current)
            if label is None:
                print(f"[check_names] {a.repo} に比べる前の版の Release が無いので、比べずに通す")
                return
            old = previous_objects(a.repo, label)
        if not old:  # 表の読み方が合わなくなったときに、黙って通さない
            raise ValueError(f"{label} の pak から物を 1 つも読めない")
        new = check_demo.pak_objects(check_demo.PAK_OUT)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        sys.exit(f"[check_names] {e}")

    stop, passed, unused = compare(old, new, allow)
    for key in passed:
        print(f"[check_names] 一覧にあるので通す: {key[0]} {key[1]}（{allow[key]}）")
    for key in unused:
        print(f"[check_names] 一覧の行は {label} との違いに当たらない（版を出した後なら消してよい。そうでなければ種類・名前の書き違いを見る）: {key[0]} {key[1]}")
    if stop:
        sys.exit(f"[check_names] {label} にある物が build/pak/ に無い（{len(stop)} 個）。前の版の保存データで欠ける:\n"
                 + "\n".join(f"    {kind} {name}" for kind, name in stop)
                 + "\n    消してよいなら tools/removed_names.txt に「種類 名前 # 理由」の行で足す。"
                 + "\n    AMI の物ばかりなら、--no-ami で組んでいないか確かめる。")
    print(f"[check_names] {label} の {len(old)} 個の物は、一覧で通した {len(passed)} 個を除いて全部 build/pak/ にある"
          f"（増えた物 {len(new - old)} 個）")


if __name__ == "__main__":
    main()
