"""街の建物の組を変えて街を育て、種類ごとの棟数・段の合計・隣が同じ絵の割合を数える（#1025）。MIT License。

先に tools/build.py を流し、リポジトリの根で実行する。
  python -X utf8 <この道具> paks <出力>                                   組ごとの pak のフォルダを作る
組 now は、今の dat のまま（年も建物も変えない）。P0〜P4 は #1025 で比べた組で、建物と年は道具の中で決めている。
  python -X utf8 <この道具> run <出力> <組> <on|off|on1990|shift> <回> <検証環境> <ポート> [--shots x,y ...]
on は年代設定が入で 1930 年、on1990 は 1990 年に進めてから育てる。shift は 1930 年に中くらいまで育て、1990 年に進めて大きくし、保存して読み直す。off は年代設定が切。回 2 以降は都市の位置をずらす。数えた値は <出力>/<組>_<on|off>_<回>.json。
街は輸送なしで、道路の格子を先に敷き、change_size で人口を足して育てる。
"""
import collections, glob, json, os, re, shutil, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "vehicle_check"))
import build
import game
from game import Game

SAVE = "flat_1024_left_3"
# #1025 の前の 11 種
OLD = ("townhall", "house_small", "house_wide", "row_house", "apartment", "shop", "store", "office", "workshop", "warehouse", "factory")
ADDED = ("apartment_tile", "apartment_gable", "store_terrace", "store_round", "office_stone", "office_brick")
# 組: 足す建物と、建て替えない（preservation_year）建物
SETS = {
    "P0": ((), ()),
    "P1": (ADDED, ()),
    "P2": (("apartment_gable", "office_stone", "store_terrace", "store_round"), ()),
    "P3a": (ADDED, ("house_wide",)),
    "P3b": (ADDED, ("house_wide", "row_house")),
    "P3c": (ADDED, ("house_small", "house_wide", "row_house")),
    "P4": (ADDED, ()),
    "now": ((), ()),   # 今の dat のまま
}
# 組 P4 の登場年と引退年（書かない建物は 1900 年からで引退しない）
YEARS = {"P4": {"apartment": (1900, 1980), "apartment_gable": (1950, None), "apartment_tile": (1980, None),
                "office_stone": (1900, 1950), "office_brick": (1900, 1980), "office": (1950, None),
                "store": (1900, 1960), "store_terrace": (1950, None), "store_round": (1960, None)}}
# 温帯の 4 都市と、雪の台地の 4 都市（x + 512、高さ 8）
BASE = [(120, 120), (300, 120), (120, 300), (300, 300)]
# 足す人口の区切り。区切りの終わりごとに数える
STAGES = (("small", []), ("medium", [4000, 3000]), ("large", [4000] * 6 + [1000]))


def town_types():
    """build/dat の街の建物の、name → (type, level)。建物を足しても数え落とさないように、dat から読む。"""
    types = {}
    for path in glob.glob(os.path.join(ROOT, "build", "dat", "city", "town_buildings", "*.dat")):
        with open(path, encoding="utf-8") as f:
            d = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
        types[d["name"]] = (d["type"], int(d.get("level", 0)))
    return types


