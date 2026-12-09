"""モノレールの駅の絵と表を書き出す（docs/stations.md の「モノレールの駅」・#156）。MIT License。絵は簡単な物（箱を数式で描いた物）。

向きの絵・シートの並び・道具の絵・表の形は、線路の駅の道具（objects/station/rail_stops/draw_stops.py）を読んで使う。
違うのは、ホームを跨座式の車両の床の高さ（地面から 2.4m）に、柱の上の台として置くこと。ホームは車両より手前にあるので、前の絵に描く。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/station/monorail_stops/draw_stops.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_R = os.path.join(os.path.dirname(HERE), "rail_stops", "draw_stops.py")
_spec = importlib.util.spec_from_file_location("rail_draw_stops", _R)
rs = importlib.util.module_from_spec(_spec)
sys.modules["rail_draw_stops"] = rs
_spec.loader.exec_module(rs)

# ホームの上面の高さ（m）。車両の床（draw_monorail.py の FLOOR_M 2.0 × 高さの倍率 1.2）に合わせる
PLATFORM_Z = 2.4
DECK_M = 0.4  # ホームの床板の厚み
# 軸に直交する c の範囲。車両の車体は c = 0.42〜0.58
NEAR = (0.62, 0.96)
ROOF = (56, 128, 112)
DECK = (176, 174, 168)


def station_back(cv, axis, s, n):
    """後ろの絵: ホームの奥側の柱（車両の下と奥）。"""
    for a in (0.08, 0.5, 0.92):
        rs.box_a_c(cv, axis, a - 0.015, a + 0.015, NEAR[0] + 0.02, NEAR[0] + 0.05, 0, PLATFORM_Z - DECK_M, rs.POST, rs.POST)


def station_front(cv, axis, s, n):
    """前の絵: 手前の柱、ホームの床板、屋根。"""
    for a in (0.08, 0.5, 0.92):
        rs.box_a_c(cv, axis, a - 0.015, a + 0.015, NEAR[1] - 0.05, NEAR[1] - 0.02, 0, PLATFORM_Z - DECK_M, rs.POST, rs.POST)
    station_front_deck(cv, axis, s, n)


def station_front_deck(cv, axis, s, n):
    """前の絵の、ホームの床板と屋根（地上の駅と高架の駅で同じ）。"""
    a0 = 0.05 if n else 0.0
    a1 = 0.95 if s else 1.0
    z0 = PLATFORM_Z - DECK_M
    rs.box_a_c(cv, axis, a0, a1, NEAR[0], NEAR[1], z0, PLATFORM_Z, DECK, rs.CONCRETE)
    if n:
        rs.box_a_c(cv, axis, 0.0, 0.05, NEAR[0], NEAR[1], z0, PLATFORM_Z + 0.2, rs.KERB, rs.KERB)
    if s:
        rs.box_a_c(cv, axis, 0.95, 1.0, NEAR[0], NEAR[1], z0, PLATFORM_Z + 0.2, rs.KERB, rs.KERB)
    c0, c1 = 0.76, 0.92
    top = PLATFORM_Z + 2.7
    for a in (0.2, 0.8):
        for c in (c0, c1 - 0.02):
            rs.box_a_c(cv, axis, a - 0.01, a + 0.01, c, c + 0.02, PLATFORM_Z, top, rs.POST, rs.POST)
    rs.box_a_c(cv, axis, 0.12, 0.88, c0 - 0.02, c1 + 0.02, top, top + 0.3, ROOF, ROOF)
    rs.box_a_c(cv, axis, 0.04, 0.045, c1 - 0.02, c1 - 0.015, PLATFORM_Z, PLATFORM_Z + 3.2, rs.POST, rs.SIGN)


# 高架の駅（#424）。ホームの下の短い柱は、高架の上では桁の高さで止まって宙に浮く。タイルの両端の門（infra の
# pak256_monorail_track_elev の mono_gate_ends）の外側の脚の上端から台の下面まで、同じ太さ・位置で柱を延ばして支える。
# 脚の位置は桁の中心から 12.0〜12.9m（c = 0.5 + 12.0/26.4 〜 0.5 + 12.9/26.4）、太さ 0.9m の辺の内側（a = 0〜0.034・0.966〜1）。
# 脚の上端は桁の下面 8.4m + 0.1（地面から）。高架は 2 段（10.78m）なので、道の高さからは 3.18 − 0.5 = 約 2.3m 下。
GATE_LEG_C = (0.5 + 12.0 / 26.4, 0.5 + 12.9 / 26.4)
GATE_LEG_A = 0.9 / 26.4
GATE_LEG_TOP = -5.0  # 脚の上端（道の高さから。門の脚の中へ深く重ねて、継ぎ目と宙に浮く端を無くす）
GATE_LEG = (144, 144, 136)  # 門の脚の見た目の色（ゲームの画面の明るい面）


ELEV_SHIFT = 36  # 高架の駅の絵を上へずらす px。手前の角の脚がセルの下端で切れないよう、下に余白を作る。dat の画像の指定に同じだけ下げる値（yoff）を足して戻す
INNER_TOP = -2.5  # 内側の脚の下端（道の高さから）。門の梁の上面（地面から 8.4m = 道の高さの 2.38m 下）の中へ重ねる


def _shifted(fn):
    """描く間だけ、画面の y を ELEV_SHIFT px 上へずらす（rs.db.P を差し替える）。"""
    def run(cv, axis, s, n):
        orig = rs.db.P
        rs.db.P = lambda u, v, zm: (orig(u, v, zm)[0], orig(u, v, zm)[1] - ELEV_SHIFT)
        try:
            fn(cv, axis, s, n)
        finally:
            rs.db.P = orig
    return run


def _legs(cv, axis):
    """ホームの四隅の脚。外側（門の脚の延長）は門の脚の中へ、内側は門の梁の上面へ重ねて、台の下面まで立てる。
    タイルの端の脚は隣のタイルの脚と並んで太く見えるので、端をまたいで 2 倍の太さにする。"""
    top = PLATFORM_Z - DECK_M
    for a0 in (0.0, 1.0):
        lo, hi = a0 - GATE_LEG_A, a0 + GATE_LEG_A
        rs.box_a_c(cv, axis, lo, hi, GATE_LEG_C[0], GATE_LEG_C[1], GATE_LEG_TOP, top, GATE_LEG, GATE_LEG)
        rs.box_a_c(cv, axis, lo, hi, NEAR[0], NEAR[0] + GATE_LEG_A, INNER_TOP, top, GATE_LEG, GATE_LEG)


@_shifted
def elev_station_back(cv, axis, s, n):
    """後ろの絵: ホームの下の横梁（タイルの両端。脚から桁の側へ渡す）。"""
    for a0 in (0.0,):
        rs.box_a_c(cv, axis, a0, a0 + GATE_LEG_A, NEAR[0], GATE_LEG_C[1], PLATFORM_Z - DECK_M - 0.6, PLATFORM_Z - DECK_M, GATE_LEG, GATE_LEG)


@_shifted
def elev_station_front(cv, axis, s, n):
    """前の絵: ホームの四隅の脚、ホームの床板、屋根。"""
    _legs(cv, axis)
    station_front_deck(cv, axis, s, n)


STOPS = {
    "monorail_station": dict(
        name="pak256_monorail_station", back=station_back, front=station_front,
        dat={"waytype": "monorail_track", "enables_pax": 1, "level": 4, "intro_year": 1900},
        note="モノレールの駅（旅客）。跨座式の桁の脇の、高さ 2.4m の柱の上のホームと屋根",
    ),
    "monorail_station_elev": dict(
        name="pak256_monorail_station_elev", back=elev_station_back, front=elev_station_front,
        dat={"waytype": "monorail_track", "enables_pax": 1, "level": 4, "intro_year": 1900},
        note="高架のモノレールの駅（旅客）。タイルの両端の門の外側の脚が、高さ 2.4m のホームを支える",
    ),
}


def table(key, stop):
    """表の全文。線路の駅の道具の表の頭の説明を、この道具のものに替える。"""
    text = rs.table(key, stop)
    if stop is STOPS["monorail_station_elev"]:  # 絵を上へずらした分（ELEV_SHIFT）を、画像の指定で下げて戻す
        for row in (0, 1):
            for i in range(rs.LAYOUTS):
                text = text.replace(f": {key}.{row}.{i}}}", f': "{key}.{row}.{i},0,{ELEV_SHIFT}"}}')
    return text.replace("# 駅（絵は簡単な物。docs/stations.md）", "# モノレールの駅（絵は簡単な物。docs/stations.md）", 1)


def main():
    for key, stop in STOPS.items():
        rs.sheet(stop).save(os.path.join(HERE, f"{key}.png"))
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, stop))


if __name__ == "__main__":
    main()
