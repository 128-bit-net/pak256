"""高架・橋・トンネル・坂の規格の案（#326）の見本を描く。MIT License。

道の断面（道に直交する向きに切った面。左が奥、右が手前）に、高架の床・桁・柱、橋の柱、トンネルの口と、
その上と下を通る車両・架線・信号・歩行者の外形を、案の数値（m）で描く。平らな色で描いた仮の絵で、本番の絵ではない
（本番は AMI の Blender の道具で描く。判断 68）。線路は #325 の決まり（案 C）、道路は #324 の決まり（案 B）。
案 A の数値は AMI の道具の定数（コミット f55435f の wall_parts.py など）を m にした物。

使い方（Pillow と、Windows の書体 meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-03_elevated-spec-screens/compose.py

書き出す物（このスクリプトと同じフォルダ）:
    section_A.png・section_B.png・section_C.png   案ごとの断面（線路の高架・道路の高架・トンネルの口）
    site/public/spec/elevated-section.png   決まった案 B の断面（サイトの「高架・橋・トンネル・坂」）。
        線路の床は、後で決まった高さ（レールの頭 10.78・床の上面 10.18。#330）で描く
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "meiryo.ttc"
FB = ImageFont.truetype(FONT, 22)
F = ImageFont.truetype(FONT, 15)
FS = ImageFont.truetype(FONT, 13)

TILE_M = 26.4
AMI_U = TILE_M / 10  # AMI の 1 単位 = 2.64m
STEP = 5.39  # 本体の高さ 1 段（32px。1m ≒ 5.94px）
DECK = 2 * STEP  # 高架・橋の床の上面（道の高さ）= 地面 + 2 段（way_height_clearance = 2）
S = 18  # 1m の px（見本の縮尺）

# 色（仮）
GROUND = (120, 146, 90)
EARTH = (150, 128, 96)
CONC = (176, 172, 164)
CONC_D = (140, 136, 128)
STEEL = (88, 110, 150)
ASPHALT = (62, 64, 68)
SIDEWALK = (160, 160, 156)
BALLAST = (128, 124, 118)
RAIL = (52, 44, 40)
POLE = (70, 74, 80)
WIRE = (30, 30, 30)
VEH = (200, 60, 50)
PED = (60, 120, 200)
SIG = (232, 40, 36)
DIM = (110, 110, 110)

# ------------------------------------------------------------------ 決まっている物（#324・#325。m）
RAIL_BED = (1.8, 2.4, 0.25, 0.6)  # 道床の上面・底の半幅、上面・底の深さ
GAUGE = 1.5
CAT_POLE, CAT_TOP, CAT_WIRE, CAT_MESS = 3.3, 7.0, 6.0, 6.6  # 線路の架線（奥の側）: 柱・柱の上端・トロリ線・ちょう架線
TRAM_POLE = 9.4  # 路面軌道の架線の柱（道路の中心から）
DMU = (1.95, 4.3)  # 気動車の半幅・高さ
BUS = (1.55, 4.2)  # バスの半幅・高さ
TRUCK_H = 5.0  # 石炭のトラックの高さ（道路の車両で一番高い）
ROAD_PAVE, CURB = 8.8, 9.0  # 舗装・縁石の外（街の道路）
PED_LANE = (10.7, 12.0)  # 歩行者の通る所（#324 で測った。道路の中心から）
# 信号（#325）: 奥・手前の位置、柱の半幅（0.03 タイル）、頭の半幅（0.07 タイル）、柱の上端・頭の上端
SIGNAL = ((0.5 - 0.30) * TILE_M, (0.68 - 0.5) * TILE_M, 0.03 * TILE_M, 0.07 * TILE_M, (5.0, 6.6))
LANE = 3.3  # 車線の中心（道路の中心から。左側通行の手前の車線を描く）

# ------------------------------------------------------------------ 案（m。道の中心から片側。高さは地面から）
# deck: 床の上面の半幅（線路・道路）。slab / girder: 床の板・桁の厚み。girder_w: 桁の半幅
# parapet: 床の端の立ち上がり（内側までの距離・厚み・高さ）。pier_*: 高架の柱（別の物）。
#   pier_col: 柱の半幅（道に直交）。pier_cap: 柱の頭の梁（半幅・厚み）。無ければ柱が桁まで届く
# bridge_col: 橋の柱（本体が 1 段ごとに積む 1 段分の絵）の半幅。elevated: 高架の道を作るか
# bore: トンネルの穴（半幅・高さ）。portal: 口の面の半幅の足し（穴の外）
OPTIONS = {
    "A": dict(
        title="案 A: AMI のまま（厚い壁つきの床・大きな柱）",
        elevated=True,
        rail=dict(deck=5.68 + 0.58, slab=0.92, girder=0.66, girder_w=5.68 + 0.58 - 0.45 * AMI_U,
                  parapet=(5.68, 0.58, 3.17), pier_col=10.1 / 2, pier_cap=None, pole=5.68 + 0.29, pole_on_wall=True),
        road=dict(deck=12.0 + 1.06, slab=0.92, girder=0.66, girder_w=12.0 + 1.06 - 0.45 * AMI_U,
                  parapet=(12.0, 1.06, 2.90), pier_col=24.0 / 2, pier_cap=None),
        bridge_col=None,
        rail_bore=(17.95 / 2, 9.19), road_bore=(23.5 / 2, 9.19), portal=1.0,
    ),
    "B": dict(
        title="案 B: 道の幅に合わせた床・細い柱は別の物（決定）",
        elevated=True,
        # 桁の半幅と梁は 2026-12-10 の決定（#434、判断 187）の値: 床の半幅 − AMI の内寄せ 1.2（旧い見本は 4.0・10.0）
    # 梁の厚み 1.2 は 2026-12-10 の決定（#435、判断 200。道路の旧い見本は 1.3）
        rail=dict(deck=6.6, slab=0.4, girder=1.2, girder_w=5.4, parapet=(6.3, 0.3, 1.1),
                  pier_col=1.2, pier_cap=(5.4, 1.2), pole=CAT_POLE, pole_on_wall=False),
        road=dict(deck=12.3, slab=0.4, girder=1.2, girder_w=11.1, parapet=(12.0, 0.3, 1.1),
                  pier_col=1.6, pier_cap=(11.1, 1.2)),
        bridge_col=(1.2, 1.6),
        rail_bore=(4.5, 8.0), road_bore=(12.3, 8.0), portal=1.5,
    ),
    "C": dict(
        title="案 C: 高架の道を作らず橋だけ（柱は本体が置く）",
        elevated=False,
        rail=dict(deck=6.6, slab=0.4, girder=1.2, girder_w=4.0, parapet=(6.3, 0.3, 1.1),
                  pier_col=1.2, pier_cap=None, pole=CAT_POLE, pole_on_wall=False),
        road=dict(deck=12.3, slab=0.4, girder=1.2, girder_w=10.0, parapet=(12.0, 0.3, 1.1),
                  pier_col=1.6, pier_cap=None),
        bridge_col=(1.2, 1.6),
        rail_bore=(4.5, 8.0), road_bore=(12.3, 8.0), portal=1.5,
    ),
}


class Panel:
    """断面の 1 枚。X(m) は道の中心から、Y(m) は地面から。"""

    def __init__(self, title, half_w=15.0, top=18.0, below=2.5):
        self.w, self.h = int(2 * half_w * S + 40), int((top + below) * S + 70)
        self.im = Image.new("RGB", (self.w, self.h), (255, 255, 255))
        self.d = ImageDraw.Draw(self.im)
        self.cx, self.gy = self.w // 2, int(top * S + 44)
        self.half_w = half_w
        self.d.text((10, 8), title, font=F, fill=(0, 0, 0))

    def X(self, m):
        return self.cx + m * S

    def Y(self, z):
        return self.gy - z * S

    def rect(self, u0, u1, z0, z1, fill, outline=None):
        self.d.rectangle([self.X(min(u0, u1)), self.Y(max(z0, z1)), self.X(max(u0, u1)), self.Y(min(z0, z1))],
                         fill=fill, outline=outline)

    def text(self, u, z, s, col=(0, 0, 0), font=FS):
        self.d.text((self.X(u), self.Y(z)), s, font=font, fill=col)

    def hline(self, z, s, col=DIM, dash=True, left=False, high=False):  # high: 字を人の頭より上に置く
        x0, x1 = self.X(-self.half_w) + 4, self.X(self.half_w) - 4
        if dash:
            x = x0
            while x < x1:
                self.d.line([(x, self.Y(z)), (min(x + 8, x1), self.Y(z))], fill=col)
                x += 14
        else:
            self.d.line([(x0, self.Y(z)), (x1, self.Y(z))], fill=col)
        tx = x0 + 4 if left else x1 - 4 - self.d.textlength(s, font=FS)
        self.d.text((tx, self.Y(z) + (-58 if high else -16)), s, font=FS, fill=col)

    def ground(self, z=0.0):
        self.rect(-self.half_w, self.half_w, z - 2.0, z, EARTH)
        self.rect(-self.half_w, self.half_w, z - 0.15, z, GROUND)


def draw_track(p, z, pole=CAT_POLE, pole_base=None):
    """線路（#325 の決まり）と奥の側の架線を高さ z に描く。"""
    bt, bf, dt, df = RAIL_BED
    p.d.polygon([(p.X(-bf), p.Y(z - df)), (p.X(bf), p.Y(z - df)), (p.X(bt), p.Y(z - dt)), (p.X(-bt), p.Y(z - dt))],
                fill=BALLAST)
    for s in (-1, 1):
        p.rect(s * GAUGE / 2 - 0.08, s * GAUGE / 2 + 0.08, z - dt, z, RAIL)
    # 気動車
    p.d.rectangle([p.X(-DMU[0]), p.Y(z + DMU[1]), p.X(DMU[0]), p.Y(z)], outline=VEH, width=2)
    # 架線（奥の側の柱・腕・線）
    base = z - dt if pole_base is None else pole_base
    p.d.line([(p.X(-pole), p.Y(base)), (p.X(-pole), p.Y(z + CAT_TOP))], fill=POLE, width=4)
    p.d.line([(p.X(-pole), p.Y(z + CAT_TOP - 0.15)), (p.X(0.4), p.Y(z + CAT_TOP - 0.15))], fill=POLE, width=3)
    p.d.ellipse([p.X(0) - 3, p.Y(z + CAT_WIRE) - 3, p.X(0) + 3, p.Y(z + CAT_WIRE) + 3], fill=WIRE)
    p.d.ellipse([p.X(0) - 3, p.Y(z + CAT_MESS) - 3, p.X(0) + 3, p.Y(z + CAT_MESS) + 3], fill=WIRE)


