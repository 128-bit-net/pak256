"""コンクリートの道の精細化のラウンドの案（#1530）。MIT License。

案はどれも土台（BASE）への上書き。PICKS[観点][案] が上書きする値で、案の 0 は土台のまま。BASE はラウンドの時点の
tools/ami_way_surface.py の MIDS["concrete"] で、本番の値を変えても同じ案を描き直せるように、ここに写してある。
選ばれた組は 1=1,2=2,3=1,5=1（ほかは 0）。本番の MIDS["concrete"] は、この組に十字・丁字の中央の細い轍（cross_track）を足した物。
色の値は、版の色からの差（引く値）。8 で 1 段（本体の色は 8 段きざみ）。
"""
ASPECT = {1: "横の目地の濃さ", 2: "縦の目地と中央", 3: "版の割り", 4: "版ごとの明るさの差", 5: "轍", 6: "面の明るさと色", 7: "交差点の版の割り", 9: "版の縁"}
LABEL = {(1, 1): "少し弱く", (1, 2): "もっと弱く", (2, 1): "破線を弱い線に", (2, 2): "破線なし・縦の目地だけ", (3, 1): "升に 3 枚", (3, 2): "升に 2 枚",
         (4, 1): "まだらに 1 段", (4, 2): "版の全体を 1 段", (5, 1): "薄い 2 本", (5, 2): "中央寄りの摩耗", (6, 1): "少し暗く", (6, 2): "暖かい灰",
         (7, 1): "対角で割る", (7, 2): "中央を 1 枚に", (9, 1): "面取りの明るい線", (9, 2): "路肩際の土"}
WHITE = (250, 250, 246)
BASE = dict(slab=(140, 139, 131), joint=(56, 56, 53), seam=(64, 64, 60), rut=(9, 9, 9), stain=(16, 17, 19),
            wet=(116, 116, 116), wet_joint=(32, 32, 32), wet_seam=(40, 40, 40),
            slabs=(4, 3), dash=(WHITE, 4, 3, 0.0), tracks=((4.0, 5.9), 0.80), cross_track=None, cross_rut=1.0, tone=None, center="quarter", bevel=0, soil=None,
            level="all", curb=None, crosswalk=False, only=("asphalt", "line"))
PICKS = {
    1: {1: dict(joint=(40, 40, 38), wet_joint=(24, 24, 24)),
        2: dict(joint=(24, 24, 23), wet_joint=(16, 16, 16))},
    2: {1: dict(dash=((188, 188, 184), 4, 3, 0.0), seam=(40, 40, 38), wet_seam=(24, 24, 24)),
        2: dict(dash=None, seam=(48, 48, 45), wet_seam=(32, 32, 32))},
    # 目地は升の辺から半枚の所に置くので、どの枚数でも、升の境をまたぐ版が 1 枚になり、間隔がそろう。破線は目地に掛からない本数とずれにする
    3: {1: dict(slabs=(3, 2), dash=(WHITE, 3, 2, 0.0)),
        2: dict(slabs=(2, 2), dash=(WHITE, 4, 4, 0.5))},
    4: {1: dict(tone=(8, True)),
        2: dict(tone=(8, False))},
    5: {1: dict(tracks=((4.0, 5.9), 0.27), rut=(9, 9, 9), cross_rut=0.0),
        2: dict(tracks=((3.0,), 0.75), rut=(16, 16, 17), cross_rut=0.5)},
    6: {1: dict(slab=(124, 123, 115)),
        2: dict(slab=(148, 140, 123))},
    7: {1: dict(center="diagonal"),
        2: dict(center="single")},
    9: {1: dict(bevel=12),
        2: dict(soil=((22, 27, 38), 0.24, 0.42))},
}


def parse(text):
    """"1=2,5=1" → {1: 2, 5: 1}。"土台" と空は {}"""
    out = {}
    for item in [] if text in ("", "土台", "base") else text.split(","):
        k, v = (int(n) for n in item.split("="))
        if v and v not in PICKS.get(k, {}):
            raise SystemExit(f"無い案: {item}（観点は {sorted(PICKS)}、案は 0〜2）")
        if v:
            out[k] = v
    return out


def folder(text):
    """build/concrete/ の下のフォルダの名前"""
    return "_".join(f"{k}-{v}" for k, v in sorted(parse(text).items())) or "base"


def look(text):
    """土台に案を重ねた値。破線の色（観点 2）と本数（観点 3）は、両方を生かす"""
    picks, out = parse(text), dict(BASE)
    for k, v in sorted(picks.items()):
        out.update(PICKS[k][v])
    if picks.get(2) and picks.get(3):
        color = PICKS[2][picks[2]]["dash"]
        out["dash"] = color and (color[0], *PICKS[3][picks[3]]["dash"][1:])
    return out
