"""石畳の案のシートを描く（#1329）。MIT License。

    python -X utf8 docs/records/2026-12-27_cobblestone-road-ideas/draw_ideas.py [案 ...] [--only ns,ew,...]

案は a・b・c（省くと全部を順に）。--only はセルを絞る（AMI の道具の SHEET_ONLY。ns はいつも描く）。描いた物は build/cobble/<案>/ に置く
（git に入れない）。infra/ の物は書き換えない。要る物は tools/ami_way.py と同じ（AMI の clone は環境変数 AMI_REPO、Blender は SHEET_BLENDER）。
"""
import glob
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools")]
import ami_env  # noqa: E402
import ami_way  # noqa: E402
import cobble_art  # noqa: E402

CITY = os.path.join(ROOT, "infra", "road", "pak256_road_city", "way.json")


def draw(look, only=None):
    name = f"pak256_road_cobble_{look}"
    out = os.path.join(ROOT, "build", "cobble", look)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    with open(CITY, encoding="utf-8") as f:
        spec = json.load(f)
    spec["profile"]["center"] = None  # 中央の線を引かない
    path = os.path.join(out, "way.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f)
    commit = ami_env.read_env(ami_way.AMI_ENV)["AMI_COMMIT"]
    ami = ami_way.prepare_ami(os.path.abspath(ami_env.default_ami_repo()), commit)
    blender = ami_way.ami_blender(ami)
    env = dict(ami_way.render_env(ami_env.child_env(blender), "road"), AMI_ADDON=ami, PAK256_WAY_SPEC=path, COBBLE_LOOK=look)
    if only:
        env["SHEET_ONLY"] = only
    sys.path.insert(0, os.path.join(ami, "..", "..", "tools", "blender"))
    ami_way.run_blender([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "cobble_blender.py"), "--", name],
                        out, env, os.path.join(out, "render.log"))
    sheet = next(p for p in glob.glob(os.path.join(out, "**", name + ".png"), recursive=True))
    rgb = np.asarray(Image.open(sheet).convert("RGB"))
    Image.fromarray(cobble_art.level_stones(rgb)).save(os.path.join(out, "sheet.png"))
    print(f"[cobble] {look}: {os.path.relpath(sheet, ROOT)} → sheet.png", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    only = args.pop(args.index("--only") + 1) if "--only" in args else None
    for look in [a for a in args if not a.startswith("--")] or list(cobble_art.LOOKS):
        draw(look, only)
