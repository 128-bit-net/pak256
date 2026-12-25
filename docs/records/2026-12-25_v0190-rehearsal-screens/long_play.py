"""長く遊んだときの確かめ（#1133 の 6）。産業の数と、産業どうしのつながりを数える。MIT License。

リポジトリの直下から流す。先に tools/build.py を流す（古い版と比べるときは --pak に版の pak のフォルダを渡す）。
  python -X utf8 docs/records/2026-12-25_v0190-rehearsal-screens/long_play.py newmap <年> --env <検証環境> --port <ポート> --out <出力.json>
  python -X utf8 docs/records/2026-12-25_v0190-rehearsal-screens/long_play.py run <年> [--timeline] --env <検証環境> --port <ポート> --out <出力.jsonl>
      [--load <保存データ>] [--save-to <保存データ>] [--seconds <実時間の上限>]

newmap は、平らな地図（flat_1024_left_3 の写し）に街を 8 個足し、地図を作るときと同じ「産業を増やす」操作
（karte_t::init が factory_count まで繰り返す物）を、12 軒と 64 軒になるまで（4 回続けて増えなければやめる）流して数える。
--save-to を付けると、12 軒の目安まで流した所で保存してやめる（run の --load で長く進める）。
run は、初期マップ demo.sve（--load があれば前の区切りの保存データ）を早送りし（--timeline で年代設定を有効にする。demo.sve は無効）、指定の年の 1 月まで、
5 年ごとと終わりに数えて 1 行ずつ足す。--seconds を超えたらそこで保存してやめる（次は --load で続ける）。
"""
import argparse
import collections
import glob
import gzip
import json
import os
import re
import shutil
import sys
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "vehicle_check"))
import balance_run  # noqa: E402
import game  # noqa: E402

BASE = "flat_1024_left_3"
PLACES = [(x, y, z) for x0, z in ((0, 0), (512, 8)) for x, y in ((120, 120), (300, 120), (120, 300), (300, 300))
          for x in (x + x0,)]
INDUSTRY_POS = (game.STEP_YEAR_POS[0] + 48, game.STEP_YEAR_POS[1])  # toolbar[0][2] のボタンの中心
CHECK_EVERY = 5  # run が数える間隔（年）
FLAGS = ["-log", "-debug", "2"]  # 作業フォルダの simu.log に本体の警告と誤りを残す


def chain(root):
    """{産業の名前: (入力の貨物の集合, 出力の貨物の集合)}。root は objects/ の親。"""
    out = {}
    for path in glob.glob(os.path.join(root, "objects", "industry", "*", "*.yaml")):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        for obj in data if isinstance(data, list) else [data]:
            if obj.get("obj") == "factory":
                out[obj["name"]] = (set(obj.get("inputgood") or []), set(obj.get("outputgood") or []))
    return out


FACTORIES = ('local s = ""; foreach (f in factory_list_x()) { local l = ""; foreach (c in f.get_suppliers()) l += c.x + ":" + c.y + "/"; '
             's += f.x + ":" + f.y + "," + f.get_raw_name() + "," + l + ";"; } return s')
CITIES = ('local n = 0; local p = 0; foreach (c in city_list_x()) { n++; p += c.get_citizens()[0]; } return n + "," + p')


def count(g, table):
    facs = {}
    for item in g.sq(FACTORIES, timeout=120).split(";"):
        if item:
            pos, name, sup = item.split(",")
            facs[pos] = (name, [s for s in sup.split("/") if s])
    names = collections.Counter(n for n, _ in facs.values())
    missing = collections.Counter()  # 「産業:貨物」= その貨物の供給元が 1 つもつながっていない産業の数
    used = set()
    unknown_link = 0
    for name, suppliers in facs.values():
        got = set()
        for s in suppliers:
            if s in facs:
                got |= table.get(facs[s][0], (set(), set()))[1]
                used.add(s)
            else:
                unknown_link += 1
        for good in table.get(name, (set(), set()))[0] - got:
            missing[f"{name}:{good}"] += 1
    orphan = collections.Counter(n for p, (n, _) in facs.items() if table.get(n, (set(), set()))[1] and p not in used)
    cities, pop = g.sq(CITIES, timeout=60).split(",")
    return {"total": len(facs), "names": dict(sorted(names.items())), "missing": dict(sorted(missing.items())),
            "no_consumer": dict(sorted(orphan.items())), "unknown_link": unknown_link,
            "cities": int(cities), "pop": int(pop)}


def log_lines(work):
    """本体のログ（simu.log）の Warning・ERROR の行を、数を伏せて数える（release_check.py の log_lines と同じ見方）。"""
    with open(os.path.join(work, "simu.log"), encoding="utf-8", errors="replace") as f:
        return dict(collections.Counter(re.sub(r"\d+", "N", line.strip())[:200]
                                        for line in f if re.search("warning|error", line, re.I)))


def year_of(g):
    return int(g.sq("return world.get_time().year"))


def add_industry_button(work):
    """作業フォルダの menuconf.tab の toolbar[0][2] を「産業を増やす」（simple_tool[3]）のボタンにする。

    この道具は init だけを持ち、スクリプトの command_x からは呼べないので、ボタンを押す。
    """
    path = os.path.join(work, game.PAK_DIR, "config", "menuconf.tab")
    with open(path, "rb") as f:
        data = f.read()
    data, n = re.subn(rb"(?m)^toolbar\[0\]\[2\][^\r\n]*", b"toolbar[0][2]=simple_tool[3]", data)
    data, m = re.subn(rb"(?m)^simple_tool\[3\][^\r\n]*", b"simple_tool[3] = 2,", data)
    if n != 1:
        raise RuntimeError(f"menuconf.tab の toolbar[0][2] の行が {n} 個")
    if not m:
        data += b"\nsimple_tool[3] = 2,\n"
    with open(path, "wb") as f:
        f.write(data)


