"""Blender の中で、AMI のファイルを直さずに pak256 の道・橋・車庫のシートを 1 枚描く（tools/ami_way.py が起動する）。MIT License。

    blender -b --factory-startup --python-exit-code 1 --python tools/ami_way_blender.py -- <対象の名前>

今の場所（cwd）が出力先になる（sheetlib が src256/・work256/ を cwd の下に作る）。
環境変数 AMI_ADDON は AMI の addons/ami、PAK256_WAY_SPEC は way.json、SHEET_PAK_SIZE は 256。
描き分けの種類は way.json の kind（road・track・elevated・bridge・tunnel・pier・depot）。
way.json に dims があれば、cwd の dims.json に書いて SHEET_DIMS で渡す（寸法は import render で決まるので、その前）。
AMI の render.py は読み込むだけなら描かないので、手本の描き分けを写し、名前と way.json の指定だけを差し替えて描く。

AMI の中の表を差し替える所には「差し替え:」と書く（判断 96。AMI に口ができたら外す。docs/layout.md の「自前のインフラ」）。
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way_hooks  # noqa: E402

HERE_SPEC = os.environ["PAK256_WAY_SPEC"]
sys.path.insert(0, os.path.join(os.environ["AMI_ADDON"], "blender"))
with open(HERE_SPEC, encoding="utf-8") as f:
    SPEC = json.load(f)
ami_way_hooks.pass_dims(SPEC, HERE_SPEC, os.getcwd(), os.environ)
import render  # noqa: E402  AMI の描き分けの登録（__main__ でないので、何も描かない）

R, catalog = render.R, render.catalog
UNIT_M = 2.64  # AMI の描く道具の 1 単位（m）
DIAG_SCALE = 2 ** -0.5  # 判断 95: 斜めは道床・まくらぎ・軌間を直線の 1/√2


def lowered():
    """レールの頭（rail.top）を画面で地面の高さに下げる基準面。道床の底は AMI が z=0 に固定しているので、形は変えない。"""
    datum = R.Datum(SPEC["drop"], 0)
    return {"bed": datum, "rail": datum}


def track_profile(name, base_name=None, **extra):
    """手本の線路の描き分けに、下げ幅と way.json の profile を重ねて、name で登録する。"""
    base = catalog.profile(base_name or SPEC["base"])
    if base not in R.TRACK_PROFILES:
        raise SystemExit(f"[ami_way] AMI の線路に無い base: {base}")
    # 差し替え: DIAG_WIDTHS（斜めの幅）。AMI は軌間 2/√10・道床 1/√2。判断 95 でどちらも 1/√2
    R.DIAG_WIDTHS.update(gauge=DIAG_SCALE, bed=DIAG_SCALE)
    profile = dict(R.TRACK_PROFILES[base], sheet=name, datums=lowered(), ex_switches=False)
    profile.update(extra, **SPEC.get("profile", {}))
    R.TRACK_PROFILES[name] = profile
    return profile


def parapet(name, **extra):
    """高架・橋: 壁を way-object に分けず、欄干としてシートに焼き込む。"""
    profile = track_profile(name, **extra)
    profile.pop("wall_sheet", None)
    profile.pop("write_walls", None)
    profile["walls"] = "both"
    if "wall" not in profile["groups"]:
        profile["groups"] = profile["groups"] + ("wall",)
    return profile


def narrow_tunnel_floor():
    """差し替え: 坑口の中の床を作る box。AMI はタイルの幅いっぱいに置くので、口の面を狭めると躯体の外に出る。
    穴の半幅と躯体の半幅の中ほどに収める。AMI は床だけを画面で下へ（手前へ）ずらすので、穴の半幅ちょうどだと奥の壁の下に地面がのぞく。
    返す関数は、描いた後に呼んで、差し替えが床に当たったことを確かめる。"""
    scope = R.tunnel_sheet.__globals__["_tunnel_sheet"].__globals__
    half = (scope["TUNNEL_BORE"][0] + scope["TUNNEL_HOOD"][0]) / 2
    box = scope["box"] = ami_way_hooks.narrow_floor_box(scope["box"], scope["TILE"], half)

    def check():
        if not box.hits:
            raise SystemExit("[ami_way] トンネルの床の差し替えが当たらない（AMI の床の box の寸法が変わった）")

    return check


def target(name):
    """name のシートを描く関数。"""
    kind = SPEC.get("kind", "road")
    if kind == "road":
        base = catalog.profile(SPEC["base"])
        if base not in R.ROAD_PROFILES:
            raise SystemExit(f"[ami_way] AMI の道路に無い base: {SPEC['base']}")
        # キーの綴り違いは、road_sheet の中の check_profile_keys が止める
        R.ROAD_PROFILES[name] = dict(R.ROAD_PROFILES[base], **SPEC.get("profile", {}), sheet=name, prefix=name + "_")
        return lambda: R.road_sheet(name)
    if kind == "track":
        track_profile(name)
        return lambda: R.track_sheet(name)
    if kind == "elevated":
        parapet(name, front_row=4)
        return lambda: R.track_sheet(name)
    if kind == "bridge":
        profile = parapet(name)
        across, along = SPEC["pier_box"]  # 橋の柱の太さ（横切る向き・沿う向き。m）
        profile["pier_box"] = (across / UNIT_M, along / UNIT_M, profile["pier_box"][2])
        return lambda: R.track_sheet(name)
    if kind == "tunnel":
        profile = track_profile(name, base_name=SPEC["base"].removesuffix("_tunnel"))  # 坑口の中の線路は地上の描き分け
        check = narrow_tunnel_floor()

        def draw():
            R.tunnel_sheet("track", profile=name, sheet=name, label=profile["label"], mat_skin=render.TRACK_WALL_SKIN)
            check()

        return draw
    if kind == "pier":
        across = SPEC["pier_box"][0]  # 沿う向きの長さは寸法のキー pier.along
        return lambda: R.pier_sheet(name, lowered(), label="P", across=across / UNIT_M, mat_skin=render.TRACK_PIER_SKIN)
    if kind == "depot":
        return depot(name)
    raise SystemExit(f"[ami_way] 知らない kind: {kind}")


def depot(name):
    """車庫。戸口の奥の床は、pak256 の線路のシート（way.json の floor）の行き止まりの絵から抜く。
    AMI の depot.py は way のセルが pak128 の大きさの前提なので、半分に縮めた写し（ami_way.py が作る）を渡す。"""
    dat = os.path.normpath(os.path.join(os.path.dirname(HERE_SPEC), SPEC["floor"]))
    small = os.path.abspath("floor_half.png")  # ami_way.py が描く前に置く（Blender の Python に Pillow が無い）
    with open(dat, encoding="utf-8") as f:
        keys = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line and not line.startswith("#"))

    def way(layout, snow):
        d = ("s", "e")[layout]  # layout は道の出る向き（0 = 南・1 = 東）
        ref, x, y = (keys.get(f"image[{d}][{int(snow)}]") or keys[f"image[{d}][0]"]).split(",")
        row, col = (int(v) for v in ref.split(".")[1:])
        return small, row, col, int(x) // 2, int(y) // 2

    # 差し替え: DEPOT_SHAPES（車庫の戸口の幅。寸法の口が無い）。way.json の door_w（m）があるときだけ
    if "door_w" in SPEC:
        shape = copy.copy(R.DEPOT_SHAPES["rail"])
        shape.door_w = SPEC["door_w"] / UNIT_M
        R.DEPOT_SHAPES["rail"] = shape
    return lambda: R.depot_sheet(R.sheet_path(name + ".png"), "rail", R.WORK, way)


def main():
    name = sys.argv[sys.argv.index("--") + 1]
    draw = target(name)
    R.run_targets({name: draw}, [name])


main()
