"""tools/ami_way_blender.py の、Blender なしで試せる部分（Blender の中の Python からも読むので、標準ライブラリだけ）。MIT License。"""
import json
import os
import re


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


def open_tee_source(source):
    """AMI の _road_sheet の本文の、開いた十字（open_cross）の枝の中に、T 字の白線を同じ形にする定義を足す。
    角を丸めた路側線と、枝の無い側の路側線、3 本の腕の口までの中央線・車線の線だけを残す。"""
    anchor = re.compile(r"^( +)for a in \"nesw\":\n +cross \+= arm_center\(AX\[a\]\)\n", re.M)
    found = anchor.findall(source)
    if len(found) != 1:
        raise SystemExit(f"[ami_way] T 字の差し替えが当たらない（AMI の開いた十字の書き方が変わった。{len(found)} か所）")
    pad = found[0]
    body = [
        "def tee(n):",
        "    branch, main = tee_axes[n]",
        "    back = {'n': 's', 's': 'n', 'e': 'w', 'w': 'e'}[main]",
        "    out = [(tees[n][0], tees[n][1])] + corner(AX[branch], AX[main]) + corner(AX[branch], AX[back])",
        "    for a in (branch, main, back):",
        "        out += arm_center(AX[a])",
        "    return out",
    ]
    added = "".join(f"{pad}{line}\n" for line in body)
    return anchor.sub(lambda m: m.group(0) + added, source)


# 坑口の列の名前ごとの、坂の高い側の向き（AMI の _tunnel_sheet の dirs）
SLOPE_UP = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


MOUTH_SEEN = ("n", "w")  # 口の面が手前を向く向き


def slope_cutter(direction, tile, rise, sink=0.02):
    """坂の面より下を抜く形の頂点と面（外向き）。坂は、direction の反対の辺で 0、direction の辺で rise。
    上の面は坂より sink だけ下（躯体の面と重ならないようにする）。"""
    dx, dy = SLOPE_UP[direction]
    tx, ty = -dy, dx
    verts = []
    for s in (-tile / 2 - 0.2, tile / 2 + 0.2):
        top = rise * (s + tile / 2) / tile - sink
        for t in (-tile, tile):
            for z in (-2.0, top):
                verts.append((s * dx + t * tx, s * dy + t * ty, z))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return verts, faces
