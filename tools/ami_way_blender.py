"""Blender の中で、AMI のファイルを直さずに pak256 の道・橋・車庫のシートを 1 枚描く（tools/ami_way.py が起動する）。MIT License。

    blender -b --factory-startup --python-exit-code 1 --python tools/ami_way_blender.py -- <対象の名前>

今の場所（cwd）が出力先になる（sheetlib が src256/・work256/ を cwd の下に作る）。
環境変数 AMI_ADDON は AMI の addons/ami、PAK256_WAY_SPEC は way.json、SHEET_PAK_SIZE は 256。
描き分けの種類は way.json の kind（road・track・elevated・bridge・tunnel・depot・canal・monorail・monorail_elevated・monorail_tunnel・
road_elevated・road_bridge・road_tunnel・tram・tram_catenary・catenary・crossing・canal_crossing・rail_crossing）。
way.json の dims と橋の pier_box は、cwd の dims.json に書いて SHEET_DIMS で渡す（寸法は import render で決まるので、その前）。
AMI の render.py は読み込むだけなら描かないので、手本の描き分けを写し、名前と way.json の指定だけを差し替えて描く。

AMI の中の表を差し替える所には「差し替え:」と書く（判断 96。docs/layout.md の「自前のインフラ」）。
pak256 だけに要る差し替えはここに置いたままにし、AMI に口は足してもらわない（docs/records/2026-12-09_ami-hooks.md）。
"""
import dataclasses
import inspect
import json
import math
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way_deck  # noqa: E402  高架・橋・坑口の部品（#953）
import ami_way_hooks  # noqa: E402

HERE_SPEC = os.environ["PAK256_WAY_SPEC"]
sys.path.insert(0, os.path.join(os.environ["AMI_ADDON"], "blender"))
with open(HERE_SPEC, encoding="utf-8") as f:
    SPEC = json.load(f)
ami_way_hooks.pass_dims(SPEC, HERE_SPEC, os.getcwd(), os.environ)
import render  # noqa: E402  AMI の描き分けの登録（__main__ でないので、何も描かない）
from sheet_dims import UNIT_M  # noqa: E402  AMI の描く道具の 1 単位（m）

R, catalog = render.R, render.catalog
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
    options = dict(SPEC.get("profile", {}))
    rail_only = options.pop("rail_only", False)
    wear_clamp = options.pop("wear_clamp", False)
    wear_cap = options.pop("wear_cap", False)
    profile.update(extra, **options)
    if wear_clamp:  # 軌間が狭いと、汚れの帯（さびの茶色）の内側の端 u0（RAIL_IN − 定数。AMI の単位）が負になり、帯が裏返って描かれない。0 に寄せる（#633）
        replace = dict(profile.get("replace") or {})
        for i, (part, (u0, u1), *_) in enumerate(R.TRACK_WEAR):
            if part in ("rust0", "rust1") and u0 < 0 and part in replace:
                strip = R._wear_strip_shape(0.0, u1, R.BALLAST_H + 0.0015 * (i + 1), 0.001)
                replace[part] = dataclasses.replace(replace[part], shape=render._lifted(strip, render.EMBED_TOP - R.BALLAST_H))
        profile["replace"] = replace
    if wear_cap:  # 軌間が広いと、汚れの帯（さびの茶色）の外側の端 u1（RAIL_OUT + 定数）がまくらぎの端（半長）を越え、道床の砕石の上まで茶色が広がる。まくらぎの端で止める（#654）
        replace = dict(profile.get("replace") or {})
        for i, (part, (u0, u1), *_) in enumerate(R.TRACK_WEAR):
            if part in ("rust0", "rust1") and u1 > R.SLEEPER_LEN / 2 and part in replace:
                strip = R._wear_strip_shape(max(u0, 0.0), R.SLEEPER_LEN / 2, R.BALLAST_H + 0.0015 * (i + 1), 0.001)
                replace[part] = dataclasses.replace(replace[part], shape=render._lifted(strip, render.EMBED_TOP - R.BALLAST_H))
        profile["replace"] = replace
    if rail_only:  # 道床・まくらぎ・汚れの帯を描かず、レールだけの絵にする（下の別の軌間の道に重ねる試し。#633）
        gone = ("ballast", "sleeper", "sleeper_rust", "oil", "rust0", "rust1")
        replace = dict(profile.get("replace") or {})
        for part in gone:
            replace[part] = dataclasses.replace(replace.get(part) or next(p for p in R.TRACK_PARTS + R.TRACK_EXTRAS if p.name == part),
                                                shape=lambda path, k: None)
        profile["replace"] = replace
        profile["parts"] = tuple(p for p in profile.get("parts", ()) if p.name != "ballast_fill")
    if SPEC.get("weathering"):
        profile["skin"] = dict(profile.get("skin") or {}, **track_weathering(SPEC["weathering"]))
    R.TRACK_PROFILES[name] = profile
    return profile


def track_weathering(setting):
    """差し替え: 線路の色と汚れの濃さ（way.json の weathering。#340）。どのキーも AMI の色に対する倍率で、1 が AMI のまま。
    rust・oil は帯の色を道床の色から離す倍率、ballast・sleeper・rail は砕石・まくらぎ・レールの側面の色の明るさ。
    夏の絵の材質だけを部品の名前で差し替える（雪の絵は snow_skin のまま）。色の作りは AMI の render.py と同じ。"""
    if set(setting) - {"rust", "oil", "ballast", "sleeper", "rail"} or any(
            isinstance(k, bool) or not isinstance(k, (int, float)) or not 0 <= k <= 3 for k in setting.values()):
        raise SystemExit(f"[ami_way] weathering の指定が違う: {setting}")

    def times(color, k):
        return tuple(min(1.0, x * k) for x in color)

    def noise(part, lo, hi, scale):
        return R.track_noise(f"pak256_track_{part}", lo, hi, scale)

    skin = {}
    if "rust" in setting or "oil" in setting:
        for part, _, (lo, hi), t, _ in R.TRACK_WEAR:
            key = part.rstrip("01")
            if key not in setting:
                continue
            t = render.WEAR_T.get(part, t)
            away = render.WEAR_K[part] * setting[key]
            skin[part] = noise(part, *(render._away(R._mix(R._BALLAST_RGB, c, t), away) for c in (lo, hi)), 3.0)
    if "ballast" in setting:
        stone = noise("ballast", *(times(render._stone(c), setting["ballast"])
                                   for c in (render.BALLAST_STONE_LO, render.BALLAST_STONE_HI)), render.BALLAST_GRAIN)
        skin.update(ballast=stone, ballast_fill=stone)
    if "sleeper" in setting:
        k = setting["sleeper"]
        skin["sleeper"] = noise("sleeper", *(times(c, k) for c in render.SLEEPER_RGB), 5.0)
        skin["sleeper_rust"] = noise("sleeper_rust", times(R._mix(R._SLEEPER_RGB, R._RUST_LO, 0.45), k),
                                     times(R._mix(R._SLEEPER_RGB, R._RUST_HI, 0.30), k), 4.0)
    if "rail" in setting:
        side = ("pak256_rail_side", times(render.RAIL_SIDE_RGB, setting["rail"])) + tuple(render._rail_mat[2:])
        skin.update(railL=side, railR=side)
    return skin


