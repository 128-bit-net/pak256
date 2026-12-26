"""すべての物を 1 枚の地図に並べた保存データ（検証マップ）と、置いた物・置けなかった物の一覧を作る。MIT License。

置く物は dat（build.py が組む objects/ と infra/）から拾う。手書きの一覧は持たない。AMI の addons/ami/ingame/checkmap.py
（128na/simutrans-addon-dev の c0529047。MIT）と、区画の並び・看板・index.tsv・index.md・missing.tsv・終了コードをそろえる。
使い方と読み方は docs/game-check.md の「検証マップ」。

    python -X utf8 tools/checkmap.py --env <検証環境> --port <ポート> --version v0.20.0 --prev v0.19.0
    python -X utf8 tools/checkmap.py --plan --version plan                    … ゲーム無しで一覧だけ
    python -X utf8 tools/checkmap.py --zip --version v0.20.0                  … 作った出力から、Release に添付する zip
    python -X utf8 tools/checkmap.py --check-zip --env <検証環境> --port <ポート> --version v0.20.0 --pak <版の pak>
                                                                             … 添付する zip に手元のパスや名前が無く、ゲームで開けるか

出力は work/checkmap/<版>/。置けなかった物が 1 件でもあれば終了コード 1。
"""
import argparse
import bz2
import getpass
import glob
import gzip
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import zipfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build  # noqa: E402
import game  # noqa: E402
import package  # noqa: E402

SAVE = "flat_1024_left_3"  # 土台の保存データ（年代設定は無効なので、全部の物が出る）
NUT = os.path.join(HERE, "checkmap.nut")
COMBO_NUT = os.path.join(HERE, "checkmap_combo.nut")
BATCH = 20  # 1 回の呼び出しで置く数
VEHICLE_SETTLE = 40  # 車両を出した後に進める秒（速さ 64）
CITY_AT = (490, 490)  # 街の建物を置くのに要る街 1 つ（置き場の外の隅）

# ---- 区画の割り付けと、置かない種類の表（pak256 に固有のことはここにまとめる）
GROUPS = [("track", "線路"), ("road", "道路"), ("tram_track", "路面軌道"), ("narrowgauge_track", "狭軌"), ("monorail_track", "モノレール"),
          ("maglev_track", "広軌"), ("water", "水路と港"), ("air", "空港")]
KINDS = [("way", "線路・道"), ("elevated", "高架"), ("way-object", "架線など"), ("bridge", "橋"), ("tunnel", "トンネル"),
         ("building", "駅・車庫・港"), ("roadsign", "標識"), ("citycar", "街の車（輪の道を走る）"), ("vehicle", "車両")]
LAST = [("crossing", "踏切"), ("house", "街の建物（向きのある物は向きごと）"), ("civic", "役場・本社・観光地"), ("factory", "産業"),
        ("tree", "木"), ("terrain", "地面の見本（気候ごと）")]
# 置かない種類の (理由, どこで見られるか)。ここにも置き方にも無い obj が増えたら失敗する
EXCLUDED = {"symbol": ("GUI の絵", "画面の窓・道具の帯"), "menu": ("GUI の絵", "画面の窓"), "cursor": ("GUI の絵", "道具を持ったときのカーソル"),
            "misc": ("GUI の絵", "画面の窓・名札・矢印"), "good": ("貨物の定義で、地図に置く絵が無い", "駅と車両の窓"),
            "ground": ("地面の絵。物として置けない", "「地面の見本」の区画（気候・坂）と地図全体"),
            "smoke": ("煙突や車両から出る動く絵", "煙突のある「産業」の区画と走る車両"),
            "pedestrian": ("街で自然に出る。置く命令が無い", "街の道路（人がいる街）")}
# 地面の見本に塗る気候（tool_set_climate の番号）
CLIMATE_SAMPLES = [(1, "砂漠"), (2, "熱帯"), (3, "地中海性"), (4, "温帯"), (5, "寒帯"), (6, "岩場"), (7, "雪")]
CITYCAR_WAY = "road"
PLACED = ("way", "way-object", "bridge", "tunnel", "building", "roadsign", "vehicle", "crossing", "factory", "tree", "citycar")
HOUSE_TYPES = ("res", "com", "ind")
CIVIC_TYPES = ("tow", "hq", "cur")
WATER_BUILDINGS = ("habour", "dock")
CHANGE_NEW, CHANGE_DAT, CHANGE_PIC = "新規", "dat 変更", "絵の変更"

# ---- 地図の上の割り付け（温暖の側。降雪の側は x + SNOW_DX に同じ並び）
X0, Y0 = 16, 16  # 本体は滑走路を地図の端から 15 タイル以内に敷けない（bauer/wegbauer.cc の intern_calc_route_runways）
CELL_W, CELL_H = 16, 9  # 看板は (x, y)、物は y+2 から。幅は下の WIDTHS（無い種類は CELL_W）
# 升の幅（タイル）。看板が重ならない範囲で詰める。道・架線は PATH（11 タイル）、橋は 8、停留所は 7 タイルの線
WIDTHS = {"terrain": 10, "way": 13, "way-object": 13, "bridge": 10, "tunnel": 10, "roadsign": 8, "crossing": 8, "tree": 6, "citycar": 9}
BUILDING_WIDTHS = {"depot": 9, "stop": 9, "extension": 8, "habour": CELL_W, "dock": CELL_W, "factory": 8}
HOUSE_WIDTH = 7
BIG_H = 18  # 港と岸壁（海を掘る）
X_END = 250  # 区画を折り返す x
Y_END = CITY_AT[1] - 20
SNOW_DX = 512
MAP_SIZE = 1024  # 土台の地図の 1 辺（--check-zip で、保存データが開いたかを見る）
SHOT_SPAN = 16
OVERVIEW_STEP = 96  # 見渡しの画面を撮る間隔（タイル）
AGE_MONTHS = 12  # 開き直した後に進める月数
ROTATION_NAMES = tuple(f"向き {n}" for n in range(8))
EXTENSION_RIBI = (4, 2, 1, 8)  # 向き 0〜3 を指定する方角（南・東・北・西。build_station の第 4 引数は向きの番号でない）
RELOAD_LIMIT = 600  # 開き直して月を進める時間の上限（秒）

# ---- 組み合わせの区画（つなぎ目を見る手書きの並び。置き方は checkmap_combo.nut）
COMBO_X0, COMBO_Y0 = 270, 16  # X_END より右の空き地
COMBO_W, COMBO_H, COMBO_COLUMNS = 26, 24, 4
COMBOS = ("道路の丁字・十字・行き止まりと、街の道路と街どうしの道路のつなぎ目", "道路と線路の橋の両端の坂と、地上の道・高架とのつなぎ目",
          "踏切を 2 つ並べた物（複線）", "駅の並び（片側・両側・跨線橋・行き止まり・貨物を 2 線に。駅舎と架線）",
          "大きい空港の一式（滑走路の端・路肩・誘導路の十字と端・駐機場・ヘリの停車場 4 向き）", "川と運河をまたぐ橋、岸壁と港の隣どうし",
          "街の建物を道路沿いに並べた 1 角", "高架の道路・線路の曲がりと坂、トンネルの口",
          "運河の橋から高架の運河へ上り下りする一続き（下の道路、船着き場）と、高架の運河の曲がり",
          "送電線の丁字・十字・曲がりと交差、橋、トンネル、変電所")
COMBO_CROSSINGS = {3: ((6, 5), (6, 6), (15, 5), (15, 6))}  # 区画の中の踏切の升（読み込みのログと照らす）
COMBO_HOUSE_COUNT = 12  # 街の 1 角に順に使う 1x1 の建物の数
# 区画ごとのつなぎ目の升（区画の始まりからの x, y）。等倍の画面は、この升が全部入るように撮る
COMBO_JOINTS = {
    1: ((5, 4), (11, 4), (16, 4), (16, 14), (1, 4), (21, 4), (5, 1), (5, 9), (11, 9), (1, 14), (21, 14), (16, 1)),
    2: ((3, 2), (9, 2), (9, 6), (19, 6), (3, 11), (9, 11), (9, 15), (19, 15)),
    3: ((6, 5), (6, 6), (15, 5), (15, 6)),
    4: ((4, 1), (6, 1), (4, 2), (6, 3), (16, 2), (18, 3), (4, 8), (6, 9), (13, 8), (21, 9), (4, 14), (6, 15)),
    5: ((2, 3), (21, 3), (11, 3), (11, 10), (3, 10), (19, 10), (5, 7), (11, 18), (5, 10), (17, 10), (11, 13), (13, 13), (19, 15), (17, 13), (16, 3), (15, 4), (17, 4), (16, 7)),
    6: ((3, 4), (6, 4), (8, 4), (14, 4), (17, 4), (19, 4), (9, 11), (12, 11), (13, 11), (11, 19)),
    7: ((10, 9), (4, 9), (16, 9), (10, 4), (10, 15)),
    8: ((5, 2), (7, 4), (11, 5), (5, 8), (7, 10), (11, 11), (4, 15), (8, 15), (14, 15), (18, 15)),
    9: ((3, 4), (9, 4), (12, 4), (14, 4), (16, 4), (22, 4), (5, 10), (7, 12), (11, 13)),
    10: ((5, 3), (9, 3), (12, 3), (15, 3), (12, 7), (20, 3), (20, 9), (5, 14), (9, 14), (4, 20), (8, 20)),
}
# 等倍（gui.set_zoom の 3。1 升 256px）の 1 画面に収める範囲。撮る中心からの x-y と x+y の差
FULL_ZOOM, FULL_A, FULL_B = 3, 4, 4


