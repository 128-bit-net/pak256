"""高架の駅の階段と入口（付属の建物。1×1。#1693）の表（.yaml）を書き出す（docs/stations.md）。MIT License。

PNG は blender/render_stairs.py（Blender）が描く。向きと寸法は stairs_layout.py。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/station/station_stairs/draw_stairs.py

- `type: extension`（駅の隣の地面に建てる）。高架の駅の升の隣で、向きを選ばずに置くと本体が駅の側を選ぶ。
- waytype は、それぞれの鉄道の道具の窓に出る。モノレールの駅はホームが片側だけなので、線路の側（beam。桁の下をくぐる）とホームの側（deck。ホームの縁へ届く）の 2 つ。
- シートの列 = 向き。行 = 0・1 建物（夏・雪）、2・3 夜の灯り（夏・雪。半透明の光る色。frontimage）、4 行 0 列 = 道具の絵。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUTS = 4
BACK, FRONT, ICON = 0, 2, 4      # シートの行（BACK・FRONT は + 季節）
SEASONS = ("summer", "snow")

# 名前 → 表の値。1900 年ごろの古い姿（old）は、1950 年に今の物（station_stairs）と入れ替わる。モノレールは車両と同じ 1930 年から
STAIRS = {
    "monorail_station_stairs_beam": dict(note="高架のモノレールの駅の階段（線路の側）。床は 5.20m で、桁の下をくぐる", waytype="monorail_track", post=False, intro=1930),
    "monorail_station_stairs_deck": dict(note="高架のモノレールの駅の階段（ホームの側）。床は 13.18m", waytype="monorail_track", post=False, intro=1930),
    "station_stairs": dict(note="高架の駅の階段。コンクリートの柱と鋼の桁、折板の屋根の渡り", waytype="track", post=True, intro=1950),
    "station_stairs_old": dict(note="高架の駅の階段（1949 年まで）。れんがの塔と鉄骨に木の段、格子の渡り", waytype="track", post=True, intro=1900, retire=1950),
    "station_stairs_elevator": dict(note="高架の駅のエレベーター。ガラスの塔と鋼の階段、丸い屋根の渡り", waytype="track", post=True, intro=1990, level=2),
}
LEVEL = 1                        # 駅前広場の部品と同じ。エレベーターの姿は 2（行の level）


def images(key, row):
    out = []
    for i in range(LAYOUTS):
        seasons = ", ".join(f"{s}: {key}.{row + s}.{i}" for s in range(len(SEASONS)))
        out.append(f"  {i}:")
        out.append(f"    0: {{0: {{0: {{0: {{{seasons}}}}}}}}}")
    return out


def table(key):
    o = STAIRS[key]
    lines = [
        "# 高架の駅の階段（docs/stations.md）。この表は draw_stairs.py、PNG は blender/render_stairs.py が書き出す。",
        "obj: building",
        f"name: pak256_{key}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
        "type: extension",
        f"waytype: {o['waytype']}",
        "enables_pax: 1",
    ]
    if o["post"]:
        lines.append("enables_post: 1")
    lines += [f"level: {o.get('level', LEVEL)}", f"intro_year: {o['intro']}"]
    if "retire" in o:
        lines.append(f"retire_year: {o['retire']}")
    lines += [
        "needs_ground: 1",
        "noinfo: 1",
        f"dims: 1,1,{LAYOUTS}",
        f"icon: \"> {key}.{ICON}.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きは駅のある側（0 北・1 西・2 南・3 東）",
        *images(key, BACK),
        "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ",
        *images(key, FRONT),
    ]
    return "\n".join(lines) + "\n"


def main():
    for key in STAIRS:
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key))


if __name__ == "__main__":
    main()