def make_paks(out):
    src = os.path.join(ROOT, "build", "dat", "city", "town_buildings")
    every = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(src, "*.dat")))
    for name, (added, kept) in SETS.items():
        dats = os.path.join(out, "dat_" + name)
        shutil.rmtree(dats, ignore_errors=True)
        shutil.copytree(src, dats)
        # 今の dat に入っている年は外し、どの組も 1900 年からにしてから組の指定を足す（now は変えない）
        for path in ([] if name == "now" else glob.glob(os.path.join(dats, "*.dat"))):
            with open(path, encoding="utf-8") as f:
                text = re.sub(r"(?m)^retire_year=.*\n", "", f.read())
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(re.sub(r"(?m)^intro_year=.*$", "intro_year=1900", text))
        for key in kept:
            path = os.path.join(dats, key + ".dat")
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text.replace("intro_year=1900\n", "intro_year=1900\npreservation_year=1\n", 1))
        for key, (intro, retire) in YEARS.get(name, {}).items():
            path = os.path.join(dats, key + ".dat")
            with open(path, encoding="utf-8") as f:
                text = f.read()
            line = f"intro_year={intro}\n" + (f"retire_year={retire}\n" if retire else "")
            if "intro_year=1900\n" not in text:
                raise ValueError(path)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text.replace("intro_year=1900\n", line, 1))
        pak = os.path.join(out, "pak_" + name)
        shutil.rmtree(pak, ignore_errors=True)
        shutil.copytree(os.path.join(ROOT, "build", "pak"), pak)
        use = [os.path.join(dats, k + ".dat") for k in every if name == "now" or k in OLD or k in added]
        subprocess.run([build.MAKEOBJ, "pak256", os.path.join(pak, "city.town_buildings.pak").replace(os.sep, "/")]
                       + [d.replace(os.sep, "/") for d in use], check=True, capture_output=True)
        print(name, len(use))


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


def count(g, places):
    types = town_types()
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
    for (x, y), name in grid.items():
        for other in (grid.get((x + 1, y)), grid.get((x, y + 1))):
            if other:
                pairs += 1
                same += other == name
    pop = g.sq('local n = 0; foreach (c in city_list_x()) n += c.get_citizens()[0]; return n', timeout=60)
    by_level = lambda names: dict(collections.Counter(f"{types[n][0]}{types[n][1]}" for n in names))
    return {"pop": int(pop), "buildings": by_level(grid.values()), "centre": by_level(centre.values()),
            "names": dict(collections.Counter(grid.values())), "level_sum": sum(types[n][1] for n in grid.values()),
            "pairs": pairs, "same": same}


def run(out, name, timeline, index, env, port, shots):
    if timeline != "off":
        import balance_run
        balance_run.patch_prepare()
    tag = f"{name}_{timeline}_{index}"
    places = cities(index)
    pak = os.path.join(out, "pak_" + name)
    saved = None
    with Game(env, SAVE, port, pak_dir=pak, step_year=timeline in ("on1990", "shift")) as g:
        use = g.sq("return world.use_timeline()")
        if use != ("false" if timeline == "off" else "true"):
            raise RuntimeError(f"年代設定が {use}")
        if timeline == "on1990":
            g.step_years(1990 - int(g.sq("return world.get_time().year")))
        grow_roads(g, places)
        result = {}
        for stage, steps in STAGES:
            if timeline == "shift" and stage == "large":
                g.step_years(1990 - int(g.sq("return world.get_time().year")))
                result["stepped"] = count(g, places)
            for delta in steps:
                for n in range(len(places)):
                    g.sq(f"local l = []; foreach (c in city_list_x()) l.append(c); l[{n}].change_size({delta}); return 1",
                         timeout=900, player_nr=1)
                g.settle(3)
            g.settle(20)
            result[stage] = count(g, places)
            print(stage, result[stage]["pop"], flush=True)
        if timeline == "shift":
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
        reload(out, tag, env, port, pak, saved, places)


def reload(out, tag, env, port, pak, saved, places):
    original = game.prepare_workdir

    def prepare(env_, work, save, *args, **kwargs):
        placed = original(env_, work, save, *args, **kwargs)
        shutil.copyfile(saved, os.path.join(work, "save", save + ".sve"))
        return placed

    game.prepare_workdir = prepare
    with Game(env, SAVE, port, pak_dir=pak) as g:
        with open(os.path.join(out, tag + ".reload"), "w", encoding="utf-8") as f:
            json.dump(count(g, places), f)


if __name__ == "__main__":
    mode, out = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    if mode == "paks":
        make_paks(out)
    else:
        rest = sys.argv[8:]
        shots = [tuple(int(v) for v in s.split(",")) for s in rest if s != "--shots"]
        run(out, sys.argv[3], sys.argv[4], int(sys.argv[5]), sys.argv[6], int(sys.argv[7]), shots)
