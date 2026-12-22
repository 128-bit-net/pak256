"""ツールバーのアイコンの絵（128px）。MIT License。draw_gui.py から使う。

道具ごとに、見て何をする道具か分かる整えた図形の絵を描く（#921。ほかの pak やアイコン集の絵は使わない）。
番号 → 絵の対応は ICONS（種類, 番号）。番号の意味は本体の simmenu.h の列挙（docs/gui.md の「アイコンの絵」）。
座標は画面の 48px で、部品と決まりは icon_parts.py。768px の下地に描いて 128px に縮め、縁の半透明を切る
（makeobj の特別な色は、書き出す draw_gui.tool_icon が draw_ground.rgba で避ける）。
"""
import icon_parts as ip
from icon_parts import (ASP, BLU, BLU2, BRN, BRN2, GRN, GRN2, GRN3, GRY, GRY2, INK, INK2, ORG, ORG2, RED, RED2, STN, STN2, TXT, W, W2, YEL,
                        YEL2, arrow, badge, block, mix, rot)

ICON = 128

KIND_BG = {      # 種類ごとの地の色（左上, 右下）。絵の色が足りないときの手がかり。絵ごとに変えてもよい（BG）
    "general": ((46, 140, 118), (26, 94, 80)),
    "simple": ((208, 124, 36), (150, 82, 18)),
    "dialog": ((66, 118, 196), (38, 76, 146)),
    "bar": ((140, 88, 176), (92, 52, 124)),
}
REMOVE_BG = ((196, 68, 58), (136, 38, 34))
WATER_BG = ((48, 112, 196), (22, 66, 138))


# ---------------------------------------------------------------- 一般の道具

def g_query(c):
    ip.magnifier(c, lambda k, x, y: ip.question(k, x, y, W))


def cross(c, lit=W, shade=W2):
    for col, o in ((shade, 0.8), (lit, 0)):
        c.line([(12 + o, 12 + o), (36 + o, 36 + o)], 8, col)
        c.line([(36 + o, 12 + o), (12 + o, 36 + o)], 8, col)


def g_remove(c):
    cross(c)


def g_raise(c):
    ip.hill(c, 7.5)
    arrow(c, 24, 13.5, 0, 22, under=(40, 92, 62))


def g_lower(c):
    ip.hill(c, -6)
    arrow(c, 24, 18, 180, 30, under=(40, 92, 62))


def g_restore(c):
    """自然な坂に戻す: 坂と、元へ戻る矢印。"""
    slope_block(c, 36, {0: 0, 1: 11}, cy=32, face=GRN)
    ip.turn_arrow(c, 16, 15.5, 8.5, 20, -200, 4.4, 6.4, YEL, YEL2)


def g_marker(c):
    c.ell(14, 41.5, 8, (22, 78, 66), ry=3)
    ip.flag(c)


def g_add_city(c):
    ip.house(c, 20, 3, 0.52)
    ip.house(c, 2, 13, 0.62)
    badge(c, "plus")


def g_plant(c):
    ip.tree(c)
    badge(c, "plus")


def g_lock(c):
    ip.padlock(c)


def g_car(c):
    """街の車を足す。"""
    ip.car(c, 0, -3, 0.98)
    badge(c, "plus")


def g_forest(c):
    ip.tree(c, 14, -1, 0.62)
    ip.tree(c, -1.5, 9, 0.74)
    ip.tree(c, 19.5, 11, 0.74)


def g_wayobj_remove(c):
    ip.mast(c)
    badge(c, "x")


def g_buy_house(c):
    """街の建物（家）を買う道具（TOOL_BUY_HOUSE）。"""
    ip.house(c, 1, 1, 0.8)
    ip.coin(c, 34.6, 34.6, 0.62)


# ---------------------------------------------------------------- 1 回押す道具

def g_pause(c):
    for x in (12.5, 27):
        c.rect(x, 9.5, x + 8.5, 38.5, W2, 1.5)
        c.rect(x, 9.5, x + 7.3, 37.3, W, 1.5)


def g_ff(c):
    for x in (6.5, 23.5):
        c.spoly([(x, 9), (x + 18.5, 24), (x, 39)], W, W2, 1.2, 1.2)


def g_camera(c):
    c.srect(14, 8, 28, 18, STN, STN2, 1.4, 2)
    c.srect(4, 13, 44, 40, W, W2, 1.8, 4)
    c.rect(4, 19, 44, 23, STN)
    c.ell(24, 27.5, 11, STN2)
    c.ell(24, 27.5, 9.6, INK)
    c.ell(24, 27.5, 6.4, BLU2)
    c.ell(22.2, 25.4, 2.4, (220, 240, 255))
    c.rect(35.5, 15, 40.5, 18, YEL, 1)


def g_undo(c):
    ip.turn_arrow(c, 25, 27.5, 13, 65, -165, 6.4, 10, W, W2)


def g_player(c):
    """操作する会社を替える: 人と、入れ替えの矢印。"""
    ip.person(c, 24, 31, 0.78)
    for y, s in ((36, 1), (42.2, -1)):
        c.line([(24 - 16 * s, y), (24 + 10 * s, y)], 2.6, YEL)
        c.poly([(24 + 19 * s, y), (24 + 10.5 * s, y - 4), (24 + 10.5 * s, y + 4)], YEL)


def zoom(plus):
    def f(c):
        ip.magnifier(c)
        c.rect(13, 18, 27, 22, W, 0.8)
        if plus:
            c.rect(18, 13, 22, 27, W, 0.8)
    return f


