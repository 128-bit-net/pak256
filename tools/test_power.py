"""送電線（objects/power/）の検査（#1275）。Pillow・PyYAML・numpy（影の濃さを draw_power が tools/blender/shadow.py から読む）。MIT License。

見ること: 表の値と、季節・向き・坂の絵がそろうこと。電線が隣の升と辺で（1px の誤差で）つながること。架線より高く、2 段の高架より低いこと。
変電所の止まっている・動いているが、緑の表示灯で見分けられること。
"""
import os
import re
import sys
import unittest

import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OBJ = os.path.join(ROOT, "objects", "power")
sys.path.insert(0, HERE)
sys.path.insert(0, OBJ)
import draw_power as dp  # noqa: E402
import power_layout as L  # noqa: E402

CLEAR = (231, 255, 255)
GREEN = (0x01, 0xDD, 0x01)
SHEETS = {n: Image.open(os.path.join(OBJ, n + ".png")).convert("RGB")
          for n in ("powerline", "power_bridge", "power_tunnel", "power_conduits", "power_source", "power_dest")}


def table(name):
    with open(os.path.join(OBJ, name + ".yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def cell(ref):
    name, row, col = ref.split(".")
    x, y = int(col) * L.CELL, int(row) * L.CELL
    return SHEETS[name].crop((x, y, x + L.CELL, y + L.CELL))


def edge_heights(img, side, season):
    """辺 side での電線の高さ（px。升の低い地面から）の並び {横のずれ: [高さ, …]}。"""
    base = {"n": (191, 160.5, 1), "s": (64, 224, 1), "e": (191, 223.5, -1), "w": (64, 160, -1)}[side]
    colors = (dp.WIRE[season][:3], dp.EARTH[season][:3])
    out = {}
    for off, *_ in dp.WIRES:
        x = base[0] + off * base[2]
        out[off] = [round(base[1] + off / 2 - y) for y in range(L.CELL) if img.getpixel((x, y)) in colors]
    return out


class PowerTest(unittest.TestCase):
    def joined(self, img, side, season, rise, label):
        got = edge_heights(img, side, season)
        for off, edge, *_ in dp.WIRES:
            self.assertTrue(any(abs(h - edge - rise) <= 1 for h in got[off]), f"{label} 辺 {side} ずれ {off}: {got[off]}（{edge + rise} のはず）")

    def test_tables(self):
        want = {"powerline": ("way", "pak256_powerline", 35000, 25, None), "power_bridge": ("bridge", "pak256_power_bridge", 70000, 700, 1900),
                "power_tunnel": ("tunnel", "pak256_power_tunnel", 100000, 700, 1920), "power_conduits": ("way", "pak256_power_conduits", 100000, 700, 1920)}
        for name, values in want.items():
            t = table(name)
            self.assertEqual((t["obj"], t["name"], t["cost"], t["maintenance"], t.get("intro_year")), values)
            self.assertEqual(t["waytype"], "power")
        self.assertEqual(table("power_tunnel")["way"], "pak256_power_conduits")
        self.assertEqual(table("power_conduits")["system_type"], 64)  # トンネル専用（地上の道の候補に入らない。#1383）
        self.assertEqual(table("power_bridge")["max_length"], 6)

    def test_line_joins_at_every_edge(self):
        t = table("powerline")
        self.assertEqual(sorted(t["image"]), sorted(L.RIBI))
        for season in (0, 1):
            for sides, refs in t["image"].items():
                for side in sides.strip("-"):
                    self.joined(cell(refs[season]), side, season, 0, f"image {sides}")
            for key, sides in (("ne", "ns"), ("se", "ew"), ("nw", "ns"), ("sw", "ew")):
                for side in sides:
                    self.joined(cell(t["diagonal"][key][season]), side, season, 0, f"diagonal {key}")
            for level, key in ((1, "imageup"), (2, "imageup2")):
                self.assertEqual(sorted(int(k) for k in t[key]), [3, 6, 9, 12])
                for code, high in L.HIGH.items():
                    img = cell(t[key][str(code)][season])
                    self.joined(img, high, season, L.LEVEL * level, f"{key} {code}")
                    self.joined(img, L.OPPOSITE[high], season, 0, f"{key} {code}")

    def test_conduit_slopes_follow_the_ground(self):
        """坂の溝が、升の両端まであり、上がった側だけが段の高さだけ上がる（#1397）。"""
        t = table("power_conduits")
        def column(ref, x):
            img = cell(ref)
            ys = [y for y in range(L.CELL) if img.getpixel((x, y)) != CLEAR]
            self.assertTrue(ys, f"{ref} の x={x} が空")
            return min(ys), max(ys)
        ends = (60, 195)  # 両端の少し内側の列
        high_end = {"n": 195, "e": 195, "s": 60, "w": 60}  # 画面で、その辺がある列
        for level, key in ((1, "imageup"), (2, "imageup2")):
            for code, high in L.HIGH.items():
                flat = t["image"]["ns" if high in "ns" else "ew"]
                for x in ends:
                    rise = L.LEVEL * level if x == high_end[high] else 0
                    got, want = column(t[key][str(code)], x), [v - rise for v in column(flat, x)]
                    for a, b in zip(got, want):
                        self.assertLessEqual(abs(a - b), 3, f"{key} {high} x={x}: {got}（{want} のはず）")

    def test_bridge_joins(self):
        t = table("power_bridge")
        for season in (0, 1):
            for sides in ("ns", "ew"):
                for side in sides:
                    for key in ("frontimage", "frontimage2"):
                        self.joined(cell(t[key][sides][season]), side, season, 0, key)
            for d in "nsew":
                for level, tail in ((1, ""), (2, "2")):
                    h = L.LEVEL * level
                    for side in (d, L.OPPOSITE[d]):      # 本体は床の高さに描く
                        self.joined(cell(t["frontstart" + tail][d][season]), side, season, 0, f"start{tail}")
                    self.joined(cell(t["frontramp" + tail][d][season]), d, season, h, f"ramp{tail}")
                    self.joined(cell(t["frontramp" + tail][d][season]), L.OPPOSITE[d], season, 0, f"ramp{tail}")

    def test_tunnel_joins(self):
        """口の電線が、坂の低い側の辺で外の電線とつながる。dat の向きは高い側（本体の tunnel_desc.cc の slope_indices）。"""
        t = table("power_tunnel")
        for season in (0, 1):
            for low in "nesw":
                self.joined(cell(t["frontimage"][L.OPPOSITE[low]][season]), low, season, 0, "口")

    def test_footing_reaches_the_slope(self):
        """斜面の鉄塔の土台が、カメラの側（南と東）の下の端で坂の面に届き、面より下に出ない（#1622）。"""
        art = dp.parts()["masts"]
        for kind, level, drop in (("p1", 1, 0.0), ("p2", 2, 0.0), ("q2", 2, L.start_drop(2))):
            for high in "nesw":
                for season in L.SEASONS:
                    name = f"{kind}{high}_{'x' if high in 'ns' else 'y'}_{season}"
                    alpha = art[name].getchannel("A")
                    h = L.PLINTH["half"]
                    along = [h * (i / 4 - 1) for i in range(1, 8)]
                    for x, y in [(v, h) for v in along] + [(h, v) for v in along]:      # カメラの側の 2 面（南と東）の下の端
                        sx, sy = (round(v) for v in L.project(x, y, L.ground_z(high, level, x, y, drop)))
                        self.assertTrue(any(alpha.getpixel((sx, q)) == 255 for q in (sy - 2, sy - 1)), f"{name} ({x:.2f}, {y:.2f}): 土台が坂の面に届かない")
                        self.assertEqual(alpha.getpixel((sx, sy + 3)), 0, f"{name} ({x:.2f}, {y:.2f}): 土台が坂の面より下に出た")

    def test_footing_in_the_sheets(self):
        """ゲームに入るシートでも、土台の下の端が坂の面に届く（#1622）。2 段の橋の端は、地面が足元より 4px 下。"""
        line_t, bridge = table("powerline"), table("power_bridge")
        self.assertAlmostEqual(L.start_drop(2) * L.HZ, 4)
        for season in (0, 1):
            for level in (1, 2):
                for code, high in L.HIGH.items():
                    # 鉄塔の画面の位置: 低い辺から 0.875 の所。足元の高さ（px）は、坂の升が 0.875 段、橋の端がその坂より 4px 低い
                    foot = (28 * level, -4)
                    start = bridge["frontstart" if level == 1 else "frontstart2"][L.OPPOSITE[high]][season]
                    for ref, z, drop in ((line_t["imageup" if level == 1 else "imageup2"][str(code)][season], foot[0], 0.0),
                                         (start, foot[1], (0, 4)[level - 1] / L.HZ)):
                        img = cell(ref)
                        sx, sy = L.STEP[high]
                        cx, cy = L.project(sx * 0.375 * L.TILE, sy * 0.375 * L.TILE, 0)
                        dx, dy = round(cx - L.CELL / 2), round(cy - 192 - z)
                        h = L.PLINTH["half"]
                        for i in range(1, 8):
                            v = h * (i / 4 - 1)
                            for x, y in ((v, h), (h, v)):
                                px, py = (round(a) for a in L.project(x, y, L.ground_z(high, level, x, y, drop)))
                                px, py, below = px + dx, py + dy, (CLEAR, (0, 0, 0))      # 黒は影
                                self.assertTrue(any(img.getpixel((px, q)) not in below for q in (py - 2, py - 1)), f"{ref} {high} ({x:.2f}, {y:.2f}): 土台が坂の面に届かない")
                                self.assertIn(img.getpixel((px, py + 3)), below, f"{ref} {high} ({x:.2f}, {y:.2f}): 土台が坂の面より下に出た")

    def test_two_step_ends_differ(self):
        """2 段の坂の端は、土台が深いので 1 段と別の絵（#1622）。"""
        t = table("power_bridge")
        for season in (0, 1):
            for d in "nsew":
                self.assertNotEqual(cell(t["frontstart"][d][season]).tobytes(), cell(t["frontstart2"][d][season]).tobytes(), d)

    def test_heights(self):
        """辺の電線が線路の架線の上端（7.1m）より高く、鉄塔の頂部が 2 段の高架の床（10.78m）より低い。"""
        self.assertGreater(L.EDGE / L.HZ, 7.1)
        art = dp.parts()["masts"]
        for v in ("m_x_summer", "m_x_winter", "m_y_summer", "m_y_winter"):      # 斜めの腕は奥の先が画面で上に出るので、直線の塔で測る
            self.assertLess((192 - art[v].getbbox()[1]) / L.HZ, 10.78, v)

    def test_nothing_is_cut(self):
        """絵がセルの端に届いていない（隣のセルとの間で切れていない）。"""
        for name, sheet in SHEETS.items():
            for y in range(0, sheet.height, L.CELL):
                for x in range(0, sheet.width, L.CELL):
                    img = sheet.crop((x, y, x + L.CELL, y + L.CELL))
                    w = L.CELL - 1
                    if img.getpixel((40, 0)) != CLEAR:      # 道具の絵（アイコン・カーソル）は角まで塗る
                        continue
                    self.assertTrue(all(img.getpixel(p) == CLEAR for i in range(L.CELL) for p in ((i, 0), (i, w), (0, i), (w, i))), (name, x, y))

    def test_substation_states(self):
        """番号 0〜3 = 止・動・雪の止・雪の動。動いている絵だけに緑の表示灯がある。"""
        for role, obj in (("source", "PowerSource"), ("dest", "PowerDest")):
            with open(os.path.join(OBJ, f"power_{role}.dat"), encoding="utf-8") as f:
                text = f.read()
            self.assertIn(f"Name={obj}\n", text)
            refs = re.findall(r"^Image\[(\d)\]=(\S+)$", text, re.M)
            self.assertEqual([int(n) for n, _ in refs], [0, 1, 2, 3])
            images = [cell(ref).tobytes() for _, ref in refs]
            self.assertEqual(len(set(images)), 4, f"{role}: 止・動・雪の絵が同じ")
            green = [sum(p == GREEN for p in cell(ref).get_flattened_data()) for _, ref in refs]
            self.assertEqual([g > 10 for g in green], [False, True, False, True], green)
            self.assertEqual((green[0], green[2]), (0, 0))

    def test_substation_roles_differ(self):
        """発電側と受電側は、どの番号でも違う絵（屋根と札の色）。"""
        for col in range(4):
            self.assertNotEqual(cell(f"power_source.0.{col}").tobytes(), cell(f"power_dest.0.{col}").tobytes(), col)


if __name__ == "__main__":
    unittest.main()
