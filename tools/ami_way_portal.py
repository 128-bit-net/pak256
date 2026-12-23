"""トンネルの坑口に足す部品（Blender の中で使う。#942）。MIT License。

AMI の坑口の躯体（四角い箱に穴を抜いた物 "hood"）に、笠石・翼壁の笠石・口の縁・水抜きの穴と垂れた跡を足し、躯体の材質を替える。
値は引数で受け取り、道の種類に固有の値は持たない（線路・道路の坑口でも使えるように）。穴の大きさと車両の通る空間には触らない。
長さは AMI の描く単位（1 単位 = 2.64m、タイルの 1 辺 = 10）。
"""
import math

import bpy
from mathutils import Vector

from ami_way_concrete import concrete, snowed
from ami_way_portal_look import SNOW_RIM, blend, coping as coping_stone

OUT = 0.03  # 口の面から外への出（画面で 1px 未満。面と重ならないだけの厚み）
TILE = 10.0  # タイルの 1 辺。奥行きはこれで測る（躯体の半幅 half とは別）


def dress(name, d, seen, snow, bore_half, bore_h, height, rgb, half=5.0, coping=(0.18, 0.13, 0.34), frame=0.34, weeps=None, weep_z=1.0,
          opened=(), copies=None):
    """場面の躯体 "hood" の材質を替え、部品を足す。
    name: 材質の名前の頭。d: 坑口の高い側の向き。seen: 口の面が手前を向くか（向かなければ、面の部品は作らない）。snow: 雪の絵か
    bore_half・bore_h: 穴の半幅と高さ。height・half: 躯体の高さと半幅。rgb: 躯体の色（線形）
    coping: 笠石の (躯体の上の縁から下へ垂れる高さ, 上への高さ, 奥行き)。frame: 口の縁の幅。weeps・weep_z: 水抜きの穴の横位置（中心から。省くと、穴の端と躯体の端の中ほど。空なら付けない）と高さ
    opened: 隣に坑口があり、広い坑口につなげる側（横の座標 t の符号。1・-1）。その側は柱まわりの部品を付けず、横に渡る部品を升の境まで延ばす。
    copies: 隣の物の一覧。境の画素が半透明にならないように置く、隣の升の側の続きを足す（_split_portal が隣の物として扱う。#1007）"""
    from sheetlib.core import box, clip_to_tile, mesh_object

    rot = math.atan2(d.y, d.x)
    drop, rise, deep = coping
    wall = concrete(f"{name}_wall", rgb, cloud=0.04, cloud_scale=0.45, panel=dict(length=2.5, tone=0.035, line=0.18, width=0.10, at=1.25),
                    lifts=(height / 3, 2 * height / 3), lift_dark=0.16, top_grid=(2.5, 0.14, 0.17),
                    bands=[(0.0, 0.74), (0.35, 0.90), (0.9, 1.0), (height - 0.6, 1.0), (height - drop, 0.90), (height, 0.90)],
                    streak=dict(top=height - drop, length=1.7, dark=0.11, scale=1.6, cover=0.4))
    stone = coping_stone(f"{name}_stone", rgb)
    edge = concrete(f"{name}_edge", tuple(v * 1.24 for v in rgb), cloud=0.0, bands=[(0.0, 0.78), (0.6, 0.98), (bore_h + frame, 1.0)])
    stain = concrete(f"{name}_stain", tuple(v * 0.80 for v in rgb), cloud=0.0)
    hole = concrete(f"{name}_hole", tuple(v * 0.16 for v in rgb), cloud=0.0)
    if snow:
        stone = snowed(stone, f"{name}_stone_snow", rgb=SNOW_RIM)
    bpy.data.objects["hood"].data.materials[0] = wall()

    ends = {u: half if u in opened else None for u in (1, -1)}
    closed = [u for u in (1, -1) if u not in opened]

    def span(t):
        """中心から左右へ t の範囲。隣のある側は升の境まで"""
        return (-(ends[-1] or t), ends[1] or t)

    def beside(material, depth, z):
        """横に渡る部品の、隣の升の側の続き（切り抜かない）"""
        for u in opened:
            s, t = (depth[0] + depth[1]) / 2 - TILE / 2, u * (half + TILE / 2)
            shape = box(s * d.x - t * d.y, s * d.y + t * d.x, (z[0] + z[1]) / 2, depth[1] - depth[0], TILE, z[1] - z[0], rot=rot)
            copies.append(mesh_object("portal_beside", *shape, material()))

    def part(tag, material, boxes):
        """(奥行き, 横, 高さ) の範囲の箱。奥行きは口の面（低い側の辺）から奥へ"""
        for i, ((s0, s1), (t0, t1), (z0, z1)) in enumerate(boxes):
            s, t = (s0 + s1) / 2 - TILE / 2, (t0 + t1) / 2
            shape = box(s * d.x - t * d.y, s * d.y + t * d.x, (z0 + z1) / 2, s1 - s0, t1 - t0, z1 - z0, rot=rot)
            # 1 つずつ切り抜く（接する箱をまとめて切り抜くと、結果が空になることがある）。口の面の外の面と、切り抜く箱の面も重ねない
            clip_to_tile(mesh_object(f"portal_{tag}_{i}", *shape, material()), 2 * OUT)

    top, fade = (height, height + rise), 0.8
    rims = {1: (half - 0.30, half), -1: (-half, -half + 0.30)}  # 屋根の左右の縁
    part("coping", stone, [((-OUT, deep), (-half, half), (height - drop, height + rise))] + [((deep, TILE - fade), rims[u], top) for u in closed])
    beside(stone, (-OUT, deep), (height - drop, height + rise))
    for i, (t0, t1) in enumerate(rims[u] for u in closed):  # 奥の端は高さ 0 まで下げて、切り口を見せない
        ring = ((TILE - fade, height), (TILE - fade, height + rise), (TILE, height))
        verts = [Vector(((s - TILE / 2) * d.x - t * d.y, (s - TILE / 2) * d.y + t * d.x, z)) for t in (t0, t1) for s, z in ring]
        clip_to_tile(mesh_object(f"portal_fade_{i}", verts, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], stone()), 2 * OUT)
    if not seen:
        return
    w, f = bore_half, frame
    posts = {1: (w, w + f), -1: (-w - f, -w)}
    part("frame", edge, [((-OUT, 0.05), span(w + f), (bore_h, bore_h + f))] + [((-OUT, 0.05), posts[u], (0.0, bore_h)) for u in closed])
    beside(edge, (-OUT, 0.05), (bore_h, bore_h + f))
    spots = [s * u for u in (((w + half) / 2,) if weeps is None else weeps) for s in closed]
    part("stain", stain, [((-OUT / 3, 0.02), (u - 0.09, u + 0.09), (0.12, weep_z)) for u in spots])
    part("weep", hole, [((-OUT, 0.02), (u - 0.09, u + 0.09), (weep_z, weep_z + 0.16)) for u in spots])


def monorail(name, d, seen, snow, bore_half, bore_h, height, rgb, half=5.0):
    """モノレールの坑口: dress の部品に、山になじむ上の面と水の跡のある壁を足す（#1027）。線路と道路は ami_way_deck.portal"""
    coping = (0.18, 0.13, 0.34)
    dress(name, d, seen, snow, bore_half, bore_h, height, rgb, half=half, coping=coping)
    blend(name, d, snow, height, rgb, half, coping[2], coping[1], (), None, [bpy.data.objects["hood"]])
