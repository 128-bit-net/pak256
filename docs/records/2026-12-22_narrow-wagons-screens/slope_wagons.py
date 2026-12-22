"""#826: 狭軌の石炭・木材の貨車の坂の速さ（slope_run.py の場面に編成を足す）。空の編成で測る。
満載の 4 両の石炭（82t）は、空の 12 両（82t）とほぼ同じ重さ。
"""
import sys

sys.path.insert(0, "tools")
sys.path.insert(0, "tools/vehicle_check")
import slope_run  # noqa: E402

L, C, G = "pak256_narrow_diesel_loco", "pak256_narrow_coal_wagon", "pak256_narrow_log_wagon"
slope_run.CASES["narrow"] = [
    ("loco+4coal", [L] + [C] * 4, 0),
    ("loco+4log", [L] + [G] * 4, 0),
    ("loco+12coal", [L] + [C] * 12, 0),
]
slope_run.main()
