"""AMI の Blender の道具で、pak256 の自前の道・橋などの絵と dat を作る（車庫は dat だけ。絵は objects/station/depots/blender/render_depots.py）（docs/layout.md の「自前のインフラ」）。MIT License。

物は infra/<種類>/<名前>/ に置く。元は way.json で、この道具が <名前>.png と <名前>.dat を書く（コミットする。CI では描かない）。
way.json の書き方（kind ごとのキー）は docs/layout.md の「自前のインフラ」。

AMI の道具は直さずに使う。共有の AMI の checkout には何も書かず、build/ami_way/ami/ に clone して infra/ami.env の AMI_COMMIT を使う。
そのコミットが手元の clone に無ければ、GitHub から build/ami_way/ami/ へ取る。
描いた途中の物は build/ami_way/out/<名前>/ に残る。置き場のシートと dat は、build/ami_way/ で作り終えてから置き換える。
描き終えた物には印（out/<名前>/.done.json）を書き、同じ元から描いた物は次に飛ばす（止まったら同じコマンドで続きから）。

使い方（要るもの: AMI の手元の clone、Blender、Python）:
    python -X utf8 tools/ami_way.py render                      全部の道を描く（描き終えた物は飛ばす）
    python -X utf8 tools/ami_way.py render pak256_road_city     名前を指定して描く
    python -X utf8 tools/ami_way.py render --kind road,track    kind で絞って描く
    python -X utf8 tools/ami_way.py render --limit 5            描くのは 5 個まで（流し直すと次の 5 個）
    python -X utf8 tools/ami_way.py render --jobs 1             1 個ずつ描く（既定は 4 個を並べる）
    python -X utf8 tools/ami_way.py render --force <名前>       描き終えた物も描き直す
    python -X utf8 tools/ami_way.py dat                         dat だけを書き直す（Blender は使わない）
AMI の clone は --ami-repo か環境変数 AMI_REPO（ami_env.py の default_ami_repo）。Blender は --blender か環境変数 SHEET_BLENDER（どちらも無ければ AMI の道具の既定）。
"""
import argparse
import fnmatch
import functools
import glob
import hashlib
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_env  # noqa: E402
import ami_way_hooks  # noqa: E402
import ami_way_mound  # noqa: E402
import ami_way_trim  # noqa: E402
import greys  # noqa: E402
import playercolor  # noqa: E402
import way_icons  # noqa: E402
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))  # 後ろに足す（AMI の同名の物を隠さない）
import priority  # noqa: E402
import slots  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFRA = os.path.join(ROOT, "infra")
AMI_ENV = os.path.join(INFRA, "ami.env")
WORK = os.path.join(ROOT, "build", "ami_way")
HERE = os.path.dirname(os.path.abspath(__file__))
CELL_SIZE = 512  # AMI の 256 版のシートのセル（2 タイル分。docs/layout.md の「セルの大きさ」）
COPYRIGHT = "128na（AMI） / 改変: pak256.LongScale チーム"  # 元の作者名を残す（CONTRIBUTING.md の「クレジットの書き方」）
NAME_RE = re.compile(r"^pak256_[a-z0-9_]+$")
DAT_KEYS = ("intro_year", "topspeed", "cost", "maintenance")
# way.json の kind と、その kind に要るキー（kind・base・dat のほか）
KINDS = {"road": ("profile",), "track": ("drop",), "elevated": ("drop", "pier", "pier_box"), "bridge": ("drop", "pier_box"),
         "tunnel": ("drop",), "depot": (),
         "canal": (), "canal_tunnel": (), "canal_elevated": ("look", "pier", "pier_box"), "canal_bridge": ("look",), "monorail": (), "monorail_elevated": ("profile",), "monorail_tunnel": (),
         "monorail_bridge": ("pillar",),
         "road_elevated": ("profile", "pier", "pier_box"), "road_bridge": ("profile", "pier_box"), "road_tunnel": ("profile",),
         "tram": (), "tram_catenary": ("pole_shift",), "catenary": ("drop", "pole_shift"),
         "crossing": ("ways",), "canal_crossing": ("ways",), "rail_crossing": ("ways",)}
# 踏切。ways は交わる 2 つの道の物のフォルダ（way.json からの相対。dat の waytype[0]・waytype[1] の順）。
# rail_crossing は線路どうしの直角の交差（絵は下の道 ways[0] のレールだけで、色は ways[0] の直線のセルから写す。#1667）。
# way.json に road_below がある踏切は道を写さないので、控えの .road_cells.txt は無い（#1638）
CROSSING_KINDS = ("crossing", "canal_crossing", "rail_crossing")
# 車庫の base（AMI の車庫の名前）。車庫の形の種類は名前の中ほど（ami_<種類>_depot）
DEPOT_BASES = ("ami_rail_depot", "ami_road_depot", "ami_canal_depot", "ami_monorail_depot", "ami_tram_depot")
RAIL_KINDS = ("track", "elevated", "bridge", "tunnel")  # 砂利の線路を描く kind（ami_way_rail.py。#954）
DEPOT_RENDER = "objects/station/depots/blender/render_depots.py"  # 車庫の絵を描くスクリプト（#956）。この道具は、車庫は dat だけを書く
BRIDGE_KINDS = ("bridge", "road_bridge", "canal_bridge", "monorail_bridge")  # dat に max_length（1 本の長さの上限）が要る（#1364）
TUNNEL_KINDS = ("tunnel", "monorail_tunnel", "road_tunnel", "canal_tunnel")
# 描き分けが決まっている kind の base（ほかの base だと、絵と dat が食い違う）
FIXED_BASES = {"canal": "ami_canal", "canal_tunnel": "ami_monorail_straddle_tunnel",
               "canal_elevated": "ami_canal", "canal_bridge": "ami_canal_bridge",  # 橋は AMI に無い名前。dat の並びだけに使う（#1276）
               "monorail": "ami_monorail_straddle", "monorail_elevated": "ami_monorail_straddle_elev_center",
               "monorail_bridge": "ami_monorail_straddle_bridge",  # AMI に無い名前。dat の並びだけに使い、絵は高架の描き分けから描く
               "monorail_tunnel": "ami_monorail_straddle_tunnel", "tram": "ami_tram", "tram_catenary": "ami_tram_catenary",
               "catenary": "ami_wall_rail_center_catenary"}  # 架線の base は dat の並びの手本（絵は地上の線路の描き分けから描く）