def tram_weathering(setting):
    """差し替え: 路面軌道の色と汚れの濃さ（way.json の weathering。#340）。どのキーも AMI の色に対する倍率で、1 が AMI のまま。
    bed・edge・rail は床（T字のすき間埋めと、さびの帯の下地を含む）・縁の帯・レールの頭の明るさ、rust はさびの帯の寄せ具合の倍率。
    色の作りは AMI の sheetlib/tram_parts.py と同じ。"""
    if set(setting) - {"rust", "bed", "edge", "rail"} or any(
            isinstance(k, bool) or not isinstance(k, (int, float)) or not 0 <= k <= 3 for k in setting.values()):
        raise SystemExit(f"[ami_way] weathering の指定が違う: {setting}")
    parts = sys.modules.get(R.track_sheet.__module__.rsplit(".", 1)[0] + ".tram_parts")
    if parts is None or not hasattr(parts, "TRAM_WEAR"):
        raise SystemExit("[ami_way] 路面軌道の weathering の差し替えが当たらない: sheetlib の tram_parts")

    def times(color, k):
        return tuple(min(1.0, x * k) for x in color)

    def noise(part, lo, hi, scale):
        return R.track_noise(f"pak256_tram_{part}", lo, hi, scale)

    bed = setting.get("bed", 1)
    skin = {}
    if "bed" in setting:
        stone = noise("bed", times(parts.TRAM_BED_LO, bed), times(parts.TRAM_BED_HI, bed), parts.TRAM_BED_GRAIN)
        skin.update(tram_bed=stone, tram_gore=stone)
    if "bed" in setting or "rust" in setting:
        base = times(parts.TRAM_BED_RGB, bed)
        for part, _, t in parts.TRAM_WEAR:
            t = min(1.0, t * setting.get("rust", 1))
            skin[part] = noise(part, R._mix(base, parts._RUST_LO, t), R._mix(base, parts._RUST_HI, t), 3.0)
    if "edge" in setting:
        skin["tram_edge"] = ("pak256_tram_edge", times(parts.TRAM_EDGE_RGB, setting["edge"])) + tuple(parts._M_TRAM_EDGE[2:])
    if "rail" in setting:
        head = ("pak256_tram_rail", times(parts._M_TRAM_RAIL[1], setting["rail"])) + tuple(parts._M_TRAM_RAIL[2:])
        skin.update(railL=head, railR=head)
    return skin


def weathering_factors(setting, keys):
    """way.json の weathering が keys の中の 0〜3 の倍率だけかを確かめる。"""
    if set(setting) - set(keys) or any(
            isinstance(k, bool) or not isinstance(k, (int, float)) or not 0 <= k <= 3 for k in setting.values()):
        raise SystemExit(f"[ami_way] weathering の指定が違う: {setting}")
    return setting


def canal_weathering(setting):
    """差し替え: 運河の色（way.json の weathering。#340）。water・wall・coping・bank は水面・護岸の壁・笠石・岸の道の明るさの倍率。
    笠石と岸の道の雪の色は変えない。材質の名前は AMI の物と分ける（AMI の材質は名前で使い回される）。"""
    weathering_factors(setting, ("water", "wall", "coping", "bank"))
    scope = R.canal_sheet.__globals__

    def darker(name, lo, hi, scale, rough, k):
        lo, hi = (tuple(min(1.0, x * k) for x in c) for c in (lo, hi))
        return lambda: scope["noisy_material"](f"pak256_{name}", lo, hi, scale=scale, rough=rough)

    for key, constant, lo, hi, scale, rough in (("water", "_M_WATER", "WATER_LO", "WATER_HI", 30, 0.35),
                                                 ("wall", "_M_WALL", "WALL_LO", "WALL_HI", 55, 0.9),
                                                 ("coping", "_M_COPING", "COPING_LO", "COPING_HI", 55, 0.85)):
        if key in setting:
            override(R.canal_sheet, {constant: lambda v: darker(key, scope[lo], scope[hi], scale, rough, setting[key])})


def crossing_weathering(func, setting, keys):
    """差し替え: 踏切の部品の色（way.json の weathering。#340）。keys は {キー: (部品の定数, …)}。どのキーも AMI の色に対する倍率で、
    雪の材質は変えない。材質の名前は AMI の物と分ける。"""
    weathering_factors(setting, keys)
    for key, k in setting.items():
        override(func, {constant: lambda v, k=k: (f"pak256_{v[0]}", tuple(min(1.0, x * k) for x in v[1]), *v[2:])
                        for constant in keys[key]})


MONO_FILLS = []  # 高架のモノレールの門に足す部品（名前, 材質, 形）。monorail_parts が入れ、mono_gate_edges が門ごとに作る


def monorail_parts(profile, setting):
    """差し替え: モノレールの桁と門を、pak256 の部品と材質にする（tools/ami_way_mono.py。#942）。返すのは門に足す部品。
    setting は way.json の weathering（#340）: beam は桁、pier は高架の柱の明るさの倍率。雪の走行面の色は変えない。"""
    import ami_way_mono

    weathering_factors(setting, ("beam", "pier"))

    parts = sys.modules.get(R.track_sheet.__module__.rsplit(".", 1)[0] + ".monorail_parts")
    names = ("MONO_BEAM_W", "MONO_BEAM_TOP", "MONO_ELEV_BEAM_D", "MONO_GATE_POST", "MONO_GATE_BEAM_BOT", "_gate_geometry", "_M_MONO_PIER")
    if parts is None or not all(hasattr(parts, n) for n in names):
        raise SystemExit("[ami_way] モノレールの部品の差し替えが当たらない: sheetlib の monorail_parts")
    mono = ami_way_mono.Mono(parts, SPEC["kind"] == "monorail_elevated", setting.get("beam", 1), setting.get("pier", 1))
    mono.apply(profile)
    return mono.gate_fills()


# 坑口を通る車両の空間の半幅と高さ（m）。車庫の入口の寸法（site/spec/canal-monorail-depot.md の「入口」）と同じ。
# 道路の半幅だけは街どうしの道路の舗装の端 8.8 にする（追い越される車の外の端 8.73 が手前の絵に隠れないように。#438）
TUNNEL_CLEARANCE = {"tunnel": (4.0, 7.6), "monorail_tunnel": (3.0, 7.0), "road_tunnel": (8.8, 5.8)}


def tunnel_split(kind):
    """tunnel_sheet に渡す、坑口の奥と手前の分け方。車両の通る空間は描く道具の単位で渡す。slope_cut は躯体を坂の面で切る。"""
    return {"clearance": tuple(v / UNIT_M for v in TUNNEL_CLEARANCE[kind]), "slope_cut": True}


# 車止めの高さの倍率。pak256 の軌間 1.5m ÷ AMI の軌間 約 2.53m（レールの中心の間）≒ 0.59（判断 202、pak256 #437）。
# 横の寸法は dims の rail.buffer_* で同じ比に縮めてある。縦は寸法のキーが無いので、部品の形を包んで縮める
BUFFER_Z_SCALE = 0.59


def lower_buffers(profile):
    """差し替え: 車止めの部品（AMI の TRACK_EXTRAS の group "buffer"）の高さを、レールの頭（RAIL_Z1）を基準に縮める。
    返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。車止めを描かない描き分けでは何もしない。"""
    if "buffer" not in profile["groups"]:
        return lambda: None
    parts = [p for p in R.TRACK_EXTRAS if p.group == "buffer"]
    hits = set()

    def lowered_part(part):
        shape = ami_way_hooks.scale_height(part.shape, render.RAIL_Z1, BUFFER_Z_SCALE)

        def counted(path, k):
            hits.add(part.name)
            return shape(path, k)

        return dataclasses.replace(part, shape=counted)

    profile["replace"] = dict(profile.get("replace") or {}, **{p.name: lowered_part(p) for p in parts})

    def check():
        if not parts or hits != {p.name for p in parts}:
            raise SystemExit("[ami_way] 車止めの高さを縮める差し替えが当たらない（AMI の車止めの部品が変わった）: "
                             f"部品 {sorted(p.name for p in parts)}・当たり {sorted(hits)}")

    return check


