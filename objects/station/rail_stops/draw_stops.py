"""駅（線路）の表を書き出す（docs/stations.md）。道路の停留所は objects/station/road_stops/ にある（#94）。線路の駅は pak256 の物（#73）。MIT License。
PNG は blender/render_rail.py（Blender。#847・#848）が描く。狭軌・広軌・モノレールの駅の道具（*_stops/draw_stops.py）は、このファイルの table を使う。

- 駅は 1x1 タイル。向きは 16 通り（本体の決まり）。0〜7 は線路の奥のホーム（0 NS 中、1 EW 中、2 NS 南端、3 EW 東端、
  4 NS 北端、5 EW 西端、6 NS 両端、7 EW 両端）、8〜15 は同じ並びで線路の手前のホーム。本体は 1 つ目を 0〜7（奥）、
  平行な隣を 8〜15（手前）にするので、バス停・路面電車の停留所・pak128・AMI と同じ並びになる（#1550）。NS は v の向き
  （左下）、EW は u の向き（右下）。南は +v、東は +u。奥の向きは、c を 1 - c に写して、全部を後ろの絵に描く（前の絵は空。車の下になる）。
- シートの列は向きの番号と逆で、0〜7 が手前のホーム、8〜15 が奥のホーム（描く道具は変えていない。表が `column_of` で入れ替える）。
- 絵は 後ろ（車の下）と 前（車の上）の 2 枚に分ける。シートは 16 列（向き）× 5 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵、3・4 行 = 雪の後ろ・前）。
  セルの名前は <名前>.<行>.<列>。道具の絵（icon）は 2 行 0 列。
- 向きの数は物ごとの layouts（省くと 16。#1086）。両側ホーム・跨線橋は 8（上の 0〜7 と同じ並び）、行き止まりは 4（0 = 線路が南へつながる、1 = 東、2 = 北、3 = 西。本体が行き止まりの升にだけ建てる）。
  シートの列の数も向きの数。ほかの並びは同じ。狭軌・広軌の駅は VARIANTS から variants() で作る。
  columns を持つ物は、向きごとのシートの列を指定する（モノレールの貨物の駅。#1080）。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/station/rail_stops/draw_stops.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUTS = 16  # 片側の駅の向きの数（シートの列の後ろの 8 は線路の奥のホーム。向きとの対応は column_of）。ほかの数の物は layouts を持つ
HEADER = "# 駅（docs/stations.md）。この表は draw_stops.py、PNG は rail_stops/blender/render_rail.py が書き出す。"

# 1 枚の升に両側のホームがある駅（#1086）: 名前 → (向きの数, 説明)。狭軌・広軌も同じ
VARIANTS = {
    "train_station_terminus": (4, "行き止まりの駅（旅客・郵便）。両側のホームを線路の先でつなぎ、車止めの後ろに改札の小屋"),
    "train_station_both": (8, "両側にホームのある駅（旅客・郵便）"),
    "train_station_bridge": (8, "跨線橋のある駅（旅客・郵便）。両側のホームを、線路をまたぐ屋根つきの橋と階段でつなぐ"),
}


def variants(waytype, prefix="", gauge=""):
    """VARIANTS の駅の STOPS の項。prefix は名前の頭（narrow_ など）、gauge は説明の頭。"""
    return {prefix + key: dict(
        name=f"pak256_{prefix}{key}",
        dat={"waytype": waytype, "enables_pax": 1, "enables_post": 1, "level": 4, "intro_year": 1900},
        note=gauge + note,
        layouts=n,
        glow=True,
    ) for key, (n, note) in VARIANTS.items()}


def platforms(waytype, prefix="", gauge=""):
    """屋根の無いホーム・待合室のあるホーム（#1303）の STOPS の項。引数は variants と同じ。"""
    return {f"{prefix}train_station_{kind}{'_both' if both else ''}": dict(
        name=f"pak256_{prefix}train_station_{kind}{'_both' if both else ''}",
        dat={"waytype": waytype, "enables_pax": 1, "enables_post": 1, "level": 4 if both else 2, "intro_year": 1900},
        note=gauge + note + ("（旅客・郵便）。両側にホームがある" if both else "（旅客・郵便）"),
        **({"layouts": 8} if both else {}),
        glow=True,
    ) for kind, note in (("open", "屋根の無いホームの駅"), ("wait", "待合室のあるホームの駅")) for both in (False, True)}


