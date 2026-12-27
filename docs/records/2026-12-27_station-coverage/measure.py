"""#1399: station_coverage を変えた地図の写しで、場面を敷いて 13 か月測る。

python -X utf8 docs/records/2026-12-27_station-coverage/measure.py --env <検証環境> --port 47840 --coverage 3 --out <json>

リポジトリの直下から流す。pak は build/pak/（先に tools/build.py）。保存データの写しの station_coverage（共通・
道の種類ごと・水）だけを書き換えるので、検証環境の元のファイルは変わらない。MIT License。
"""
import argparse
import bz2
import gzip
import json
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import game  # noqa: E402

SAVE = "flat_1024_left_3"
MAP_COVERAGE = 2  # 検証の地図に入っている値
WT_VALUES = 18    # 道の種類ごと 17 個と水 1 個（settings_t::rdwr、OTRP v63 から）


def with_coverage(data, value):
    """保存データ（展開した中身）の範囲の値を value にする。場所が 1 つに決まらなければ ValueError。"""
    old_wt = struct.pack("<h", MAP_COVERAGE) * WT_VALUES
    head = data[:20000]
    at = head.find(old_wt)
    if at < 0 or head.find(old_wt, at + 1) >= 0:
        raise ValueError("道の種類ごとの値の場所が 1 つに決まらない")
    # 共通の値は、map_roughness（0.55 の double）の直後の 32bit
    mark = struct.pack("<d", 0.55) + struct.pack("<i", MAP_COVERAGE)
    at32 = head.find(mark)
    if at32 < 0 or head.find(mark, at32 + 1) >= 0:
        raise ValueError("共通の値の場所が 1 つに決まらない")
    out = bytearray(data)
    out[at:at + len(old_wt)] = struct.pack("<h", value) * WT_VALUES
    out[at32 + 8:at32 + 12] = struct.pack("<i", value)
    return bytes(out)


def patch_prepare(value):
    original = game.prepare_workdir

    def prepare(env, work, save, *args, **kwargs):
        result = original(env, work, save, *args, **kwargs)
        path = os.path.join(work, "save", save + ".sve")
        with open(path, "rb") as f:
            raw = f.read()
        codec = gzip if raw.startswith(b"\x1f\x8b") else bz2 if raw.startswith(b"BZh") else None
        data = with_coverage(codec.decompress(raw) if codec else raw, value)
        with open(path, "wb") as f:
            f.write(codec.compress(data) if codec else data)
        return result

    game.prepare_workdir = prepare


# 駅が N 升先まで拾い、1 升先は拾わないことを、駅の一覧（square_x.get_halt_list）で確かめる
STOPS = r'''function S(x0) { foreach (dx in [0,1,-1,2,-2,3,-3]) if (square_x(x0+dx,596).get_ground_tile().get_halt()) return x0+dx; throw "no bus stop near " + x0 }
'''

PROBE = r'''local out = ""
foreach (p in [[118,600,"rail"],[123,600,"rail_e"],[S(120),596,"bus"]]) {
  local name = square_x(p[0],p[1]).get_ground_tile().get_halt().get_name()
  local dx = p[2]=="rail_e" ? 1 : -1
  foreach (d in [[dx,0],[0,-1],[0,1]]) {
    local far = 0
    for (local n=1;n<=COV+1;n++) {
      local has = false
      foreach (h in square_x(p[0]+d[0]*n, p[1]+d[1]*n).get_halt_list()) if (h.get_name()==name) has = true
      if (has) far = n
    }
    out += p[2] + d[0] + d[1] + "=" + far + " "
  }
}
return out'''

# 駅の範囲の建物の数（駅ごと。鉄道は 6 升のホーム）
BUILDINGS = r'''local s = ""
foreach (p in [[118,123,600],[188,193,600],[258,263,600],[S(120),S(120),596],[S(190),S(190),596],[S(261),S(261),596]]) {
  local n = 0
  for (local x=p[0]-COV;x<=p[1]+COV;x++) for (local y=p[2]-COV;y<=p[2]+COV;y++) if (square_x(x,y).get_ground_tile().find_object(mo_building)) n++
  s += p[0] + "/" + p[2] + "=" + n + " "
}
return s'''