# ---------------- dat ----------------
def parse_dat(text):
    """dat の物ごとの {キー: 値}。--- の行か obj= の行で分ける。"""
    out, cur = [], {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("-"):
            if cur:
                out.append(cur)
            cur = {}
            continue
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().lower()
        if k == "obj" and "obj" in cur:
            out.append(cur)
            cur = {}
        cur[k] = v.strip()
    if cur:
        out.append(cur)
    return out


def make_item(d, folder=""):
    obj = d.get("obj", "").lower()
    wt = d.get("waytype", d.get("waytype[0]", "")).lower()
    typ = d.get("type", "").lower()
    st = int(d.get("system_type") or 0)
    if obj == "citycar":
        wt = CITYCAR_WAY
    if obj == "building" and typ in WATER_BUILDINGS:
        wt = "water"
    if obj == "way" and st == 1 and wt != "air":
        kind = "elevated"
    elif obj == "building" and typ in HOUSE_TYPES:
        kind = "house"
    elif obj == "building" and typ in CIVIC_TYPES:
        kind = "civic"
    else:
        kind = obj
    return dict(name=d["name"], obj=obj, type=typ, waytype=wt, system_type=st, kind=kind, keys=d, dir=folder)


def read_items(dat_dirs):
    """dat のフォルダの下の物の並び（パスの順）。name の無い物は読まない。"""
    items, seen = [], {}
    for base in dat_dirs:
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for fn in sorted(filenames):
                if not fn.lower().endswith(".dat"):
                    continue
                with open(os.path.join(dirpath, fn), encoding="utf-8") as f:
                    for d in parse_dat(f.read()):
                        if "name" not in d:
                            continue
                        item = make_item(d, dirpath)
                        key = (item["obj"], item["name"])
                        if key in seen:
                            raise ValueError(f"同じ種類と名前の物が 2 つある: {key}")
                        seen[key] = True
                        items.append(item)
    return items


def check_kinds(items):
    unknown = sorted({i["obj"] for i in items if i["obj"] not in PLACED and i["obj"] not in EXCLUDED})
    if unknown:
        raise ValueError(f"置き方も、置かない理由も無い種類がある（tools/checkmap.py の PLACED・EXCLUDED に足す）: {', '.join(unknown)}")


def stage_dats(tree, dat_out):
    """tree の objects/ と infra/ を dat にする（makeobj は流さない）。dat のフォルダを返す。"""
    shutil.rmtree(dat_out, ignore_errors=True)
    out = []
    for sub in ("objects", "infra"):
        base = os.path.join(tree, sub)
        if not os.path.isdir(base):
            continue
        dest = os.path.join(dat_out, sub)
        for d in build.object_dirs(base):
            build.stage(d, base, dest)
        out.append(dest)
    return out


def prev_dats(tag):
    """前の版のタグの objects/ と infra/ を work/checkmap/old/<タグ>/ に取り出して dat にする。"""
    dest = os.path.join(ROOT, "work", "checkmap", "old", tag)
    tree = os.path.join(dest, "tree")
    if not os.path.isdir(tree):
        r = subprocess.run(["git", "archive", f"refs/tags/{tag}", "objects", "infra"], cwd=ROOT, capture_output=True)
        if r.returncode:
            sys.exit(f"[checkmap] git archive {tag} が失敗（タグが無ければ git fetch origin tag {tag}）: "
                     f"{r.stderr.decode('utf-8', 'replace').strip()}")
        with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
            t.extractall(tree + ".tmp", filter="data")
        os.replace(tree + ".tmp", tree)
    return stage_dats(tree, os.path.join(dest, "dat"))


REF = re.compile(r"^(?:> )?([\w\-./]+?)\.(\d+)\.(\d+)(?:,.*)?$")


def cells(item, cache):
    """dat の値が指す絵のセルの画素（{キー: バイト列}）。"""
    from PIL import Image
    out, size = {}, int(item["keys"].get("cell_size") or build.CELL)
    for k, v in item["keys"].items():
        m = REF.match(v)
        if not m or "image" not in k and k not in ("icon", "cursor"):
            continue
        path = os.path.join(item["dir"], m[1] + ".png")
        if path not in cache:
            cache[path] = Image.open(path).convert("RGBA") if os.path.isfile(path) else None
        im, row, col = cache[path], int(m[2]), int(m[3])
        out[k] = None if im is None else im.crop((col * size, row * size, (col + 1) * size, (row + 1) * size)).tobytes()
    return out


def changes(items, old_items):
    """{(obj, name): 変わり方}。変わっていない物は入らない。"""
    old = {(i["obj"], i["name"]): i for i in old_items}
    cache, out = {}, {}
    for i in items:
        o = old.get((i["obj"], i["name"]))
        if o is None:
            out[(i["obj"], i["name"])] = CHANGE_NEW
        elif o["keys"] != i["keys"]:
            out[(i["obj"], i["name"])] = CHANGE_DAT
        elif cells(i, cache) != cells(o, cache):
            out[(i["obj"], i["name"])] = CHANGE_PIC
    return out


# ---------------- 車両の編成 ----------------
def constraints(item, side):
    out = []
    for k, v in item["keys"].items():
        m = re.match(rf"constraint\[{side}\]\[(\d+)\]$", k)
        if m:
            out.append((int(m[1]), v))
    return [v for _, v in sorted(out)]


def num(item, key):
    return int(item["keys"].get(key) or 0)


def follows(a, b):
    """a の後ろに b を付けられるか。制約が無ければどれでもよい。"""
    nx, pv = constraints(a, "next"), constraints(b, "prev")
    return (not nx or b["name"] in nx) and (not pv or a["name"] in pv)


def _pick(candidates, chain, side):
    """足す車両を選ぶ。まだ入っていない物、そこで端になれる物を先にする（中間車ばかり足し続けないように）。"""
    def key(v):
        rest = constraints(v, side)
        return (any(v["name"] == c["name"] for c in chain), bool(rest) and "none" not in rest)

    return min(candidates, key=key, default=None)


def _close(chain, pool):
    """前後の「none を含まない制約」を満たすまで、車両を足す。"""
    for _ in range(12):
        pv, nx = constraints(chain[0], "prev"), constraints(chain[-1], "next")
        if pv and "none" not in pv:
            add = _pick([v for n in pv for v in pool if v["name"] == n and follows(v, chain[0])], chain, "prev")
            if add is None:
                return None
            chain.insert(0, add)
        elif nx and "none" not in nx:
            add = _pick([v for n in nx for v in pool if v["name"] == n and follows(chain[-1], v)], chain, "next")
            if add is None:
                return None
            chain.append(add)
        else:
            return chain
    return None


def consist(vehicle, vehicles):
    """vehicle を含む、走れて積める編成（車両の並び）。組めなければ None。"""
    pool = [v for v in vehicles if v["waytype"] == vehicle["waytype"]]
    chain = _close([vehicle], pool)
    if chain is None:
        return None
    if not any(num(v, "power") for v in chain):
        engine = next((v for v in pool if num(v, "power") and follows(v, chain[0])), None)
        if engine is None:
            return None
        chain = _close([engine] + chain, pool)
    if chain is not None and not any(num(v, "payload") for v in chain):
        wagon = next((v for v in pool if num(v, "payload") and not num(v, "power") and follows(chain[-1], v)), None)
        if wagon is not None:
            chain = _close(chain + [wagon], pool)
    return chain


# ---------------- 道などの選び方 ----------------
def carrier(ways, wt, speed=None):
    """wt の物を載せる道（地上の way）。空港は誘導路。路肩より本線、短い名前を先にする。
    speed（踏切の speed[i]）があれば、最高速度が同じ道を先にする（本体は敷いた道の速度で踏切を選ぶ）。"""
    c = [w for w in ways if w["waytype"] == wt and w["system_type"] == 0]
    c.sort(key=lambda w: (speed is not None and w["keys"].get("topspeed") != speed,
                          wt == "air" and "taxiway" not in w["name"], "shoulder" in w["name"], len(w["name"]), w["name"]))
    return c[0]["name"] if c else None


def building(items, typ, wt):
    """wt の車庫・停留所（typ は depot・stop）。名前の短い物。"""
    c = sorted((i for i in items if i["obj"] == "building" and i["type"] == typ and i["waytype"] == wt),
               key=lambda i: (len(i["name"]), i["name"]))
    return c[0]["name"] if c else None


def wire_of(items, wt):
    c = [i for i in items if i["obj"] == "way-object" and i["waytype"] == wt and i["keys"].get("own_waytype") == "electrified_track"]
    return c[0]["name"] if c else None


def layouts(item):
    d = item["keys"].get("dims", "1,1").split(",")
    return int(d[2]) if len(d) > 2 else 1


# ---------------- 置き方（1 升 = 1 つの置き方） ----------------
def q(s):
    return "null" if s is None else '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def facing(item, r):
    """向き r の名前。正方形でない建物は大きさも書く。"""
    if layouts(item) < 2:
        return ""
    d = item["keys"].get("dims", "1,1").split(",")
    size = f"{d[0]}×{d[1]}・" if len(d) > 1 and d[0] != d[1] else ""
    return size + ROTATION_NAMES[r]


def plan_item(item, items):
    """item の置き方の並び。[(向きなどの名前, 呼び出しの雛形 または None, 理由)]。雛形の {x}{y}{k} を後で埋める。"""
    ways = [i for i in items if i["obj"] == "way"]
    obj, wt, name, typ = item["obj"], item["waytype"], item["name"], item["type"]
    car = carrier(ways, wt)

    def need(value, what):
        return None if value is not None else f"{what}が無い（waytype {wt}）"

    def one(call, why=None):
        return [("", None if why else call, why)]

    if obj == "way":
        if item["system_type"] == 255:
            return one(f"check_river({q(name)}, {{x}}, {{y2}})")
        under = carrier(ways, "road") if item["system_type"] == 7 else None
        return one(f"check_way({{k}}, {q(name)}, {q(wt)}, {'true' if item['kind'] == 'elevated' else 'false'}, {q(under)}, {{x}}, {{y2}})")
    if obj == "way-object":
        electric = "true" if item["keys"].get("own_waytype") == "electrified_track" else "false"
        return one(f"check_wayobj({{k}}, {q(name)}, {q(wt)}, {electric}, {q(car)}, {{x}}, {{y2}})", need(car, "載せる道"))
    if obj == "bridge":
        return one(f"check_bridge({q(name)}, {{x}}, {{y2}})")
    if obj == "tunnel":
        return one(f"check_tunnel({q(name)}, {{x}}, {{y2}})")
    if obj == "roadsign":
        return one(f"check_sign({q(name)}, {q(wt)}, {q(car)}, {{x}}, {{y2}})", need(car, "載せる道"))
    if obj == "crossing":
        a, b = item["keys"].get("waytype[0]", ""), item["keys"].get("waytype[1]", "")
        aw, bw = carrier(ways, a, item["keys"].get("speed[0]")), carrier(ways, b, item["keys"].get("speed[1]"))
        why = None if aw and bw else f"交わる道が無い（{a}・{b}）"
        return one(f"check_crossing({q(aw)}, {q(a)}, {q(bw)}, {q(b)}, {{x}}, {{y2}})", why)
    if obj == "factory":
        return one(f"check_factory({q(name)}, {{x}}, {{y2}})")
    if obj == "tree":
        return one(f"check_tree({q(name)}, {{x}}, {{y2}})")
    if obj == "citycar":
        road = carrier(ways, "road")
        return one(f"check_citycar({q(name)}, {q(road)}, {{x}}, {{y2}})", None if road else "道路が無い")
    if obj == "building":
        if typ == "depot":
            return one(f"check_depot({q(name)}, {q(wt)}, {q(car)}, {{x}}, {{y2}})", need(car, "道"))
        if typ == "stop":
            why = need(car, "道")
            return [(n, None if why else f"check_stop({q(name)}, {q(car)}, {{x}}, {{y2}}, {ns})", why)
                    for n, ns in (("東西", "false"), ("南北", "true"))]
        if typ == "extension":
            stop = building(items, "stop", wt)
            why = need(car, "道") or need(stop, "付属先の停留所")
            w, h = (int(v) for v in item["keys"].get("dims", "1,1").split(",")[:2])
            # 口の升が空く建物（3×3 の格納庫）は、同じ名前に _bay が付く車庫を空いた升に置く（#1254）
            bay = next((i["name"] for i in items if i["obj"] == "building" and i["type"] == "depot" and i["name"] == name + "_bay"), None)
            calls = []
            for r in range(min(4, layouts(item))):
                size = f"{h}, {w}" if r % 2 else f"{w}, {h}"
                call = f"check_extension({q(name)}, {q(car)}, {q(stop)}, {{x}}, {{y2}}, {EXTENSION_RIBI[r]}, {size}, {q(bay)})"
                calls.append((facing(item, r), None if why else call, why))
            return calls
        if typ in WATER_BUILDINGS:
            return one(f"check_harbour({q(name)}, {{x}}, {{y}}, {'true' if typ == 'dock' else 'false'})")
        if typ in HOUSE_TYPES + CIVIC_TYPES:
            return [(facing(item, r), f"check_house({q(name)}, {{x}}, {{y2}}, {r})", None)
                    for r in range(min(len(ROTATION_NAMES), layouts(item)))]
        return one(None, f"建物の type の置き方が無い: {typ}")
    if obj == "terrain":
        return one(f"check_terrain({item['climate']}, {{x}}, {{y2}})")
    if obj == "vehicle":
        vehicles = [i for i in items if i["obj"] == "vehicle"]
        cars = consist(item, vehicles)
        if cars is None:
            return one(None, "走れる編成が組めない（dat の連結の条件）")
        depot, stop = building(items, "depot", wt), building(items, "stop", wt)
        why = need(car, "道") or need(depot, "車庫") or need(stop, "停車場")
        names = "[" + ", ".join(q(v["name"]) for v in cars) + "]"
        label = "" if len(cars) == 1 else f"{len(cars)}両"
        if wt == "water":
            call = f"check_vehicle_water({{k}}, {q(name)}, {q(car)}, {q(depot)}, {q(stop)}, {names}, {{x}}, {{y2}})"
        elif wt == "air":
            call = f"check_vehicle_air({{k}}, {q(name)}, {q(car)}, {q(depot)}, {q(stop)}, {names}, {{x}}, {{y2}})"
        else:
            electric = any(v["keys"].get("engine_type") == "electric" and num(v, "power") for v in cars)
            wire = wire_of(items, wt) if electric else None
            why = why or need(wire if electric else "", "架線")
            call = f"check_vehicle_land({{k}}, {q(name)}, {q(wt)}, {q(car)}, {q(depot)}, {q(stop)}, {q(wire)}, {names}, {{x}}, {{y2}})"
        return [(label, None if why else call, why)]
    return one(None, f"置き方が無い: {obj}")


def width(item):
    """item の升の幅。"""
    if item["obj"] == "building":
        return BUILDING_WIDTHS.get(item["type"], HOUSE_WIDTH)
    return WIDTHS.get(item["obj"], BUILDING_WIDTHS.get(item["obj"], CELL_W))


# ---------------- 区画と割り付け ----------------
def sections(items, changed):
    """[(番号, 見出し, 鍵, 新しい段で始めるか, [物])]。00 は足した物・変えた物（下の区画にも重ねて置く）。"""
    placed = [i for i in items if i["obj"] not in EXCLUDED]
    placed += [dict(name=name, obj="terrain", type="", waytype="", system_type=0, kind="terrain", keys={}, climate=nr)
               for nr, name in CLIMATE_SAMPLES]
    out = []
    first = sorted((i for i in placed if (i["obj"], i["name"]) in changed),
                   key=lambda i: ((CHANGE_NEW, CHANGE_DAT, CHANGE_PIC).index(changed[(i["obj"], i["name"])]), i["name"]))
    if first:
        out.append(("今の版で足した物・変えた物", "changed", True, first))
    last_kinds = {k for k, _ in LAST}
    rest = [i for i in placed if i["kind"] not in last_kinds]
    known = [w for w, _ in GROUPS]
    for wt, title in GROUPS + [(None, "その他")]:
        group = [i for i in rest if (i["waytype"] == wt if wt else i["waytype"] not in known)]
        new_row = True
        for kind, label in KINDS:
            part = [i for i in group if i["kind"] == kind]
            if part:
                out.append((f"{title} {label}", f"{wt or 'other'}:{kind}", new_row, part))
                new_row = False
    for kind, title in LAST:
        part = [i for i in placed if i["kind"] == kind]
        if part:
            out.append((title, kind, True, part))
    return [(f"{n if first else n + 1:02d}", *s) for n, s in enumerate(out)]


def layout(secs, items):
    """置く升の行の並び。[{section, title, no, x, y, variant, call, why, item, header, main_no}]。"""
    rows, x, y, height = [], X0, Y0, 0
    for no_sec, title, key, new_row, part in secs:
        if new_row and x > X0:
            x, y, height = X0, y + height, 0
        n = 0
        for item in part:
            for variant, call, why in plan_item(item, items):
                if x + width(item) > X_END:
                    x, y, height = X0, y + height, 0
                height = max(height, BIG_H if item["type"] in WATER_BUILDINGS else CELL_H)
                rows.append(dict(section=no_sec, title=title, key=key, no=f"{no_sec}-{n + 1:02d}", x=x, y=y,
                                 variant=variant, call=call, why=why, item=item, header=n == 0, main_no=""))
                x, n = x + width(item), n + 1
    main = {}
    for r in rows:
        if r["key"] != "changed":
            main.setdefault((r["item"]["obj"], r["item"]["name"], r["variant"]), r["no"])
    for r in rows:
        if r["key"] == "changed":
            r["main_no"] = main[(r["item"]["obj"], r["item"]["name"], r["variant"])]
    bottom = y + height
    if bottom > Y_END:
        raise ValueError(f"区画が y={bottom} まで伸びて、街の隅（y={Y_END}〜）にかかる。CELL_W・CELL_H を詰めるか地図を分ける")
    return rows


def is_vehicle(r):
    return r["item"]["obj"] == "vehicle"


def warm_only(r):
    """温暖の側だけに置く升。車両は雪の絵が無く、地面の見本は気候を塗る。"""
    return r["item"]["obj"] in ("vehicle", "terrain")


def sides(r):
    """この升を敷く側。車両は雪の絵が無いので温暖の側だけ。"""
    return (("温暖", 0),) if warm_only(r) else (("温暖", 0), ("降雪", SNOW_DX))


# ---------------- ゲーム ----------------
def parse_output(text):
    """置き方の返り値から ({k: 理由}, {k: 欠けた形}, {k: 編成の番号})。末尾の done が無ければ例外。"""
    lines = text.split("\n")
    if "done" not in lines:
        raise ValueError(f"ゲームの返事を読めない: {text[:600]}")
    ng, shape, ids = {}, {}, {}
    for line in lines:
        m = re.match(r"^(NG|SHAPE|ID) (.+?)\|(.*)$", line)
        if m:
            {"NG": ng, "SHAPE": shape, "ID": ids}[m[1]][m[2]] = m[3]
    return ng, shape, ids


def batch_code(lib, rows, dx, ja):
    calls = []
    for k, r in rows:
        x, y = r["x"] + dx, r["y"]
        no = r["no"] + (f"（{r['main_no']}）" if r["main_no"] else "")
        text = f"{no} {ja.get(r['item']['name'], r['item']['name'])}" + (f"（{r['variant']}）" if r["variant"] else "")
        calls.append(f"label({x}, {y}, {q(text)});")
        if r["header"]:
            calls.append(f"label({x}, {y + 1}, {q('== ' + r['section'] + ' ' + r['title'] + ' ==')});")
        if r["call"]:
            call = r["call"].replace("{k}", q(k)).replace("{x}", str(x)).replace("{y2}", str(y + 2)).replace("{y}", str(y))
            calls.append(f"try {{ r({q(k)}, {call}); }} catch (ex) {{ r({q(k)}, \"例外: \" + ex); }}")
    tail = 'foreach (k, v in flat) out += "SHAPE " + k + "|" + v + "\\n";\nreturn out + "done";'
    return lib + "\n" + "\n".join(calls) + "\n" + tail


def player_of(r):
    """升を敷くプレーヤー。木（地図の木の設定が「無し」でも植えられる）と地形・気候は公共（道具は呼び出しのプレーヤーで使われる）。"""
    return 1 if r["item"]["obj"] in ("tree", "terrain") else 0


def batches(todo):
    """(済む数, 升の組) を順に返す。1 組は BATCH 升までで、プレーヤーを混ぜない。"""
    at = 0
    while at < len(todo):
        end = at + 1
        while end < len(todo) and end - at < BATCH and player_of(todo[end][1]) == player_of(todo[at][1]):
            end += 1
        yield end, todo[at:end]
        at = end


def combos():
    """組み合わせの区画の [(番号 1〜, 題, x, y)]。"""
    return [(n + 1, title, COMBO_X0 + n % COMBO_COLUMNS * COMBO_W, COMBO_Y0 + n // COMBO_COLUMNS * COMBO_H)
            for n, title in enumerate(COMBOS)]


def combo_centers(n):
    """区画 n の等倍の撮影の中心（区画の始まりからの x, y）。COMBO_JOINTS の升が全部どれかの画面に入る。"""
    left = list(COMBO_JOINTS[n])

    def inside(c, p):
        dx, dy = p[0] - c[0], p[1] - c[1]
        return abs(dx - dy) <= FULL_A and abs(dx + dy) <= FULL_B

    out = []
    while left:
        best = None
        for c in ((x, y) for y in range(COMBO_H) for x in range(COMBO_W)):
            got = [p for p in left if inside(c, p)]
            if not got:
                continue
            # 多く入る中心。同じ数なら、入る升の中ほどに近い中心
            spread = sum((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 for p in got)
            if best is None or (len(got), -spread) > (best[0], -best[1]):
                best = (len(got), spread, c, got)
        out.append(best[2])
        left = [p for p in left if p not in best[3]]
    return sorted(out, key=lambda c: (c[1], c[0]))


def combo_houses(items):
    return [i["name"] for i in items if i["obj"] == "building" and i["type"] in ("res", "com")
            and i["keys"].get("dims", "1,1").startswith("1,1,")][:COMBO_HOUSE_COUNT]


def compact_nut(code):
    """注釈の行と字下げと空の行を落とす。コードはコマンドの引数で送るので、Windows の長さの上限（32767 字）を超えないようにする。"""
    return "\n".join(s for s in (line.strip() for line in code.split("\n")) if s and not s.startswith("//"))


def combo_code(lib, houses, n, title, x, y):
    with open(COMBO_NUT, encoding="utf-8") as f:
        combo = f.read()
    k = f"combo{n}"
    return "\n".join(["::COMBO_HOUSES <- [" + ", ".join(q(h) for h in houses) + "];", compact_nut(lib), compact_nut(combo),
                      f"label({x}, {y}, {q(f'== 組み合わせ {n} {title} ==')});",
                      f"try {{ r({q(k)}, combo_{n}({x}, {y})); }} catch (ex) {{ r({q(k)}, \"例外: \" + ex); }}",
                      'return out + "done";'])


def combo_player(n):
    """区画 7 の街の道路は、公共のプレーヤーで敷かないと歩道が付かない。"""
    return 1 if n == 7 else 0


def lay(g, rows, ja, houses=()):
    """全部の升を敷いて、({(k, 側): 理由}, {k: 欠けた形}, {k: 編成の番号}) を返す。"""
    with open(NUT, encoding="utf-8") as f:
        lib = f.read()
    city = g.sq(f"return command_x(tool_add_city).work(player_x(1), coord3d({CITY_AT[0]}, {CITY_AT[1]}, 0))", player_nr=1, timeout=60)
    if city != "None":
        raise RuntimeError(f"街が置けなかった: {city}")
    ng, shapes, ids = {}, {}, {}
    numbered = [(f"i{n}", r) for n, r in enumerate(rows)]
    for side, dx in (("温暖", 0), ("降雪", SNOW_DX)):
        todo = sorted((x for x in numbered if side in dict(sides(x[1]))), key=lambda x: player_of(x[1]))
        for at, batch in batches(todo):
            found, short, got = parse_output(g.sq(batch_code(lib, batch, dx, ja), player_nr=player_of(batch[0][1]), timeout=300))
            for k, why in found.items():
                ng[(k, side)] = why
            shapes.update(short)
            ids.update(got)
            print(f"[checkmap] {side}側 {at}/{len(todo)}", flush=True)
    for side, dx in (("温暖", 0), ("降雪", SNOW_DX)):
        for n, title, x, y in combos():
            found, _, _ = parse_output(g.sq(combo_code(lib, houses, n, title, x + dx, y),
                                              player_nr=combo_player(n), timeout=300))
            for k, why in found.items():
                ng[(k, side)] = why
        print(f"[checkmap] {side}側の組み合わせ {len(COMBOS)} 区画", flush=True)
    return ng, shapes, ids


def check_convoys(g, numbered, ids, ng):
    """車両を出した後に進めて、停車場で待っていることを見る。"""
    g.settle(VEHICLE_SETTLE)
    now = convoy_state(g)
    for k, r in numbered:
        if not is_vehicle(r) or k not in ids:
            continue
        pos = now.get(ids[k])
        if pos is None:
            ng[(k, "温暖")] = "編成が消えた"
        elif pos[2]:
            ng[(k, "温暖")] = "車庫から出ない"
        elif not (r["x"] + 5 <= pos[0] <= r["x"] + 13):
            ng[(k, "温暖")] = f"停車場に着かない（今の升 {pos[0]},{pos[1]}）"


def cell_query(rows, rects=()):
    """升ごとの (地図に残る物の並び・街の車の数) を返す Squirrel。高架と地下は地面の上下の高さも見る。"""
    parts = []
    for k, r in rows:
        for _side, dx in sides(r):
            x, y, w = r["x"] + dx, r["y"], width(r["item"])
            h = BIG_H if r["item"]["type"] in WATER_BUILDINGS else CELL_H
            parts.append(f'snap("{k}@{x}", {x}, {y + 1}, {x + w - 1}, {y + h - 1});')
    parts += [f'snap("{k}", {x1}, {y1}, {x2}, {y2});' for k, x1, y1, x2, y2 in rects]
    return ('local out = ""; local types = [mo_building, mo_way, mo_wayobj, mo_roadsign, mo_signal, mo_bridge, mo_tunnel, '
            'mo_crossing, mo_tree, mo_depot_rail, mo_depot_road, mo_depot_water, mo_depot_air, mo_depot_monorail, '
            'mo_depot_tram, mo_depot_maglev, mo_depot_narrowgauge]; '
            'function snap(k, x1, y1, x2, y2) { local s = ""; local cars = 0; '
            'for (local y = y1; y <= y2; y++) for (local x = x1; x <= x2; x++) { local sq = square_x(x, y); '
            'local z0 = sq.get_ground_tile().z; for (local z = z0 - 4; z <= z0 + 4; z++) { '
            'local t = sq.get_tile_at_height(z); if (t == null) continue; '
            'if (t.find_object(mo_city_car) != null) cars++; '
            'foreach (o in t.get_objects()) { local m = o.get_type(); if (types.find(m) == null) continue; '
            'local name = ("get_desc" in o) ? o.get_desc().get_name() : ""; '
            's += x + "," + y + "," + z + "," + (m == mo_tree ? "tree" : m) + "," + name + ";"; } } } '
            '::out <- ::out + k + "|" + s + "|" + cars + "\\n"; } '
            '::out <- ""; ' + " ".join(parts) + " return ::out")


def combo_rects():
    """組み合わせの区画の snapshot の範囲（両側）。"""
    return [(f"c{n}@{x + dx}", x + dx, y + 1, x + dx + COMBO_W - 1, y + COMBO_H - 1)
            for n, _, x, y in combos() for dx in (0, SNOW_DX)]


def snapshot(g, numbered):
    """({升: 物の並び}, {升: 街の車の数}, {編成の番号: (x, y, 車庫の中か)})。

    数える間は一時停止する。1 回の呼び出しの間も世界は進み（約 430 ticks）、升の中を動く車を 0 台にも 2 台にも数えるため。
    呼ぶ前から止まっていたときは、止まったまま残す。debug.pause() は切り替えでなく「止める」だけなので、
    戻すのは debug.set_game_speed(1)（docs/game-check.md）。"""
    things, cars = {}, {}
    todo = [(k, r) for k, r in numbered]
    queries = [cell_query(todo[at:at + BATCH * 2]) for at in range(0, len(todo), BATCH * 2)]
    queries.append(cell_query([], combo_rects()))
    was_paused = g.sq("return debug.is_paused() ? 1 : 0") == "1"
    try:
        if not was_paused:
            g.sq("debug.pause(); return 1")
        for query in queries:
            for line in g.sq(query, timeout=300).split("\n"):
                if line:
                    k, b, n = line.split("|")
                    things[k], cars[k] = sorted(e for e in b.split(";") if e), int(n)
        return things, cars, convoy_state(g)
    finally:
        if not was_paused:
            g.sq("debug.set_game_speed(1); return 1")


def cell_name(rows, k):
    key = k.split("@")[0]
    return f"組み合わせ {key[1:]}" if key.startswith("c") else rows[int(key[1:])]["no"]


def compare(rows, before, after):
    """開き直して進める前後の食い違いの文の並び。木は自然に生えるので、前にあった物が残ることだけを見る。

    街の車は、置いた升（citycar の区画）で減っていないかだけを見る。ほかの升と組み合わせの区画では、街が出した車が
    出入りし得る（推測。組み合わせ 7 で 0 台から 1 台になった車は見ていない）ので比べない。車の種類の名前は script から読めない（どの車も同じ名前を返す）ので、種類が消えた・化けたことは
    読み込みのログ（check_citycar_log）で見る。街の車の寿命は保存データが持つ値が使われる（土台の flat_1024_left_3 の
    default_citycar_life は 120。2026-12-26 に demo_citycar.read_values で読んだ）。置いてから確かめの終わり
    （開き直して AGE_MONTHS = 12 か月）までには消えない。"""
    out = []
    for k, b in before[0].items():
        a = after[0].get(k, [])
        lost = sorted((Counter(b) - Counter(a)).elements())
        added = sorted(e for e in (Counter(a) - Counter(b)).elements() if ",tree," not in e)
        if lost or added:
            out.append(f"{cell_name(rows, k)} の物が変わった: 消えた {lost[:4]}・増えた {added[:4]}")
    for k, n in before[1].items():
        if k.startswith("c") or rows[int(k.split("@")[0][1:])]["item"]["obj"] != "citycar":
            continue
        if after[1].get(k, 0) < n:
            out.append(f"{cell_name(rows, k)} の街の車が {n} 台から {after[1].get(k, 0)} 台になった")
    for i, pos in before[2].items():
        if after[2].get(i) != pos:
            out.append(f"編成 {i} が動いた・消えた: {pos} → {after[2].get(i)}")
    return out


def convoy_state(g):
    state = g.sq('local s = ""; foreach (c in world.get_convoy_list()) { local p = c.get_pos(); '
                 's += c.id + " " + p.x + " " + p.y + " " + (c.is_in_depot() ? 1 : 0) + "\\n"; } return s', timeout=60)
    now = {}
    for line in state.split("\n"):
        if line.strip():
            i, x, y, depot = line.split()
            now[i] = (int(x), int(y), depot == "1")
    return now


def months(g):
    return int(g.sq("return world.get_time().year * 12 + world.get_time().month"))


CROSSING_LINE = re.compile(r"crossing_t::finish_rd:\s+way/ground missing at (\d+),(\d+)")


def check_crossing_log(text, expected):
    """読み込みのログの踏切の文。本体は踏切 1 つにつき 1 回だけ「way/ground missing」を出す（害は無い）。数と座標が合えば合格。"""
    found = [(int(x), int(y)) for x, y in CROSSING_LINE.findall(text)]
    out = []
    if sorted(found) != sorted(expected):
        out.append(f"踏切の「way/ground missing」が {len(found)} 件で、踏切の升 {len(expected)} か所と合わない"
                   f"（多い: {sorted(set(found) - set(expected))[:5]}、足りない: {sorted(set(expected) - set(found))[:5]}、"
                   f"同じ座標の重なり: {len(found) - len(set(found))}）")
    for word in ("disjoint diagonal legs", "requested for waytypes"):
        if word in text:
            out.append(f"踏切のログに「{word}」がある")
    return out


def check_citycar_log(text):
    """読み込みのログに、街の車の種類が見つからない警告があれば文の並びを返す（本体は黙って別の種類に化けさせる）。"""
    return [f"読み込みで街の車の種類が見つからない: {line.strip()}" for line in text.splitlines()
            if "private_car_t::rdwr" in line]


def load_env(env, dest, sve, exe=game.EXE):
    """保存データを開き直すための検証環境の写し（検証環境には書かない）。"""
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(os.path.join(dest, "save"))
    shutil.copyfile(os.path.join(env, exe), os.path.join(dest, exe))
    for dll in glob.glob(os.path.join(env, "*.dll")):
        shutil.copyfile(dll, os.path.join(dest, os.path.basename(dll)))
    for d in game.ENV_DIRS:
        if os.path.isdir(os.path.join(env, d)):
            shutil.copytree(os.path.join(env, d), os.path.join(dest, d))
    shutil.copyfile(sve, os.path.join(dest, "save", os.path.basename(sve)))
    return dest


def reopen(a, sve, name, rows, numbered, crossings, saved_state):
    """保存データを開き直し、踏切のログを見て、読み込みと 1 年進めた後で並びが変わらないことを見る。食い違いの文の並びを返す。
    saved_state は保存の直前の snapshot。"""
    dest = load_env(a.env, os.path.join(ROOT, "work", "checkmap", "reload"), sve)
    try:
        with game.Game(dest, name, a.port, client=a.mcp_client, port_range=a.port_range, pak_dir=a.pak,
                       rewrite_roads=False, extra_args=["-log", "1", "-debug", "3"]) as g:
            with open(os.path.join(g.work, "simu.log"), encoding="utf-8", errors="replace") as f:
                log = f.read()
                problems = check_crossing_log(log, crossings) + check_citycar_log(log)
            before = snapshot(g, numbered)
            start, t0 = months(g), time.monotonic()
            while months(g) - start < AGE_MONTHS:
                if time.monotonic() - t0 > RELOAD_LIMIT:
                    raise RuntimeError(f"{RELOAD_LIMIT} 秒進めても {AGE_MONTHS} か月たたない（一時停止していないか）")
                g.settle(5)
            after = snapshot(g, numbered)
    finally:
        shutil.rmtree(dest, ignore_errors=True)
    problems += [f"読み込みで {p}" for p in compare(rows, saved_state, before)]
    problems += compare(rows, before, after)
    print(f"[checkmap] 開き直して {AGE_MONTHS} か月進めた: 物を見た升 {len(before[0])}・編成 {len(before[2])}・食い違い {len(problems)}", flush=True)
    return problems


def focus(chunk):
    """画面の中心のタイル。港と岸壁は升の南の海に建つので、下へずらす。"""
    first, last = chunk[0], chunk[-1]
    down = {"habour": 4, "dock": 11}.get(first["item"]["type"], 3)
    return (first["x"] + last["x"]) // 2 + 5, first["y"] + down


def tiles(x2, y2):
    """(0, 0)〜(x2, y2) の範囲を覆う撮る中心の並び。a = x-y、b = x+y を OVERVIEW_STEP ずつ動かす。"""
    half, out = OVERVIEW_STEP // 2, []
    for b in range(0, x2 + y2 + OVERVIEW_STEP, OVERVIEW_STEP):
        for a in range(-y2 // half * half, x2 + half, OVERVIEW_STEP):
            # 升目の中のタイルが範囲にあるか（4 タイルおきに見る）
            if any(0 <= (a + da + b + db) // 2 <= x2 and 0 <= (b + db - a - da) // 2 <= y2
                   for da in range(-half, half + 1, 4) for db in range(-half, half + 1, 4)):
                out.append((max(0, (a + b) // 2), max(0, (b - a) // 2)))
    return out


def overview(g, path, x2, y2, dx):
    """範囲の全体を、いちばん引いた画面をつなぎ合わせて 1 枚にする（1 枚の画面には入らない）。"""
    from PIL import Image
    centers = tiles(x2, y2)
    # 画面の上の位置（zoom 9 はタイル幅 32）。縮めて貼るので 4 の倍数になる
    at = [((x - y) * 16, (x + y) * 8) for x, y in centers]
    left, top = min(u for u, _ in at), min(v for _, v in at)
    sheet = Image.new("RGB", ((max(u for u, _ in at) - left + 1600) // 4, (max(v for _, v in at) - top + 820) // 4))
    tmp = path + ".tmp.png"
    for (x, y), (u, v) in zip(centers, at):
        g.capture_at(tmp, x + dx, y, zoom=9)
        with Image.open(tmp) as im:
            sheet.paste(im.convert("RGB").crop((0, 58, 1600, 878)).resize((400, 205)), ((u - left) // 4, (v - top) // 4))
    os.remove(tmp)
    sheet.save(path)


def combo_shots(g, shots, only=()):
    """組み合わせの区画の画面。全体の案内の縮小 1 枚と、つなぎ目を見る等倍の画面。"""
    for n, _, x, y in combos():
        if only and f"c{n}" not in only:
            continue
        # 撮る位置が減ったときに、前の画像が今の画面に見えないように消す
        for old in glob.glob(os.path.join(shots, f"combo_{n}[._]*png")):
            os.remove(old)
        for suffix, dx in (("", 0), ("_snow", SNOW_DX)):
            g.capture_at(os.path.join(shots, f"combo_{n}{suffix}.png"), x + dx + 12, y + 10, zoom=8)
            for k, (i, j) in enumerate(combo_centers(n), 1):
                g.capture_at(os.path.join(shots, f"combo_{n}_{k:02d}{suffix}.png"), x + dx + i, y + j, zoom=FULL_ZOOM)


def shoot_combos(a, sve, name, out, only=()):
    """保存データを開き直して、組み合わせの区画を撮る。駅・港・空港の名札は駅の屋根と停車場に重なるので消す。
    a.night なら夜にして shots_night/ に撮る（昼の画面は残す）。"""
    shots = os.path.join(out, "shots_night" if a.night else "shots")
    os.makedirs(shots, exist_ok=True)
    dest = load_env(a.env, os.path.join(ROOT, "work", "checkmap", "shoot"), sve)
    try:
        with game.Game(dest, name, a.port, client=a.mcp_client, port_range=a.port_range, pak_dir=a.pak,
                       rewrite_roads=False, simuconf_extra=["show_names = 0"], night=a.night) as g:
            if a.night:
                g.pause_at_night()  # 暗くなっていなければ、撮る前に止まる
            combo_shots(g, shots, only)
    finally:
        shutil.rmtree(dest, ignore_errors=True)


def shoot(g, rows, out, only=()):
    """全体の見渡しと、区画ごとの画面を out/shots/ に撮る。only（区画の番号）があれば、その区画の画面だけ。
    組み合わせの区画は、保存の後に shoot_combos で撮る。"""
    shots = os.path.join(out, "shots")
    os.makedirs(shots, exist_ok=True)
    if only:
        for chunk, name in views(rows):
            if chunk[0]["section"] in only:
                g.capture_at(os.path.join(shots, name), *focus(chunk), zoom=4)
        return
    x2 = max(r["x"] + width(r["item"]) for r in rows)
    y2 = max(r["y"] + (BIG_H if r["item"]["type"] in WATER_BUILDINGS else CELL_H) for r in rows)
    x2 = max([x2] + [x + COMBO_W for _, _, x, _ in combos()])
    overview(g, os.path.join(shots, "overview.png"), x2, y2, 0)
    overview(g, os.path.join(shots, "overview_snow.png"), x2, y2, SNOW_DX)
    for chunk, name in views(rows):
        g.capture_at(os.path.join(shots, name), *focus(chunk), zoom=4)


def views(rows):
    """画面 1 枚に写す升の組と画像の名前。同じ区画の同じ段の、左端の差が SHOT_SPAN タイル未満の升を 1 枚にする。"""
    out, chunk, count = [], [], {}
    for r in rows:
        if chunk and (r["section"] != chunk[0]["section"] or r["y"] != chunk[0]["y"] or r["x"] - chunk[0]["x"] >= SHOT_SPAN):
            out.append(chunk)
            chunk = []
        chunk.append(r)
    if chunk:
        out.append(chunk)
    named = []
    for chunk in out:
        no = chunk[0]["section"]
        count[no] = count.get(no, 0) + 1
        named.append((chunk, f"{no}_{count[no]:02d}.png"))
    return named


# ---------------- 一覧 ----------------
def ja_names(path=None):
    """text/ja.tab の {名前: 訳}。"""
    with open(path or os.path.join(ROOT, "text", "ja.tab"), encoding="utf-8-sig") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith(("#", "§"))]
    return dict(zip(lines[::2], lines[1::2]))


PROBLEMS_HEAD = "## 開き直して 1 年進めた後の食い違い: "  # index.md の見出し（pack_zip が 0 件かを読む）


def write_lists(out, rows, ja, changed, ng, shapes, items, conditions, problems=()):
    """index.tsv・index.md・missing.tsv を書く。返り値は置けなかった物の数。ng は {(k, 側): 理由}。"""
    os.makedirs(out, exist_ok=True)
    bad = {}
    for k, r in ((f"i{n}", r) for n, r in enumerate(rows)):
        whys = [f"{side}: {ng[(k, side)]}" for side, _ in sides(r) if (k, side) in ng]
        if r["why"]:
            whys = [r["why"]]
        if whys:
            name = r["item"]["name"] + (f"（{r['variant']}）" if r["variant"] else "")
            if name in bad and bad[name][0]["obj"] != r["item"]["obj"]:
                name += f"（{r['item']['obj']}）"
            entry = bad.setdefault(name, (r["item"], []))
            entry[1].extend(w for w in whys if w not in entry[1])

    def put(fname, lines):
        with open(os.path.join(out, fname), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")

    combo_bad = [(n, title, [f"{side}: {ng[(f'combo{n}', side)]}" for side in ("温暖", "降雪") if (f"combo{n}", side) in ng])
                 for n, title, _, _ in combos()]
    combo_bad = [c for c in combo_bad if c[2]]
    table = ["section\tno\tmain_no\tname\tname_ja\tvariant\tx\ty\tsnow_x\tshape\tshape_reason\tchange\tstatus"]
    for n, r in enumerate(rows):
        i = r["item"]
        shape = shapes.get(f"i{n}", "")
        short, why = shape.split("|", 1) if "|" in shape else (shape, "")
        failed = bool(r["why"]) or any((f"i{n}", s) in ng for s, _ in sides(r))
        table.append("\t".join(str(v) for v in (
            r["title"], r["no"], r["main_no"], i["name"], ja.get(i["name"], ""), r["variant"], r["x"], r["y"] + 2,
            "" if warm_only(r) else r["x"] + SNOW_DX, short, why, changed.get((i["obj"], i["name"]), ""), "ng" if failed else "ok")))
    put("index.tsv", table)
    put("missing.tsv", ["name\tname_ja\tkind\treason"] + [
        f"{n}\t{ja.get(item['name'], '')}\t{item['kind']}\t{' / '.join(why)}" for n, (item, why) in sorted(bad.items())]
        + [f"組み合わせ {n}\t{title}\tcombo\t{' / '.join(why)}" for n, title, why in combo_bad])
    md = ["# 検証マップ", "", "## 開くのに要るもの", ""] + [f"- {c}" for c in conditions]
    md += ["", f"## 区画（温暖側の座標。降雪側は x+{SNOW_DX}。車両と地面の見本は温暖側だけ）", "", "| 区画 | 見出し | 升の数 | 始まり (x, y) |", "|---|---|---|---|"]
    for r in rows:
        if r["header"]:
            md.append(f"| {r['section']} | {r['title']} | {sum(1 for s in rows if s['section'] == r['section'])} | ({r['x']}, {r['y']}) |")
    md += ["", "## 組み合わせの区画（つなぎ目を見る並び）", "", "| 番号 | 中身 | 始まり (x, y) |", "|---|---|---|"]
    md += [f"| c{n} | {title} | ({x}, {y}) |" for n, title, x, y in combos()]
    md += ["", f"## 置けなかった物: {len(bad) + len(combo_bad)}", ""] + [f"- 組み合わせ {n}（{title}）: {' / '.join(w)}" for n, title, w in combo_bad]
    md += [""] + [f"- {n}（{ja.get(item['name'], '')}）: {' / '.join(w)}" for n, (item, w) in sorted(bad.items())]
    md += ["", f"{PROBLEMS_HEAD}{len(problems)}", ""] + [f"- {p}" for p in problems]
    md += ["", "## わざと置かない種類", "", "| 種類 | 数 | 理由 | どこで見られるか |", "|---|---|---|---|"]
    for obj, (why, where) in EXCLUDED.items():
        md.append(f"| {obj} | {sum(1 for i in items if i['obj'] == obj)} | {why} | {where} |")
    put("index.md", md)
    return len(bad) + len(combo_bad)


def save_name(version):
    """保存データの名前（拡張子なし）。名前に点があると、本体は後ろを拡張子と取って読めない。"""
    return f"pak256_checkmap_{version.replace('.', '_')}"


def zip_path(version, dist=package.DIST):
    return os.path.join(dist, f"pak256-{version}-checkmap.zip")


def pack_zip(out, version, dist=package.DIST):
    """出力のフォルダ out から、Release に添付する zip を dist に作ってパスを返す。
    中身は直下に保存データ・index.md・index.tsv の 3 つだけ。作れないときは ValueError（古い zip も残さない）。"""
    path = zip_path(version, dist)
    if os.path.isfile(path):
        os.remove(path)
    sve = save_name(version) + ".sve"
    names = [sve, "index.md", "index.tsv"]
    lost = [n for n in names + ["missing.tsv"] if not os.path.isfile(os.path.join(out, n))]
    if lost:
        raise ValueError(f"{out} に無い: {' '.join(lost)}（先に検証マップを作る）")
    saves = sorted(glob.glob(os.path.join(glob.escape(out), "*.sve")))
    if len(saves) != 1:
        raise ValueError(f"保存データが {len(saves)} 個ある: {' '.join(os.path.basename(p) for p in saves)}")
    with open(os.path.join(out, "missing.tsv"), encoding="utf-8") as f:
        missing = len(f.read().splitlines()) - 1
    if missing:
        raise ValueError(f"置けなかった物が {missing} 件残っている（missing.tsv）")
    with open(os.path.join(out, "index.md"), encoding="utf-8") as f:
        if PROBLEMS_HEAD + "0" not in f.read().splitlines():
            raise ValueError("開き直した後の食い違いが残っている（index.md）")
    os.makedirs(dist, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        for n in names:
            info = zipfile.ZipInfo(n, package.FIXED_TIME)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(os.path.join(out, n), "rb") as f:
                z.writestr(info, f.read())
    return path


def private_words(env, root=ROOT):
    """zip に入っていてはいけない語の [(種類, 語)]。公開のリポジトリなので、コードに書かず実行する環境から取る。"""
    words = [("ユーザー名", getpass.getuser()), ("ホーム", os.path.expanduser("~")), ("リポジトリ", root),
             ("検証環境", os.path.abspath(env))]
    return [(kind, w) for kind, w in words if len(w) >= 3]


# 手元のフォルダのパスの一般の形（区切りを / にそろえて小文字にした文に当てる）
PRIVATE_PATTERNS = (("ユーザーのフォルダ", r"[a-z]:/+users/+[^/\x00\n]+"), ("ホームのフォルダ", r"/(?:home|users)/+[^/\x00\n ]+/"))


def unpack_save(data):
    """保存データの中身。圧縮を解けない形は ValueError（中を見ずに通さないため）。"""
    if data.startswith(b"BZh"):
        return bz2.decompress(data)
    if data.startswith(b"\x1f\x8b"):
        return gzip.decompress(data)
    if data.startswith((b"Simutrans", b"<?xml")):
        return data
    raise ValueError(f"保存データの圧縮の形が分からない（先頭 {data[:4]!r}）")


def private_hits(data, words):
    """data の中の、手元のパスや名前の [(種類, 当たった所)]。大文字小文字と区切りの向きは問わない。"""
    def norm(b):
        return b.replace(b"\\", b"/").lower()

    text = norm(data)
    hits = []
    for kind, word in words:
        for enc in ("utf-8", "cp932"):
            try:
                w = norm(word.encode(enc))
            except UnicodeEncodeError:
                continue
            at = text.find(w)
            if at >= 0:
                hits.append((kind, text[max(0, at - 20):at + len(w) + 20].decode("utf-8", errors="replace")))
                break
    for kind, pattern in PRIVATE_PATTERNS:
        m = re.search(pattern.encode(), text)
        if m:
            hits.append((kind, m[0].decode("utf-8", errors="replace")))
    return hits


def check_zip(path, version, dest, words):
    """添付する zip を空のフォルダ dest に展開して調べ、問題の文の並びを返す。zip が読めなければ ValueError。"""
    if not os.path.isfile(path):
        raise ValueError(f"zip が無い: {path}（先に --zip で作る）")
    names = [save_name(version) + ".sve", "index.md", "index.tsv"]
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    with zipfile.ZipFile(path) as z:
        got = z.namelist()
        if sorted(got) != sorted(names):
            raise ValueError(f"zip の中身が 3 つと違う: {got}（期待: {names}）")
        z.extractall(dest)
    problems = []
    for name in names:
        with open(os.path.join(dest, name), "rb") as f:
            data = f.read()
        if name.endswith(".sve"):
            data = unpack_save(data)
        problems += [f"{name} に{kind}がある: {where}" for kind, where in private_hits(data, words)]
    return problems


def log_warnings(text):
    """本体のログの警告の行（Warning・ERROR）。保存データを開くときの踏切の既知の行は除く。"""
    return [ln for ln in text.splitlines() if ln.startswith(("Warning", "ERROR")) and not CROSSING_LINE.search(ln)]


def open_saved(a, sve, name):
    """保存データを開いて、((地図の横, 縦), 編成の数, 警告の行) を返す。"""
    dest = load_env(a.env, os.path.join(ROOT, "work", "checkmap", "checkzip_env"), sve)
    try:
        with game.Game(dest, name, a.port, client=a.mcp_client, port_range=a.port_range, pak_dir=a.pak,
                       rewrite_roads=False, extra_args=["-log", "1", "-debug", "3"]) as g:
            size = tuple(int(v) for v in g.sq('return world.get_size().x + " " + world.get_size().y').split())
            convoys = len(convoy_state(g))
            with open(os.path.join(g.work, "simu.log"), encoding="utf-8", errors="replace") as f:
                warnings = log_warnings(f.read())
    finally:
        shutil.rmtree(dest, ignore_errors=True)
    return size, convoys, warnings


def check_attachment(a):
    """添付する zip の確かめ。返り値は終了コード（手元のパスや名前・開けない・空の地図なら 1）。"""
    dest = os.path.join(ROOT, "work", "checkmap", "checkzip")
    path = zip_path(a.version)
    try:
        problems = check_zip(path, a.version, dest, private_words(a.env))
    except (ValueError, OSError, zipfile.BadZipFile) as ex:
        print(f"[checkmap] zip を確かめられない: {ex}")
        return 1
    name = save_name(a.version)
    for p in problems:  # ゲームで開けずに止まっても、当たった所は出す
        print(f"[checkmap] 問題: {p}")
    found = len(problems)
    size, convoys, warnings = open_saved(a, os.path.join(dest, name + ".sve"), name)
    print(f"[checkmap] 開けた: 地図 {size[0]}×{size[1]}・編成 {convoys}・ログの警告（踏切の行を除く）{len(warnings)} 件")
    for line in warnings[:10]:
        print(f"[checkmap]   {line}")
    if size != (MAP_SIZE, MAP_SIZE):
        problems.append(f"地図が {MAP_SIZE} 四方でない（保存データでない地図が開いた）: {size}")
    if not convoys:
        problems.append("編成が 0（車両を置いた保存データではない）")
    for p in problems[found:]:
        print(f"[checkmap] 問題: {p}")
    print(f"[checkmap] {os.path.relpath(path, ROOT)} の確かめ: 問題 {len(problems)} 件")
    return 1 if problems else 0


def shot_sections(shots, rows):
    """--shots の語を区画の番号にする（crossing は踏切の区画の全部）。"""
    out = []
    for n in shots:
        out += sorted({r["section"] for r in rows if r["key"] == "crossing"}) if n == "crossing" else [n]
    return out


def only_combos(shots):
    """--shots が組み合わせの区画（c1〜）だけを指しているか。"""
    return bool(shots) and all(n.startswith("c") for n in shots)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", action="store_true", help="ゲーム無しで一覧だけを書く（pak も組まない）")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--zip", action="store_true", help="作り済みの出力から、Release に添付する zip を dist/ に作るだけ（--version はタグの名前）")
    mode.add_argument("--check-zip", action="store_true", help="dist/ の添付する zip に手元のパスや名前が無く、--pak の pak で開けるかを確かめるだけ")
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"), help="検証環境（環境変数 PAK256_GAME_ENV でも）")
    ap.add_argument("--port", type=int)
    ap.add_argument("--version", required=True, help="版の名前（出力のフォルダと保存データの名前。例 v0.20.0）")
    ap.add_argument("--prev", help="比べる前の版のタグ（例 v0.19.0）。無ければ 00 の区画は作らない")
    ap.add_argument("--pak", help="build/pak/ の代わりに入れる pak のフォルダ（配布の zip を展開した pak256/ など）")
    ap.add_argument("--no-build", action="store_true", help="pak を組み直さない（組んだ直後だけ）")
    ap.add_argument("--shots", nargs="*", metavar="区画", help="画面も撮る。区画の番号（例 00 48 c5。組み合わせは c1〜c10。踏切の区画は crossing）を渡すと、その区画だけ。c だけを渡し、保存データがあれば、作り直さずに撮る")
    ap.add_argument("--night", action="store_true", help="組み合わせの区画を夜にして shots_night/ に撮る（--shots に c の番号だけを渡す）")
    ap.add_argument("--port-range")
    ap.add_argument("--mcp-client")
    a = ap.parse_args()
    if (a.check_zip or not a.plan and not a.zip) and (not a.env or a.port is None):
        ap.error("--env と --port か、--plan が要る")
    if not re.fullmatch(r"\w[\w.\-]*", a.version):
        ap.error("--version はフォルダの名前に使える字だけ（英数字・_・.・-）")
    if a.night and (a.plan or a.zip or a.check_zip or not a.shots
                    or not all(re.fullmatch(r"c\d+", n) for n in a.shots)):
        ap.error("--night は撮るときの組み合わせの区画だけ（--shots c1 c5 のように c の番号を渡す。--plan・--zip・--check-zip とは使わない）")
    if a.check_zip:
        return check_attachment(a)
    start = time.monotonic()
    out = os.path.join(ROOT, "work", "checkmap", a.version)
    if a.zip:
        try:
            path = pack_zip(out, a.version)
        except ValueError as ex:
            sys.exit(f"[checkmap] zip を作らない: {ex}")
        print(f"[checkmap] {os.path.relpath(path, ROOT)}")
        return 0
    if not a.plan and not a.no_build and not a.pak:
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build.py")], check=True, stdout=subprocess.DEVNULL)
    # 置く物はこのリポジトリの dat から拾う（--pak を使うときは、同じ版をチェックアウトして流す）
    dat_dirs = stage_dats(ROOT, os.path.join(ROOT, "work", "checkmap", "dat"))
    items = read_items(dat_dirs)
    if not items:
        sys.exit("[checkmap] 置く物が 0 件")
    check_kinds(items)
    changed = changes(items, read_items(prev_dats(a.prev))) if a.prev else {}
    rows = layout(sections(items, changed), items)
    if a.shots:
        a.shots = shot_sections(a.shots, rows)
    unknown = sorted(set(a.shots or ()) - {r["section"] for r in rows} - {f"c{n}" for n, _, _, _ in combos()})
    if unknown:
        ap.error(f"--shots に無い区画の番号: {' '.join(unknown)}（index.md の番号。全部の物の区画は 2 桁、組み合わせは c1〜c10）")
    ja = ja_names()
    name = save_name(a.version)
    sve = os.path.join(out, name + ".sve")
    if not a.plan and only_combos(a.shots) and os.path.isfile(sve):
        shoot_combos(a, sve, name, out, a.shots)
        print(f"[checkmap] 保存データから組み合わせの区画を撮り直した（{time.monotonic() - start:.0f} 秒）。出力: {os.path.relpath(out, ROOT)}")
        return 0
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    ng, shapes, problems = {}, {}, []
    if not a.plan:
        with game.Game(a.env, SAVE, a.port, client=a.mcp_client, port_range=a.port_range, pak_dir=a.pak, drive="right") as g:
            ng, shapes, ids = lay(g, rows, ja, combo_houses(items))
            check_convoys(g, [(f"i{n}", r) for n, r in enumerate(rows)], ids, ng)
            labels = [f"看板が置けない（{k[6:]}・{side}側）: {why}" for (k, side), why in ng.items() if k.startswith("label ")]
            g.sq("gui.close_all_windows(); return 1")
            saved_state = snapshot(g, [(f"i{n}", r) for n, r in enumerate(rows)])
            saved = g.sq(f'return world.save_game("{name}")', timeout=600)
            if saved != "None":
                raise RuntimeError(f"save_game が失敗: {saved}")
            shutil.copyfile(os.path.join(g.work, "save", name + ".sve"), sve)
            if a.shots is not None:
                shoot(g, rows, out, a.shots)
        numbered = [(f"i{n}", r) for n, r in enumerate(rows)]
        crossings = [(r["x"] + dx + 2, r["y"] + 3) for k, r in numbered if r["item"]["obj"] == "crossing" and r["call"]
                     for side, dx in sides(r) if (k, side) not in ng]
        crossings += [(x + dx + i, y + j) for n, _, x, y in combos() for i, j in COMBO_CROSSINGS.get(n, ())
                      for side, dx in (("温暖", 0), ("降雪", SNOW_DX)) if (f"combo{n}", side) not in ng]
        if a.shots is not None and (not a.shots or any(n.startswith("c") for n in a.shots)):
            shoot_combos(a, sve, name, out, a.shots)
        problems = labels + reopen(a, sve, name, rows, numbered, crossings, saved_state)
    conditions = ["pakset: pak256（このリポジトリの pak だけ。アドオンは入れない）", "通行: 右側",
                  f"保存データ: {name}.sve（地図は 1024 四方。降雪側は x=512〜の台地）"]
    bad = write_lists(out, rows, ja, changed, ng, shapes, items, conditions, problems)
    placed = sum(1 for i in items if i["obj"] not in EXCLUDED)
    print(f"[checkmap] 物 {len(items)}（置く {placed}・置かない {len(items) - placed}・升 {len(rows)}・変わった {len(changed)}）・"
          f"置けなかった物 {bad}・食い違い {len(problems)}・{time.monotonic() - start:.0f} 秒。出力: {os.path.relpath(out, ROOT)}")
    return 1 if bad or problems else 0


if __name__ == "__main__":
    sys.exit(main())
