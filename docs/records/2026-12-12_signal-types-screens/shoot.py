"""#500 信号の表示の切り替わりをゲームで撮る（右側通行）。MIT License。

使い方（リポジトリの直下から。build/pak は tools/build.py で組んでおく）:
    python -X utf8 docs/records/2026-12-12_signal-types-screens/shoot.py <検証環境> <ポート> <出力先>

scene.nut の場面を作り、信号の状態（tile.find_object(mo_signal).get_state()。0 赤・1 青・2 黄）を読んで、
狙いの状態になった瞬間に一時停止して撮る。状態は state.txt に書く。
"""
import hashlib
import os
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools"))
import game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
log = open(os.path.join(out, "state.txt"), "w", encoding="utf-8", newline="\n")


def say(t):
    print(t, flush=True)
    log.write(t + "\n")
    log.flush()


def states(g, y, xs):
    code = "local r=\"\"; foreach (x in [%s]) r += square_x(x,%d).get_ground_tile().find_object(mo_signal).get_state() + \",\"; return r" % (
        ",".join(map(str, xs)), y)
    return [int(v) for v in g.sq(code).strip().rstrip(",").split(",")]


def wait_and_shoot(g, y, xs, targets, names, center, limit=90):
    """xs の信号のどれかが targets の状態になったら一時停止して、center を撮る。撮れた名前を返す。"""
    cond = " || ".join("(x==%d && v==%d)" % (x, t) for x, t in zip(xs, targets))
    code = ("local r=\"\"; local hit=false; foreach (x in [%s]) { local v=square_x(x,%d).get_ground_tile().find_object(mo_signal).get_state(); "
            "r += v + \",\"; if (%s) hit=true; } if (hit) debug.pause(); return r") % (",".join(map(str, xs)), y, cond)
    end = time.time() + limit
    while time.time() < end:
        got = [int(v) for v in g.sq(code).strip().rstrip(",").split(",")]
        hits = [i for i, v in enumerate(got) if v == targets[i]]
        if hits:
            g.capture_at(os.path.join(out, names + ".png"), center[0], center[1], 3)
            after = states(g, y, xs)
            say(f"{names}: y={y} x={xs} 状態={got} 撮った後={after}")
            g.sq("debug.set_game_speed(1); return 1")
            return hits
        time.sleep(0.2)
    say(f"{names}: {limit} 秒で状態にならなかった y={y} x={xs} 状態={got}")
    return []


def start(g, y, index=0):
    g.sq("depot_x(90,%d,0).start_convoy(player_x(0), depot_x(90,%d,0).get_convoy_list()[%d]); return 1" % (y, y, index))


with game.Game(env, "flat_512_left_v64", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    with open(game.EXE if os.path.isabs(game.EXE) else os.path.join(env, game.EXE), "rb") as f:
        say("exe: %s sha256=%s" % (game.EXE, hashlib.sha256(f.read()).hexdigest()))
    say("drive_left=" + g.sq("return settings.get_drive_on_left()"))
    say("scene: " + g.sq_file(os.path.join(HERE, "scene.nut")))
    g.sq("debug.set_game_speed(8); return 1")
    time.sleep(25)
    g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")

    # 黄: 後続の編成（lead がいなくなった車庫の 1 本目）を出して、手前の信号が黄になったら撮る
    for name, y in (("light_pre", 200), ("light_priority", 208), ("arm_pre", 216), ("arm_priority", 224)):
        say(f"{name}: 出発前 {states(g, y, [70, 62])}")
        g.capture_at(os.path.join(out, name + "_red.png"), 66, y, 3)
        start(g, y)
        wait_and_shoot(g, y, [70], [2], name + "_yellow", (66, y))

    # 青: 編成を 1 本ずつ出して、信号が青になった所で撮る
    for name, y, xs in (("light_types", 232, [70, 66, 62]), ("arm_types", 240, [70, 66, 62]),
                        ("light_3", 248, [70, 66, 62]), ("arm_3", 256, [70, 66, 62]),
                        ("tram", 264, [70, 62]), ("monorail", 272, [70, 62])):
        center = (66, y)
        say(f"{name}: 出発前 {states(g, y, xs)}")
        g.capture_at(os.path.join(out, name + "_red.png"), center[0], center[1], 3)
        start(g, y)
        left = list(xs)
        while left:
            hits = wait_and_shoot(g, y, left, [1] * len(left), "%s_green_%d" % (name, left[0]), center, limit=60)
            if not hits:
                break
            left = [x for i, x in enumerate(left) if i not in hits]

    # 選択の終わりの標識（x = 50）
    g.capture_at(os.path.join(out, "light_end_of_choose.png"), 52, 232, 3)
    g.capture_at(os.path.join(out, "arm_end_of_choose.png"), 52, 240, 3)

    # ツールバー: 線路の道具の並び
    g.sq("gui.close_all_windows(); gui.click(216, 24); return 1")
    time.sleep(1.5)
    g.capture(os.path.join(out, "toolbar_rail.png"), keep_mark=True)
log.close()
