"""街の建物の組を変えて街を育て、種類ごとの棟数の割合・段の合計・隣が同じ絵の割合を数える（#1025・#1038）。MIT License。

先に tools/build.py を流す。
  python -X utf8 tools/town_mix.py paks <出力> [--sets 組のファイル]
  python -X utf8 tools/town_mix.py run <出力> <組:条件[:回]> ... --env <検証環境> --ports 47860-47865 [--shots x,y ...]
  python -X utf8 tools/town_mix.py table <出力>

数える建物は、build/dat/city の town_buildings（1×1）・large_buildings（2×2。#1052）・town_blocks（3×1 と 2×2。#1092）・town_towers（3×3 と 3×1。#1094）の全部。本社は街が建てないので数えない。

組のファイル（YAML。例は tools/town_mix_sets.yaml）は、組の名前ごとに、今の dat からの変え方を書く。組 now（今の dat のまま）はいつもある。
  only: [建物, ...]          この建物だけにする（建物の名前は dat のファイル名。house_small など）
  drop: [建物, ...]          この建物を外す
  copies: {新しい名前: 元}   今の絵を名前だけ替えて写した仮の建物を足す（数えるためだけの物。コミットしない）
  reset_years: true          今の登場年・引退年を消して、全部を 1900 年からにする
  years: {建物: [登場年, 引退年]}   年を書き換える（引退年 null は引退しない。仮の建物に書かなければ元の建物の指定を使う）
  preserve: [建物, ...]      建て替えない建物にする（preservation_year=1）
  big: {名前: {type, level, dims: [幅, 奥行き], chance, intro_year, retire_year（省ける）}}
                             複数の升の仮の建物（色の箱。向き 4 つ）を足す（#1052。数えるためだけの物）

表の「棟数」と割合・段の合計は升の数で数える（1×1 の街では棟の数と同じ）。「大きい棟」は複数の升の建物の棟の数、「大きい升」はその升の割合。

条件は、on（年代設定が入で、保存データの年 1930 のまま）・on1990（1990 年に進めてから育てる）・shift（1930 年に中くらいまで育て、
1990 年に進めて大きくし、保存して読み直す）・shift2（1930 年に中くらいまで育て、1960 年に進めて 3 段、1990 年に進めて残り）・shift3（shift2 の年を 1940・1955・1990 にした物）・late（1990 年に始め、2005 年・2020 年に進めて育て続ける）・off（年代設定が切）・
era1900（1900 年に始め、1904 年・1921 年に進めて育てる。#1475）。
回を省くと 1。回を変えると都市の位置がずれる。同じ結果のファイルがあれば流さないので、やり直すときは消す。
街は輸送なしで、道路の格子を先に敷き、change_size で人口を足して育てる。8 都市（温帯 4・雪の台地 4）。
"""
import argparse
import collections
import concurrent.futures
import glob
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAVE = "flat_1024_left_3"
# 街が建てる建物の dat のフォルダ（build/dat/city の下）。それぞれ city.<名前>.pak に組む（attraction は街の成長で建つ観光地）
CITY_DIRS = ("town_buildings", "large_buildings", "town_blocks", "town_towers", "attraction")
MODES = ("on", "on1990", "shift", "shift2", "shift3", "late", "off", "era1900")
# 温帯の 4 都市の位置。雪の台地の 4 都市は x + 512、高さ 8
BASE = [(120, 120), (300, 120), (120, 300), (300, 300)]
# 条件ごとの育て方: (段の名前, 育てる前に進める年, 1 都市ごとに足す人口の区切り)。段の終わりごとに数える
STAGES = (("small", None, []), ("medium", None, [4000, 3000]), ("large", None, [4000] * 6 + [1000]))
SHIFT2_STAGES = (("small", None, []), ("medium", None, [4000, 3000]), ("mid1960", 1960, [4000] * 3),
                 ("large", 1990, [4000] * 3 + [1000]))
# late は on1990 と同じく 1990 年に始め、2020 年まで育て続ける
LATE_STAGES = (("small", None, []), ("medium", None, [4000, 3000]), ("mid2005", 2005, [4000] * 3),
               ("large", 2020, [4000] * 3 + [1000]))
