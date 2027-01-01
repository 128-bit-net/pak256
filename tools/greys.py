"""灰色の面が、ゲームの 16 ビットの色で赤紫や黄緑のまだらにならないようにする後処理（#901・#949）。MIT License。

本体は色を R・G・B とも 8 段きざみに落とすので、暖色寄りの灰色（R ≥ G > B）の広い面は、境目をまたぐ画素で 1 色だけ段がずれる。
描いた後の絵にかける（docs/blender-art.md）。検査は tools/test_greys.py と tools/test_air.py。

numpy が要る。

呼び方: 描くスクリプトは `level_art(絵, "city/town_buildings/townhall")`（objects/ からの道。拡張子なし）を呼ぶ。
その絵が既定の幅で直らないときは、下の EXCEPTIONS に値と理由を足す。表に無い絵は既定（差 16・R−G 5）。
緑寄りのまだらも出る面（道のコンクリートなど）は、level_steps（RGB の配列を受け取る。numpy が要る）を使う。道は ami_way_hooks の LEVEL_KINDS（シートの全部）か DECK_KINDS（部品のマスクの中）の kind に掛かる。
"""

DEFAULT = (16, 5)  # (灰色とみなす RGB の差の上限, R と G の差の上限)

# 既定の幅では面の一部の画素だけが直って点が混ざる、などの絵（値と理由は、この表だけに書く）
EXCEPTIONS = {
    # 名前: (差の上限, R−G の上限)   # 理由
    "city/town_buildings/townhall": (12, 5),    # クリーム色の壁・柱型の差 13〜16 の画素だけが直り、灰色の点が混ざる
    "city/town_buildings/townhall_2": (12, 5),  # 役場と同じ壁
    "city/town_buildings/townhall_3": (12, 5),  # 同上
    "city/town_buildings/office_campanile": (18, 7),   # 2x2 の大きな建物と同じ壁と敷石
    "city/town_buildings/office_slant": (18, 7),       # 同上
    "city/headquarters/hq_1": (18, 7),          # 敷石に、差 17〜18・R−G 6〜7 の画素が桃色の点で残る
    "city/headquarters/hq_2": (18, 7),          # 同上
    "city/headquarters/hq_3": (18, 7),          # 同上
    "city/large_buildings/department_store_arcade": (18, 7),   # 同上（本社と同じ敷石）
    "city/large_buildings/office_tower_white": (18, 7),        # 同上
    "city/large_buildings/department_store_rooftop": (18, 7),  # 同上
    "city/large_buildings/office_tower_twin": (18, 7),         # 同上
    "city/large_buildings/department_store_corner": (18, 7),   # 同上
    "city/large_buildings/office_tower_curved": (18, 7),       # 同上
    "city/town_blocks/row_shops": (18, 7),      # 同上（本社と同じ敷石）
    "city/town_blocks/corner_l": (18, 7),       # 同上
    "city/town_towers/twin_towers": (18, 7),    # 同上
    "city/town_towers/slab_flats": (18, 7),     # 同上
    "industry/coal_chain/coal_mine": (12, 5),   # 日陰の土の差 13〜16 の画素だけが直り、灰緑の点が混ざる
    "station/ports/quay": (12, 5),              # 倉庫の茶色の壁（差 15〜18）の一部の画素だけが灰色に寄る
    "station/ports/quay_brick": (12, 5),        # 岸壁と同じ床（れんがの上屋。#1476）
    "station/ports/quay_plain": (12, 5),        # 岸壁と同じ床。幅を変えると升の境で色がずれる
    "station/ports/quay_crane": (12, 5),
    "station/ports/quay_moor": (12, 5),         # 同上
    "station/ports/pier": (4, 5),               # 杭は暗い木の茶色。色を変えない
    "station/ports/canal_wharf": (4, 5),        # 板の側面は暗い木の茶色。色を変えない
    "station/ports/canal_wharf_brick": (4, 5),  # 今の船着き場と同じ板（#1725）
}


