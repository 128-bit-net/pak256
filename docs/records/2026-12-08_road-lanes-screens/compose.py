"""道路の車線の数の見直し（#381）の見本を描く。MIT License。

#324 の見本の道具（../2026-12-03_road-spec-screens/compose.py）の描き方を読み込んで使い、案ごとに、
128 向けのアドオンを 2 倍にして移した物（pak128 の停留所・荷役所・道路・踏切）を、案の道路の上と隣に並べる。
道路の面は案の数値から平らな色で描いた仮で、本番の絵ではない。pak256 の車両・建物・歩行者・停留所は今の絵。

pak128 の絵は許諾（Artistic License 2.0）が違うので、このリポジトリに置かない。2 倍にした pak128 のソース
（tools/poc_upscale_pak128.py の出す src/）を --pak128 で渡したときだけ貼る。渡さないときは、その所に枠だけ描く。

使い方（Pillow と、Windows の書体 meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-08_road-lanes-screens/compose.py --out <出す先> [--pak128 <2 倍の pak128 の src>]

書き出す物（--out のフォルダ）:
    section.png        案ごとの断面（街の道路・街どうしの道路・路面軌道を重ねた街の道路）と、pak128 の道路を測った値
    iso_<案>.png       案ごとの画面の見本（移した停留所・荷役所・その拡大、pak128 の道路・踏切との継ぎ目、pak256 だけの道路）
    overview.png       全部の案の、移した停留所と継ぎ目のパネルを半分の大きさで並べた一覧
--site を付けると、決まった案 2（2026-12-08、判断 118）の断面と路面軌道の拡大を、サイトの
site/public/spec/road-section.png・road-tram.png にも書く（中央線の線種と街どうしの路側線は見本の値のまま）。
"""
import argparse
import importlib.util
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "road_spec_compose", os.path.join(HERE, "..", "2026-12-03_road-spec-screens", "compose.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)  # 読み込むだけ。#324 の見本とサイトの絵（site_images）は書かない
V = R.V
FB, F, FS = R.FB, R.F, R.FS

# ------------------------------------------------------------------ 案（m。道路の中心から片側）
B = R.OPTIONS["B"]
A = R.OPTIONS["A"]
C = R.OPTIONS["C"]
D_CITY = dict(name="街の道路（city_road）", bands=[(0, 8.8, "asphalt"), (8.8, 9.0, "curb")],
              lines=[(0.0, "center")], outside="sidewalk")
D_INTER = dict(name="街どうしの道路（intercity_road）", bands=[(0, 8.8, "asphalt")],
               lines=[(0.0, "centerdash"), (8.65, "solid")], outside="grass")
OPTIONS = {
    "1": dict(B, title="案 1: 今のまま（片側 2 車線）"),
    "2": dict(title="案 2: 片側 1 車線・広い車線（pak128 の形に寄せる）", lane=4.95, city=D_CITY, inter=D_INTER, tram=1.6, pole=9.4),
    "3": dict(A, title="案 3: 片側 1 車線・中央に帯（#324 の案 A）"),
    "4": dict(title="案 4: 種類で分ける（街の道路は案 2、街どうしの道路は今のまま）", lane=4.95,
              city=D_CITY, inter=B["inter"], tram=1.6, pole=9.4),
    "5": dict(C, title="案 5: 車線の位置を内へ動かす（#324 の案 C。決まりを覆す）"),
}
# 2 倍の pak128 の Road_050 の東西の直線を測った値（約 0.4m 刻み。断面の参考で、絵は貼らない）
P128 = dict(title="参考: 2 倍の pak128 の Road_050（測った値。約 0.4m 刻み）", lane=4.95,
            city=dict(name="Road_050（歩道付き）", bands=[(0, 8.5, "asphalt"), (8.5, 9.4, "curb")],
                      lines=[(0.0, "center")], outside="sidewalk"),
            tram=1.6, pole=9.4)

# ------------------------------------------------------------------ 2 倍の pak128 の絵（--pak128 のときだけ）
PAK128 = None
P128_ITEMS = {  # 名前: (png, back の (行, 列), front の (行, 列) か None)。どれも東西の向き
    "bus_stop": ("infrastructure/road_stops/bus_stops_22.png", (1, 2), (1, 3)),   # medium_classic_bus_stop
    "loadbay": ("infrastructure/road_stops/cargohighstop.png", (1, 4), (2, 4)),   # CargoHighStop
    "road_050": ("infrastructure/roads/road_050.png", (1, 6), None),             # Road_050（歩道付き）
    "road_090": ("infrastructure/roads/road_090.png", (1, 6), None),             # Road_090
    "crossing": ("infrastructure/road_rail_crossings/p128_crossing_road090_rail160.png", (0, 3), (2, 3)),  # 開いた踏切
    "bus128": ("vehicles/road-psg+mail/flxible_twin_ft2-40.png", (1, 4), None),  # 東へ向かうバス（絵の位置のまま貼る）
}
LABEL = {"bus_stop": "pak128 のバス停", "loadbay": "pak128 の荷役所", "road_050": "pak128 の道路 050",
         "road_090": "pak128 の道路 090", "crossing": "pak128 の踏切", "bus128": "pak128 のバス"}


def p128(name, part):
    png, back, front = P128_ITEMS[name]
    rc = back if part == "back" else front
    if rc is None:
        return None
    if PAK128 is None:
        return "outline"
    return R.cell(os.path.abspath(os.path.join(PAK128, png)), *rc)  # 絶対パスなので R.cell の ROOT は使われない


def put_p128(cv, name, part, tx, ty):
    img = p128(name, part)
    if img is None:
        return
    if img == "outline":  # 絵を貼らないときはタイルの菱形の枠と名前
        if part == "back":
            pts = [cv.pt(tx - .5, ty - .5), cv.pt(tx + .5, ty - .5), cv.pt(tx + .5, ty + .5), cv.pt(tx - .5, ty + .5)]
            cv.d.line(pts + [pts[0]], fill=(220, 40, 40), width=3)
            x, y = cv.pt(tx, ty)
            cv.d.text((x - 60, y - 8), LABEL[name] + "（絵は載せない）", font=R.FS, fill=(220, 40, 40))
        return
    cv.paste_cell(img, tx, ty)


def tag(img, text):
    """パネルの左上に案の名前を焼き込む。"""
    d = ImageDraw.Draw(img)
    w = d.textlength(text, font=FB)
    d.rectangle([0, 0, w + 24, 40], fill=(255, 255, 255, 255))
    d.text((12, 10), text, font=FB, fill=(0, 0, 0))
    return img


def short(key):
    return OPTIONS[key]["title"].split(":")[0]


# ------------------------------------------------------------------ パネル
def road_strip(cv, opt, which, xs):
    prof = opt[which]
    for tx in xs:
        for ty in (-1, 0, 1):
            R.ground_tile(cv, tx, ty, prof["outside"])


def panel_ported_stops(key):
    """案の街の道路に、移した pak128 のバス停（x=1）と荷役所（x=3）を置き、pak256 のバス・トラックを止める。"""
    opt = OPTIONS[key]
    prof = opt["city"]
    cv = R.Canvas(1150, 600, 300, 300)
    road_strip(cv, opt, "city", range(-1, 5))
    R.draw_road(cv, prof, -1.5, 4.5, (1.0, 0.0))
    put_p128(cv, "bus_stop", "back", 1, 0)
    put_p128(cv, "loadbay", "back", 3, 0)
    lane = opt["lane"]
    # 奥の車線（西へ）を先に、手前の車線（東へ）を後に貼る
    for k, d, x in (("sedan", "w", 1.0), ("coal", "w", 3.0)):
        cv.paste_cell(R.sprite_vehicle(R.VEH[k], d), x, 0, R.lane_shift(d, lane))
    put_p128(cv, "bus128", "back", -0.4, 0)  # 移した pak128 のバス（案 5 でもずらさない。絵に車線の位置が入っているため）
    for k, d, x in (("bus", "e", 1.0), ("mail", "e", 3.0)):
        cv.paste_cell(R.sprite_vehicle(R.VEH[k], d), x, 0, R.lane_shift(d, lane))
    put_p128(cv, "bus_stop", "front", 1, 0)
    put_p128(cv, "loadbay", "front", 3, 0)
    return tag(cv.im, f"{short(key)}・街の道路に、移した pak128 のバス（左端）・バス停・荷役所（右）")


def zoom_of(panel, key, tile_x):
    cx, cy = 300 + 128 * tile_x, 300 + 64 * tile_x - 40
    z = panel.crop((cx - 287, cy - 150, cx + 287, cy + 150)).resize((1148, 600), Image.NEAREST)
    return tag(z, f"{short(key)}・上のバス停の 2 倍の拡大")


def panel_joins(key):
    """案の街どうしの道路の間に、pak128 の道路 2 種と踏切のタイルを挟む（継ぎ目を見る）。"""
    opt = OPTIONS[key]
    prof = opt["inter"]
    cv = R.Canvas(1150, 600, 220, 300)
    xs = range(-1, 6)
    road_strip(cv, opt, "inter", xs)
    R.draw_road(cv, prof, -1.5, 5.5, (1.0, 0.0))
    for name, x in (("road_050", 0), ("road_090", 2), ("crossing", 4)):
        put_p128(cv, name, "back", x, 0)
    lane = opt["lane"]
    for k, d, x in (("coal", "w", 2.2), ("sedan", "w", 4.6), ("bus", "e", 0.3), ("small", "e", 3.6)):
        cv.paste_cell(R.sprite_vehicle(R.VEH[k], d), x, 0, R.lane_shift(d, lane))
    put_p128(cv, "crossing", "front", 4, 0)
    return tag(cv.im, f"{short(key)}・街どうしの道路の間に pak128 の道路 050・090・踏切")


def panel_own(key, which):
    img = R.panel_straight(OPTIONS[key], which)
    return tag(img, f"{short(key)}・pak256 だけ（{OPTIONS[key][which]['name']}）")


def iso_sheet(key, out):
    stops = panel_ported_stops(key)
    panels = [stops, zoom_of(stops, key, 1), panel_joins(key), panel_own(key, "city"), panel_own(key, "inter")]
    W = max(p.width for p in panels)
    H = sum(p.height for p in panels) + 80
    sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(sheet)
    note = "見本。道路の面は平らな色の仮。pak256 の車両・建物・歩行者・停留所は今の絵、" + \
        ("pak128 の物は 2 倍にした絵" if PAK128 else "pak128 の物は枠だけ")
    d.text((12, 8), OPTIONS[key]["title"], font=FB, fill=(0, 0, 0))
    d.text((12, 44), note, font=F, fill=(60, 60, 60))
    y = 80
    for p in panels:
        sheet.alpha_composite(p, (0, y))
        d.line([(0, y), (W, y)], fill=(160, 160, 160), width=2)
        y += p.height
    sheet.convert("RGB").save(os.path.join(out, f"iso_{key}.png"))
    return panels[0], panels[2]


def overview(pairs, out):
    """案ごとに、移した停留所（左）と継ぎ目（右）を半分の大きさで 1 行に並べる。"""
    w, h = 575, 300
    im = Image.new("RGBA", (w * 2, h * len(pairs) + 40), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((12, 8), "一覧: 左は移した pak128 の停留所、右は pak128 の道路・踏切との継ぎ目（半分の大きさ）", font=F, fill=(0, 0, 0))
    for i, (a, b) in enumerate(pairs):
        y = 40 + i * h
        im.alpha_composite(a.resize((w, h), Image.LANCZOS), (0, y))
        im.alpha_composite(b.resize((w, h), Image.LANCZOS), (w, y))
        d.line([(0, y), (2 * w, y)], fill=(120, 120, 120), width=2)
    im.convert("RGB").save(os.path.join(out, "overview.png"))


def section_sheet(out):
    rows = []
    for key, opt in list(OPTIONS.items()) + [("P128", P128)]:
        title = Image.new("RGB", (27 * R.S + 120, 40), (255, 255, 255))
        ImageDraw.Draw(title).text((8, 8), opt["title"], font=FB, fill=(0, 0, 0))
        rows.append(title)
        rows.append(R.section_row(opt, "city"))
        if "inter" in opt:
            rows += [R.section_row(opt, "inter"), R.section_row(opt, "city", tram=True)]
    out_im = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        out_im.paste(r, (0, y))
        y += r.height
    out_im.save(os.path.join(out, "section.png"))


def main():
    global PAK128
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--pak128")
    ap.add_argument("--site", action="store_true",
                    help="決まった案 2 の断面と路面軌道の拡大を site/public/spec/road-section.png・road-tram.png に書く")
    a = ap.parse_args()
    PAK128 = a.pak128
    if a.site:
        R.OPTIONS["2"] = OPTIONS["2"]  # #324 の site_images を案 2 で使う（pak128 の絵は使わない）
        R.site_images("2")
    os.makedirs(a.out, exist_ok=True)
    section_sheet(a.out)
    overview([iso_sheet(k, a.out) for k in OPTIONS], a.out)
    print("ok", a.out)


if __name__ == "__main__":
    main()