# shift3 は shift2 より育てる年を細かくする（1940 年・1955 年・1990 年。1930・40 年代に引退する建物を数えるため）
SHIFT3_STAGES = (("small", None, []), ("medium", 1940, [4000, 3000]), ("mid1960", 1955, [4000] * 3),
                 ("large", 1990, [4000] * 3 + [1000]))
# era1900 は 1900 年 1 月に始め（game.py の start_year）、1904 年と 1921 年に進めて育てて数える（#1475）
ERA1900_STAGES = (("small", None, []), ("y1904", 1904, [4000, 3000]), ("y1921", 1921, [4000] * 3))
KEYS = ("only", "drop", "copies", "reset_years", "years", "preserve", "big")
BIG_KEYS = ("type", "level", "dims", "chance", "intro_year")
NAME = re.compile(r"[A-Za-z0-9-]+(_[A-Za-z0-9-]+)*")   # 結果のファイル名を __ で分けるので、_ は続けて使えない


# ---- 組（ゲームを使わない） ----

def load_sets(path):
    """組のファイルを読み、組 now を足して返す。"""
    data = {}
    if path:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError("組のファイルは、組の名前をキーにした表にする")
    sets = {"now": {}}
    for name, spec in data.items():
        spec = spec or {}
        if name == "now" or not NAME.fullmatch(str(name)):
            raise ValueError(f"組の名前が使えない: {name}")
        unknown = set(spec) - set(KEYS)
        if unknown:
            raise ValueError(f"組 {name} に知らないキー: {', '.join(sorted(unknown))}")
        sets[name] = spec
    return sets


def apply_set(dats, spec):
    """今の dat（{建物: 本文}）に組の指定を当てた {建物: 本文} を返す。"""
    copies = spec.get("copies") or {}
    for new, base in copies.items():
        if new in dats or base not in dats:
            raise ValueError(f"仮の建物 {new}: {base}（新しい名前が今の建物と同じか、元の建物が無い）")
    out = dict(dats)
    for new, base in copies.items():
        line = f"name=pak256_{base}\n"
        if line not in out[base]:
            raise ValueError(f"{base} の dat に {line.strip()} が無い")
        out[new] = dats[base].replace(line, f"name=pak256_{new}\n", 1)
    for key in ("only", "drop", "preserve", "years"):
        missing = [b for b in spec.get(key) or [] if b not in out]
        if missing:
            raise ValueError(f"{key} に無い建物: {', '.join(missing)}")
    only = spec.get("only")
    if only is not None:
        out = {k: v for k, v in out.items() if k in only or k in copies}
    for name in spec.get("drop") or []:
        out.pop(name, None)
    years = spec.get("years") or {}
    preserve = spec.get("preserve") or []
    for name, text in out.items():
        year = years.get(name, years.get(copies.get(name)))
        if year is not None or spec.get("reset_years"):
            intro, retire = year or (1900, None)
            text = re.sub(r"(?m)^retire_year=.*\n", "", text)
            lines = f"intro_year={intro}\n" + (f"retire_year={retire}\n" if retire else "")
            text, n = re.subn(r"(?m)^intro_year=.*\n", lines, text)
            if n != 1:
                raise ValueError(f"{name} の dat に intro_year の行が 1 つでない")
        if name in preserve:
            text, n = re.subn(r"(?m)^(intro_year=.*\n)", r"\1preservation_year=1\n", text)
            if n != 1:
                raise ValueError(f"{name} の dat に intro_year の行が 1 つでない")
        out[name] = text
    for name, big in (spec.get("big") or {}).items():
        if name in out:
            raise ValueError(f"複数の升の仮の建物 {name}: 同じ名前の建物がある")
        out[name] = big_dat(name, big)
    return out


