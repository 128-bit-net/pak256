"""煙 4 種の値（docs/smoke.md）。draw_smoke.py（dat と印）・blender/ のモデルと縮め方・検査が読む。MIT License。

長さはゲームの px。radius・thick・alpha は「出た所から消えるまで」を等分した時点の値で、frames 個のコマの値は間を直線で補う（frame_values）。
コマ数を変えても、時間あたりの広がり方と薄れ方は変わらない。

- center: セル（256）の中の粒の中心。出る位置を決める（docs/smoke.md）
- radius: 粒の半径。
- thick: 煙の濃さ（半径 1 つ分を進む間に減る量）。小さいほど光が中まで入り、陰影がやわらかい
- alpha: いちばん濃い所の不透明度（0〜1）
- thin: 陰影で透かす側。"dark" は描いた絵の暗い所、"light" は明るい所を、少し透かす
- color: 煙の色（赤と青は 32 の倍数、緑は 16 の倍数）。本体が半透明の色をこの刻みに落とすので、色は 1 段だけにして、陰影は不透明度で出す。
  煙突と蒸気は、雪（明るい青みの灰色）の上でも見える暗さにしてある
- seed: 模様の番号
"""
CELL = 256

SMOKES = [
    {
        "name": "pak256_smoke_chimney", "stem": "chimney", "title": "煙突の煙（工場）", "center": (128, 128), "frames": 10,
        "radius": (13, 18, 23, 28, 33, 37), "thick": (2.2, 2.0, 1.7, 1.3, 0.95, 0.65),
        "alpha": (0.96, 0.95, 0.92, 0.84, 0.68, 0.42), "thin": "dark", "color": (160, 160, 160), "seed": 3.0,
    },
    {
        "name": "pak256_smoke_diesel", "stem": "diesel", "title": "ディーゼルの車両の排気", "center": (128, 192), "frames": 8,
        "radius": (8, 12, 15, 18, 22), "thick": (2.2, 1.8, 1.4, 1.0, 0.6),
        "alpha": (0.90, 0.78, 0.61, 0.42, 0.22), "thin": "light", "color": (64, 64, 64), "seed": 11.0,
    },
    {
        "name": "pak256_smoke_steam", "stem": "steam", "title": "蒸気機関車の煙", "center": (128, 176), "frames": 8,
        "radius": (9, 14, 19, 24, 29), "thick": (2.4, 2.1, 1.7, 1.2, 0.75),
        "alpha": (0.96, 0.95, 0.89, 0.74, 0.48), "thin": "dark", "color": (160, 160, 160), "seed": 23.0,
    },
    {
        "name": "pak256_smoke_ship", "stem": "ship", "title": "船の排気", "center": (128, 180), "frames": 8,
        "radius": (10, 15, 20, 24, 28), "thick": (2.2, 1.9, 1.5, 1.1, 0.7),
        "alpha": (0.92, 0.83, 0.68, 0.49, 0.26), "thin": "light", "color": (64, 64, 64), "seed": 37.0,
    },
]
BY_STEM = {s["stem"]: s for s in SMOKES}


def share(spec, index):
    """コマの時点（0 = 最初のコマ、1 = 最後のコマ）。"""
    return index / (spec["frames"] - 1)


def frame_values(spec, key):
    """spec[key]（等分した時点の値）を、コマごとの値に補う。"""
    keys, out = spec[key], []
    for i in range(spec["frames"]):
        at = share(spec, i) * (len(keys) - 1)
        k = min(int(at), len(keys) - 2)
        out.append(keys[k] + (keys[k + 1] - keys[k]) * (at - k))
    return out
