"""Blender の中で、AMI の道具を直さずに pak256 の道のシートを 1 枚描く（tools/ami_way.py が起動する）。MIT License。

    blender -b --factory-startup --python-exit-code 1 --python tools/ami_way_blender.py -- <対象の名前>

今の場所（cwd）が出力先になる（sheetlib が src256/・work256/ を cwd の下に作る）。
環境変数 AMI_ADDON は AMI の addons/ami、PAK256_WAY_SPEC は way.json、SHEET_PAK_SIZE は 256。
way.json に dims があれば、cwd の dims.json に書いて SHEET_DIMS で渡す（寸法は import render で決まるので、その前）。
AMI の render.py は読み込むだけなら描かないので、その道の描き分け（ROAD_PROFILES）を写し、名前と way.json の profile だけを差し替えて描く。
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.environ["AMI_ADDON"], "blender"))
with open(os.environ["PAK256_WAY_SPEC"], encoding="utf-8") as f:
    SPEC = json.load(f)
os.environ.pop("SHEET_DIMS", None)
if SPEC.get("dims"):
    os.environ["SHEET_DIMS"] = os.path.abspath("dims.json")
    with open(os.environ["SHEET_DIMS"], "w", encoding="utf-8") as f:
        json.dump(SPEC["dims"], f)
import render  # noqa: E402  AMI の描き分けの登録（__main__ でないので、何も描かない）

R, catalog = render.R, render.catalog


def main():
    name = sys.argv[sys.argv.index("--") + 1]
    spec = SPEC
    base = catalog.profile(spec["base"])
    if base not in R.ROAD_PROFILES:
        raise SystemExit(f"[ami_way] AMI の道路に無い base: {spec['base']}")
    # キーの綴り違いは、road_sheet の中の check_profile_keys が止める
    R.ROAD_PROFILES[name] = dict(R.ROAD_PROFILES[base], **spec["profile"], sheet=name, prefix=name + "_")
    R.run_targets({name: lambda: R.road_sheet(name)}, [name])


main()