def g_coverage(c):
    """停留所の範囲: 斜めの升目の、停留所のまわりだけを塗る。"""
    block(c, 30, 21, 3.5)
    inner = [(24 - 16, 30), (24, 22), (24 + 16, 30), (24, 38)]
    c.poly(inner, YEL)
    c.line(inner + inner[:2], 1.8, W)
    c.poly([(15, 31), (33, 31), (33, 33.4), (15, 33.4)], STN2)
    c.srect(15, 28, 33, 32, W, W2, 1.2)
    for x in (17.5, 28):
        c.rect(x, 16, x + 2.6, 28, W)
    c.spoly([(16.5, 8.5), (31.5, 8.5), (36, 16), (12, 16)], RED, RED2, 1.6)


def g_names(c):
    """地名の表示: 名札。"""
    def plate(k, col):
        k.rect(3.5, 9, 44.5, 34, col, 4)
        k.poly([(18, 33), (30, 33), (24, 42)], col)
    c.solid(plate, W, W2, 1.5)
    # Ab
    c.line([(9.5, 28), (15.5, 14.8), (21.5, 28)], 3.2, INK)
    c.line([(12.4, 23.6), (18.6, 23.6)], 2.6, INK)
    c.line([(27.5, 14.8), (27.5, 28)], 3.2, INK)
    c.ell(32.6, 23.4, 6.2, INK, 3.0)


def g_grid(c):
    q = block(c, 23, 21, 5)
    c.line([q[0], q[1], q[2], q[3], q[0], q[1]], 2, W)
    for t in (1 / 3, 2 / 3):
        c.line([mix(q[0], q[1], t), mix(q[3], q[2], t)], 2, W)
        c.line([mix(q[0], q[3], t), mix(q[1], q[2], t)], 2, W)


def g_trees(c):
    ip.tree(c, 1, -1, 1.08)


def g_houses(c):
    ip.house(c, 1.5, 0.5, 0.94)


def g_section_view(c):
    ip.cut_ground(c)


def g_rotate(c):
    block(c, 25, 9.5, 3)
    ip.turn_arrow(c, 24, 25, 16.5, 25, 300, 5.6, 8.6, W, W2)


def g_quit(c):
    c.solid(lambda k, col: k.line(ip.arc_points(24, 26, 15, -52, 232), 6, col), W, W2, 1.1)
    c.sline([(24, 7), (24, 24)], 6, W, W2, 1.1)


def g_tooltips(c):
    ip.bubble(c)
    ip.bus(c, 8, 3.5, 0.68, ORG, ORG2)


def g_reservation(c):
    """線路の予約（予約の表示の切り替え）: 線路のうち、予約された区間を赤く塗る。"""
    ip.rail(c)

    def zone(k, col):
        k.poly([(11 - 14, 30.5 - 7), (37 - 14, 17.5 - 7), (37 + 14, 17.5 + 7), (11 + 14, 30.5 + 7)], col)

    def red(k):
        ip.band(k, 13.5, RED)
        for i in range(-9, 13):
            ip.along(k, i * 6 - 1.5, 3, 9.5, 0, RED2)
        for s in (-5.2, 5.2):
            ip.band(k, 1.5, (255, 226, 160), s)
    c.clip(zone, red)


def g_owner(c):
    """持ち主の表示: 人と虫めがね。"""
    ip.person(c, 18, 40, 0.92)
    ip.magnifier(c.at(20, 19, 0.62))


# ---------------------------------------------------------------- 窓を開く道具

def g_help(c):
    def mark(k, col):
        k.line(ip.arc_points(24, 16.4, 8.7, 180, 395) + [(26.2, 25.4), (24, 30)], 6.8, col)
        k.ell(24, 39.8, 4.1, col)
    c.solid(mark, W, W2, 1.2)


def g_options(c):
    for y, x in ((12, 15), (24, 32), (36, 20)):
        c.line([(6, y), (42, y)], 3, STN)
        c.sell(x, y, 5.6, W, W2, 1.3)


def g_minimap(c):
    """折り目のある地図（3 つ折り）。黄色い枠は、今見ている所。"""
    xs, dy = [5, 17.7, 30.3, 43], [0, 4, 0, 4]
    land = [[(5, 8), (17.7, 12), (22, 11), (20, 18), (15, 20), (14, 26), (5, 26)],
            [(43, 21), (34, 19), (29, 24), (30, 30), (24, 33), (24, 40), (43, 40)]]
    for i in range(3):
        a, b, lit = dy[i], dy[i + 1], i % 2 == 0
        c.poly([(xs[i], 8 + a), (xs[i + 1], 8 + b), (xs[i + 1], 36 + b), (xs[i], 36 + a)], W if lit else W2)
    for i in range(3):
        a, b, lit = dy[i], dy[i + 1], i % 2 == 0
        x0, x1 = xs[i] + (1.8 if i == 0 else 0), xs[i + 1] - (1.8 if i == 2 else 0)
        sea = [(x0, 9.8 + a), (x1, 9.8 + b), (x1, 34.2 + b), (x0, 34.2 + a)]
        c.poly(sea, BLU if lit else BLU2)

        def lands(k, col=GRN if lit else GRN2):
            for pts in land:
                k.poly(pts, col)
        c.clip(lambda k, col, q=sea: k.poly(q, col), lands)
    frame = [(16.5, 20.7), (17.7, 21.2), (30.3, 15.8), (32, 16.6), (32, 28), (30.3, 27.2), (17.7, 32.6), (16.5, 32.2)]
    c.line(frame + [frame[0], frame[1]], 3.6, INK)
    c.line(frame + [frame[0], frame[1]], 2.2, YEL)


