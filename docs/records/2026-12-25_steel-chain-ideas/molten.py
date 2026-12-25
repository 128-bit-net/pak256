"""溶けた鉄の灯り（#1171 の案）。Blender の中（材質の印）と外（合成）の両方が読む。MIT License。

本体の光る色にオレンジは無い。昼も夜も赤い FF211D を back の不透明な画素に置き、その上の front に、昼も夜も黄色い FFFF53 を
半透明で重ねると、昼も夜も同じオレンジに見える（255, 100〜208, 40〜68）。芯を濃く、縁を薄くすると、縁へ赤く落ちる。
まわりの照り返し（ember）は、FF211D を薄く重ね、昼はほかの灯りと同じ打ち消し（lights.compensate）で消す。
tools/lights.py は変えず、この案の中だけで灯りの表に 2 つ足す。本番では LIGHTS に足す。
"""
import lights

for _name, _spec in (("molten", ((0xFFFF53,), 190, "over", False)), ("ember", ((0xFF211D,), 79, "over", False))):
    lights.LIGHTS.setdefault(_name, _spec)
lights.NAMES = tuple(lights.LIGHTS)

RED = (0xFF, 0x21, 0x1D)
YELLOW = (0xFF, 0xFF, 0x53)
CORE, EDGE = 190, 110       # 芯と縁の α（どちらも本体の速い経路を通らない段）


def split(mask, ss):
    """マスクから溶けた鉄の画素の集まりを抜き出し、(残りのマスク, {(x, y)}) を返す"""
    v = lights.value("molten")
    src = mask.load()
    out = mask.copy()
    dst = out.load()
    cells = set()
    box = mask.getbbox() or (0, 0, 0, 0)
    for y in range(box[1] // ss, (box[3] + ss - 1) // ss):
        for x in range(box[0] // ss, (box[2] + ss - 1) // ss):
            pts = [(x * ss + i, y * ss + j) for j in range(ss) for i in range(ss)]
            n = sum(src[p] == v for p in pts)
            if n * 2 > ss * ss:
                cells.add((x, y))
            if n:
                for p in pts:
                    if src[p] == v or n * 2 > ss * ss:
                        dst[p] = 0
    return out, cells


def pour(back, front, cells):
    """溶けた鉄の画素を、back は赤、front は半透明の黄にする（RGBA を書き換える）"""
    bp, fp = back.load(), front.load()
    for x, y in cells:
        if not bp[x, y][3]:
            continue
        inner = all((x + dx, y + dy) in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        bp[x, y] = RED + (255,)
        fp[x, y] = YELLOW + (CORE if inner else EDGE,)
