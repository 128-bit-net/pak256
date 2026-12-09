"""Blender の中で、AMI のファイルを直さずに pak256 の道・橋・車庫のシートを 1 枚描く（tools/ami_way.py が起動する）。MIT License。

    blender -b --factory-startup --python-exit-code 1 --python tools/ami_way_blender.py -- <対象の名前>

今の場所（cwd）が出力先になる（sheetlib が src256/・work256/ を cwd の下に作る）。
環境変数 AMI_ADDON は AMI の addons/ami、PAK256_WAY_SPEC は way.json、SHEET_PAK_SIZE は 256。
描き分けの種類は way.json の kind（road・track・elevated・bridge・tunnel・pier・depot・canal・monorail・monorail_elevated・monorail_tunnel・
road_elevated・road_bridge・road_tunnel・road_pier・tram・tram_catenary・catenary・crossing・canal_crossing）。
way.json の dims と橋の pier_box は、cwd の dims.json に書いて SHEET_DIMS で渡す（寸法は import render で決まるので、その前）。
AMI の render.py は読み込むだけなら描かないので、手本の描き分けを写し、名前と way.json の指定だけを差し替えて描く。

AMI の中の表を差し替える所には「差し替え:」と書く（判断 96。AMI に口ができたら外す。docs/layout.md の「自前のインフラ」）。
"""
import inspect
import json
import math
import os
import re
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
BANK_RGB = ((0.24, 0.21, 0.16), (0.32, 0.28, 0.21))  # 運河の岸の道（踏み固めた土）の色の幅
BANK_T = 0.005  # 岸の道の厚み（描く単位。地面の holdout の上に出すだけ）


def lowered():
    """レールの頭（rail.top）を画面で地面の高さに下げる基準面。道床の底は AMI が z=0 に固定しているので、形は変えない。"""
    datum = R.Datum(SPEC["drop"], 0)
    return {"bed": datum, "rail": datum}


def track_profile(name, base_name=None, **extra):
    """手本の線路の描き分けに、下げ幅と way.json の profile を重ねて、name で登録する。"""
    base = catalog.profile(base_name or SPEC["base"])
    if base not in R.TRACK_PROFILES:
        raise SystemExit(f"[ami_way] AMI の線路に無い base: {base}")
    profile = dict(R.TRACK_PROFILES[base], sheet=name, datums=lowered(), ex_switches=False)
    profile.update(extra, **SPEC.get("profile", {}))
    R.TRACK_PROFILES[name] = profile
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


