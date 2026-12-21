"""起動のロゴ（BigLogo・Logo。#807）の場面の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_logo.py。
pak256 の車両・建物・産業のモデル（読むだけで、変えない）を 1 つの場面に並べ、地面・線路は手続きで作る。
背景は透明で描き、紺の地・字は render_logo.py が Pillow で重ねる。
"""
import importlib.util
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
from common import PXM, TILE_M, box, mat  # noqa: E402
from road_vehicle_parts import lin  # noqa: E402

CELL = 384
ORIGIN_Y = 195
VARIANTS = ("a", "b", "c")

# 場面ごとの縮尺（ゲームの 1px を何 px に描くか）と原点の画面の位置（画像の中の px）
SCENES = {
    "a": dict(scale=1.22, origin=(192, 190)),
    "b": dict(scale=1.0, origin=(180, 238)),
    "c": dict(scale=0.43, origin=(200, 176)),
}


def _load(rel, name):
    path = os.path.join(ROOT, rel)
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _top_level():
    return {o for o in bpy.data.objects if o.parent is None and o.type not in ("CAMERA", "LIGHT")}


def put(mod, variant, dx, dy, dz=0.0):
    """モデルを作り、新しくできた親なしの物を (dx, dy, dz) m だけ動かす。"""
    before = _top_level()
    mod.build(variant)
    for o in _top_level() - before:
        o.location.x += dx
        o.location.y -= dy
        o.location.z += dz


def livery(rgb, gain=1.0):
    """会社の色の面（pc_step を持つ材質）を、ふつうの色の塗りにする（特別な色のままにしない）。"""
    for m in bpy.data.materials:
        if "pc_step" not in m or not m.use_nodes:
            continue
        step = int(m["pc_step"]) % 8
        k = (0.8 + 0.05 * (step - 4)) * gain
        for n in m.node_tree.nodes:
            if n.type == "RGB":
                n.outputs[0].default_value = (*lin(tuple(min(255, c * k) for c in rgb)), 1)
        del m["pc_step"]


def grass(x0, x1, y0, y1, z=-0.5, rgb=(86, 128, 62)):
    g = mat("logo_grass", lin(rgb, 1.0), rough=0.95, spec=0.1, noise=(0.5, 0.14), bump=(25, 0.5))
    side = mat("logo_soil", lin((92, 70, 52), 1.0), rough=0.95, spec=0.1, noise=(1.5, 0.15))
    box("slab_side", x0, x1, y0, y1, z - 2.2, z - 0.01, side)
    box("slab", x0, x1, y0, y1, z - 0.01, z, g)


def track(x0, x1, y=0.0, z=-0.5, wide=1.0):
    """砕石・まくらぎ・レール 2 本（z は地面の高さ。レールの頭が z + 0.5 = 車輪の高さ 0 に来る）。"""
    ballast = mat("logo_ballast", lin((128, 124, 118), 1.0), rough=0.95, spec=0.1, noise=(4.0, 0.25), bump=(60, 0.9))
    wood = mat("logo_sleeper", lin((84, 66, 52), 1.0), rough=0.9, spec=0.1, noise=(6.0, 0.18), bump=(40, 0.3))
    steel = mat("logo_rail", lin((150, 152, 156), 1.0), rough=0.35, metal=0.7, noise=(3.0, 0.1))
    box("ballast", x0, x1, y - 2.0 * wide, y + 2.0 * wide, z, z + 0.28, ballast, bevel=0.05)
    x = x0 + 0.3
    while x < x1 - 0.2:
        box("sl", x - 0.13, x + 0.13, y - 1.35 * wide, y + 1.35 * wide, z + 0.24, z + 0.4, wood)
        x += 0.65
    for s in (-1, 1):
        box("rail", x0, x1, y + s * 0.72 - 0.04, y + s * 0.72 + 0.04, z + 0.38, z + 0.5 + 0.0, steel)


def camera(scale, origin):
    cam = bpy.context.scene.camera
    cd = cam.data
    cd.ortho_scale = CELL / (PXM * scale)
    cd.shift_x = -(origin[0] - CELL / 2) / CELL   # shift_x は +で場面が左へ動く（shift_y と符号が逆）
    cd.shift_y = (origin[1] - CELL / 2) / CELL


def build(variant):
    sc = SCENES[variant]
    camera(sc["scale"], sc["origin"])
    emu = _load("objects/vehicle/rail/emu/blender/emu.py", "m_emu")
    trailer = _load("objects/vehicle/rail/emu_trailer/blender/emu_trailer.py", "m_emu_trailer")
    if variant == "a":
        h = TILE_M / 2
        grass(-h, h, -h, h)
        track(-h, h)
        put(emu, "e", 10.0, 0.0)
        livery((205, 62, 48), 1.35)
        return
    if variant == "b":   # 街: 4 両の電車と、線路の奥の街の建物
        grass(-45, 45, -24, 10, rgb=(96, 120, 78))
        track(-45, 45)
        for mod, v, f in ((emu, "e", 40.0), (trailer, "e", 20.0), (trailer, "e", 0.0), (emu, "w", -40.0)):
            put(mod, v, f, 0.0)
        livery((205, 62, 48), 1.35)
        walk = mat("logo_walk", lin((150, 148, 142), 1.0), rough=0.9, spec=0.1, noise=(1.0, 0.1))
        box("walk", -45, 45, -9, -5, -0.5, -0.46, walk)
        for rel, name, x, y in (("townhall.py", "townhall", -28, -16), ("apartment.py", "apartment", -4, -15),
                                ("office.py", "office", 20, -17)):
            put(_load("objects/city/town_buildings/blender/" + rel, "m_" + name), "summer", x, y, -0.5)
        return
    if variant == "c":   # 製材所と貨物列車
        saw = _load("objects/industry/wood_chain/blender/sawmill.py", "m_saw")
        loco = _load("objects/vehicle/rail/diesel_loco/blender/diesel_loco.py", "m_loco")
        logw = _load("objects/vehicle/rail/log_wagon/blender/log_wagon.py", "m_logw")
        grass(-45, 45, 26.0, 40, rgb=(118, 112, 96))
        track(-45, 45, y=33.0)
        put(saw, "summer", 0.0, 0.0, -0.5)
        put(loco, "e", 14.0, 33.0)
        for i in range(4):
            put(logw, "Holz_e", 14.0 - 13.4 * (i + 1), 33.0)
        return
    raise SystemExit(f"未実装の変種: {variant}")
