"""tools/ami_way_blender.py の、Blender なしで試せる部分（Blender の中の Python からも読むので、標準ライブラリだけ）。MIT License。"""
import json
import os


def pass_dims(spec, spec_path, out, env):
    """way.json の dims（値か、way.json からの相対のファイル）を out/dims.json に書き、env の SHEET_DIMS で渡す。
    dims が無ければ、親の環境に残った SHEET_DIMS を外すだけ。AMI の寸法は import render で決まるので、その前に呼ぶ。"""
    env.pop("SHEET_DIMS", None)
    dims = spec.get("dims")
    if not dims:
        return
    if isinstance(dims, str):
        with open(os.path.join(os.path.dirname(spec_path), dims), encoding="utf-8") as f:
            dims = json.load(f)
    env["SHEET_DIMS"] = os.path.abspath(os.path.join(out, "dims.json"))
    with open(env["SHEET_DIMS"], "w", encoding="utf-8") as f:
        json.dump(dims, f)


def narrow_floor_box(make, tile, half):
    """AMI の box(cx, cy, cz, sx, sy, sz, rot) を、坑口の中の床（横切る向き sy がタイル、厚み 0.01）だけ幅 2 × half にして呼ぶ関数。
    口の面が辺にあるので床の縦横は同じ長さで、できた頂点からは横切る向きが分からない。
    返す関数の hits は、床に当たった回数（0 なら AMI の床の寸法が変わっている）。"""
    def box(cx, cy, cz, sx, sy, sz, rot=0.0):
        if (sy, sz) == (tile, 0.01):
            sy = 2 * half
            box.hits += 1
        return make(cx, cy, cz, sx, sy, sz, rot=rot)
    box.hits = 0
    return box