def big_dat(name, big):
    """複数の升の仮の建物の dat。絵は big_image の <名前>.png（向き → 奥行き → 幅の順のセル）。"""
    if not set(BIG_KEYS) <= set(big) <= set(BIG_KEYS) | {"retire_year", "build_time"}:
        raise ValueError(f"big の {name} は {', '.join(BIG_KEYS)} を書く（retire_year・build_time は書いてもよい）")
    w, h = big["dims"]
    lines = ["obj=building", f"name=pak256_{name}", "copyright=trial", f"type={big['type']}", f"level={big['level']}",
             f"chance={big['chance']}", f"dims={w},{h},4", f"intro_year={big['intro_year']}", "needs_ground=1"]
    if big.get("retire_year"):
        lines.append(f"retire_year={big['retire_year']}")
    if big.get("build_time"):   # type=cur を街の中に建てる人口
        lines.append(f"build_time={big['build_time']}")
    cell = 0
    for layout in range(4):
        sw, sh = (w, h) if layout % 2 == 0 else (h, w)
        for y in range(sh):
            for x in range(sw):
                lines += [f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.0.{cell}" for season in range(4)]
                cell += 1
    return "\n".join(lines) + "\n-\n"


def big_image(path, big):
    """仮の建物の絵。升ごとに、平らな屋根の低い箱（数えるためだけで、見た目は見ない）。"""
    from PIL import Image, ImageDraw
    w, h = big["dims"]
    sheet = Image.new("RGBA", (256 * 4 * w * h, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for i in range(4 * w * h):
        x, z = 256 * i, 40
        d.polygon([(x, 192 - z), (x + 128, 256 - z), (x + 128, 255), (x, 191)], fill=(110, 80, 130))
        d.polygon([(x + 128, 256 - z), (x + 255, 192 - z), (x + 255, 191), (x + 128, 255)], fill=(88, 64, 104))
        d.polygon([(x + 128, 128 - z), (x + 255, 192 - z), (x + 128, 256 - z), (x, 192 - z)], fill=(150, 108, 176))
    sheet.save(path)


def types_of(texts):
    """dat の本文の並びから {name: (type, level)}。"""
    types = {}
    for text in texts:
        d = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
        types[d["name"]] = (d["type"], int(d.get("level", 0)))
    return types


def sizes_of(texts):
    """dat の本文の並びから {name: 升の数}。"""
    sizes = {}
    for text in texts:
        d = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
        w, h = (d.get("dims") or "1,1").split(",")[:2]
        sizes[d["name"]] = int(w) * int(h)
    return sizes


def read_dats(folder):
    dats = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.dat"))):
        with open(path, encoding="utf-8") as f:
            dats[os.path.basename(path)[:-4]] = f.read()
    return dats


def read_city_dats(src):
    """src（build/dat/city）の下の街の建物の dat を読み、({建物: 本文}, {建物: フォルダの名前}) を返す。"""
    dats, origin = {}, {}
    for kind in CITY_DIRS:
        found = read_dats(os.path.join(src, kind))
        if not found:
            raise RuntimeError(f"dat が無い。先に tools/build.py を流す: {os.path.join(src, kind)}")
        both = sorted(set(found) & set(dats))
        if both:
            raise RuntimeError(f"{kind} に、ほかのフォルダと同じ名前の dat がある: {', '.join(both)}")
        dats.update(found)
        origin.update(dict.fromkeys(found, kind))
    return dats, origin


def make_paks(out, sets):
    import build
    src = os.path.join(ROOT, "build", "dat", "city")
    # CITY_DIRS に無い建物の pak が写しに残ると、ゲームには建つのに数えから外れる（#1094）。本社は街が建てないので残してよい
    left = [os.path.basename(p)[5:-4] for p in sorted(glob.glob(os.path.join(ROOT, "build", "pak", "city.*.pak")))]
    left = [k for k in left if k not in CITY_DIRS + ("headquarters",)]
    if left:
        raise RuntimeError(f"数えない建物の pak が build/pak に残っている: {', '.join(left)}（CITY_DIRS に足すか、pak を消してから流す）")
    now, origin = read_city_dats(src)
    for name, spec in sets.items():
        texts = apply_set(now, spec)
        folder = os.path.join(out, name)
        shutil.rmtree(folder, ignore_errors=True)
        # 画像は元の dat のフォルダの物を使うので、写してから dat を書き換える
        dats = os.path.join(folder, "dat")
        for kind in CITY_DIRS:
            shutil.copytree(os.path.join(src, kind), dats, dirs_exist_ok=True)
        for path in glob.glob(os.path.join(dats, "*.dat")):
            os.remove(path)
        for key, big in (spec.get("big") or {}).items():
            big_image(os.path.join(dats, key + ".png"), big)
        for key, text in texts.items():
            with open(os.path.join(dats, key + ".dat"), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        pak = os.path.join(folder, "pak")
        shutil.copytree(os.path.join(ROOT, "build", "pak"), pak)
        # 元のフォルダと同じ名前の pak に組み分ける。写しは元の建物の側、仮の建物（big）は town_buildings の側
        copies = spec.get("copies") or {}
        for kind in CITY_DIRS:
            keys = sorted(k for k in texts if origin.get(copies.get(k, k), CITY_DIRS[0]) == kind)
            target = os.path.join(pak, f"city.{kind}.pak")
            if os.path.exists(target):
                os.remove(target)
            if keys:   # 組に無い側の pak は置かない（only・drop で外した建物が残らないように）
                subprocess.run([build.MAKEOBJ, "pak256", target.replace(os.sep, "/")]
                               + [os.path.join(dats, k + ".dat").replace(os.sep, "/") for k in keys], check=True, capture_output=True)
        print(name, len(texts))


# ---- ゲームで数える ----

def cities(run):
    d = (run - 1) * 7
    return [(x + d, y + d, 0) for x, y in BASE] + [(x + d + 512, y + d, 8) for x, y in BASE]


def grow_roads(g, places):
    for x, y, z in places:
        print(g.sq(f'return "city " + command_x(tool_add_city).work(player_x(1), coord3d({x},{y},{z}))', player_nr=1))
    for x, y, z in places:
        for dy in range(-13, 15, 3):
            g.city_road(x - 12, y + dy, x + 12, y + dy, z=z)
        for dx in (-12, -4, 4, 12):
            g.city_road(x + dx, y - 13, x + dx, y + 14, z=z)


def count(g, places, types, sizes):
    grid, centre = {}, {}
    for x0, y0, _ in places:
        for y in range(y0 - 70, y0 + 71, 11):
            code = (f'local s = ""; for (local y = {y}; y < {min(y + 11, y0 + 71)}; y++) for (local x = {x0 - 70}; x <= {x0 + 70}; x++) '
                    '{ local b = square_x(x, y).get_ground_tile().find_object(mo_building); if (b != null) s += x + " " + y + " " + b.get_desc().get_name() + ";"; } return s')
            for item in g.sq(code, timeout=120).split(";"):
                if item.strip():
                    x, yy, name = item.split()
                    if name in types:
                        grid[(int(x), int(yy))] = name
                        if max(abs(int(x) - x0), abs(int(yy) - y0)) <= 6:
                            centre[(int(x), int(yy))] = name
    pairs = same = 0
    same_names = collections.Counter()
    for (x, y), name in grid.items():
        for other in (grid.get((x + 1, y)), grid.get((x, y + 1))):
            if other:
                pairs += 1
                same += other == name
                if other == name:
                    same_names[name] += 1
    pop = g.sq('local n = 0; foreach (c in city_list_x()) n += c.get_citizens()[0]; return n', timeout=60)
    by_level = lambda names: dict(collections.Counter(f"{types[n][0]}{types[n][1]}" for n in names))
    names = collections.Counter(grid.values())
    big = {n: t for n, t in names.items() if sizes.get(n, 1) > 1}
    cities = []   # 都市ごとの内訳（工場が 1 つも無い都市や、同じ建物が多い都市を見つける）
    for x0, y0, _ in places:
        own = [n for (x, y), n in grid.items() if abs(x - x0) <= 70 and abs(y - y0) <= 70]
        cities.append({"buildings": by_level(own), "names": dict(collections.Counter(own))})
    return {"cities": cities, "big": sum(t / sizes[n] for n, t in big.items()), "big_tiles": sum(big.values()),
            "pop": int(pop), "buildings": by_level(grid.values()), "centre": by_level(centre.values()),
            "names": dict(names), "level_sum": sum(types[n][1] for n in grid.values()),
            "pairs": pairs, "same": same, "same_names": dict(same_names)}


def run_one(out, name, mode, index, env, port, shots):
    import balance_run
    import game
    if mode not in ("off", "era1900"):   # era1900 は start_year が年代設定を有効にする
        balance_run.patch_prepare()
    tag = f"{name}__{mode}__{index}"
    places = cities(index)
    folder = os.path.join(out, name)
    pak = os.path.join(folder, "pak")
    texts = read_dats(os.path.join(folder, "dat")).values()
    types, sizes = types_of(texts), sizes_of(texts)
    saved = None
    with game.Game(env, SAVE, port, pak_dir=pak, step_year=mode in ("on1990", "shift", "shift2", "shift3", "late", "era1900"),
                   start_year=1900 if mode == "era1900" else None) as g:
        use = g.sq("return world.use_timeline()")
        if use != ("false" if mode == "off" else "true"):
            raise RuntimeError(f"年代設定が {use}")

        def step_to(year):
            g.step_years(year - int(g.sq("return world.get_time().year")))

        if mode in ("on1990", "late"):
            step_to(1990)
        grow_roads(g, places)
        result = {}
        for stage, year, steps in {"shift2": SHIFT2_STAGES, "shift3": SHIFT3_STAGES, "late": LATE_STAGES,
                             "era1900": ERA1900_STAGES}.get(mode, STAGES):
            if mode == "shift" and stage == "large":
                step_to(1990)
                result["stepped"] = count(g, places, types, sizes)
            if year:
                step_to(year)
            for delta in steps:
                for n in range(len(places)):
                    g.sq(f"local l = []; foreach (c in city_list_x()) l.append(c); l[{n}].change_size({delta}); return 1",
                         timeout=900, player_nr=1)
                g.settle(3)
            g.settle(20)
            result[stage] = count(g, places, types, sizes)
            print(stage, result[stage]["pop"], flush=True)
        if mode == "shift":
            g.sq('world.save_game("mix"); return 1', timeout=60)
            time.sleep(10)
            saved = os.path.join(out, tag + ".sve")
            shutil.copyfile(os.path.join(g.work, "save", "mix.sve"), saved)
        with open(os.path.join(out, tag + ".json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1)
        g.sq("debug.set_game_speed(1); return 1")
        if shots:
            g.wait_month(7)  # 夏の絵で撮る
            g.settle(5, speed=1)
        for i, (x, y) in enumerate(shots):
            for zoom, label in ((3, "1x"), (5, "half")):
                g.capture_at(os.path.join(out, f"{tag}_{i}_{label}.png"), x, y, zoom)
    if saved:
        reload(out, tag, env, port, pak, saved, places, types, sizes)


def reload(out, tag, env, port, pak, saved, places, types, sizes):
    """保存した街を読み直して数える（結果は <tag>.reload）。"""
    import game
    original = game.prepare_workdir

    def prepare(env_, work, save, *args, **kwargs):
        placed = original(env_, work, save, *args, **kwargs)
        shutil.copyfile(saved, os.path.join(work, "save", save + ".sve"))
        return placed

    game.prepare_workdir = prepare
    with game.Game(env, SAVE, port, pak_dir=pak) as g:
        with open(os.path.join(out, tag + ".reload"), "w", encoding="utf-8") as f:
            json.dump(count(g, places, types, sizes), f)


def parse_job(spec):
    """「組:条件[:回]」を (組, 条件, 回) にする。"""
    parts = spec.split(":")
    if len(parts) not in (2, 3) or parts[1] not in MODES:
        raise ValueError(f"組:条件[:回] の形にする（条件は {', '.join(MODES)}）: {spec}")
    return parts[0], parts[1], int(parts[2]) if len(parts) == 3 else 1


def parse_ports(text):
    low, _, high = text.partition("-")
    return list(range(int(low), int(high or low) + 1))


def run_all(out, jobs, env, ports, shots):
    """jobs をポートの数だけ並べて、1 本ずつ別のプロセスで流す。"""
    free = queue.Queue()
    for p in ports:
        free.put(p)

    def job(spec):
        name, mode, index = spec
        tag = f"{name}__{mode}__{index}"
        if os.path.exists(os.path.join(out, tag + ".json")):
            print(tag, "結果があるので流さない（数え直すなら消すか、出力先を分ける）", flush=True)
            return tag, 0
        port = free.get()
        try:
            with open(os.path.join(out, tag + ".log"), "wb") as log:
                cmd = [sys.executable, "-X", "utf8", os.path.abspath(__file__), "one", out, name, mode, str(index), env, str(port)]
                code = subprocess.run(cmd + [f"{x},{y}" for x, y in shots], cwd=ROOT, stdout=log,
                                      stderr=subprocess.STDOUT, timeout=2400).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
        finally:
            free.put(port)
        print(tag, code, flush=True)
        return tag, code

    with concurrent.futures.ThreadPoolExecutor(len(ports)) as ex:
        failed = [t for t, c in ex.map(job, jobs) if c != 0]
    print("failed", failed)
    return 1 if failed else 0


# ---- 表（ゲームを使わない） ----

COLUMNS = (("住1", "res1"), ("住2", "res2"), ("住3", "res3"), ("商1", "com1"), ("商2", "com2"), ("商3", "com3"),
           ("工1", "ind1"), ("工2", "ind2"), ("工3", "ind3"), ("商4", "com4"))
STAGE_ORDER = ("small", "y1904", "y1921", "medium", "mid1960", "stepped", "large")
HEADER = ("組", "条件", "回数", "人口", "棟数", "段の合計", "棟数の幅", "家と長屋", "家と長屋の幅", "隣が同じ絵", "中心の低い建物") + tuple(c for c, _ in COLUMNS) + ("大きい棟", "大きい升")


def measures(stage):
    """数えた 1 回の 1 段分を (人口, 棟数, 段の合計, 家と長屋 %, 隣が同じ絵 %, 中心の低い建物 %, 種類ごとの %...) にする。"""
    b, c = stage["buildings"], stage["centre"]
    total, central = sum(b.values()), sum(c.values())
    share = lambda k: 100 * b.get(k, 0) / total if total else 0.0
    low = 100 * (c.get("res1", 0) + c.get("res2", 0)) / central if central else 0.0
    same = 100 * stage["same"] / stage["pairs"] if stage["pairs"] else 0.0
    return [stage["pop"], total, stage["level_sum"], share("res1") + share("res2"), same, low] + [share(k) for _, k in COLUMNS] + [stage.get("big", 0), 100 * stage.get("big_tiles", 0) / total if total else 0.0]


def summarize(results):
    """{(組, 条件): [1 回分の結果, ...]} から、段ごとの表の行 {段: [行, ...]} を作る。値は平均、幅は最大と最小の差（棟数と、家と長屋の割合）。"""
    tables = {}
    for stage in STAGE_ORDER:
        rows = []
        for (name, mode), runs in sorted(results.items()):
            values = [measures(r[stage]) for r in runs if stage in r]
            if not values:
                continue
            mean = [sum(v) / len(v) for v in zip(*values)]
            spread = lambda i: max(v[i] for v in values) - min(v[i] for v in values)
            rows.append([name, mode, str(len(values))] + [f"{m:.0f}" for m in mean[:3]] + [f"{spread(1):.0f}", f"{mean[3]:.1f}", f"{spread(3):.1f}"]
                        + [f"{m:.1f}" for m in mean[4:]])
        if rows:
            tables[stage] = rows
    return tables


USES = (("res", "住宅"), ("com", "商業"), ("ind", "工業"))


def use_table(results, stage="large"):
    """{(組, 条件): [結果]} から、用途 × 段の升の表を作る。同じ条件の組 now との差と、用途の割合を付ける。

    升の数は回の平均。「工業が最少の都市」は、都市ごとの内訳を持つ結果だけで出す。
    """
    means, lows = {}, {}
    for key, runs in results.items():
        stages = [r[stage] for r in runs if stage in r]
        if not stages:
            continue
        keys = {k for st in stages for k in st["buildings"]}
        means[key] = {k: sum(st["buildings"].get(k, 0) for st in stages) / len(stages) for k in keys}
        per_city = [sum(v for k, v in c["buildings"].items() if k.startswith("ind")) for st in stages for c in st.get("cities", [])]
        lows[key] = min(per_city) if per_city else None
    columns = sorted({k for m in means.values() for k in m if k.rstrip("0123456789") in dict(USES)})
    head = ["組", "条件"] + columns + [f"{label} 升（割合・今との差）" for _, label in USES] + ["工業が最少の都市"]
    rows = []
    for (name, mode), m in sorted(means.items(), key=lambda a: (a[0][1], a[0][0] != "now", a[0][0])):
        base = means.get(("now", mode))
        total = sum(m.values())
        cells = [name, mode]
        for k in columns:
            diff = f"（{m.get(k, 0) - base.get(k, 0):+.0f}）" if base and name != "now" else ""
            cells.append(f"{m.get(k, 0):.0f}{diff}")
        for use, _ in USES:
            tiles = sum(v for k, v in m.items() if k.rstrip("0123456789") == use)
            share = 100 * tiles / total if total else 0.0
            text = f"{tiles:.0f}（{share:.1f}%"
            if base and name != "now":
                was = sum(v for k, v in base.items() if k.rstrip("0123456789") == use)
                text += f"・{share - 100 * was / sum(base.values()):+.1f}pt"
            cells.append(text + "）")
        low = lows[(name, mode)]
        cells.append("-" if low is None else str(low))
        rows.append(cells)
    return "\n".join("| " + " | ".join(r) + " |" for r in [head, ["---"] * len(head)] + rows)


def read_results(out):
    results = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(out, "*__*__*.json"))):
        name, mode, _ = os.path.basename(path)[:-5].split("__")
        with open(path, encoding="utf-8") as f:
            results[(name, mode)].append(json.load(f))
    return results


def format_table(rows):
    return "\n".join("| " + " | ".join(r) + " |" for r in [list(HEADER), ["---"] * len(HEADER)] + rows)


# ---- 命令 ----

def main(argv=None):
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(HERE, "vehicle_check"))
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["one"]:   # run が子のプロセスで使う
        out, name, mode, index, env, port = argv[1:7]
        run_one(out, name, mode, int(index), env, int(port), [tuple(int(v) for v in s.split(",")) for s in argv[7:]])
        return 0
    ap = argparse.ArgumentParser(description="街の建物の組ごとの割合を数える（使い方は道具の先頭の説明）")
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("paks", help="組ごとの pak を作る（組 now はいつも作る）")
    p.add_argument("out")
    p.add_argument("--sets", help="組のファイル")
    p = sub.add_parser("run", help="ゲームで育てて数える")
    p.add_argument("out")
    p.add_argument("jobs", nargs="+", help="組:条件[:回]")
    p.add_argument("--env", required=True, help="検証環境のフォルダ")
    p.add_argument("--ports", required=True, help="MCP のポート（47860-47865 の形。数だけ並べて流す）")
    p.add_argument("--shots", nargs="*", default=[], help="数えた後に撮る場所 x,y")
    p = sub.add_parser("table", help="結果を表にする")
    p.add_argument("out")
    args = ap.parse_args(argv)
    out = os.path.abspath(args.out)
    if args.command == "paks":
        os.makedirs(out, exist_ok=True)
        make_paks(out, load_sets(args.sets))
    elif args.command == "run":
        jobs = [parse_job(j) for j in args.jobs]
        missing = sorted({n for n, _, _ in jobs if not os.path.isdir(os.path.join(out, n, "pak"))})
        if missing:
            ap.error(f"pak が無い組（先に paks を流す）: {', '.join(missing)}")
        return run_all(out, jobs, os.path.abspath(args.env), parse_ports(args.ports), [tuple(int(v) for v in s.split(",")) for s in args.shots])
    else:
        tables = summarize(read_results(out))
        if not tables:
            ap.error(f"結果が無い: {out}")
        for stage, rows in tables.items():
            print(f"## {stage}\n\n{format_table(rows)}\n")
        print(f"## large の用途と段ごとの升\n\n{use_table(read_results(out))}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