def draw_signals(p, z):
    far, near, post, head, (h0, h1) = SIGNAL
    for u in (-far, near):
        p.rect(u - post, u + post, z, z + h0, (84, 88, 96))
        p.rect(u - head, u + head, z + h0, z + h1, SIG)


def draw_road(p, z, sidewalk_on_deck=False):
    """道路（#324 の決まり。街の道路）と、バス・路面電車の架線・歩行者を高さ z に描く。"""
    p.rect(-ROAD_PAVE, ROAD_PAVE, z - 0.2, z, ASPHALT)
    for s in (-1, 1):
        p.rect(s * ROAD_PAVE, s * CURB, z - 0.2, z + 0.15, SIDEWALK)
        if sidewalk_on_deck:
            p.rect(s * CURB, s * PED_LANE[1], z - 0.2, z + 0.15, SIDEWALK)
    # バス（手前の車線）・トラックの高さ
    p.d.rectangle([p.X(LANE - BUS[0]), p.Y(z + BUS[1]), p.X(LANE + BUS[0]), p.Y(z)], outline=VEH, width=2)
    p.d.rectangle([p.X(-LANE - BUS[0]), p.Y(z + TRUCK_H), p.X(-LANE + BUS[0]), p.Y(z)], outline=VEH, width=1)
    # 路面軌道の架線（奥の側の柱 9.4。線 6.0・6.6）
    p.d.line([(p.X(-TRAM_POLE), p.Y(z)), (p.X(-TRAM_POLE), p.Y(z + CAT_TOP))], fill=POLE, width=4)
    p.d.line([(p.X(-TRAM_POLE), p.Y(z + CAT_TOP - 0.15)), (p.X(0.4), p.Y(z + CAT_TOP - 0.15))], fill=POLE, width=3)
    for wz in (CAT_WIRE, CAT_MESS):
        p.d.ellipse([p.X(0) - 3, p.Y(z + wz) - 3, p.X(0) + 3, p.Y(z + wz) + 3], fill=WIRE)
    # 歩行者（両側）
    for s in (-1, 1):
        u = s * sum(PED_LANE) / 2
        p.d.ellipse([p.X(u) - 4, p.Y(z + 1.75) - 4, p.X(u) + 4, p.Y(z + 1.75) + 4], fill=PED)
        p.d.line([(p.X(u), p.Y(z + 1.6)), (p.X(u), p.Y(z))], fill=PED, width=3)