def tunnel_snow():
    """差し替え: 坑口の雪の絵（pak256 #445、判断 215）。口の中の道は雪の気候でも夏の絵にし（中の升の道は本体が雪にしないのに合わせる）、
    躯体の上向きの面（屋根）は車庫の屋根の雪の材質にする。AMI の tunnel_sheet は道の雪だけを描くので、描くあいだの呼び先を
    sheetlib の中で差し替える。返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    import bpy
    scope = R.tunnel_sheet.__globals__
    depot_scope = R.depot_sheet.__globals__
    build, track_skin, render_cell = scope["build_road"], scope["track_profile_skin"], scope["render_cell"]
    roads, roofs = [], []

    def summer_road(*args, **kw):
        if kw.get("skin"):
            kw["skin"] = None
            kw["groups"] = tuple(g for g in kw["groups"] if g not in scope["ROAD_SNOW_GROUPS"])
            roads.append(1)
        return build(*args, **kw)

    def summer_track(prof, groups, snow=False):
        if snow:
            roads.append(1)
        return track_skin(prof, groups, snow=False)

    def snow_roof(cell, *args, **kw):
        hood = bpy.data.objects.get("hood")
        if hood is not None and "_snow_" in cell:
            mats = hood.data.materials
            if not any(m.name.startswith("depot_roof_snow") for m in mats):
                mats.append(depot_scope["_depot_mat"](depot_scope["_M_DEPOT_ROOF_SNOW"]))
            index = next(i for i, m in enumerate(mats) if m.name.startswith("depot_roof_snow"))
            for face in hood.data.polygons:
                if face.normal.z > 0.3:
                    face.material_index = index
                    roofs.append(1)
        return render_cell(cell, *args, **kw)

    scope.update(build_road=summer_road, track_profile_skin=summer_track, render_cell=snow_roof)

    def check():
        if not (roads and roofs):
            raise SystemExit("[ami_way] 坑口の雪の差し替えが当たらない（AMI の tunnel_sheet の呼び方が変わった）")

    return check


def tunnel_mouth_walls():
    """差し替え: 手前を向く坑口（n・w）の奥の絵を描くときは、穴の中の暗い壁（AMI の物 "dark"）をカメラに写さない（影は残る。
    pak256 #457）。暗い壁の下の端は、床とまじった暗い画素になる。そこは躯体の内側の壁の下の端でもあるが、躯体の側は半分より
    薄い画素を AMI の _split_portal が奥の絵に写さないので、n の口に 1 画素おきの点の線が残る（w は口の縦の辺に薄い線）。この
    2 つの向きの穴の中は躯体の内側の壁が見えるので、暗い壁は要らない。返す関数は、描いた後に呼んで、差し替えが 2 つの向き ×
    夏・雪に当たったことを確かめる。"""
    import bpy
    scope = R.tunnel_sheet.__globals__
    render_cell = scope["render_cell"]
    hits = set()

    def without_dark(cell, *args, **kw):
        if cell.endswith(("_n_back", "_w_back")):
            dark = bpy.data.objects.get("dark")
            if dark is not None:
                dark.visible_camera = False
                hits.add(cell)
        return render_cell(cell, *args, **kw)

    scope["render_cell"] = without_dark

    def check():
        if len(hits) != 4:
            raise SystemExit("[ami_way] 坑口の暗い壁を外す差し替えが当たらない（AMI の tunnel_sheet の呼び方が変わった）: "
                             f"{sorted(hits)}")

    return check


# 口 x（口の面が南東を向く "w"）の穴の中の明るさ。内側の壁が口の面の約 0.6 倍になる値（口 y の面と穴の中の比。判断 230、
# pak256 #465。規格は site/spec/elevated.md の「共通の決まり」）。床にも同じ倍率を掛ける（床は元が明るいので面の約 0.9 倍）。
# 値は線形の光の倍率で、画面の明るさ（sRGB）では元の約 0.6 倍になる
TUNNEL_INSIDE_LIGHT = 0.36


def tunnel_inside(road=False):
    """差し替え: 口 x の穴の中（躯体の内側の壁と、穴の幅の床）を暗くする（pak256 #465）。内側の壁の影は口の面とほぼ同じ明るさで、
    穴の右の柱と上の縁が見えず、手前の地面（草）が穴の中にかぶって見えた。穴の幅の外の床（口の下の端の 1 列）と、way の絵は
    変えない。道路の口（road）は穴の半幅が違い、床の板は無い（舗装が床）ので、壁だけを暗くする。返す関数は、描いた後に呼んで、
    差し替えが躯体（と、道路でなければ床）× 夏・雪に当たったことを確かめる。"""
    import bmesh
    import bpy
    from mathutils import Vector
    scope = R.tunnel_sheet.__globals__
    render_cell = scope["render_cell"]
    bore_w = scope["TUNNEL_EXPWY_BORE"] if road else scope["TUNNEL_BORE"][0]
    # 床は穴より約 1 画素ぶん広く暗くする。穴の幅ちょうどだと、壁の下の端の半透明の画素に穴の外の明るい床が残り、斜めの線になる
    floor_w = bore_w + 0.1
    walls, floors = set(), set()

    def darkened(ob):
        """ob の 1 つ目の材質を暗くした写しを ob に足して、その番号を返す。"""
        mats = ob.data.materials
        for i, m in enumerate(mats):
            if m.name.startswith("tunnel_inside"):
                return i
        mat = mats[0].copy()
        mat.name = "tunnel_inside"
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        lit = out.inputs["Surface"].links[0].from_socket
        black = nodes.new("ShaderNodeEmission")
        black.inputs["Strength"].default_value = 0.0
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = TUNNEL_INSIDE_LIGHT
        links.new(black.outputs[0], mix.inputs[1])
        links.new(lit, mix.inputs[2])
        links.new(mix.outputs[0], out.inputs["Surface"])
        mats.append(mat)
        return len(mats) - 1

    def paint(ob, pick):
        """pick(面の中心, 法線)（どちらも世界の座標）に当たる面を暗い材質にして、当たった数を返す。"""
        world = ob.matrix_world
        turn = world.to_3x3().inverted().transposed()
        found = [p for p in ob.data.polygons if pick(world @ p.center, (turn @ p.normal).normalized())]
        if found:
            index = darkened(ob)
            for p in found:
                p.material_index = index
        return len(found)

    def split_floor(ob):
        """床の板を、暗くする幅の両側の端（y = ±floor_w）で切る。"""
        inv = ob.matrix_world.inverted()
        mesh = bmesh.new()
        mesh.from_mesh(ob.data)
        for side in (-floor_w, floor_w):
            bmesh.ops.bisect_plane(mesh, geom=mesh.verts[:] + mesh.edges[:] + mesh.faces[:],
                                   plane_co=inv @ Vector((0.0, side, 0.0)),
                                   plane_no=(ob.matrix_world.to_3x3().transposed() @ Vector((0.0, 1.0, 0.0))).normalized())
        mesh.to_mesh(ob.data)
        mesh.free()

    def inside(cell, *args, **kw):
        if "_w_" in cell:
            hood, floor = bpy.data.objects.get("hood"), bpy.data.objects.get("floor")
            if hood is not None and paint(hood, lambda c, n: abs(abs(c.y) - bore_w) < 0.02 and abs(n.y) > 0.9):
                walls.add("_snow_" in cell)
            if floor is not None and cell.endswith("_w_back"):
                split_floor(floor)
                if paint(floor, lambda c, n: abs(c.y) < floor_w and n.z > 0.9):
                    floors.add("_snow_" in cell)
        return render_cell(cell, *args, **kw)

    scope["render_cell"] = inside

    def check():
        if not (len(walls) == 2 and len(floors) == (0 if road else 2)):
            raise SystemExit("[ami_way] 口の穴の中を暗くする差し替えが当たらない（AMI の tunnel_sheet の形か呼び方が変わった）: "
                             f"壁 {sorted(walls)}・床 {sorted(floors)}")

    return check


def road_profile(name, **extra):
    """手本の道路の描き分けに way.json の profile を重ねて、name で登録する。"""
    base = catalog.profile(SPEC["base"].removesuffix("_tunnel"))
    if base not in R.ROAD_PROFILES:
        raise SystemExit(f"[ami_way] AMI の道路に無い base: {SPEC['base']}")
    profile = dict(R.ROAD_PROFILES[base], sheet=name, prefix=name + "_")
    options = dict(SPEC.get("profile", {}))
    rail_only = options.pop("rail_only", False)
    profile.update(extra, **options)
    if rail_only:  # 道床・まくらぎ・汚れの帯を描かず、レールだけの絵にする（下の別の軌間の道に重ねる試し。#633）
        gone = ("ballast", "sleeper", "sleeper_rust", "oil", "rust0", "rust1")
        replace = dict(profile.get("replace") or {})
        for part in gone:
            replace[part] = dataclasses.replace(replace.get(part) or next(p for p in R.TRACK_PARTS + R.TRACK_EXTRAS if p.name == part),
                                                shape=lambda path, k: None)
        profile["replace"] = replace
        profile["parts"] = tuple(p for p in profile.get("parts", ()) if p.name != "ballast_fill")
    if SPEC.get("weathering"):
        profile["skin"] = road_weathering(profile.get("skin") or {}, SPEC["weathering"])
    R.ROAD_PROFILES[name] = profile
    return profile


def road_weathering(skin, setting):
    """差し替え: 路面の肌と汚れ（way.json の weathering。#340）。asphalt は AMI の路面の色（"street"・"trunk"）に替え、
    rut は "all"（今のまま）・"wide"（いちばん狭い層を抜く）・"none"、oil は真偽。抜く部品は路面と同じ材質にする
    （模様は物の座標で決まるので、路面に溶けて見えない）。"""
    unknown = set(setting) - {"asphalt", "rut", "oil", "rut_k", "oil_k"}
    rut, oil, asphalt = setting.get("rut", "all"), setting.get("oil", True), setting.get("asphalt")
    shades = [setting[key] for key in ("rut_k", "oil_k") if key in setting]
    if (unknown or rut not in ("all", "wide", "none") or asphalt not in (None, "street", "trunk") or not isinstance(oil, bool)
            or any(not isinstance(k, (int, float)) or not 0 < k < 2 for k in shades) or (shades and not asphalt)):
        raise SystemExit(f"[ami_way] weathering の指定が違う: {setting}")
    shade = {}
    if asphalt:
        rgb = {"street": R.STREET_ASPHALT, "trunk": render.TRUNK_ASPHALT}[asphalt]
        skin = render._road_asphalt_skin(asphalt, rgb, 0.0)
        # わだち・油の帯の色: 路面の色を k 倍にした同じ模様（1 より小さいと暗い）。わだちは広い層ほど路面に近づける
        # noisy_material は名前で材質を使い回すので、色の違う帯は別の名前にする。色の作りは render._road_asphalt_skin と同じ
        def times(part, k):
            lifted = tuple(tuple(x * k * render.ROAD_ASPHALT_LIFT[asphalt] for x in c) for c in rgb)
            mean = [(a + b) / 2 for a, b in zip(*lifted)]
            away = tuple(tuple(max(0.0, m + render.ROAD_ASPHALT_AWAY * (x - m)) for x, m in zip(c, mean)) for c in lifted)
            return lambda: R.noisy_material(f"pak256_road_{part}", *away, scale=60, rough=0.9, spec=0.0,
                                            ramp=render.ROAD_ASPHALT_RAMP)

        if "rut_k" in setting:
            shade.update({f"wear{i}": times(f"wear{i}", 1 - (1 - setting["rut_k"]) * w) for i, w in enumerate((0.4, 0.7, 1.0))})
        if "oil_k" in setting:
            shade["oil"] = times("oil", setting["oil_k"])
    skin = dict(skin, **shade)
    if "asphalt" not in skin:
        raise SystemExit("[ami_way] weathering の差し替えが当たらない（手本の描き分けに路面の材質が無い）")
    drop = {"all": (), "wide": ("wear2",), "none": ("wear0", "wear1", "wear2")}[rut] + (() if oil else ("oil",))
    skin.update({part: skin["asphalt"] for part in drop})
    return skin


def deck_curb():
    """差し替え: 高架・橋の道路の床に、舗装の端の縁石と歩道を描く（pak256 #423。規格は site/spec/elevated.md の「断面」: 縁石 8.8〜9.0、
    縁石の外 9.0〜12.0 が歩道）。AMI の paved_edge・road_curb は壁の無い地上の道路だけで、壁のある描き分け（高架・橋）の
    profile に書くと road_sheet が止めるので、描き分けには書かず、sheetlib の build_road を包んで、組み立てるときだけ足す。
    舗装の外は削られ、床の基盤の板が歩道に見える。返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    scope = R.road_sheet.__globals__
    build = scope["build_road"]
    done = []

    state = {"snow": False}

    def with_curb(*args, **kw):
        prof = kw.get("prof")
        # 雪の絵かどうか: AMI の雪の描き分けは skin に縁石（curb）の雪の材質を持つ
        state["snow"] = "curb" in (kw.get("skin") or {})
        if prof is not None:
            kw["prof"] = dict(prof, paved_edge=True, road_curb=True, edge_line=False)
            done.append(1)
        return build(*args, **kw)

    scope["build_road"] = with_curb
    # AMI の assemble は舗装の端より外を、壁を含む全部の部品から削る。壁（欄干。床の端 12.0）は残し、舗装と縁石だけを削る
    inner = scope["assemble"].__globals__
    trim = inner["_trim_outside"]
    def keep_walls(obs, tile, w):
        trimmed.append(1)
        return [ob for ob in obs if ob.get("tall")] + trim([ob for ob in obs if not ob.get("tall")], tile, w)

    trimmed = []
    inner["_trim_outside"] = keep_walls

    # 縁石の外の歩道に見えるのは床の基盤。歩道の面は、色を地上の歩道（本体の Sidewalk の地面）に、高さを路面と同じに合わせる（桁は変えない）。
    # 高さ: AMI は基盤の上面を ROAD_BASE_DROP だけ路面より下げる（路面の板と重ならないため）。規格は歩道の面を路面と同じ高さとするので、
    # 下がる量を DECK_BASE_DROP まで縮める（桁の下げ量は変えない）
    make_base = scope["build_base"]
    raise_by = scope["ROAD_BASE_DROP"] - DECK_BASE_DROP

    based = []

    def snow_base(walls, paths, k, datum, slope, div, mat, *rest, **kw):
        if kw.get("name") == "elev_body":
            return make_base(walls, paths, k, datum, slope, div, mat, *rest, **kw)
        based.append(1)
        base =make_base(walls, paths, k, datum, slope, div, SIDEWALK_SNOW if state["snow"] else SIDEWALK_SUMMER, *rest, **kw)
        for v in base.data.vertices:  # このあと AMI が ROAD_BASE_DROP だけ下げる
            v.co.z += raise_by
        return base

    scope["build_base"] = snow_base

    def check():
        if not (done and trimmed and based):
            raise SystemExit("[ami_way] 床の縁石の差し替えが当たらない（AMI の build_road・_trim_outside・build_base の呼び方が変わった）")

    return check


