"""軌間の割り当て（#360）のゲームでの確かめ。MIT License。

v0.8.0 の配布の zip の中身（AMI の路面軌道・狭軌・リニア）と、make_trial.py の試しの物（trial.pak）を入れて起動し、
scenes.nut の重ねの場面と run_line.nut の走らせる線を作る。片方の道を消す・保存して読み直す、も行う。

使い方（リポジトリの直下から。<pak256> は配布の zip を展開した pak256/ のフォルダ）:
    python -X utf8 docs/records/2026-12-04_gauge-screens/make_trial.py
    python -X utf8 docs/records/2026-12-04_gauge-screens/check.py <検証環境> <pak256> work/360trial/trial.pak work/360 --port <ポート>

書き出す物（<出力>）: results.txt（場面の結果）、poll.tsv（2 編成の位置と速さ）、shot_*.png（画面）、gauge360.sve（保存）
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from game import Game  # noqa: E402

# 撮る所（名前, x, y, 拡大の番号。3 が等倍、0 が 2 倍）
VIEWS = [
    ("S01_ami_tram_narrow_2x", 66, 60, 0), ("S03_ami_tram_maglev_2x", 66, 66, 0),
    ("S01_S06_ami", 66, 68, 3), ("S10_S27_trial", 68, 86, 3), ("S11_S13", 75, 92, 3),
    ("S14_slope", 71, 108, 3), ("S15_tunnel", 102, 120, 3), ("S16_bridge", 103, 130, 3),
    ("S30_S35_narrow_tram", 66, 164, 3), ("S36_S38", 80, 160, 3), ("S39_slope", 71, 188, 3),
    ("S40_bridge", 103, 196, 3), ("S41_elevated", 66, 204, 3), ("S42_tunnel", 102, 212, 3),
]

REMOVE = r"""
local out = "";
function sw(x0, x1, y, name) { for (local x = x0; x < x1; x++) command_x(tool_build_way).work(player_x(0), coord3d(x,y,0), coord3d(x+1,y,0), name); }
function w(x, y) { local t = square_x(x, y).get_ground_tile(); return (t.has_way(wt_rail) ? "R" + t.get_way_dirs(wt_rail) : "") + (t.has_way(wt_narrowgauge) ? "N" + t.get_way_dirs(wt_narrowgauge) : ""); }
sw(60, 72, 250, "trial_dual_std"); sw(60, 72, 250, "ami_narrow_ballast");
local r1 = command_x(tool_remove_way).work(player_x(0), coord3d(64,250,0), coord3d(65,250,0), wt_narrowgauge.tostring());
local r2 = command_x(tool_remove_way).work(player_x(0), coord3d(68,250,0), coord3d(69,250,0), wt_rail.tostring());
out += "S50 消す 狭軌(64-65)=" + (r1 == null ? "ok" : r1) + " 線路(68-69)=" + (r2 == null ? "ok" : r2) + " =";
for (local x = 63; x <= 70; x++) out += x + ":" + w(x, 250) + " ";
return out;
"""

POLL = ('local s=""; foreach (id in [{a},{b}]) {{ local c=convoy_x(id); local p=c.get_pos(); '
        's+=id+","+p.x+","+p.y+","+c.get_speed()+","+c.get_state()+";"; }} return s')

RELOAD = r"""
function w(t) { if (!t.is_valid()) return "none"; local s = "";
  if (t.has_way(wt_rail)) s += "R" + t.get_way_dirs(wt_rail) + "(" + t.get_way(wt_rail).get_desc().get_name() + ")";
  if (t.has_way(wt_narrowgauge)) s += "N" + t.get_way_dirs(wt_narrowgauge) + "(" + t.get_way(wt_narrowgauge).get_desc().get_name() + ")";
  if (t.has_way(wt_maglev)) s += "M"; if (t.has_way(wt_road)) s += "D"; return s; }
local s = "";
foreach (q in [[66,60],[66,66],[68,84],[65,90],[71,108],[66,156],[66,162],[66,168],[66,176]]) s += q[0] + "," + q[1] + "=" + w(square_x(q[0], q[1]).get_ground_tile()) + " ";
s += "tun104,120=" + w(tile_x(104,120,0)) + " tun104,212=" + w(tile_x(104,212,0)) + " elev66,204=" + w(tile_x(66,204,1));
return s;
"""


def shoot(g, out, views):
    for name, x, y, zoom in views:
        g.sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},0)); return 1")
        time.sleep(1.5)
        g.capture(os.path.join(out, f"shot_{name}.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("pak")
    ap.add_argument("trial")
    ap.add_argument("out")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--samples", type=int, default=80)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    res = open(os.path.join(a.out, "results.txt"), "w", encoding="utf-8")

    def log(s):
        print(s)
        res.write(s + "\n")
        res.flush()

    with Game(a.env, "flat_512_left_v64", a.port, pak_dir=a.pak, extra_paks=[a.trial], drive="right",
              simuconf_extra=["show_names = 0"]) as g:
        log(g.sq_file(os.path.join(HERE, "scenes.nut"), timeout=280))
        log(g.sq(REMOVE, timeout=120))
        ids = g.sq_file(os.path.join(HERE, "run_line.nut"), timeout=120)
        log(ids)
        cid = ids.strip().split()[-2:]
        g.sq("debug.set_game_speed(4); return 1")
        with open(os.path.join(a.out, "poll.tsv"), "w", encoding="utf-8") as f:
            f.write("t\tid\tx\ty\tspeed\tstate\n")
            t0 = time.time()
            for _ in range(a.samples):
                r = g.sq(POLL.format(a=cid[0], b=cid[1]))
                t = time.time() - t0
                for part in r.strip(";").split(";"):
                    f.write(f"{t:.1f}\t" + part.replace(",", "\t") + "\n")
                time.sleep(0.7)
        g.sq("debug.set_game_speed(1); return 1")
        g.settle(10)
        shoot(g, a.out, VIEWS + [("run_line", 67, 240, 3)])
        g.sq('return world.save_game("gauge360.sve")')
        time.sleep(3)
        sve = os.path.join(g.work, "save", "gauge360.sve.sve")
        if not os.path.exists(sve):
            sve = os.path.join(g.work, "save", "gauge360.sve")
        shutil.copyfile(sve, os.path.join(a.out, "gauge360.sve"))

    # 保存データを読み直す（検証環境の写しを作って渡す。検証環境には書かない）
    env2 = os.path.join(ROOT, "work", "360env")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "docs", "records", "2026-11-26_v040-check-screens", "mkenv.py"),
                    a.env, os.path.join(a.out, "gauge360.sve"), env2], check=True)
    with Game(env2, "gauge360", a.port, pak_dir=a.pak, extra_paks=[a.trial], rewrite_roads=False,
              simuconf_extra=["show_names = 0"]) as g:
        log("読み直し " + g.sq(RELOAD))
    shutil.rmtree(env2, ignore_errors=True)
    res.close()


if __name__ == "__main__":
    main()
