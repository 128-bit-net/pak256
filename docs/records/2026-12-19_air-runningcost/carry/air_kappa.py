"""飛行機の κ（走った升 ÷ 片道の数 × 停留所の間の升）を測る、balance_run.py の air の場面の包み（#723）。
リポジトリの物は変えない（関数を差し替えて呼ぶだけ）。

    python -X utf8 work/b731/air_kappa.py --dist 55 --env F:/Simutrans/addon_check --port 47840 \
        --pak work/b731/build/pak --scene air --plane pak256_airliner --year 1930 --out work/b731/out/x.json

--dist は空港 B の滑走路の西の端を A（x=60）から何升東に置くか（停留所の間の升の目安。停留所は 3 升並びなので 実際は ±2）。
片道の数は、2 つの停留所の「着いた編成の数」（halt_x.get_convoys()。本体 simconvoi.cc の ziel_erreicht で、停留所に着くたび +1）
の月ごとの値の和。走った升は編成の get_traveled_distance()（先頭が 1 升進むたび +1。走る費用と同じ所で数える）。
"""
import os
import re
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "vehicle_check"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import balance_run as br  # noqa: E402
import air_run  # noqa: E402
import launch  # noqa: E402

DIST = int(sys.argv[sys.argv.index("--dist") + 1])
i = sys.argv.index("--dist")
del sys.argv[i:i + 2]
STEP = None
if "--min-months" in sys.argv:  # 試しの短い流し: 数える月を 1〜N にする
    j = sys.argv.index("--min-months")
    br.FIRST, br.LAST = 1, int(sys.argv[j + 1])
    del sys.argv[j:j + 2]

EXTRA = {"dist_arg": DIST, "bx": air_run.AX + DIST, "halt_months": {}, "checks": {}}

# ---- 場面: 空港 B を AX + DIST に置き、置けたかを確かめる ----
HALTS = ('local s = ""; foreach (h in halt_list_x()) { s += h.get_name() + ":"; '
         'foreach (t in h.get_tile_list()) s += t.x + "," + t.y + "," + t.z + ";"; s += "|"; } return s')


def air(g, prod):
    air_run.BX = air_run.AX + DIST
    with open(os.path.join(air_run.HERE, "air.nut"), encoding="utf-8") as f:
        res = g.sq(air_run.head() + f.read(), timeout=90)
    print("[air]", res, flush=True)
    cities = g.sq(air_run.head() + air_run.HOUSES, player_nr=1, timeout=90)
    print("[cities]", cities, flush=True)
    halts = g.sq(HALTS, timeout=60)
    print("[halts]", halts, flush=True)
    problems = []
    if re.search(r"\[pak256_[a-z_]+: ", res):
        problems.append("道の誤り")
    if res.count("junction=pak256_runway") != 2:
        problems.append("junction が滑走路でない")
    if not res.rstrip().endswith("ok"):
        problems.append("air.nut が ok で終わらない")
    if not re.fullmatch(r"\d+", cities.strip()):
        problems.append("街の誤り: " + cities)
    hs = [h for h in halts.split("|") if h]
    if len(hs) != 2 or any(h.count(";") != 3 for h in hs):
        problems.append("停留所が 2 つ・3 升ずつでない")
    EXTRA["checks"] = {"air": res, "cities": cities, "halts": halts, "problems": problems}
    if problems:
        sys.exit("場面を置けなかった: " + " / ".join(problems))


br.air = air

# ---- 測る: HISTORY に停留所の着いた数などを足す ----
HALT_PART = (' s += "$"; foreach (h in halt_list_x()) { local t0 = h.get_tile_list()[0]; '
             's += "~" + t0.x + "|" + j(h.get_convoys()) + "|" + j(h.get_arrived()) + "|" + j(h.get_departed()); } '
             'foreach (c in world.get_convoy_list()) s += "%" + c.get_distance_traveled_total(); return s')
assert br.HISTORY.endswith(" return s")
HISTORY2 = br.HISTORY[:-len(" return s")] + HALT_PART