def g_lines(c):
    pts = [(8, 38), (17, 15), (30, 30), (40, 10)]
    c.line(pts, 4.4, YEL2)
    c.line([(x - 0.5, y - 0.5) for x, y in pts], 3.4, YEL)
    for x, y in pts:
        c.ell(x, y, 5.2, INK)
        c.ell(x, y, 3.7, W)


def g_messages(c):
    ip.bubble(c)
    for y, x1 in ((14, 38), (20.5, 38), (27, 28)):
        c.line([(10.5, y), (x1, y)], 3, TXT)


def g_finance(c):
    ip.coin(c)


def g_players(c):
    ip.person(c, 33, 34, 0.74, STN, STN2)
    ip.person(c, 17.5, 41, 0.9)


def g_display(c):
    """表示の設定: 画面に景色。"""
    c.srect(20, 34, 28, 41, STN, STN2, 1.4)
    c.srect(12, 40, 36, 44, STN, STN2, 1.4, 1.2)
    c.srect(3.5, 5, 44.5, 36, W, W2, 1.6, 3)

    def screen(k, col):
        k.rect(6.5, 8, 41.5, 32.5, col, 1.2)

    def scene(k):
        k.rect(0, 0, 48, 48, BLU)
        k.ell(34, 14.5, 3.6, YEL)
        k.poly([(0, 34), (0, 26), (16, 18), (32, 26), (32, 34)], GRN)
        k.poly([(16, 34), (30, 22), (48, 31), (48, 34)], GRN2)
    c.clip(screen, scene)


def g_sound(c):
    c.spoly([(5, 17.5), (13, 17.5), (25, 7), (25, 41), (13, 30.5), (5, 30.5)], W, W2, 1.4)
    for r in (9, 16.5):
        c.line(ip.arc_points(24, 24, r + 1.5, -48, 48), 3.6, W)


def g_language(c):
    """言語: 地球。"""
    c.sell(24, 24, 19, BLU, BLU2, 2.4)
    for draw in (lambda k: k.ell(24, 24, 19.6, W, 3), lambda k: k.ell(24, 24, 9.4, W, 2.6, 19.6), lambda k: k.line([(5, 24), (43, 24)], 2.6, W),
                 lambda k: k.line([(8.6, 14.4), (39.4, 14.4)], 2.4, W), lambda k: k.line([(8.6, 33.6), (39.4, 33.6)], 2.4, W)):
        draw(c)


def g_colors(c):
    """会社の色: 絵の具の板。"""
    def board(k, col):
        k.ell(24, 24, 20, col, ry=17)
    c.solid(board, W, W2, 1.8)
    c.ell(30.5, 33, 4.4, (44, 84, 150), ry=3.6)
    for x, y, col in ((12.5, 25, RED), (17.5, 15, YEL), (28.5, 13.2, (92, 188, 96)), (37, 20.5, (52, 128, 220))):
        c.ell(x, y, 4.5, col)


def g_jump(c):
    """位置へ移る: 照準。"""
    c.solid(lambda k, col: k.ell(24, 24, 15.5, col, 4.4), W, W2, 1.1)
    for a in range(4):
        p = [rot(q, (24, 24), a * 90) for q in ((24, 4.6), (24, 15.5))]
        c.line(p, 4, W)
    c.sell(24, 24, 4.2, RED, RED2, 1.2)


def g_load(c):
    """読み込み: 開いたフォルダから出した紙。"""
    c.rect(4, 11, 38, 40, YEL2, 2)
    c.poly([(4, 13), (6, 8.5), (17, 8.5), (20, 13)], YEL2)
    c.srect(9.5, 5, 32.5, 34, W, W2, 1.2, 1)
    for y in (10.5, 15.5):
        c.line([(14, y), (28, y)], 2.4, TXT)
    c.spoly([(11.5, 20), (45, 20), (38, 40.5), (4.5, 40.5)], YEL, YEL2, 1.4)


def g_save(c):
    """保存: フロッピー。"""
    c.solid(lambda k, col: k.poly([(6, 6), (37, 6), (42, 11), (42, 42), (6, 42)], col), W, W2, 1.7)
    c.rect(13, 6, 33, 18, STN2)
    c.rect(25.5, 8, 30, 16, INK)
    c.rect(11, 24, 37, 42, BLU2)
    c.rect(11, 24, 37, 26, (58, 110, 176))
    for y in (30.5, 36):
        c.line([(15.5, y), (32.5, y)], 2.6, W)


def g_halt(c):
    ip.shelter(c)


def g_convoys(c):
    """編成の一覧: 電車とバス。"""
    ip.train(c, 0.5, -3.6, 0.88)
    ip.bus(c, 8, 15.6, 0.8)


def building(c, x0, y0, x1, y1, cols, rows, lit=W, dark=W2, win=BLU2):
    """窓の並ぶ建物の正面。"""
    c.srect(x0, y0, x1, y1, lit, dark, 1.6)
    w = (x1 - x0 - 2.2) / cols
    for i in range(cols):
        for j in range(rows):
            x, y = x0 + 2 + i * w, y0 + 3.2 + j * 6.2
            c.rect(x, y, x + w - 1.8, y + 3.6, win)


