"""新しい街を 3 つ作って育て、建物と道の升を数え、街の中の絵を撮る（#1432）。MIT License。

向きを足す前と後の pak で同じ操作をして比べる。前の pak は origin/main を別の場所に取り出して tools/build.py で組み、--pak で渡す。
    python -X utf8 docs/records/2026-12-28_town-directions-screens/city.py <検証環境> <ポート> <出力フォルダ> <名前> [pak のフォルダ]
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402

env, port, out, tag = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
pak = sys.argv[5] if len(sys.argv) > 5 else None
os.makedirs(out, exist_ok=True)
CITIES = ((200, 200), (500, 200), (200, 500))
R = 40     # 数える範囲（街の中心から）

COUNT = ('local b = 0, r = 0, hall = "";'
         ' for (local y = {y0}; y < {y1}; y++) for (local x = {x0}; x < {x1}; x++) {{'
         '  local t = square_x(x, y).get_ground_tile();'
         '  local o = t.find_object(mo_building);'
         '  if (o) {{ b++; local d = o.get_desc(); if (d.get_name() == "pak256_townhall") hall += x + "," + y + " "; }}'
         '  if (t.has_way(wt_road)) r++;'
         ' }} return b + " " + r + " / " + hall')

with game.Game(env, "flat_1024_left_3", port, pak_dir=pak, simuconf_extra=["show_names = 0"]) as g:
    for i, (x, y) in enumerate(CITIES):
        g.sq(f"return command_x(tool_add_city).work(player_x(1), coord3d({x},{y},0))", player_nr=1)
    for step in range(8):
        for x, y in CITIES:
            g.sq(f"return city_x({x},{y}).change_size(500)", player_nr=1, timeout=300)
    g.settle(5)
    for i, (x, y) in enumerate(CITIES):
        print(f"city{i}", g.sq(COUNT.format(x0=x - R, y0=y - R, x1=x + R, y1=y + R), timeout=120))
    full = os.path.join(out, f"full-{port}.png")
    for i, (x, y) in enumerate(CITIES):
        g.capture_at(full, x, y, 3)
        with Image.open(full) as img:
            img.convert("RGB").save(os.path.join(out, f"{tag}-city{i}.png"))
    os.remove(full)