def draw_deck(p, d, z, mat=CONC):
    """床の板・桁・端の立ち上がり（床の上面 = z）。"""
    p.rect(-d["deck"], d["deck"], z - d["slab"], z, mat)
    p.rect(-d["girder_w"], d["girder_w"], z - d["slab"] - d["girder"], z - d["slab"], CONC_D if mat == CONC else STEEL)
    pu, pt, ph = d["parapet"]
    for s in (-1, 1):
        p.rect(s * pu, s * (pu + pt), z, z + ph, mat)


def draw_pier(p, d, z_bottom):
    """高架の柱（別の物。地面から桁の下面まで）。"""
    col = d["pier_col"]
    cap = d["pier_cap"]
    top = z_bottom if not cap else z_bottom - cap[1]
    p.rect(-col, col, 0, top, CONC_D, outline=(90, 90, 90))
    if cap:
        p.rect(-cap[0], cap[0], top, z_bottom, CONC_D, outline=(90, 90, 90))


def draw_bridge_pillars(p, half, z_bottom):
    """橋の柱: 本体が 1 段（5.39m）ごとに同じ絵を積む。地面から床の下まで。"""
    z, i = 0.0, 0
    while z < z_bottom - 0.01:
        top = min(z + STEP, z_bottom)
        p.rect(-half, half, z, top, CONC_D if i % 2 == 0 else (160, 154, 144), outline=(60, 60, 60))
        z, i = top, i + 1