def g_towns(c):
    building(c, 17, 5, 32, 43, 2, 6)
    building(c, 30, 16, 44, 43, 2, 4, STN, STN2, INK2)
    ip.house(c, 1.5, 21, 0.52)


def crate(c):
    """段ボールの箱。"""
    c.poly([(5, 15), (24, 24.5), (24, 45), (5, 35.5)], (204, 152, 90))
    c.poly([(43, 15), (24, 24.5), (24, 45), (43, 35.5)], (158, 108, 60))
    c.poly([(24, 5.5), (43, 15), (24, 24.5), (5, 15)], (236, 194, 132))
    # 上の面の帯と、手前の左の面の荷札
    c.poly([(12.4, 11.3), (16.6, 9.2), (35.6, 18.7), (31.4, 20.8)], (252, 232, 186))
    c.poly([(31.4, 20.8), (35.6, 18.7), (35.6, 25.2), (31.4, 27.3)], (226, 194, 140))
    c.poly([(9, 23.5), (17, 27.5), (17, 34), (9, 30)], W)


def g_goods(c):
    crate(c)


def g_factory(c):
    c.srect(33.5, 9, 40.5, 30, (190, 104, 84), (138, 66, 54), 1.6)
    for x, y, r in ((36, 6.4, 3.6), (30.5, 5.4, 2.9), (25.8, 6.2, 2.1)):
        c.ell(x, y, r, W2)

    def hall(k, col):
        k.rect(4, 27, 44, 43, col)
        for x in (4, 14, 24):
            k.poly([(x, 28), (x, 17), (x + 10, 27.4), (x + 10, 28)], col)
    c.solid(hall, STN, STN2, 1.8)
    for x in (8.5, 17.5, 26.5):
        c.rect(x, 31, x + 5.5, 36, BLU)
    c.rect(35.5, 32.5, 41, 43, INK2)


def g_tower(c):
    ip.tower(c)


def g_edit_attraction(c):
    """名所を建てる窓: 塔のある建物に鉛筆。"""
    c.srect(5, 25, 33, 40, W, W2, 1.8)
    c.srect(13, 13, 25, 40, W, W2, 1.8)
    c.poly([(19, 2.5), (28, 14.5), (10, 14.5)], YEL2)
    c.poly([(19, 2.5), (26, 12), (24, 13), (11, 13)], YEL)
    c.ell(19, 20, 3, BLU2)
    c.rect(15.6, 29, 22.4, 40, BRN2, 1)
    badge(c, "edit")


def g_edit_house(c):
    ip.house(c, 1, 1, 0.8)
    badge(c, "edit")


def g_edit_tree(c):
    ip.tree(c)
    badge(c, "edit")


def g_enlarge(c):
    """地図を広げる: 小さい地図から外へ向く矢印。"""
    c.rect(14, 14, 34, 34, W)
    c.rect(15.6, 15.6, 32.4, 32.4, BLU)
    c.poly([(15.6, 15.6), (25, 15.6), (23, 22), (15.6, 24)], GRN)
    c.poly([(32.4, 32.4), (22, 32.4), (24, 26), (32.4, 23)], GRN)
    for a in (45, 135, 225, 315):
        x, y = rot((24, 6), (24, 24), a)
        x, y = 24 + (x - 24) * 1.02, 24 + (y - 24) * 1.02
        arrow(c, x, y, a, 11, 4.4, 6.8, 7.4, YEL)


def g_label_list(c):
    c.srect(6, 5, 9.6, 43, W, W2, 1, 1.4)
    c.spoly([(9.6, 7), (25, 13.5), (9.6, 21.5)], RED, RED2, 1.4)
    for y, x0 in ((14, 30), (25, 17), (36, 17)):
        c.line([(x0, y), (42, y)], 4, W)


def g_info(c):
    c.sell(24, 24, 19, W, W2, 1.6)
    c.ell(24, 13.6, 3.7, (44, 92, 168))
    c.rect(20.6, 20, 27.4, 36.5, (44, 92, 168), 1.4)


def g_doc(c):
    ip.page(c)


def g_doc_info(c):
    ip.page(c, -2.5, -0.5, 0.96)
    badge(c, "info")


def g_depot(c):
    ip.depot(c)


def g_vehicles(c):
    """車両の一覧: バスと、下に字の線。"""
    ip.bus(c, 0, -3.5)
    for x0, x1 in ((6, 21.5), (28, 42)):
        for y in (36, 42):
            c.line([(x0, y), (x1, y)], 3, W)


def g_script(c):
    """スクリプト: 波かっこ。"""
    def brace(k, col, s):
        def x(v):
            return 24 + s * v
        k.line([(x(7), 8), (x(9.5), 8.6), (x(11), 11), (x(11), 18), (x(12.4), 22), (x(16.5), 24), (x(12.4), 26), (x(11), 30), (x(11), 37), (x(9.5), 39.4),
                (x(7), 40)], 4.4, col)
    c.solid(lambda k, col: (brace(k, col, -1), brace(k, col, 1)), W, W2, 1.0)
    for x in (18.5, 24, 29.5):
        c.ell(x, 24, 2.1, YEL)


def g_edit_bush(c):
    ip.bush(c, 1, -3.5, 0.92)
    badge(c, "edit")