def open_switch_mouths():
    """差し替え: 高架の道路の切り替わった絵（分岐の 1・2）の枝の口の壁を開ける（pak256 #557）。AMI の定数や関数では直せないので、
    _road_sheet のソースの 1 行を書き換えて組み直す（ami_way_hooks.open_switch_mouths。当たらなければ止める）。"""
    scope = R.road_sheet.__globals__
    original = scope["_road_sheet"]
    try:
        source = ami_way_hooks.open_switch_mouths(inspect.getsource(original))
    except ValueError as e:
        raise SystemExit(f"[ami_way] {e}")
    source = "\n" * (original.__code__.co_firstlineno - 1) + source  # 例外の行番号を sheetlib.py とそろえる
    exec(compile(source, original.__code__.co_filename, "exec"), scope)


def switch_bed_on_rails():
    """差し替え: 線路の切り替わった絵の、レールの無い道床を描かない（pak256 #558）。AMI の _track_sheet のソースの 1 行を書き換えて
    組み直す（ami_way_hooks.switch_bed_on_rails。当たらなければ止める）。"""
    parts = sys.modules.get(R.track_sheet.__module__.rsplit(".", 1)[0] + ".tram_parts")
    missing = ami_way_hooks.missing_tram_parts(inspect.getsource(parts)) if parts else ["tram_parts"]
    if missing:
        raise SystemExit(f"[ami_way] 切り替わった絵の道床の差し替えが当たらない: AMI に {missing} が無い")
    scope = R.track_sheet.__globals__
    original = scope["_track_sheet"]
    try:
        source = ami_way_hooks.switch_bed_on_rails(inspect.getsource(original))
    except ValueError as e:
        raise SystemExit(f"[ami_way] {e}")
    source = "\n" * (original.__code__.co_firstlineno - 1) + source  # 例外の行番号を sheetlib.py とそろえる
    exec(compile(source, original.__code__.co_filename, "exec"), scope)


def tunnel(name, profile, mask=lambda draw: draw()):
    """坑口のシートを描く関数。profile は name で登録した坑口の中の way の描き分け。mask は deck_target と同じ（モノレールは使わない）。"""
    check = tunnel_snow()
    walls = tunnel_mouth_walls()
    inside = tunnel_inside()
    portal = tunnel_portal(f"pak256_portal_{SPEC['kind']}")
    draw = lambda: (mask(lambda: R.tunnel_sheet("track", profile=name, sheet=name, label=profile["label"], mat_skin=render.TRACK_WALL_SKIN,
                                                **tunnel_split(SPEC["kind"]))), check(), walls(), inside())
    return lambda: (draw(), portal())