def under_marks(p, deck_bottom):
    p.hline(deck_bottom, f"床の下面 {deck_bottom:.2f}", col=(0, 0, 0), dash=False)
    p.hline(CAT_TOP, f"下の架線の柱の上端 {CAT_TOP:.1f}", left=True)
    p.hline(CAT_MESS, f"下のちょう架線 {CAT_MESS:.1f}")
    p.hline(TRUCK_H, f"下のトラック {TRUCK_H:.1f}", left=True)
    p.hline(STEP, f"1 段 {STEP:.2f}", col=(170, 120, 40))


def panel_rail(o, bed=0.0):
    """bed: 床の上面を、レールの頭（DECK）から下げる量。"""
    d = dict(o["rail"])
    if bed:
        d["girder"] -= bed
    deck = DECK - bed
    elev = o["elevated"]
    p = Panel("線路の" + ("高架" if elev else "橋") + "（下は道路をまたぐ）")
    p.ground()
    bottom = deck - d["slab"] - d["girder"]
    if elev:
        draw_pier(p, d, bottom)
    else:
        draw_bridge_pillars(p, o["bridge_col"][0], bottom)
        p.text(o["bridge_col"][0] + 0.3, 2.0, "本体が 1 段ごとに積む柱", (60, 60, 60))
    if bed:  # 欄干の上端はレールの頭から測った高さのまま（床から bed だけ高くする）
        pu, pt, ph = d["parapet"]
        d["parapet"] = (pu, pt, ph + bed)
    draw_deck(p, d, deck)
    pole_base = deck + d["parapet"][2] if d["pole_on_wall"] else None
    draw_track(p, DECK, pole=d["pole"], pole_base=pole_base)
    draw_signals(p, DECK)
    under_marks(p, bottom)
    label = "レールの頭" if bed else "床の上面"
    p.hline(DECK, f"{label} {DECK:.2f}（2 段）", col=(0, 0, 0), dash=False, high=True)
    p.text(-p.half_w + 0.3, DECK + 4.0, f"床の上面 ±{d['deck']:.2f}", (0, 0, 0))
    if bed:
        p.text(-p.half_w + 0.3, DECK + 3.0, f"床の上面の高さ {deck:.2f}", (0, 0, 0))
    return p.im


