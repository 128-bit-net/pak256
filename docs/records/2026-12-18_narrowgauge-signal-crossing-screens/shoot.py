"""#648 狭軌の信号の灯り・踏切の開閉・標準軌の車両の拒否を、ゲームで撮る。MIT License。

使い方（リポジトリの直下から。build/pak は tools/build.py で組んでおく）:
    python -X utf8 docs/records/2026-12-18_narrowgauge-signal-crossing-screens/shoot.py \
        --env <検証環境> --port <ポート> --out <出力先> --phase signals [--snow]
    --phase crossings  踏切の開いた絵と閉じた絵（列車を、踏切の升に後ろの車体がかかる駅に止める）
    --phase reject     標準軌の車両を狭軌の車庫から出す見せ方（車庫の窓の一覧・動き）

信号の状態は tile.find_object(mo_signal).get_state()（0 赤・1 青・2 黄）で読み、狙いの状態になったら debug.pause() で止めて撮る
（docs/records/2026-12-12_signal-types-screens/shoot.py と同じ）。場面は signals_scene.nut・crossings_scene.nut。
右側通行（--drive right）。撮った時の値は state.txt に書く。
"""
import argparse
import hashlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
import game  # noqa: E402
import convoy_stats  # noqa: E402

LOCO, WAGON, CAR = "pak256_narrow_diesel_loco", "pak256_narrow_mixed_wagon", "pak256_narrow_railcar"
LOG = None


def say(text):
    print(text, flush=True)
    LOG.write(text + "\n")
    LOG.flush()


def make(g, dep, consist, entries, z):
    """車庫 dep=(x,y) に consist の車両を並べ、予定表 entries=[(x,y,積む割合)] を付けて出す。編成の名前を返す。"""
    code = ["local pl=player_x(0); local z=%d;" % z,
            "local pick=function(n){ foreach (v in vehicle_desc_x.get_available_vehicles(wt_narrowgauge)) if (v.get_name()==n) return v; return null; };",
            "local depot=depot_x(%d,%d,z);" % dep,
            'depot.append_vehicle(pl, convoy_x(0), pick("%s")); local list=depot.get_convoy_list(); local cnv=list[list.len()-1];' % consist[0]]
    code += ['depot.append_vehicle(pl, cnv, pick("%s"));' % n for n in consist[1:]]
    ents = ",".join("schedule_entry_x(coord3d(%d,%d,z),%d,0)" % e for e in entries)
    code.append("cnv.change_schedule(pl, schedule_x(wt_narrowgauge, [%s])); depot.start_convoy(pl, cnv); return cnv.get_name() + \"|len=\" + cnv.get_vehicles().len();" % ents)
    out = g.sq(" ".join(code), timeout=90)
    return out


def rows(g):
    return convoy_stats.convoys(g)


def sig_states(g, pts, z=0):
    code = 'local r=""; foreach (p in [%s]) r += square_x(p[0],p[1]).get_ground_tile().find_object(mo_signal).get_state() + ","; return r' % ",".join(
        "[%d,%d]" % p for p in pts)
    return [int(v) for v in g.sq(code).strip().rstrip(",").split(",")]


def shot(g, out, name, x, y, zooms=(0, 3)):
    for zm in zooms:
        g.capture_at(os.path.join(out, "%s_z%d.png" % (name, zm)), x, y, zm)


def wait_for(g, pts, targets, limit, pause=True, speed=2):
    """pts の信号のどれかが targets の状態になったら（pause なら一時停止して）インデックスを返す。"""
    cond = " || ".join("(i==%d && v==%d)" % (i, t) for i, t in enumerate(targets))
    code = ('local r=""; local hit=-1; local i=0; foreach (p in [%s]) { local v=square_x(p[0],p[1]).get_ground_tile().find_object(mo_signal).get_state(); '
            'r += v + ","; if (hit<0 && (%s)) hit=i; i++; } %s return hit + ":" + r') % (
        ",".join("[%d,%d]" % p for p in pts), cond, "if (hit>=0) debug.pause();" if pause else "")
    g.sq("debug.set_game_speed(%d); return 1" % speed)
    end = time.time() + limit
    while time.time() < end:
        got = g.sq(code).strip()
        hit = int(got.split(":")[0])
        if hit >= 0:
            return hit, got.split(":")[1]
        time.sleep(0.15)
    return -1, got