def cut_tunnel_hood(spill, clearance, road=False):
    """差し替え: 坑口の手前の絵を描く render_cell。AMI の躯体は坂の高さまで届く四角い箱で、坂から突き出て見えるので、
    坂の面より下を抜いて、横から見て三角にする。奥の絵は口の全体で、手前の絵は車両の手前に描く所
    （手本は iss の tunnel_rear と tunnel_surface）。車両の通る空間（clearance = 半幅と高さ。m）を基準に、
    車両より奥に見える躯体（穴の奥の壁と、口の奥の側の柱）は手前の絵から抜く。坂の面より下は、どちらの絵にも描かない。
    抜いた所に奥の絵の暗い壁が出ないように、切って無くなった画素とその周り 2 px は奥の絵も透かす（穴の中は除く）。
    返す関数は、描いた後に呼んで、4 方向 × 夏・雪の 8 枚に当たったことを確かめる。spill は坑口の中の way の描き分けの値（AMI の持ち分の形に使う）。road は道路の坑口（AMI は持ち分の位置と穴の半幅が線路と違う）。"""
    scope = R.tunnel_sheet.__globals__["_tunnel_sheet"].__globals__
    render_cell = scope["render_cell"]
    done = []

    def cut(cell):
        found = re.fullmatch(r"(.+)_([nsew])_front", cell)
        if not found:
            return render_cell(cell)
        base, direction = f"{found[1]}_{found[2]}", found[2]
        np, bpy, tile, rise = scope["np"], scope["bpy"], scope["TILE"], 2 * scope["H"]
        dx, dy = ami_way_hooks.SLOPE_UP[direction]
        load = scope["load_rgba8"]
        whole = load(render_cell(f"{cell}_whole"))
        solid = whole[..., 3] >= 128
        hood = bpy.data.objects["hood"]
        half, height = (v / UNIT_M for v in clearance)
        rot = math.atan2(dy, dx)
        others = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]
        # 車両の通る空間: 口の外へタイルの半分だけ延ばす（口から出る車両が、口の奥の側の柱の手前を通る）
        space = scope["mesh_object"]("space", *scope["box"](-tile / 4 * dx, -tile / 4 * dy, height / 2, 1.5 * tile, 2 * half, height,
                                                            rot=rot), hood.data.materials[0])
        holdout = bpy.data.materials.new("space_holdout")
        holdout.use_nodes = True
        nodes = holdout.node_tree.nodes
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        holdout.node_tree.links.new(nodes.new("ShaderNodeHoldout").outputs[0], out.inputs[0])
        space.data.materials[0] = holdout
        behind = solid & (load(render_cell(f"{cell}_behind"))[..., 3] < 128)  # 躯体より車両の空間が手前
        bpy.data.objects.remove(space, do_unlink=True)
        through = np.zeros_like(solid)  # 口が手前の向きで、穴を通して見える画素
        faced = np.zeros_like(solid)
        if direction in ami_way_hooks.MOUTH_SEEN:
            s = -tile / 2 + 0.01
            bore_half, bore_h = scope["TUNNEL_BORE"]
            if road:
                bore_half = scope["TUNNEL_EXPWY_BORE"]
            plate = scope["mesh_object"]("mouth", *scope["box"](s * dx, s * dy, bore_h / 2, 0.01, 2 * bore_half, bore_h, rot=rot),
                                         hood.data.materials[0])
            for o in others:
                o.hide_render = True
            through = load(render_cell(f"{cell}_mouth"))[..., 3] >= 128
            for o in others:
                o.hide_render = False
            # 坑口の面（タイルの辺より奥にある）の穴を通して見える画素。奥の側の壁を描く範囲に使う
            plate.location.x += scope["TUNNEL_FACE"] * dx
            plate.location.y += scope["TUNNEL_FACE"] * dy
            for o in others:
                o.hide_render = True
            faced = load(render_cell(f"{cell}_face"))[..., 3] >= 128
            for o in others:
                o.hide_render = False
            bpy.data.objects.remove(plate, do_unlink=True)

        verts, faces = ami_way_hooks.slope_cutter(direction, tile, rise)
        wedge = scope["mesh_object"]("slope_cutter", verts, faces, hood.data.materials[0])
        scope["boolean"](hood, wedge)
        bpy.data.objects.remove(wedge, do_unlink=True)
        path = render_cell(cell)
        front = load(path).copy()
        shown = front[..., 3] >= 128
        front[..., 3] = np.where(behind, 0, front[..., 3])
        scope["save_rgba"](path, front)

        # 車両より奥の躯体は奥の絵へ。奥の絵には持ち分の形（AMI の shot と同じ）がもう掛かっているので、同じ形で切る
        own = scope["_ground_mask"](lambda x, y: rise * (x * dx + y * dy + tile / 2) / tile, None, scope["ROAD_CY" if road else "GROUND_CY"], spill)
        below = own.copy()
        for k in range(1, scope["TUNNEL_RISE"] + 1):
            own[:-k] |= below[k:]
        # 穴を通して見える奥の側の壁は、坂の面より下でも描く（抜くと、奥の絵の暗い壁が三角に覗いた）
        inner = solid & (through | faced) & (front[..., 3] < 128)  # 車両の空間より上の、口の奥の縁もここに入る
        moved = own & ((behind & shown) | inner)
        gone = solid & (front[..., 3] < 128) & ~moved
        # 奥の壁の縁は躯体より 1〜2 画素はみ出すので、抜いた所の周りも透かす（残すと坂の上に細い線が出る）
        for _ in range(2):
            gone = gone | np.roll(gone, 1, 0) | np.roll(gone, -1, 0) | np.roll(gone, 1, 1) | np.roll(gone, -1, 1)
        gone &= (front[..., 3] < 128) & ~moved & ~through & ~faced  # 穴の中は透かさない（坂の草が見える）
        back_path = os.path.join(scope["WORK"], f"{base}_back_full.png")
        back = load(back_path).copy()
        back[..., 3] = np.where(gone, 0, back[..., 3])
        back[moved] = whole[moved]
        kept = (front[..., 3] >= 128) & own  # 奥の絵は口の全体（手前の絵の画素も持つ）
        back[kept] = front[kept]
        scope["save_rgba"](back_path, back)
        done.append((cell, int(gone.sum()), direction in ami_way_hooks.MOUTH_SEEN, int(moved.sum())))
        return path

    scope["render_cell"] = cut

    def check():
        print(f"[ami_way] 坑口の描き分け（絵, 透かした, 口が手前, 奥へ移した）: {done}")
        if len(done) != 8 or not all(gone and (moved or not faces) for _, gone, faces, moved in done):
            raise SystemExit(f"[ami_way] 坑口の躯体を分ける差し替えが当たらない: {done}")

    return check


