"""#1120: 街のある地図を 4 回回して保存し、読み直して、建物が消えない・番号が戻る・警告が出ないことを見る。
python -X utf8 work/1120/rotate_check.py <env> <port>

記録に残した写し。流し直すときは work/ の下のフォルダに写し、同じフォルダに color/town.sve（街のある地図。git には無いので作る）を置く。回転のボタンの位置は画面の座標で押す。MIT License。"""
import collections
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "vehicle_check")]
import game
import town_mix

env, port = sys.argv[1], int(sys.argv[2])
out = os.path.join(HERE, "rotate")
os.makedirs(out, exist_ok=True)
NAMES = ("pak256_house_wide", "pak256_workshop", "pak256_row_house", "pak256_apartment_tile")
PAT = re.compile(rb"<gebaeude_t>.*?<!\[CDATA\[(.*?)\]\]>\s*<i16>(\d+)</i16>", re.S)


def buildings(path):
    with open(path, "rb") as f:
        parts = f.read().split(b"<planquadrat_t>")[1:]
    assert len(parts) == 1024 * 1024, len(parts)
    res = {}
    for i, part in enumerate(parts):
        if b"<gebaeude_t>" in part:
            m = PAT.search(part)
            res[(i % 1024, i // 1024)] = (m.group(1).decode(), int(m.group(2)))
    return res


def save(g, name):
    g.sq(f'world.save_game("{name}"); return 1', timeout=300)
    path = os.path.join(g.work, "save", name + ".sve")
    last = -1
    while not os.path.exists(path) or os.path.getsize(path) != last:
        last = os.path.getsize(path) if os.path.exists(path) else -1
        time.sleep(5)
    keep = os.path.join(out, name + ".sve")
    shutil.copyfile(path, keep)
    return keep


def log_lines(g):
    with open(os.path.join(g.work, "game.log"), "rb") as f:
        text = f.read().decode("utf-8", errors="replace")
    return [l for l in text.splitlines() if re.search("warn|error|not found|missing|gebaeude|house_wide|workshop|row_house|apartment_tile", l, re.I)]


original = game.prepare_workdir
source = os.path.join(HERE, "color", "town.sve")


def prepare(env_, work, save_, *args, **kwargs):
    placed = original(env_, work, save_, *args, **kwargs)
    shutil.copyfile(source, os.path.join(work, "save", save_ + ".sve"))
    return placed


game.prepare_workdir = prepare
pak = os.path.join(ROOT, "build", "pak")
extra = ["saveformat = xml"]
result = {}
with game.Game(env, town_mix.SAVE, port, pak_dir=pak, simuconf_extra=extra) as g:
    start = buildings(save(g, "start"))
    g.sq("debug.set_game_speed(1); return 1")
    g.capture_at(os.path.join(out, "rot0.png"), 300, 300, 5)
    for n in range(1, 5):
        g.sq("gui.click(1511, 24); return 1")
        g.settle(5, speed=1)
        g.capture_at(os.path.join(out, f"rot{n}.png"), 300, 300, 5)
        saved = buildings(save(g, f"rot{n}"))
        result[f"rot{n}"] = {nm: sorted(collections.Counter(i for name, i in saved.values() if name == nm).items()) for nm in NAMES}
        result[f"rot{n}_count"] = len(saved)
    result["rotate_log"] = log_lines(g)[-40:]
result["start_count"] = len(start)
result["start"] = {nm: sorted(collections.Counter(i for name, i in start.values() if name == nm).items()) for nm in NAMES}
result["roundtrip_same_names"] = sorted(n for n, _ in start.values()) == sorted(n for n, _ in buildings(os.path.join(out, "rot4.sve")).values())
result["roundtrip_identical"] = start == buildings(os.path.join(out, "rot4.sve"))

for tag in ("rot1", "rot4"):
    source = os.path.join(out, tag + ".sve")
    with game.Game(env, town_mix.SAVE, port, pak_dir=pak, simuconf_extra=extra) as g:
        again = buildings(save(g, tag + "_reload"))
        result[tag + "_reload_identical"] = again == buildings(source)
        result[tag + "_reload_log"] = log_lines(g)[-40:]
with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
for k, v in result.items():
    if k.endswith("log"):
        print(k, len(v))
    elif not k.startswith("rot") or k.endswith(("identical", "count")):
        print(k, v if not isinstance(v, dict) else {n: len(x) for n, x in v.items()})
