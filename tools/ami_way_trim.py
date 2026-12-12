"""地上の線路の曲がり・T 字・十字の角から、道床のはみ出しを消す（pak256 #506）。MIT License。

AMI の描き分けは曲がりと斜めが同じコマで、画面の縦向きの斜めの側面の先が、つながる直線の帯の外に点になって出る。
- 曲がり: 斜めのコマ（2 行目の 0〜3 列）の写しから、つながる 2 辺のそれぞれで、直線の帯の外側（曲がる向きの反対）の画素を消し、
  曲がりのコマ（2 行目の 5〜8 列。dat の image[sw] などが指す。ami_way_hooks.corner_cells）に置く。diagonal[...] のコマは変えない。
- T 字・十字（3 行目の 5〜9 列）: 直線と、上の曲がりを重ねた形の外の画素を消し、奥の角に重なる側面の色を置きかえる。
- 斜めの線路が隣に来る辺では、その辺に続く斜めのコマ（辺ごとに 1 通り）に覆われない画素は消さない（消すと地面の色の切れ込みになる）。
雪は 4 行下。辺の中点などの座標は AMI の 256 版のセル（512px、タイルの中心が (256, 253)）のもの。
残るもの: 直線が画面の上側から斜めに入る最初の 1 升の点と、曲がりの下端で隣の直線の画素が作る点（判断 337）。
"""
from PIL import Image

CELL = 512
CLEAR = (231, 255, 255)  # makeobj の透明の色
SEASON_ROWS = (0, 4)  # 夏と雪
# タイルの中心から見た辺の中点
MID = {"w": (192, 221), "n": (320, 221), "s": (192, 285), "e": (320, 285)}
# 隣のタイルのセルの原点の、このセルから見た位置
OFFSET = {"w": (-128, -64), "n": (128, -64), "s": (-128, 64), "e": (128, 64)}
# 辺につながる直線: (そのコマの (行, 列), 線の両端の辺)
STRAIGHT = {"w": ((0, 3), "we"), "e": ((0, 3), "we"), "n": ((0, 2), "ns"), "s": ((0, 2), "ns")}
# 曲がりの名前: (斜めのコマの列, 曲がりのコマの列, 逆向きの曲がりの斜めのコマの列)
CORNERS = {"sw": (0, 5, 2), "nw": (1, 6, 3), "ne": (2, 7, 0), "se": (3, 8, 1)}
# T 字・十字の名前（つながる辺）: (コマの (行, 列), 重ねる直線, 重ねる曲がり)
JUNCTIONS = {"nse": ((3, 5), ("ns",), ("ne", "se")), "new": ((3, 6), ("we",), ("nw", "ne")),
             "nsw": ((3, 7), ("ns",), ("nw", "sw")), "sew": ((3, 8), ("we",), ("sw", "se")),
             "nsew": ((3, 9), ("ns", "we"), ("sw", "nw", "ne", "se"))}
LINE_CELL = {"ns": (0, 2), "we": (0, 3)}
JUNCTION_NEIGHBOR = {"w": 2, "n": 0, "e": 1, "s": 1}  # T 字・十字の辺: その辺の隣になりうる斜めのコマの列
# 奥の角で側面の色が重なる所: (重なる曲がり, 左端の x, その辺の直線)。y は BACK_ROWS、幅は 4px
BACK_CORNERS = (("sw", 204, "we"), ("ne", 304, "ns"))
BACK_ROWS = range(210, 220)


def _side(line, x, y):
    """(x, y) が、line の両端の辺の中点を結ぶ線のどちら側か（符号）。"""
    a, b = MID[line[0]], MID[line[1]]
    return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])


def _cell(sheet, row, col):
    return sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))


def _keep_joins(px, orig, neighbors, diagonals):
    """消した画素のうち、隣の斜めのコマに覆われないものを戻す。neighbors は {辺: 斜めのコマの列}。"""
    for edge, col in neighbors.items():
        ox, oy = OFFSET[edge]
        mx, my = MID[edge]
        for y in range(my - 24, my + 25):
            for x in range(mx - 32, mx + 33):
                if px[x, y] == CLEAR and orig[x, y] != CLEAR:
                    a, b = x - ox, y - oy
                    if not (0 <= a < CELL and 0 <= b < CELL) or diagonals[col][a, b] == CLEAR:
                        px[x, y] = orig[x, y]


def trim(sheet):
    """RGB の線路のシートを書き換える。"""
    for season in SEASON_ROWS:
        diagonals = [_cell(sheet, 2 + season, col).load() for col in range(4)]
        lines = {name: _cell(sheet, row + season, col).load() for name, (row, col) in LINE_CELL.items()}
        corners = {}
        for name, (diag_col, corner_col, reverse_col) in CORNERS.items():
            cell = _cell(sheet, 2 + season, diag_col)
            px = cell.load()
            for edge in name:
                other = name.replace(edge, "")
                (row, col), line = STRAIGHT[edge]
                strip = _cell(sheet, row + season, col).load()
                turn = _side(line, *MID[other])
                for y in range(CELL):
                    for x in range(CELL):
                        if px[x, y] != CLEAR and strip[x, y] == CLEAR and _side(line, x + 0.5, y + 0.5) * turn < 0:
                            px[x, y] = CLEAR
            _keep_joins(px, diagonals[diag_col], {edge: reverse_col for edge in name}, diagonals)
            sheet.paste(cell, (corner_col * CELL, (2 + season) * CELL))
            corners[name] = px
        for name, ((row, col), straight, turns) in JUNCTIONS.items():
            cell = _cell(sheet, row + season, col)
            orig = cell.copy().load()
            px = cell.load()
            masks = [lines[k] for k in straight] + [corners[k] for k in turns]
            for y in range(CELL):
                for x in range(CELL):
                    if px[x, y] != CLEAR and all(m[x, y] == CLEAR for m in masks):
                        px[x, y] = CLEAR
            for piece, x0, line in BACK_CORNERS:
                if piece not in turns:
                    continue
                # 上に重ならないコマ（北西の曲がりがあればそれ、無ければ直線）の画素にする
                source = corners["nw"] if "nw" in turns else lines[line]
                for y in BACK_ROWS:
                    for x in range(x0, x0 + 4):
                        px[x, y] = source[x, y]
            _keep_joins(px, orig, {edge: JUNCTION_NEIGHBOR[edge] for edge in name}, diagonals)
            sheet.paste(cell, (col * CELL, (row + season) * CELL))


def trim_file(path):
    with Image.open(path) as im:
        sheet = im.convert("RGB")
    trim(sheet)
    sheet.save(path)
