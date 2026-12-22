"""木の表（.yaml）を書き出す（docs/trees.md）。MIT License。絵は blender/render_trees.py が Blender で描く。

- 種類: 温帯（ケヤキ・スギ・シラカバ）、地中海（カサマツ）、熱帯（ヤシ・パンヤ）、砂漠（アカシア）、
  ツンドラ・極地（トウヒ）。種類ごとの値（SPECIES）は、絵のモデル（blender/trees.py）と描くスクリプトもここから読む。
- 縮尺（docs/concept.md の 3 章 C）: 1 タイル = 16 単位 × 1.65m = 26.4m。256px のタイルの菱形から、
  地面の距離は 1m = 約 6.9px、高さは 1m = 約 5.9px（2:1 の斜め上からの見え方で、高さは 0.866 倍）。
  どちらも規格の 6.86px・5.94px（サイトの「縮尺と大きさ」）を 2 桁に丸めた値（#517）。木の高さと幅は、この値で px に直して合わせる。
- 木の育ち age 0〜4 は、高さと幅を 0.2・0.4・0.6・0.8・1.0 倍にする。
- シートは、256px のセルを横に age の 5 つ、縦に「見た目（looks）」の数だけ並べる。
  根元はセルの (128, 192)（地面の菱形の中心。docs/ground.md）。
- 季節: 本体の season は 0 夏・1 秋・2 冬・3 春・4 雪（雪線の上・極地）。seasons=5 の木は season ごとに
  見た目を持ち、seasons=2 の木は 0 夏（ふだん）と 1 雪だけを持つ（本体は雪のときだけ 1 を使う）。
  どの season がどの見た目の行を引くかは、種類ごとの season_map に書いてある。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/scenery/trees/draw_trees.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CELL = 256
AGES = 5
PX_H = 5.9  # 高さ 1m の px
PX_W = 6.9  # 地面の距離 1m の px
BASE = (128, 192)  # 根元（タイルの中心）

# 種類ごとの決め事。
#   name・height（成木の高さ m）・width（樹冠の幅 m）・weight（distributionweight）・climates（dat に書く気候）
#   looks: シートの行の見た目の並び。season_map: season 0〜4（seasons=2 は 0・1）が引く行
#   deciduous: 冬・雪で葉を落とす
FIVE = dict(looks=["summer", "autumn", "winter", "spring", "snow"], season_map=[0, 1, 2, 3, 4], deciduous=True)
CONIFER = dict(looks=["summer", "winter", "snow"], season_map=[0, 0, 1, 0, 2], deciduous=False)
TWO = dict(looks=["summer", "snow"], season_map=[0, 1], deciduous=False)
SPECIES = {
    "zelkova": dict(name="pak256_zelkova", height=18.0, width=13.0, weight=2, climates="temperate", **FIVE),
    "cedar": dict(name="pak256_cedar", height=24.0, width=7.0, weight=2, climates="temperate", **CONIFER),
    "birch": dict(name="pak256_birch", height=14.0, width=5.0, weight=1, climates="temperate", **FIVE),
    "pine": dict(name="pak256_pine", height=16.0, width=10.0, weight=2, climates="mediterran", **TWO),
    "palm": dict(name="pak256_palm", height=14.0, width=8.0, weight=2, climates="tropic", **TWO),
    "kapok": dict(name="pak256_kapok", height=22.0, width=12.0, weight=2, climates="tropic", **TWO),
    "acacia": dict(name="pak256_acacia", height=8.0, width=10.0, weight=1, climates="desert", **TWO),
    "spruce": dict(name="pak256_spruce", height=12.0, width=5.0, weight=2, climates="tundra,arctic", **CONIFER),
}


def table(species):
    s = SPECIES[species]
    n = len(s["season_map"])
    lines = [
        "obj: tree",
        f"name: {s['name']}",
        "copyright: pak256.LongScale チーム",
        f"climates: {s['climates']}",
        f"distributionweight: {s['weight']}",
        f"seasons: {n}",
        "image:            # image[age][season]。絵は blender/render_trees.py が描く。season は 0 夏・1 秋・2 冬・3 春・4 雪（seasons=2 は 0 夏・1 雪）",
    ]
    for age in range(AGES):
        refs = ", ".join(f"{i}: {species}.{row}.{age}" for i, row in enumerate(s["season_map"]))
        lines.append(f"  {age}: {{{refs}}}")
    return "\n".join(lines) + "\n"


def main():
    heights = "・".join(f"{k} {v['height']:g}m" for k, v in SPECIES.items())
    header = (
        "# 木。この表は draw_trees.py が書き出し、PNG は blender/render_trees.py が Blender で描く。直すときはスクリプトを直して流し直す。\n"
        f"# 1 タイル = 26.4m の縮尺で、成木の高さは {heights}（docs/trees.md）。\n"
    )
    for species in SPECIES:
        with open(os.path.join(HERE, f"{species}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(header + table(species))


if __name__ == "__main__":
    main()