def tunnel_portal(name):
    """差し替え: 坑口の躯体に、笠石・口の縁・水抜きの穴などを足し、材質を替える（tools/ami_way_portal.py。#942。線路と道路は、
    隅の柱型なども足す ami_way_deck.portal。#953）。AMI が躯体を作った後、奥と手前の絵に分ける _split_portal の前に足す（足した物も同じ決まりで奥と手前に分かれる）。返す関数は、描いた後に呼んで、差し替えが 4 つの
    向き × 夏・雪に当たったことを確かめる。"""
    import ami_way_portal
    dress = ami_way_portal.dress if SPEC["kind"] in ami_way_hooks.MONO_KINDS else ami_way_deck.portal
    scope = R.tunnel_sheet.__globals__
    split, wall = scope["_split_portal"], scope["_M_WALL"]
    rgb = tuple(wall[1][1] * t for t in (1.0, 1.0, 0.90))  # 赤と緑をそろえた灰（8 段きざみで割れない。桁と同じ）
    hits = set()

    def dressed(cell, back_path, own, d, face, bore_w, *rest):
        dress(name, d, face in scope["_TUNNEL_MOUTH_SEEN"], "_snow_" in cell, bore_w, scope["TUNNEL_BORE"][1],
              scope["TUNNEL_HOOD"][1], rgb, half=scope["TUNNEL_HOOD"][0])
        hits.add(cell)
        return split(cell, back_path, own, d, face, bore_w, *rest)

    scope["_split_portal"] = dressed

    def check():
        if len(hits) != 8:
            raise SystemExit(f"[ami_way] 坑口の部品の差し替えが当たらない（AMI の tunnel_sheet の呼び方が変わった）: {sorted(hits)}")

    return check


def copy_track_profile(name, base_name):
    """下げ幅を足さずに、手本の線路の描き分けを写して name で登録する（モノレール。桁の基準面は AMI のまま）。"""
    base = catalog.profile(base_name)
    if base not in R.TRACK_PROFILES:
        raise SystemExit(f"[ami_way] AMI の線路に無い base: {base_name}")
    R.TRACK_PROFILES[name] = dict(R.TRACK_PROFILES[base], sheet=name, **SPEC.get("profile", {}))
    if SPEC["kind"] in ami_way_hooks.MONO_KINDS:
        MONO_FILLS[:] = monorail_parts(R.TRACK_PROFILES[name], SPEC.get("weathering") or {})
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


def narrow_diag_pier_cap():
    """差し替え: 線路の橋脚の頭の梁（AMI の _pier_cap）。AMI は線路の斜めで梁の長さを縮めないので、梁が斜めの床（直線の 1/√2）の
    左右にはみ出す（pak256 #434 で梁を桁の幅の 10.8 にして目に付いた）。道路の橋脚と同じ倍率（DIAG_EDGE）で梁だけ縮め、柱は変えない。"""
    scope = R.pier_sheet.__globals__["_pier_sheet"].__globals__
    scope["_pier_cap"], hits = ami_way_hooks.narrow_diag_pier_cap(scope["_pier_cap"], R.DIAG_EDGE)

    def check():
        if not hits:
            raise SystemExit("[ami_way] 線路の橋脚の斜めの梁を縮める差し替えが当たらない（AMI の橋脚の描き方が変わった）")
    return check


def pier_sheets(name):
    """高架の道に描き込む橋脚（pak256 #480）の絵を 2 枚描く関数。AMI の橋脚の way のシートで、<name>_pier が梁の付いた中央の柱
    （曲がり・分岐・斜め・行き止まりに使う）、<name>_legs が梁の無い柱（直線と坂で床の端寄りに 2 本にする）。
    重ねるのは ami_way.py の compose_piers。柱の太さは way.json の pier_box の横切る向き、沿う向きは寸法のキー pier.along。
    道路は AMI の道路の橋脚（render.py の ami_pier_road）と同じ位置と持ち分、線路は基準面を動かさず上端だけを下げる。
    差し替え: 柱の下端を返す関数（AMI の _pier_top_bottom。地面の高さにする）と、_legs を描く間の梁（_pier_cap）。"""
    across = SPEC["pier_box"][0] / UNIT_M
    road = SPEC["kind"] == "road_elevated"
    kwargs = (dict(anchor=R.ROAD_CY, cy=R.ROAD_CY, top_drop=R.ROAD_BASE_DROP, diag_k=R.DIAG_EDGE, style="road",
                   mat_skin=render.ROAD_MAT_SKIN) if road else dict(mat_skin=render.TRACK_PIER_SKIN))
    # 柱は床の基準面（線路はレールを drop px 下げる）で動かさず、上端だけを同じ分下げる（pak256 #499）。基準面で動かすと
    # 形が画面の手前へずれて下端が地面より下になり、手前の端の柱が持ち分の菱形で欠けた
    datums = R.FLAT
    if not road:
        kwargs["top_drop"] = SPEC["drop"] / (R.pier_sheet.__globals__["PX_PER_UNIT"] * math.sin(math.radians(60)))
    heads = ami_way_deck.install_piers(R, road, kwargs)
    check = (lambda: None) if road else narrow_diag_pier_cap()
    scope = R.pier_sheet.__globals__["_pier_sheet"].__globals__

    def draw():
        # 柱の下端は地面の高さで止める（pak256 #499）。AMI は地面より PIER_FOOT 下まで描き、持ち分の菱形で切るので、
        # タイルの手前の端の柱だけ下の端が斜めに欠け、隣のタイルの奥の端の柱と段ができた
        ends = scope["_pier_top_bottom"]
        scope["_pier_top_bottom"], hits = ami_way_hooks.ground_foot(ends)
        R.pier_sheet(name + "_pier", datums, label="P", across=across, **kwargs)
        check()
        heads()
        if not hits:
            raise SystemExit("[ami_way] 橋脚の下端を地面にする差し替えが当たらない（AMI の橋脚の描き方が変わった）")
        cap, scope["_pier_cap"] = scope["_pier_cap"], lambda *args: None
        R.pier_sheet(name + "_legs", datums, label="P", across=across, **kwargs)
        scope["_pier_cap"], scope["_pier_top_bottom"] = cap, ends

    return draw


def shift_rail_poles():
    """差し替え: 線路の架線の柱（AMI の _mast_spots）の位置を決める関数。AMI は直線の柱をタイルの中ほどに立てるので、
    踏切のタイルで道路の中に立つ。直線の絵は 1 つで踏切を見分けられないので、どの直線でも way.json の pole_shift（m）だけ
    軸に沿って画面の奥の側へずらす（pak256 #405）。返す関数は、描いた後に呼んで、差し替えが両方の軸に当たったことを確かめる。"""
    scope = R.CAT_MAST_FILLS[0][1].__globals__
    shift = ami_way_hooks.to_ami_units(SPEC["pole_shift"], UNIT_M)
    scope["_mast_spots"], hits = ami_way_hooks.shift_mast_spots(scope["_mast_spots"], shift, scope["_VIEWER"])

    def check():
        if hits != {"x", "y"}:
            raise SystemExit("[ami_way] 線路の架線の柱をずらす差し替えが直線に当たらない（AMI の柱の置き方が変わった）")
    return check


