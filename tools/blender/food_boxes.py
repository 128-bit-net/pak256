"""加工食品（canned_food）の箱の積み荷（#1607）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `import food_boxes`）。
関数の名前を load にしない（tools/redraw_select.py が、ファイルを読む呼び出しと見て、追えない読み方にする）。
道路の混載のトラック 3 種・雑貨の荷馬車・線路の混載の貨車（標準軌・狭軌・広軌）が共有する。家具の荷と違い、同じ形の小さい箱を格子に並べて積む。
- stack(P, prefix, x0, x1, hw, z0, z1, scale): 荷台の範囲（x0 > x1 = 前・後ろ、±hw、床 z0、上限 z1。モデルの座標）に箱を並べる。上限は超えない。
  scale は親の拡大（道路の車両の SCALE）。箱の大きさは拡大の後の m で決め、どの車両でも同じくらいの px に見せる。
- 箱は明るい木で、両端の桟と側面の赤い札を付ける（札は貨車の側板に少し隠れる。se の向きでは見えにくい。家具との見分けは箱の明るさで付く）。
"""
from common import box, mat
from road_vehicle_parts import lin

SIZE = (1.70, 1.5, 0.95)   # 箱 1 つの大きさの目安（拡大の後の m: 前後・左右・高さ）。水平 1m = 6.86px、高さ 1m = 5.94px。割り切れるように伸び縮みする
GAP = 0.19                 # 箱の間のすき間（拡大の後の m。約 1.3px の暗い線。0.13 だと縮めたときに消える所が出た）
TONES = (0, 1, 0, 2, 1, 0, 2, 0, 1, 2, 0)   # 箱ごとの明るさの並び（乱数を使わない）


def materials(prefix):
    return {
        "pine": [mat(f"{prefix}_food_pine{i}", lin((226, 196, 142), 1.12 * g), rough=0.7, spec=0.3, noise=(7.0, 0.08))
                 for i, g in enumerate((1.0, 0.94, 1.05))],
        "batten": mat(f"{prefix}_food_batten", lin((168, 126, 78), 1.1), rough=0.75),
        "red": mat(f"{prefix}_food_red", lin((196, 44, 36), 1.1), rough=0.6),
        "shade": mat(f"{prefix}_food_shade", (0.045, 0.028, 0.016), rough=0.95),   # すき間の奥の影
    }


def cells(a, b, size, gap, least=1):
    """a〜b を size に近い同じ幅に割り（least 個以上）、すき間を引いた区間の並び"""
    n = max(least, round((b - a) / size))
    w = (b - a) / n
    return [(a + w * i + gap / 2, a + w * (i + 1) - gap / 2) for i in range(n)]


def trim(P, m, t, xa, xb, ya, yb, za, zb, top, sides, e, scale):
    """箱の印: 両端の桟（ふたと側面を一回りする）と、側面の赤い札"""
    sx = scale[0]
    xm, ym, h = (xa + xb) / 2, (ya + yb) / 2, zb - za
    w = 0.17 / sx
    for q, x in enumerate((xa - e / 2, xb - w + e / 2)):
        box(f"fbat{t}{q}", x, x + w, ya - e / 2, yb + e / 2, za + 0.004, zb + (e * 0.8 if top else -0.004), m["batten"], parent=P)
    lw = (xb - xa) * 0.24
    for s in sides:
        y = yb if s > 0 else ya
        box(f"flab{t}{s}", xm - lw, xm + lw, y - e, y + e, za + h * 0.22, za + h * 0.80, m["red"], parent=P)
    lw = (yb - ya) * 0.24
    box(f"flabe{t}", xa - e, xb + e, ym - lw, ym + lw, za + h * 0.22, za + h * 0.80, m["red"], parent=P)


def stack(P, prefix, x0, x1, hw, z0, z1, scale=(1.0, 1.0, 1.0)):
    """箱の格子。後ろの 1 列は 1 段低い（積み終わりの段。1 つの塊に見せない）"""
    m = materials(prefix)
    sx, sy, sz = scale
    dx, dy, dz = SIZE
    gap = GAP
    xs = cells(x1, x0, dx / sx, gap / sx)
    ys = cells(-hw, hw, dy / sy, gap / sy, least=2)
    n = max(2, round((z1 - z0) * sz / dz))
    h, gz = (z1 - z0) / n, 0.13 / sz
    e = 0.012       # 帯を箱の面から出す量（同じ平面で重ねない）
    for i, (xa, xb) in enumerate(xs):
        tiers = n - 1 if i < 1 else n
        ax, ay = 0.16 / sx, 0.16 / sy
        box(f"fcore{i}", xa - gap / sx / 2 + (ax if i == 0 else -0.001 * i), xb + gap / sx / 2 - (ax if i == len(xs) - 1 else 0.0),
            -hw + ay, hw - ay, z0, z0 + h * tiers - 0.16 / sz, m["shade"], parent=P)
        for j, (ya, yb) in enumerate(ys):
            for k in range(tiers):
                za, zb = z0 + h * k, z0 + h * (k + 1) - (gz if k < tiers - 1 else e)
                t = f"{i}{j}{k}"
                top, sides = k == tiers - 1, [s for s, on in ((-1, j == 0), (1, j == len(ys) - 1)) if on]
                box(f"fbox{t}", xa, xb, ya, yb, za, zb, m["pine"][TONES[(i * 3 + j * 5 + k * 7) % len(TONES)]], bevel=0.015, parent=P)
                trim(P, m, t, xa, xb, ya, yb, za, zb, top, sides, e, scale)