# 今の時点の、駅ごとの待ちと定員（客・郵便・石炭）
SAMPLE = r'''local halts = halt_list_x()
local s = world.get_time().month + "|"
foreach (h in halts) {
  local w = [0,0,0]
  local g = [good_desc_x.passenger, good_desc_x.mail, good_desc_x("Kohle")]
  foreach (to in halts) for (local i=0;i<3;i++) w[i] += h.get_freight_to_halt(g[i], to)
  s += h.get_name() + ":" + w[0] + "," + w[1] + "," + w[2] + ":" + h.get_capacity(g[0]) + "," + h.get_capacity(g[1]) + "," + h.get_capacity(g[2]) + "#"
}
s += "|"
foreach (c in world.get_convoy_list()) s += c.get_waytype() + "," + c.get_loading_level() + ";"
return s'''

# 前の月の結果
MONTH = r'''local pl = player_x(0)
local s = "P;" + pl.get_transported_pax()[1] + ";" + pl.get_transported_mail()[1] + ";" + pl.get_transported_goods()[1] + ";" + pl.get_maintenance()[1] + "#"
foreach (l in pl.get_line_list()) {
  local e = l.get_schedule().entries
  s += "L;" + l.get_waytype() + ";" + e[0].x + "," + e[0].y + ";" + e.len() + ";" + l.get_transported_goods()[1] + ";" + l.get_revenue()[1] + ";" + l.get_cost()[1] + ";" + l.get_convoy_count()[1] + "#"
}
foreach (h in halt_list_x()) s += "H;" + h.get_name() + ";" + h.get_happy()[1] + ";" + h.get_unhappy()[1] + ";" + h.get_noroute()[1] + ";" + h.get_departed()[1] + "#"
return s'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--coverage", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--months", type=int, default=13)
    ap.add_argument("--trains", type=int, default=1)
    ap.add_argument("--cars", type=int, default=1, help="客車 3 両と郵便車 1 両の組の数")
    ap.add_argument("--buses", type=int, default=4)
    ap.add_argument("--mail-trucks", type=int, default=1)
    ap.add_argument("--bus-stop", default="pak256_bus_stop", help="バス停の名前（定員を変えて比べる）")
    ap.add_argument("--keep", action="store_true", help="作業フォルダ（game.log）を残す")
    ap.add_argument("--probe-only", action="store_true", help="範囲の確かめと台数だけで終える")
    a = ap.parse_args()

    started = time.time()
    patch_prepare(a.coverage)
    with game.Game(a.env, SAVE, a.port, drive="right", step_year=True, keep=a.keep) as g:
        now = int(g.sq("return world.get_time().year"))
        if now < 1930:
            g.step_years(1930 - now)
        with open(os.path.join(HERE, "scene.nut"), encoding="utf-8") as f:
            scene = f.read()
        head = (f"local TRAINS = {a.trains}; local CARS = {a.cars}; "
                f"local BUSES = {a.buses}; local MAIL_TRUCKS = {a.mail_trucks}; local BUS_STOP = \"{a.bus_stop}\"\n")
        common_head, *parts = scene.split("//===\n")
        built = ""
        for i, part in enumerate(parts):
            built = g.sq(head + common_head + part, timeout=120)
            print("part", i, built, flush=True)
        print("scene", built, flush=True)
        probe = g.sq(f"local COV = {a.coverage}\n" + STOPS + PROBE)
        print("probe", probe, flush=True)
        common = int(g.sq("return settings.get_station_coverage()"))
        buildings = g.sq(f"local COV = {a.coverage}\n" + STOPS + BUILDINGS)
        factories = g.sq('local s="" \nforeach (h in halt_list_x()) { s += h.get_name() + "=["; foreach (f in h.get_factory_list()) s += f.get_name() + ","; s += "] " } return s')
        print("common", common, "buildings", buildings, "factories", factories, flush=True)
        if common != a.coverage or any(int(t.split("=")[1]) != a.coverage for t in probe.split()):
            raise SystemExit(f"範囲が {a.coverage} になっていない")
        months, samples = [], []
        if not a.probe_only:
            g.sq("debug.set_game_speed(64); return 1")
            last = None
            while len(months) < a.months:
                body = g.sq(SAMPLE, timeout=60)
                month = int(body.split("|")[0])
                if last is None:
                    last = month
                if month != last:
                    months.append(g.sq(MONTH, timeout=60))
                    print("month", len(months), round(time.time() - started), flush=True)
                    last = month
                samples.append([len(months)] + body.split("|")[1:])
                time.sleep(0.5)
    result = {"args": vars(a), "scene": built, "probe": probe, "buildings": buildings, "factories": factories,
              "months": months, "samples": samples, "seconds": round(time.time() - started)}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
    print("done", result["seconds"], "s", flush=True)


if __name__ == "__main__":
    main()