def factories(g):
    return int(g.sq("local n = 0; foreach (f in factory_list_x()) n++; return n", timeout=300))


def enable_demo_timeline(sve):
    """保存データの use_timeline を 1 にする。balance_run.enable_timeline の形は地図の大きさ 512・1024 だけなので、demo.sve（256）の形を足す。"""
    with open(sve, "rb") as f:
        data = gzip.decompress(f.read())
    found = list(re.finditer(rb"\x00\x01\x00\x00[\x00\x01](.)\x8a\x07", data[:20000], re.S))
    if len(found) != 1:
        raise ValueError(f"use_timeline の場所が {len(found)} か所")
    at = found[0].start(1)
    with open(sve, "wb") as f:
        f.write(gzip.compress(data[:at] + b"\x01" + data[at + 1:]))


def save_to(g, work, dest):
    g.sq('world.save_game("long"); return 1', timeout=120)
    time.sleep(20)
    shutil.copyfile(os.path.join(work, "save", "long.sve"), dest)


def newmap(args, table):
    balance_run.patch_prepare()
    original = game.prepare_workdir

    def prepare(env, work_, save, *a, **kw):
        placed = original(env, work_, save, *a, **kw)
        add_industry_button(work_)
        return placed

    game.prepare_workdir = prepare
    rows = []
    options = {"extra_args": FLAGS, "keep": True, "step_year": True, **({"pak_dir": args.pak} if args.pak else {})}
    with game.Game(args.env, BASE, args.port, work=os.path.join(ROOT, "work", "long", str(args.port)), **options) as g:
        g.step_years(args.year - year_of(g))
        for x, y, z in PLACES:
            g.sq(f'return "" + command_x(tool_add_city).work(player_x(1), coord3d({x},{y},{z}))', player_nr=1)
        g.settle(5)
        for target in (12, 64):
            stuck = 0
            while stuck < 4:
                before = factories(g)
                if before >= target:
                    break
                g.sq(f"gui.click({INDUSTRY_POS[0]}, {INDUSTRY_POS[1]}); return 1", timeout=300)
                time.sleep(1)
                stuck = stuck + 1 if factories(g) == before else 0
            row = {"year": year_of(g), "target": target, **count(g, table)}
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
            if args.save_to and target == 12:
                save_to(g, os.path.join(ROOT, "work", "long", str(args.port)), args.save_to)
                break
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"rows": rows, "log": log_lines(os.path.join(ROOT, "work", "long", str(args.port)))}, f, ensure_ascii=False, indent=1)


def run(args, table):
    balance_run.patch_prepare()
    work = os.path.join(ROOT, "work", "long", str(args.port))
    source = args.load or os.path.join(ROOT, "demo", "demo.sve")
    original = game.prepare_workdir

    def prepare(env, work_, save, *a, **kw):
        placed = original(env, work_, save, *a, **kw)
        shutil.copyfile(source, os.path.join(work_, "save", save + ".sve"))
        if args.timeline and not args.load:
            enable_demo_timeline(os.path.join(work_, "save", save + ".sve"))
        return placed

    game.prepare_workdir = prepare
    options = {"extra_args": FLAGS, "keep": True, **({"pak_dir": args.pak} if args.pak else {})}
    start = time.monotonic()

    def emit(row):
        with open(args.out, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(json.dumps(row, ensure_ascii=False), flush=True)

    with game.Game(args.env, BASE, args.port, work=work, rewrite_roads=False, **options) as g:
        year = year_of(g)
        if not args.load:
            emit({"year": year, "seconds": 0, "timeline": g.sq("return world.use_timeline()"), **count(g, table)})
        next_check = (year // CHECK_EVERY + 1) * CHECK_EVERY
        g.sq(f"debug.set_game_speed({args.speed}); return 1")
        while year < args.year and time.monotonic() - start < args.seconds:
            time.sleep(10)
            g.check_fatal()
            year = year_of(g)
            if year >= next_check:
                emit({"year": year, "month": g.month(), "seconds": round(time.monotonic() - start), **count(g, table)})
                next_check += CHECK_EVERY
        g.sq("debug.set_game_speed(1); return 1")
        emit({"year": year, "month": g.month(), "seconds": round(time.monotonic() - start), "end": True,
              **count(g, table), "log": log_lines(work)})
        if args.save_to:
            save_to(g, work, args.save_to)
        if args.shot:
            g.capture_at(args.shot, 128, 128, 5)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("mode", choices=("newmap", "run"))
    p.add_argument("year", type=int)
    p.add_argument("--env", required=True)
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--pak", help="build/pak/ の代わりの pak のフォルダ")
    p.add_argument("--objects", default=ROOT, help="産業の表を読む objects/ の親（--pak が前の版のとき、その版の木）")
    p.add_argument("--load")
    p.add_argument("--timeline", action="store_true", help="run の最初の区切りで、demo.sve の年代設定を有効にする")
    p.add_argument("--save-to")
    p.add_argument("--shot")
    p.add_argument("--speed", type=int, default=64)
    p.add_argument("--seconds", type=int, default=780)
    args = p.parse_args()
    for name in ("out", "load", "save_to", "shot", "pak"):
        if getattr(args, name):
            setattr(args, name, os.path.abspath(getattr(args, name)))
    {"newmap": newmap, "run": run}[args.mode](args, chain(args.objects))


if __name__ == "__main__":
    main()
