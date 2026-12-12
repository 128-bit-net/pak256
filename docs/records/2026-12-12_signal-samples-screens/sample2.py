"""#500 2 回目の見本（B = 丸い背板の色灯、C = 腕木式の 6 種と、腕木式の黄の見せ方、年代の案）。MIT License。

1 回目の sample.py の描き方の部分（見本を書き出すより前）を読み込んで使う。合成の見本で、pak には入れない。
使い方: python -X utf8 sample2.py <pak256 の worktree> <出力先>
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "sample.py"), encoding="utf-8") as f:
    src = f.read().split("# 1. 形の 3 案")[0]
# 丸い背板は下へ張り出すので、頭を 0.3m 高くする（上端は約 7.8m）
src = src.replace("    z0 = 2.6\n", "    z0 = 2.9 if shape == \"disc\" else 2.6\n")
exec(compile(src, "sample.py", "exec"))

STATE_LABEL = [("赤", "R"), ("黄", "Y"), ("緑", "G")]


def away(d):
    """腕が線路の反対の側へ出る向き（面の横の座標の符号）。"""
    s = 1 if DIRS["nswe".index(d)][3] else -1
    return -s if axis_of(d) == "EW" else s


def arm(cv, face, d, x0, z, kind, up, length=3.4, width=0.9):
    """(x0, z) を軸にした腕木。kind は R（赤。先は角）、F（黄。魚の尾）、P（黄。先が尖る）。"""
    t_ = away(d)
    a = math.radians(45 if up else 0)
    ex, ez = t_ * math.cos(a), math.sin(a)
    nx, nz = -ez * t_, ex * t_

    def q(s, t):
        return (x0 + s * ex + t * nx, z + s * ez + t * nz)

    h = width / 2
    base = ARM_RED if kind == "R" else ARM_YEL
    body = base if FRONT[d] else WHITE
    band = (WHITE if kind == "R" else CASE) if FRONT[d] else CASE
    if kind == "F":
        pts = [q(0, -h), q(length, -h), q(length - 0.7, 0), q(length, h), q(0, h)]
    elif kind == "P":
        pts = [q(0, -h), q(length - 0.7, -h), q(length, 0), q(length - 0.7, h), q(0, h)]
    else:
        pts = [q(0, -h), q(length, -h), q(length, h), q(0, h)]
    face.poly(cv, pts, body)
    b = length * 0.6
    face.poly(cv, [q(b, -h), q(b + 0.55, -h), q(b + 0.55, h), q(b, h)], band)
    face.disc(cv, x0, z, 0.55, CASE)
    if FRONT[d]:  # 背中は灯りを出さない（色灯の背中と同じく黒）
        face.disc(cv, x0, z, 0.36, LIT["G"] if up else LIT["R" if kind == "R" else "Y"])


def semaphore(cv, d, kind, state, yellow="caution"):
    u, v = pos(d)
    ax = axis_of(d)
    face = Face(u, v, ax, 0.55)
    if kind == "bracket":  # 1 本の柱から 2 本の小柱を出し、腕を 2 本（高い方が本線）
        post(cv, u, v, 3.2)
        t_ = away(d)
        face.poly(cv, [(-1.5, 2.9), (1.5, 2.9), (1.5, 3.3), (-1.5, 3.3)], POST)
        for x, top, main in ((-1.35 * t_, 5.6, True), (1.35 * t_, 4.6, False)):
            face.poly(cv, [(x - 0.2, 3.1), (x + 0.2, 3.1), (x + 0.2, top), (x - 0.2, top)], POST)
            arm(cv, face, d, x, top - 0.55, "R", main and state == "G", length=2.2, width=0.75)
        return
    two = kind in ("pre", "priority")
    post(cv, u, v, 5.6)
    home_up = state == "G" or (state == "Y" and yellow == "caution")
    dist_up = state == "G" or (state == "Y" and yellow == "stop")
    arm(cv, face, d, 0, 4.9, "R", home_up)
    if two:
        arm(cv, face, d, 0, 3.0, "F" if kind == "pre" else "P", dist_up)
    if kind != "block":
        mark(cv, d, kind, 2.5 if two else 4.1, face)


def end_round(cv, d):
    """古い形の選択の終わり: 白い丸板に黒い×。"""
    u, v = pos(d)
    post(cv, u, v, 4.0)
    face = Face(u, v, axis_of(d), 0.55)
    face.disc(cv, 0, 4.9, 1.45, CASE, out=0.02)
    face.disc(cv, 0, 4.9, 1.2, WHITE if FRONT[d] else EDGE, out=0.04)
    if FRONT[d]:
        for s in (1, -1):
            face.poly(cv, [(-0.85 * s, 4.3), (-0.55 * s, 4.05), (0.85 * s, 5.5), (0.55 * s, 5.75)], CASE, out=0.06)


def cell2(d, state, shape, kind, yellow="caution"):
    cv = db.Canvas()
    if kind == "end_old":
        end_round(cv, d)
    elif kind == "end":
        end_of_choose(cv, d)
    elif shape == "semaphore":
        semaphore(cv, d, kind, state, yellow)
    else:
        lamps = "GYR" if kind in ("pre", "priority") else "GR"
        z0, _, face = head_color_light(cv, d, lamps, state, "disc", 0.55, "black")
        mark(cv, d, kind, z0 - 0.45, face)
    return cv.finish()


def kinds_sheet(shape, kinds, title, notes, name):
    def fn(state, kind):
        if state == "Y" and kind not in ("pre", "priority"):
            return Image.new("RGB", (256, 256), db.CLEAR), "n"
        return cell2("n", state, shape, kind), "n"
    grid(title, notes, kinds, STATE_LABEL, fn, name)


BASE = [("閉塞", "block"), ("先行", "pre"), ("優先", "priority"), ("長閉塞", "long"), ("選択（振り分け）", "choose")]
kinds_sheet("disc", BASE + [("選択の終わり", "end")], "案B（丸い背板の色灯）の 6 種の見分け方（n の向き、3 倍）",
            ["先行と優先は 3 灯、ほかは 2 灯。板と箱の目印は案C と同じ物（黄が無い種類の「黄」の欄は空き）"], "r2_4B_kinds.png")
kinds_sheet("semaphore", BASE + [("選択の別案（腕 2 本）", "bracket"), ("選択の終わり", "end_old")],
            "案C（腕木式）の 6 種の見分け方（n の向き、3 倍）",
            ["先行は黄の腕の先が魚の尾、優先は尖った先と白い三角の板。長閉塞と選択の目印は案B と同じ物",
             "腕は線路の反対の側へ出す。水平が止まれ、上が進め"], "r2_4C_kinds.png")

# 向き × 状態（腕の向きを直した形と、色灯の背中）
for shape, key, title in (("semaphore", "C", "案C 腕木式の先行（腕を線路の反対の側へ直した形）"),
                          ("disc", "B", "案B 丸い背板の先行（背中は黒）")):
    grid(title, ["3 倍。s と e は背中が見える"], [("n（面）", "n"), ("w（面）", "w"), ("s（背中）", "s"), ("e（背中）", "e")],
         STATE_LABEL, lambda s, d, shape=shape: (cell2(d, s, shape, "pre"), d), f"r2_1{key}_pre.png")

# 腕木式の黄の見せ方
grid("腕木式の黄の見せ方（先行の信号）", ["案Y1: 赤い腕が上・黄の腕が水平（「注意して進め」の形）。案Y2: 赤い腕が水平・黄の腕が上（「止まれ」が残る形）",
                              "OTRP の先行は黄で停車、優先は黄で進む"],
     [("Y1 n（面）", ("n", "caution")), ("Y1 s（背中）", ("s", "caution")), ("Y2 n（面）", ("n", "stop")), ("Y2 s（背中）", ("s", "stop"))],
     STATE_LABEL, lambda s, c: (cell2(c[0], s, "semaphore", "pre", c[1]), c[0]), "r2_2_yellow.png")

# 選択の終わりの 2 つの形
grid("選択の終わりの標識（灯りなし。3 倍）", ["案C の時代の丸板と、案B の時代の角板"],
     [("丸板 n", ("n", "end_old")), ("丸板 s（背中）", ("s", "end_old")), ("角板 n", ("n", "end")), ("角板 s（背中）", ("s", "end"))],
     [("", None)], lambda _, c: (cell2(c[0], "R", "", c[1]), c[0]), "r2_3_end.png")


# 年代の案
def era():
    W, H = 1100, 500
    out = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(out)
    dr.text((12, 8), "年代の切り替えの案（ゲームの登場年と引退年。実物の年ではない）", font=FB, fill=(20, 20, 20))
    dr.text((12, 42), "引退年より後は新しく建てられない（建てた物は残る）。年代設定が無効の地図では両方が並ぶ", font=F, fill=(60, 60, 60))

    def x(y):
        return 260 + (y - 1900) * 8

    for y in range(1900, 2001, 10):
        dr.line((x(y), 80, x(y), 460), fill=(212, 212, 208))
        dr.text((x(y) - 20, 462), str(y), font=F, fill=(90, 90, 90))
    plans = [("案1（おすすめ）", (1900, 1960), 1950), ("案2", (1900, 1940), 1930), ("案3", (1900, None), 1950)]
    for i, (name, (a, b), c) in enumerate(plans):
        y = 100 + i * 120
        dr.text((12, y + 22), name, font=FB, fill=(160, 40, 30))
        dr.rectangle((x(a), y + 6, x(b or 2000), y + 40), fill=(186, 70, 52))
        dr.text((x(a) + 8, y + 11), f"腕木式 {a}〜{b or '（引退なし）'}", font=F, fill=(255, 255, 255))
        dr.rectangle((x(c), y + 50, x(2000), y + 84), fill=(52, 100, 150))
        dr.text((x(c) + 8, y + 55), f"色灯 {c}〜", font=F, fill=(255, 255, 255))
    dr.line((x(1930), 74, x(1930), 460), fill=(20, 20, 20), width=3)
    dr.text((x(1930) + 6, 72), "開始年 1930（今の設定）", font=F, fill=(20, 20, 20))
    out.save(os.path.join(OUT, "r2_5_era.png"))


era()
print("done")