def resume(g, speed=1):
    g.sq("debug.set_game_speed(%d); return 1" % speed)


def phase_signals(g, args, ox, oy, z, out):
    say("scene: " + g.sq_file(os.path.join(HERE, "signals_scene.nut"), head="OX <- %d; OY <- %d; Z <- %d;\n" % (ox, oy, z), timeout=180))
    g.settle(10)
    g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")
    e1, e2, n1 = oy, oy + 5, ox + 38
    s_e1 = [(ox + 22, e1), (ox + 14, e1)]
    s_e2 = [(ox + 22, e2), (ox + 14, e2)]
    s_n1 = [(n1, oy + 16), (n1, oy + 8)]
    # 1) 列車のいない信号（出発前）
    say("idle E1 %s E2 %s N1 %s" % (sig_states(g, s_e1), sig_states(g, s_e2), sig_states(g, s_n1)))
    shot(g, out, "idle_ew", ox + 22, e1)
    shot(g, out, "idle_ns", n1, oy + 16)
    if args.part != "ns":
        # 2) E1: 空き線を走らせて、信号が青になる所
        say("E1 train: " + make(g, (ox + 32, e1), [LOCO, WAGON], [(ox + 5, e1, 100), (ox + 6, e1, 100)], z))
        for i, (sx, sy) in enumerate(s_e1):
            hit, st = wait_for(g, s_e1[i:i + 1], [1], 120)
            c = rows(g)[-1]
            say("E1 green wait signal#%d at %d,%d: hit=%d states=%s convoy pos=%d,%d speed=%d" % (i, sx, sy, hit, st, c.x, c.y, c.speed))
            if hit >= 0:
                shot(g, out, "ew_green_%d" % i, sx, sy)
            resume(g)
        # 3) E2: 先の列車を駅に止め、後の列車が赤の信号で止まるのを見る
        say("E2 A: " + make(g, (ox + 32, e2), [LOCO, WAGON], [(ox + 17, e2, 100), (ox + 18, e2, 100)], z))
        g.sq("debug.set_game_speed(4); return 1")
        end = time.time() + 150
        while time.time() < end:
            a = [c for c in rows(g) if abs(c.y - e2) <= 0 and c.x <= ox + 19]
            if a and a[0].speed == 0:
                break
            time.sleep(1)
        say("E2 A parked: %s" % [(c.name, c.x, c.y, c.speed) for c in rows(g)])
        say("E2 states with A parked: %s" % sig_states(g, s_e2))
        shot(g, out, "ew_red_idle_blocked", ox + 22, e2, zooms=(0, 3))
        say("E2 B: " + make(g, (ox + 32, e2), [LOCO, WAGON], [(ox + 17, e2, 100), (ox + 18, e2, 100)], z))
        end = time.time() + 150
        stopped = None
        while time.time() < end:
            for c in rows(g):
                if c.y == e2 and ox + 20 <= c.x <= ox + 26 and c.speed == 0:
                    stopped = c
            if stopped:
                break
            time.sleep(0.5)
        g.sq("debug.set_game_speed(1); return 1")
        say("E2 B stopped: %s states=%s" % (stopped, sig_states(g, s_e2)))
        if stopped:
            shot(g, out, "ew_red_wait", ox + 22, e2)
        # A を車庫のほうへは戻せないので、編成ごと消して区間を空ける → 青になって B が走り出す
        say("E2 destroy A: " + g.sq('foreach (c in world.get_convoy_list()) { local p=c.get_pos(); if (p.y==%d && p.x<=%d) { c.destroy(player_x(0)); return "destroyed " + c.get_name(); } } return "not found"' % (e2, ox + 19)))
        resume(g)  # 速さ 1
        t0 = time.time()
        seq = 0
        while time.time() - t0 < 60 and seq < 4:
            for c in rows(g):
                if c.y == e2 and ox + 17 <= c.x <= ox + 23 and c.speed > 0 and seq < 4:
                    g.sq("debug.pause(); return 1")
                    say("E2 moving frame %d: t=%.1f pos=%d,%d speed=%d states=%s" % (seq, time.time() - t0, c.x, c.y, c.speed, sig_states(g, s_e2)))
                    shot(g, out, "ew_go_%d" % seq, ox + 22, e2, zooms=(3,))
                    seq += 1
                    resume(g)
                    time.sleep(0.8)
            time.sleep(0.1)
    if args.part != "ew":
        # 4) N1: 南北の線（北へ走る）。信号は 3 回置いて北向き
        say("N1 train: " + make(g, (n1, oy + 29), [LOCO, WAGON], [(n1, oy + 2, 100), (n1, oy + 1, 100)], z))
        for i, (sx, sy) in enumerate(s_n1):
            hit, st = wait_for(g, s_n1[i:i + 1], [1], 120)
            c = rows(g)[-1]
            say("N1 green wait signal#%d at %d,%d: hit=%d states=%s convoy pos=%d,%d speed=%d" % (i, sx, sy, hit, st, c.x, c.y, c.speed))
            if hit >= 0:
                shot(g, out, "ns_green_%d" % i, sx, sy)
            resume(g)


