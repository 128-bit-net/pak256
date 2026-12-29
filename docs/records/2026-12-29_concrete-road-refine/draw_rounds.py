"""コンクリートの道の精細化のラウンドの案のシートを描く（#1530）。MIT License。

    python -X utf8 docs/records/2026-12-29_concrete-road-refine/draw_rounds.py 土台 1=1 1=2 "1=2,3=1" ... [--full]

引数は「土台」・観点=案・組（, でつなぐ）。「全部」は土台とすべての案。描いた物は build/concrete/<名前>/sheet.png（名前は base・1-2・1-2_3-1 の形。
git に入れない）。infra/ の物は書き換えない。いつもは見比べに要るセル（CELLS）だけを描き、--full で全部のセルを描く（環境変数 SHEET_ONLY で
セルの名前を並べて絞ることもできる）。描いてある物は飛ばす（--force で描き直す）。
要る物は tools/ami_way.py と同じ（AMI の clone は環境変数 AMI_REPO、Blender は SHEET_BLENDER）。
"""
import glob
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools")]
import ami_env  # noqa: E402
import ami_way  # noqa: E402
import ami_way_hooks  # noqa: E402
import picks  # noqa: E402

NAME = "pak256_road_concrete"
SPEC = os.path.join(ROOT, "infra", "road", NAME, "way.json")
CELLS = "ns,ew,diag_sw,diag_nw,diag_ne,diag_se,nse,new,nsw,sew,nsew,up12,up9,up3,up6"
ALL = ["土台"] + [f"{k}={v}" for k, vs in picks.PICKS.items() for v in vs]


def draw(text, cells, force):
    out = os.path.join(ROOT, "build", "concrete", picks.folder(text))
    done = os.path.join(out, "sheet.png")
    if os.path.isfile(done) and not force:
        print(f"[concrete] {text}: 描いてある（描き直すときは --force）", flush=True)
        return
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    start = time.time()
    commit = ami_env.read_env(ami_way.AMI_ENV)["AMI_COMMIT"]
    ami = ami_way.prepare_ami(os.path.abspath(ami_env.default_ami_repo()), commit)
    blender = ami_way.ami_blender(ami)
    env = dict(ami_way.render_env(ami_env.child_env(blender), "road"), AMI_ADDON=ami, PAK256_WAY_SPEC=SPEC,
               CONCRETE_PICKS=",".join(f"{k}={v}" for k, v in picks.parse(text).items()), CONCRETE_CELLS=cells)
    env.pop("SHEET_ONLY", None)  # AMI の絞り込みは曲がりを描かないので使わない
    sys.path.insert(0, os.path.join(ami, "..", "..", "tools", "blender"))
    ami_way.run_blender([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "concrete_blender.py"), "--", NAME],
                        out, env, os.path.join(out, "render.log"))
    sheet = next(iter(glob.glob(os.path.join(out, "**", NAME + ".png"), recursive=True)))
    stage = os.path.join(out, "stage.png")
    shutil.copyfile(sheet, stage)
    ami_way.level_sheet(stage, level=ami_way_hooks.road_level("road", "concrete"))  # 本番と同じ色ぞろえ
    os.replace(stage, done)
    print(f"[concrete] {text}: {os.path.relpath(done, ROOT)}（{time.time() - start:.0f} 秒）", flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    todo = [t for a in args for t in (ALL if a == "全部" else [a])]
    if not todo:
        raise SystemExit(__doc__)
    for t in todo:
        picks.parse(t)  # 描き始める前に名前を確かめる
    for t in todo:
        draw(t, "" if "--full" in sys.argv else os.environ.get("SHEET_ONLY", CELLS), "--force" in sys.argv)
