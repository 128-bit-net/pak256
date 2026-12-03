"""軌間の割り当て（#360）の案ごとの見本を描く。MIT License。

線路の決まり（#325 の案 C。site/spec/rail.md）と同じ描き方・向き（東西の直線）・倍率で、軌間の違う線路を並べ、
案で重ねられる組（3 線軌条・4 線軌条）を描く。線路は平らな色の仮で、本番の絵ではない。
描く道具は #325 の記録の compose.py（Canvas・band・色）をそのまま使う。

軌間は、実物の値に車両と同じ幅の倍率 1.40 を掛けた物（標準軌は線路の決まりの 1.5m）。狭軌と広軌の実物の値は見本のための値。
重ねは、片側のレールを共用する形（3 線軌条）。本体はどちらの軌間の車両もタイルの中心を走らせるので、
共用すると、細い方の軌間の中心が線路の中心からずれる（標準軌と狭軌で 0.22m ≒ 1.0px、標準軌と広軌で 0.31m ≒ 1.5px。等倍）。

使い方（Pillow と meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-04_gauge-screens/compose.py
書き出す物（このスクリプトと同じフォルダ）: sample_A.png・sample_B.png・gauges.png
"""
import importlib.util
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location(
    "rail325", os.path.join(ROOT, "docs", "records", "2026-12-03_rail-spec-screens", "compose.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

W = 1.40  # 幅の倍率（車両と同じ）
# 軌間（m、実物）。標準軌は線路の決まりのとおり 1067mm から描く。狭軌・広軌は見本のための値
GAUGES = {
    "narrow": dict(real=762, label="狭軌 762mm"),
    "std": dict(real=1067, label="標準軌（1067〜1435mm を 1 種で）"),
    "broad": dict(real=1520, label="広軌 1520mm"),
}
for k, v in GAUGES.items():
    v["g"] = v["real"] / 1000 * W
RAIL_W = 0.1
COL = {"narrow": (40, 70, 200), "std": R.RAIL, "broad": (170, 40, 40)}  # 見分けるための色（仮）。標準軌は線路の決まりの見本の色
FONT, FONT_B = R.F, R.FB


def track_bed(cv, half_gauge, x0, x1):
    """道床・まくらぎ（線路の決まりの比のまま、軌間の広さに合わせて広げる）。"""
    k = max(1.0, half_gauge / 0.75)
    cv.poly(R.band(x0, x1, -2.4 * k, 2.4 * k), R.BALLAST, -0.6)
    cv.poly(R.band(x0, x1, -1.8 * k, 1.8 * k), R.BALLAST_TOP, -0.25)
    n = int(round((x1 - x0) * 16))
    for i in range(n):
        a = x0 + (i + 0.3) / 16
        cv.poly(R.band(a, a + 0.024, -1.4 * k, 1.4 * k), R.SLEEPER, -0.2)


def rail(cv, u, x0, x1, col):
    """レール 1 本。幅 0.1m は等倍で 0.5px に満たないので、1px の線で描く（ゲームの道の絵と同じ見え方）。"""
    cv.d.line([cv.pt(x0, R.m2t(u)), cv.pt(x1, R.m2t(u))], fill=col, width=1)


def draw_single(cv, key, x0, x1):
    g = GAUGES[key]["g"] / 2
    track_bed(cv, g, x0, x1)
    for s in (-1, 1):
        rail(cv, s * g, x0, x1, COL[key])


def draw_shared(cv, keys, x0, x1):
    """keys の軌間を、南の側（手前）のレールを共用して重ねる。広い方を線路の中心に置く。"""
    ks = sorted(keys, key=lambda k: -GAUGES[k]["g"])
    wide = GAUGES[ks[0]]["g"] / 2
    track_bed(cv, wide, x0, x1)
    south = wide  # 共用するレール（南）
    drawn = set()
    for k in ks:
        g = GAUGES[k]["g"]
        for u in (south - g, south):
            if round(u, 3) in drawn:
                continue
            drawn.add(round(u, 3))
            rail(cv, u, x0, x1, R.RAIL if u == south else COL[k])


def draw_four(cv, keys, x0, x1):
    """4 線軌条（共用しない。どちらも線路の中心に置く）。"""
    ks = sorted(keys, key=lambda k: -GAUGES[k]["g"])
    track_bed(cv, GAUGES[ks[0]]["g"] / 2, x0, x1)
    for k in ks:
        for s in (-1, 1):
            rail(cv, s * GAUGES[k]["g"] / 2, x0, x1, COL[k])


def strip(label, fn):
    """東西の直線 1 本を、線路の決まりの駅の見本（rail-station.png）と同じ所・倍率（2 倍）で切り抜いた帯。"""
    cv = R.Canvas(1150, 560, 300, 320)
    x0, x1 = -1.5, 4.5
    for tx in range(-1, 5):
        for ty in (-1, 0, 1):
            cv.poly([(tx - .5, ty - .5), (tx + .5, ty - .5), (tx + .5, ty + .5), (tx - .5, ty + .5)], R.GRASS)
    fn(cv, x0, x1)
    cx, cy = 300 + 128 * 1.7, 320 + 64 * 1.7  # rail-station.png と同じ横の位置
    z = cv.im.crop((int(cx - 287), int(cy - 75), int(cx + 287), int(cy + 75))).resize((1148, 300), Image.NEAREST)
    # 等倍の絵を 8 倍に拡大した小窓（タイル 3 の中ほど、64x24px）
    px, py = cv.pt(3.0, 0)
    ins = cv.im.crop((int(px - 32), int(py - 12), int(px + 32), int(py + 12))).resize((512, 192), Image.NEAREST)
    z.paste(ins.convert("RGBA"), (1148 - 520, 100))
    d = ImageDraw.Draw(z)
    d.rectangle([1148 - 521, 99, 1148 - 7, 292], outline=(0, 0, 0))
    d.text((1148 - 516, 70), "等倍の絵の 8 倍（タイル 1 つ分の中ほど）", font=R.FS, fill=(0, 0, 0))
    d.rectangle([0, 0, 1148, 34], fill=(255, 255, 255))
    d.text((10, 6), label, font=FONT, fill=(0, 0, 0))
    return z


def stack(panels, title):
    Wd = max(p.width for p in panels)
    Hh = sum(p.height for p in panels) + 50
    out = Image.new("RGBA", (Wd, Hh), (255, 255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((12, 10), title, font=FONT_B, fill=(0, 0, 0))
    y = 50
    for p in panels:
        out.alpha_composite(p.convert("RGBA"), (0, y))
        d.line([(0, y), (Wd, y)], fill=(200, 200, 200))
        y += p.height
    return out.convert("RGB")


def singles():
    return [strip(GAUGES[k]["label"] + f"（軌間 {GAUGES[k]['g']:.2f}m）", lambda cv, a, b, k=k: draw_single(cv, k, a, b))
            for k in ("narrow", "std", "broad")]


def sheet_gauges():
    return stack(singles(), "軌間の見分け（2 倍の拡大。狭軌・広軌の実物の値は見本のための値）")


def sheet_A():
    rows = [
        strip("標準軌（track）の 1 本（線路の決まり）", lambda cv, a, b: draw_single(cv, "std", a, b)),
        strip("標準軌（track）＋狭軌（narrowgauge）の 3 線軌条", lambda cv, a, b: draw_shared(cv, ["std", "narrow"], a, b)),
        strip("標準軌（track）＋広軌（narrowgauge）の 3 線軌条", lambda cv, a, b: draw_shared(cv, ["std", "broad"], a, b)),
    ]
    return stack(rows, "案 A: narrowgauge を特殊軌間に。重ねられるのは標準軌との組だけ")


def sheet_B():
    rows = [
        strip("標準軌（track）の 1 本（線路の決まり）", lambda cv, a, b: draw_single(cv, "std", a, b)),
        strip("標準軌（track）＋狭軌（narrowgauge）の 3 線軌条", lambda cv, a, b: draw_shared(cv, ["std", "narrow"], a, b)),
        strip("標準軌（track）＋広軌（maglev）の 3 線軌条", lambda cv, a, b: draw_shared(cv, ["std", "broad"], a, b)),
        strip("狭軌（narrowgauge）＋広軌（maglev）の 3 線軌条（片方を路面軌道の扱いにしたときだけ）",
              lambda cv, a, b: draw_shared(cv, ["broad", "narrow"], a, b)),
    ]
    return stack(rows, "案 B: maglev を広軌に。3 つを 1 タイルには重ねられない")


if __name__ == "__main__":
    sheet_gauges().save(os.path.join(HERE, "gauges.png"))
    sheet_A().save(os.path.join(HERE, "sample_A.png"))
    sheet_B().save(os.path.join(HERE, "sample_B.png"))
    print("ok")