# 坑口を通る車両の空間の半幅と高さ（m）。車庫の入口の寸法（site/spec/canal-monorail-depot.md の「入口」）と同じ
TUNNEL_CLEARANCE = {"tunnel": (4.0, 7.6), "monorail_tunnel": (3.0, 7.0), "road_tunnel": (7.5, 5.8)}


def road_profile(name, **extra):
    """手本の道路の描き分けに way.json の profile を重ねて、name で登録する。"""
    base = catalog.profile(SPEC["base"].removesuffix("_tunnel"))
    if base not in R.ROAD_PROFILES:
        raise SystemExit(f"[ami_way] AMI の道路に無い base: {SPEC['base']}")
    profile = dict(R.ROAD_PROFILES[base], sheet=name, prefix=name + "_")
    profile.update(extra, **SPEC.get("profile", {}))
    R.ROAD_PROFILES[name] = profile
    return profile


def round_curb_corners():
    """差し替え: 路面を組む build_road。縁石のある道路の路側線を外し、T 字・十字の角を舗装を角の側へ広げて丸める（pak256 #386）。
    AMI の歩道の角を丸める仕組み（RoadTile の corners → core の corner_piece）に角を渡す。半径はタイルの半幅 - 縁石の外の端（4.2m）。
    返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    scope = R.road_sheet.__globals__
    build = scope["build_road"]
    if "corners" not in inspect.signature(build).parameters:
        raise SystemExit("[ami_way] 角の差し替えが当たらない（AMI の build_road に corners が無い）")
    scope["build_road"], hits = ami_way_hooks.curb_road(build, scope["EDGE_LINE"], scope["TILE"] / 2)

    def check():
        # T 字は角が 2 つ、十字は 4 つ。どちらも描かれなければ、AMI の経路の組み方が変わった
        if not {2, 4} <= set(hits["corners"]):
            raise SystemExit("[ami_way] 角の差し替えが T 字・十字に当たらない（AMI の分岐の組み方が変わった）")
        if not hits["diag"]:
            raise SystemExit("[ami_way] 斜めの路側線を外せていない（AMI の斜めの組み方が変わった）")

    return check


def tunnel(name, profile):
    """坑口のシートを描く関数。profile は name で登録した坑口の中の way の描き分け。"""
    check = narrow_tunnel_floor()
    check_hood = cut_tunnel_hood(profile["spill"], TUNNEL_CLEARANCE[SPEC["kind"]])

    def draw():
        R.tunnel_sheet("track", profile=name, sheet=name, label=profile["label"], mat_skin=render.TRACK_WALL_SKIN)
        check()
        check_hood()

    return draw


def copy_track_profile(name, base_name):
    """下げ幅を足さずに、手本の線路の描き分けを写して name で登録する（モノレール。桁の基準面は AMI のまま）。"""
    base = catalog.profile(base_name)
    if base not in R.TRACK_PROFILES:
        raise SystemExit(f"[ami_way] AMI の線路に無い base: {base_name}")
    R.TRACK_PROFILES[name] = dict(R.TRACK_PROFILES[base], sheet=name, **SPEC.get("profile", {}))
    return R.TRACK_PROFILES[name]


def wayobj_profile(name, base_key, **extra):
    """架線の way-object のシートを描く描き分けを name で登録する。way のシートは書かず（wall_only）、wall_sheet の name だけを書く。
    作業ファイルの名前（sheet）は way の物と分ける。"""
    if base_key not in R.TRACK_PROFILES:
        raise SystemExit(f"[ami_way] AMI の線路に無い描き分け: {base_key}")
    profile = dict(R.TRACK_PROFILES[base_key], sheet=name + "_work", wall_sheet=name, wall_only=True, snow=False,
                   ex_switches=False)
    profile.update(extra, **SPEC.get("profile", {}))
    R.TRACK_PROFILES[name] = profile
    return profile


def shift_tram_poles():
    """差し替え: 路面軌道の架線の柱の位置を決める関数。AMI は直線の柱をタイルの中ほどに立てるので、道路の十字を軌道がまっすぐ
    通る所で、交差する道の中に立つ。直線の絵は 1 つで下の道路を見分けられないので、どの直線でも way.json の pole_shift（m）だけ
    軸に沿ってずらす（pak256 #331）。返す関数は、描いた後に呼んで、差し替えが両方の軸に当たったことを確かめる。"""
    scope = R.TRAM_CAT_DROPPER.shape.__globals__
    scope["_tram_supports"], hits = ami_way_hooks.shift_tram_poles(scope["_tram_supports"], SPEC["pole_shift"] / UNIT_M,
                                                                   scope["_VIEWER"])

    def check():
        if hits != {"x", "y"}:
            raise SystemExit("[ami_way] 架線の柱をずらす差し替えが直線に当たらない（AMI の柱の置き方が変わった）")
    return check


