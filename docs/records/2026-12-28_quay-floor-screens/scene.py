"""#1471 の本番の確かめ: 四方を岸で囲んだ入り江（突き出し 1 本）に岸壁を並べ、後ろに道・停留所・線路を置き、船を 3 隻着ける。

worktree の直下で流す: python -X utf8 <これ> <検証環境> <ポート> <出力の接頭> day|snow|night|probe
"""
import importlib.util
import os
import shutil
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

spec = importlib.util.spec_from_file_location("survey", os.path.join("docs", "records", "2026-12-27_port-survey-screens", "scene.py"))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

W, H = 10, 7                                  # 掘る点の幅と奥行き
PEN = lambda x, y: x in (5, 6) and y <= 3  # 突き出し
TYPES = ("pak256_quay", "pak256_quay_busy", "pak256_quay_plain", "pak256_quay_moor", "pak256_quay_crane")


COUNT = ('local r = {{}}; for (local y = -12; y < 18; y++) for (local x = -10; x < 20; x++) {{ '
         'local b = square_x({x} + x, {y} + y).get_ground_tile().find_object(mo_building); if (b != null) {{ local n = b.get_desc().get_name(); '
         'r[n] <- (n in r ? r[n] + 1 : 1) }} }} local o = ""; foreach (k, v in r) o += k + "=" + v + " "; return o')


def scene(g, c, z, mode):
    ox, oy = c.ox, c.oy
    pts = [(x, y) for y in range(1, H) for x in range(1, W) if not PEN(x, y)]
    body = "; ".join(f"command_x.grid_lower(pl, coord3d({ox + x},{oy + y},{z}))" for x, y in pts)
    c.log.append("water: " + g.sq(f'local pl = player_x(1); {body}; return "" + command_x(tool_change_water_height)'
                                  f'.work(pl, coord3d({ox + 2},{oy + 2},{z - 1}), "1")', player_nr=1, timeout=300))
    land = (f'local pl = player_x(1); for (local y = -12; y <= {H + 10}; y++) for (local x = -10; x <= {W + 10}; x++) '
            f'{{ local s = square_x({ox} + x, {oy} + y); if (!s.get_ground_tile().is_water()) command_x.grid_lower(pl, coord3d({ox} + x, {oy} + y, {z})); }} return "ok"')
    c.log.append("land: " + g.sq(land, player_nr=1, timeout=300))
    dump = (f'local r = ""; for (local y = -3; y <= {H + 2}; y++) {{ for (local x = -3; x <= {W + 2}; x++) {{ '
            f'local t = square_x({ox} + x, {oy} + y).get_ground_tile(); r += t.is_water() ? "~" : (t.z == {z - 1} && t.get_slope() == 0 ? "." : "#") }} r += "/" }} return r')
    rows = g.sq(dump).split("/")
    c.log.append("\n".join(rows))
    return {(x - 3, y - 3) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "~"}


def build(c, water):
    near = lambda p, d: any((p[0] + dx, p[1] + dy) in water for dx, dy in d)
    coast = sorted(p for p in ((x, y) for x in range(-2, W + 2) for y in range(-2, H + 2))
                   if p not in water and near(p, ((1, 0), (-1, 0), (0, 1), (0, -1))))
    for i, (x, y) in enumerate(coast):
        c.stop(x, y, TYPES[i % len(TYPES)] + ((",1" if y % 2 else ",3") if x == 5 and y < 3 else ""))  # 突き出しは水の側が向かい合うので向きを指定
    xs, ys = [p[0] for p in water], [p[1] for p in water]
    top, bottom = min(ys), max(ys)
    for x in range(min(xs), max(xs) + 1):
        if x != 5:
            c.stop(x, top - 2, "pak256_cargo_yard")
    front = ("pak256_cargo_yard", "pak256_station_plaza", "pak256_seawall_fence,0", "pak256_seawall_curb,0")
    for i, x in enumerate(range(min(xs), max(xs) + 1)):   # 南の岸の手前側
        c.stop(x, bottom + 2, front[i // 2 % 4])
    for i, y in enumerate(range(top, bottom + 1)):        # 東の岸の手前側
        c.stop(max(xs) + 2, y, front[i // 2 % 4])
    for x, y in ((min(xs) - 1, top - 1), (max(xs) + 1, top - 1), (min(xs) - 1, bottom + 1), (max(xs) + 1, bottom + 1), (4, top - 1), (6, top - 1)):
        if (x, y) not in coast:                           # 入り江の角の升（水が角だけに触れる）
            c.stop(x, y, "pak256_cargo_yard")
    c.street(-6, top - 3, W + 4, top - 3)
    c.stop(1, top - 3, "pak256_bus_stop")
    c.stop(3, top - 3, "pak256_truck_stop")
    c.way(-6, bottom + 4, W + 4, bottom + 4, "pak256_rail")
    for x in (2, 3, 4):
        c.stop(x, bottom + 4, "pak256_freight_station")
    return top, bottom, min(xs), max(xs)


def main():
    env, port, out, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    snow = mode == "snow"
    dx, z = (S.SNOW_X, S.SNOW_Z) if snow else (0, 0)
    ox, oy = 250, 130
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with Game(env, "flat_1024_left_3", port, night=mode == "night", drive="right", screensize="2560x1440", lang="ja",
              pak_dir=sys.argv[5] if len(sys.argv) > 5 else None, simuconf_extra=["show_names = 0"]) as g:
        c = S.Ctx(g, ox + dx, oy, z, 999)
        water = scene(g, c, z, mode)
        if mode == "probe":
            print("\n".join(c.log))
            return
        if snow:  # 水の升に気候を塗ると水が消えるので、水の外だけを塗る
            xs, ys = [p[0] for p in water], [p[1] for p in water]
            for x0, y0, x1, y1 in ((-10, -12, W + 10, min(ys) - 1), (-10, max(ys) + 1, W + 10, H + 10),
                                   (-10, min(ys), min(xs) - 1, max(ys)), (max(xs) + 1, min(ys), W + 10, max(ys))):
                g.climate(c.ox + x0, c.oy + y0, c.ox + x1, c.oy + y1, "arctic", z=z)
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({c.ox + 150},{oy + 150},{z}))', player_nr=1)
        top, bottom, left, right = build(c, water)
        c.water_depot(left, bottom)
        d = (left, bottom)
        c.convoy("渡船", d, "wt_water", ["pak256_ferry"], [(1, top, 100), (left, bottom - 1, 0)])
        c.convoy("貨物船", d, "wt_water", ["pak256_cargo_ship"], [(right, 2, 100), (left, bottom - 1, 0)])
        c.convoy("客船", d, "wt_water", ["pak256_liner"], [(6, bottom, 100), (left, bottom - 1, 0)])
        g.settle(30)
        g.settle(30)
        g.wait_month(0 if snow else 6)
        time.sleep(8)
        print("\n".join(c.log))
        cx, cy = c.ox + (left + right) // 2, c.oy + (top + bottom) // 2
        if mode == "night":
            g.pause_at_night(cx, cy)
        g.capture_at(out + ".png", cx, cy, 3)
        print("建物:", g.sq(COUNT.format(x=c.ox, y=oy)))
        if len(sys.argv) > 5:  # 前の版の定義の pak: 保存して、読み込みの確かめに使う
            g.sq('world.save_game("harbor1471"); return 1', timeout=90)
            time.sleep(5)
            shutil.copyfile(os.path.join(g.work, "save", "harbor1471.sve"), os.path.join(env, "save", "harbor1471.sve"))
            print("中心:", cx, cy)


if __name__ == "__main__":
    main()
