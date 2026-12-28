"""港の護岸の部品（停留所の付属の建物。1×1。#1392）の寸法と物の一覧。MIT License。bpy も Pillow も読み込まない。表を書く draw_seawall.py と Blender のモデル（blender/）が読む。

長さはメートル。x = 升の画面右下の向き、y = 画面左下の向き、z = 上。升の中心が原点。
向きは水のある側。1 辺の物は 0 = +y（南）、1 = +x（東）、2 = -y（北）、3 = -x（西）。角は 0 = 南と東、1 = 東と北、2 = 北と西、3 = 西と南。
床は回さず、ゲームの座標のまま描く（隣り合う升の目地がつながる）。縁石と柵は水の側の升の辺に寄せ、升の幅いっぱいに置く。
"""
TILE = 26.4
T = TILE / 2
LAYOUTS = 4
SEASONS = ("summer", "snow")
PAVE_Z = 0.05                    # 舗装の面
PAD = 1.65                       # 陸の側の舗装を升の外まで描く幅（絵は升の地面の画素で切り抜く。水の側には描かない）

# 縁石（作業の岸）。継ぎ目は升を割り切る間で、升の境を避けて半分ずらす
KERB_W, KERB_H, KERB_BLOCK = 0.60, 0.36, TILE / 8
BOLLARD_D = 1.95                 # 係船柱の中心の、水の側の辺からの遠さ
# 柵（散歩道）。低い笠石の上に立てる。柱は升の境を避けて半分ずらす（境に立てると、隣の升の柱と重なって太く見える）
COPE_W, COPE_H = 0.50, 0.16
RAIL_D, RAIL_H, POST_STEP = 0.25, 1.15, TILE / 12
RAILED = (0, 1)                  # 柵を立てる辺（南・東）。北と西は、坂の岸で本体が奥の辺に自分の柵を描くので、笠石だけにする
FURNITURE_D = 3.0                # 灯とベンチの中心の、水の側の辺からの遠さ

# 名前 → 床と縁の種類・角か（None は水の辺が無い無地の舗装）・上の物・夜の灯りの有無
SEAWALLS = {
    "seawall_curb": dict(kind="quay", corner=False, item="bollards", lit=False, note="港の護岸（荷さばき場の舗装と、水の側の縁石）"),
    "seawall_curb_corner": dict(kind="quay", corner=True, item="bollards", lit=False, note="港の護岸の角（水が 2 辺。縁石は L の形）"),
    "seawall_fence": dict(kind="promenade", corner=False, item="lamp", lit=True, note="水ぎわの散歩道（平板の舗装と、水の側の笠石と柵。北と西は笠石だけ。街灯 1 本。夜は足元が明るい）"),
    "seawall_fence_corner": dict(kind="promenade", corner=True, item="bench", lit=False, note="水ぎわの散歩道の角（水が 2 辺。柵は南と東の辺だけ。水を向いたベンチ 1 脚）"),
    "seawall_paving": dict(kind="promenade", corner=None, item=None, lit=False, tool=False,  # 道具の並びに出さない（#1470）
                           note="水ぎわの散歩道の舗装（無地）。道具の並びには出さず、前の版で置いた物のために残す（#1470）"),
}
INTRO_YEAR = 1900
LEVEL = 1


def sides(key, layout):
    """水のある辺の番号（0 南・1 東・2 北・3 西）。無地の舗装は空。"""
    corner = SEAWALLS[key]["corner"]
    if corner is None:
        return ()
    return (layout, (layout + 1) % 4) if corner else (layout,)


def rows(key):
    """シートの行: (建物の夏, 夜の灯りの夏か None, 道具の絵)。雪は夏の次の行。"""
    return (0, 2, 4) if SEAWALLS[key]["lit"] else (0, None, 2)