def phase_crossings(g, args, ox, oy, z, out):
    say("scene: " + g.sq_file(os.path.join(HERE, "crossings_scene.nut"), head="OX <- %d; OY <- %d; Z <- %d;\n" % (ox, oy, z), timeout=240))
    g.settle(10)
    g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")
    # (名前, 踏切の升, 車庫, 駅の升)
    cs = [("city", (ox + 12, oy), (ox + 32, oy), (ox + 11, oy)),
          ("inter", (ox + 12, oy + 10), (ox + 32, oy + 10), (ox + 11, oy + 10)),
          ("rail", (ox + 12, oy + 20), (ox + 32, oy + 20), (ox + 11, oy + 20)),
          ("city_ns", (ox + 40, oy + 10), (ox + 40, oy - 1), (ox + 40, oy + 11))]
    for name, (cx, cy), _, _ in cs:
        say("crossing %s %d,%d: is_crossing narrow=%s" % (name, cx, cy, g.sq("return square_x(%d,%d).get_ground_tile().get_way(wt_narrowgauge).is_crossing()" % (cx, cy))))
        shot(g, out, "%s_open" % name, cx, cy)
    for name, _, dep, st in cs:
        say("%s train: %s" % (name, make(g, dep, [CAR] * 4, [(st[0], st[1], 100), (st[0], st[1], 100)], z)))
    g.sq("debug.set_game_speed(4); return 1")
    end = time.time() + 240
    while time.time() < end:
        got = rows(g)[-4:]
        # 番号順 = cs の順。駅の升（前後 1 升）で速さ 0 になったら止まった
        if len(got) == 4 and all(c.speed == 0 and abs(c.x - st[0]) <= 1 and abs(c.y - st[1]) <= 1 for c, (_, _, _, st) in zip(got, cs)):
            break
        time.sleep(1)
    g.sq("debug.set_game_speed(1); return 1")
    time.sleep(2)
    say("parked: " + convoy_stats.show(g))
    for name, (cx, cy), _, _ in cs:
        shot(g, out, "%s_closed" % name, cx, cy)
        shot(g, out, "%s_closed_wide" % name, cx, cy, zooms=(3,))


def click_tile(g, x, y):
    """(x, y) の升へ飛んで（拡大 3）、画面の中心の升を押す（車庫の窓が開く）。"""
    sx, sy = g.jump(x, y, 3)
    time.sleep(0.5)
    g.sq("gui.click(%d,%d); return 1" % (sx, sy))
    time.sleep(1.5)


