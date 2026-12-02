"""編成の位置と運んだ数・収入を読む（ゲームの Squirrel を流して読む）。MIT License。

tools/vehicle_check/freight_run.py（貨物の線路）と wood_run.py（木材の連鎖）が使う。ゲームの用意・起動は tools/game.py。
運んだ数・収入は、今月 [0] と先月 [1] の両方を出す（今月だけを見ると、月の初めに 0 に見える。docs/game-check.md）。
"""
import re
from collections import namedtuple

# 1 つの編成の 1 行: 名前|x,y|速さ|積載率|運んだ数 今月,先月|収入 今月,先月（取れない項目は ERR）
QUERY = ('local s=""; foreach (c in world.get_convoy_list()) { local p = c.get_pos(); '
         's += c.get_name() + "|" + p.x + "," + p.y + "|" + c.get_speed() + "|" + c.get_loading_level() + "|"; '
         'try { local a = c.get_transported_goods(); s += a[0] + "," + a[1]; } catch (e) { s += "ERR"; } s += "|"; '
         'try { local a = c.get_revenue(); s += a[0] + "," + a[1]; } catch (e) { s += "ERR"; } s += ";"; } return s')

Convoy = namedtuple("Convoy", "number name x y speed load goods revenue")


def pair(text):
    """'今月,先月' を (今月, 先月) にする。ERR は None。"""
    if text == "ERR":
        return None
    a, b = text.split(",")
    return int(a), int(b)


def parse(text):
    """QUERY の答えを Convoy の並び（番号順）にする。名前が '(番号) …' で始まらない編成の番号は 0。"""
    rows = []
    for item in filter(None, text.split(";")):
        name, pos, speed, load, goods, revenue = item.rsplit("|", 5)
        x, y = (int(v) for v in pos.split(","))
        m = re.match(r"\((\d+)\)", name)
        rows.append(Convoy(int(m.group(1)) if m else 0, name, x, y, int(speed), int(load), pair(goods), pair(revenue)))
    return sorted(rows, key=lambda c: c.number)


def convoys(g):
    return parse(g.sq(QUERY))


def describe(c):
    """1 行の文。運んだ数・収入は 今月/先月。"""
    def show(p):
        return "ERR" if p is None else f"{p[0]}/{p[1]}"
    return f"{c.name} pos={c.x},{c.y} speed={c.speed} load={c.load} goods={show(c.goods)} revenue={show(c.revenue)}"


def show(g):
    return "; ".join(describe(c) for c in convoys(g))
