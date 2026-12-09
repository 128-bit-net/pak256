"""分岐の追加画像（ami_way.drop_forced_switches）を外さない道路の pak を、確かめ用に別の場所へ組む（#421。AMI #536 の確かめ）。MIT License。

自前のインフラの道路（pak256_road_city・inter・elev）の way.json・シート・dat を一時の場所へ写し、
ami_way.drop_forced_switches を何もしない関数に替えて dat だけを書き直し（シートは描き直さない）、makeobj で組む。
infra/ と build/pak_infra/ は変えない。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/nodrop_pak.py <作業の場所>
<作業の場所>/pak/road.<名前>.pak ができる（game.py の --extra-pak に渡す）。
"""
import os
import shutil
import subprocess
import sys

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ami_way  # noqa: E402
import build  # noqa: E402
import build_ami256  # noqa: E402
import fetch_ami  # noqa: E402

work = os.path.abspath(sys.argv[1])
NAMES = ("pak256_road_city", "pak256_road_inter", "pak256_road_elev")
src_root = os.path.join(ROOT, "infra", "road")
shutil.rmtree(work, ignore_errors=True)
os.makedirs(os.path.join(work, "infra", "road"))
shutil.copyfile(os.path.join(src_root, "dims.json"), os.path.join(work, "infra", "road", "dims.json"))
for n in NAMES:
    shutil.copytree(os.path.join(src_root, n), os.path.join(work, "infra", "road", n))

ami_way.drop_forced_switches = lambda text, spec: text  # 外さない
commit = fetch_ami.read_env(ami_way.AMI_ENV).get("AMI_COMMIT", "")
ami = ami_way.prepare_ami(os.path.abspath(build_ami256.default_ami_repo()), commit)
env = build_ami256.child_env(build_ami256.DEFAULT_BLENDER)
for n in NAMES:
    ami_way.write_dat(ami, env, n, os.path.join(work, "infra", "road", n, "way.json"))

os.makedirs(os.path.join(work, "pak"), exist_ok=True)
for n in NAMES:
    d = os.path.join(work, "infra", "road", n)
    old = open(os.path.join(src_root, n, n + ".dat"), encoding="utf-8").read().splitlines()
    new = open(os.path.join(d, n + ".dat"), encoding="utf-8").read().splitlines()
    added = [ln for ln in new if ln not in old]
    print(n, "外していた行（今回は残した）:", len(added))
    for ln in added[:12]:
        print("   ", ln)
    pak = os.path.join(work, "pak", f"road.{n}.pak")
    r = subprocess.run([build.MAKEOBJ, f"pak{build.CELL}", pak, n + ".dat"], cwd=d, capture_output=True, text=True,
                       errors="replace")
    print((r.stdout + r.stderr)[-600:])
    print("makeobj rc =", r.returncode, "warnings:", build.bad_lines(r.stdout + r.stderr))