def old(waytype, prefix="", gauge=""):
    """1900〜1949 年の古い姿（#1520。れんがの台と木の上屋）の STOPS の項。引数は variants と同じ。
    今の通常・両側・行き止まり・貨物は 1950 年から（今の名前・値・絵は変えない）。"""
    pax = {"waytype": waytype, "enables_pax": 1, "enables_post": 1, "intro_year": 1900, "retire_year": 1950}
    rows = (("train_station_wood", pax, 2, None, "駅（旅客・郵便）の古い姿。れんがの台に、木の柱とスレートの屋根の上屋"),
            ("train_station_both_wood", pax, 4, 8, "両側にホームのある駅（旅客・郵便）の古い姿"),
            ("train_station_terminus_wood", pax, 4, 4, "行き止まりの駅（旅客・郵便）の古い姿"),
            ("freight_station_brick", {"waytype": waytype, "enables_ware": 1, "intro_year": 1900, "retire_year": 1950}, 2, None,
             "貨物の駅の古い姿。れんがの台に、木の戸の倉庫と荷"))
    return {prefix + key: dict(
        name=f"pak256_{prefix}{key}",
        dat={**dat, "level": level},
        note=gauge + note,
        glow=True,
        **({"layouts": n} if n else {}),
    ) for key, dat, level, n, note in rows}


def old_platforms(waytype, prefix="", gauge=""):
    """屋根の無いホーム・待合室のあるホームの 1900〜1949 年の古い姿（#1524）の STOPS の項。引数は variants と同じ。
    値は対の今の物（platforms）と同じ。今の物は 1950 年から。"""
    return {f"{prefix}train_station_{kind}{'_both' if both else ''}_wood": dict(
        name=f"pak256_{prefix}train_station_{kind}{'_both' if both else ''}_wood",
        dat={"waytype": waytype, "enables_pax": 1, "enables_post": 1, "level": 4 if both else 2, "intro_year": 1900, "retire_year": 1950},
        note=gauge + note + "の古い姿（旅客・郵便）" + ("。両側にホームがある" if both else ""),
        **({"layouts": 8} if both else {}),
        glow=True,
    ) for kind, note in (("open", "屋根の無いホームの駅"), ("wait", "待合室のあるホームの駅")) for both in (False, True)}


def halts(waytype, prefix="", gauge=""):
    """小さい無人駅の低くて狭いホーム（#1698）の STOPS の項。片側だけで、向きは片側の駅と同じ 16 通り。廃止年は無い。"""
    return {f"{prefix}{key}": dict(
        name=f"pak256_{prefix}{key}",
        dat={"waytype": waytype, "enables_pax": 1, "enables_post": 1, "level": 1, "intro_year": 1900},
        note=gauge + note,
        glow=True,
    ) for key, note in (("train_station_halt", "小さい無人駅の低くて狭いホーム（旅客・郵便）。土盛りに野石の縁"),
                        ("train_station_halt_plank", "小さい無人駅の低くて狭いホーム（旅客・郵便）。杭の上の板張り"))}


def modern(stops, prefix=""):
    """古い姿のある今の物（通常・両側・行き止まり・貨物・屋根なし・待合）の登場を 1950 年にする（#1520・#1524）。"""
    for key in ("train_station", "train_station_both", "train_station_terminus", "freight_station",
                "train_station_open", "train_station_open_both", "train_station_wait", "train_station_wait_both"):
        stops[prefix + key]["dat"]["intro_year"] = 1950
    return stops


def side_bridge(waytype, prefix="", gauge=""):
    """片側ホームの跨線橋の駅（#1505）の STOPS の項。引数は variants と同じ。向きは片側の駅と同じ 16 通り。"""
    key = f"{prefix}train_station_bridge_side"
    return {key: dict(
        name=f"pak256_{key}",
        dat={"waytype": waytype, "enables_pax": 1, "enables_post": 1, "level": 2, "intro_year": 1900},
        note=gauge + "跨線橋のある駅（片側ホーム。旅客・郵便）。片側のホームから、線路をまたぐ屋根つきの橋が升の反対の端まで伸びる",
        glow=True,
    )}


