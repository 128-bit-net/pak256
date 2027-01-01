"""空港のターミナルの前の広場（pak256_airport_terminal_plaza。1×1。建物は無い。#1692・#1778）。MIT License。bpy の中だけで読み込む。

表の側（y < -0.8）はウイングの前の歩道と同じ帯（parts_front.py）で、裏の側は植え込みがコの字に囲む小さな庭。並びの左右どちらの端にも置けるように、部品の位置を左右対称にする（木の高さと株の種だけを変える）。
隣の棟の太陽の影は描かない: どちらの側に棟があるか決まらず、描くと、棟の無い側の端に影だけが出る。空の光の陰りだけは両側に入れる（Term.shade。入れないと、ウイングとの境で舗装が明るい段になる）。棟の壁が来る両側は植え込みにして、壁の足元を株で受ける。
"""
import parts_front as A
import parts_term as P

T = P.T
OPEN = ((0.0, 2.5),)
PATH = ((-1.65, 1.65, -13.2, -8.25), (-1.65, 1.65, -6.6, -1.65))
BACK, SIDE = 7.9, 10.0      # 裏の植え込みの手前の辺の y・両側の植え込みの内側の辺の x


def piece(variant):
    s = P.Term("r2" if variant == "icon" else variant, T)
    s.flat(-T, T, -T, T, 0.0, "tpave")
    A.walk(s, T, OPEN, PATH)
    for k, sg in enumerate((-1, 1)):
        def span(a, b):
            return sorted((sg * a, sg * b))
        # 表の帯: 低い植え込み・ベンチ・街灯
        A.shrubs(s, *span(5.4, 11.3), *A.BED, 3 + 5 * k)
        A.bench(s, sg * 8.3, -8.45)
        A.lamp(s, sg * 3.7, -9.9)
        # 両側の植え込み（隣の棟の妻の壁の足元）と、庭のベンチ
        A.shrubs(s, *span(SIDE, 12.9), -0.5, BACK, 12 + k, ((sg * 11.5, 3.0 + 0.5 * k, 4.9 + 0.3 * k, 1.5, 27 + 14 * k),))
        A.tree(s, sg * 7.1, 4.6 + 0.3 * k, 1.45, 8 + 15 * k, 1.0)
        A.seat(s, sg * 7.0, 6.9)
        A.litter(s, sg * 5.2, 7.0)
    # 裏の植え込みと木（駐機場の側の柵の手前）
    A.shrubs(s, -12.9, 12.9, BACK, 11.9, 9, ((-9.2, 10.0, 6.0, 1.9, 12), (-2.9, 9.8, 5.4, 1.7, 41), (3.6, 10.1, 5.8, 1.8, 52), (9.6, 9.9, 6.2, 1.9, 21)))
    # 真ん中の木と花（庭の目印。道の口の正面）・手前のベンチと、まわりの濃い平板
    s.flat(-4.95, 4.95, -1.65, 6.6, A.Z + 0.012, "fband")
    A.shrubs(s, -2.9, 2.9, 0.6, 5.0, 5, ((0.0, 3.2, 5.8, 2.0, 34),), flowers=True)
    A.bench(s, 0.0, -0.05, 1)
    fence(s)
    s.shade()

    # 端の妻の物が 1 つも無いと、妻のための 2 つ目の太陽（parts_term の finish）が全部を照らして、地面がウイングより明るくなる。地面の下の、写らない箱を妻の物にする
    def dummy():
        o = s.b(0.0, 0.1, 0.0, 0.1, -5.0, -4.9, "dark", name="enddummy")
        o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    s.end(dummy)
    return s.finish()


def fence(s, y=12.7, n=16):
    """駐機場の側の柵。"""
    for i in range(n + 1):
        x = -13.0 + 26.0 * i / n
        s.b(x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0.0, 1.05, "dframe", name="fencepost")
    for z in (0.45, 0.92):
        s.b(-13.0, 13.0, y - 0.06, y + 0.06, z, z + 0.15, "dframe", name="fencerail")
