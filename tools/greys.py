"""灰色の面が、ゲームの 16 ビットの色で赤紫や黄緑のまだらにならないようにする後処理（#901・#949）。MIT License。

本体は色を R・G・B とも 8 段きざみに落とすので、暖色寄りの灰色（R ≥ G > B）の広い面は、境目をまたぐ画素で 1 色だけ段がずれる。
描いた後の絵にかける（docs/blender-art.md）。描くスクリプトが読み込み、検査は tools/test_greys.py と tools/test_air.py。
"""


def level_greys(img, spread=16, rg=5):
    """灰色の画素（RGB の差が spread 以下で R と G の差が rg 以下）だけを直す。spread と rg は、面の一部だけが直って点が混ざる絵で変える（呼ぶ側に理由を書く）。RGB か RGBA の絵を書き換えて返す。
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