def snow_gate_top():
    """差し替え: 門型の柱の雪の絵の材質。梁の上面（上を向いた面）だけを白くする。AMI の描き分けのキー snow_skin（部品の名前 → 材質）に、
    門の部品 mono_pier の材質を渡す。材質は AMI の柱の写しなので、側面の色は夏と同じ。
    返す (snow_skin の項, 描いた後に呼ぶ確かめ)。"""
    scope = R.track_sheet.__globals__
    part = scope["monorail_gate_fills"]()[0][0]
    used = []

    def material():
        import bpy

        used.append(1)
        found = bpy.data.materials.get("pak256_gate_snow")
        if found:
            return found
        mat = part.material().copy()
        mat.name = "pak256_gate_snow"
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        color = nodes["Principled BSDF"].inputs["Base Color"]
        normal = nodes.new("ShaderNodeSeparateXYZ")
        links.new(nodes.new("ShaderNodeNewGeometry").outputs["Normal"], normal.inputs["Vector"])
        up = nodes.new("ShaderNodeMath")
        up.operation = "GREATER_THAN"
        up.inputs[1].default_value = 0.9
        links.new(normal.outputs["Z"], up.inputs[0])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        links.new(up.outputs[0], mix.inputs["Factor"])
        if color.is_linked:
            links.new(color.links[0].from_socket, mix.inputs[6])  # A（色）
        else:
            mix.inputs[6].default_value = color.default_value
        mix.inputs[7].default_value = (*scope["monorail_gate_fills"].__globals__["MONO_SNOW_RGB"], 1)  # B（色）
        links.new(mix.outputs[2], color)
        return mat

    def check():
        if part.name != "mono_pier" or not used:
            raise SystemExit("[ami_way] 門の梁の雪の差し替えが当たらない（AMI の門の部品の名前が変わったか、雪の材質を引かなくなった）")

    return {part.name: material}, check


