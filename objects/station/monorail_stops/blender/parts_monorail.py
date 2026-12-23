"""モノレールの駅 2 種（地上・高架）の Blender モデルが共有する部品（#848）。MIT License。bpy の中だけで読み込む。

屋根・ベンチ・風よけ・時計・駅名の板・街灯・ホームの面は、標準軌の駅の部品（rail_stops/blender/parts_rail.py）をそのまま使う。
ここには、柱の上のホーム（床板・外の縁）とホームの上の物の置き方、台を支える柱と桁受けを書く。寸法は ../layout.py。
標準軌の駅と違い、手前の向きのホームは前の絵に入る（車両の床と同じ高さで、車両より手前にあるため）。
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "rail_stops", "blender"))
import parts_rail as R  # noqa: E402
import parts_station  # noqa: E402

# 標準軌の layout（parts_rail が "layout" の名前で読む）と名前がぶつからないように、別の名前で読む
_spec = importlib.util.spec_from_file_location("monorail_station_layout", os.path.join(HERE, "..", "layout.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)

ICON_PAINT = (0.040, 0.216, 0.162)     # 道具の絵の屋根の縁（前の絵の屋根の緑 (56, 128, 112) の線形の値）
parts_station.ICON_PAINT = ICON_PAINT

DECK_BOTTOM = D.PLATFORM_Z - D.DECK_M
ROOF_MID = (D.ROOF_C[0] + D.ROOF_C[1]) / 2


def deck(s):
    """柱の上のホーム。笠石・点字ブロック・目地・連なりの端の縁は標準軌の駅と同じ部品で、下面を DECK_BOTTOM にする。

    外の側はタイルの端まで届かず、下が空いているので、低い縁を付ける（ホームの側面から 0.02m 内側。目地の端と同じ平面にしない）。
    """
    c0, c1 = D.PLATFORM_C
    R.platform(s, c0, c1, D.PLATFORM_Z, DECK_BOTTOM, snow_back=0.0)
    a0 = -D.T + D.END_A if s.north else -D.T
    a1 = D.T - D.END_A if s.south else D.T
    s.B(a0, a1, c1 - D.KERB_M, c1 - 0.02, D.PLATFORM_Z, D.PLATFORM_Z + D.KERB_UP, s.M["coping"], name="outer_kerb")
    s.pile(a0, a1, c1 - D.KERB_M + 0.03, c1 - 0.05, D.PLATFORM_Z + D.KERB_UP, R.SN.AMOUNT["cap"], (False, False, False, False), name="snowkerb")   # 屋根の外の縁の雪


def scene(variant):
    """場面。道具の絵は、単独で置いた形（向き 6）。"""
    s = R.RailScene(variant)
    if s.icon:
        s.south = s.north = True
    return s


def furniture(s):
    """屋根とホームの上の物。並びは標準軌の旅客駅（rail_stops/blender/train_station.py）と同じで、隣のマスと屋根をつなぐ（#850）。

    街灯と駅名の板だけは c が違う: ホームの外の側は屋根の縁から 0.5m しか無い。
    街灯は桁の側に立てる。手前の向きでは屋根の奥に頭が出て、奥の向きでは屋根の手前に立つ。
    板は、手前の向きではホームの外の縁の上、奥の向きでは（外の縁だと屋根に隠れるので）桁の側の屋根の縁の外。
    """
    z = D.PLATFORM_Z
    c0, c1 = D.ROOF_C
    inner, outer = c0 + 0.7, c1 - 0.7
    post_a = R.D.TRAIN_POST_A

    def fixtures():
        """1 マス分。端の形は s.north・s.south（連なりの端か）で決まる。"""
        R.joined_roof(s, c0, c1, *D.ROOF_Z)
        R.posts(s, post_a, (inner, outer), z, D.ROOF_Z[0] - 0.06)
        R.screen(s, post_a[1] + 0.15, post_a[2] - 0.15, outer, z, 2.1)
        for a in R.D.TRAIN_BENCH_A:
            R.bench(s, a, outer + 0.1, z, 1)
            R.bench(s, a, inner - 0.1, z, -1)
        if s.far:
            R.name_board_side(s, R.D.TRAIN_SIGN_A, D.SIGN_FAR_C, z, D.SIGN_TOP)
        else:
            R.name_board_side(s, R.D.TRAIN_SIGN_A, D.SIGN_C, z + D.KERB_UP, D.SIGN_TOP)
        R.lamp_post(s, R.D.TRAIN_LAMP_A, D.LAMP_C, z, 3.1, -1.2)
        if s.south:
            R.clock(s, R.D.TRAIN_CLOCK_A, ROOF_MID, z, z + 2.15, 0.65)

    fixtures()
    s.neighbors(fixtures)


def column(s, a, c0, c1):
    """地上の駅の柱 1 本（地面から桁受けまで）と、根元の台。"""
    h = D.COLUMN_HALF
    s.B(a - h, a + h, c0, c1, 0.0, CAP_Z[0], s.M["post"], name="column")
    s.B(a - h - 0.12, a + h + 0.12, c0 - 0.12, c1 + 0.12, 0.0, 0.16, s.M["plat_side"], name="footing")


CAP_Z = (1.5, DECK_BOTTOM)             # 桁受け（柱の頭をつなぐ梁）の下面・上面


def cap_beam(s, a, c0, c1, half):
    """柱の頭をつなぐ桁受け（c の向き）。"""
    s.B(a - half, a + half, c0, c1, *CAP_Z, s.M["post"], name="cap_beam")