def phase_reject(g, args, ox, oy, z, out):
    # 狭軌の線（車庫 OX+20・駅 OX+4〜6）と、標準軌の車庫を並べて置く
    code = ['local pl=player_x(0); local s="";',
            'local nd=null, sd=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) { if (d.get_name()=="pak256_narrow_rail_depot") nd=d; if (d.get_name()=="pak256_rail_depot") sd=d; }']
    for x in range(ox, ox + 20):
        code.append('s+=command_x(tool_build_way).work(pl, coord3d(%d,%d,%d), coord3d(%d,%d,%d), "pak256_narrow_rail")+" ";' % (x, oy, z, x + 1, oy, z))
    for x in range(ox + 4, ox + 7):
        code.append('s+=command_x(tool_build_station).work(pl, coord3d(%d,%d,%d), "pak256_narrow_train_station")+" ";' % (x, oy, z))
    code.append('s+=command_x.build_depot(pl, coord3d(%d,%d,%d), nd)+" ";' % (ox + 20, oy, z))
    for x in range(ox, ox + 6):
        code.append('s+=command_x(tool_build_way).work(pl, coord3d(%d,%d,%d), coord3d(%d,%d,%d), "pak256_rail")+" ";' % (x, oy + 6, z, x + 1, oy + 6, z))
    code.append('s+=command_x.build_depot(pl, coord3d(%d,%d,%d), sd)+" "; return s;' % (ox + 6, oy + 6, z))
    say("scene: " + g.sq(" ".join(code), timeout=120))
    g.settle(10)
    nd, sd = (ox + 20, oy), (ox + 6, oy + 6)
    say("narrow list: " + g.sq('local s=""; foreach (v in vehicle_desc_x.get_available_vehicles(wt_narrowgauge)) s+=v.get_name()+","; return s'))
    say("std list has narrow: " + g.sq('local n=0; foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name().find("narrow")!=null) n++; return n'))
    # 1) 狭軌の車庫の窓（一覧）。押した後の窓の位置を読んでから撮る
    click_tile(g, *nd)
    say("windows: " + g.sq("return gui.get_windows().len()"))
    g.capture(os.path.join(out, "depot_narrow_window.png"), keep_mark=True)
    g.sq("gui.click(68,430); return 1")  # 「機関車」のタブ
    time.sleep(1.0)
    g.capture(os.path.join(out, "depot_narrow_window_loco_tab.png"), keep_mark=True)
    g.sq("gui.click(45,430); return 1")  # 「旅客車」のタブへ戻す
    time.sleep(0.5)
    # 2) 標準軌の機関車を、スクリプトで狭軌の車庫に入れる（窓の一覧からは選べない）
    say("add std loco: " + g.sq('local pl=player_x(0); local depot=depot_x(%d,%d,%d); local std=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name()=="pak256_diesel_loco") std=v; '
                             'if (std==null) return "no std"; depot.append_vehicle(pl, convoy_x(0), std); return depot.get_convoy_list().len()' % (nd[0], nd[1], z)))
    time.sleep(1.0)
    g.capture(os.path.join(out, "depot_narrow_with_std.png"), keep_mark=True)
    g.sq("gui.click(921,124); return 1")  # 編成の選択の ▸ で、車庫の中の標準軌の機関車の編成を選ぶ
    time.sleep(1.0)
    g.capture(os.path.join(out, "depot_narrow_std_selected.png"), keep_mark=True)
    # 窓の「スタート」ボタンを押す（実際の画面の操作）。押す前後の編成の状態を読む
    say("before click start: " + g.sq('local s=""; foreach (c in world.get_convoy_list()) s+=c.get_name()+":"+c.get_state()+" "; return s'))
    g.sq("debug.set_game_speed(4); gui.click(122,407); return 1")
    time.sleep(6)
    say("after click start (6s): " + g.sq('local s=""; foreach (c in world.get_convoy_list()) s+=c.get_name()+":"+c.get_state()+"@"+c.get_pos().x+","+c.get_pos().y+" "; return s'))
    g.sq("debug.set_game_speed(1); return 1")
    g.capture(os.path.join(out, "depot_click_start.png"), keep_mark=True)
    # 3) 狭軌の機関車を同じ車庫から出す（動く）
    say("narrow convoy: " + make(g, nd, [LOCO, WAGON], [(ox + 5, oy, 100), (ox + 6, oy, 100)], z))
    g.sq("debug.set_game_speed(4); return 1")
    time.sleep(12)
    g.sq("debug.set_game_speed(1); return 1")
    say("after narrow start: " + convoy_stats.show(g))
    # 4) 標準軌の機関車に予定表を付けて出す
    res = g.sq('local pl=player_x(0); local depot=depot_x(%d,%d,%d); local list=depot.get_convoy_list(); local cnv=null; foreach (c in list) if (c.get_vehicles().len()==1) cnv=c; '
               'if (cnv==null) return "no std convoy in depot"; '
               'cnv.change_schedule(pl, schedule_x(wt_narrowgauge, [schedule_entry_x(coord3d(%d,%d,%d),0,0), schedule_entry_x(coord3d(%d,%d,%d),0,0)])); '
               'local r=depot.start_convoy(pl, cnv); return "start=" + r + " state=" + cnv.get_state() + " name=" + cnv.get_name()' % (nd[0], nd[1], z, ox + 5, oy, z, ox + 6, oy, z))
    say("start std loco: " + res)
    g.sq("debug.set_game_speed(4); return 1")
    for i in range(4):
        time.sleep(8)
        say("t+%ds: %s" % ((i + 1) * 8, [(c.name, c.x, c.y, c.speed) for c in rows(g)]) + " states=" + g.sq('local s=""; foreach (c in world.get_convoy_list()) s+=c.get_name()+":"+c.get_state()+" "; return s'))
    g.sq("debug.set_game_speed(1); return 1")
    g.jump(nd[0], nd[1], 3)
    time.sleep(1.5)
    g.capture(os.path.join(out, "after_start.png"))
    g.dialog("list_convoi")
    time.sleep(1.5)
    g.capture(os.path.join(out, "convoy_list.png"), keep_mark=True)
    g.sq("gui.close_all_windows(); return 1")
    g.dialog("messages")
    time.sleep(1.5)
    g.capture(os.path.join(out, "messages.png"), keep_mark=True)
    g.sq("gui.close_all_windows(); return 1")
    # 5) 標準軌の車庫の窓（一覧に狭軌の車両が出ない）
    click_tile(g, *sd)
    g.capture(os.path.join(out, "depot_std_window.png"), keep_mark=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"))
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--phase", required=True, choices=["signals", "crossings", "reject"])
    ap.add_argument("--part", default="all", choices=["all", "ew", "ns"], help="signals で撮る線（東西か南北だけ）")
    ap.add_argument("--snow", action="store_true", help="雪の台地（x=612〜・高さ 8）")
    ap.add_argument("--save", default="flat_1024_left_3")
    ap.add_argument("--port-range", default=None)
    args = ap.parse_args()
    global LOG
    os.makedirs(args.out, exist_ok=True)
    tag = ("snow_" if args.snow else "plain_") + args.phase + ("" if args.part == "all" else "_" + args.part)
    LOG = open(os.path.join(args.out, tag + "_state.txt"), "w", encoding="utf-8", newline="\n")
    ox, oy, z = (612, 100, 8) if args.snow else (100, 100, 0)
    with game.Game(args.env, args.save, args.port, drive="right", simuconf_extra=["show_names = 0"], port_range=args.port_range) as g:
        exe = game.EXE if os.path.isabs(game.EXE) else os.path.join(args.env, game.EXE)
        with open(exe, "rb") as f:
            say("exe: %s sha256=%s" % (game.EXE, hashlib.sha256(f.read()).hexdigest()))
        say("drive_left=" + g.sq("return settings.get_drive_on_left()"))
        out = os.path.join(args.out, tag)
        os.makedirs(out, exist_ok=True)
        {"signals": phase_signals, "crossings": phase_crossings, "reject": phase_reject}[args.phase](g, args, ox, oy, z, out)
        g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")
    if g.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