MONO_PILLARS = {"column": 2, "gate": 1}  # モノレールの橋の柱の形（way.json の pillar）と、dat の pillar_distance（#1222）
RENDER_TIMEOUT = 3600
JOBS = 4  # 並べて描く数の既定。Blender の枠（マシン全体で SHEET_SLOTS 個）は 1 本ごとに取る
ICONS_CONFIG = os.path.join(HERE, "icons_config.json")  # AMI の icons.py の設定
TOOL_FILES = ("ami_way.py", "ami_way_blender.py", "ami_way_mono.py", "ami_way_mono_bridge.py", "ami_way_rail.py", "ami_way_crossing.py", "ami_way_concrete.py", "ami_way_portal.py", "ami_way_portal_look.py", "ami_way_mound.py", "ami_way_mound_parts.py", "ami_way_deck.py", "ami_way_surface.py", "ami_way_canal_tunnel.py", "ami_way_canal_deck.py", "ami_way_hooks.py", "ami_way_trim.py", "greys.py", "way_icons.py", "way_icon_shape.py", "icon_color.py", "playercolor.py", "specialcolors.py", "icons_config.json")  # 変わったら描き直す
AMI_URL = f"https://github.com/{ami_env.AMI_GH_REPO}.git"  # 手元の clone にコミットが無いときの取り元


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
    kind = spec.get("kind")
    if kind not in KINDS:
        die(f"{path}: kind は {'・'.join(KINDS)}")
    required, optional = {"kind", "base", "dat"} | set(KINDS[kind]), {"profile", "dims"}
    if kind == "crossing":
        optional.add("road_below")  # 下地の路面を写さず、下の道の絵を見せる（ami_way_crossing。#1638）
    if kind in ("road_elevated", "road_bridge"):
        optional.add("deck_curb")  # 床の縁石と歩道を描く（ami_way_blender.deck_curb。#423）
    if kind in ("canal", "monorail", "monorail_elevated", "monorail_bridge", "monorail_tunnel",
                "crossing", "canal_crossing"):
        # 色と汚れ（ami_way_blender の *_weathering。kind でキーが違う。#340）
        optional.add("weathering")
    if kind in ("track", "elevated"):
        optional.add("trim_ends")  # 曲がり・T 字・十字の角の道床のはみ出しを消す（ami_way_trim.py。#506・#527）
    if kind in RAIL_KINDS + ("crossing", "canal_crossing", "catenary", "tram_catenary", "road", "road_elevated", "road_bridge", "road_tunnel", "canal", "canal_tunnel", "tram"):
        # 道路・軌道・運河の質感（ami_way_surface.ROADS・SETTS・DIRTS・TRAMS・CANALS。省くと AMI の材質。#988）、砕石の見た目（ami_way_rail.LOOKS。省くと standard。#954）、踏切・跳ね橋・架線の部品（ami_way_crossing.CROSSINGS・DRAWBRIDGES・MASTS。省くと AMI の部品。#955）
        optional.add("look")
    if spec.get("kind") == "bridge":
        # company_color: false = 桁の会社の色を付けない。ground = 床の灰色をそろえる地上の線路の名前（どちらも鉄橋の元の仮の橋が使う。#1709）
        optional |= {"company_color", "ground"}
    if kind in TUNNEL_KINDS:
        optional.add("mound")  # 上の面を、草の盛りかコンクリートの覆いにする（ami_way_mound.py。#1353・#1615）
    missing, unknown = required - set(spec), set(spec) - required - optional
    if missing or unknown:
        die(f"{path}: {kind} に無いキー: {' '.join(sorted(missing)) or '-'}、知らないキー: {' '.join(sorted(unknown)) or '-'}")
    pier = spec.get("pier", {"base": "ami_x", "offset": 0})
    if (not isinstance(pier, dict) or set(pier) != {"base", "offset"} or not isinstance(pier["base"], str)
            or isinstance(pier["offset"], bool) or not isinstance(pier["offset"], (int, float))):
        die(f"{path}: pier は橋脚の base（AMI の名前）と offset（直線と坂の柱の、道の中心からの距離 m）")
    box = spec.get("pier_box", [1, 1])
    if not isinstance(box, list) or len(box) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in box):
        die(f"{path}: pier_box は [横切る向き, 沿う向き] の m の数 2 つ")
    ways = spec.get("ways", ["a", "b"])
    if not isinstance(ways, list) or len(ways) != 2 or not all(isinstance(v, str) for v in ways):
        die(f"{path}: ways は交わる 2 つの道のフォルダ")
    if kind == "monorail_bridge" and (spec["pillar"] not in MONO_PILLARS or "pillar_distance" in spec["dat"]):
        die(f"{path}: pillar は {'・'.join(MONO_PILLARS)}（dat の pillar_distance は pillar で決まるので書かない）")
    shift = spec.get("pole_shift", 0)
    if kind == "catenary" and isinstance(shift, dict):  # 軸ごとに決める形（{"x": m, "y": m}。#405）
        if set(shift) != {"x", "y"} or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in shift.values()):
            die(f"{path}: pole_shift の軸ごとの形は x と y の m の数")
    elif isinstance(shift, bool) or not isinstance(shift, (int, float)):
        die(f"{path}: pole_shift は m の数" + ("（線路の架線は {\"x\": m, \"y\": m} も可）" if kind == "catenary" else ""))
    if spec.get("mound", "grass") not in ami_way_mound.COVERS:
        die(f"{path}: mound は {'・'.join(ami_way_mound.COVERS)}")
    for key in ("trim_ends", "road_below"):
        if not isinstance(spec.get(key, False), bool):
            die(f"{path}: {key} は true か false")
    dims = spec.get("dims", {})
    if isinstance(dims, str):  # way.json からの相対のファイル
        with open(os.path.join(os.path.dirname(path), dims), encoding="utf-8") as f:
            dims = json.load(f)
    # キーの綴り違いは AMI の sheet_dims が描くときに止める。ここでは形だけ見る
    if not isinstance(dims, dict) or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in dims.values()):
        die(f"{path}: dims はキーと値（m の数）の組")
    if kind in FIXED_BASES and spec["base"] != FIXED_BASES[kind]:
        die(f"{path}: {kind} の base は {FIXED_BASES[kind]} だけ")
    # 省くと AMI の名前が黙って残るキーと、描き方を確かめた車庫
    if kind == "depot" and spec["base"] not in DEPOT_BASES:
        die(f"{path}: depot の base は {'・'.join(DEPOT_BASES)} だけ")
    need = set(DAT_KEYS) - ({"topspeed"} if kind == "depot" else set()) | ({"way"} if kind in TUNNEL_KINDS else set()) | ({"max_length"} if kind in BRIDGE_KINDS else set())
    if kind in CROSSING_KINDS:
        need = {"intro_year"}  # 速さは交わる道の way.json から取る
    if kind in BRIDGE_KINDS and "max_length" in spec["dat"] and not (type(spec["dat"]["max_length"]) is int and 1 <= spec["dat"]["max_length"] <= 255):
        die(f"{path}: max_length は 1〜255 の整数（本体は 1 バイトで持ち、0 は無制限）")
    if not need <= set(spec["dat"]):
        die(f"{path}: dat には {'・'.join(sorted(need))} が要る")
    return spec


def way_files(path, spec):
    """踏切が交わる 2 つの道の [(名前, フォルダ, way.json の中身)]。"""
    found = []
    for rel in spec["ways"]:
        folder = os.path.normpath(os.path.join(os.path.dirname(path), rel))
        found.append((os.path.basename(folder), folder, load_spec(os.path.join(folder, "way.json"))))
    return found


def convert_dat(text, base, name, values):
    """AMI の base の dat（ami_dat.py の出力）を、pak256 の name の dat にする。セルの並びは AMI のまま。
    values は dat のキーの差し替えで、AMI の dat に無いキーは止める。
    AMI の clip_below の行は持ち込まない（AMI は自分の絵で決めるが、pak256 はどの高架も切る。#1044）。"""
    source = text.splitlines()
    obj = next((line for line in source if line.startswith("obj=")), "obj=way")
    lines = [
        f"# {name}: tools/ami_way.py が way.json と AMI の道具（{base} の並び）から書き出す。手で直さない",
        obj, f"name={name}", f"copyright={COPYRIGHT}", f"cell_size={CELL_SIZE}",
    ]
    skip = ("#", "obj=", "name=", "copyright=", "clip_below=")
    left = dict(values)
    for line in source:
        if not line or line.startswith(skip):
            continue
        key = line.split("=", 1)[0]
        if key in left:
            line = f"{key}={left.pop(key)}"
        # 絵の参照（icon=> base.0.0、image[..]=base.r.c,x,y）のシート名を差し替える
        lines.append(re.sub(rf"(?<=[=> ]){re.escape(base)}(?=\.\d)", name, line))
    if left:
        die(f"AMI の dat に無いキー: {' '.join(left)}")
    stray = [line for line in lines if re.search(r"(?<=[=> ])ami_\w+\.\d", line)]
    if stray:
        die(f"AMI の絵の参照が残る: {stray[0]}")
    return "\n".join(lines) + "\n"


