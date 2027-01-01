"""港（桟橋・岸壁・運河の船着き場・大型船の港）の表（.yaml）を書き出す（docs/stations.md の「港」・#154・#849）。MIT License。

絵（PNG）は Blender で描く（`render_ports.py`。モデルは `blender/`。docs/blender-art.md の「港」）。この道具は表だけを書く。
向きの決まりは `layout.py`、シートの並びは次のとおり:
- シートは 向きの数の列 × 5 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵、3・4 行 = 雪の後ろ・前。背の高い港はその下に、上の段の夏と雪の 2 行）。前の絵があるのは運河の船着き場だけで、ほかは 1 行が空。
  突堤（1×5）は升ごとの 5 行と道具の絵の行と、雪の 5 行。セルの名前は <名前>.<行>.<列>。
- 向き（桟橋・岸壁・突堤は 4 通り）は水のある側。本体の決まりで 0 = 南（+v。画面の左下）、1 = 東（+u。右下）、2 = 北（-v。右上）、
  3 = 西（-u。左上）。大型船の船着き場は 16 通り（layout.py）。

使い方:
    python -X utf8 objects/station/ports/draw_ports.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

PORTS = {
    "pier": dict(
        name="pak256_pier", level=5, type="habour", layouts=4, front=False,
        note="桟橋。水に面した 1 段の坂に建てる。坂の上から下る斜路と、杭の上の平らな板・待合",
    ),
    "quay": dict(
        name="pak256_quay", level=6,  # ゲームでは 5。makeobj 60.12 は type=dock の level を 1 引いて書く（docs/stations.md）
        type="dock", layouts=4, front=False,
        note="岸壁。水に面した平らな土地に建てる。地面の高さの舗装と、水の側の縁石・上屋・係船柱",
        glow=True, intro_year=1950,
    ),
    "canal_wharf": dict(
        name="pak256_canal_wharf", level=2, type="stop", layouts=8, front=True,
        note="運河の船着き場。運河の道の上に建てる。運河の両脇の板と待合の小屋",
        intro_year=1950,
    ),
    "large_berth": dict(
        name="pak256_large_berth", level=5, type="habour", layouts=16, front=False,
        note="大型船の船着き場。水に面した 1 段の坂に建てる 1 升。隣に並べると脇がつながる",
    ),
    "large_jetty": dict(
        name="pak256_large_jetty", level=5, type="habour", layouts=4, front=False, tiles=5, height_clearance=1,
        note="大型船の突堤。水に面した 1 段の坂から水の上へ 4 升のびる（1×5）",
        glow=True,
    ),
}


# 部品の入った別の種類（#1258）。並べて置く列の所々に混ぜる物で、性能は元の物と同じ。名前・説明・建てられる年だけが違う
PORTS.update({
    "quay_busy": dict(PORTS["quay"], name="pak256_quay_busy", intro_year=1950,
                      note="岸壁（荷役中）。岸壁にフォークリフトと荷を足した物"),
    # 上屋の無い岸壁（#1289）。列の繰り返しを減らすために混ぜる物で、性能も建てられる年も岸壁と同じ
    "quay_plain": dict(PORTS["quay"], name="pak256_quay_plain", glow=False, note="岸壁（舗装）。上屋の無い、舗装と係船柱だけの岸壁"),
    "quay_moor": dict(PORTS["quay"], name="pak256_quay_moor", note="岸壁（係船具）。舗装の岸壁に、係船の綱・車止め・柱の灯を足した物"),
    # 荷役のクレーンが載った岸壁（#1393）
    "quay_crane": dict(PORTS["quay"], name="pak256_quay_crane", height_clearance=4, tall=(2, 3), note="岸壁（クレーン）。舗装の岸壁に、旋回式の腕のクレーンを載せた物"),
    "large_berth_busy": dict(PORTS["large_berth"], name="pak256_large_berth_busy", intro_year=1950,
                             note="大型船の船着き場（荷役中）。大型船の船着き場に荷の山とパレットを足した物"),
})


# 上屋の無い 2 種とクレーンは 1900 年からのまま。上屋のある岸壁は 1950 年からで、1949 年まではれんがの上屋（#1476）
for _k in ("quay_plain", "quay_moor", "quay_crane"):
    PORTS[_k]["intro_year"] = 1900
PORTS["quay_brick"] = dict(PORTS["quay"], name="pak256_quay_brick", intro_year=1900, retire_year=1950,
                           note="岸壁（れんがの上屋）。水の側の縁石・れんがの上屋・係船柱")

# 運河の船着き場の 1949 年までの古い姿（#1725）。今の物は 1950 年から
PORTS["canal_wharf_brick"] = dict(PORTS["canal_wharf"], name="pak256_canal_wharf_brick", intro_year=1900, retire_year=1950,
                                note="運河の船着き場（れんが）。1949 年までの姿: れんがの待合の小屋・鉄の灯籠・木の板")


def icon_row(port):
    """シートの道具の絵の行。1 升の港は後ろ・前・道具の 3 行、長い港は升ごとの行と道具の行。"""
    return port.get("tiles", 1) if port.get("tiles", 1) > 1 else 2


def image(key, row, i):
    """夏（0）と雪（1）の 2 枚。雪の絵は道具の絵の行の下に、夏と同じ並びで置く。"""
    return f"{{0: {key}.{row}.{i}, 1: {key}.{icon_row(PORTS[key]) + 1 + row}.{i}}}"


def upper_row(port):
    """背の高い港（tall）の上の段（backimage の高さ 1）の夏の行。雪は次の行。雪の後ろ・前の行の下に置く。"""
    return (icon_row(port) + 1) * 2 - 1


def glow_image(key, i, k=0, height=1):
    """床の灯り（#1288）の絵。夏と雪（光の絵は、夏の升の行の下に雪の行）。backimage の高さ height に置き、height 段ぶん下げて下の絵に重ねる。"""
    snow = k + PORTS[key].get("tiles", 1)
    down = 256 * height
    return f'{{0: "{key}_glow.{k}.{i},0,{down}", 1: "{key}_glow.{snow}.{i},0,{down}"}}'


