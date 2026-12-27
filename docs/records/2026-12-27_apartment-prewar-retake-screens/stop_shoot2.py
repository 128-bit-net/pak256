"""road-vehicles 用。../2026-12-26_1270-screens/stop_shoot.py と同じ場面で、郵便のトラックを除き、バスを西のバス停（60,60 の近く。升は予定表から読む）で満載待ちにして止めて撮る。MIT License。

リポジトリの直下で: python -X utf8 docs/records/2026-12-27_apartment-prewar-retake-screens/stop_shoot2.py <検証環境> <ポート> <出力フォルダ>
"""
import sys
import time

sys.argv = sys.argv[:4] + ["stop"]
src = open("docs/records/2026-12-22_spec-screens/shoot.py", encoding="utf-8").read()
head, tail = src.split("with Game(")
ns = {"__name__": "shoot"}
exec(head, ns)
text = src[src.index("def stop_scene"):src.index("# ---- scaleroad")]
exec(text[:text.index("    # バスと郵便のトラックが")].replace("def stop_scene(g):", "def stop_setup(g):"), ns)

BUS = 'foreach (c in world.get_convoy_list()) if (c.get_vehicles()[0].get_name() == "pak256_bus") { local p = c.get_pos(); '


def scene(g):
    ns["stop_setup"](g)
    print("truck", g.sq('foreach (c in world.get_convoy_list()) if (c.get_vehicles()[0].get_name() == "pak256_mail_truck") return c.destroy(player_x(0)); return "none"'))
    # 西向き（上屋のある北側の車線）で停留所に近づいている間に切り替える。折り返した後だと反対の車線で止まる
    prev, lim = None, time.monotonic() + 400
    while time.monotonic() < lim:
        x = int(g.sq(BUS + 'return p.x } return -1'))
        if prev is not None and 64 <= x < prev <= 95:
            break
        prev = x
        time.sleep(0.2)
    else:
        raise RuntimeError("西向きのバスが来なかった")
    print("westbound", x, flush=True)
    print("sched", g.sq(BUS + 'local s = c.get_schedule(); local n = []; local r = ""; foreach (e in s.entries) { local l = e.x < 80 ? 100 : 0;'
                       ' n.append(schedule_entry_x(coord3d(e.x, e.y, e.z), l, 0)); r += e.x + "," + e.y + ":" + l + " "; }'
                       ' c.change_schedule(player_x(0), schedule_x(wt_road, n)); return r } return "no bus"'), flush=True)
    sx = int(g.sq(BUS + 'foreach (e in c.get_schedule().entries) if (e.x < 80) return e.x } return -1'))
    print('stop x', sx, flush=True)
    state = BUS + 'return p.x + "," + p.y + "," + c.get_speed() } return "no bus"'
    got, still, last, end = 0, 0, "", time.monotonic() + 600
    while got < 16 and time.monotonic() < end:
        r = g.sq(state).strip()
        if r != last:
            print(r, flush=True)
            last = r
        still = still + 1 if r == f"{sx},60,0" else 0
        if still >= 3:  # 停まってから間を空け、金額の表示が消えた所を撮る
            time.sleep(3)
            ns["shot"](g, f"bus_{got:02d}", sx, 60)
            print(f"bus_{got:02d}", r, "->", g.sq(state), flush=True)
            got += 1
        time.sleep(0.3)
    print("got", got, flush=True)


ns["SCENE"] = scene
assert "GROUPS[group](g)" in tail
exec("with Game(" + tail.replace("GROUPS[group](g)", "SCENE(g)"), ns)
