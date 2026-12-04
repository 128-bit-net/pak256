"""AMI の Blender の道具で、pak256 の自前の道の絵と dat を作る（docs/layout.md の「自前のインフラ」）。MIT License。

物は infra/<種類>/<名前>/ に置く。元は way.json（base = 手本にする AMI の道、profile = AMI の描き分けのキーの差し替え、
dat = 値、dims = AMI の描く道具の寸法の差し替え。省ける）で、この道具が <名前>.png と <名前>.dat を書く（コミットする。CI では描かない）。

AMI の道具は直さずに使う。共有の AMI の checkout には何も書かず、build/ami_way/ami/ に clone して infra/ami.env の AMI_COMMIT を使う。
描いた途中の物は build/ami_way/out/<名前>/ に残る。

使い方（要るもの: AMI の手元の clone、Blender、Python）:
    python -X utf8 tools/ami_way.py render                      全部の道を描く
    python -X utf8 tools/ami_way.py render pak256_road_trial    名前を指定して描く
    python -X utf8 tools/ami_way.py dat                         dat だけを書き直す（Blender は使わない）
AMI の clone は --ami-repo か環境変数 AMI_REPO（build_ami256.py と同じ既定）。Blender は --blender か環境変数 SHEET_BLENDER。
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_ami256  # noqa: E402
import fetch_ami  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFRA = os.path.join(ROOT, "infra")
AMI_ENV = os.path.join(INFRA, "ami.env")
WORK = os.path.join(ROOT, "build", "ami_way")
HERE = os.path.dirname(os.path.abspath(__file__))
CELL_SIZE = 512  # AMI の 256 版のシートのセル（2 タイル分。docs/layout.md の「セルの大きさ」）
COPYRIGHT = "128na（AMI） / 改変: pak256.LongScale チーム"  # 元の作者名を残す（CONTRIBUTING.md の「クレジットの書き方」）
NAME_RE = re.compile(r"^pak256_[a-z0-9_]+$")
DAT_KEYS = ("intro_year", "topspeed", "cost", "maintenance")
RENDER_TIMEOUT = 3600


def die(msg):
    sys.exit(f"[ami_way] {msg}")


def specs(infra=INFRA):
    """{名前: way.json のパス}。名前はフォルダの名前。"""
    found = {os.path.basename(os.path.dirname(p)): p for p in sorted(glob.glob(os.path.join(infra, "*", "*", "way.json")))}
    for name in found:
        if not NAME_RE.match(name):
            die(f"物の名前は pak256_ で始まる英小文字・数字・_ だけ: {name}")
    return found


def load_spec(path):
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    if set(spec) - {"dims"} != {"base", "profile", "dat"}:
        die(f"{path}: キーは base・profile・dat の 3 つと、省ける dims")
    dims = spec.get("dims", {})
    # キーの綴り違いは AMI の sheet_dims が描くときに止める。ここでは形だけ見る
    if not isinstance(dims, dict) or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in dims.values()):
        die(f"{path}: dims はキーと値（m の数）の組")
    if set(spec["dat"]) != set(DAT_KEYS):
        die(f"{path}: dat のキーは {'・'.join(DAT_KEYS)}")
    return spec


def convert_dat(text, base, name, values):
    """AMI の base の dat（ami_dat.py の出力）を、pak256 の name の dat にする。セルの並びは AMI のまま。"""
    lines = [
        f"# {name}: tools/ami_way.py が way.json と AMI の道具（{base} の並び）から書き出す。手で直さない",
        "obj=way", f"name={name}", f"copyright={COPYRIGHT}", f"cell_size={CELL_SIZE}",
    ]
    skip = ("#", "obj=", "name=", "copyright=")
    left = dict(values)
    for line in text.splitlines():
        if not line or line.startswith(skip):
            continue
        key = line.split("=", 1)[0]
        if key in left:
            line = f"{key}={left.pop(key)}"
        # 絵の参照（icon=> base.0.0、image[..]=base.r.c,x,y）のシート名を差し替える
        lines.append(re.sub(rf"(?<=[=> ]){re.escape(base)}(?=\.\d)", name, line))
    if left:
        die(f"AMI の dat に無いキー: {' '.join(left)}")
    return "\n".join(lines) + "\n"


def prepare_ami(repo, commit):
    """build/ami_way/ami/ に AMI を clone し（共有の checkout には書かない）、commit を取り出して addons/ami を返す。"""
    clone = os.path.join(WORK, "ami")
    if not os.path.isdir(os.path.join(clone, ".git")):
        shutil.rmtree(clone, ignore_errors=True)
        os.makedirs(WORK, exist_ok=True)
        build_ami256.run(["git", "clone", "--shared", "--no-checkout", repo, clone], timeout=build_ami256.TIMEOUT_GIT)
    has = subprocess.run(["git", "-C", clone, "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True)
    if has.returncode != 0:
        build_ami256.git(clone, "fetch", "origin", capture=False)
    build_ami256.git(clone, "checkout", "--detach", "--force", commit, capture=False)
    return os.path.join(clone, "addons", "ami")


def ami_dat_text(ami, env, base):
    """AMI の ami_dat.py の、base の way の dat（256 の倍率）。"""
    code = "import sys, ami_dat; sys.stdout.buffer.write(ami_dat.dat_text(sys.argv[1], sys.argv[1]).encode())"
    return build_ami256.run([sys.executable, "-X", "utf8", "-c", code, base], cwd=os.path.join(ami, "blender"),
                            env=env, capture=True)


def write_dat(ami, env, name, path):
    spec = load_spec(path)
    text = convert_dat(ami_dat_text(ami, env, spec["base"]), spec["base"], name, spec["dat"])
    out = os.path.join(os.path.dirname(path), name + ".dat")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"[ami_way] {os.path.relpath(out, ROOT)}", flush=True)


def render(ami, env, blender, name, path):
    """Blender で name のシートを描き、物のフォルダに写す。描画の枠は AMI の作業者と分け合う。"""
    sys.path.insert(0, os.path.join(ami, "..", "..", "tools", "blender"))
    import render_slots
    import sheet_settings

    out = os.path.join(WORK, "out", name)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    env = dict(env, AMI_ADDON=ami, PAK256_WAY_SPEC=path)
    # Blender は例外でも終了コード 0 のことがあるので、--python-exit-code とログの Traceback の両方で見る
    cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1",
           "--python", os.path.join(HERE, "ami_way_blender.py"), "--", name]
    pool = render_slots.SlotPool(sheet_settings.SLOT_DIR, sheet_settings.SLOTS)
    while (slot := pool.try_acquire()) is None:
        time.sleep(5)
    log = os.path.join(out, "render.log")
    try:
        render_slots.kill_children_with_parent()
        with open(log, "wb") as f:
            try:
                r = subprocess.run(cmd, cwd=out, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=RENDER_TIMEOUT)
            except subprocess.TimeoutExpired:
                die(f"{RENDER_TIMEOUT} 秒で描き終わらない（ログ {log}）")
    finally:
        slot.release()
    with open(log, encoding="utf-8", errors="replace") as f:
        failed = "Traceback" in f.read()
    sheet = os.path.join(out, "src256", name + ".png")
    if r.returncode != 0 or failed or not os.path.isfile(sheet):
        die(f"描くのに失敗（終了コード {r.returncode}。ログ {log}）")
    dst = os.path.join(os.path.dirname(path), name + ".png")
    shutil.copyfile(sheet, dst)
    print(f"[ami_way] {os.path.relpath(dst, ROOT)}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("render", "dat"))
    ap.add_argument("names", nargs="*", help="描く物の名前（省くと全部）")
    ap.add_argument("--ami-repo", default=os.environ.get("AMI_REPO"))
    ap.add_argument("--blender", default=os.environ.get("SHEET_BLENDER") or build_ami256.DEFAULT_BLENDER)
    a = ap.parse_args()

    found = specs()
    unknown = [n for n in a.names if n not in found]
    if unknown:
        die(f"infra/ に無い名前: {' '.join(unknown)}")
    commit = fetch_ami.read_env(AMI_ENV).get("AMI_COMMIT", "")
    if not build_ami256.SHA_RE.match(commit):
        die(f"infra/ami.env の AMI_COMMIT が 40 桁の SHA でない: {commit!r}")
    ami = prepare_ami(os.path.abspath(a.ami_repo or build_ami256.default_ami_repo()), commit)
    env = build_ami256.child_env(a.blender)
    for name in a.names or found:
        write_dat(ami, env, name, found[name])
        if a.command == "render":
            render(ami, env, a.blender, name, found[name])


if __name__ == "__main__":
    main()
