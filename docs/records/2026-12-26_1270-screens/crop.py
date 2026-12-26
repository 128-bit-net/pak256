"""#1270: 磨き直した後の絵で撮り直した画面を site/public/spec/ に切り出す。MIT License。

リポジトリの直下で（Pillow が要る。見出しの文字は Windows のメイリオ）:
    python -X utf8 docs/records/2026-12-26_1270-screens/crop.py <撮った画面の親フォルダ> <煙の撮影の親フォルダ> <出力フォルダ> [名前...]
箱・並び・札は ../2026-12-24_site-screens/（crop.py・port_crop.py）と ../2026-12-26_v0200-prep/junction_crop.py と同じ。
連番のコマと箱（road-*・pedestrians・煙・rail-curve）は選び直し、scale-road の箱は 10px 上げた。
煙の撮影の親フォルダは、smoke_screens.py の固定の出力先（work/1239/s/smoke）。256 色への減色はしない。
コマの集まり（撮り直しで分かれている。フォルダは <撮った画面の親フォルダ> = s/ から見た場所）:
    scaleroad/・scalerail/ … 3 回目の撮影（木の場所と建物の種類を確かめて撮った）
    held/                   … stop_shoot.py。road-vehicles だけが読む
    smoke_truck/           … truck_smoke_shoot.py。smoke-screen-truck の「右下へ」だけが読む（「左上へ」の 30 コマには煙が写っていない）
    smoke_truck2/          … 停車中から撮り直した物。smoke-screen-truck の「左上へ」だけが読む
    ped2/                   … ped_shoot.py。pedestrians だけが読む
    screens_marker/        … 2 回目の撮影（煙の親フォルダの下）
    ほか                   … 1 回目の撮影
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT, SMOKE, OUT, ONLY = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
BG, INK = (250, 250, 248), (30, 30, 30)
os.makedirs(OUT, exist_ok=True)


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", size)


def crop(name, box, scale=1, root=ROOT):
    im = Image.open(os.path.join(root, name + ".png")).convert("RGB").crop(box)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST) if scale != 1 else im


def labelled(im, label):
    out = Image.new("RGB", (im.width, im.height + 28), (0, 0, 0))
    out.paste(im, (0, 28))
    ImageDraw.Draw(out).text((7, 2), label, font=font(18), fill=(255, 255, 255))
    return out


def side(a, b):
    out = Image.new("RGB", (a.width + b.width + 6, a.height), (255, 255, 255))
    out.paste(a, (0, 0))
    out.paste(b, (a.width + 6, 0))
    return out


def smoke_grid(box, panels):
    """発車の煙。同じ箱で切って（切った画像を渡せばそのまま）2 列に並べ、左上に向きを書く。"""
    w, h = box[2] - box[0], box[3] - box[1]
    rows = (len(panels) + 1) // 2
    out = Image.new("RGB", (w * 2 + 6, (h + 30) * rows + 6 * (rows - 1)), BG)
    for i, (label, shot) in enumerate(panels):
        x, y = (i % 2) * (w + 6), (i // 2) * (h + 36)
        ImageDraw.Draw(out).text((x + 8, y + 5), label, fill=INK, font=font(17))
        im = shot if isinstance(shot, Image.Image) else crop("screens/" + shot, box, root=SMOKE)
        out.paste(im, (x, y + 30))
    return out


def marker_grid(panels):
    """桃色の印の煙。コマごとの箱で切って 2 列に並べ、中央に見出しを書く。"""
    parts = [(crop("screens_marker/" + shot, box, root=SMOKE), label) for shot, box, label in panels]
    w, h = parts[0][0].size
    out = Image.new("RGB", (w * 2 + 6, (h + 30) * ((len(parts) + 1) // 2)), BG)
    for i, (im, label) in enumerate(parts):
        x, y = (i % 2) * (w + 6), (i // 2) * (h + 30)
        ImageDraw.Draw(out).text((x + w / 2, y + 6), label, font=font(17), fill=INK, anchor="ma")
        out.paste(im, (x, y + 30))
    return out


IMAGES = {
    # 道路と街
    "road-vehicles": lambda: crop("held/held_00_0", (556, 330, 1356, 810)),  # stop_shoot.py の出力。停留所に停まったバスと郵便のトラック
    "road-trucks": lambda: crop("road/ped_06", (800, 350, 1600, 830)),  # 郵便のトラック・バス・街の車。3 台とも建物に隠れない
    "road-citycars": lambda: crop("road/ped_02", (240, 230, 1040, 710)),  # 街の車 3 台と白い集合住宅
    "pedestrians": lambda: crop("ped2/ped_00", (840, 430, 1160, 680), 3),  # 男性・女性・子どもがそろい、誰も建物に隠れない箱
    "gui-screen-construction": lambda: side(
        labelled(crop("gui/construction", (214, 58, 1564, 867)), "停留所を建てた直後（0 番）"),
        labelled(crop("gui/hide_city", (0, 58, 1350, 867)), "街の建物を隠した所（7〜9 番）")),
    "scale-road": lambda: crop("scaleroad/scale_road_a", (170, 200, 1430, 838)),  # 下端に作業場の屋根の先だけが写るので、箱を 10px 上げた
    "station-truck": lambda: crop("st/road_r/truck_stop_05", (280, 120, 640, 360), 2),
    "building-town": lambda: crop("town2/summer_63_143", (0, 170, 1600, 967)),
    "building-winter": lambda: crop("town2/winter_63_143", (0, 170, 1600, 967)),
    # 線路と路面軌道
    "scale-rail": lambda: crop("scalerail/scale_rail_a", (145, 158, 1405, 754)),
    "station-rail": lambda: crop("st/rail/station_02", (60, 60, 660, 400)),
    "rail-curve": lambda: crop("rail_curve_run/corner_se_02_69_70", (662, 405, 1282, 725)),
    "rail-station": lambda: crop("rail/rail_station_z0c", (0, 60, 1148, 690)),
    "rail-tram": lambda: crop("tram_run/road_stop_0", (620, 420, 1300, 750)),
    "road-tram": lambda: crop("tram/road_tram_z0c", (257, 69, 1377, 669)),
    "station-tram": lambda: crop("tram_run/own_stop_0", (560, 340, 1160, 700)),
    # 煙
    "smoke-screen-truck": lambda: smoke_grid((656, 420, 1216, 700), [
        ("右下へ", crop("smoke_truck/truck_e_08", (580, 385, 1140, 665))), ("左上へ", crop("smoke_truck2/truck_w_03", (700, 420, 1260, 700)))]),
    "smoke-screen-rail": lambda: smoke_grid((656, 370, 1216, 710), [
        ("右下へ", "rail_e_05"), ("左上へ", "rail_w_04"), ("右上へ", "rail_n_05"), ("左下へ", "rail_s_02")]),
    "smoke-screen-marker": lambda: marker_grid([
        ("rail_w_03", (626, 383, 1086, 673), "気動車（左上へ）"),
        ("rail_e_05", (650, 370, 1110, 660), "気動車（右下へ）"),
        ("truck_e_02", (740, 427, 1200, 717), "道路の試しのトラック（右下へ）"),
        ("truck_w_00", (600, 340, 1060, 630), "道路の試しのトラック（左上へ）"),
        ("ferry_w_05", (705, 410, 1165, 700), "旅客船（運河。左上へ）"),
        ("ferry_e_02", (655, 370, 1115, 660), "旅客船（運河。右下へ）")]),
}
for name in ONLY or IMAGES:
    im = IMAGES[name]()
    im.save(os.path.join(OUT, name + ".png"), optimize=True)
    print(name, im.size)