def panel_road(o):
    d = o["road"]
    elev = o["elevated"]
    p = Panel("道路の" + ("高架" if elev else "橋") + "（路面軌道・歩行者つき）")
    p.ground()
    bottom = DECK - d["slab"] - d["girder"]
    if elev:
        draw_pier(p, d, bottom)
    else:
        draw_bridge_pillars(p, o["bridge_col"][1], bottom)
    draw_deck(p, d, DECK, mat=CONC if o is not OPTIONS["A"] else CONC)
    draw_road(p, DECK, sidewalk_on_deck=d["deck"] > PED_LANE[1])
    under_marks(p, bottom)
    p.hline(DECK, f"床の上面 {DECK:.2f}（2 段）", col=(0, 0, 0), dash=False, high=True)
    p.text(-p.half_w + 0.3, DECK + 4.0, f"床の上面 ±{d['deck']:.2f}", (0, 0, 0))
    return p.im


def draw_portal(p, bore, extra, kind):
    """トンネルの口（2 段の坂に立つ面）を正面から。穴の中に車両・架線を描く。"""
    hw, hh = bore
    face = hw + extra
    p.rect(-face, face, 0, DECK, CONC)
    # 穴（上は丸め）
    wall_h = hh - min(hw, 3.0) * 0.6
    p.rect(-hw, hw, 0, wall_h, (40, 40, 44))
    p.d.chord([p.X(-hw), p.Y(wall_h + min(hw, 3.0) * 1.2), p.X(hw), p.Y(wall_h - min(hw, 3.0) * 1.2)],
              180, 360, fill=(40, 40, 44))
    if kind == "rail":
        draw_track(p, 0.0)
    else:
        draw_road(p, 0.0, sidewalk_on_deck=True)
    p.hline(DECK, f"坂の上（2 段）{DECK:.2f}", col=(0, 0, 0), dash=False)
    p.text(-hw, -1.2, f"穴 ±{hw:.2f}・高さ {hh:.2f}", (255, 255, 255))


def panel_tunnel(o, kind):
    p = Panel(("線路" if kind == "rail" else "道路") + "のトンネルの口（正面）")
    p.ground()
    draw_portal(p, o["rail_bore"] if kind == "rail" else o["road_bore"], o["portal"], kind)
    return p.im


def sheet(key, bed=0.0):
    o = OPTIONS[key]
    panels = [panel_rail(o, bed), panel_road(o), panel_tunnel(o, "rail"), panel_tunnel(o, "road")]
    w = sum(im.width for im in panels)
    h = max(im.height for im in panels) + 44
    out = Image.new("RGB", (w, h), (255, 255, 255))
    ImageDraw.Draw(out).text((10, 8), o["title"], font=FB, fill=(0, 0, 0))
    x = 0
    for im in panels:
        out.paste(im, (x, 44))
        ImageDraw.Draw(out).line([(x, 44), (x, h)], fill=(200, 200, 200))
        x += im.width
    return out


def site_images(key="B"):
    """決まった案の断面を、サイトの「高架・橋・トンネル・坂」の絵に書く（題を外す）。"""
    root = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
    path = os.path.join(root, "site", "public", "spec", "elevated-section.png")
    im = sheet(key, bed=RAIL_BED[3])
    im.crop((0, 44, im.width, im.height)).save(path)
    print(path)


def main():
    for key in OPTIONS:
        path = os.path.join(HERE, f"section_{key}.png")
        sheet(key).save(path)
        print(path)
    site_images("B")


if __name__ == "__main__":
    main()