def shifted(draw, mark, dx=-5.0, dy=-5.0, k=1.0):
    """絵を左上へずらし、右下に丸の印を付ける。"""
    def f(c):
        draw(c.at(dx, dy, k))
        badge(c, mark)
    return f


# ---------------------------------------------------------------- ツールバーの行

def slope_block(c, code, level, cy=27, depth=5, face=GRN):
    """坂の番号 code（menuconf.tab。sw + 3*se + 9*ne + 27*nw、値は角の段の数）の地面。level は段の数 → 持ち上げる px。

    菱形の左・下・右・上の角が sw・se・ne・nw（draw_ground.column_span と同じ）。側面に、1 段ごとの線を引く。
    """
    lv = {"left": code % 3, "down": code // 3 % 3, "right": code // 9 % 3, "up": code // 27}
    flat = {"left": (4, cy), "down": (24, cy + 10), "right": (44, cy), "up": (24, cy - 10)}
    p = {k: (x, y - level[lv[k]]) for k, (x, y) in flat.items()}
    for a, b, col in (("left", "down", BRN), ("down", "right", BRN2)):
        c.poly([p[a], p[b], (flat[b][0], flat[b][1] + depth), (flat[a][0], flat[a][1] + depth)], col)
        if max(lv.values()) == 2:       # 1 段目の高さの線
            def step(k, a=a, b=b):
                k.line([(flat[a][0], flat[a][1] - level[1]), (flat[b][0], flat[b][1] - level[1])], 1.6, (84, 54, 32))
            c.clip(lambda k, col, a=a, b=b: k.poly([p[a], p[b], (flat[b][0], flat[b][1] + depth), (flat[a][0], flat[a][1] + depth)], col), step)
    c.poly([p["left"], p["up"], p["right"], p["down"]], face)
    return p, lv


SLOPE_LEVEL = {0: 0, 1: 6, 2: 11}


def dir_slope(code, letter):
    """1 マスの坂の道具（#479）。道具が作る坂の形の地面と、下る向きの矢印・文字。2 段の坂は、壁が高く（1 段目の高さに線）、矢印が 2 つ並ぶ。"""
    high = {"S": ("up", "right", "left", "down"), "N": ("left", "down", "up", "right"),
            "E": ("left", "up", "down", "right"), "W": ("down", "right", "left", "up")}[letter]   # 高い辺の 2 角、続きの低い辺の 2 角
    place = {"S": (3, 31), "E": (33, 31), "N": (33, 3), "W": (3, 3)}[letter]
    face = {"S": GRN, "W": GRN, "N": (104, 176, 80), "E": (92, 164, 74)}[letter]

    def f(c):
        p, lv = slope_block(c, code, SLOPE_LEVEL, face=face)
        if letter in "NW":      # 奥へ下る面は細く見えるので、矢印は平らな地面に描いた向き・大きさにして、面の真ん中に置く
            mx, my = (sum(p[k][i] for k in p) / 4 for i in (0, 1))
            flat = {"left": (mx - 17, my), "down": (mx, my + 8.5), "right": (mx + 17, my), "up": (mx, my - 8.5)}
            q = [flat[k] for k in (high[0], high[1], high[3], high[2])]
        else:
            q = [p[k] for k in (high[0], high[1], high[3], high[2])]
        # (中心の t, 横の倍率)。1 段は矢印 1 つ、2 段は並べて 2 つ
        for mid, k in ((0.5, 1),) if max(lv.values()) == 1 else ((0.25, 0.72), (0.75, 0.72)):
            pts = [ip.quad(q, s, mid + t * k) for s, t in ((0.1, -0.13), (0.1, 0.13), (0.5, 0.13), (0.5, 0.31), (0.9, 0), (0.5, -0.31), (0.5, -0.13))]
            c.poly([(x + 0.8, y + 0.8) for x, y in pts], (52, 100, 50))
            c.poly(pts, W)
        ip.dots(c, ip.LETTER[letter], *place)
    f.slope = (code, letter)   # test_gui が menuconf.tab と照らす
    return f


def g_slope_tool(c):
    """地形の道具の入口: 段のある地面と、上下の矢印。"""
    ip.cliff(c)
    arrow(c, 10.5, 9.8, 0, 13, 4.6, 6.6, 7.2, YEL)
    arrow(c, 10.5, 21.4, 180, 13, 4.6, 6.6, 7.2, YEL)


def g_tile_up(c):
    block(c, 29, 17, 9)
    arrow(c, 24, 15.5, 0, 25, 6.8, 9.6, 10, under=(40, 92, 62))


def g_tile_down(c):
    block(c, 35, 17, 3)
    arrow(c, 24, 19.5, 180, 32, 6.8, 9.6, 10, under=(40, 92, 62))


def g_road_tool(c):
    ip.road(c)


def g_rail_tool(c):
    ip.rail(c)


NARROW = {"gauge": 3.2, "ballast": 10.5, "tie": 6.8}
WIDE = {"gauge": 7.6, "ballast": 16.2, "tie": 12.4}


def striped_rail(size, col, dark, x=False):
    """狭軌・広軌の線路: レールの間を変え、線路の左上に軌間の色の帯を付ける。x は撤去。"""
    def f(c):
        q = c.at(-3, -3) if x else c.at(3, 3)
        ip.band(q, 4.4, W, -size["ballast"] - 5.4)
        ip.band(q, 2.9, col, -size["ballast"] - 5.4)
        ip.rail(q, **size)
        if x:
            badge(c, "x")
    return f


def g_tram_tool(c):
    ip.tram(c)


def g_ship_tool(c):
    ip.ship(c)


def g_air_tool(c):
    ip.plane(c)


def g_monorail_tool(c):
    ip.monorail(c)


def g_special(c):
    ip.star(c, 24, 25.5, 20.5)


def g_list(c):
    for y in (12, 24, 36):
        c.sell(9, y, 3.7, YEL, YEL2, 1)
        c.line([(18.5, y), (41, y)], 5, W)


def g_pencil(c):
    def part(pts, col):
        c.poly([rot((24 + x, 24 + y), (24, 24), 45) for x, y in pts], col)
    part([(-6, -22), (6, -22), (6, -17), (-6, -17)], (244, 142, 160))
    part([(-6, -17), (6, -17), (6, -13), (-6, -13)], STN)
    part([(-6, -13), (6, -13), (6, 12), (-6, 12)], YEL2)
    part([(-6, -13), (1.8, -13), (1.8, 12), (-6, 12)], YEL)
    part([(-6, 12), (6, 12), (0, 24)], (252, 226, 186))
    part([(-2.4, 19.2), (2.4, 19.2), (0, 24)], INK)


def g_view_up(c):
    ip.cut_ground(c.at(0, 6, 0.74))
    arrow(c, 38.6, 24, 0, 36, 6, 7.4, 9, W, W2)


def g_view_down(c):
    ip.cut_ground(c.at(0, 6, 0.74))
    arrow(c, 38.6, 24, 180, 36, 6, 7.4, 9, W, W2)


def g_city_plus(c):
    ip.house(c, 1, 1, 0.8)
    badge(c, "plus")


def g_city_minus(c):
    ip.house(c, 1, 1, 0.8)
    badge(c, "minus")


def g_city_road(c):
    ip.road(c.at(7, 7), 14, (-2, -1, 0, 1))
    ip.house(c, 2, 1.5, 0.56)


def water_block(c, cy, depth):
    q = block(c, cy, 20, depth, BLU2, ((58, 118, 186), (40, 90, 152)))
    for s, t0, t1 in ((0.2, 0.2, 0.55), (0.42, 0.45, 0.85), (0.64, 0.12, 0.5), (0.84, 0.5, 0.82)):
        c.line([ip.quad((q[0], q[1], q[2], q[3]), s, t0), ip.quad((q[0], q[1], q[2], q[3]), s, t1)], 1.6, (222, 240, 255))
    return q


def g_water_up(c):
    water_block(c, 28, 9)
    arrow(c, 24, 15, 0, 25, 6.8, 9.6, 10, under=(24, 70, 130))


def g_water_down(c):
    water_block(c, 35, 3)
    arrow(c, 24, 19.5, 180, 32, 6.8, 9.6, 10, under=(24, 70, 130))


def g_cl_water(c):
    """気候の水: 大きい波。"""
    for y, col in ((11, W), (21, (214, 234, 252)), (31, BLU)):
        c.solid(lambda k, a, y=y: ip.waves(k, 5, y, 3, 12.6, 5.4, 4.2, a), col, BLU2, 0.9)


def g_cl_desert(c):
    c.sell(36, 11, 6.4, YEL, YEL2, 1.2)
    block(c, 34, 20, 3.5, (244, 216, 142), ((214, 172, 102), (172, 130, 72)))

    def cactus(k, col):
        k.line([(20, 8), (20, 36)], 6.4, col)
        k.line([(20, 25), (11, 25), (11, 16)], 4.8, col)
        k.line([(20, 28), (29, 28), (29, 20.5)], 4.8, col)
    c.solid(cactus, (92, 176, 92), (48, 118, 62), 1.4)


def g_cl_tropic(c):
    block(c, 36, 19, 3.5, (112, 188, 88))
    c.solid(lambda k, col: k.line([(27, 37), (25.5, 28), (23, 19), (21.5, 14)], 4, col), BRN, BRN2, 1.2)
    for pts, col in ((((21, 14), (30, 8), (38, 12), (42, 21), (34, 15.5), (28, 16)), GRN2),
                     (((21, 14), (14, 7), (7, 9), (2.5, 17), (10, 14), (16, 16)), GRN3),
                     (((21, 14), (24, 5), (32, 3), (37, 5), (30, 8.5), (26, 13)), GRN),
                     (((21, 14), (18, 5), (11, 2.5), (8, 4.5), (13.5, 7), (17, 12)), GRN),
                     (((21, 14), (29, 17), (32, 24), (31, 29), (27, 22), (22, 18)), GRN),
                     (((21, 14), (13, 17), (9.5, 24), (10.5, 29), (14.5, 22), (20, 18)), GRN2)):
        c.poly(pts, col)
    for x, y in ((20, 17.5), (24, 18)):
        c.ell(x, y, 2.3, BRN2)


def g_cl_medit(c):
    """地中海: 糸杉と太陽。"""
    c.sell(38, 10.5, 6.2, YEL, YEL2, 1.2)
    block(c, 36, 19, 3.5, (206, 206, 120), ((196, 148, 92), (150, 106, 62)))
    for x, y0, y1, r in ((27.5, 13, 34, 5.2), (16, 5, 38, 6.4)):
        c.rect(x - 1.3, y1 - 4, x + 1.3, y1 + 2.4, BRN2)

        def cypress(k, col, x=x, y0=y0, y1=y1, r=r):
            m = (y0 + y1) / 2 + 3
            k.poly([(x, y0), (x + r * 0.62, y0 + 8), (x + r, m), (x + r * 0.7, y1 - 1), (x - r * 0.7, y1 - 1), (x - r, m), (x - r * 0.62, y0 + 8)], col)
        c.solid(cypress, (72, 140, 76), (40, 92, 56), 1.8)


def g_cl_temperate(c):
    block(c, 36, 19, 3.5)
    ip.tree(c, 4.4, -1.6, 0.94)


def g_cl_tundra(c):
    """ツンドラ: まだらに雪の残る地面と、こけの低い茂み。"""
    q = block(c, 30, 21, 5, (170, 178, 124), ((134, 120, 98), (102, 90, 76)))

    def snow(k):
        for s, t, r in ((0.12, 0.42, 7), (0.3, 0.95, 7), (0.72, 0.15, 6), (0.95, 0.6, 7.5)):
            x, y = ip.quad(q, s, t)
            k.ell(x, y, r, W, ry=r * 0.5)
    c.clip(lambda k, col: k.poly(q, col), snow)
    for x, y, w in ((14.5, 28.5, 5.6), (29, 24, 6.4), (30.5, 34.5, 6)):       # こけの低い茂み
        def moss(k, col, x=x, y=y, w=w):
            k.ell(x, y, w, col, ry=w * 0.72)
            k.ell(x - w * 0.7, y + 1.6, w * 0.6, col, ry=w * 0.42)
            k.ell(x + w * 0.7, y + 1.6, w * 0.6, col, ry=w * 0.42)
        c.solid(moss, (122, 158, 78), (82, 110, 58), 1.4)
    for x, y in ((8, 11), (18, 7), (30, 9), (40, 13)):
        c.ell(x, y, 2, W)


def g_cl_rock(c):
    """岩: とがった山。"""
    block(c, 35, 20, 3.5, (162, 164, 172), ((116, 116, 124), (86, 86, 94)))
    for x, top, a, base in ((32, 14, 11, 36), (19, 4.5, 14, 38)):
        c.poly([(x - a, base - 1), (x, top), (x + 2.5, base + 2)], (206, 208, 216))
        c.poly([(x, top), (x + a, base - 2), (x + 2.5, base + 2)], (118, 120, 130))
        h = 0.34
        p, q, m = mix((x, top), (x - a, base - 1), h), mix((x, top), (x + a, base - 2), h), mix((x, top), (x + 2.5, base + 2), h)
        c.poly([(x, top), p, (x - 1.6, m[1] - 2.4), (x + 0.4, m[1] + 1), m], W)
        c.poly([(x, top), m, (x + 3, m[1] - 2.2), q], W2)


def g_cl_arctic(c):
    ip.snowflake(c)


def g_underground(c):
    """地下の表示: 地面を枠だけにして、下を通る線路を見せる。"""
    floor = block(c, 32, 20, 3.5, (92, 70, 58), ((70, 52, 42), (52, 38, 32)))

    def shape(k, col):
        k.poly(floor, col)
    c.clip(shape, lambda k: ip.rail(k.at(0, 8), 4.4, 9.6, 7))
    top = [(4, 14), (24, 4), (44, 14), (24, 24)]
    for x, y in (top[0], top[2], top[3]):
        c.line([(x, y), (x, y + 18)], 2, GRN2)
    c.line(top + top[:2], 3, GRN)


def g_newgame(c):
    ip.page(c, -2.5, -0.5, 0.96)
    c.ell(35, 35, 0.1, W)
    star_points = [rot((34.6, 34.8 - (13.4 if i % 2 == 0 else 6.4)), (34.6, 34.8), i * 36) for i in range(10)]
    c.poly(star_points, (58, 86, 142))
    ip.star(c, 34.6, 34.8, 11)


ICONS = {
    # 一般の道具（本体の GENERAL_TOOL の番号）
    ("general", 0): g_query,
    ("general", 1): g_remove,
    ("general", 2): g_raise,
    ("general", 3): g_lower,
    ("general", 5): g_restore,
    ("general", 6): g_marker,
    ("general", 9): g_add_city,
    ("general", 11): g_plant,
    ("general", 28): g_lock,
    ("general", 29): g_car,
    ("general", 30): g_forest,
    ("general", 33): g_wayobj_remove,
    ("general", 35): g_buy_house,
    # 1 回押す道具（SIMPLE_TOOL）
    ("simple", 0): g_pause,
    ("simple", 1): g_ff,
    ("simple", 2): g_camera,
    ("simple", 4): g_undo,
    ("simple", 5): g_player,
    ("simple", 8): zoom(True),
    ("simple", 9): zoom(False),
    ("simple", 10): g_coverage,
    ("simple", 11): g_names,
    ("simple", 12): g_grid,
    ("simple", 13): g_trees,
    ("simple", 14): g_houses,
    ("simple", 15): g_section_view,
    ("simple", 16): g_rotate,
    ("simple", 17): g_quit,
    ("simple", 20): g_tooltips,
    ("simple", 33): g_reservation,
    ("simple", 34): g_owner,
    # 窓を開く道具（DIALOGE_TOOL）
    ("dialog", 0): g_help,
    ("dialog", 1): g_options,
    ("dialog", 2): g_minimap,
    ("dialog", 3): g_lines,
    ("dialog", 4): g_messages,
    ("dialog", 5): g_finance,
    ("dialog", 6): g_players,
    ("dialog", 7): g_display,
    ("dialog", 8): g_sound,
    ("dialog", 9): g_language,
    ("dialog", 10): g_colors,
    ("dialog", 11): g_jump,
    ("dialog", 12): g_load,
    ("dialog", 13): g_save,
    ("dialog", 14): g_halt,
    ("dialog", 15): g_convoys,
    ("dialog", 16): g_towns,
    ("dialog", 17): g_goods,
    ("dialog", 18): g_factory,
    ("dialog", 19): g_tower,
    ("dialog", 21): g_edit_attraction,
    ("dialog", 22): g_edit_house,
    ("dialog", 23): g_edit_tree,
    ("dialog", 24): g_enlarge,
    ("dialog", 25): g_label_list,
    ("dialog", 27): ip.gear,
    ("dialog", 28): g_info,
    ("dialog", 30): g_doc,
    ("dialog", 31): g_doc_info,
    ("dialog", 32): g_depot,
    ("dialog", 33): g_vehicles,
    ("dialog", 34): g_script,
    ("dialog", 35): g_edit_bush,
    # 36 以降は OTRP 専用（本家 125.0.1 では別の道具）。37〜40 だけ menuconf.tab の一覧の段に入れた（docs/config.md の「ツールの番号」。#611・#626）
    ("dialog", 37): shifted(ip.rail, "edit"),
    ("dialog", 38): shifted(ip.mast, "edit", 0, 0),
    ("dialog", 39): shifted(ip.shelter, "edit", -1.5, -1.5, 0.92),
    ("dialog", 40): shifted(ip.signal, "edit", -1.5, 0, 0.98),
    # ツールバーの行で指定する番号（BarTools）
    ("bar", 0): g_slope_tool,
    ("bar", 1): g_rail_tool,
    ("bar", 3): g_tram_tool,
    ("bar", 4): g_road_tool,
    ("bar", 7): g_special,
    ("bar", 8): g_list,
    ("bar", 9): g_pencil,
    ("bar", 10): dir_slope(36, "S"),
    ("bar", 11): dir_slope(4, "N"),
    ("bar", 12): dir_slope(12, "W"),
    ("bar", 13): dir_slope(28, "E"),
    ("bar", 14): g_tile_up,
    ("bar", 15): g_tile_down,
    ("bar", 20): shifted(lambda c: ip.road(c, dashes=(-1, 0, 1, 2)), "x"),
    ("bar", 22): g_view_up,
    ("bar", 23): g_view_down,
    ("bar", 25): g_city_plus,
    ("bar", 26): g_city_minus,
    ("bar", 27): g_city_road,
    ("bar", 29): lambda c: ip.gear(c, (98, 58, 134)),
    ("bar", 30): g_water_up,
    ("bar", 31): g_water_down,
    ("bar", 32): g_cl_water,
    ("bar", 33): g_cl_desert,
    ("bar", 34): g_cl_tropic,
    ("bar", 35): g_cl_medit,
    ("bar", 36): g_cl_temperate,
    ("bar", 37): g_cl_tundra,
    ("bar", 38): g_cl_rock,
    ("bar", 39): g_cl_arctic,
    ("bar", 40): dir_slope(72, "S"),
    ("bar", 41): dir_slope(8, "N"),
    ("bar", 42): dir_slope(24, "W"),
    ("bar", 43): dir_slope(56, "E"),
    ("bar", 44): g_underground,
    ("bar", 45): g_newgame,
    ("bar", 46): shifted(ip.rail, "x"),
    ("bar", 47): shifted(ip.signal, "x", -1.5, 0, 0.98),
    ("bar", 48): g_ship_tool,
    ("bar", 49): shifted(ip.canal, "x"),
    ("bar", 52): g_air_tool,
    ("bar", 53): shifted(ip.runway, "x"),
    ("bar", 56): shifted(ip.monorail, "x", -2.5, -1, 0.9),
    ("bar", 57): g_monorail_tool,
    ("bar", 58): striped_rail(NARROW, ORG, ORG2, x=True),
    ("bar", 59): striped_rail(NARROW, ORG, ORG2),
    ("bar", 60): striped_rail(WIDE, RED, RED2, x=True),
    ("bar", 61): striped_rail(WIDE, RED, RED2),
}


BG = {      # 地の色を変える絵（撤去は赤、水位は青、気候は見分けやすい色）
    ("general", 1): REMOVE_BG,
    **{("bar", n): REMOVE_BG for n in (20, 46, 47, 49, 53, 56, 58, 60)},
    ("bar", 30): WATER_BG,
    ("bar", 31): WATER_BG,
    ("bar", 32): WATER_BG,
    ("bar", 33): ((206, 160, 72), (150, 108, 38)),
    ("bar", 34): ((36, 142, 92), (18, 92, 58)),
    ("bar", 35): ((136, 146, 66), (90, 98, 38)),
    ("bar", 36): ((66, 134, 66), (36, 88, 42)),
    ("bar", 37): ((108, 140, 152), (66, 94, 108)),
    ("bar", 38): ((104, 106, 122), (62, 64, 78)),
    ("bar", 39): ((96, 152, 206), (54, 104, 160)),
}


def draw_icon(kind, n):
    """(種類, 番号) のアイコン。絵が無い番号は KeyError（番号だけの絵は作らない）。"""
    return ip.shrink(ip.compose(ICONS[(kind, n)], BG.get((kind, n), KIND_BG[kind])), ICON)
