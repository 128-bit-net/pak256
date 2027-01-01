"""ツールバーのアイコンの絵（128px）。MIT License。draw_gui.py から使う。

道具ごとに、見て何をする道具か分かる整えた図形の絵を描く（#921。ほかの pak やアイコン集の絵は使わない）。
番号 → 絵の対応は ICONS（種類, 番号）。番号の意味は本体の simmenu.h の列挙（docs/gui.md の「アイコンの絵」）。
座標は画面の 48px で、部品と決まりは icon_parts.py。768px の下地に描いて 128px に縮め、縁の半透明を切る
（makeobj の特別な色は、書き出す draw_gui.tool_icon が draw_ground.rgba で避ける）。
"""
import icon_parts as ip
from icon_parts import (BLU, BLU2, BRN, BRN2, GRN, GRN2, GRN3, INK, INK2, ORG, ORG2, RED, RED2, STN, STN2, TXT, W, W2, YEL,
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

def g_restore(c):
    """自然な坂に戻す: 坂と、元へ戻る矢印。"""
    slope_block(c, 36, {0: 0, 1: 11}, cy=30.5, depth=4.5, face=GRN)
    ip.turn_arrow(c, 17.4, 14.5, 8.5, 20, -200, 4.4, 6.4, YEL, YEL2)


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


def g_car(c):
    """街の車を足す。"""
    ip.car(c, 0, -3, 0.98)
    badge(c, "plus")


def g_forest(c):
    ip.tree(c, 14, 0.4, 0.62)
    ip.tree(c, -1.5, 9, 0.74)
    ip.tree(c, 19.5, 11, 0.74)


def g_wayobj_remove(c):
    ip.mast(c)
    badge(c, "x")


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
    ip.person(c, 24, 30, 0.78)
    for y, s in ((34.8, 1), (41, -1)):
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
    block(c, 31, 21, 3.5)
    inner = [(24 - 18, 31), (24, 22), (24 + 18, 31), (24, 40)]
    c.poly(inner, YEL)
    c.line(inner + inner[:2], 2, W)
    c.srect(16.5, 28.5, 31.5, 32.5, W, W2, 1.2)
    for x in (18.5, 27.1):
        c.rect(x, 17, x + 2.4, 29, W)
    c.spoly([(17.5, 10), (30.5, 10), (35, 17.5), (13, 17.5)], RED, RED2, 1.6)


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
    q = block(c, 23, 20, 5)
    c.line([q[0], q[1], q[2], q[3], q[0], q[1]], 2, W)
    for t in (1 / 3, 2 / 3):
        c.line([mix(q[0], q[1], t), mix(q[3], q[2], t)], 2, W)
        c.line([mix(q[0], q[3], t), mix(q[1], q[2], t)], 2, W)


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


def g_goods(c):
    """段ボールの箱。"""
    c.poly([(5, 15), (24, 24.5), (24, 45), (5, 35.5)], (204, 152, 90))
    c.poly([(43, 15), (24, 24.5), (24, 45), (43, 35.5)], (158, 108, 60))
    c.poly([(24, 5.5), (43, 15), (24, 24.5), (5, 15)], (236, 194, 132))
    # 上の面の帯と、手前の左の面の荷札
    c.poly([(12.4, 11.3), (16.6, 9.2), (35.6, 18.7), (31.4, 20.8)], (252, 232, 186))
    c.poly([(31.4, 20.8), (35.6, 18.7), (35.6, 25.2), (31.4, 27.3)], (226, 194, 140))
    c.poly([(9, 23.5), (17, 27.5), (17, 34), (9, 30)], W)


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


def g_doc_info(c):
    ip.page(c, -2.5, -0.5, 0.96)
    badge(c, "info")


def g_depot(c):
    ip.depot(c.at(1.2, 0.6, 0.95))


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


# ---------------------------------------------------------------- 産業・停留所・編集の道具（#1219）

def g_clear_reservation(c):
    """線路の予約を消す: 予約で赤く塗った区間と、× の丸。撤去と同じ赤の地。"""
    ip.rail(c.at(-3, -3))

    def zone(k, col):
        k.poly([(8 - 14, 27.5 - 7), (34 - 14, 14.5 - 7), (34 + 14, 14.5 + 7), (8 + 14, 27.5 + 7)], col)

    def painted(k):
        q = k.at(-3, -3)
        ip.band(q, 13.5, YEL)
        for i in range(-9, 13):
            ip.along(q, i * 6 - 1.5, 3, 9.5, 0, ORG2)
    c.clip(zone, painted)
    badge(c, "x")


def g_remove_halt(c):
    """停留所を消す: 停留所と × の丸。撤去と同じ赤の地。"""
    small_shelter(c, 0, -1, 0.92)
    badge(c, "x")


def g_pipette(c):
    """ピペット: 斜めのスポイトと、先の滴。"""
    c.line([(15, 33), (30, 18)], 9.6, INK)
    c.line([(15, 33), (30, 18)], 6.6, W)
    c.line([(16, 32), (23, 25)], 6.6, YEL)
    c.line([(13, 35), (10, 38)], 4.6, INK)
    c.line([(13, 35), (10.5, 37.5)], 2.4, W)
    c.line([(26, 14), (34, 22)], 7.2, INK)
    c.line([(35, 13), (39, 9)], 12, INK)
    c.line([(26, 14), (34, 22)], 4.4, YEL2)
    c.line([(35, 13), (39, 9)], 9, YEL2)
    c.ell(8, 42, 3.4, INK)
    c.ell(8, 42, 2.2, YEL)


def g_route_search(c):
    """経路を調べる: 虫めがねの中に、2 点を結ぶ経路。"""

    def route(k, x, y):
        pts = [(x - 8, y + 5), (x - 1, y + 5), (x + 1, y - 5), (x + 8, y - 5)]
        k.line(pts, 3.4, INK)
        k.line(pts, 1.8, YEL)
        for px, py in (pts[0], pts[-1]):
            k.ell(px, py, 3.2, INK)
            k.ell(px, py, 2.0, W)

    ip.magnifier(c, route)


def arrow2(c, x, y, deg, length=15):
    arrow(c, x, y, deg, length, 5.6, 7.6, 8, YEL, under=INK)


def small_shelter(c, x, y, k):
    ip.shelter(c, x, y, k)


def g_stop_move(c):
    """スケジュールの停留所を差し替える: 2 つの停留所と、移る矢印。"""
    small_shelter(c, 1, 0, 0.62)
    small_shelter(c, 17.5, 17, 0.62)
    arrow2(c, 33, 12, 135, 16)


def g_stop_merge(c):
    """停留所をまとめる: 2 つの停留所と、向き合う矢印。"""
    small_shelter(c, -0.5, 1, 0.54)
    small_shelter(c, 22.5, 20, 0.54)
    arrow2(c, 33, 12, 225, 14)
    arrow2(c, 15, 36, 45, 14)


def g_stop_public(c):
    """停留所・道を公共の物にする: 停留所と、みんなの丸（人 2 人）。"""
    ip.shelter(c, -4.5, -4.5, 0.92)
    c.ell(35.8, 35.8, 10.8, W)
    c.ell(35.8, 35.8, 9, (58, 132, 214))
    blue = (58, 132, 214)
    for x, y, k in ((39.2, 34, 0.8), (33.2, 36, 1.0)):        # 後ろの人と、前の人（青い縁で分ける）
        c.ell(x, y - 3, 3.0 * k + 0.9, blue)
        c.rect(x - 4.6 * k - 0.9, y + 0.1, x + 4.6 * k + 0.9, y + 6.2, blue, 3)
        c.ell(x, y - 3, 3.0 * k, W)
        c.rect(x - 4.6 * k, y + 1, x + 4.6 * k, y + 5.6, W, 2.6 * k)


def g_rotate_building(c):
    """建物を回す: 家と、回る矢印。"""
    ip.house(c, 7, 8, 0.7)
    ip.turn_arrow(c, 24, 24, 18, 200, 470, 4.6, 7.4, YEL, YEL2)


def g_make_script(c):
    """スクリプトを作る: 地図の範囲（点線の枠）と波かっこ。"""
    block(c, 29, 20, 4)
    for a, b in (((4, 29), (24, 19)), ((24, 19), (44, 29)), ((44, 29), (24, 39)), ((24, 39), (4, 29))):
        for t in (0.08, 0.42, 0.76):
            c.line([mix(a, b, t), mix(a, b, t + 0.16)], 2.2, W)
    g_script(c.at(9, -1.5, 0.62))


def g_increase_industry(c):
    """産業を増やす: 工場と + の丸。"""
    g_factory(c.at(-3, -0.5, 0.88))
    badge(c, "plus")


def g_edit_factory(c):
    """産業を建てる窓: 工場と鉛筆（名所・建物・木の編集と同じ印）。"""
    g_factory(c.at(-3, -0.5, 0.88))
    badge(c, "edit")


def g_link_factory(c):
    """産業をつなぐ: 2 つの工場と、左上から右下へ 1 本でつなぐ線。"""
    g_factory(c.at(1, -2, 0.55))
    g_factory(c.at(21, 21, 0.55))
    path = [(12, 27), (12, 37), (24, 37)]
    c.line(path, 4.4, INK)
    c.line(path, 2.6, YEL)
    for x, y in (path[0], path[-1]):
        c.ell(x, y, 3.6, INK)
        c.ell(x, y, 2.4, W)


def g_step_year(c):
    """年を進める: めくるカレンダーと、先へ向く矢印。"""
    c.srect(5, 8, 37, 40, W, W2, 1.6, 2.5)
    c.rect(5, 8, 37, 16, RED, 2.5)
    c.rect(5, 13, 37, 16, RED)
    for x in (12, 30):
        c.rect(x - 1.6, 4.5, x + 1.6, 12, W2, 1.4)
    for y in (21, 27.5, 34):
        for x in (10, 18, 26):
            c.rect(x, y - 2, x + 4.6, y + 2, TXT)
    c.ell(35.8, 35.8, 10.8, W)
    c.ell(35.8, 35.8, 9, (58, 158, 72))
    c.poly([(30.5, 33), (35.5, 33), (35.5, 29.5), (42.5, 35.8), (35.5, 42.1), (35.5, 38.6), (30.5, 38.6)], W)


def g_hide_cursor(c):
    """カーソルの下の物を隠す: 点線の家と、マウスの矢印。"""
    pts = [(24, 6), (42, 22), (37, 22), (37, 41), (11, 41), (11, 22), (6, 22)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = max(1, int(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 / 7))
        for i in range(n):
            c.line([mix(a, b, (i + 0.15) / n), mix(a, b, (i + 0.65) / n)], 2.6, W)
    cur = [(22, 18), (22, 39), (27.5, 34), (31.5, 43), (36, 41), (32, 32.5), (39, 32)]
    c.line(cur + cur[:2], 3, INK)
    c.poly(cur, YEL)


# ---------------------------------------------------------------- ツールバーの行

def slope_block(c, code, level, cy=27, depth=5, face=GRN, half=10):
    """坂の番号 code（menuconf.tab。sw + 3*se + 9*ne + 27*nw、値は角の段の数）の地面。level は段の数 → 持ち上げる px。

    菱形の左・下・右・上の角が sw・se・ne・nw（draw_ground.column_span と同じ）。側面に、1 段ごとの線を引く。
    """
    lv = {"left": code % 3, "down": code // 3 % 3, "right": code // 9 % 3, "up": code // 27}
    flat = {"left": (4, cy), "down": (24, cy + half), "right": (44, cy), "up": (24, cy - half)}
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
    face = {"S": GRN, "W": GRN, "N": (104, 176, 80), "E": (92, 164, 74)}[letter]

    def f(c):
        narrow = letter in "NW" and code in (8, 24)     # 2 段の N・W は面が細いので、少し高く見せて矢印を面に収まる大きさにする
        p, lv = slope_block(c, code, SLOPE_LEVEL, face=face, half=13 if narrow else 10)
        if letter in "NW":      # 奥へ下る面は細く見えるので、矢印は平らな地面に描いた向き・大きさにして、面の真ん中に置く
            mx, my = (sum(p[k][i] for k in p) / 4 for i in (0, 1))
            flat = {"left": (mx - 17, my), "down": (mx, my + 8.5), "right": (mx + 17, my), "up": (mx, my - 8.5)}
            if narrow:
                flat = {k: (mx + (x - mx) * 0.96, my + (y - my) * 0.96) for k, (x, y) in flat.items()}
            q = [flat[k] for k in (high[0], high[1], high[3], high[2])]
        else:
            q = [p[k] for k in (high[0], high[1], high[3], high[2])]
        # (中心の t, 横の倍率)。1 段は矢印 1 つ、2 段は並べて 2 つ
        for mid, k in ((0.5, 1),) if max(lv.values()) == 1 else ((0.23, 0.82), (0.77, 0.82)) if narrow else ((0.25, 0.72), (0.75, 0.72)):
            pts = [ip.quad(q, s, mid + t * k) for s, t in ((0.1, -0.13), (0.1, 0.13), (0.5, 0.13), (0.5, 0.31), (0.9, 0), (0.5, -0.31), (0.5, -0.13))]
            c.poly([(x + 0.8, y + 0.8) for x, y in pts], (52, 100, 50))
            c.poly(pts, W)
        ip.dots(c, ip.LETTER[letter], 3, 31)     # どの向きも左下（下る側の角に置くと、ツールバーで隣の字とつながって「NW」に見える）
    f.slope = (code, letter)   # test_gui が menuconf.tab と照らす
    return f


def g_tile_up(c):
    block(c, 28.5, 17, 8)
    arrow(c, 24, 15.5, 0, 25, 6.8, 9.6, 10, under=(40, 92, 62))


def g_tile_down(c):
    block(c, 33.5, 17, 3)
    arrow(c, 24, 18.5, 180, 31, 6.8, 9.6, 10, under=(40, 92, 62))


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
    arrow(c, 38, 24, 0, 36, 6, 7.2, 9, W, W2)


def g_view_down(c):
    ip.cut_ground(c.at(0, 6, 0.74))
    arrow(c, 38, 24, 180, 36, 6, 7.2, 9, W, W2)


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
    q = block(c, cy, 20, depth, (122, 188, 238), ((74, 138, 204), (52, 108, 174)))
    for s, t0, t1 in ((0.2, 0.2, 0.55), (0.42, 0.45, 0.85), (0.64, 0.12, 0.5), (0.84, 0.5, 0.82)):
        c.line([ip.quad((q[0], q[1], q[2], q[3]), s, t0), ip.quad((q[0], q[1], q[2], q[3]), s, t1)], 1.6, W)
    return q


def g_water_up(c):
    water_block(c, 27, 8)
    arrow(c, 24, 14.5, 0, 24, 6.8, 9.6, 10, under=(24, 70, 130))


def g_water_down(c):
    water_block(c, 32, 3)
    arrow(c, 24, 18, 180, 30, 6.8, 9.6, 10, under=(24, 70, 130))


def g_cl_water(c):
    """気候の水: 大きい波。"""
    for y, col in ((11, W), (21, (214, 234, 252)), (31, BLU)):
        c.solid(lambda k, a, y=y: ip.waves(k, 5, y, 3, 12.6, 5.4, 4.2, a), col, BLU2, 0.9)


def g_cl_desert(c):
    c.sell(36, 11, 6.4, YEL, YEL2, 1.2)
    block(c, 32.5, 18, 3.5, (244, 216, 142), ((214, 172, 102), (172, 130, 72)))

    def cactus(k, col):
        k = k.at(1.2, -1, 0.94)
        k.line([(20, 8), (20, 36)], 6.4, col)
        k.line([(20, 25), (11, 25), (11, 16)], 4.8, col)
        k.line([(20, 28), (29, 28), (29, 20.5)], 4.8, col)
    c.solid(cactus, (92, 176, 92), (48, 118, 62), 1.4)


def g_cl_tropic(c):
    block(c, 33.5, 17, 3, (112, 188, 88))
    c = c.at(0.2, 0.4, 0.92)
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
    block(c, 33.5, 17, 3, (206, 206, 120), ((196, 148, 92), (150, 106, 62)))
    for x, y0, y1, r in ((28, 11.5, 31.5, 5.2), (17, 4, 35, 6.2)):
        c.rect(x - 1.3, y1 - 4, x + 1.3, y1 + 2.4, BRN2)

        def cypress(k, col, x=x, y0=y0, y1=y1, r=r):
            m = (y0 + y1) / 2 + 3
            k.poly([(x, y0), (x + r * 0.62, y0 + 8), (x + r, m), (x + r * 0.7, y1 - 1), (x - r * 0.7, y1 - 1), (x - r, m), (x - r * 0.62, y0 + 8)], col)
        c.solid(cypress, (72, 140, 76), (40, 92, 56), 1.8)


def g_cl_temperate(c):
    block(c, 33.5, 17, 3)
    ip.tree(c, 6.3, -1.1, 0.86)


def g_cl_tundra(c):
    """ツンドラ: まだらに雪の残る地面と、こけの低い茂み。"""
    q = block(c, 30, 20, 5, (170, 178, 124), ((134, 120, 98), (102, 90, 76)))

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
    block(c, 32.5, 18, 3.5, (162, 164, 172), ((116, 116, 124), (86, 86, 94)))
    c = c.at(1.4, -1, 0.93)
    for x, top, a, base in ((32, 14, 11, 36), (19, 4.5, 14, 38)):
        c.poly([(x - a, base - 1), (x, top), (x + 2.5, base + 2)], (206, 208, 216))
        c.poly([(x, top), (x + a, base - 2), (x + 2.5, base + 2)], (118, 120, 130))
        h = 0.34
        p, q, m = mix((x, top), (x - a, base - 1), h), mix((x, top), (x + a, base - 2), h), mix((x, top), (x + 2.5, base + 2), h)
        c.poly([(x, top), p, (x - 1.6, m[1] - 2.4), (x + 0.4, m[1] + 1), m], W)
        c.poly([(x, top), m, (x + 3, m[1] - 2.2), q], W2)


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
    star_points = [rot((33.6, 34.4 - (12.8 if i % 2 == 0 else 6.1)), (33.6, 34.4), i * 36) for i in range(10)]
    c.poly(star_points, (58, 86, 142))
    ip.star(c, 33.6, 34.4, 10.4)


def sun(c, x, y, core, r0, r1, w, lit, dark):
    """太陽（明るさの道具）。core は円の半径、光の線は r0 から r1 まで（太さ w）。右下の線は丸の印に隠れるので描かない。

    橙の地に黄が沈むので、色は淡くし、まわりに濃い縁（SUN_RIM）を付ける。
    """
    def shape(k, col, e=0.0):
        k.ell(x, y, core + e, col)
        for i in (0, 1, 2, 4, 5, 6, 7):
            k.line([rot((x, y - r0), (x, y), i * 45), rot((x, y - r1), (x, y), i * 45)], w + 2 * e, col)
    shape(c, SUN_RIM, 1.1)
    c.solid(shape, lit, dark, 1.0)


SUN_RIM = (104, 52, 8)


def g_darker(c):
    """暗くする: 弱い太陽に −。"""
    sun(c, 20, 20, 7.4, 11.6, 12.4, 3.2, (232, 198, 144), (196, 152, 94))
    badge(c, "minus")


def g_brighter(c):
    """明るくする: 強い太陽に +。"""
    sun(c, 20, 20, 8.8, 12.8, 15.2, 3.6, (255, 246, 186), (250, 206, 84))
    badge(c, "plus")


# ---------------------------------------------------------------- 景観（地面の飾り）

_SOIL, _SOIL2, _LEAF, _LEAF2 = (150, 112, 74), (104, 76, 52), (132, 196, 80), (62, 128, 52)
# 升の菱形（左・上・右・下の角）。畝は左上の辺か左下の辺に平行に引く
_FIELD = ((2, 25), (24, 12), (46, 25), (24, 38))


def _field_patch(c, rise, cx=24.0, cy=25.0, k=1.0):
    """畑の 1 升。rise なら畝が画面で右上がり、そうでなければ右下がり。"""
    pts = [(cx + (x - 24) * k, cy + (y - 25) * k) for x, y in _FIELD]
    left, top, right, bottom = pts

    def at(a, b):
        """左の角から、上の角へ a、下の角へ b（0〜1）。"""
        return (left[0] + a * (top[0] - left[0]) + b * (bottom[0] - left[0]),
                left[1] + a * (top[1] - left[1]) + b * (bottom[1] - left[1]))

    c.spoly(pts, _SOIL, _SOIL2, 1.6 * k, 1.5 * k)
    for i in range(3):
        t = (i + 0.5) / 3
        ends = [(0.06, t), (0.94, t)] if rise else [(t, 0.06), (t, 0.94)]
        line = [at(*e) for e in ends]
        c.line(line, 4.8 * k, _LEAF2)
        c.line([(x, y - 1.0 * k) for x, y in line], 2.6 * k, _LEAF)


def g_field_rise(c):
    _field_patch(c, True)


def g_field_fall(c):
    _field_patch(c, False)


def g_scenery(c):
    """景観の段: 畑の上に茂み。"""
    _field_patch(c, True, 24, 30, 0.9)
    for x, y, r in ((18, 18, 7.5), (29, 19, 6.5), (24, 13, 7.0)):
        c.sell(x, y, r, _LEAF, _LEAF2, 1.8)


def _plant_patch(c, plant, spots):
    """茂みと草の升。地面の菱形の上に、奥から手前へ plant を置く。"""
    c.spoly(list(_FIELD), _SOD, _SOD2, 1.6, 1.5)
    for x, y, k in sorted(spots, key=lambda s: s[1]):
        plant(c, x, y, k)


_SOD, _SOD2 = (150, 176, 96), (112, 136, 70)


def _bush(c, x, y, k):
    for dx, dy, r in ((-3.4, 0, 4.2), (3.4, 0.4, 3.8), (0, -3.2, 4.6)):
        c.sell(x + dx * k, y + dy * k, r * k, _LEAF, _LEAF2, 1.5)


def _tuft(c, x, y, k):
    for dx, dy in ((-5, -6), (-2, -10), (1.5, -11), (5, -7)):
        c.line([(x + dx * k * 0.35, y), (x + dx * k, y + dy * k)], 3.6 * k, _LEAF2)
        c.line([(x + dx * k * 0.35, y), (x + dx * k, y + dy * k)], 1.8 * k, _LEAF)


def g_bush(c):
    _plant_patch(c, _bush, ((23, 19, 1.1), (13, 26, 1.0), (33, 25, 1.0), (23, 32, 1.1)))


def g_bush_sparse(c):
    _plant_patch(c, _bush, ((17, 22, 1.0), (31, 30, 1.0)))


def g_grass(c):
    _plant_patch(c, _tuft, ((24, 20, 1.0), (13, 27, 1.0), (35, 27, 1.0), (21, 33, 1.0), (29, 28, 1.0)))


def g_grass_sparse(c):
    _plant_patch(c, _tuft, ((16, 26, 1.0), (31, 31, 1.0)))


def _field_patch_base(c, rise, soil, soil2, stub, stub2, cx=24.0, cy=25.0):
    left, top, right, bottom = _FIELD

    def at(a, b):
        return (left[0] + a * (top[0] - left[0]) + b * (bottom[0] - left[0]),
                left[1] + a * (top[1] - left[1]) + b * (bottom[1] - left[1]))

    c.spoly(list(_FIELD), soil, soil2, 1.6, 1.5)
    for i in range(3):
        t = (i + 0.5) / 3
        for j in range(5):
            a, b = 0.1 + j * 0.17, 0.1 + j * 0.17 + 0.07
            ends = [(a, t), (b, t)] if rise else [(t, a), (t, b)]
            line = [at(*e) for e in ends]
            c.line(line, 4.4, stub2)
            c.line([(x, y - 1.0) for x, y in line], 2.4, stub)


_WHEAT, _WHEAT2 = (214, 182, 104), (160, 128, 66)


def _wheat_ear(c, x, y, k):
    c.line([(x, y), (x, y - 9 * k)], 1.8 * k, _WHEAT2)
    c.sell(x, y - 10 * k, 2.0 * k, _WHEAT, _WHEAT2, 1.0, ry=3.6 * k)


def g_field_wheat(c):
    c.spoly(list(_FIELD), _WHEAT, _WHEAT2, 1.6, 1.5)
    for x, y in ((24, 20), (15, 26), (24, 27), (33, 26), (19, 32), (29, 32), (24, 37)):
        _wheat_ear(c, x, y, 1.0)


def _stubble_patch(c, rise):
    _field_patch_base(c, rise, (168, 138, 96), (122, 98, 68), (206, 180, 120), (146, 118, 74))


def g_stubble_rise(c):
    _stubble_patch(c, True)


def g_stubble_fall(c):
    _stubble_patch(c, False)


def _flower(c, x, y, k):
    _tuft(c, x, y, 0.6 * k)
    c.sell(x, y - 7 * k, 2.4 * k, (244, 240, 226), (176, 170, 150), 1.0)
    c.sell(x + 4 * k, y - 4 * k, 2.0 * k, (236, 196, 70), (170, 130, 40), 1.0)


def g_flowers(c):
    _plant_patch(c, _flower, ((24, 20, 1.0), (14, 27, 1.0), (33, 27, 1.0), (23, 34, 1.0)))


def _reed(c, x, y, k):
    for dx, h in ((-4, 13), (-1, 17), (2.5, 15), (5, 11)):
        c.line([(x + dx * k * 0.4, y), (x + dx * k, y - h * k)], 2.6 * k, _LEAF2)
        c.line([(x + dx * k * 0.4, y), (x + dx * k, y - h * k)], 1.2 * k, _LEAF)
        c.sell(x + dx * k, y - h * k, 1.3 * k, (170, 140, 92), (112, 88, 56), 0.8, ry=3.0 * k)


def g_reed(c):
    _plant_patch(c, _reed, ((24, 22, 1.0), (14, 30, 1.0), (34, 30, 1.0), (24, 36, 1.0)))


def g_reed_sparse(c):
    _plant_patch(c, _reed, ((17, 27, 1.0), (32, 34, 1.0)))


def g_gravel(c):
    """川原の石: 丸い石が寄り集まる。"""
    c.spoly(list(_FIELD), (168, 152, 126), (128, 112, 90), 1.6, 1.5)
    for x, y, r in ((15, 25, 4.6), (25, 20, 4.0), (33, 26, 4.8), (22, 31, 5.0), (30, 35, 3.6), (13, 33, 3.0), (39, 33, 2.8)):
        c.sell(x, y, r, (214, 208, 196), (134, 128, 120), 1.2, ry=r * 0.75)


# ---------------------------------------------------------------- 手で置く古い建物（#1488）

_WOOD, _WOOD2, _ROOF, _ROOF2 = (206, 180, 138), (158, 130, 94), (150, 116, 84), (108, 80, 58)


def g_farmhouse(c):
    """古い農家: 低く長い大屋根と石の煙突。"""
    c.srect(31, 7, 36.5, 17, STN, STN2, 1.4)
    c.srect(8, 25, 40, 40, _WOOD, _WOOD2, 2.0)
    c.srect(21, 30, 28, 40, BRN, BRN2, 1.2)
    for x in (11.5, 32.0):
        c.rect(x, 29, x + 5, 34, BLU2)
    c.spoly([(14, 11), (34, 11), (45, 27), (3, 27)], _ROOF, _ROOF2, 2.0)
    for y in (16.5, 22.0):
        c.line([(13 - (y - 16.5) * 0.7, y), (35 + (y - 16.5) * 0.7, y)], 1.0, _ROOF2)


def g_barn(c):
    """納屋: 切妻の大屋根と右の差し掛け、筋交いの大戸。"""
    c.srect(33, 30, 44, 42, _WOOD2, BRN2, 1.4)
    c.spoly([(31, 21), (47, 30), (46, 33), (31, 28)], STN, STN2, 1.4)
    c.srect(7, 21, 34, 42, _WOOD, _WOOD2, 2.0)
    c.poly([(20.5, 7), (34, 22), (7, 22)], _WOOD)
    c.sline([(3.5, 24), (20.5, 6), (37.5, 24)], 4.6, STN, STN2, 1.4)
    c.srect(13, 28, 28, 42, BRN, BRN2, 1.4)
    for a, b in (((14, 29), (27, 41)), ((27, 29), (14, 41))):
        c.line([a, b], 1.8, _WOOD)
    c.rect(17.5, 16, 23.5, 21.5, INK2)


_ROCK, _ROCK2, _ROCK_LIGHT = (150, 138, 116), (98, 88, 74), (184, 172, 148)


def _rock(c, pts, ridge):
    """角ばった岩 1 個。ridge は上の明るい面の頂点。"""
    c.spoly(pts, _ROCK, _ROCK2, 1.8)
    c.poly(ridge, _ROCK_LIGHT)


def g_rock_boulders(c):
    """転石: 大きい岩に小さい岩が寄り添う。"""
    _rock(c, [(9, 35), (12, 18), (22, 10), (32, 15), (36, 35), (22, 40)], [(14, 19), (22, 13), (30, 17), (21, 23)])
    _rock(c, [(31, 37), (33, 28), (40, 26), (45, 35), (39, 41)], [(34, 29), (39, 28), (42, 33), (36, 33)])


def g_rock_scattered(c):
    """転石（散らばり）: 小ぶりな岩が離れて転がる。"""
    for x, y, k in ((6, 14, 1.0), (27, 9, 0.8), (22, 27, 1.15), (5, 32, 0.6)):
        pts = [(x, y + 11 * k), (x + 3 * k, y + 2 * k), (x + 11 * k, y), (x + 17 * k, y + 7 * k), (x + 13 * k, y + 13 * k)]
        _rock(c, pts, [(x + 4 * k, y + 3 * k), (x + 10 * k, y + 1.5 * k), (x + 13 * k, y + 6 * k), (x + 7 * k, y + 7 * k)])


def g_rock_outcrop(c):
    """露岩: 草の斜面からのぞく横長の岩の面。"""
    c.spoly([(3, 40), (16, 14), (34, 9), (45, 40)], _LEAF, _LEAF2, 1.8)
    _rock(c, [(8, 34), (15, 22), (27, 18), (40, 24), (38, 36), (23, 39)], [(16, 23), (27, 20), (37, 25), (24, 27)])
    c.line([(20, 27), (22, 37)], 1.4, _ROCK2)
    c.line([(31, 27), (30, 36)], 1.4, _ROCK2)


LARGE_SHOULDER_BG = ((96, 146, 84), (56, 98, 56))     # 草の地


def g_large_shoulder(c):
    """大型の路肩を敷く道具（#1632。スクリプトの道具）: 両脇に路肩の付いた誘導路と、足す印。"""
    def band(a, b, col):
        # 右上がりの帯（横 2 : 縦 1）。a・b は帯の上の辺と下の辺の、中心線からの縦の位置
        c.poly([(-6, 39 + a), (54, 9 + a), (54, 9 + b), (-6, 39 + b)], col)

    band(-15, -9, STN)
    band(-9, 9, ip.ASP)
    band(9, 15, STN)
    band(-1.2, 1.2, YEL)
    badge(c, "plus")


ICONS = {
    # 一般の道具（本体の GENERAL_TOOL の番号）
    ("general", 0): ip.query,
    ("general", 1): ip.cross,
    ("general", 2): ip.raise_land,
    ("general", 3): ip.lower_land,
    ("general", 5): g_restore,
    ("general", 6): g_marker,
    ("general", 7): g_clear_reservation,
    ("general", 8): ip.transformer,
    ("general", 9): g_add_city,
    ("general", 11): g_plant,
    ("general", 26): g_link_factory,
    ("general", 28): ip.padlock,
    ("general", 29): g_car,
    ("general", 30): g_forest,
    ("general", 31): g_stop_move,
    ("general", 32): g_stop_public,
    ("general", 33): g_wayobj_remove,
    ("general", 35): ip.buy_house,
    ("general", 40): g_rotate_building,
    ("general", 41): g_stop_merge,
    ("general", 47): g_make_script,
    ("general", 48): g_remove_halt,
    ("general", 51): g_pipette,
    # 1 回押す道具（SIMPLE_TOOL）
    ("simple", 0): g_pause,
    ("simple", 1): g_ff,
    ("simple", 2): g_camera,
    ("simple", 3): g_increase_industry,
    ("simple", 4): g_undo,
    ("simple", 5): g_player,
    ("simple", 6): g_step_year,
    ("simple", 8): zoom(True),
    ("simple", 9): zoom(False),
    ("simple", 10): g_coverage,
    ("simple", 11): g_names,
    ("simple", 12): g_grid,
    ("simple", 13): ip.big_tree,
    ("simple", 14): ip.big_house,
    ("simple", 15): ip.cut_ground,
    ("simple", 16): g_rotate,
    ("simple", 17): g_quit,
    ("simple", 20): g_tooltips,
    ("simple", 33): g_reservation,
    ("simple", 34): g_owner,
    ("simple", 35): g_hide_cursor,
    # 窓を開く道具（DIALOGE_TOOL）
    ("dialog", 0): g_help,
    ("dialog", 1): g_options,
    ("dialog", 2): g_minimap,
    ("dialog", 3): g_lines,
    ("dialog", 4): g_messages,
    ("dialog", 5): ip.coin,
    ("dialog", 6): g_players,
    ("dialog", 7): g_display,
    ("dialog", 8): g_sound,
    ("dialog", 9): g_language,
    ("dialog", 10): g_colors,
    ("dialog", 11): g_jump,
    ("dialog", 12): g_load,
    ("dialog", 13): g_save,
    ("dialog", 14): ip.shelter,
    ("dialog", 15): g_convoys,
    ("dialog", 16): g_towns,
    ("dialog", 17): g_goods,
    ("dialog", 18): g_factory,
    ("dialog", 19): ip.tower,
    ("dialog", 20): g_edit_factory,
    ("dialog", 21): g_edit_attraction,
    ("dialog", 22): g_edit_house,
    ("dialog", 23): g_edit_tree,
    ("dialog", 24): g_enlarge,
    ("dialog", 25): g_label_list,
    ("dialog", 27): ip.gear,
    ("dialog", 28): g_info,
    ("dialog", 30): ip.page,
    ("dialog", 31): g_doc_info,
    ("dialog", 32): g_depot,
    ("dialog", 33): g_vehicles,
    ("dialog", 34): g_script,
    ("dialog", 35): g_edit_bush,
    ("dialog", 36): g_route_search,
    # 36 以降は OTRP 専用（本家 125.0.1 では別の道具）。menuconf.tab に入れたのは 36（#1219）と 37〜40（一覧の段。#611・#626）だけ（docs/config.md の「ツールの番号」）
    ("dialog", 37): shifted(ip.rail, "edit"),
    ("dialog", 38): shifted(ip.mast, "edit", 0, 0),
    ("dialog", 39): shifted(ip.shelter, "edit", -0.2, -1, 0.9),
    ("dialog", 40): shifted(ip.signal, "edit", -1.5, 0, 0.98),
    # ツールバーの行で指定する番号（BarTools）
    ("bar", 0): ip.landform,
    ("bar", 1): ip.rail,
    ("bar", 3): ip.tram,
    ("bar", 4): ip.road,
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
    ("bar", 39): ip.snowflake,
    ("bar", 40): dir_slope(72, "S"),
    ("bar", 41): dir_slope(8, "N"),
    ("bar", 42): dir_slope(24, "W"),
    ("bar", 43): dir_slope(56, "E"),
    ("bar", 44): g_underground,
    ("bar", 45): g_newgame,
    ("bar", 46): shifted(ip.rail, "x"),
    ("bar", 47): shifted(ip.signal, "x", -1.5, 0, 0.98),
    ("bar", 48): ip.ship,
    ("bar", 49): shifted(ip.canal, "x"),
    ("bar", 52): ip.plane,
    ("bar", 53): shifted(ip.runway, "x"),
    ("bar", 56): shifted(ip.monorail, "x", -2.5, -1, 0.9),
    ("bar", 57): ip.monorail,
    ("bar", 58): striped_rail(NARROW, ORG, ORG2, x=True),
    ("bar", 59): striped_rail(NARROW, ORG, ORG2),
    ("bar", 60): striped_rail(WIDE, RED, RED2, x=True),
    ("bar", 61): striped_rail(WIDE, RED, RED2),
    ("bar", 62): g_darker,
    ("bar", 63): g_brighter,
    ("bar", 64): shifted(ip.pylon, "x", -3.5, -1, 0.94),
    ("bar", 65): g_scenery,
    ("bar", 66): g_field_rise,
    ("bar", 67): g_field_fall,
    ("bar", 68): g_farmhouse,
    ("bar", 69): g_field_wheat,
    ("bar", 70): g_stubble_rise,
    ("bar", 71): g_stubble_fall,
    ("bar", 72): g_barn,
    ("bar", 73): g_flowers,
    ("bar", 74): g_reed,
    ("bar", 75): g_reed_sparse,
    ("bar", 76): g_bush,
    ("bar", 77): g_bush_sparse,
    ("bar", 78): g_grass,
    ("bar", 79): g_grass_sparse,
    ("bar", 80): g_rock_boulders,
    ("bar", 81): g_rock_scattered,
    ("bar", 82): g_rock_outcrop,
    ("bar", 83): g_gravel,
}


BG = {      # 地の色を変える絵（撤去は赤、水位は青、気候は見分けやすい色、明るさは 1 回押す道具の橙）
    ("general", 1): REMOVE_BG,
    ("general", 7): REMOVE_BG,
    ("general", 48): REMOVE_BG,
    ("general", 33): REMOVE_BG,   # 架線の撤去も、ほかの撤去と同じ赤
    **{("bar", n): REMOVE_BG for n in (20, 46, 47, 49, 53, 56, 58, 60, 64)},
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
    ("bar", 62): KIND_BG["simple"],
    ("bar", 63): KIND_BG["simple"],
    **{("bar", n): ((92, 130, 112), (54, 86, 74)) for n in range(65, 84)},
}


def large_shoulder_icon():
    return ip.shrink(ip.compose(g_large_shoulder, LARGE_SHOULDER_BG), ICON)


def draw_icon(kind, n):
    """(種類, 番号) のアイコン。絵が無い番号は KeyError（番号だけの絵は作らない）。"""
    return ip.shrink(ip.compose(ICONS[(kind, n)], BG.get((kind, n), KIND_BG[kind])), ICON)