def level_greys(img, spread=DEFAULT[0], rg=DEFAULT[1]):
    """灰色の画素（RGB の差が spread 以下で R と G の差が rg 以下）だけを直す。物ごとに幅を変える絵は、下の level_art と EXCEPTIONS を使う。RGB か RGBA の絵を書き換えて返す。
    G が R より 1 段下がる画素は G を R の段の下限へ、B が G より 2 段下がる画素は B を 1 段下の下限へ上げる。"""
    import numpy as np
    from PIL import Image

    a = np.array(img)                   # (高さ, 幅, 3 か 4) の写し
    v = a[..., :3].astype(np.int32)
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    grey = (v.max(axis=2) - v.min(axis=2) <= spread) & (np.abs(r - g) <= rg)
    new_g = np.where(r >> 3 > g >> 3, r & 0xF8, g)
    new_b = np.where((new_g >> 3) - (b >> 3) >= 2, (new_g & 0xF8) - 8, b)
    change = grey & ((new_g != g) | (new_b != b))
    if change.any():
        a[..., 1][change] = new_g[change]
        a[..., 2][change] = new_b[change]
        img.paste(Image.fromarray(a, img.mode))
    return img


def level_art(img, name):
    """name（objects/ からの道。拡張子なし）の絵に、表の幅で level_greys をかける。"""
    return level_greys(img, *EXCEPTIONS.get(name, DEFAULT))


# 本体が夜に光らせる、R = G = B の特殊色。灰色をそろえた結果がちょうどこの色になると、桁が光る
GLOWING_GREYS = (0x4D, 0x6B, 0x9B, 0xB3, 0xC9, 0xDF)


def level_steps(rgb, clear=(231, 255, 255), tidy=False):
    """灰色の画素の色味を、本体の 8 段きざみの色でそろえる（#942）。rgb は (高さ, 幅, 3) の uint8 の配列。描いた後の安全網。
    本体は R・G・B を別々に 8 段へ切り捨てるので、灰色の濃淡の境で 1 色だけ段がずれ、赤紫や緑のまだらになる。明るさの段は緑で決め、
    赤と青は、緑との差を 8 段に丸めて足す。差は面ごとにほぼ同じなので、色味は変わらず、段は 3 色そろって変わる。
    上の level_greys は赤紫に寄る画素だけを直し、緑が 1 段上に出るまだら（コンクリートの日陰の面）は残る。そういう絵はこちらを使う。
    tidy は、周りの段にそろえた点の、段の中の端数（下の 3 ビット。ゲームの画面では見えない）も、元の値に近い側の端にする。
    省くと元の端数のまま残り、シートの上では点に見える。"""
    import numpy as np

    v = rgb.astype(np.int32)
    grey = (v.max(axis=2) - v.min(axis=2) <= 24) & (v != clear).any(axis=2)
    level = v[..., 1] >> 3
    for _ in range(2):  # 濃淡の境に散る 1 画素の点（1 段だけの差）を、周りの段にそろえる。線の上の画素（向かい合う隣が同じ段）は残す
        pad = np.pad(np.where(grey, level, -9), 1, constant_values=-9)
        h, w = level.shape
        ring = np.stack([pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy, dx in
                         ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))])
        same = ring == level
        line = (same[:4] & same[4:]).any(axis=0)
        for step in (-1, 1):
            around = (ring == level + step).sum(axis=0)
            level = np.where(grey & ~line & (same.sum(axis=0) <= 2) & (around >= 5), level + step, level)
    low = v[..., 1] & 7
    if tidy:
        low = np.where(level < v[..., 1] >> 3, 7, np.where(level > v[..., 1] >> 3, 0, low))
    level = level * 8
    out = v.copy()
    for ch in (0, 2):
        out[..., ch] = np.clip(level + ((v[..., ch] - v[..., 1] + 4) // 8) * 8, 0, 248) + low
    out[..., 1] = level + low
    glow = np.isin(out[..., 1], GLOWING_GREYS) & (out[..., 0] == out[..., 1]) & (out[..., 1] == out[..., 2])
    out[..., 2] = np.where(glow, out[..., 2] - 1, out[..., 2])  # 8 段の中の 1 だけずらす（見える色は同じ）
    out = np.where(grey[..., None], out, v)
    return out.astype(np.uint8)