STOPS = {
    "train_station": dict(
        name="pak256_train_station",
        dat={"waytype": "track", "enables_pax": 1, "enables_post": 1, "level": 2, "intro_year": 1900},
        note="駅（旅客・郵便）。線路の脇の高さ 0.9m のホームに、屋根つきの待合",
        glow=True,
    ),
    "freight_station": dict(
        name="pak256_freight_station",
        dat={"waytype": "track", "enables_ware": 1, "level": 2, "intro_year": 1900},
        note="貨物の駅。線路の脇の高さ 0.9m のホームに、れんがの壁の倉庫と荷",
        glow=True,
    ),
    "train_station_elev": dict(
        name="pak256_train_station_elev",
        dat={"waytype": "track", "enables_pax": 1, "enables_post": 1, "level": 2, "intro_year": 1900},
        note="高架の駅（旅客・郵便）。高架の床の中に収まる細いホームに、屋根つきの待合",
        summer_back=(0, 1),  # このシートの列の後ろの絵はホームの床だけで雪が載らないので、雪の季節も夏の絵を指す
    ),
    "freight_station_elev": dict(
        name="pak256_freight_station_elev",
        dat={"waytype": "track", "enables_ware": 1, "level": 2, "intro_year": 1900},
        note="高架の貨物の駅。高架の床の中に収まる細いホームに、れんがの壁の倉庫と荷",
    ),
    **side_bridge("track"),
    **platforms("track"),
    **variants("track"),
    **old("track"),
    **old_platforms("track"),
    **halts("track"),
}
modern(STOPS)


def fmt(v):
    return str(v)


SNOW_ROW = 3  # シートの雪の絵の最初の行（道具の絵の行の下）


def column_of(o, i):
    """向き i の絵があるシートの列。16 通り（片側ホーム）は、0〜7 と 8〜15 を入れ替える（#1550）。"""
    layouts = o.get("layouts", LAYOUTS)
    return o.get("columns", range(layouts))[i ^ 8 if layouts == LAYOUTS else i]


def image(key, row, i, share=False):
    """夏（0）と雪（1）の 2 枚。雪の絵は、雪の気候と雪線の上で使われる（本体の季節の絵の選び方）。"""
    snow = row if share else row + SNOW_ROW
    return f"{{0: {key}.{row}.{i}, 1: {key}.{snow}.{i}}}"


def glow_image(key, i):
    """床の灯り（#1288）の絵。夏と雪。backimage の高さ 1 に置き、256px 下げて下の絵に重ねる。"""
    return f'{{0: "{key}_glow.0.{i},0,256", 1: "{key}_glow.1.{i},0,256"}}'


def table(key, o):
    layouts = o.get("layouts", LAYOUTS)
    lines = [
        HEADER,
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。",
        "obj: building",
        f"name: {o['name']}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
        "type: stop",
    ]
    for k, v in o["dat"].items():
        lines.append(f"{k}: {fmt(v)}")
    lines += [
        "noinfo: 1",
        "allow_underground: 2",
        f"dims: 1,1,{layouts}",
        f"icon: \"> {key}.2.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きの順は draw_stops.py の先頭に書いた",
    ]
    glow = o.get("glow")
    if glow:
        lines.insert(lines.index("noinfo: 1"), f"height_clearance: {o.get('clearance', 0)}  # 上に空けておく段数。"
                     + ("絵の上の端から数えた値（本体の式。32px で 1 段。#1463）" if o.get("clearance") else "床の灯りの絵を足す前に本体が絵から決めていた値")
                     + "（2 枚目の絵があると本体は数え直して高くする。#1288）")
    for i in range(layouts):   # 同じ絵を 2 つ以上の向きで使う駅は、columns の列が向きより少ない
        col = column_of(o, i)
        back = image(key, 0, col, col in o.get("summer_back", ()))
        upper = f", 1: {{0: {glow_image(key, col)}}}" if glow else ""
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {back}}}{upper}}}}}}}")
    lines.append("frontimage:")
    for i in range(layouts):
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {image(key, 1, column_of(o, i))}}}}}}}}}")
    return "\n".join(lines) + "\n"


def main():
    for key, o in STOPS.items():
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, o))


if __name__ == "__main__":
    main()