def table(key, o):
    lines = [
        "# 港（docs/stations.md の「港」）。この表は draw_ports.py が書き出し、PNG は render_ports.py が Blender で描く。",
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。",
        "obj: building",
        f"name: {o['name']}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
        f"type: {o['type']}",
    ]
    if o["type"] == "stop":
        lines.append("waytype: water")
    if o.get("glow"):
        why = ("絵の上の端から数えた値（本体の式。32px で 1 段。#1463）" if o.get("tall") or o.get("height_clearance")
               else "床の灯りの絵を足す前に本体が絵から決めていた値")
        lines.append(f"height_clearance: {o.get('height_clearance', 0)}  # 上に空けておく段数。{why}（2 枚目の絵があると本体は数え直して高くする。#1288）")
    lines += [
        "enables_pax: 1",
        "enables_post: 1",
        "enables_ware: 1",
        f"level: {o['level']}",  # pak128 の同じ役の港の値（docs/stations.md）
        f"intro_year: {o.get('intro_year', 1900)}",
        *([f"retire_year: {o['retire_year']}"] if "retire_year" in o else []),
        "noinfo: 1",
        f"dims: 1,{o.get('tiles', 1)},{o['layouts']}",
        f"icon: \"> {key}.{icon_row(o)}.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]",
    ]
    tiles = o.get("tiles", 1)
    for i in range(o["layouts"]):
        if tiles == 1:
            upper = ""
            # 本体は空の高さより上を読まないので、光の絵は上の段の絵がある向きだけ高さ 2、ほかは高さ 1 に置く
            height = 1
            if i in o.get("tall", ()):
                up = upper_row(o)
                upper = f", 1: {{0: {{0: {key}.{up}.{i}, 1: {key}.{up + 1}.{i}}}}}"
                height = 2
            if o.get("glow"):
                upper += f", {height}: {{0: {glow_image(key, i, height=height)}}}"
            lines.append(f"  {i}: {{0: {{0: {{0: {{0: {image(key, 0, i)}}}{upper}}}}}}}")
            continue
        # 長い港は、奇数の向きで本体が縦横を入れ替える。北・西の向きは、坂の升が並びの終わりになる
        cells = {}
        for k in range(tiles):
            pos = k if i < 2 else tiles - 1 - k
            y, x = (pos, 0) if i % 2 == 0 else (0, pos)
            upper = f", 1: {{0: {glow_image(key, i, k)}}}" if o.get("glow") else ""
            cells.setdefault(y, {})[x] = f"0: {{0: {image(key, k, i)}}}{upper}"
        rows = ", ".join(
            f"{y}: {{" + ", ".join(f"{x}: {{{cell}}}" for x, cell in sorted(row.items())) + "}"
            for y, row in sorted(cells.items()))
        lines.append(f"  {i}: {{{rows}}}")
    if o["front"]:
        lines.append("frontimage:")
        for i in range(o["layouts"]):
            lines.append(f"  {i}: {{0: {{0: {{0: {{0: {image(key, 1, i)}}}}}}}}}")
    return "\n".join(lines) + "\n"


def main():
    for key, o in PORTS.items():
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, o))
        print("wrote", o["name"])


if __name__ == "__main__":
    main()
