import sys, os, time
sys.path.insert(0, "tools")
from game import Game
ENV = r"F:\Simutrans\addon_check"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 47820
KINDS = {  # 名前: (標準軌の側 WA, WB, 狭軌の側 WA, WB)
 "road_city": ("pak256_road_city", "pak256_rail", "pak256_road_city", "pak256_narrow_rail"),
 "road_inter": ("pak256_road_inter", "pak256_rail", "pak256_road_inter", "pak256_narrow_rail"),
 "canal": ("pak256_canal", "pak256_rail", "pak256_canal", "pak256_narrow_rail"),
 "rail": (None, None, "pak256_rail", "pak256_narrow_rail"),
}
NUT = "docs/records/2026-12-18_narrowgauge-stage4-screens/narrow_stage4_cell.nut"
OX, OY = 100, 100
with Game(ENV, "flat_1024_left_3", PORT, drive="right") as g:
    print(g.sq("return settings.get_drive_on_left()"))
    for ci, (kind, (sa, sb, na, nb)) in enumerate(KINDS.items()):
        for snow in (0, 1):
            for variant, (wa, wb) in enumerate(((sa, sb), (na, nb))):
                if wa is None:
                    continue
                for ax in (1, 0):
                    cx = OX + (variant * 2 + (1 - ax)) * 12 + (512 if snow else 0)
                    cy = OY + ci * 14
                    z = 8 if snow else 0
                    head = f'CX <- {cx}; CY <- {cy}; Z <- {z}; WA <- "{wa}"; WB <- "{wb}"; AX <- {ax};\n'
                    out = g.sq_file(NUT, head=head)
                    if not out.strip().endswith("ok") or "[" in out.replace("=[None]", ""):
                        print(kind, snow, variant, ax, out[:300])
    g.settle(5)
    print(g.sq("return 1"))
    os.makedirs("work/cross", exist_ok=True)
    for ci, kind in enumerate(KINDS):
        for snow in (0, 1):
            for variant in (0, 1):
                for ax in (1, 0):
                    cx = OX + (variant * 2 + (1 - ax)) * 12 + (512 if snow else 0)
                    cy = OY + ci * 14
                    z = 8 if snow else 0
                    path = f"work/cross/{kind}_{'snow' if snow else 'plain'}_{'narrow' if variant else 'std'}_{'ew' if ax else 'ns'}.png"
                    if kind == "rail" and not variant:
                        continue
                    sx, sy = g.capture_at(path, cx, cy, 0)
                    print(path, sx, sy)
