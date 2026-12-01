"""#226: shoot.py の出力の d0（右側通行）と d1（左側通行）の同じ場面を左右に並べた一覧の画像を作る。MIT License。

    python -X utf8 docs/records/2026-12-01_right-hand-screens/compose.py <shoot.py の出力フォルダ> <書き出すフォルダ>
座標は shoot.py の中の配置（flat_512_left_v64、温帯。各画像の切り抜きは飛んだタイルの周り 512×320）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
FONT = ImageFont.truetype("meiryo.ttc", 16)
W, H = 512, 320


def names(side):
    return {f[:-4] for f in os.listdir(os.path.join(src, side))
            if f.endswith(".png") and not f.startswith(("setting_", "t_"))}


BOTH, ONLY0, ONLY1 = names("d0") & names("d1"), names("d0") - names("d1"), names("d1") - names("d0")
print("両方:", len(BOTH), "d0 だけ:", sorted(ONLY0), "d1 だけ:", sorted(ONLY1))


def sheet(out, title, rows, box=None, scale=1.0):
    """rows: [(見出し, 場面の名前)]。box は切り抜き (x0, y0, x1, y1)。"""
    box = box or (0, 0, W, H)
    w, h = int((box[2] - box[0]) * scale), int((box[3] - box[1]) * scale)
    im = Image.new("RGB", (2 * w + 6, 52 + len(rows) * (h + 24)), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((6, 4), title, font=FONT, fill=(0, 0, 0))
    d.text((6, 26), "左: 右側通行（drive_left=0）／右: 左側通行（drive_left=1）", font=FONT, fill=(0, 0, 0))
    y = 52
    for label, name in rows:
        d.text((6, y), f"{label}（{name}）", font=FONT, fill=(0, 0, 0))
        for k, side in enumerate(("d0", "d1")):
            path = os.path.join(src, side, name + ".png")
            if os.path.exists(path):
                part = Image.open(path).convert("RGB").crop(box).resize((w, h), Image.NEAREST)
                im.paste(part, (k * (w + 6), y + 22))
            else:
                d.text((k * (w + 6) + 20, y + 40), "撮れていない", font=FONT, fill=(200, 0, 0))
        y += h + 24
    im.quantize(256, dither=Image.Dither.NONE).save(os.path.join(dst, out), optimize=True)  # リポジトリを重くしないため 256 色にする
    print("書いた", out, im.size)


MID = (96, 60, 416, 260)  # 中心のまわり
sheet("stops_ew.png", "東西の道路の停留所（y=70）", [
    ("バス停・東行きのバス (60,70)", "stops_ew_bus"), ("荷役所・東行きの郵便 (65,70)", "stops_ew_mail"),
    ("荷役所・東行きの石炭 (70,70)", "stops_ew_coal"), ("バス停・西行きのバス (79,70)", "stops_ew_back_bus"),
    ("車両の無い停留所 (74,70)", "stops_ew_empty")], box=MID)
sheet("stops_ns.png", "南北の道路の停留所（x=120）", [
    ("荷役所・北行きの石炭 (120,64)", "stops_ns_coal"), ("荷役所・北行きの郵便 (120,69)", "stops_ns_mail"),
    ("バス停・北行きのバス (120,74)", "stops_ns_bus"), ("バス停・南行きのバス (120,54)", "stops_ns_back_bus"),
    ("車両の無い停留所 (120,59)", "stops_ns_empty")], box=MID)


def pick(prefix):
    return sorted(n for n in BOTH | ONLY0 | ONLY1 if n.startswith(prefix))


for d in ("e", "w", "s", "n"):
    sheet(f"overtake_{d}.png", f"停留所で待つ石炭トラックをバスが追い越す（向き {d}）",
          [(f"追い越し {n.split('_')[2]}", n) for n in pick(f"overtake_{d}_")])
for side in ("north", "south", "west", "east"):
    jp = {"north": "北", "south": "南", "west": "西", "east": "東"}[side]
    sheet(f"depot_{side}.png", f"車庫（道の{jp}の脇）の出入り",
          [(n.split("_", 2)[2], n) for n in pick(f"depot_{side}_")], box=MID)
sheet("cross.png", "十字路（200,60）", [(n[6:], n) for n in pick("cross_")], box=MID)
sheet("citycar.png", "街の車（直線と曲がり）", [(n, n) for n in pick("citycar_")])
for veh in ("bus", "mail", "coal"):
    sheet(f"loop_{veh}.png", f"道路の輪（{veh}）の直線・斜め・曲がり", [(n.split("_", 2)[2], n) for n in pick(f"loop_{veh}_")],
          box=MID)
# 路面電車は行き（a）と帰り（b）の区別が左右でそろわないので、場所と向きでそろえる（a があれば a）
tram = {}
for side in ("d0", "d1"):
    for n in sorted(names(side)):
        if n.startswith("tram_"):
            part = n.split("_")
            key = "_".join(part[:-2] + part[-1:]) if len(part) > 3 else n
            tram.setdefault(key, {}).setdefault(side, n)
for key, got in tram.items():
    for side in ("d0", "d1"):
        if side in got:
            Image.open(os.path.join(src, side, got[side] + ".png")).save(os.path.join(src, side, f"t_{key}.png"))
sheet("tram.png", "路面電車と停留所", [(key[5:], f"t_{key}") for key in sorted(tram)], box=MID)
for kind, title in (("straight", "直線で向かい合う郵便と石炭（東西・南北）"), ("corner", "直角の曲がりで向かい合う郵便と石炭（4 種）")):
    sheet(f"meet_{kind}.png", title, [(n[5:], n) for n in pick(f"meet_{kind}_")], box=MID)
sheet("citycar_turns.png", "街の車の曲がりと十字路（出る車は起動ごとに違うので、左右は対応しない）",
      [(n, n) for n in pick("citycar2_") if "_pass_" not in n], box=MID)
sheet("citycar_pass.png", "停まって積載を待つ石炭トラックと街の車（出る車は起動ごとに違うので、左右は対応しない）",
      [(n, n) for n in pick("citycar2_pass_") if n.split("_")[2] in "2345"], box=(48, 40, 464, 300))
sheet("tram_4dirs.png", "路面電車の 4 方向（道路の上と専用の軌道の直線、停留所）", [(n[6:], n) for n in pick("tram4_")], box=MID)
for side, jp in (("east", "東"), ("west", "西"), ("south", "南"), ("north", "北")):
    # 車庫の札は、撮った配置の向き（車庫から軌道が伸びる向き）。出る 6 コマのうち後の 3 つと、戻る 3 コマ
    frames = [n for n in pick(f"tramdepot_{side}_") if n.split("_")[2] not in ("out0", "out1", "out2")]
    sheet(f"tramdepot_{side}.png", f"路面電車の車庫の出入り（配置 {jp}）", [(n.split("_", 2)[2], n) for n in frames], box=MID)
if "citycar2_pass_4_1" in BOTH:
    sheet("citycar_return.png", "停まっている石炭トラックを抜いて戻った街の車（左右は対応しない）",
          [("右側通行で重なったコマ", "citycar2_pass_4_1")], box=(140, 90, 382, 270), scale=3)
# 歩行者の拡大（右側通行の 3 人。座標は今回の撮影の pedestrian_*.png の中の人の位置で、撮り直すと変わる）
spots = [("pedestrian_0", (165, 189)), ("pedestrian_4", (180, 160)), ("pedestrian_1", (245, 128))]
if all(n in names("d0") for n, _ in spots):
    big = Image.new("RGB", (3 * 328, 348), (255, 255, 255))
    ImageDraw.Draw(big).text((6, 2), "歩行者の拡大（右側通行、4 倍）", font=FONT, fill=(0, 0, 0))
    for i, (n, (x, y)) in enumerate(spots):
        a = Image.open(os.path.join(src, "d0", n + ".png")).convert("RGB").crop((x - 40, y - 40, x + 40, y + 40))
        big.paste(a.resize((320, 320), Image.NEAREST), (i * 328, 28))
    big.save(os.path.join(dst, "pedestrian_zoom.png"), optimize=True)
else:
    print("歩行者の画像が足りないので pedestrian_zoom.png は書かない")
PILLAR = (130, 70, 390, 250)  # 出入り口の前の道路
sheet("depot_pillar.png", "車庫の柱が車両に掛かる瞬間（拡大）",
      [("北の脇・戻る", "depot_north_to1_in"), ("北の脇・出る", "depot_north_to0_out1"),
       ("西の脇・出る 1", "depot_west_to0_out3"), ("西の脇・出る 2", "depot_west_to1_out2")], box=PILLAR, scale=2)
if "return_w_2" in BOTH:  # --scenes return で撮ったとき
    sheet("overtake_return.png", "追い越しの後、車線に戻った直後（西向き）", [("戻った直後", "return_w_2")],
          box=(110, 80, 330, 220), scale=3)
sheet("pedestrian.png","歩行者（街の道。出る人と場所は起動ごとに違うので、左右は対応しない）", [(n, n) for n in pick("pedestrian_")])