def canal_bank():
    """差し替え: sheetlib の canal の canal_build。AMI に岸の道が無いので、笠石の外からタイルの端までの帯を、地面の高さに足す。
    返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    scope = R.canal_sheet.__globals__
    build = scope["canal_build"]
    done = []

    def with_bank(name, slope, snow, st=scope["ROAD_STYLE"], slope_name=None):
        obs = build(name, slope, snow, st, slope_name)
        mat = scope["make_material"](scope["_SNOW"] if snow else
                                     (lambda: scope["noisy_material"]("canal_bank", *BANK_RGB, scale=55, rough=0.95)), "canal_bank")
        bank = scope["_shell"]("canal_bank", name, 0.0, 0.0, BANK_T, mat, st["bank"] - st["coping"], None, st["pad"])
        if slope:
            scope["apply_slope"](bank, slope)
        if len(bank.data.polygons):  # 帯の幅が 0 だと面が無い
            done.append(name)
        return obs + [bank]

    scope["canal_build"] = with_bank

    def check():
        if not done:
            raise SystemExit("[ami_way] 運河の岸の道の差し替えが当たらない")

    return check


def way_specs():
    """踏切が交わる 2 つの道の [(名前, way.json の中身)]。"""
    found = []
    for rel in SPEC["ways"]:
        folder = os.path.normpath(os.path.join(os.path.dirname(HERE_SPEC), rel))
        with open(os.path.join(folder, "way.json"), encoding="utf-8") as f:
            found.append((os.path.basename(folder), json.load(f)))
    return found


def override(func, values):
    """差し替え: func のモジュールの定数。寸法のキーが無い物だけに使う。名前が無くなっていたら止める。"""
    scope = func.__globals__
    missing = [k for k in values if k not in scope]
    if missing:
        raise SystemExit(f"[ami_way] 踏切の定数の差し替えが当たらない: {' '.join(missing)}")
    scope.update({k: v(scope[k]) for k, v in values.items()})


# 踏切の部品の、寸法のキーが無い大きさ。標識と灯と遮断機の箱は AMI の 0.6 倍、運河の床は pak256 の道の幅に合わせる（m）
SIGN_SCALE = 0.6
ROAD_DECK_HALF_M, RAIL_DECK_HALF_M, RAILING_H_M = 9.6, 2.4, 1.2
DECK_MARGIN_M = 0.3  # 踏板が道路の舗装の外へ出る長さ（片側。m）


def crossing(name):
    """線路 × 道路の踏切。下地は道路のシート、レールは線路の way と同じ寸法・下げ幅。"""
    (road, _), (_, rail) = way_specs()
    override(R.crossing_sheet, {k: (lambda v: v * SIGN_SCALE) for k in ("SIGN_L", "SIGN_W", "LAMP_GAP", "LAMP_SIZE")})
    override(R.crossing_sheet, {k: (lambda v: tuple(x * SIGN_SCALE for x in v)) for k in ("LAMP_PLATE", "GATE_BOX")})
    override(R.crossing_sheet, {"_ASSEMBLIES": ami_way_hooks.right_hand})
    check = trim_deck(way_specs()[0][1]["dims"]["road.paved_half"] + DECK_MARGIN_M)
    datum = R.Datum(rail["drop"], 0)

    def draw():
        R.crossing_sheet(name, road + ".png", {"bed": datum, "rail": datum},
                         rail=(render.RAIL_IN, render.RAIL_OUT, render.RAIL_Z1))
        check()

    return draw


def trim_deck(half_m):
    """差し替え: 踏板とレールの頭・溝を作る _deck。AMI はタイルの端から端まで敷くので、道路の外の草の上に板が出る。
    線路の向きの長さを道路の舗装の端（half_m）までにする。外は下の線路の way の絵が見える。返す関数は当たったことを確かめる。"""
    scope = R.crossing_sheet.__globals__
    deck = scope["_deck"]
    done = []
    half = half_m / UNIT_M

    def trimmed(track_path, *args):
        obs = deck(track_path, *args)
        xs = [v.co.x for ob in obs for v in ob.data.vertices]
        ys = [v.co.y for ob in obs for v in ob.data.vertices]
        axis = 0 if max(xs) - min(xs) > max(ys) - min(ys) else 1
        for ob in obs:
            for v in ob.data.vertices:
                v.co[axis] = max(-half, min(half, v.co[axis]))
        done.append(axis)
        return obs

    scope["_deck"] = trimmed

    def check():
        if set(done) != {0, 1}:
            raise SystemExit("[ami_way] 踏板を道路の幅で切る差し替えが当たらない")

    return check


def canal_crossing(name):
    """運河の跳ね橋。waytype[0] が道路なら道路の床、線路なら線路の床。"""
    (way, spec), (canal, _) = way_specs()
    override(R.canal_crossing_sheet, {"ROAD_DECK_HALF": lambda v: ROAD_DECK_HALF_M / UNIT_M,
                                      "RAIL_DECK_HALF": lambda v: RAIL_DECK_HALF_M / UNIT_M,
                                      "RAILING_H": lambda v: RAILING_H_M / UNIT_M})
    if spec.get("kind") == "track":
        datum = R.Datum(spec["drop"], 0)
        return lambda: R.canal_crossing_sheet(name, canal + ".png", "rail", datums={"bed": datum, "rail": datum},
                                              rail=(render.RAIL_IN, render.RAIL_OUT, render.RAIL_Z1))
    return lambda: R.canal_crossing_sheet(name, canal + ".png", "road", road_sheet=way + ".png")


def target(name):
    """name のシートを描く関数。"""
    kind = SPEC.get("kind", "road")
    if kind == "crossing":
        return crossing(name)
    if kind == "canal_crossing":
        return canal_crossing(name)
    if kind == "road":
        if road_profile(name).get("road_curb"):  # キーの綴り違いは、road_sheet の中の check_profile_keys が止める
            check = round_curb_corners()
            return lambda: (R.road_sheet(name), check())
        return lambda: R.road_sheet(name)
    if kind == "road_elevated":
        road_profile(name, front_row=4)
        return lambda: R.road_sheet(name)
    if kind == "road_bridge":
        road_profile(name)
        return lambda: R.road_sheet(name)
    if kind == "road_tunnel":
        profile = road_profile(name)
        # 坑口の中の床の box は道路の坑口には無い（床の差し替えは線路だけ）。AMI の道路の坑口は spill が 0
        check_hood = cut_tunnel_hood(0, TUNNEL_CLEARANCE[kind], road=True)

        def draw_road_tunnel():
            R.tunnel_sheet("expressway", sheet=name, road_profile=profile)
            check_hood()

        return draw_road_tunnel
    if kind == "road_pier":
        # AMI の道路の橋脚（render.py の ami_pier_road）と同じ位置・持ち分で、柱の太さだけ替える
        across = SPEC["pier_box"][0]
        return lambda: R.pier_sheet(name, R.FLAT, label="P", across=across / UNIT_M, anchor=R.ROAD_CY, cy=R.ROAD_CY,
                                    top_drop=R.ROAD_BASE_DROP, diag_k=R.DIAG_EDGE, style="road",
                                    mat_skin=render.ROAD_MAT_SKIN)
    if kind == "track":
        track_profile(name)
        return lambda: R.track_sheet(name)
    if kind == "elevated":
        track_profile(name, front_row=4)
        return lambda: R.track_sheet(name)
    if kind == "bridge":
        track_profile(name)
        return lambda: R.track_sheet(name)
    if kind == "tunnel":
        profile = track_profile(name, base_name=SPEC["base"].removesuffix("_tunnel"))  # 坑口の中の線路は地上の描き分け
        return tunnel(name, profile)
    if kind == "pier":
        across = SPEC["pier_box"][0]  # 沿う向きの長さは寸法のキー pier.along
        return lambda: R.pier_sheet(name, lowered(), label="P", across=across / UNIT_M, mat_skin=render.TRACK_PIER_SKIN)
    if kind == "canal":
        check = canal_bank()

        def draw_canal():
            R.canal_sheet(name, label=render.CANAL_LABEL)
            check()

        return draw_canal
    if kind in ("monorail", "monorail_elevated"):
        profile = copy_track_profile(name, SPEC["base"])
        if profile.get("mono_gate"):
            skin, check = snow_gate_top()
            profile["snow_skin"] = dict(profile.get("snow_skin", {}), **skin)
            return lambda: (R.track_sheet(name), check())
        return lambda: R.track_sheet(name)
    if kind == "tram":
        # 路面軌道は道路の路面と同じ高さに描くので、下げない（AMI の基準面のまま）
        copy_track_profile(name, SPEC["base"])["ex_switches"] = False
        return lambda: R.track_sheet(name)
    if kind == "tram_catenary":
        wayobj_profile(name, catalog.profile("ami_tram") + "_catenary")
        check = shift_tram_poles()
        return lambda: (R.track_sheet(name), check())
    if kind == "catenary":
        # 壁の無い線路の架線: 片側の柱（AMI の描き分けのキー cat_mast）。線路と同じ下げ幅で描くので、dims の高さにはレールの頭の下げ幅を足した値を書く（docs/layout.md）
        base = R.TRACK_PROFILES[catalog.profile("ami_rail_ballast")]
        wayobj_profile(name, catalog.profile("ami_rail_ballast"), datums=lowered(), groups=base["groups"] + ("catenary",),
                       cat_mast=True, wall_label="E")
        return lambda: R.track_sheet(name)
    if kind == "monorail_tunnel":
        profile = copy_track_profile(name, SPEC["base"].removesuffix("_tunnel"))
        return tunnel(name, profile)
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

    kind = SPEC["base"].removeprefix("ami_").removesuffix("_depot")  # 戸口の寸法は dims の depot.<種類>.door_w・door_h
    return lambda: R.depot_sheet(R.sheet_path(name + ".png"), kind, R.WORK, way)


def main():
    name = sys.argv[sys.argv.index("--") + 1]
    draw = target(name)
    R.run_targets({name: draw}, [name])


main()