def far_masts_back():
    """差し替え: 線路の架線の柱と腕（AMI の部品 cat_pole_mast・cat_arm_mast）を、奥の絵（backimage。車両の奥）に描く（pak256 #680）。
    柱は線路の奥の側に立つ。AMI は部品の範囲の中心が手前の向きに寄れば手前の絵（frontimage。車両の上）にするので、
    #405 で東西の直線の柱を手前の端へずらすと、柱が車両の屋根の上に描かれた。手前/奥を選ぶ cells の near_camera を包んで、
    この 2 つを外す（吊り金具と線は front 付きで、手前の絵のまま）。返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    cells = sys.modules.get(R.track_sheet.__module__.rsplit(".", 1)[0] + ".cells")
    if cells is None or not hasattr(cells, "near_camera"):
        raise SystemExit("[ami_way] 架線の柱を奥の絵にする差し替えが当たらない: sheetlib の cells.near_camera")
    names = ("cat_pole_mast", "cat_arm_mast")
    cells.near_camera, hits = ami_way_hooks.masts_behind(cells.near_camera, names)

    def check():
        if hits != set(names):
            raise SystemExit(f"[ami_way] 架線の柱を奥の絵にする差し替えが当たらない（AMI の部品の名前が変わった）: {sorted(hits)}")
    return check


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


def mono_gate_edges():
    """差し替え: 高架のモノレールの門を立てる所を決める AMI の _gate_frames と、門の部品の一覧 monorail_gate_fills。
    AMI は直線だけを両端に置き、曲がり・丁字・十字は中央や辺の 1 つに置くので、隣のタイルの門と重なったり、細い門が近くに並んだり
    する（#333・PR 391 の残り）。桁が出入りする辺ごとに 1 つ（辺から脚の太さの半分内側）にする。行き止まりは、桁を閉じた側の
    タイルの端まで延ばし（way.json の profile の end_from_edge = 0）、直線と同じく両端に置く。門は最大 4 つ（十字）。
    斜めのタイル（経路が 1 本の 45 度の直線）は差し替えない: AMI がタイルの中央に、桁に直交する門（脚の内 8.0）を 1 つ置く。
    曲がりのコマは斜めと同じ経路なので、mode["diagonal"] を偽にして描くと斜めのコマも辺ごとになる（曲がりのコマの元。monorail_elevated）。
    返すのは (確かめる関数, mode)。確かめる関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    parts = sys.modules[R.track_sheet.__globals__["monorail_gate_fills"].__module__].__dict__
    sheetlib = R.track_sheet.__globals__
    original, supports = parts["_gate_frames"], parts["_supports"]
    half, post = parts["TILE"] / 2, parts["MONO_GATE_POST"]
    hits, diagonals, mode = [], [], {"diagonal": True}

    def frames(paths, ends=False):
        found = supports(paths)
        edges = [(q, o) for q, o in found if abs(abs(q.dot(o)) - half) < 0.01]
        if mode["diagonal"] and ami_way_hooks.straight_diagonal(paths):
            diagonals.append(1)
        elif edges:
            hits.append(len(edges))
            return ami_way_hooks.edge_gate_frames(edges, post)
        return original(paths, ends)

    def fills(z_beam=None, ends=False):
        if z_beam is None:
            z_beam = parts["MONO_BEAM_TOP"] - parts["MONO_ELEV_BEAM_D"]

        def maker(i, geometry):
            def make(paths):
                found = frames(paths, True)
                geo = geometry(*found[i], z_beam) if i < len(found) else None
                return None if geo is None else (lambda path, k: geo)
            return make
        pieces = [("mono_gate_pier", parts["_M_MONO_PIER"], parts["_gate_geometry"]), *MONO_FILLS]
        return tuple((parts["Part"](name, "rail", "gauge", material, None), maker(i, geometry))
                     for name, material, geometry in pieces for i in range(4))

    sheetlib["monorail_gate_fills"] = fills

    def check():
        # 辺が 1 つだけの呼び出しは、行き止まりの桁がタイルの端まで届いていない印（way.json の end_from_edge が効いていない）
        if max(hits, default=0) < 4 or 1 in hits:
            raise SystemExit("[ami_way] 高架のモノレールの門の差し替えが当たらない（十字の 4 つが出ない、または行き止まりの桁が端まで届かない。AMI の置き方が変わった）")
        if not diagonals:
            raise SystemExit("[ami_way] 高架のモノレールの斜めの門を AMI の置き方に残す判定が当たらない（AMI の斜めの経路が変わった）")

    return check, mode


