"""#1641 の試し: 街を置いて人口を足し、役場の位置・名前・脇の道を読む。
使い方: python -X utf8 run.py a|b|old-save|old-load-a|old-load-b <検証環境>
先に mk_pak.py を流す。old-save は検証環境の save/ に pak256_1641_old.sve を置くので、使い終えたら消す。MIT License。
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import game  # noqa: E402

ENV = sys.argv[-1]
SAVE = "flat_1024_left_3"
OLD = "pak256_1641_old"
PLACES = ((100, 100), (140, 100), (180, 100))

# 役場の名前・左上の位置・大きさ・脇の道の升を読む
READ = r"""
local s = "";
local ci = 0;
foreach (c in city_list_x()) {
  local p = c.get_pos();
  local found = "";
  for (local y = p.y - 6; y <= p.y + 6; y++) foreach (x, _ in array(13)) {
    local px = p.x - 6 + x;
    local t = square_x(px, y).get_ground_tile();
    if (t == null) continue;
    local b = t.find_object(mo_building);
    if (b != null && b.get_desc().get_type() == building_desc_x.townhall && found == "")
      found = b.get_desc().get_name() + "@" + px + "," + y;
  }
  local roads = 0;
  for (local y = p.y - 6; y <= p.y + 6; y++) for (local x = p.x - 6; x <= p.x + 6; x++) {
    local t = square_x(x, y).get_ground_tile();
    if (t != null && t.has_way(wt_road)) roads++;
  }
  s += "city" + (ci++) + " pos=" + p.x + "," + p.y + " hall=" + found + " citizens=" + c.get_citizens()[0] + " buildings=" + c.get_buildings()[0] + " roads=" + roads + " / ";
}
return s;
"""


def grow(g, delta):
    return g.sq('local r = ""; foreach (c in city_list_x()) { local e = command_x(tool_change_city_size).work('
                'player_x(1), square_x(c.get_pos().x, c.get_pos().y).get_ground_tile(), "%d"); r += e + " "; } return r' % delta,
                timeout=120, player_nr=1)


def add_cities(g):
    for x, y in PLACES:
        print("add", x, y, g.sq("return command_x(tool_add_city).work(player_x(1), square_x(%d,%d).get_ground_tile())"
                                 % (x, y), player_nr=1, timeout=120), flush=True)


def growth(g, label, steps=10, delta=250):
    print(f"[{label}] 0 {g.sq(READ)}", flush=True)
    total = 0
    for _ in range(steps):
        grow(g, delta)
        total += delta
        print(f"[{label}] +{total} {g.sq(READ)}", flush=True)


def shot(g, name, x, y):
    g.sq("gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d(%d,%d,0)); return 1" % (x, y))
    g.settle(20)
    g.capture(os.path.join(HERE, name))


def main():
    mode = sys.argv[1]
    test_a, test_b = os.path.join(HERE, "test_a.pak"), os.path.join(HERE, "test_b.pak")
    extra = {"a": (test_a,), "b": (test_b,), "old-save": (), "old-load-a": (test_a,), "old-load-b": (test_b,)}[mode]
    save = OLD if mode.startswith("old-load") else SAVE
    with game.Game(ENV, save, 47800, extra_paks=extra, keep=mode == "old-save") as g:
        g.sq("debug.set_game_speed(4); return 1")
        if not mode.startswith("old-load"):
            add_cities(g)
        if mode in ("a", "b"):
            shot(g, f"{mode}_start.png", *PLACES[0])
            growth(g, mode)
            for i, (x, y) in enumerate(PLACES):
                shot(g, f"{mode}_end{i}.png", x, y)
        elif mode == "old-save":
            growth(g, mode, steps=4, delta=500)  # 版の区切り（600・1500）を通り越した街を作る
            print(g.sq('return world.save_game("%s")' % OLD))
            g.settle(5)
        else:
            growth(g, mode, steps=4, delta=500)
            for i, (x, y) in enumerate(PLACES[:1]):
                shot(g, f"{mode}_end{i}.png", x, y)
        work = g.work
    if mode == "old-save":
        shutil.copyfile(os.path.join(work, "save", OLD + ".sve"), os.path.join(ENV, "save", OLD + ".sve"))
        shutil.rmtree(work)
        print("copied", OLD)


main()