def has_commit(repo, commit):
    return subprocess.run(["git", "-C", repo, "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True).returncode == 0


def prepare_ami(repo, commit):
    """build/ami_way/ami/ に AMI を clone し（共有の checkout には書かない）、commit を取り出して addons/ami を返す。"""
    clone = os.path.join(WORK, "ami")
    if not os.path.isdir(os.path.join(clone, ".git")):
        shutil.rmtree(clone, ignore_errors=True)
        os.makedirs(WORK, exist_ok=True)
        ami_env.run(["git", "clone", "--shared", "--no-checkout", repo, clone], timeout=ami_env.TIMEOUT_GIT)
    # --shared の clone は元の物を直に見るので、無いのは手元の checkout が GitHub から取り直していないとき
    if not has_commit(clone, commit):
        print(f"[ami_way] {commit} が手元の AMI に無いので {AMI_URL} から取る", flush=True)
        ami_env.git(clone, "fetch", "--no-tags", AMI_URL, commit, capture=False)  # 取った物は clone の側にだけ入る
    ami_env.git(clone, "checkout", "--detach", "--force", commit, capture=False)
    return os.path.join(clone, "addons", "ami")


def ami_dat_text(ami, env, base, kind="road"):
    """AMI の ami_dat.py の、base の dat（256 の倍率）。kind で呼ぶ関数を選ぶ。"""
    code = ("import sys, ami_dat, catalog\nb, kind = sys.argv[1], sys.argv[2]\n"
            "way = b.rsplit('_', 1)[0]\n"
            # 踏切の dat は、物の名前と別の名前のシートを指すので、base にそろえる
            "if kind == 'crossing':\n"
            "    t, r = catalog.CROSSINGS[b]\n"
            "    text = ami_dat.crossing_dat_text(b, t.way, r, catalog.crossing_sheet(r)).replace(catalog.crossing_sheet(r) + '.', b + '.')\n"
            "elif kind == 'rail_crossing':\n"
            "    n, t = catalog.NARROW_RAIL_CROSSINGS[b]\n"
            "    text = ami_dat.narrow_rail_crossing_dat_text(b, n, t).replace(catalog.NARROW_CROSSING_RAIL_SHEET + '.', b + '.')\n"
            "elif kind == 'canal_crossing':\n"
            "    w = catalog.CANAL_CROSSINGS[b]\n"
            "    text = ami_dat.canal_crossing_dat_text(b, w).replace(catalog.canal_crossing_sheet(w) + '.', b + '.')\n"
            "elif kind == 'canal_elevated':\n"  # 地上の運河の並びに、手前の絵の行（奥の絵の 4 行下）を足す。雪の絵は 8 行下になる
            "    ami_dat.sheet_rows.canal_snow_rows = lambda front: ami_dat.sheet_rows.way_snow_rows(True)\n"
            "    text = ami_dat.dat_text(b, b, front=True)\n"
            "elif kind in ('bridge', 'monorail_bridge', 'canal_bridge'): text = ami_dat.bridge_dat_text(b, way, b)\n"
            "elif kind in ('tunnel', 'monorail_tunnel', 'canal_tunnel'): text = ami_dat.tunnel_dat_text(b, way, b)\n"
            "elif kind == 'pier': text = ami_dat.pier_dat_text(b, b)\n"
            "elif kind in ('catenary', 'tram_catenary'): text = ami_dat.wall_dat_text(b, b, catenary=True, tram=kind == 'tram_catenary')\n"
            "elif kind == 'depot': text = ami_dat.depot_dat_text(next(d for d in catalog.DEPOTS if d.name == b))\n"
            # front: 高架の欄干の手前の側を車両の前に描く（描き分けの front_row と合わせる）
            "else: text = ami_dat.dat_text(b, b, front=True if kind == 'elevated' else None)\n"
            "sys.stdout.buffer.write(text.encode())")
    # 道路の高架などの dat は、同じ名前の線路の kind と同じ関数で作る
    return ami_env.run([sys.executable, "-X", "utf8", "-c", code, base, kind.removeprefix("road_")], cwd=os.path.join(ami, "blender"),
                            env=env, capture=True)


def write_dat(ami, env, name, path):
    spec = load_spec(path)
    text = ami_dat_text(ami, env, spec["base"], spec["kind"])
    values = dict(spec["dat"])
    if spec.get("kind") in CROSSING_KINDS:
        for i, (_, _, way) in enumerate(way_files(path, spec)):
            values[f"speed[{i}]"] = way["dat"]["topspeed"]
    if spec["kind"] == "monorail_bridge":
        values["pillar_distance"] = MONO_PILLARS[spec["pillar"]]
    max_length = values.pop("max_length", None) if spec["kind"] in BRIDGE_KINDS else None  # 橋の 1 本の長さの上限（#1364）。AMI の dat に無い行なので、差し替えでなく足す
    text = convert_dat(text, spec["base"], name, values)
    if max_length is not None:
        text = text.replace(f"cell_size={CELL_SIZE}\n", f"cell_size={CELL_SIZE}\nmax_length={max_length}\n", 1)
    if spec.get("kind") == "rail_crossing":  # 雪のセル（#1667）
        try:
            text = ami_way_hooks.rail_crossing_snow(text)
        except ValueError as e:
            die(f"{name}: {e}")
    if ami_way_hooks.fixed_drawbridge(spec):  # 狭軌・広軌 × 運河
        # 水路を waytype[0] にし（番号の小さい方が [0]。#636）、閉じた絵も下りた床にする（#974）
        text = ami_way_hooks.always_down(ami_way_hooks.water_first(text))
    if spec.get("kind") in ("bridge", "road_bridge", "canal_bridge"):
        try:
            text = ami_way_hooks.canal_deck_dat(ami_way_hooks.bridge_front(text.rstrip("\n")) + "\n", spec["kind"])
        except ValueError as e:
            die(f"{name}: {e}")
    if spec.get("kind") == "canal_elevated":
        try:
            text = ami_way_hooks.canal_deck_dat(text, spec["kind"])
        except ValueError as e:
            die(f"{name}: {e}")
    # 高架の線路の曲がりの絵は、AMI の dat が初めから斜めと別のコマ（5〜8 列）を指す
    if spec.get("kind") == "monorail_elevated" or (spec.get("trim_ends") and spec.get("kind") == "track"):
        try:
            text = ami_way_hooks.corner_cells(text)
        except ValueError as e:
            die(f"{name}: {e}")
    if spec.get("kind") in ("catenary", "tram_catenary"):
        try:
            text = ami_way_hooks.close_diagonal_dat(text, name)
        except ValueError as e:
            die(f"{name}: {e}")
    out = os.path.join(os.path.dirname(path), name + ".dat")
    os.makedirs(WORK, exist_ok=True)
    stage = os.path.join(WORK, name + ".dat.tmp")  # 置き場（git の管理下）に書きかけを残さない
    with open(stage, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(stage, out)
    print(f"[ami_way] {os.path.relpath(out, ROOT)}", flush=True)


def icon_deps(name, found):
    """name のアイコンとカーソルを作るときに、絵を読むほかの物の名前（トンネルは中の way、架線は下に敷く道）。
    下に敷く道は、今の icons_config.json の範囲（under を持つ組が match だけの 2 件）で、AMI の icons_config.Config.resolve の
    under と同じ答えになる。resolve は後の組が勝ち、dat の条件も見るが、ここは合う組の under を全部集め、dat の条件は見ない
    （under を持つ組や speed_of の組を足すときは、この関数も合わせる）。resolve の under がここに無ければ、icons.py がその dat を読めずに
    描画が失敗する（draw_icons はここに挙げた物の dat だけを写す）ので、黙って古い絵が残ることはない（#469）。
    resolve は AMI の取り出しと全部の dat の読み込みが先に要るが、これは描く物を選ぶ段階（render_order・done_state）でも
    呼ぶので、AMI の口は使わない（#411 で確かめた。AMI_COMMIT を上げるとき resolve の under の決め方が変わっていないか見る）。"""
    spec = load_spec(found[name])
    deps = [spec["dat"]["way"]] if spec.get("kind") in TUNNEL_KINDS else []
    with open(ICONS_CONFIG, encoding="utf-8") as f:
        rules = json.load(f)["corners"]
    deps += [r["under"] for r in rules if r.get("under") and fnmatch.fnmatchcase(name, r.get("match", "*"))]
    missing = [d for d in deps if d not in found]
    if missing:
        die(f"{name} のアイコンが読む物が infra/ に無い: {' '.join(missing)}")
    return deps


def level_ground(name, found):
    """name の床の上の砂利の線路の灰色をそろえるときに、シートを読む地上の線路の名前（rail_leveler。#954）。読まない物は None。
    高架・橋の dat は地上の線路を指さず icon_deps に入らないので、描く順（render_order・waits_for）と描き直しの判定（done_state）で別に見る。"""
    if load_spec(found[name]).get("kind") not in set(RAIL_KINDS) & set(ami_way_hooks.DECK_KINDS):
        return None
    way = load_spec(found[name]).get("ground") or re.sub(r"_(elev|bridge|tunnel)$", "", name)
    if way not in found:
        die(f"{name} の灰色をそろえる範囲を読む地上の線路が infra/ に無い: {way}")
    return way


def ground_sheet(name, found):
    """name を描くときにシートを読む地上の道の名前。灰色をそろえる線路（level_ground）と、モノレールの橋（端の境の帯に写す軌道。
    extend_bridge_ends）。読まない物は None。描く順・描き直しの判定・redraw_check.py が見る。"""
    if load_spec(found[name]).get("kind") != "monorail_bridge":
        return level_ground(name, found)
    way = re.sub(r"_bridge$", "", name)
    if way == name or way not in found:
        die(f"{name} の端の境に写す地上の軌道が infra/ に無い: {way}")
    return way


def draw_icons(ami, env, blender, name, found, sheet):
    """name のシート sheet のアイコンとカーソルを、AMI の icons.py と icons_config.json（規格は site/spec/gui.md）で書く。
    icons.py はシートをその場で書き換えるので、描画の作業フォルダの写し（シートと dat）に書いてから sheet に戻す。"""
    work = os.path.join(os.path.dirname(sheet), "icons")
    for n in [name, *icon_deps(name, found)]:
        folder = os.path.join(work, n)
        os.makedirs(folder, exist_ok=True)
        base = os.path.join(os.path.dirname(found[n]), n)
        shutil.copyfile(sheet if n == name else base + ".png", os.path.join(folder, n + ".png"))
        with open(base + ".dat", encoding="utf-8") as f:
            text = f.read()
        with open(os.path.join(folder, n + ".dat"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    with open(ICONS_CONFIG, encoding="utf-8") as f:
        config = dict(json.load(f), root=".", path="{name}")
    path = os.path.join(work, "config.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f)
    log = os.path.join(work, "icons.log")
    cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1",
           "--python", os.path.join(ami, "blender", "icons.py"), "--", name]
    check_icons_log(run_blender(cmd, work, dict(env, ICONS_CONFIG=path), log), name, log)
    shutil.copyfile(os.path.join(work, name, name + ".png"), sheet)


def check_icons_log(text, name, log):
    """icons.py は読むシートが無くても終了コード 0 なので、書いた行があり、飛ばした行が無いことを見る。
    飛ばした行の判定は ami_env.parse_icons_missing と同じ物を使う（#411。2 か所で持たない）。"""
    lines = [line for line in text.splitlines() if line.startswith("[icon]")]
    if ami_env.parse_icons_missing(text) is not None or f"[icon] wrote {name}.png" not in lines:
        die(f"{name} のアイコンを書けない（ログ {log}）")


def with_threads(cmd, held):
    """Blender（cmd[0]）の直後に、取った枠の数に合わせた --threads を足す（#798）。AMI の描き（Eevee）は指定が無いと 1 本で 1.4 コアほど使う。
    測り（4 個を並べた描き）: CPU の時間が約 15% 減り、全体の時間は変わらず、描いた絵は画素まで同じ。"""
    return [cmd[0], "--threads", str(slots.threads(held)), *cmd[1:]]


def run_blender(cmd, cwd, env, log):
    """描画の枠を 1 つ取って Blender を動かし、ログの中身を返す。枠は AMI の作業者と分け合う。"""
    import render_slots
    import sheet_settings

    opts = priority.popen_opts()  # 知らない SHEET_PRIORITY は、枠を取って描く前に止める
    cmd = with_threads(cmd, 1)
    pool = render_slots.SlotPool(sheet_settings.SLOT_DIR, sheet_settings.SLOTS)
    while (slot := pool.try_acquire()) is None:
        time.sleep(5)
    try:
        render_slots.kill_children_with_parent()
        with open(log, "wb") as f:
            try:
                with subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT, **opts) as r:
                    try:
                        priority.full_speed(r)
                        r.wait(timeout=RENDER_TIMEOUT)
                    except BaseException:  # 時間切れ・Ctrl+C。枠を返す前に止める
                        r.kill()
                        raise
            except subprocess.TimeoutExpired:
                die(f"{RENDER_TIMEOUT} 秒で描き終わらない（ログ {log}）")
    finally:
        slot.release()
    with open(log, encoding="utf-8", errors="replace") as f:
        text = f.read()
    # Blender は例外でも終了コード 0 のことがあるので、--python-exit-code とログの Traceback の両方で見る
    if r.returncode != 0 or "Traceback" in text:
        die(f"Blender が失敗（終了コード {r.returncode}。ログ {log}）")
    return text


def file_hash(path):
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def child_env_hash():
    """描画の環境を決める ami_env.child_env と SCRUB の指紋。ami_env.py は描画と関わらない直しがありうるので、
    TOOL_FILES のようにファイルごとは見ない。"""
    text = inspect.getsource(ami_env.child_env) + repr(ami_env.SCRUB)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def done_state(name, found, commit):
    """シートを決める元と、置き場のシート。描き終えた印（.done.json）と全部同じなら、描き直さない。"""
    path = found[name]
    spec = load_spec(path)
    folder = os.path.dirname(path)
    sources = [os.path.join(os.path.dirname(found[d]), d) for d in icon_deps(name, found)]
    ground = ground_sheet(name, found)
    if isinstance(spec.get("dims"), str):  # way.json からの相対のファイルは、中身を比べる
        with open(os.path.join(folder, spec["dims"]), encoding="utf-8") as f:
            spec["dims"] = json.load(f)
    ways = way_files(path, spec) if spec.get("kind") in CROSSING_KINDS else []
    return {
        "spec": spec, "ami_commit": commit,
        # 踏切が下地に写す道のシートと、寸法を借りる道の way.json（dims のファイルの中身も）
        "ways": [[file_hash(os.path.join(d, n + ".png")), dict(w, dims=ami_way_hooks.dims_of(w, os.path.join(d, "way.json")))]
                 for n, d, w in ways],
        # 絵を変える差し替えは pak256 の側の道具にもある
        "tools": {n: file_hash(os.path.join(HERE, n)) for n in TOOL_FILES},
        "child_env": child_env_hash(),
        "icons_from": [[file_hash(s + ext) for ext in (".png", ".dat")] for s in sources],  # アイコンの絵を読む物
        # 床の上の線路の灰色をそろえる範囲（rail_leveler。#954）と、橋の端の境の帯（extend_bridge_ends。#1253）に読む、地上の道のシート
        "ground": file_hash(os.path.join(os.path.dirname(found[ground]), ground + ".png")) if ground else None,
        # 坑口の土の裾の草と雪の模様（mound_mouths。#1353）に読む、地面の絵
        "climate": file_hash(os.path.join(ROOT, ami_way_mound.GROUND)) if spec.get("mound") else None,
        "sheet": file_hash(os.path.join(folder, name + ".png")),
    }


def done_path(name):
    return os.path.join(WORK, "out", name, ".done.json")


def is_done(name, found, commit):
    try:
        with open(done_path(name), encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return False
    state = done_state(name, found, commit)
    return state["sheet"] is not None and saved == state


def mark_done(name, path, state):
    """state は描く前に取った done_state。描いている間に元が変われば、次に描き直す。"""
    stage = done_path(name) + ".tmp"
    os.makedirs(os.path.dirname(stage), exist_ok=True)
    sheet = file_hash(os.path.join(os.path.dirname(path), name + ".png"))
    with open(stage, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(state, sheet=sheet), f, ensure_ascii=False)
    os.replace(stage, done_path(name))


def place_sheet(sheet, dst, finish=None):
    """描いたシートを、後の加工まで描画の作業フォルダで済ませてから、置き場のシートと置き換える。"""
    stage = os.path.join(os.path.dirname(sheet), "stage.png")
    shutil.copyfile(sheet, stage)
    if finish:
        finish(stage)
    os.replace(stage, dst)


def level_sheet(sheet, mask=None, level=greys.level_steps, outside=None):
    """シートの灰色を、本体の 8 段きざみでまだらにならない色へそろえる（level は灰色をそろえる関数。既定は greys.level_steps（#942）、
    砂利の線路は ami_way_hooks.level_track（#954））。mask（シートと同じ大きさの白黒の絵のパス）があれば、白い所だけをそろえ（#953）、
    黒い所には outside（省くと何もしない。床の上の砂利の線路は rail_leveler の返す関数）をかける。"""
    import numpy as np
    from PIL import Image

    if not os.path.isfile(sheet) or (mask and not os.path.isfile(mask)):
        die(f"灰色をそろえるシートが描かれていない: {sheet} {mask or ''}")
    with Image.open(sheet) as img:
        rgb = np.asarray(img.convert("RGB"))
    out = level(rgb)
    if mask:
        with Image.open(mask) as img:
            own = np.asarray(img.convert("RGB"))
        if own.shape != rgb.shape:
            die(f"部品のマスクの大きさがシートと違う: {mask}")
        # 透明の色（231,255,255）は白に近いので、3 色とも同じ画素だけを部品とみなす
        own = (own[..., 0] >= 128) & (own[..., 0] == own[..., 2])
        out = np.where(own[..., None], out, outside(rgb) if outside else rgb)
    Image.fromarray(out).save(sheet)


def front_cells(dat):
    """dat の手前の絵（front で始まるキー）が指す升 {(行, 列)}。"""
    return {way_icons.cell_of(value) for key, value in way_icons.read_dat(dat).items() if key.startswith("front") and value != "-"}


def tint_sheet(sheet, mask, lines=(), line_cut=None, **kw):
    """シートの、部品のマスク mask（ami_way_deck.own_mask の白）の画素を会社の色にする（playercolor.tint）。
    lines は、壁の上の点線をつなぐ升 (行, 列) の集まり（playercolor.top_line。手前の絵の升）。"""
    import numpy as np
    from PIL import Image

    if not os.path.isfile(mask):
        die(f"会社の色のマスクが描かれていない: {mask}")
    with Image.open(sheet) as img:
        rgb = np.asarray(img.convert("RGB"))
    with Image.open(mask) as img:
        own = np.asarray(img.convert("RGB"))
    if own.shape != rgb.shape:
        die(f"会社の色のマスクの大きさがシートと違う: {mask}")
    own = (own[..., 0] >= 128) & (own[..., 0] == own[..., 2])   # 透明の色（231,255,255）は白に近いので除く
    out = playercolor.tint(rgb, own, **kw)
    for row, col in sorted(lines):
        box = np.s_[row * CELL_SIZE:(row + 1) * CELL_SIZE, col * CELL_SIZE:(col + 1) * CELL_SIZE]
        out[playercolor.top_line(rgb, own, line_cut, box)] = playercolor.PC1[kw["steps"][-1]]
    Image.fromarray(out).save(sheet)


def finish_cursor(sheet, dat, steps=None, level=True):
    """架線のカーソルの升（dat の cursor）で、AMI の icons.py が 1 だけずらした会社の色を戻し、札の灰色をそろえる（#1708）。
    ほかの升はカーソルを描く前にそろえ終えているので、触らない。"""
    import numpy as np
    from PIL import Image

    row, col = way_icons.cell_of(way_icons.read_dat(dat)["cursor"])
    box = np.s_[row * CELL_SIZE:(row + 1) * CELL_SIZE, col * CELL_SIZE:(col + 1) * CELL_SIZE]
    with Image.open(sheet) as img:
        rgb = np.array(img.convert("RGB"))
    rgb[box] = playercolor.unshift(rgb[box], steps or playercolor.TINT_STEPS)
    if level:
        rgb[box] = ami_way_hooks.level_track(rgb[box])
    Image.fromarray(rgb).save(sheet)


def level_broad(rgb):
    """坑口の部品の灰色をそろえる関数（level_sheet の level に渡す）。広い坑口の行（4 行目から。0 始まり。#1007）は、そろえた点の端数も
    周りに合わせる（口の中のなめらかな床で点に見える）。1 マスの坑口の行は、端数をそのまま残して画素を変えない。"""
    import numpy as np

    single = 4 * CELL_SIZE
    parts = [greys.level_steps(rgb[:single])]
    if rgb.shape[0] > single:
        parts.append(greys.level_steps(rgb[single:], tidy=True))
    return np.concatenate(parts)


def rail_leveler(name, spec, found):
    """高架・橋・坑口の床の上の、砂利の線路の所だけの灰色をそろえる関数（level_sheet の outside に渡す。#954）。"""
    import numpy as np
    from PIL import Image

    way = level_ground(name, found)
    folder = os.path.dirname(found[way])
    with Image.open(os.path.join(folder, way + ".png")) as img:
        ground = np.asarray(img.convert("RGB"))
    cells = ami_way_hooks.BRIDGE_CELLS if spec["kind"] == "bridge" else ami_way_hooks.ELEVATED_CELLS
    if spec["kind"] == "tunnel":
        dats = os.path.join(os.path.dirname(found[name]), name + ".dat"), os.path.join(folder, way + ".dat")
        cells = [(dat_cell(dats[0], f"backimage[{face}{end}][{season}]"), dat_cell(dats[1], f"image[{direction}][0]"))  # 口の中は雪の絵でも夏のまま
                 for end in mouth_ends(dats[0]) for face, (direction, _, _) in ami_way_hooks.MOUTH_FACES.items() for season in (0, 1)]
    return lambda rgb: ami_way_hooks.level_track_in(rgb, ground, cells)


GROUND_STAMP = ".ground.txt"  # 型に使った地上のシートの控え（<物の名前>.ground.txt。#1598）


def ground_stamp(name, found):
    """name が型に使う地上のシート（ground_sheet）の控えの中身「<地上の道の名前> <画素の指紋>」。使わない物は None。
    PNG のバイトは同じ絵でも変わるので、画素から取る。アイコンとカーソルの升は型に使わないので除く
    （速さの数字だけ直したアイコンで、描き直しを求めない）。test_ami_way.py が今のシートと比べて、描き直しの忘れを見つける。"""
    way = ground_sheet(name, found)
    if way is None:
        return None
    from PIL import Image

    folder = os.path.dirname(found[way])
    with Image.open(os.path.join(folder, way + ".png")) as img:
        rgb = img.convert("RGB")
    dat = way_icons.read_dat(os.path.join(folder, way + ".dat"))
    for key in ("icon", "cursor"):
        row, col = way_icons.cell_of(dat[key])
        rgb.paste((0, 0, 0), (col * CELL_SIZE, row * CELL_SIZE, (col + 1) * CELL_SIZE, (row + 1) * CELL_SIZE))
    return f"{way} {hashlib.sha256(repr(rgb.size).encode() + rgb.tobytes()).hexdigest()}\n"


def mouth_ends(dat):
    """坑口の dat の、絵のキーの添字の並び。隣どうしに並べた坑口がつながる絵（l・r・m。#1007）を持たない物は ("",)。"""
    with open(dat, encoding="utf-8") as f:
        text = f.read()
    return tuple(end for end in ("", "l", "r", "m") if not end or f"backimage[n{end}][0]=" in text)


def dat_cell(dat, key):
    """dat の絵の参照 key（例 backimage[w][0]）が指すシートのセル (行, 列)。"""
    with open(dat, encoding="utf-8") as f:
        m = re.search(rf"^{re.escape(key)}=\S+?\.(\d+)\.(\d+)(?:,|$)", f.read(), re.M)
    if not m:
        die(f"{os.path.basename(dat)} に {key} が無い")
    return int(m[1]), int(m[2])


def compose_bridge_walls(sheet, dat):
    """橋のシートの端の手前の絵に、欄干の下の壁を写す（ami_way_hooks.bridge_wall_front。#1556）。"""
    import numpy as np
    from PIL import Image
    with Image.open(sheet) as im:
        rgb = np.array(im.convert("RGB"))
    with open(dat, encoding="utf-8") as f:
        text = f.read()
    Image.fromarray(ami_way_hooks.bridge_wall_front(rgb, text)).save(sheet, optimize=True)


def compose_close_diagonals(sheet, dat):
    """架線のシートに、近い斜めのコマ（ami_way_hooks.close_diagonal_sheet）を足す（#1417）。元の斜めのコマは dat の指定から読む。"""
    import numpy as np
    from PIL import Image
    cells = {(side, key): dat_cell(dat, f"{side}diagonal[{key}]") for side in ("back", "front") for key in ("sw", "nw", "ne", "se")}
    with Image.open(sheet) as im:
        rgb = np.asarray(im.convert("RGB"))
    Image.fromarray(ami_way_hooks.close_diagonal_sheet(rgb, cells, CELL_SIZE)).save(sheet)


def paste_corner_cells(sheet, corners):
    """高架のモノレールの曲がりのコマ（辺ごとの門）を、corners の斜めの列 0〜3 から sheet の列 5〜8 へ写す（pak256 #333）。
    corners は ami_way_blender.py が、斜めの門の直しを外して斜めのコマだけを描いたシート。夏（2 行）と雪（6 行）。"""
    from PIL import Image
    if not os.path.isfile(corners):
        die(f"曲がりのコマのシートが描かれていない: {corners}")
    with Image.open(sheet) as im:
        out = im.convert("RGB")
    with Image.open(corners) as im:
        source = im.convert("RGB")
    for row in (2, 6):
        for col in range(4):
            box = (col * CELL_SIZE, row * CELL_SIZE, (col + 1) * CELL_SIZE, (row + 1) * CELL_SIZE)
            out.paste(source.crop(box), ((col + ami_way_hooks.CORNER_COLUMN) * CELL_SIZE, row * CELL_SIZE))
    out.save(sheet)


def compose_piers(sheet, name, spec, found, drawn, pier_text):
    """高架の道の絵（sheet を書き換える）の下に、橋脚を描き込む（pak256 #480）。drawn は描画の作業フォルダの src256/ で、
    <name>_pier.png が梁の付いた中央の柱、<name>_legs.png が梁の無い柱（どちらも AMI の橋脚のシート）。直線と坂は
    梁の無い柱を床の端寄りに左右 2 本（橋脚のシートがタイルの両端に柱を持つので、1 タイルに 4 本）、ほか（曲がり・分岐・斜め・行き止まり）は中央の柱。pier_text は橋脚の dat（セルの並び）。"""
    from PIL import Image, ImageChops
    with open(os.path.join(os.path.dirname(found[name]), name + ".dat"), encoding="utf-8") as f:
        deck_text = f.read()
    try:
        plan = ami_way_hooks.pier_plan(deck_text, pier_text)
    except ValueError as e:
        die(f"{name}: {e}")
    clear = (231, 255, 255)  # makeobj の透明の色

    def opaque(image):
        r, g, b = ImageChops.difference(image, Image.new("RGB", image.size, clear)).split()
        return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v else 0)

    def set_of(mask):
        box = mask.getbbox()
        if not box:
            return set()
        px = mask.load()
        return {(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2]) if px[x, y]}

    def read(path):
        if not os.path.isfile(path):
            die(f"橋脚のシートが描かれていない: {path}")
        with Image.open(path) as im:
            return im.convert("RGB")

    out = read(sheet)
    piers, legs = (read(os.path.join(drawn, f"{name}_{kind}.png")) for kind in ("pier", "legs"))
    for (row, col), ((pier_row, pier_col), axis) in plan.items():
        box = (col * CELL_SIZE, row * CELL_SIZE, (col + 1) * CELL_SIZE, (row + 1) * CELL_SIZE)
        deck = out.crop(box)
        cell = Image.new("RGB", deck.size, clear)
        source = (pier_col * CELL_SIZE, pier_row * CELL_SIZE, (pier_col + 1) * CELL_SIZE, (pier_row + 1) * CELL_SIZE)
        shifts = ami_way_hooks.leg_shifts(axis, spec["pier"]["offset"]) if axis else [(0, 0)]
        part = (legs if axis else piers).crop(source)
        unders = ami_way_hooks.leg_unders(axis) if axis else [(0, 0)]
        for dx, dy in shifts:
            for ux, uy in unders:
                cell.paste(part, (dx + ux, dy + uy + ami_way_hooks.PIER_DROP), opaque(part))
        cell.paste(deck, (0, 0), opaque(deck))
        if axis is None:  # 中央の柱の升は、足元につながらない梁の端を捨てる（#1300）
            shown = set_of(ImageChops.subtract(opaque(cell), opaque(deck)))
            for q in ami_way_hooks.floating_pier(shown):
                cell.putpixel(q, clear)
        out.paste(cell, box)
    if spec.get("kind") in ("elevated", "road_elevated"):
        trim_corner_tips(out, deck_text, opaque, set_of, clear)
    out.save(sheet)


def trim_corner_tips(out, deck_text, opaque, set_of, clear):
    """高架の直線の角の先で、曲がりの外に出る床の画素を消す（pak256 #1300）。out は橋脚を重ねた後のシートで、書き換える。
    消すのは後ろの絵だけ。手前の絵（欄干）まで消すと、直線の並びの継ぎ目に隣の絵の目地がのぞき、線が 1 本増える。"""
    cells, backs = {}, {}
    for front, kind, ribi, season, row, col in re.findall(
            r"^(front)?(image|diagonal)\[([^\]]+)\]\[(\d)\]=\S+?\.(\d+)\.(\d+)", deck_text.replace("\r", ""), re.M):
        key, place = (kind, ribi, int(season)), (int(col) * CELL_SIZE, int(row) * CELL_SIZE)
        cells.setdefault(key, []).append(place)
        if not front:
            backs[key] = place
    pictures = {key: set().union(*(set_of(opaque(out.crop((x, y, x + CELL_SIZE, y + CELL_SIZE)))) for x, y in places))
                for key, places in cells.items()}
    try:
        tips = ami_way_hooks.corner_tips(pictures)
    except ValueError as e:
        die(str(e))
    for (ribi, season), pixels in tips.items():
        x0, y0 = backs[("image", ribi, season)]
        for x, y in pixels:
            out.putpixel((x0 + x, y0 + y), clear)


def mound_mouths(sheet, name, found, parts, cover):
    """坑口の上の面を、cover（way.json の mound）の形に塗り替える（sheet を書き換える。ami_way_mound.py。#1353）。parts は、Blender が描いた素材の置き場。
    灰色をそろえた後、アイコンの前に呼ぶ（カーソルもこの形になる）。口の中と線路は変えない。"""
    import numpy as np
    from PIL import Image
    dat = os.path.join(os.path.dirname(found[name]), name + ".dat")
    at = lambda face, end, season, front: dat_cell(dat, f"{'front' if front else 'back'}image[{face}{end}][{season}]")
    images = []
    for path in (sheet, os.path.join(ROOT, ami_way_mound.GROUND)):
        with Image.open(path) as im:
            images.append(np.asarray(im.convert("RGB")))
    Image.fromarray(ami_way_mound.apply(*images, parts, at, mouth_ends(dat), cover)).save(sheet)


def extend_mouths(sheet, name, found):
    """坑口の奥の絵の隣との境の帯に、中の way の直線の絵を写す（sheet を書き換える。pak256 #431）。
    本体は拡大表示で、境の道の絵を切り抜くと 1px おきに抜けるので、下になる口の奥の絵に同じ画素を持たせる。
    夏と雪の絵の両方に、同じ季節の way の絵を写す。"""
    from PIL import Image
    way = load_spec(found[name])["dat"]["way"]
    canal = load_spec(found[name])["kind"] == "canal_tunnel"
    tunnel_dat = os.path.join(os.path.dirname(found[name]), name + ".dat")
    way_folder = os.path.dirname(found[way])
    way_dat = os.path.join(way_folder, way + ".dat")
    clear = (231, 255, 255)  # makeobj の透明の色
    with Image.open(sheet) as im:
        out = im.convert("RGB")
    with Image.open(os.path.join(way_folder, way + ".png")) as im:
        source = im.convert("RGB")
    px, wp = out.load(), source.load()
    for face, (direction, _, _) in ami_way_hooks.MOUTH_FACES.items():
        for end, season in ((e, s) for e in mouth_ends(tunnel_dat) for s in (0, 1)):
            row, col = dat_cell(tunnel_dat, f"backimage[{face}{end}][{season}]")
            way_row, way_col = dat_cell(way_dat, f"image[{direction}][{season}]")
            for x, y, wx, wy in ami_way_hooks.mouth_seam(face):
                color = wp[way_col * CELL_SIZE + wx, way_row * CELL_SIZE + wy]
                if canal and color[2] - color[0] < 24 and not ami_way_hooks.beyond_seam(face, x, y):
                    continue  # 運河の笠石と岸は境の外の 1 行だけ（両方の行に写すと、口の外が海のとき太い線が残る。#1222）
                if color != clear:
                    px[col * CELL_SIZE + x, row * CELL_SIZE + y] = color
    out.save(sheet)


def extend_bridge_ends(sheet, name, found):
    """モノレールの橋の、地上の道が画面の手前へ続く端の絵（BRIDGE_END_KEYS）の、隣との境に、地上の軌道の直線の絵を写す（sheet を
    書き換える。pak256 #1253）。坑口（extend_mouths）と同じく、本体が境で道の絵を切り抜くときに抜ける画素に、地面が点で透けるのを覆う。
    写す画素は ami_way_hooks.bridge_seam。坑口の帯より狭いのは、隣が曲がり・分岐のときに、等倍で桁の外や桁の上に見える画素を出さないため。"""
    from PIL import Image
    way = ground_sheet(name, found)
    bridge_dat = os.path.join(os.path.dirname(found[name]), name + ".dat")
    way_folder = os.path.dirname(found[way])
    dat = os.path.join(way_folder, way + ".dat")
    with Image.open(sheet) as im:
        out = im.convert("RGB")
    with Image.open(os.path.join(way_folder, way + ".png")) as im:
        source = im.convert("RGB")
    with open(dat, encoding="utf-8") as f:
        way_text = f.read()

    def cell(row, col):
        return source.crop((col * CELL_SIZE, row * CELL_SIZE, (col + 1) * CELL_SIZE, (row + 1) * CELL_SIZE)).load()

    for face, (direction, _, _) in ami_way_hooks.MOUTH_FACES.items():
        for season in (0, 1):
            straight = cell(*dat_cell(dat, f"image[{direction}][{season}]"))
            others = [cell(*at) for at in ami_way_hooks.cells_toward(way_text, face, season)]
            seam = ami_way_hooks.bridge_seam(face, straight, others)
            for key in ami_way_hooks.BRIDGE_END_KEYS:
                row, col = dat_cell(bridge_dat, f"{key}[{face}][{season}]")
                for x, y, color in seam:
                    out.putpixel((col * CELL_SIZE + x, row * CELL_SIZE + y), color)
    out.save(sheet)


def render_env(env, kind):
    """kind の物を描く環境。AMI の Boolean の結果の使い回し（AMI #557）は、線路のトンネル（tunnel）だけ切る。描く前に材質を
    差し替える坑口の雪の絵が変わる（内壁の上の辺に明るい筋が出た。pak256 #558）。ほかの kind は使い回しても画素が同じ（#596）。"""
    return dict(env, SHEET_BOOL_CACHE="0" if kind == "tunnel" else "1")


def render(ami, env, blender, name, found):
    """Blender で name のシートを描き、物のフォルダに写す。"""
    path = found[name]
    spec = load_spec(path)
    if spec["kind"] == "depot":
        print(f"[ami_way] {name} の絵は {DEPOT_RENDER} が描く（ここでは dat だけを書く）", flush=True)
        return
    sys.path.insert(0, os.path.join(ami, "..", "..", "tools", "blender"))
    out = os.path.join(WORK, "out", name)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    env = render_env(env, spec["kind"])
    ground = ground_stamp(name, found)  # 描いている間に地上のシートが変わっても、読んだ方を控える
    if spec.get("kind") in CROSSING_KINDS:
        # AMI の踏切は src256/ の道のシートを下地に写す
        src = os.path.join(out, "src256")
        os.makedirs(src)
        for way_name, folder, _ in way_files(path, spec):
            shutil.copyfile(os.path.join(folder, way_name + ".png"), os.path.join(src, way_name + ".png"))
    cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1",
           "--python", os.path.join(HERE, "ami_way_blender.py"), "--", name]
    log = os.path.join(out, "render.log")
    run_blender(cmd, out, dict(env, AMI_ADDON=ami, PAK256_WAY_SPEC=path), log)
    sheet = os.path.join(out, "src256", name + ".png")
    if not os.path.isfile(sheet):
        die(f"シートが描かれていない（ログ {log}）")
    dst = os.path.join(os.path.dirname(path), name + ".png")
    # 踏切の dat には icon が無く、名前も icons_config.json の kinds に当たらないので、アイコンは作らない
    no_icons = spec.get("kind") in CROSSING_KINDS
    icons = None if no_icons else (lambda stage: draw_icons(ami, env, blender, name, found, stage))

    def finish(stage):
        if spec["kind"] in ami_way_hooks.DECK_KINDS:
            # ほかの加工の前にそろえる（カーソルと、角の画素の写しも、そろえた色になる。マスクは描いたままのセルに合う）
            level = level_broad if spec["kind"] in TUNNEL_KINDS else greys.level_steps
            outside = rail_leveler(name, spec, found) if spec["kind"] in RAIL_KINDS else None  # 床の上の線路（#954）
            if "look" in spec and spec["kind"].startswith("road"):  # 床の舗装（#988）。縁石・歩道・白線は変えない
                outside = functools.partial(ami_way_hooks.pave, only=True, lift=spec["kind"] != "road_tunnel")
            if spec["kind"] in ("canal_tunnel", "canal_elevated", "canal_bridge"):  # 水面と笠石（#1222・#1276）
                outside = ami_way_hooks.level_canal
            level_sheet(stage, os.path.join(out, "src256", name + "_deck.png"), level=level, outside=outside)
            if "pier" in spec:  # 橋脚は後で床の下に重ねるので、重ねる前にそろえる。シートの全部が自分の部品
                for kind in ("pier", "legs"):
                    level_sheet(os.path.join(out, "src256", f"{name}_{kind}.png"))
        if spec.get("mound"):
            mound_mouths(stage, name, found, os.path.join(out, "mound"), spec["mound"])
        level = ami_way_hooks.road_level(spec["kind"], spec["look"]) if spec["kind"] in ("road", "tram") and "look" in spec else None
        # 土・コンクリート・石畳の路面はアイコンより前に加工する。後だと、カーソルは粒の無い写しのまま残り（#1616）、
        # 灰色そろえが速さの札まで灰色にする（#1681）
        level_first = level not in (None, ami_way_hooks.pave)
        if level_first:
            level_sheet(stage, level=level)
        catenary = spec["kind"] in ("catenary", "tram_catenary") and "look" in spec
        if catenary:  # カーソルより前に会社の色にする（後だと、手前の腕は灰のまま、札の上に柱の色が塗られる。#1708）
            level_sheet(stage, level=ami_way_hooks.level_track)  # 塗る段は、色をそろえた後の明るさで決める
            tint_sheet(stage, os.path.join(out, "src256", name + "_player.png"))  # 柱と腕の会社の色
        cuts = playercolor.deck_cuts(spec["kind"], spec.get("look")) if spec.get("company_color", True) else None  # 高架と橋の桁の側面の会社の色（#1709）
        if cuts:
            deck = functools.partial(tint_sheet, steps=playercolor.DECK_STEPS, cuts=cuts[0], line_cut=cuts[1])
            if spec["kind"].startswith("monorail"):  # 塗る段は、色をそろえた後の明るさで決める（斜めのコマの元も同じに塗る）
                level_sheet(stage)
                corners = os.path.join(out, "src256", name + ".corners.png")
                if spec["kind"] == "monorail_elevated":
                    level_sheet(corners)
                    deck(corners, os.path.join(out, "src256", name + ".corners_player.png"))
            walls = () if spec["kind"].startswith("monorail") else front_cells(os.path.join(os.path.dirname(path), name + ".dat"))
            deck(stage, os.path.join(out, "src256", name + "_player.png"), lines=walls)
        if icons:
            icons(stage)
        if catenary and icons:
            finish_cursor(stage, os.path.join(os.path.dirname(path), name + ".dat"))
        if cuts and icons:
            # モノレールは AMI のカーソルの後に全体をそろえないので、カーソルの升はここでそろえる
            finish_cursor(stage, os.path.join(os.path.dirname(path), name + ".dat"), playercolor.DECK_STEPS,
                          level=spec["kind"].startswith("monorail"))
        if spec["kind"] == "track":  # 角の切り取りより前（切り取りはコマの画素を写すので、後だと写した画素の色がずれる）
            level_sheet(stage, level=ami_way_hooks.level_track)
        if spec["kind"] == "canal" and "look" in spec:  # 笠石の灰色と、水面の青（#988）
            level_sheet(stage, level=ami_way_hooks.level_canal)
        if level and not level_first:  # 路面と敷石の灰色（#988）
            level_sheet(stage, level=level)
        if spec.get("trim_ends"):
            ami_way_trim.trim_file(stage, spec["kind"], bool(spec.get("profile", {}).get("rail_only")), ami_way_trim.has_apron(spec),
                                   ami_way_trim.rail_offset(ami_way_hooks.dims_of(spec, path)))
        if spec.get("kind") == "monorail_elevated":
            paste_corner_cells(stage, os.path.join(out, "src256", name + ".corners.png"))
        # 会社の色を塗るモノレールは塗る前にそろえてある。2 回かけると段がもう 1 つ動くので、ここではかけない（#1709）
        if spec["kind"] in ami_way_hooks.LEVEL_KINDS and not cuts:
            level_sheet(stage)
        # アイコンの後に写す。先に写すと、シートから描くカーソルに境の帯が入り、道の無い地面で線に見える
        if spec.get("kind") in TUNNEL_KINDS:
            extend_mouths(stage, name, found)
        if spec["kind"] == "monorail_bridge":
            extend_bridge_ends(stage, name, found)
        if spec["kind"] in ami_way_hooks.BRIDGE_WALL_KINDS:  # 橋の端の欄干の下の壁を手前の絵にも写す（#1556）
            compose_bridge_walls(stage, os.path.join(os.path.dirname(path), name + ".dat"))
        # AMI のアイコンの後に重ねる（カーソルは道の絵だけで作る。pak256 の 48px のアイコンは下で脚ごと描く）
        if "pier" in spec:
            compose_piers(stage, name, spec, found, os.path.join(out, "src256"),
                          ami_dat_text(ami, env, spec["pier"]["base"], "pier"))
        # アイコンは pak256 の 48px の物に描き直す（AMI の 32px の物は本体が拡大してぼやける。カーソルは AMI の物。#553）。
        # 加工を全部済ませたシートから描くので、道具を単独で流したときと同じ絵になる
        if icons:
            way_icons.write(stage, name, found)
        if spec["kind"] in ("catenary", "tram_catenary"):  # 色をそろえた後の斜めのコマを重ねる（#1417）
            compose_close_diagonals(stage, os.path.join(os.path.dirname(path), name + ".dat"))

    place_sheet(sheet, dst, finish)
    if spec.get("kind") in CROSSING_KINDS and not spec.get("road_below"):
        # 写したセルの控え。道を描き直して踏切を描き忘れると、test_ami_way.py が見つける
        stamp = os.path.splitext(sheet)[0] + ".road_cells.txt"
        shutil.copyfile(stamp, os.path.splitext(dst)[0] + ".road_cells.txt")
    if ground:
        with open(os.path.splitext(dst)[0] + GROUND_STAMP, "w", encoding="utf-8", newline="\n") as f:
            f.write(ground)
    print(f"[ami_way] {os.path.relpath(dst, ROOT)}", flush=True)


def render_order(names, found):
    """ほかの物の絵を読む物は後にする。アイコンが読む物（icon_deps）か地上の道（ground_sheet）がある物、踏切（下地に使う道のシート）の順。"""
    return sorted(names, key=lambda n: 2 if load_spec(found[n]).get("kind") in CROSSING_KINDS
                  else 1 if icon_deps(n, found) or ground_sheet(n, found) else 0)


def select(names, found, kinds):
    """描く物の名前の並び。kinds があれば、way.json の kind で絞る。"""
    picked = render_order(names or found, found)
    if kinds is None:
        return picked
    wanted = [k for k in kinds.split(",") if k]
    unknown = [k for k in wanted if k not in KINDS]
    if unknown or not wanted:
        die(f"--kind は {'・'.join(KINDS)}")
    return [n for n in picked if load_spec(found[n])["kind"] in wanted]


def waits_for(name, found, picked):
    """name より先に描き終わっていなければならない、今回描く物（アイコンが読む物、床の上の線路と橋の端が読む地上の道、踏切の下地の道）。"""
    spec = load_spec(found[name])
    deps = set(icon_deps(name, found)) | {ground_sheet(name, found)}
    if spec.get("kind") in CROSSING_KINDS:
        deps |= {n for n, _, _ in way_files(found[name], spec)}
    return (deps & set(picked)) - {name}


def run(command, picked, found, commit, write, draw, limit=None, force=False, jobs=1):
    """picked を順に処理する。draw するのは描き終えていない物だけで、limit 個まで（飛ばした物は数えない）。
    jobs が 2 以上なら並べて処理する。ほかの物の絵を読む物は、読まれる物（waits_for）が終わってから始める。
    失敗したら新しい物は始めず、流している物が終わってから、その失敗で止まる。"""
    drawn, left = 0, 0
    if command == "render" and force:
        # 先に印を消す。途中で止まっても、--force を外して流し直せば残りを描く
        for name in picked:
            if os.path.isfile(done_path(name)):
                os.remove(done_path(name))
    waits = {n: waits_for(n, found, picked) if jobs > 1 else set() for n in picked}

    def one(name, skip):
        write(name)
        if skip:
            print(f"[ami_way] {name} は描き終えているので飛ばす（描き直すには --force）", flush=True)
        elif command == "render":
            state = done_state(name, found, commit)
            draw(name)
            mark_done(name, found[name], state)

    pending, running, finished, error = list(picked), {}, set(), None
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        while (pending and error is None) or running:
            for name in list(pending):
                if error is not None or len(running) >= jobs:
                    break
                if waits[name] - finished:
                    continue
                pending.remove(name)
                skip = command == "render" and not force and is_done(name, found, commit)
                if command == "render" and not skip and limit is not None and drawn >= limit:
                    left += 1
                    finished.add(name)
                    continue
                drawn += command == "render" and not skip
                running[pool.submit(one, name, skip)] = name
            if running:
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    name = running.pop(future)
                    finished.add(name)
                    exc = future.exception()
                    if exc is not None:  # すぐ出す。最後に上げるのは 1 件目だけなので、2 件目からはここでしか分からない
                        print(f"[ami_way] {name} が失敗（流している物が終わってから止まる）: {exc}", flush=True)
                        error = error or exc
            elif pending and error is None and not any(not (waits[n] - finished) for n in pending):
                die(f"描く順が決まらない（互いに読み合っている）: {' '.join(pending)}")
    if error is not None:
        raise error
    if left:
        print(f"[ami_way] --limit で {left} 個が残った。同じコマンドで続きを描く", flush=True)


def ami_blender(ami):
    """AMI の道具が使う Blender（環境変数 SHEET_BLENDER か、AMI の既定）。"""
    sys.path.insert(0, os.path.join(ami, "..", "..", "tools", "blender"))
    import sheet_settings

    return sheet_settings.BLENDER


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("render", "dat"))
    ap.add_argument("names", nargs="*", help="描く物の名前（省くと全部）")
    ap.add_argument("--kind", help="way.json の kind で絞る（, で区切る）")
    ap.add_argument("--limit", type=int, help="描く数の上限（飛ばした物は数えない）")
    ap.add_argument("--force", action="store_true", help="描き終えた物も描き直す")
    ap.add_argument("--jobs", type=int, default=JOBS, help=f"並べて描く数（既定 {JOBS}。1 は 1 個ずつ）")
    ap.add_argument("--ami-repo", default=os.environ.get("AMI_REPO"))
    ap.add_argument("--blender", help="省くと環境変数 SHEET_BLENDER、無ければ AMI の道具の既定（sheet_settings.BLENDER）")
    a = ap.parse_args()
    priority.level()  # 知らない SHEET_PRIORITY は、途中の物や印を消す前に止める
    priority.full_speed()  # 描いた後の画素の加工（この処理）の分。知らない SHEET_FULL_SPEED もここで止まる

    found = specs()
    unknown = [n for n in a.names if n not in found]
    if unknown:
        die(f"infra/ に無い名前: {' '.join(unknown)}")
    if a.limit is not None and a.limit < 1:
        die("--limit は 1 以上")
    if a.jobs < 1:
        die("--jobs は 1 以上")
    if a.force and a.limit is not None:  # 流し直すたびに同じ物を描き、先へ進まない
        die("--force と --limit は一緒に使えない（全部を分けて描き直すときは build/ami_way/out/ を消してから --limit）")
    picked = select(a.names, found, a.kind)
    commit = ami_env.read_env(AMI_ENV).get("AMI_COMMIT", "")
    if not ami_env.SHA_RE.match(commit):
        die(f"infra/ami.env の AMI_COMMIT が 40 桁の SHA でない: {commit!r}")
    ami = prepare_ami(os.path.abspath(a.ami_repo or ami_env.default_ami_repo()), commit)
    blender = a.blender or ami_blender(ami)
    env = ami_env.child_env(blender)
    run(a.command, picked, found, commit, lambda n: write_dat(ami, env, n, found[n]),
        lambda n: render(ami, env, blender, n, found), limit=a.limit, force=a.force,
        jobs=a.jobs if a.command == "render" else 1)


if __name__ == "__main__":
    main()
