"""2x2 タイルの産業のシートで、敷地の手前の 2 辺の 1 画素おきに空く画素を塞ぐ（#1332）。MIT License。Pillow だけ。

空けたままだと、手前に歩道が接すると、下の地面の草が緑の点線で見える。塗るのは、透明で、すぐ上と横の 1 画素が両方とも絵のある画素だけで、
塗る色はすぐ上の画素の色。ほかの画素は変えない。今の家具店・家具工場の描く手順が、書き出す前に呼ぶ
（古い家具店の render_furniture_store_b.py は、灯りを置く前の絵に同じ塗り方を掛ける）。
"""
import cells

CELL = 256
N = 2


def fill_sheet_edge(sheet, site_origin, seasons=2):
    """シート sheet（上から夏の back の 2 行、雪の back の 2 行。RGBA）を書き換える。塗った画素の (シートの x, y) の並びを返す。"""
    width = CELL * N
    px = sheet.load()
    filled = []
    for season in range(seasons):
        top = season * CELL * N
        windows = {(tx, ty): cells.window(tx, ty, N, N, site_origin) for tx in range(N) for ty in range(N)}

        def locate(at):
            """敷地の全体の絵の画素 at を持つシートの画素（どのタイルも持たなければ None）。"""
            for (tx, ty), (wx, wy) in windows.items():
                q = (at[0] - wx, at[1] - wy)
                if 0 <= q[0] < CELL and 0 <= q[1] < CELL:
                    where = (tx * CELL + q[0], top + ty * CELL + q[1])
                    if px[where][3]:
                        return (tx, ty), q, where
            return None

        for x in range(width):
            at = (site_origin[0] - width // 2 + x, site_origin[1] + min(x, width - 1 - x) // 2)
            if locate(at):
                continue
            up = locate((at[0], at[1] - 1))
            side = locate((site_origin[0] - width // 2 + (x ^ 1), at[1]))
            if up is None or side is None or up[1][1] >= CELL - 1:
                continue
            (tx, ty), (qx, qy), where = up
            below = (tx * CELL + qx, top + ty * CELL + qy + 1)
            px[below] = px[where]
            filled.append(below)
    return filled