def parse2(text):
    main, rest = text.split("$", 1)
    halt_text, *tot = rest.split("%")
    halts = {}
    for item in filter(None, halt_text.split("~")):
        x, conv, arr, dep = item.split("|")
        halts[int(x)] = {"convoys": br.numbers(conv), "arrived": br.numbers(arr), "departed": br.numbers(dep)}
    return br.parse_history(main), halts, [int(v) for v in tot if v]


def measure(g, speed):
    (start, _, _), _, tot0 = parse2(g.sq(HISTORY2))
    EXTRA["start_ym"] = start
    months, player, loads, hm = {}, {}, {}, EXTRA["halt_months"]
    g.sq(f"debug.set_game_speed({speed}); return 1")
    last_change, seen = time.time(), start
    t0 = time.time()
    while True:
        time.sleep(1.5)
        g.check_fatal()
        (now, convoys, money), halts, tot = parse2(g.sq(HISTORY2, timeout=60))
        if now != seen:
            seen, last_change = now, time.time()
            print(f"[month] {now - start} {time.time() - t0:.0f}s tot={tot}", flush=True)
        elif time.time() - last_change > 180:
            sys.exit("180 秒たっても月が進まない")
        for name, (load, series) in convoys.items():
            if br.FIRST <= now - start <= br.LAST:
                loads.setdefault(name, []).append(load)
            for k in range(1, len(series["revenue"])):
                n = now - k - start
                if br.FIRST <= n <= br.LAST:
                    months.setdefault(name, {})[n] = {key: series[key][k] for key in br.KEYS}
        for k in range(1, len(money["income"])):
            n = now - k - start
            if br.FIRST <= n <= br.LAST:
                player[n] = {key: money[key][k] for key in br.PLAYER_KEYS}
        for x, h in halts.items():
            for k in range(1, len(h["convoys"])):
                n = now - k - start
                if br.FIRST <= n <= br.LAST:
                    hm.setdefault(str(x), {})[n] = {key: h[key][k] for key in h}
        EXTRA["distance_total_end"] = tot
        if now - start > br.LAST:
            break
    g.sq("debug.set_game_speed(1); return 1")
    EXTRA["distance_total_start"] = tot0
    return months, player, loads


br.measure = measure

# ---- 書く: 足した値も JSON に入れる ----
orig_write = br.write_result


def write_result(path, result):
    result.update(EXTRA)
    orig_write(path, result)


br.write_result = write_result

# ---- 作業フォルダを work/b731/game/<ポート> に ----
orig_open = launch.open_game


def open_game(args, save=None, **kwargs):
    kwargs.setdefault("work", os.path.join(ROOT, "work", "b731", "game", str(args.port)))
    return orig_open(args, save, **kwargs)


launch.open_game = open_game
br.launch.open_game = open_game

# ---- 年の早送り: 目標の前の年からは速さを落とす（速さ 1000 のまま、答えが遅れて行き過ぎたため）----
orig_sq = None


def patch_game_class():
    import game as gm
    orig = gm.Game.sq

    def sq(self, code, *a, **kw):
        if code == "debug.set_game_speed(1000); return 1" and not getattr(self, "_ff", False):
            self._ff = True
            target = TARGET["year"]
            out = orig(self, code, *a, **kw)
            while True:
                time.sleep(2)
                self.check_fatal()
                t = orig(self, "local t = world.get_time(); return t.year * 12 + t.month", timeout=120)
                ym = int(t)
                if ym >= target * 12 - 2:
                    orig(self, "debug.set_game_speed(16); return 1", timeout=120)
                if ym >= target * 12:
                    orig(self, "debug.set_game_speed(1); return 1", timeout=120)
                    print(f"[ff] 着いた {ym // 12}-{ym % 12 + 1}", flush=True)
                    return out
        return orig(self, code, *a, **kw)

    gm.Game.sq = sq


TARGET = {}

if __name__ == "__main__":
    argv = sys.argv[1:]
    TARGET["year"] = int(argv[argv.index("--year") + 1]) if "--year" in argv else 1930
    patch_game_class()
    br.main(argv)