def endstop_inward(profile):
    """差し替え: 高架のモノレールの車止め（AMI の group "endstop"）を内側へ寄せる（pak256 #888）。高架の行き止まりは桁をタイルの端まで
    延ばす（way.json の end_from_edge = 0）ので、灯箱の端の側がタイルの外へ出て切られ、切り口から灯の白い面が見えた（n・w の絵）。
    返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    parts = [p for p in profile.get("parts", ()) if p.group == "endstop"]
    hits = set()

    def moved(part):
        shape = ami_way_hooks.shift_from_end(part.shape, ami_way_hooks.ENDSTOP_INWARD)

        def counted(path, k):
            hits.add(part.name)
            return shape(path, k)

        return dataclasses.replace(part, shape=counted)

    profile["parts"] = tuple(moved(p) if p.group == "endstop" else p for p in profile.get("parts", ()))

    def check():
        if not parts or hits != {p.name for p in parts}:
            raise SystemExit("[ami_way] 車止めを内側へ寄せる差し替えが当たらない（AMI の車止めの部品が変わった）: "
                             f"部品 {sorted(p.name for p in parts)}・当たり {sorted(hits)}")

    return check


def monorail_elevated(name):
    """高架のモノレールのシートを描く関数。先に斜めのコマだけを辺ごとの門で描いて name.corners.png に残し（曲がりのコマの元。
    ami_way.py の paste_corner_cells が列 5〜8 へ写す）、次に全部を、斜めは直交の門で描く。"""
    check, mode = mono_gate_edges()
    endstop_check = endstop_inward(R.TRACK_PROFILES[name])

    def draw():
        scope = R.track_sheet.__globals__
        only, sheet = scope["ONLY"], scope["sheet_path"](name)
        scope["ONLY"], mode["diagonal"] = ("diag_sw", "diag_nw", "diag_ne", "diag_se"), False
        R.track_sheet(name)
        shutil.copyfile(sheet + ".png", sheet + ".corners.png")
        scope["ONLY"], mode["diagonal"] = only, True
        R.track_sheet(name)
        check()
        endstop_check()

    return draw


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


# 踏切の部品の、寸法のキーが無い大きさ（m。値と出どころは site/spec/rail.md の「踏切」）。運河の床は pak256 の道の幅に合わせる（m）
SIGN_M = {"SIGN_L": 2.06, "SIGN_W": 0.35, "LAMP_GAP": 0.51, "LAMP_SIZE": 0.32}  # 警標の板の長さ・幅、灯の横の距離・大きさ
SIGN_BOX_M = {"LAMP_PLATE": (1.5, 0.54, 0.06), "GATE_BOX": (0.48, 0.48, 1.35)}  # 灯の後ろの板、遮断機の箱
# 出どころの無い AMI の値を、判断で決めた値として固定する（#452、判断 236）。単位は m、SIGN_ANGLE だけは度
SIGN_M.update({"POST_W": 0.32, "POST_STRIPE": 0.79, "SIGN_T": 0.11, "ARM_W": 0.26, "ARM_STRIPE": 1.06})
SIGN_ANGLE_DEG = 30  # X 字の板の、水平からの傾き
ROAD_DECK_HALF_M, RAIL_DECK_HALF_M = 9.0, 2.4  # 道路は街の道路の縁石の外の端（街どうしの舗装の端 8.8 の外）
ROAD_RAILING_H_M, RAIL_RAILING_H_M = 1.1, 1.84  # 床の面から。線路は床がレールの頭の約 0.74 下なので、頭から 1.1（#438）
PANEL_SKIN = 0.0005  # 踏切の踏板に残す厚み（描く単位 = 約 1mm）。0 だと上下の面が重なる。画面では見えない
DECK_BASE_DROP = 0.005  # 歩道の面が路面より下がる量（描く単位 = 約 0.013m）。0 にすると路面の板と重なり、基盤の色が路面に出る
# 歩道の色（床の基盤。材質の線形の値）。描いた結果が、夏 (170,170,162)・雪 (200,208,216)（site/spec/elevated.md の歩道の色）に合うよう、
# 描いて測った値から決めた（#953）
SIDEWALK_SUMMER = ("deck_sidewalk", (0.577, 0.577, 0.519))
SIDEWALK_SNOW = ("deck_sidewalk_snow", (0.828, 0.905, 0.985))


def crossing(name):
    """線路 × 道路の踏切。下地は道路のシート、レールは線路の way と同じ寸法・下げ幅。"""
    (road, _), (_, rail) = way_specs()
    override(R.crossing_sheet, {k: (lambda v, m=m: m / UNIT_M) for k, m in SIGN_M.items()})
    override(R.crossing_sheet, {k: (lambda v, m=m: tuple(x / UNIT_M for x in m)) for k, m in SIGN_BOX_M.items()})
    override(R.crossing_sheet, {"SIGN_ANGLE": lambda v: SIGN_ANGLE_DEG})
    override(R.crossing_sheet, {"_ASSEMBLIES": ami_way_hooks.right_hand})
    check = trim_deck(way_specs()[0][1]["dims"]["road.paved_half"])
    datum = R.Datum(rail["drop"], 0)

    def draw():
        R.crossing_sheet(name, road + ".png", {"bed": datum, "rail": datum},
                         rail=(render.RAIL_IN, render.RAIL_OUT, render.RAIL_Z1))
        check()

    return draw


def rail_crossing(name):
    """狭軌 × 標準軌の直角の交差。絵は、上に描かれる狭軌の道床に隠れる下の標準軌（ways[0]）のレールだけ（AMI の rail_crossing_sheet）。
    レールの寸法と下げ幅は標準軌の way と同じ。描き直す長さは、狭軌の道床の裾の半幅（rail.ballast_bottom_half。pak256 は標準軌と同じ）より 0.2 長い（肩の半幅では、斜面の下のレールが欠ける）。"""
    (_, rail), _ = way_specs()
    datum = R.Datum(rail["drop"], 0)

    def draw():
        R.rail_crossing_sheet(name, {"bed": datum, "rail": datum}, rail=(render.RAIL_IN, render.RAIL_OUT, render.RAIL_Z1),
                              reach=render._BALLAST_BOTTOM + 0.2, side_rgb=render.RAIL_SIDE_RGB)

    return draw


def trim_deck(half_m):
    """差し替え: 踏板とレールの頭・溝を作る _deck。AMI はタイルの端から端まで敷くので、道路の外の草の上に板が出る。
    線路の向きの長さを道路の舗装の端（half_m）までにする。外は下の線路の way の絵が見える。
    踏板は上の面だけにして側面を描かない（#447）。AMI の踏板は下の端が地面より下の固定の値で、pak256 はレールを下げるので、
    路面より下の側面が道路の絵の上に描かれる。返す関数は当たったことを確かめる。"""
    scope = R.crossing_sheet.__globals__
    deck = scope["_deck"]
    done, flat, shifted, offsets = [], [], [], []
    half = half_m / UNIT_M

    def trimmed(track_path, *args):
        obs = deck(track_path, *args)
        for ob in obs:
            if ob.name.startswith("crossing_panel"):
                top = max(v.co.z for v in ob.data.vertices)
                for v in ob.data.vertices:
                    v.co.z = max(v.co.z, top - PANEL_SKIN)
                flat.append(1)
        xs = [v.co.x for ob in obs for v in ob.data.vertices]
        ys = [v.co.y for ob in obs for v in ob.data.vertices]
        axis = 0 if max(xs) - min(xs) > max(ys) - min(ys) else 1
        # _deck はレールの基準面を画面で下げる分、形を地面の上で手前へ動かす。切る範囲も同じだけ動かさないと、
        # 手前の端が舗装の端に届かず（隣のタイルの線路と途切れる）、奥の端がはみ出る（#447）
        move = scope["datum_move"](args[1]["rail"])
        shift = move[axis] if move is not None else 0.0
        # 道路の絵は地面より画面で下に描かれる（AMI の ROAD_CY と GROUND_CY の差）ので、手前の舗装の端はその分手前にある。
        # 切る範囲の手前の端だけをその分伸ばす。伸ばさないと踏板が縁石・外側線に届かず、線がレールを横切る（#467）。
        # 奥の端は動かさない。道路の絵に合わせて手前へ寄せると、奥の縁石・外側線がレールの上に出る
        road = scope["datum_move"](R.Datum(scope["ROAD_CY"] - scope["GROUND_CY"], 0))
        near = road[axis] if road is not None else 0.0
        offsets.append(near)
        lo, hi = ami_way_hooks.crossing_trim_range(shift, half, near)
        for ob in obs:
            for v in ob.data.vertices:
                v.co[axis] = max(lo, min(hi, v.co[axis]))
        shifted.append(shift)
        done.append(axis)
        return obs

    scope["_deck"] = trimmed

    def check():
        print("[ami_way] 踏板を切る範囲の手前へのずれ（描く単位）:", sorted(set(shifted)))
        if set(done) != {0, 1}:
            raise SystemExit("[ami_way] 踏板を道路の幅で切る差し替えが当たらない")
        if 0.0 in shifted:
            raise SystemExit("[ami_way] 踏板を切る範囲が手前へずれていない（線路との間が切れる）")
        if 0.0 in offsets:
            raise SystemExit("[ami_way] 踏板の手前の端が道路の絵の端まで伸びていない（舗装の端の線がレールを横切る）")
        if len(flat) != len(done):
            raise SystemExit("[ami_way] 踏板の側面を描かない差し替えが当たらない（AMI の踏板の部品の名前が変わった）")

    return check


def drawbridge_track(way_png, rail_top=1.0):
    """差し替え: 線路の跳ね橋を地上の線路とつなぐ（#438 の判断 217）。岸（桁の軸の外）には床を描かず、線路の way の直線の絵を写す。
    橋の上のレールは way のレールと同じ色にする。線路の way の weathering の rail は掛けない（暗いまくらぎの上で見えなくなる。#340）。
    rail_top は橋のレールの上面だけの明るさの倍率（跳ね橋の weathering。判断 259）。返す関数は当たったことを確かめる。"""
    import numpy as np
    func = R.canal_crossing_sheet
    scope = func.__globals__
    parts = sys.modules.get(func.__module__.rsplit(".", 1)[0] + ".track_parts")
    if parts is None or not hasattr(parts, "_M_RAIL"):
        raise SystemExit("[ami_way] 跳ね橋のレールの色の差し替えが当たらない: track_parts._M_RAIL")
    top = tuple(min(1.0, c * rail_top) for c in parts._M_RAIL[1])
    override(func, {"_M_RAIL": lambda v: ("pak256_deck_rail_top", top, *parts._M_RAIL[2:]),
                    "_M_RAIL_SIDE": lambda v: (v[0], *parts._M_RAIL[1:])})
    done = set()

    def no_bank(original):
        def empty(kind, *args):
            done.add("bank")
            return scope["_Part"]()

        return empty

    def banks_only(original):
        def cell(path, row, col, stamp=None):
            pixels = original(path, row, col, stamp)
            if os.path.basename(path) != way_png:
                return pixels
            done.add(col)
            height, width = pixels.shape[:2]
            # 画面の画素からタイルの座標（タイル 1 辺 10 = 画面で横 256・縦 128）。列 2 は南北、列 3 は東西の直線
            # 橋の床はレールの基準面の分、画面で約 3px 下に描かれる。中心を合わせないと、片端に水が覗く
            x = (np.arange(width) + 0.5 - width / 2)[None, :] / 12.8
            y = (np.arange(height) + 0.5 - height / 2 - 3)[:, None] / 6.4
            along = (x - y) / 2 if col == 2 else (x + y) / 2
            pixels[..., 3] = np.where(np.abs(along) > scope["CANAL_CROSSING_HINGE"], pixels[..., 3], 0)
            return pixels

        return cell

    override(func, {"_bank": no_bank, "_road_cell": banks_only})

    def check():
        if done != {"bank", 2, 3}:
            raise SystemExit(f"[ami_way] 跳ね橋の岸に線路の道の絵を写す差し替えが当たらない: {done}")

    return check


def water_from_way(canal_png):
    """差し替え: 踏切の下地に写す運河の絵を透明にする（#496）。踏切は水の way の種類だけで選ばれ、川（waytype=water）も同じ踏切になる。
    踏切の絵に運河を焼き込むと川が運河の絵になるので、水は下の way の絵（運河か川）に任せる。色は残して、半透明の端の混ざり方を変えない。
    返す関数は当たったことを確かめる。"""
    func = R.canal_crossing_sheet
    done = set()

    def water_off(original):
        def cell(path, row, col, stamp=None):
            pixels = original(path, row, col, stamp)
            if os.path.basename(path) == canal_png:
                done.add(col)
                pixels[..., 3] = 0
            return pixels

        return cell

    override(func, {"_road_cell": water_off})

    def check():
        if done != {2, 3}:
            raise SystemExit(f"[ami_way] 踏切の運河の下地を抜く差し替えが当たらない: {done}")

    return check


def canal_crossing(name):
    """運河の跳ね橋。waytype[0] が道路なら道路の床、線路なら線路の床。"""
    (way, spec), (canal, _) = way_specs()
    rail_kind = spec.get("kind") == "track"
    railing = RAIL_RAILING_H_M if rail_kind else ROAD_RAILING_H_M
    override(R.canal_crossing_sheet, {"ROAD_DECK_HALF": lambda v: ROAD_DECK_HALF_M / UNIT_M,
                                      "RAIL_DECK_HALF": lambda v: RAIL_DECK_HALF_M / UNIT_M,
                                      "RAILING_H": lambda v: railing / UNIT_M})
    if not rail_kind and set(SPEC.get("weathering", {})) - {"railing"}:
        raise SystemExit(f"[ami_way] 道路の跳ね橋の weathering は railing だけ: {SPEC['weathering']}")
    if rail_kind:
        # AMI のまくらぎは約 6.3m で、床と欄干の外へ出る。線路の way と同じ長さにする（#438）
        deck = R.canal_crossing_sheet.__globals__.get("deck_track")
        if deck is None:
            raise SystemExit("[ami_way] 跳ね橋のまくらぎの長さの差し替えが当たらない: deck_track")
        way_json = os.path.join(os.path.dirname(HERE_SPEC), SPEC["ways"][0], "way.json")
        sleeper = ami_way_hooks.dims_of(spec, os.path.normpath(way_json))["rail.sleeper_len"]
        override(deck, {"SLEEPER": lambda v: (sleeper / UNIT_M,) + tuple(v[1:])})
        datum = R.Datum(spec["drop"], 0)
        check_water = water_from_way(canal + ".png")
        check = drawbridge_track(way + ".png", SPEC.get("weathering", {}).get("rail_top", 1.0))

        def draw():
            R.canal_crossing_sheet(name, canal + ".png", "rail", datums={"bed": datum, "rail": datum},
                                   rail=(render.RAIL_IN, render.RAIL_OUT, render.RAIL_Z1), road_sheet=way + ".png")
            check()
            check_water()

        return draw
    check_water = water_from_way(canal + ".png")

    def draw_road():
        R.canal_crossing_sheet(name, canal + ".png", "road", road_sheet=way + ".png")
        check_water()

    return draw_road


def deck_target(name, kind, mask):
    """橋・高架・坑口のシートを描く関数（部品は ami_way_deck.py。#953）。mask は、絵と部品のマスクを続けて描く関数。"""
    if kind in ("road_elevated", "road_bridge"):
        # 縁石の外の床の基盤は歩道に見えるので、deck_curb の snow_base が歩道の色にする
        profile = road_profile(name, front_row=4)
        if kind == "road_elevated":  # 橋の描き分けは分岐の絵を持たない
            open_switch_mouths()
        check = deck_curb() if SPEC.get("deck_curb") else None
        deck = ami_way_deck.install(R, profile, True, kind == "road_bridge", (SIDEWALK_SUMMER, SIDEWALK_SNOW))
        piers = pier_sheets(name) if kind == "road_elevated" else lambda: None
        return lambda: (mask(lambda: R.road_sheet(name)), check and check(), deck(), piers())
    if kind in ("elevated", "bridge"):
        profile = track_profile(name, front_row=4)
        # 橋のシートは車止めの絵を描かない（行き止まりが無い）ので、当たりを確かめられない
        check = (lambda: None) if kind == "bridge" else lower_buffers(profile)
        piers = pier_sheets(name) if kind == "elevated" else lambda: None
        if kind != "bridge":  # 橋の dat は切り替わった絵を指さない
            switch_bed_on_rails()
        deck = ami_way_deck.install(R, profile, False, kind == "bridge")
        return lambda: (mask(lambda: R.track_sheet(name)), check(), deck(), piers())
    if kind == "road_tunnel":
        profile = road_profile(name)
        check = tunnel_snow()
        walls = tunnel_mouth_walls()
        inside = tunnel_inside(road=True)
        portal = tunnel_portal(f"pak256_portal_{kind}")
        return lambda: (mask(lambda: R.tunnel_sheet("expressway", sheet=name, road_profile=profile, **tunnel_split(kind))), check(), walls(),
                        inside(), portal())
    profile = track_profile(name, base_name=SPEC["base"].removesuffix("_tunnel"))  # 坑口の中の線路は地上の描き分け
    return tunnel(name, profile, mask)


