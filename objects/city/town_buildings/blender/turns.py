"""街の建物の向き（番号 0〜7）の回し方。MIT License。#1051。

番号は Simutrans の配置の番号と同じで、道の向きに合わせて本体が選ぶ（対応は本体の simcity.cc の orient_city_building。tools/test_building_turns.py が守る）。
- 0〜3: 正面が 1 本の道を向く形。今の形（正面 +y）を、番号ごとに +90° ずつ回す（0 = +y、1 = +x、2 = -y、3 = -x が正面）。
- 4〜7: 2 本の道の角を向く形（角の形）。+y と +x の角を向く形を作り、番号ごとに +90° ずつ回す（4 = +y と +x、5 = +x と -y、6 = -y と -x、7 = -x と +y）。
座標は「ゲームの座標」（x = 東、y = 南）。建物は根（親）ごと回す。材質の模様は根の座標で取るので、一緒に回る。光とカメラは回さない。

画面に見えるのは +y（左）と +x（右）の面。回す前の形のどの面が見えるかは seen(n)。
"""
import math

LAYOUTS = 8
SIDES = ("+y", "+x", "-y", "-x")     # +90° 回すごとに、+y の面 → +x → -y → -x へ移る


def variants(names):
    """変種の名前: 今の名前（番号 0 と同じ）と、<名前>_<番号>"""
    return tuple(names) + tuple(f"{v}_{n}" for n in range(LAYOUTS) for v in names)


def split(variant):
    """'summer_3' → ('summer', 3)。番号の無い名前は番号 0"""
    head, _, tail = variant.rpartition("_")
    return (head, int(tail)) if head and tail.isdigit() else (variant, 0)


def is_corner(n):
    return n >= 4


def seen(n):
    """番号 n で画面に見える 2 つの面（左、右）の、回す前の名前"""
    k = n % 4
    return SIDES[(0 - k) % 4], SIDES[(1 - k) % 4]


def near_end(n, side):
    """番号 n で、面 side の両端のうちカメラに近い側（+1 = 面に沿った座標の大きい側、-1 = 小さい側、0 = 面が見えない）。
    壁から出る袖壁などを近い側に置くと、戸を隠す。"""
    if side not in seen(n):
        return 0
    other = next(s for s in seen(n) if s != side)
    return 1 if other[0] == "+" else -1


def turn(root, n):
    """原点に置いた根 root（建物か敷地の親）を、番号 n の向きへ回す。番号 0・4 は回さない。"""
    if n % 4:
        root.rotation_euler = (0.0, 0.0, math.radians(90 * (n % 4)))
    return root
