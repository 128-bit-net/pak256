"""灰色の面が、ゲームの 16 ビットの色で赤紫や黄緑のまだらにならないようにする後処理（#901・#949）。MIT License。

本体は色を R・G・B とも 8 段きざみに落とすので、暖色寄りの灰色（R ≥ G > B）の広い面は、境目をまたぐ画素で 1 色だけ段がずれる。
描いた後の絵にかける（docs/blender-art.md）。検査は tools/test_greys.py と tools/test_air.py。

呼び方: 描くスクリプトは `level_art(絵, "city/town_buildings/townhall")`（objects/ からの道。拡張子なし）を呼ぶ。
その絵が既定の幅で直らないときは、下の EXCEPTIONS に値と理由を足す。表に無い絵は既定（差 16・R−G 5）。
"""

DEFAULT = (16, 5)  # (灰色とみなす RGB の差の上限, R と G の差の上限)

# 既定の幅では面の一部の画素だけが直って点が混ざる、などの絵（値と理由は、この表だけに書く）
EXCEPTIONS = {
    # 名前: (差の上限, R−G の上限)   # 理由
    "city/town_buildings/townhall": (12, 5),    # クリーム色の壁・柱型の差 13〜16 の画素だけが直り、灰色の点が混ざる
    "city/headquarters/hq_1": (18, 7),          # 敷石に、差 17〜18・R−G 6〜7 の画素が桃色の点で残る
    "city/headquarters/hq_2": (18, 7),          # 同上
    "city/headquarters/hq_3": (18, 7),          # 同上
    "industry/coal_chain/coal_mine": (12, 5),   # 日陰の土の差 13〜16 の画素だけが直り、灰緑の点が混ざる
    "station/ports/quay": (12, 5),              # 倉庫の茶色の壁（差 15〜18）の一部の画素だけが灰色に寄る
    "station/ports/pier": (4, 5),               # 杭は暗い木の茶色。色を変えない
    "station/ports/canal_wharf": (4, 5),        # 板の側面は暗い木の茶色。色を変えない
}


def level_greys(img, spread=DEFAULT[0], rg=DEFAULT[1]):
    """灰色の画素（RGB の差が spread 以下で R と G の差が rg 以下）だけを直す。物ごとに幅を変える絵は、下の level_art と EXCEPTIONS を使う。RGB か RGBA の絵を書き換えて返す。
    G が R より 1 段下がる画素は G を R の段の下限へ、B が G より 2 段下がる画素は B を 1 段下の下限へ上げる。"""
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, *a = px[x, y]
            if max(r, g, b) - min(r, g, b) <= spread and abs(r - g) <= rg:
                new_g = r & 0xF8 if r >> 3 > g >> 3 else g
                new_b = (new_g & 0xF8) - 8 if (new_g >> 3) - (b >> 3) >= 2 else b
                if (new_g, new_b) != (g, b):
                    px[x, y] = (r, new_g, new_b, *a)
    return img


def level_art(img, name):
    """name（objects/ からの道。拡張子なし）の絵に、表の幅で level_greys をかける。"""
    return level_greys(img, *EXCEPTIONS.get(name, DEFAULT))
