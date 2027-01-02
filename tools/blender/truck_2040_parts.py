"""2040 年の運転台の無い電動トラック（無人運転）2 形の共通の部品（#1775）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。モデルは objects/vehicle/road/<車両>/blender/<車両>.py で、荷台だけを持つ。
座標・大きさ・車台の部品は 1995 年の 3 形（truck_1995_parts.py）と同じ（x = 前の端が 0 で後ろへ負、y = 右、z = 上。実物 9m を length 10 で描く）。
- 前後の端に、同じ形の低く角ばった箱（高さ END_TOP。1995 年の運転台の屋根は 2.82）。面は肩まで立て、角の丸みは小さくする（丸いと乗用車の鼻先に見える）。
  センサーの暗い帯がぐるりと回る。走る向きは灯りで分かる（前は白い前照灯、後ろは赤い尾灯）。
- 2 つの箱の間が荷台（BED）。車輪は前後に 2 軸ずつ。
- 会社の色1 は端の箱と荷台の縁の帯。灯りは会社の色の面の中にあるので keep_color にする。
- 夜の灯りは前後の灯りだけ。センサーの帯は光らせない。
"""
from common import box, cyl, keep_color, mat
from body_parts import company, end_box, plan, side_box, stack
from road_vehicle_parts import lin
from truck_1995_parts import FLOOR, HW, L, beams, guards, side_covers, wheels
from truck_1995_parts import materials as materials_1995

END_TOP, END_DEPTH = 1.6, 1.2
END_HW = HW - 0.03
BED = (-END_DEPTH - 0.08, -L + END_DEPTH + 0.08)   # 荷台の前と後ろの端
AXLES = (-1.5, -2.5, -6.5, -7.5)


def materials(extra=lambda m: None):
    """1995 年の材質に、センサー・荷台の板・会社の色の縁と、extra(m) の材質を足す"""
    def more(m):
        m["sensor"] = mat("tr40_sensor", (0.012, 0.016, 0.022), rough=0.15, spec=0.5)
        m["shell"] = mat("tr40_shell", lin((214, 218, 221)), rough=0.5, noise=(3.0, 0.03))      # 荷台の淡い灰白の板
        m["shell_dk"] = mat("tr40_shell_dk", lin((160, 165, 170)), rough=0.55)
        m["pc_rim"] = company("tr40_pc_rim")
        m["tail"] = keep_color(m["tail"])
        extra(m)
    return materials_1995(more)


def outline(sgn, inset, hw, depth=END_DEPTH):
    """端の箱の平面の輪郭。sgn = +1 前の端・-1 後ろの端。inset = 端から内へ寄せる量"""
    r, rr = (0.09, 0.11), (0.05, 0.05)
    if sgn > 0:
        return plan(-inset, -depth, hw, r, rr, n=4)
    return plan(-L + depth, -L + inset, hw, rr, r, n=4)


def puck(P, m, tag, x, z):
    """屋根の上の小さなセンサー（台と、暗い円筒）"""
    cyl(f"puckb{tag}", x, 0.0, z + 0.02, 0.19, 0.06, "z", m["shell_dk"], verts=20, parent=P)
    cyl(f"puck{tag}", x, 0.0, z + 0.13, 0.14, 0.18, "z", m["sensor"], verts=20, parent=P)


def end_unit(P, m, sgn):
    """端の箱（前後で同じ形。灯りの色だけが違う）"""
    t, key, x = ("f", "lamp", 0.0) if sgn > 0 else ("r", "tail", -L)

    def o(inset, d=0.0, depth=END_DEPTH):
        return outline(sgn, inset, END_HW - d, depth)
    stack(t + "skirt", [(0.3, o(0.05, 0.04)), (0.38, o(0.012)), (0.64, o(0.012))], lambda *a: "trim", m, P)
    stack(t + "body", [(0.63, o(0.0)), (1.12, o(0.0)), (1.5, o(0.02, 0.01)), (END_TOP, o(0.11, 0.09))], lambda *a: "pc", m, P)
    stack(t + "band", [(1.12, o(-0.014, -0.014, END_DEPTH - 0.02)), (1.34, o(-0.002, -0.008, END_DEPTH - 0.02))], lambda *a: "sensor", m, P)
    for s in (-1, 1):   # 細い横長の灯り
        end_box(P, f"{t}lamp{s}", x, sgn, *sorted((s * 0.56, s * 1.06)), 0.74, 0.98, m[key], 0.014)
    puck(P, m, t, x - sgn * 0.66, END_TOP)


def chassis(P, m):
    """低い車台: 梁・電池の箱を兼ねる側面の覆い・泥よけ・車輪・前後の端の箱"""
    beams(P, m, -0.5, -L + 0.5)
    side_covers(P, m, AXLES[1] - 0.6, AXLES[2] + 0.6)
    guards(P, m, AXLES[:2], "f")
    guards(P, m, AXLES[2:], "r")
    wheels(P, m, AXLES, tag="a", single=(0, 1, 2, 3))
    end_unit(P, m, 1)
    end_unit(P, m, -1)


def low_walls(P, m, top, rim, ribs=5):
    """上の開いた箱の荷台: 床・四方の壁・会社の色の太い縁"""
    (x0, x1), e, t = BED, HW - 0.03, 0.1
    box("floor", x1 + 0.02, x0 - 0.02, -e + 0.02, e - 0.02, FLOOR - 0.06, FLOOR + 0.16, m["shell_dk"], parent=P)
    box("liner", x1 + t, x0 - t, -e + t + 0.01, e - t - 0.01, FLOOR + 0.1, FLOOR + 0.18, m["rail"], parent=P)   # 荷台の中の暗い床
    for s in (-1, 1):
        box(f"wall{s}", x1, x0, *sorted((s * (e - t), s * e)), FLOOR, top - rim, m["shell"], parent=P)
        box(f"rim{s}", x1 - 0.004, x0 + 0.004, *sorted((s * (e - t - 0.02), s * (e + 0.02))), top - rim, top, m["pc_rim"], parent=P)
        for k in range(ribs):
            x = x0 - 0.06 - (x0 - x1 - 0.12) * k / (ribs - 1)
            side_box(P, f"rib{s}{k}", s, e, x - 0.05, x + 0.05, FLOOR, top - rim, m["shell_dk"], 0.014)
            if 0 < k < ribs - 1:   # 壁の内の面の補強
                box(f"ribin{s}{k}", x - 0.05, x + 0.05, *sorted((s * (e - t - 0.016), s * (e - t + 0.02))), FLOOR + 0.17, top - rim, m["shell_dk"], parent=P)
    for n, x, d in (("f", x0, -1), ("b", x1, 1)):
        xs = sorted((x, x + d * t))
        box(f"wall{n}", *xs, -e + t, e - t, FLOOR, top - rim, m["shell"], parent=P)
        box(f"rim{n}", *xs, -e + t, e - t, top - rim, top - 0.004, m["pc_rim"], parent=P)


def squash(objs, z0, k):
    """積み荷の高さを、床 z0 を基準に k 倍にする"""
    for o in objs:
        o.location.z = z0 + (o.location.z - z0) * k
        o.scale.z *= k
