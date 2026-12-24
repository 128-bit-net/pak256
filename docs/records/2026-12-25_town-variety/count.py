"""#1120: 街の建物の向きごとの棟数と、同じ絵の隣り合いを数える（コミット前の作業用）。

育て方は tools/town_mix.py の on1990（8 都市、大きな街）。開始の年だけ 1955・1990・2010 に替える。
向きは script に無いので、大きな街を xml で保存して tile の番号から読む（#1051 の savexml.py の読み方）。

  python -X utf8 work/1120/count.py paks
  python -X utf8 work/1120/count.py run <検証環境> <ポート-ポート> 1955:1 1955:2 ...
  python -X utf8 work/1120/count.py one <検証環境> <ポート> <年> <回>   （run が使う）
 MIT License。"""
import collections
import concurrent.futures
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOOLS = os.path.join(ROOT, "tools")
sys.path[:0] = [TOOLS, os.path.join(TOOLS, "vehicle_check")]
import town_mix  # noqa: E402
town_mix.CITY_DIRS = ("town_buildings", "large_buildings", "town_blocks")  # #1092 の版の値

OUT = os.path.join(HERE, "mix")
SIZE = 1024
PAT = re.compile(rb"<gebaeude_t>.*?<!\[CDATA\[(.*?)\]\]>\s*<i16>(\d+)</i16>", re.S)


def saved_buildings(path):
    with open(path, "rb") as f:
        parts = f.read().split(b"<planquadrat_t>")[1:]
    if len(parts) != SIZE * SIZE:
        raise RuntimeError(f"planquadrat の数が {len(parts)}")
    out = []
    for i, part in enumerate(parts):
        if b"<gebaeude_t>" in part:
            m = PAT.search(part)
            out.append((i % SIZE, i // SIZE, m.group(1).decode(), int(m.group(2))))
    return out


def run_one(env, port, year, run, name="now"):
    import game
    tag = f"y{year}__{run}"
    pak = os.path.join(OUT, name, "pak")
    texts = town_mix.read_dats(os.path.join(OUT, name, "dat")).values()
    types, sizes = town_mix.types_of(texts), town_mix.sizes_of(texts)
    original_game, original_count = game.Game, town_mix.count
    calls = []

    def make_game(*args, **kwargs):
        kwargs["simuconf_extra"] = ["saveformat = xml"]
        return original_game(*args, **kwargs)

    def count(g, places, types_, sizes_):
        result = original_count(g, places, types_, sizes_)
        calls.append(result)
        if len(calls) == len(town_mix.STAGES):
            g.sq('world.save_game("mix"); return 1', timeout=300)
            path = os.path.join(g.work, "save", "mix.sve")
            last = -1
            while not os.path.exists(path) or os.path.getsize(path) != last:
                last = os.path.getsize(path) if os.path.exists(path) else -1
                time.sleep(5)
            tiles = [t for t in saved_buildings(path) if t[2] in types_]
            with open(os.path.join(OUT, tag + ".tiles"), "w", encoding="utf-8") as f:
                json.dump({"places": places, "tiles": tiles}, f)
        return result

    def step_to_year(g):
        g.step_years(year - int(g.sq("return world.get_time().year")))

    original_grow = town_mix.grow_roads

    def grow(g, places):
        step_to_year(g)
        now = int(g.sq("return world.get_time().year"))
        if now != year:
            raise RuntimeError(f"年が {now}")
        original_grow(g, places)

    game.Game, town_mix.count, town_mix.grow_roads = make_game, count, grow
    # mode "on" は年を進めないので、道を敷く前にここで進める（年代設定は入）
    original_run = town_mix.run_one
    def make_game_stepping(*args, **kwargs):
        kwargs["step_year"] = True
        return make_game(*args, **kwargs)

    game.Game = make_game_stepping
    original_run(OUT, name, "on", run, env, port, [])


def run_all(env, ports, jobs):
    free = queue.Queue()
    for p in range(int(ports.split("-")[0]), int(ports.split("-")[1]) + 1):
        free.put(p)

    def job(spec):
        year, run, *name = spec.split(":")
        name = name[0] if name else "now"
        port = free.get()
        try:
            with open(os.path.join(OUT, f"{name}_y{year}__{run}.log"), "wb") as log:
                cmd = [sys.executable, "-X", "utf8", os.path.abspath(__file__), "one", env, str(port), year, run, name]
                # run_one の結果（now__on__<回>.json）は年で分かれないので、年ごとの出力先に写す
                code = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=2400).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
        finally:
            free.put(port)
        print(spec, code, flush=True)
        return code

    with concurrent.futures.ThreadPoolExecutor(free.qsize()) as ex:
        codes = list(ex.map(job, jobs))
    return 1 if any(codes) else 0


def main():
    command = sys.argv[1]
    if command == "paks":
        os.makedirs(OUT, exist_ok=True)
        sets = os.path.join(HERE, "sets.yaml")
        with open(sets, "w", encoding="utf-8") as f:
            f.write("at:\n  copies: {apartment_tile_b: apartment_tile}\n"
                    "rh:\n  copies: {row_house_b: row_house}\n"
                    "both:\n  copies: {apartment_tile_b: apartment_tile, row_house_b: row_house}\n")
        original_apply = town_mix.apply_set

        def apply(dats, spec):
            # 写しを足した建物は、chance を元と半分ずつにする
            out = original_apply(dats, spec)
            for new, base in (spec.get("copies") or {}).items():
                for key in (new, base):
                    out[key], n = re.subn(r"(?m)^chance=100$", "chance=50", out[key])
                    if n != 1:
                        raise RuntimeError(f"{key} の chance が 100 でない")
            return out

        town_mix.apply_set = apply
        town_mix.make_paks(OUT, town_mix.load_sets(sets))
    elif command == "one":
        env, port, year, run = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        # town_mix の結果のファイル名が年で重ならないように、書き先を年ごとに分ける
        name = sys.argv[6]
        sub = os.path.join(HERE, f"run_{year}_{run}" if name == "now" else f"trial_{name}_{year}_{run}")
        os.makedirs(sub, exist_ok=True)
        shutil.copytree(os.path.join(OUT, name), os.path.join(sub, name), dirs_exist_ok=True)
        globals()["OUT"] = sub
        run_one(env, port, year, run, name)
        shutil.rmtree(os.path.join(sub, name, "pak"))
    elif command == "run":
        return run_all(os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