def target(name):
    """name のシートを描く関数。"""
    kind = SPEC["kind"]
    if kind in ami_way_hooks.DECK_KINDS:
        mask = ami_way_deck.own_mask(R, name)
        return deck_target(name, kind, mask)
    if kind == "crossing":
        if SPEC.get("weathering"):
            crossing_weathering(R.crossing_sheet, SPEC["weathering"], {"panel": ("_M_PANEL",)})
        return crossing(name)
    if kind == "rail_crossing":
        return rail_crossing(name)
    if kind == "canal_crossing":
        if SPEC.get("weathering"):
            # rail_top は線路の跳ね橋のレールの上面（drawbridge_track が使う）。部品の定数ではない
            parts = dict(weathering_factors(SPEC["weathering"], ("railing", "deck", "rail_top")))
            parts.pop("rail_top", None)
            crossing_weathering(R.canal_crossing_sheet, parts, {"railing": ("_M_RAILING",), "deck": ("_M_DECK",)})
        return canal_crossing(name)
    if kind == "road":
        road_profile(name)
        return lambda: R.road_sheet(name)
    if kind == "track":
        check = lower_buffers(track_profile(name))
        switch_bed_on_rails()
        return lambda: (R.track_sheet(name), check())
    if kind == "canal":
        check = canal_bank()
        if SPEC.get("weathering"):
            weathering = dict(SPEC["weathering"])
            bank = weathering_factors(weathering, ("water", "wall", "coping", "bank")).get("bank", 1)
            global BANK_RGB
            BANK_RGB = tuple(tuple(min(1.0, x * bank) for x in c) for c in BANK_RGB)
            canal_weathering(weathering)

        def draw_canal():
            R.canal_sheet(name, label=render.CANAL_LABEL)
            check()

        return draw_canal
    if kind == "monorail_elevated":
        copy_track_profile(name, SPEC["base"])
        return monorail_elevated(name)
    if kind == "monorail":
        copy_track_profile(name, SPEC["base"])
        return lambda: R.track_sheet(name)
    if kind == "tram":
        # 路面軌道は道路の路面と同じ高さに描くので、下げない（AMI の基準面のまま）
        copy_track_profile(name, SPEC["base"])["ex_switches"] = False
        profile = R.TRACK_PROFILES[name]
        if SPEC.get("weathering"):
            # 路面軌道の雪の絵は夏と同じ（除雪された想定）ので、両方に同じ差し替えを重ねる
            skin = tram_weathering(SPEC["weathering"])
            profile.update(skin=dict(profile.get("skin") or {}, **skin), snow_skin=dict(profile.get("snow_skin") or {}, **skin))
        switch_bed_on_rails()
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
        check = shift_rail_poles() if SPEC.get("pole_shift") else None
        behind = far_masts_back()
        return lambda: (R.track_sheet(name), check and check(), behind())
    if kind == "monorail_tunnel":
        profile = copy_track_profile(name, SPEC["base"].removesuffix("_tunnel"))
        return tunnel(name, profile)
    if kind == "depot":
        return depot(name)
    raise SystemExit(f"[ami_way] 知らない kind: {kind}")


def depot(name):
    """車庫。奥の絵に床は描かず、壁だけにする（判断 163・164。OTRP は道 → 車庫の順に描くので、床を描くと線路の上に重なり、
    ほかのアドオンの道と合わなくなる）。差し替え: sheetlib の depot の _depot_layer（床の面を描かない）。
    床を描かないので、depot_sheet の引数の way（床から抜く下の絵）は呼ばれない。"""
    scope = R.depot_sheet.__globals__
    layer = scope["_depot_layer"]
    done = []

    def no_floor(tag, layout):
        if tag == "floor":
            done.append(layout)
            return None
        return layer(tag, layout)

    scope["_depot_layer"] = no_floor

    def way(layout, snow):
        raise SystemExit("[ami_way] 車庫の床を描かないのに、床から抜く下の絵が呼ばれた（AMI の depot の作りが変わった）")

    kind = SPEC["base"].removeprefix("ami_").removesuffix("_depot")  # 戸口の寸法は dims の depot.<種類>.door_w・door_h

    def draw():
        R.depot_sheet(R.sheet_path(name + ".png"), kind, R.WORK, way)
        if len(done) < 4:
            raise SystemExit("[ami_way] 車庫の床を描かない差し替えが当たらない（AMI の depot の作りが変わった）")

    return draw


def main():
    name = sys.argv[sys.argv.index("--") + 1]
    draw = target(name)
    R.run_targets({name: draw}, [name])


main()
