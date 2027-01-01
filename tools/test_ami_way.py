"""自前のインフラ（infra/）と tools/ami_way.py の検査。AMI・Blender は使わない。MIT License。"""
import contextlib
import dataclasses
import inspect
import io
import functools
import glob
import json
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from PIL import Image, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import playercolor  # noqa: E402
import ami_way_hooks  # noqa: E402
import ami_way_trim  # noqa: E402
import build  # noqa: E402
import package  # noqa: E402

try:
    from PIL import Image, ImageChops
except ImportError:  # pragma: no cover
    Image = ImageChops = None

AMI_DAT = """# AMI: ami_road_local（CC BY 4.0）
obj=way
name=ami_road_local
copyright=AMI (CC BY 4.0)
intro_year=1900
topspeed=40
cost=5000
maintenance=100
icon=> ami_road_local.0.0
cursor=ami_road_local.0.1,-128,-64
image[ns][0]=ami_road_local.0.2,-128,-64
"""
VALUES = {"intro_year": 1950, "topspeed": 60, "cost": 1, "maintenance": 2}
REF_RE = re.compile(r"=(?:> )?([a-z0-9_]+)\.(\d+)\.(\d+)")


class ConvertTest(unittest.TestCase):
    def test_names_values_and_refs(self):
        out = ami_way.convert_dat(AMI_DAT, "ami_road_local", "pak256_road_x", VALUES).splitlines()
        for line in ("name=pak256_road_x", "copyright=128na（AMI） / 改変: pak256.LongScale チーム", "cell_size=512", "intro_year=1950",
                     "topspeed=60", "cost=1", "maintenance=2", "icon=> pak256_road_x.0.0",
                     "cursor=pak256_road_x.0.1,-128,-64", "image[ns][0]=pak256_road_x.0.2,-128,-64"):
            self.assertIn(line, out)
        self.assertNotIn("ami_road_local.", "\n".join(out))

    def test_ami_clip_below_is_dropped(self):
        out = ami_way.convert_dat(AMI_DAT + "clip_below=0\n", "ami_road_local", "pak256_road_x", VALUES)
        self.assertNotIn("clip_below", out)

    def test_leftover_ami_ref_stops(self):
        with self.assertRaises(SystemExit):
            ami_way.convert_dat(AMI_DAT + "image[ew][0]=ami_road_other.0.3,-128,-64\n", "ami_road_local", "pak256_road_x", VALUES)

    def test_missing_key_stops(self):
        with self.assertRaises(SystemExit):
            ami_way.convert_dat(AMI_DAT.replace("cost=5000\n", ""), "ami_road_local", "pak256_road_x", VALUES)


class RenderEnvTest(unittest.TestCase):
    def test_bool_cache_is_off_only_for_rail_tunnels(self):
        """呼び出し元の値に関わらず、kind で決める（#558・#596）。"""
        for kind in ami_way.KINDS:
            env = ami_way.render_env({"SHEET_BOOL_CACHE": "0", "KEEP_ME": "x"}, kind)
            self.assertEqual(env["SHEET_BOOL_CACHE"], "0" if kind == "tunnel" else "1", kind)
            self.assertEqual(env["KEEP_ME"], "x")


class SpecTest(unittest.TestCase):
    SPEC = {"kind": "road", "base": "ami_road_local", "profile": {}, "dat": VALUES}

    def load(self, extra):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "way.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(dict(self.SPEC, **extra), f)
            return ami_way.load_spec(path)

    def test_dims_is_optional(self):
        self.assertNotIn("dims", self.load({}))
        self.assertEqual(self.load({"dims": {"road.half": 9.5}})["dims"], {"road.half": 9.5})

    def test_bad_dims_stops(self):
        for extra in ({"dims": []}, {"dims": {"road.half": "9"}}, {"dims": {"road.half": True}}, {"dim": {}}):
            with self.assertRaises(SystemExit):
                self.load(extra)


class KindTest(unittest.TestCase):
    DAT = {"intro_year": 1900, "topspeed": 1, "cost": 1, "maintenance": 1, "max_length": 64}  # max_length は橋の kind だけが要る

    def load(self, spec, files=()):
        with tempfile.TemporaryDirectory() as folder:
            for name, body in files:
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    json.dump(body, f)
            path = os.path.join(folder, "way.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(spec, f)
            return ami_way.load_spec(path)

    def test_each_kind_with_its_keys(self):
        extra = {"profile": {}, "drop": 4, "pier_box": [2.4, 1.6], "pole_shift": 11.5, "pillar": "column",
                 "ways": ["../a", "../b"], "pier": {"base": "ami_x", "offset": 5.0}, "look": "stone"}
        for kind, keys in ami_way.KINDS.items():
            base = "ami_rail_depot" if kind == "depot" else ami_way.FIXED_BASES.get(kind, "ami_x")
            dat = dict(self.DAT, way="pak256_x") if kind in ami_way.TUNNEL_KINDS else self.DAT
            spec = dict({k: extra[k] for k in keys}, kind=kind, base=base, dat=dat)
            self.assertEqual(self.load(spec)["kind"], kind)
            for key in keys:
                with self.assertRaises(SystemExit):
                    self.load({k: v for k, v in spec.items() if k != key})

    def test_unknown_kind_or_key_stops(self):
        for spec in ({"kind": "maglev"}, {"kind": "track", "drop": 4, "door_w": 4},
                     {"kind": "depot", "door_w": 4, "base": "ami_rail_depot"}):
            with self.assertRaises(SystemExit):
                self.load(dict({"base": "ami_x", "dat": self.DAT}, **spec))

    def test_missing_kind_stops(self):
        with self.assertRaises(SystemExit):
            self.load({"profile": {}, "base": "ami_x", "dat": self.DAT})

    def test_required_keys(self):
        self.assertEqual(ami_way.KINDS, {
            "road": ("profile",), "track": ("drop",), "elevated": ("drop", "pier", "pier_box"), "bridge": ("drop", "pier_box"),
            "tunnel": ("drop",), "depot": (),
            "canal": (), "canal_tunnel": (), "canal_elevated": ("look", "pier", "pier_box"), "canal_bridge": ("look",), "monorail": (), "monorail_elevated": ("profile",), "monorail_tunnel": (),
            "monorail_bridge": ("pillar",),
            "road_elevated": ("profile", "pier", "pier_box"), "road_bridge": ("profile", "pier_box"), "road_tunnel": ("profile",),
            "tram": (), "tram_catenary": ("pole_shift",), "catenary": ("drop", "pole_shift"),
            "crossing": ("ways",), "canal_crossing": ("ways",), "rail_crossing": ("ways",)})

    def test_monorail_bridge_dat_pillar_distance(self):
        """コミットした橋の dat は、中央の角柱の 2 升ごと（#1222）。"""
        path = os.path.join(ami_way.ROOT, "infra", "monorail", "pak256_monorail_track_bridge", "pak256_monorail_track_bridge.dat")
        with open(path, encoding="utf-8") as f:
            self.assertIn("pillar_distance=2\n", f.read().replace("\r", ""))

    def test_bridge_max_length(self):
        """自前の橋の表と dat には、1 本の長さの上限がある。無いと 1 回押すだけで数百升伸びる（#1364）。"""
        found = ami_way.specs()
        bridges = {n: p for n, p in found.items() if ami_way.load_spec(p)["kind"] in ami_way.BRIDGE_KINDS}
        self.assertEqual(len(bridges), 7, sorted(bridges))
        for name, path in bridges.items():
            with open(os.path.join(os.path.dirname(path), name + ".dat"), encoding="utf-8") as f:
                self.assertIn("\nmax_length=64\n", f.read().replace("\r", ""), name)
        spec = {"kind": "canal_bridge", "base": "ami_canal_bridge", "look": "stone", "dat": self.DAT}
        with self.assertRaises(SystemExit):
            self.load(dict(spec, dat={k: v for k, v in self.DAT.items() if k != "max_length"}))
        self.assertTrue(self.load(spec))
        for bad in (0, 256, "64"):
            with self.assertRaises(SystemExit):
                self.load(dict(spec, dat=dict(self.DAT, max_length=bad)))

    def test_monorail_bridge_pillar(self):
        """柱の形は column か gate。pillar_distance は形で決まるので、dat に書くと止まる（#1222）。"""
        base = {"kind": "monorail_bridge", "base": "ami_monorail_straddle_bridge", "dat": self.DAT}
        for pillar in ami_way.MONO_PILLARS:
            self.assertTrue(self.load(dict(base, pillar=pillar)))
        for bad in (base, dict(base, pillar="box"), dict(base, pillar="gate", dat=dict(self.DAT, pillar_distance=2))):
            with self.assertRaises(SystemExit):
                self.load(bad)

    def test_bad_pole_shift_stops(self):
        for shift in ("11.5", True, [11.5]):
            with self.assertRaises(SystemExit):
                self.load({"kind": "tram_catenary", "pole_shift": shift, "base": "ami_tram_catenary", "dat": self.DAT})

    def test_catenary_pole_shift_per_axis(self):
        base = {"kind": "catenary", "drop": 4, "base": "ami_wall_rail_center_catenary", "dat": self.DAT}
        self.assertTrue(self.load(dict(base, pole_shift={"x": -11.5, "y": 11.5})))
        for shift in ({"x": 1}, {"x": 1, "y": "2"}, {"x": True, "y": 2}, {"x": 1, "y": 2, "z": 3}, [1, 2]):
            with self.assertRaises(SystemExit):
                self.load(dict(base, pole_shift=shift))
        with self.assertRaises(SystemExit):  # 路面軌道の架線は数だけ
            self.load({"kind": "tram_catenary", "pole_shift": {"x": 1, "y": 1}, "base": "ami_tram_catenary", "dat": self.DAT})

    def test_bad_pier_box_stops(self):
        for box in ([3.2], [], [3.2, 1.6, 1.0], [3.2, "1.6"], [True, 1.6], 3.2):
            with self.assertRaises(SystemExit):
                self.load({"kind": "bridge", "drop": 4, "pier_box": box, "base": "ami_x", "dat": self.DAT})

    def test_fixed_base(self):
        self.assertEqual(ami_way.FIXED_BASES["monorail_elevated"], "ami_monorail_straddle_elev_center")
        for kind, base in ami_way.FIXED_BASES.items():
            spec = {"kind": kind, "dat": dict(self.DAT, way="pak256_x"), "profile": {}}
            if "drop" in ami_way.KINDS[kind]:
                spec["drop"] = 4
            if "pole_shift" in ami_way.KINDS[kind]:
                spec["pole_shift"] = 11.5
            if "pillar" in ami_way.KINDS[kind]:
                spec["pillar"] = "column"
            spec.update({k: v for k, v in (("look", "stone"), ("pier", {"base": "ami_x", "offset": 5.0}), ("pier_box", [2.4, 1.6]))
                         if k in ami_way.KINDS[kind]})
            if kind.startswith("canal_"):
                del spec["profile"]
            self.assertTrue(self.load(dict(spec, base=base)), kind)
            with self.assertRaises(SystemExit):
                self.load(dict(spec, base="ami_x"))

    def test_topspeed_is_needed_except_depot(self):
        dat = {k: v for k, v in self.DAT.items() if k != "topspeed"}
        with self.assertRaises(SystemExit):
            self.load({"kind": "track", "drop": 4, "base": "ami_x", "dat": dat})

    def test_depot_needs_no_topspeed(self):
        dat = {k: v for k, v in self.DAT.items() if k != "topspeed"}
        for base in ami_way.DEPOT_BASES:
            self.assertTrue(self.load({"kind": "depot", "base": base, "dat": dat}))
        with self.assertRaises(SystemExit):
            self.load({"kind": "depot", "base": "ami_maglev_depot", "dat": dat})

    def test_tunnel_needs_its_way(self):
        for spec in ({"kind": "tunnel", "drop": 4}, {"kind": "monorail_tunnel"}, {"kind": "road_tunnel", "profile": {}}):
            with self.assertRaises(SystemExit):
                self.load(dict(spec, base="ami_x", dat=self.DAT))

    def test_dims_from_file(self):
        spec = {"kind": "track", "drop": 4, "base": "ami_x", "dat": self.DAT, "dims": "d.json"}
        self.load(spec, [("d.json", {"rail.in": 0.7})])
        with self.assertRaises(SystemExit):
            self.load(spec, [("d.json", {"rail.in": "0.7"})])

    def test_bad_ways_stops(self):
        for ways in (["../a"], "../a", ["../a", 1]):
            with self.assertRaises(SystemExit):
                self.load({"kind": "crossing", "ways": ways, "base": "ami_x", "dat": {"intro_year": 1900}})

    def test_obj_line_is_kept(self):
        out = ami_way.convert_dat(AMI_DAT.replace("obj=way", "obj=bridge"), "ami_road_local", "pak256_road_x", VALUES)
        self.assertIn("obj=bridge", out.splitlines())


class TramDeadEndTest(unittest.TestCase):
    def test_bed_and_edge_stop_past_rail_end(self):
        """床はレールの終点から帯の幅だけ先、縁の帯はその倍だけ先まで。閉じていない端は延ばさない（#1460）。"""
        Part = dataclasses.make_dataclass("Part", ["name", "shape"])
        tram = SimpleNamespace(
            TRAM_END_BAND=1.0, TRAM_BED_U=5, TRAM_EDGE_U0=6, TRAM_BED_Z0=0, TRAM_BED_Z1=1, TRAM_EDGE_Z1=2,
            _slab_shape=lambda u, z0, z1: lambda path, k: (u, z0, z1, path),
            _edge_reach=lambda path: (0, 1.0) if path[0] == 10.0 else None)
        parts = (Part("tram_bed", None), Part("tram_edge", None), Part("rail", "keep"))
        got = {p.name: p.shape for p in ami_way_hooks.tram_dead_ends(parts, tram)}
        self.assertEqual(got["tram_bed"]([10.0, 20.0], 0), (6, 0, 1, [9.0, 10.0, 20.0]))
        self.assertEqual(got["tram_edge"]([10.0, 20.0], 0), (5, 0, 2, [8.0, 10.0, 20.0]))
        self.assertEqual(got["tram_bed"]([0.0, 20.0], 0), (6, 0, 1, [0.0, 20.0]))
        self.assertEqual(got["rail"], "keep")

    def test_hook_is_wired(self):
        """呼び出しが抜けると、描き直すまでシートの検査には出ない。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            self.assertIn('profile["track_parts"] = tram_dead_ends(profile["track_parts"])', f.read())

    def test_missing_part_stops(self):
        tram = SimpleNamespace(TRAM_END_BAND=1.0, TRAM_BED_U=5, TRAM_EDGE_U0=6, TRAM_BED_Z0=0, TRAM_BED_Z1=1, TRAM_EDGE_Z1=2,
                               _slab_shape=lambda *a: None)
        with self.assertRaises(ValueError):
            ami_way_hooks.tram_dead_ends((), tram)


class TextTest(unittest.TestCase):
    def test_names_are_translated(self):
        names = [n for n, p in ami_way.specs().items()
                 if os.path.basename(os.path.dirname(os.path.dirname(p))) in ("rail", "road", "canal", "monorail", "tram", "narrow", "wide", "crossing")]
        for lang in ("ja", "en"):
            self.assertTrue(names)
            with open(os.path.join(os.path.dirname(ami_way.INFRA), "text", lang + ".tab"), encoding="utf-8-sig") as f:
                lines = [l for l in f.read().splitlines() if l and not l.startswith(("#", "§"))]
            for name in names:
                self.assertIn(name, lines[0::2], lang)


class CommittedTest(unittest.TestCase):
    """コミットした dat と PNG が way.json と合うこと。"""

    def test_dat_matches_spec(self):
        found = ami_way.specs()
        self.assertTrue(found)
        for name, path in found.items():
            spec = ami_way.load_spec(path)
            with open(os.path.join(os.path.dirname(path), name + ".dat"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertIn(f"name={name}", lines)
            for key, value in spec["dat"].items():
                if key == "waytype[0]" and spec["kind"] == "canal_crossing":
                    key, value = "waytype[1]", value  # 狭軌 × 運河は入れ替わる（ami_way_hooks.water_first）
                self.assertIn(f"{key}={value}", lines)

    def test_wide_rail_has_no_front_image_and_the_gauge(self):
        """広軌の道（#654）は手前の絵（frontimage）を持たず、軌間 2.40m（レールの中心 1.2m）の値で描く。
        手前の絵があると、上に重ねる標準軌のレールを隠す（docs/records/2026-12-04_gauge.md の S03）。"""
        path = ami_way.specs()["pak256_wide_rail"]
        with open(os.path.join(os.path.dirname(path), "pak256_wide_rail.dat"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("frontimage", text)
        self.assertIn("waytype=maglev_track", text.splitlines())
        with open(os.path.join(os.path.dirname(path), "..", "dims.json"), encoding="utf-8") as f:
            dims = json.load(f)
        self.assertAlmostEqual(dims["rail.in"] + dims["rail.out"], 2.4)  # 内外の端の和 = 中心の間
        self.assertEqual(dims["rail.stop_post_u"], 1.2)
        for key, value in {"pier.cap_across": 10.8, "pier.cap_d": 1.2, "pier.cap_end_d": 0.5}.items():
            self.assertEqual(dims[key], value)

    def test_rail_overlay_is_a_rail_only_tram_class_track(self):
        """重ねるための標準軌のレールだけの道（#364）は、線路（track）の路面軌道の扱い（system_type=7）で、手前の絵を持たず、
        標準軌と同じ寸法（dims）・レールだけの絵（profile.rail_only）。道床・まくらぎは下の狭軌・広軌の道が描く。"""
        path = ami_way.specs()["pak256_rail_overlay"]
        spec = ami_way.load_spec(path)
        self.assertTrue(spec["profile"]["rail_only"])
        self.assertTrue(spec.get("trim_ends"))  # 外れると TrimEndsTest の対象から黙って消える
        std = ami_way.load_spec(ami_way.specs()["pak256_rail"])["dat"]
        for key in ("topspeed", "cost", "maintenance"):  # 重ねる道を普通の線路の上に敷くと置き換わるので、速さ・費用は標準軌と同じにそろえる
            self.assertEqual(spec["dat"][key], std[key], key)
        self.assertEqual(spec["dims"], ami_way.load_spec(ami_way.specs()["pak256_rail"])["dims"])
        with open(os.path.join(os.path.dirname(path), "pak256_rail_overlay.dat"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertIn("waytype=track", lines)
        self.assertIn("system_type=7", lines)
        self.assertFalse([l for l in lines if l.startswith("frontimage")])

    def test_no_deck_sets_clip_below(self):
        """高架の下の物は切る（dat に clip_below を書かない）。0 にすると、床より高い建物の屋根が走る車両の手前に描かれる（#1044）。"""
        for name, path in ami_way.specs().items():
            with open(os.path.join(os.path.dirname(path), name + ".dat"), encoding="utf-8") as f:
                self.assertNotIn("clip_below", f.read(), name)

    def test_crossing_speeds_follow_the_ways(self):
        """踏切の速さは、交わる道の way.json の topspeed（本体は道の組と速さで踏切を選ぶ）。"""
        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            if spec.get("kind") not in ami_way.CROSSING_KINDS:
                continue
            with open(os.path.join(os.path.dirname(path), name + ".dat"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            water_first = "waytype[0]=water" in lines  # 狭軌 × 運河は水路が [0]（ami_way_hooks.water_first）
            for i, (way_name, folder, way) in enumerate(ami_way.way_files(path, spec)):
                if water_first:
                    i = 1 - i
                self.assertIn(f"speed[{i}]={way['dat']['topspeed']}", lines, name)
                # ways の順が逆だと、速さが相手の道に付く
                with open(os.path.join(folder, way_name + ".dat"), encoding="utf-8") as f:
                    waytype = next(l for l in f.read().splitlines() if l.startswith("waytype=")).split("=")[1]
                self.assertIn(f"waytype[{i}]={waytype}", lines, name)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_crossing_copies_the_current_way_cells(self):
        """踏切の下地は道のシートのセルの写し。道を描き直したら踏切も描き直す（控えの .road_cells.txt と比べる）。"""
        checked = 0

        @functools.lru_cache(maxsize=None)  # 控えの行の数だけ同じシートを開くので、使い回す
        def rgb(path):
            with Image.open(path) as im:
                return im.convert("RGB")

        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            # road_below の踏切（#1638）は道路の下地を写さない
            if spec.get("kind") not in ami_way.CROSSING_KINDS or spec.get("road_below"):
                continue
            folders = {n + ".png": d for n, d, _ in ami_way.way_files(path, spec)}
            with open(os.path.join(os.path.dirname(path), name + ".road_cells.txt"), encoding="utf-8") as f:
                for line in f.read().splitlines():
                    sheet, row, col, digest = line.split()
                    x, y, size = int(col) * ami_way.CELL_SIZE, int(row) * ami_way.CELL_SIZE, ami_way.CELL_SIZE
                    cell = rgb(os.path.join(folders[sheet], sheet)).crop((x, y, x + size, y + size))
                    self.assertEqual(hashlib.sha256(cell.tobytes()).hexdigest(), digest, (name, line))
                    checked += 1
        self.assertTrue(checked)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_decks_are_drawn_from_the_current_ground_sheets(self):
        """高架・橋・坑口は地上の線路のシートを型に使う。線路を描き直したら、これらも描き直す（控えの .ground.txt と比べる。#1598）。"""
        found = ami_way.specs()
        targets = {n for n in found if ami_way.ground_sheet(n, found)}
        self.assertTrue(targets)
        stamps = {os.path.join(os.path.dirname(p), n + ami_way.GROUND_STAMP): n for n, p in found.items()}
        extra = sorted(n for path, n in stamps.items() if n not in targets and os.path.isfile(path))
        self.assertFalse(extra, f"地上のシートを読まないのに控えがある。.ground.txt を消す: {' '.join(extra)}")
        stale = []
        for path, name in stamps.items():
            if name not in targets:
                continue
            saved = None
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    saved = f.read()
            if saved != ami_way.ground_stamp(name, found):
                stale.append(name)
        self.assertFalse(stale, "地上の線路の絵が変わったか、控えが無い。描き直して、絵と .ground.txt をコミットする: "
                                f"python -X utf8 tools/ami_way.py render --force {' '.join(sorted(stale))}")

    def test_rail_crossing_copies_the_way_pixels(self):
        """線路の交差の絵は、下の道のレール（ew は列 3、ns は列 2）と、まわりの上の道（反対の列）の画素の写し（#1667）。雪は 4 行下。"""
        clear, size = (231, 255, 255), ami_way.CELL_SIZE

        def cell(path, row, col):
            with Image.open(path) as im:
                return list(im.convert("RGB").crop((col * size, row * size, (col + 1) * size, (row + 1) * size)).getdata())

        checked = 0
        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            if spec.get("kind") != "rail_crossing":
                continue
            checked += 1
            with open(os.path.join(os.path.dirname(path), name + ".dat"), encoding="utf-8") as f:
                snow = [line for line in f.read().splitlines() if "][1]=" in line]
            self.assertEqual(len(snow), 4, name)
            self.assertTrue(all(f"={name}.1." in line for line in snow), (name, snow))  # 雪は 2 行目
            (way, folder, _), (upper, upper_folder, _) = ami_way.way_files(path, spec)
            sheet = os.path.join(os.path.dirname(path), name + ".png")
            for row in range(2):
                for col, way_col, upper_col in ((0, 3, 2), (1, 2, 3)):
                    pixels = list(zip(cell(sheet, row, col), cell(os.path.join(folder, way + ".png"), row * 4, way_col),
                                      cell(os.path.join(upper_folder, upper + ".png"), row * 4, upper_col)))
                    drawn = [(p, q, u) for p, q, u in pixels if p != clear]
                    lower_only = sum(p == q and p != u for p, q, u in drawn)
                    self.assertTrue(lower_only, (name, row, col))  # 下の道のレール
                    self.assertLess(lower_only, len(drawn) / 2, (name, row, col))  # 型で抜く（下の道の道床で塗らない）
                    self.assertTrue([p for p, q, u in drawn if p == u and p != q], (name, row, col))  # まわりの上の道
                    self.assertEqual([p for p, q, u in drawn if p not in (q, u)], [], (name, row, col))
        self.assertEqual(checked, 3)

    def test_rail_crossing_snow_rows_point_at_the_second_row(self):
        text = "openimage[ns][0]=a.0.1,0,0\nopenimage[ns][1]=a.0.1,0,0\nclosedimage[ns][1]=a.0.1,0,0\n" \
               "openimage[ew][1]=a.0.0,0,0\nclosedimage[ew][1]=a.0.0,0,0\n"
        out = ami_way.ami_way_hooks.rail_crossing_snow(text)
        self.assertIn("openimage[ns][0]=a.0.1", out)
        self.assertIn("openimage[ns][1]=a.1.1", out)
        self.assertIn("closedimage[ew][1]=a.1.0", out)
        with self.assertRaises(ValueError):
            ami_way.ami_way_hooks.rail_crossing_snow("openimage[ns][1]=a.0.1,0,0\n")

    def test_profile_keys_for_pak256_shapes(self):
        """way.json に書き忘れると、絵が黙って AMI の形になるキー（docs/layout.md の「AMI の口を使う所」）。"""
        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            kind, profile = spec["kind"], spec.get("profile", {})
            if kind in ("track", "elevated", "bridge", "tram", "tram_catenary", "catenary"):
                self.assertEqual(profile.get("diag_widths"), {"gauge": 2 ** -0.5, "bed": 2 ** -0.5}, name)
            if kind in ("elevated", "bridge", "road_elevated", "road_bridge"):
                self.assertIs(profile.get("bake_walls"), True, name)
            if kind in ("road", "road_elevated", "road_bridge") and spec["base"].startswith("ami_road_trunk"):
                self.assertIs(profile.get("open_tee"), True, name)
            # 書かないと AMI の幹線の道路の値（破線・斜めの分岐・追加画像）が黙って残る
            if kind.startswith("road") and spec["base"].startswith("ami_road_trunk"):
                self.assertIn("center", profile, name)
                self.assertIn(profile["center"], ("solid", "dash", None), name)  # None は中央線の無い道（石畳）
                self.assertIs(profile.get("switch_diag"), False, name)
                self.assertIs(profile.get("ex_switches"), False, name)
            if kind == "monorail_elevated":
                self.assertIs(profile.get("mono_gate"), True, name)
                self.assertEqual(profile.get("end_from_edge"), 0, name)  # 行き止まりの桁はタイルの端まで（直線と同じ両端の門）

    def test_mouth_seam_is_on_the_tile_edge(self):
        """坑口の境の帯は、手前の辺（w は右下、n は左下）の内外を各 x で 1 画素ずつ。"""
        for face, past in (("w", lambda x, y: (x + 0.5 + 2 * (y + 0.5) - 896) / 2),
                           ("n", lambda x, y: (2 * (y + 0.5) - x - 0.5 - 384) / 2)):
            band = ami_way_hooks.mouth_seam(face)
            # 隣のセルと重なる 384 列の全部で、内側と外側が 1 画素ずつ（実際に写るのは道の絵がある列だけ）
            columns = {}
            for x, y, _, _ in band:
                columns.setdefault(x, []).append(past(x, y) > 0)
            self.assertEqual(sorted(columns), list(range(128, 512) if face == "w" else range(384)), face)
            self.assertTrue(all(sorted(v) == [False, True] for v in columns.values()), face)
            self.assertTrue(all(-1 < past(x, y) <= 1 for x, y, _, _ in band), face)
            _, ox, oy = ami_way_hooks.MOUTH_FACES[face]
            self.assertTrue(all((x - wx, y - wy) == (ox, oy) for x, y, wx, wy in band), face)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_tunnel_mouth_edges_have_the_way(self):
        """坑口の奥の絵の境の帯は、中の way の直線の絵と同じ（拡大表示の点線を覆う。#431）。"""
        found = ami_way.specs()
        checked = 0
        for name, path in found.items():
            if ami_way.load_spec(path).get("kind") not in ami_way.TUNNEL_KINDS:
                continue
            sheet = os.path.join(os.path.dirname(path), name + ".png")
            with tempfile.TemporaryDirectory() as tmp:
                copy = os.path.join(tmp, name + ".png")
                with Image.open(sheet) as im:
                    before = im.convert("RGB")
                before.save(copy)
                ami_way.extend_mouths(copy, name, found)
                with Image.open(copy) as im:
                    self.assertEqual(im.convert("RGB").tobytes(), before.tobytes(), name)
            # extend_mouths を通さず、口の向き × 季節ごとに道のシートと直に比べる
            way = ami_way.load_spec(path)["dat"]["way"]
            folder = os.path.dirname(found[way])
            with Image.open(os.path.join(folder, way + ".png")) as im:
                source = im.convert("RGB")
            tunnel_dat = os.path.join(os.path.dirname(path), name + ".dat")
            for face, direction in (("w", "ew"), ("n", "ns")):
                for end, season in ((e, s) for e in ami_way.mouth_ends(tunnel_dat) for s in (0, 1)):  # 広い口の l・r・m も
                    row, col = ami_way.dat_cell(tunnel_dat, f"backimage[{face}{end}][{season}]")
                    way_row, way_col = ami_way.dat_cell(os.path.join(folder, way + ".dat"), f"image[{direction}][{season}]")
                    sides = set()
                    for x, y, wx, wy in ami_way_hooks.mouth_seam(face):
                        color = source.getpixel((way_col * ami_way.CELL_SIZE + wx, way_row * ami_way.CELL_SIZE + wy))
                        if color == (231, 255, 255):
                            continue
                        if (name == "pak256_canal_tunnel" and color[2] - color[0] < 24
                                and not ami_way_hooks.beyond_seam(face, x, y)):
                            continue  # 運河の岸と笠石は、境の外の行だけ写す（海につないだとき、足元に岸の帯を出さない）
                        self.assertEqual(before.getpixel((col * ami_way.CELL_SIZE + x, row * ami_way.CELL_SIZE + y)), color,
                                         (name, face, season, x, y))
                        u, v = x + 0.5, y + 0.5
                        sides.add((u + 2 * v - 896 if face == "w" else 2 * v - u - 384) > 0)
                    self.assertEqual(sides, {False, True}, (name, face, end, season))
            checked += 1
        self.assertEqual(checked, 7)  # 線路・高速の線路・路面軌道・モノレール・狭軌・広軌・運河

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_monorail_bridge_ends_have_the_way(self):
        """モノレールの橋の、地上の道が手前へ続く端の絵の境に、地上の軌道の直線の絵がある（縮小・拡大の表示で地面が点で透けるのを減らす。
        #1253）。軌道を描き直して橋を描き忘れたときも止まる。写す 8 画素の場所は、ここに書いた x で見る。"""
        clear, size = (231, 255, 255), ami_way.CELL_SIZE
        found = ami_way.specs()
        name, way = "pak256_monorail_track_bridge", "pak256_monorail_track"
        path = os.path.join(os.path.dirname(found[name]), name + ".png")
        with Image.open(path) as im:
            sheet = im.convert("RGB")
        erased = sheet.copy()  # 写した画素を透明に戻した写し。extend_bridge_ends を掛けて、コミット済みの絵に戻ることを見る
        # extend_bridge_ends を通さず、縮小の穴を塞ぐ画素を道のシートと直に比べる
        base = os.path.join(os.path.dirname(found[way]), way)
        with Image.open(base + ".png") as im:
            source = im.convert("RGB")
        for face, direction, xs in (("w", "ew", range(317, 332, 2)), ("n", "ns", range(194, 179, -2))):
            for season in (0, 1):
                way_row, way_col = ami_way.dat_cell(base + ".dat", f"image[{direction}][{season}]")
                line = [(x, y, source.getpixel((way_col * size + wx, way_row * size + wy))) for x, y, wx, wy in ami_way_hooks.mouth_seam(face)
                        if x in xs and ami_way_hooks.beyond_seam(face, x, y)]
                self.assertEqual(len(line), 8, (face, season))
                self.assertNotIn(clear, [p[2] for p in line], (face, season))
                for key in ("backramp", "backramp2", "backstart", "backstart2"):
                    row, col = ami_way.dat_cell(os.path.splitext(path)[0] + ".dat", f"{key}[{face}][{season}]")
                    wrong = [(x, y) for x, y, color in line if sheet.getpixel((col * size + x, row * size + y)) != color]
                    self.assertEqual(wrong, [], (key, face, season))
                    for x, y, _ in line:
                        erased.putpixel((col * size + x, row * size + y), clear)
        self.assertNotEqual(erased.tobytes(), sheet.tobytes())
        with tempfile.TemporaryDirectory() as tmp:
            copy = os.path.join(tmp, name + ".png")
            erased.save(copy)
            ami_way.extend_bridge_ends(copy, name, found)
            with Image.open(copy) as im:
                self.assertEqual(im.convert("RGB").tobytes(), sheet.tobytes())

    def test_bridge_seam_stays_under_every_shape(self):
        """橋の端に写す画素: 境の線の外の半行までで、桁の幅の中の、隣がどの形でも桁がある所だけ（#1253）。"""
        clear, grey = (231, 255, 255), (100, 100, 100)
        full = {(x, y): grey for x in range(512) for y in range(512)}
        empty = dict.fromkeys(full, clear)
        for face in ("w", "n"):
            expected = {(x, y) for x, y, _, _ in ami_way_hooks.mouth_seam(face)
                        if 0 < (x + 0.5 + 2 * (y + 0.5) - 896 if face == "w" else 2 * (y + 0.5) - x - 0.5 - 384) <= 1
                        and (x if face == "w" else 511 - x) >= 317}
            self.assertGreater(len(expected), 8, face)
            other = dict.fromkeys(full, (10, 20, 30))  # 隣の道の色。写す色は直線の絵の色
            self.assertEqual({(x, y) for x, y, _ in ami_way_hooks.bridge_seam(face, full, [other])}, expected, face)
            self.assertEqual({c for _, _, c in ami_way_hooks.bridge_seam(face, full, [other])}, {grey}, face)
            self.assertEqual(ami_way_hooks.bridge_seam(face, full, [full, empty]), [], face)
            self.assertEqual(ami_way_hooks.bridge_seam(face, empty, [full]), [], face)
        text = "image[ew][0]=a.0.3,-1\nimage[sw1][0]=a.2.4\ndiagonal[nw][0]=a.2.1\nimage[ns][0]=a.0.2\nimage[w][1]=a.4.6\nimageup[9][0]=a.1.1\n"
        self.assertEqual(ami_way_hooks.cells_toward(text, "w", 0), [(0, 3), (2, 1), (2, 4)])

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_monorail_gate_top_is_snowy(self):
        """高架のモノレールの曲がり sw（5 列）と斜め sw（0 列）の門の梁の上面が、雪の絵（6 行）では白く、夏の絵（2 行）では灰色。"""
        path = ami_way.specs()["pak256_monorail_track_elev"]
        with Image.open(os.path.join(os.path.dirname(path), "pak256_monorail_track_elev.png")) as im:
            sheet = im.convert("RGB")
        for col, x, y in ((5, 254, 206), (0, 170, 268)):
            summer, snow = (sheet.getpixel((col * ami_way.CELL_SIZE + x, row * ami_way.CELL_SIZE + y)) for row in (2, 6))
            self.assertGreater(min(snow), 195, (col, snow))
            self.assertLess(max(summer), 185, (col, summer))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_refs_are_inside_sheet_and_drawn(self):
        for name, path in ami_way.specs().items():
            folder = os.path.dirname(path)
            with Image.open(os.path.join(folder, name + ".png")) as im:
                sheet = im.convert("RGB")
            with open(os.path.join(folder, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            refs = REF_RE.findall(text)
            self.assertTrue(refs)
            # 橋と高架の手前の絵（front で始まるキー）は、AMI の並びでは「何も描かない」空のセルを指すことがある。ほかは指すセルに絵が要る
            lines = text.splitlines()
            if ami_way.load_spec(path).get("kind") in ("bridge", "elevated", "road_bridge", "road_elevated", "monorail_bridge", "canal_elevated", "canal_bridge"):
                lines = [l for l in lines if not l.startswith("front")]
            # 架線の奥の絵（柱と腕）は、一部の曲がりと分岐では空。直線（ns・ew）の奥の絵は、柱と腕が要るので確かめる
            # 線路の架線の柱と腕は、東西の直線でも奥の絵に描く（#680。柱を手前の端へずらした #405 では手前の絵に入り、奥の絵が空だった）
            if ami_way.load_spec(path).get("kind") in ("catenary", "tram_catenary"):
                straight = ("backimage[ns]", "backimage[ew]")
                lines = [l for l in lines if not l.startswith("back") or l.startswith(straight)]
            # 跳ね橋の開いた絵（床を下ろした）の手前の絵は空。床が上がらない狭軌・広軌の橋（#974）は、閉じた絵も同じ
            if ami_way.load_spec(path).get("kind") == "canal_crossing":
                empty = "front_" if ami_way.ami_way_hooks.fixed_drawbridge(ami_way.load_spec(path)) else "front_openimage"
                lines = [l for l in lines if not l.startswith(empty)]
            drawn = set(REF_RE.findall("\n".join(lines)))
            size = ami_way.CELL_SIZE
            for ref, row, col in refs:
                self.assertEqual(ref, name)
                box = (int(col) * size, int(row) * size, (int(col) + 1) * size, (int(row) + 1) * size)
                self.assertTrue(box[2] <= sheet.width and box[3] <= sheet.height, (name, row, col))
                # 透明色だけのセルを指していない
                if (ref, row, col) in drawn:
                    self.assertIsNone(sheet.crop(box).getcolors(1), (name, row, col))  # 2 色以上ある（1 色を超えると None で、そこで数えるのをやめる）


class SeamTest(unittest.TestCase):
    """コミットした絵の、地面や壁とそろえる所（#1210）。"""

    def sheet(self, folder, name):
        with Image.open(os.path.join(ami_way.ROOT, "infra", folder, name, name + ".png")) as im:
            return im.convert("RGB")

    def test_rail_tunnel_portals_sit_on_the_ground_like_road(self):
        """線路・モノレールの坑口の上端は、道路の坑口（地面にそろう）と同じ高さ。下げる前は 2px 上だった。
        土の盛り上がる坑口（way.json の mound。#1353）の上端は、奥を向く口（s・e）では正面の壁の上の縁が下がり始める角で、壁の形から決まる。
        手前を向く口（n・w）では坂の上の端の近くまで続く土か覆いの端（車両を隠すため。#1420）で、裾が不ぞろいなので幅で見る。"""
        def edges(folder, name, rows, side):
            im, out = self.sheet(folder, name), []
            for row in rows:
                for col in (2, 3, 4, 5):
                    mask = ImageChops.difference(im.crop((col * 512, row * 512, col * 512 + 512, row * 512 + 512)),
                                                 Image.new("RGB", (512, 512), (231, 255, 255)))
                    out.append(mask.getbbox()[side])
            return out

        def tops(folder, name):
            return edges(folder, name, (0, 2), 1)   # 奥の絵（夏・雪）の上端

        def bottoms(folder, name):
            return edges(folder, name, (1, 3), 3)   # 手前の絵（夏・雪）の下端

        for folder, name in (("road", "pak256_road_tunnel"), ("rail", "pak256_rail_tunnel"), ("rail", "pak256_rail_fast_tunnel"), ("narrow", "pak256_narrow_rail_tunnel"),
                             ("wide", "pak256_wide_rail_tunnel"), ("monorail", "pak256_monorail_track_tunnel"), ("canal", "pak256_canal_tunnel")):
            cover = ami_way.load_spec(ami_way.specs()[name])["mound"]
            wing = ami_way.ami_way_mound.COVERS[cover][0].around({"road": 4.66, "canal": 3.60}.get(folder, 1.70), 1.5, 2.9).wing
            for season in (0, 4):
                n, s, e, w = tops(folder, name)[season:season + 4]
                for y in (s, e):
                    self.assertAlmostEqual(y, 256 - 64 - 6.4 * (5 + wing), delta=1.5, msg=name)
                for y in (n, w):
                    self.assertTrue(125 <= y <= 141, (name, y))
            self.assertEqual(bottoms(folder, name), bottoms("road", "pak256_road_tunnel"), name)

    def test_bridge_ramp_foot_is_painted_like_the_abutment(self):
        """坂の下端の床の下の帯は、鋼の色でなく下の壁（コンクリート）の色。"""
        for folder, name, points, limit in (
                ("road", "pak256_road_bridge", ((3932, 766), (3933, 771), (3939, 772)), 6),
                ("rail", "pak256_rail_bridge", ((3912, 754), (3924, 754), (3936, 754)), 14),
                ("rail", "pak256_rail_fast_bridge", ((3912, 754), (3924, 754), (3936, 754)), 14),
                ("narrow", "pak256_narrow_rail_bridge", ((3912, 754), (3924, 754), (3936, 754)), 14),
                ("wide", "pak256_wide_rail_bridge", ((3912, 754), (3924, 754), (3936, 754)), 14)):
            im = self.sheet(folder, name)
            for xy in points:
                rgb = im.getpixel(xy)
                self.assertLessEqual(max(rgb) - min(rgb), limit, (name, xy, rgb))


class CursorTest(unittest.TestCase):
    def test_ground_cursor_looks_like_the_way(self):
        """地上の道・線路のカーソルは、南北の直線と同じ路面で、速さの札は色が付いている（粒を後からかけるとカーソルだけ古い絵になり、
        灰色そろえを後からかけると札が灰色になった。#1681）"""
        import numpy as np

        checked = []
        for folder, _, files in os.walk(os.path.join(ami_way.ROOT, "infra")):
            name = os.path.basename(folder)
            if name + ".dat" not in files or any(w in name for w in ("bridge", "elev", "tunnel", "depot", "catenary")):
                continue
            dat = ami_way.way_icons.read_dat(os.path.join(folder, name + ".dat"))
            if "cursor" not in dat or "image[ns][0]" not in dat:
                continue
            with Image.open(os.path.join(folder, name + ".png")) as im:
                sheet = im.convert("RGB")
            cursor, way = (sheet.crop((c * 512, r * 512, (c + 1) * 512, (r + 1) * 512))
                           for r, c in (ami_way.way_icons.cell_of(dat[k]) for k in ("cursor", "image[ns][0]")))
            a, b = np.asarray(cursor), np.asarray(way)
            drawn = (b != (231, 255, 255)).any(axis=2)  # 直線の描かれている画素。カーソルに欠けても差に数える
            self.assertEqual(int(((a != b).any(axis=2) & drawn).sum()), 0, name)
            badge = a[(a != (231, 255, 255)).any(axis=2) & (b == (231, 255, 255)).all(axis=2)].astype(int)
            self.assertGreater(float((badge.max(axis=1) - badge.min(axis=1) > 40).mean()), 0.2, name + " の札が灰色")
            checked.append(name)
        for name in ("pak256_road_dirt", "pak256_road_concrete", "pak256_road_cobble", "pak256_tram_track_cobble"):
            self.assertIn(name, checked)

    def test_bridge_cursor_badges(self):
        """橋のカーソルの札は色が付いている（#1687）。"""
        import numpy as np

        checked = []
        for folder, _, files in os.walk(os.path.join(ami_way.ROOT, "infra")):
            name = os.path.basename(folder)
            if name + ".dat" not in files or "bridge" not in name:
                continue
            dat = ami_way.way_icons.read_dat(os.path.join(folder, name + ".dat"))
            r, c = ami_way.way_icons.cell_of(dat["cursor"])
            with Image.open(os.path.join(folder, name + ".png")) as im:
                badge = np.asarray(im.convert("RGB").crop((c * 512, r * 512, (c + 1) * 512, r * 512 + 188))).astype(int)
            drawn = badge[(badge != (231, 255, 255)).any(axis=2)]
            self.assertGreater(float((drawn.max(axis=1) - drawn.min(axis=1) > 40).mean()), 0.2, name + " の札が灰色")
            checked.append(name)
        for name in ("pak256_road_bridge_stone", "pak256_road_bridge", "pak256_rail_bridge", "pak256_canal_bridge"):
            self.assertIn(name, checked)


class LevelSheetTest(unittest.TestCase):
    """灰色の段そろえ（greys.level_steps）が、道の描き方につながっていること（#953）。"""

    def test_wiring(self):
        self.assertIn("greys.py", ami_way.TOOL_FILES)
        self.assertLessEqual(set(ami_way_hooks.MONO_KINDS), set(ami_way_hooks.LEVEL_KINDS))
        with tempfile.TemporaryDirectory() as folder:
            sheet = os.path.join(folder, "sheet.png")
            Image.new("RGB", (9, 9), (103, 104, 101)).save(sheet)
            ami_way.level_sheet(sheet)
            with Image.open(sheet) as out:
                self.assertEqual({c >> 3 for c in out.getpixel((4, 4))}, {104 >> 3})

    def test_mask_limits_the_levelled_area(self):
        """部品のマスク（#953）の白い所だけがそろい、黒と、マスクの透明の色の所は変わらない。マスクが無ければ止まる。"""
        self.assertIn("ami_way_deck.py", ami_way.TOOL_FILES)
        self.assertFalse(set(ami_way_hooks.DECK_KINDS) & set(ami_way_hooks.LEVEL_KINDS))
        self.assertLessEqual(set(ami_way_hooks.DECK_KINDS), set(ami_way.KINDS))
        before = (103, 104, 101)
        with tempfile.TemporaryDirectory() as folder:
            sheet, mask = os.path.join(folder, "sheet.png"), os.path.join(folder, "mask.png")
            Image.new("RGB", (30, 9), before).save(sheet)
            with self.assertRaises(SystemExit), mock.patch("sys.stderr", new_callable=io.StringIO):
                ami_way.level_sheet(sheet, mask)
            own = Image.new("RGB", (30, 9), (255, 255, 255))
            own.paste((0, 0, 0), (10, 0, 20, 9))
            own.paste((231, 255, 255), (20, 0, 30, 9))
            own.save(mask)
            ami_way.level_sheet(sheet, mask)
            with Image.open(sheet) as out:
                self.assertEqual({c >> 3 for c in out.getpixel((4, 4))}, {104 >> 3})
                self.assertEqual([out.getpixel((x, 4)) for x in (14, 24)], [before, before])


class TrimEndsTest(unittest.TestCase):
    """曲がり・T 字・十字の角の道床のはみ出しを消したコミット済みのシートと dat（#506）。AMI・Blender は使わない。"""

    def test_trim_ends_is_a_rail_key(self):
        spec = {"kind": "track", "drop": 4, "base": "ami_x", "dat": KindTest.DAT}
        self.assertTrue(KindTest().load(dict(spec, trim_ends=True))["trim_ends"])
        elevated = dict(spec, kind="elevated", pier={"base": "ami_x", "offset": 0}, pier_box=[1, 1], trim_ends=True)
        self.assertTrue(KindTest().load(elevated)["trim_ends"])
        for bad in (dict(spec, trim_ends="yes"), dict(spec, kind="bridge", pier_box=[1, 1], trim_ends=True)):
            with self.assertRaises(SystemExit):
                KindTest().load(bad)

    def trimmed(self, kind="track"):
        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            if spec.get("trim_ends") and spec["kind"] == kind:
                yield name, os.path.join(os.path.dirname(path), name)

    def test_dat_splits_corners_from_diagonals(self):
        self.assertIn("pak256_rail", [name for name, _ in self.trimmed()])
        for name, stem in self.trimmed():
            with open(stem + ".dat", encoding="utf-8") as f:
                text = f.read()
            for season, row in ((0, 2), (1, 6)):
                for col, corner in enumerate(("sw", "nw", "ne", "se")):
                    self.assertIn(f"diagonal[{corner}][{season}]={name}.{row}.{col},", text)
                    self.assertIn(f"image[{corner}][{season}]={name}.{row}.{col + 5},", text)

    # (行, 列): 削って透明になる画素。行は夏（雪は 4 行下）。曲がりは 2 行の 5〜8 列、T 字・十字は 3 行の 5〜9 列
    REMOVED = {
        (2, 5): ((206, 214), (204, 216)), (2, 7): ((305, 214), (307, 216)), (2, 8): ((175, 279), (336, 279)),
        (3, 5): ((305, 214), (175, 279), (336, 279)), (3, 6): ((305, 214),), (3, 7): ((206, 214),),
        (3, 8): ((206, 214), (175, 279), (333, 279)), (3, 9): ((206, 214), (305, 214), (175, 279), (336, 279)),
    }
    KEPT = {(2, 5): ((206, 217), (195, 253)), (2, 7): ((305, 217), (323, 253)), (2, 8): ((180, 279), (331, 279), (266, 287))}  # 消してはいけない画素（斜めの隣に覆われない所と、道床の中）

    @staticmethod
    def parts(row, col):
        """角の形を作るコマ (行, 列)。曲がりは直線、T 字・十字は直線と曲がり（切り替わった絵は残る曲がり）。"""
        if row == 2 and col < 10:
            corner = next(n for n, c in ami_way_trim.CORNERS.items() if c[1] == col)
            return [ami_way_trim.STRAIGHT[edge][0] for edge in corner]
        for name, (first, straight, turns) in ami_way_trim.JUNCTIONS.items():
            for state, cell in enumerate(ami_way_trim.junction_cells(*first)):
                if cell == (row, col):
                    return ([ami_way_trim.LINE_CELL[k] for k in straight]
                            + [(2, ami_way_trim.CORNERS[t][1]) for t in ami_way_trim.cell_turns(name, turns, state)])
        raise ValueError((row, col))

    def rail_only(self, name):
        """レールだけの絵の道（profile.rail_only。#364）。下の位置を決めた画素の検査は道床の画素を指すので、この道には当てない。"""
        return bool(ami_way.load_spec(ami_way.specs()[name]).get("profile", {}).get("rail_only"))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_committed_sheet_is_trimmed(self):
        """コミットしたシートの角が削れていて、もう 1 回かけても変わらない。"""
        for name, stem in self.trimmed():
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")
            again = sheet.copy()
            spec = ami_way.load_spec(ami_way.specs()[name])
            ami_way_trim.trim(again, self.rail_only(name), ami_way_trim.has_apron(spec),
                              ami_way_trim.rail_offset(ami_way_hooks.dims_of(spec, ami_way.specs()[name])))  # 切り替えの絵（10〜14 列）も含めて変わらない
            self.assertEqual(again.tobytes(), sheet.tobytes(), name)
            if self.rail_only(name):
                continue

            def pixel(row, col, x, y):
                return sheet.getpixel((col * ami_way.CELL_SIZE + x, row * ami_way.CELL_SIZE + y))

            apron = ami_way_trim.has_apron(ami_way.load_spec(ami_way.specs()[name]))
            removed = dict(self.REMOVED)
            for (row, col), points in self.REMOVED.items():
                if row == 3:  # 分岐器が切り替わった時の絵（2・3 行の 10〜14 列）も同じ点が消える（#527）
                    removed[(2, col + 5)] = removed[(3, col + 5)] = points
            for season in (0, 4):
                for (row, col), points in removed.items():
                    for x, y in points:
                        if (row, col, x, y) == (2, 5, 204, 216) and pixel(season, 3, x, y) != ami_way_trim.CLEAR:
                            continue  # どの軌間も、直線のコマにも画素がある点は、直線の帯の外ではない（狭軌は直線の縁の草が出る。#954）
                        if apron and any(pixel(r + season, c, x, y) != ami_way_trim.CLEAR for r, c in self.parts(row, col)):
                            continue  # 路肩のある線路は帯が広く、形を作る直線・曲がりにある点は形の外ではない（#1511）
                        self.assertEqual(pixel(row + season, col, x, y), ami_way_trim.CLEAR, (name, row + season, col, x, y))
                # 切り替えの絵の奥の角は、重なる曲がりと直線があるセル（値 1 の nse・sew・nsew）だけ、y=217 まで直線の画素になっている
                for col, x0, source in ((10, 304, (0, 2)), (13, 204, (0, 3)), (14, 204, (0, 3)), (14, 304, (0, 2))):
                    for y in range(210, 218):
                        for x in range(x0, x0 + 4):
                            want = pixel(source[0] + season, source[1], x, y)
                            if want != ami_way_trim.CLEAR:
                                self.assertEqual(pixel(2 + season, col, x, y), want, (name, season, col, x, y))
                for (row, col), points in self.KEPT.items():
                    for x, y in points:
                        if pixel(row + season, col - 5, x, y) == ami_way_trim.CLEAR:
                            continue  # 切る前の斜めのコマにも無い点（砂利の縁の出入り。#954）
                        self.assertNotEqual(pixel(row + season, col, x, y), ami_way_trim.CLEAR, (name, row + season, col, x, y))
                # 奥の角: 側面の色が重ならないよう、北西の曲がり（2 行 6 列）か直線の画素になっている
                for col, x0, source in ((6, 304, (2, 6)), (7, 204, (2, 6)), (8, 204, (0, 3)), (9, 204, (2, 6)),
                                        (9, 304, (2, 6)), (5, 304, (0, 2))):
                    for y in ami_way_trim.BACK_ROWS:
                        for x in range(x0, x0 + 4):
                            want = pixel(source[0] + season, source[1], x, y)
                            if want != ami_way_trim.CLEAR:
                                self.assertEqual(pixel(3 + season, col, x, y), want, (name, season, col, x, y))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_stops_the_flat_branch_at_the_outer_rail(self):
        """下側の横向きの枝の奥のレールは、本線の外側のレールより先が本線のコマの画素になる（#1585）。内側は残る。"""
        size, rail_m = ami_way.CELL_SIZE, 0.75
        sheet = Image.new("RGB", (15 * size, 8 * size), ami_way_trim.CLEAR)
        line, branch = (90, 90, 90), (200, 200, 200)
        row = 282  # 標準軌の奥のレールの行
        for x, y, color in ((180, row, line), (200, row, line)):
            sheet.putpixel((2 * size + x, y), color)  # 本線（ns）
        for x in (180, 200):
            sheet.putpixel((5 * size + x, 3 * size + row), branch)  # 分岐 nse
        ami_way_trim._cut_stubs(sheet, 0, {"ns": sheet.crop((2 * size, 0, 3 * size, size)).load(),
                                           "we": sheet.crop((3 * size, 0, 4 * size, size)).load()}, rail_m, ami_way_trim.BOTTOM_ROW)
        self.assertEqual(sheet.getpixel((5 * size + 180, 3 * size + row)), line)
        self.assertEqual(sheet.getpixel((5 * size + 200, 3 * size + row)), branch)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_removes_straight_end_tips(self):
        """直線の端の角は、縦向きの曲がりの縁より外の、隣の直線が同じ所を描く画素だけが消える（#1585）。"""
        size = ami_way.CELL_SIZE
        sheet = Image.new("RGB", (15 * size, 4 * size), ami_way_trim.CLEAR)
        gray = (90, 90, 90)
        mx, my = ami_way_trim.MID["n"]
        ox, oy = ami_way_trim.OFFSET["n"]
        for x in (mx + 8, mx + 9, mx + 10):  # 直線 ns の端の角（(0,2)）
            sheet.putpixel((2 * size + x, my - 5), gray)
        curve = Image.new("RGB", (size, size), ami_way_trim.CLEAR)
        curve.putpixel((mx + 8 - ox, my - 5 - oy), gray)  # 曲がりの縁は mx+8 まで
        neighbor = Image.new("RGB", (size, size), ami_way_trim.CLEAR)
        for x in (mx + 8, mx + 9):  # 隣の直線は mx+9 まで描く
            neighbor.putpixel((x - ox, my - 5 - oy), gray)
        empty = Image.new("RGB", (size, size), ami_way_trim.CLEAR)
        lines = dict.fromkeys(ami_way_trim.LINE_CELL, empty.load())
        lines[ami_way_trim.STRAIGHT["n"][1]] = neighbor.load()
        ami_way_trim._trim_end_tips(sheet, 0, {"sw": curve.load(), "ne": empty.load()}, lines)
        self.assertEqual([sheet.getpixel((2 * size + x, my - 5)) for x in (mx + 8, mx + 9, mx + 10)],
                         [gray, ami_way_trim.CLEAR, gray])

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_runs_the_tip_and_stub_passes(self):
        """trim は直線の端の角と枝の奥のレールを、trim_elevated は枝の奥のレールを直し、レールの値はシートの両方の季節へ渡る（#1585）。"""
        size = ami_way.CELL_SIZE
        for function, rows, tips_calls in ((ami_way_trim.trim, 8, 2), (ami_way_trim.trim_elevated, 16, 0)):
            sheet = Image.new("RGB", (15 * size, rows * size), ami_way_trim.CLEAR)
            with mock.patch.object(ami_way_trim, "_trim_end_tips") as tips, mock.patch.object(ami_way_trim, "_cut_stubs") as stubs:
                function(sheet, rail_m=0.75)
            self.assertEqual((tips.call_count, stubs.call_count), (tips_calls, 2), function.__name__)
            self.assertEqual({c.args[3] for c in stubs.call_args_list}, {0.75})
        self.assertEqual({side for _, side, _ in ami_way_trim.STUBS}, {-1, 1})
        self.assertEqual(ami_way_trim.rail_offset({"rail.in": 0.5, "rail.out": 1.0}), 0.75)
        self.assertIsNone(ami_way_trim.rail_offset({}))

    def test_flat_rail_head_is_wider(self):
        """画面で横向きの経路のレールの頭だけ太い。スラブと、ほかの向きは変えない（#1585）。Blender の中の部品は偽物にする。"""
        fakes = {name: mock.MagicMock() for name in ("bmesh", "bpy", "mathutils", "ami_way_concrete")}
        with mock.patch.dict(sys.modules, fakes):
            import ami_way_rail

            class Point:
                def __init__(self, x, y):
                    self.x, self.y = x, y

                def __sub__(self, other):
                    return Point(self.x - other.x, self.y - other.y)

            def width(dx, dy, look):
                R = mock.MagicMock()
                track = SimpleNamespace(R=R, rail=(0.7, 0.8), look=look, top=0.2)
                ami_way_rail.Track.rail_head(track, [Point(0, 0), Point(dx, dy)], 1)
                us = [u for u, _ in R.sweep.call_args_list[0].args[1]]
                return max(us) - min(us)

            self.assertAlmostEqual(width(5, 5, {}), width(5, 0, {}) * ami_way_rail.FLAT_HEAD_K)
            self.assertAlmostEqual(width(5, -5, {}), width(5, 0, {}))
            self.assertAlmostEqual(width(5, 5, {"slab": True}), width(5, 0, {}))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_switched_cells_have_no_stray_pixels(self):
        """切り替わった絵（値 1・2）の画素は、直線か、そのセルに残る曲がりの絵にある画素だけ（消した向きの色が出っ張らない。#581）。"""
        size = ami_way.CELL_SIZE
        for name, stem in self.trimmed():
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")

            def cell(row, col):
                return sheet.crop((col * size, row * size, (col + 1) * size, (row + 1) * size)).load()

            for season in (0, 4):
                for junction, ((_, col), straight, _turns) in ami_way_trim.JUNCTIONS.items():
                    for state in (1, 2):
                        shapes = [ami_way_trim.LINE_CELL[k] for k in straight]
                        shapes += [(2, ami_way_trim.CORNERS[k][1]) for k in ami_way_trim.SWITCH_TURNS[junction][state - 1]]
                        masks = [cell(row + season, c) for row, c in shapes]
                        px = cell(1 + state + season, col + 5)
                        stray = [(x, y) for y in range(size) for x in range(size)
                                 if px[x, y] != ami_way_trim.CLEAR and all(m[x, y] == ami_way_trim.CLEAR for m in masks)]
                        if self.rail_only(name):  # レールだけの道は、新・北南西・十字の状態 2 の奥の角で、横のレールの両端が 3〜5px ずつ直線より長い（2 行・各 10 画素。#364）
                            # 升の境のレールの端は、斜めと直線で 1 画素ずれることがある（セルごとに 3 つまで。描かれた画素の隣だけ。#954）
                            ends = [(x, y) for x, y in stray if y > 280]
                            self.assertLessEqual(len(ends), 3, (name, season, junction, state, ends))
                            for x, y in ends:
                                self.assertTrue(any(m[x + a, y + b] != ami_way_trim.CLEAR for m in masks for a in (-1, 0, 1) for b in (-1, 0, 1)), (name, junction, x, y))
                            stray = [q for q in stray if q not in ends]
                            # 横向きのレールの頭を太くした（#1585）ので、新と十字は 1 画素長い
                            self.assertEqual(len(stray), {"new": 21, "nsw": 20, "nsew": 21}.get(junction, 0) if state == 2 else 0, (name, season, junction, state))
                            self.assertTrue(all(221 <= y <= 223 for _, y in stray), (name, season, junction, state, stray))
                            continue
                        self.assertEqual(stray, [], (name, season, junction, state))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_keeps_only_the_turns_of_each_cell(self):
        """合成のシートで、T 字・十字のセルは、そのセルに残る曲がりの画素だけを残す（切り替えの絵は残る向きだけ。#581）。
        曲がりごとの目印は、奥の角の帯と、隣のコマとつなぐ窓（_keep_joins）の外に置く。"""
        size, clear = ami_way.CELL_SIZE, ami_way_trim.CLEAR
        probes = {"sw": (220, 253), "nw": (256, 235), "ne": (292, 253), "se": (256, 271)}
        sheet = Image.new("RGB", (15 * size, 8 * size), clear)
        cells = [(name, state, cell, turns) for name, (first, _, turns) in ami_way_trim.JUNCTIONS.items()
                 for state, cell in enumerate(ami_way_trim.junction_cells(*first))]
        for season in ami_way_trim.SEASON_ROWS:
            for corner, (col, _, _) in ami_way_trim.CORNERS.items():
                x, y = probes[corner]
                sheet.putpixel((col * size + x, (2 + season) * size + y), (10, 20, 30))
            for _, _, (row, col), _ in cells:
                for x, y in probes.values():
                    sheet.putpixel((col * size + x, (row + season) * size + y), (10, 20, 30))
            # 奥の角の置きかえは、切り替えの絵では y=217 まで（レールを消した所があるので、直線のレールを写さない）
            for y in (214, 219):
                sheet.putpixel((2 * size + 305, season * size + y), (50, 60, 70))
                sheet.putpixel((10 * size + 305, (2 + season) * size + y), (80, 90, 100))
        ami_way_trim.trim(sheet)
        for season in ami_way_trim.SEASON_ROWS:
            got = [sheet.getpixel((10 * size + 305, (2 + season) * size + y)) for y in (214, 219)]
            self.assertEqual(got, [(50, 60, 70), (80, 90, 100)], season)
        for season in ami_way_trim.SEASON_ROWS:
            for name, state, (row, col), turns in cells:
                kept = {c for c, (x, y) in probes.items() if sheet.getpixel((col * size + x, (row + season) * size + y)) != clear}
                self.assertEqual(kept, set(ami_way_trim.cell_turns(name, turns, state)), (name, state, season))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_does_not_give_back_gravel_outside_a_junction(self):
        """T 字・十字の、直線と曲がりを重ねた形の外の画素は、斜めの隣に覆われなくても、砂利の地上の線路では戻さない（#954）。
        レールだけの絵は戻す。"""
        size, clear, color = ami_way.CELL_SIZE, ami_way_trim.CLEAR, (10, 20, 30)
        (row, col), x, y = ami_way_trim.JUNCTIONS["sew"][0], 170, 221  # w の辺の中点の窓の中
        for rail_only, want in ((False, clear), (True, color)):
            sheet = Image.new("RGB", (15 * size, 8 * size), clear)
            sheet.putpixel((col * size + x, row * size + y), color)
            ami_way_trim.trim(sheet, rail_only)
            self.assertEqual(sheet.getpixel((col * size + x, row * size + y)), want, rail_only)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_turns_gravel_over_the_apron_into_earth(self):
        """路肩のある線路は、形のコマが土だけの所の砂利を土の色にする。路肩の無い線路は変えない（#1511）。"""
        size, clear, gravel, earth = ami_way.CELL_SIZE, ami_way_trim.CLEAR, (110, 110, 100), (130, 100, 75)
        (row, col), x, y = ami_way_trim.JUNCTIONS["sew"][0], 170, 221
        for apron, want in ((False, gravel), (True, earth)):
            sheet = Image.new("RGB", (15 * size, 8 * size), clear)
            sheet.putpixel((col * size + x, row * size + y), gravel)
            line_row, line_col = ami_way_trim.LINE_CELL["we"]
            sheet.putpixel((line_col * size + x, line_row * size + y), earth)
            ami_way_trim.trim(sheet, apron=apron)
            self.assertEqual(sheet.getpixel((col * size + x, row * size + y)), want, apron)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_committed_elevated_sheet_has_clean_back_corners(self):
        """高架の奥の角は、分岐器の絵も含めて直線か北西の曲がりの画素になっている（#527）。"""
        self.assertEqual([name for name, _ in self.trimmed("elevated")], ["pak256_narrow_rail_elev", "pak256_rail_elev", "pak256_rail_fast_elev", "pak256_wide_rail_elev"])
        for name, stem in self.trimmed("elevated"):
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")
            again = sheet.copy()
            ami_way_trim.trim_elevated(again)
            self.assertEqual(again.tobytes(), sheet.tobytes(), name)

            def pixel(row, col, x, y):
                return sheet.getpixel((col * ami_way.CELL_SIZE + x, row * ami_way.CELL_SIZE + y))

            # ((行, 列), 左端の x, 画素の元の (行, 列))。行は夏（雪は 8 行下）
            for (row, col), x0, source in self.ELEVATED_SOURCES:
                for season in (0, 8):
                    for y in range(210, 218 if row == 2 else 226):
                        for x in range(x0, x0 + 4):
                            want = pixel(source[0] + season, source[1], x, y)
                            got = pixel(row + season, col, x, y)
                            if ami_way_trim.CLEAR not in (want, got):
                                self.assertEqual(got, want, (name, row + season, col, x, y))

    # 高架で書き換える所の全部。((行, 列), 左端の x, 画素の元の (行, 列))
    ELEVATED_SOURCES = [((2, 5), 204, (0, 3)), ((2, 7), 304, (0, 2)), ((3, 5), 304, (0, 2)), ((3, 6), 304, (2, 6)),
                        ((3, 7), 204, (2, 6)), ((3, 8), 204, (0, 3)), ((3, 9), 204, (2, 6)), ((3, 9), 304, (2, 6))]
    # 切り替えの絵は、重なる曲がりと直線があるセル（値 1 の nse・sew・nsew）だけ書き換える（#581）
    ELEVATED_SOURCES += [((2, col), x0, source) for col, x0, source in (
        (10, 304, (0, 2)), (13, 204, (0, 3)), (14, 204, (0, 3)), (14, 304, (0, 2)))]

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_elevated_copies_only_the_back_corners(self):
        """セルごとに違う色のシートに掛けて、どの画素がどのセルから来たかを確かめる（#527）。行の範囲は固定の値で見る。"""
        size = ami_way.CELL_SIZE

        def color(row, col):
            return (col * 10, row * 10, 7)

        sheet = Image.new("RGB", (15 * size, 16 * size))
        for row in range(16):
            for col in range(15):
                sheet.paste(color(row, col), (col * size, row * size, (col + 1) * size, (row + 1) * size))
        ami_way_trim.trim_elevated(sheet)
        listed = {(cell, x0) for cell, x0, _ in self.ELEVATED_SOURCES}
        for season in (0, 8):
            for row in (2, 3):
                for col in range(5, 15):
                    for x0 in (204, 304):
                        if ((row, col), x0) not in listed:  # 一覧に無い角は変えない
                            self.assertEqual(sheet.getpixel((col * size + x0, (row + season) * size + 214)),
                                             color(row + season, col), (row + season, col, x0))
        for (row, col), x0, source in self.ELEVATED_SOURCES:
            for season in (0, 8):
                copied = range(210, 218 if row == 2 else 226)
                for y in range(206, 230):
                    for x in range(x0, x0 + 4):
                        want = color(source[0] + season, source[1]) if y in copied else color(row + season, col)
                        self.assertEqual(sheet.getpixel((col * size + x, (row + season) * size + y)), want,
                                         (row + season, col, x, y))
                for x in (x0 - 1, x0 + 4):
                    self.assertEqual(sheet.getpixel((col * size + x, (row + season) * size + 214)),
                                     color(row + season, col), (row + season, col, x))


class DatCallTest(unittest.TestCase):
    """kind ごとに呼ぶ AMI の ami_dat.py の関数。偽の ami_dat・catalog を置いて、実際に子の Python を走らせる。"""
    FAKE = (
        "class sheet_rows:\n    way_snow_rows = staticmethod(lambda front: 8 if front else 4)\n    canal_snow_rows = staticmethod(lambda front: 4)\n"
        "def bridge_dat_text(*a): return 'bridge ' + ' '.join(a)\n"
        "def tunnel_dat_text(*a): return 'tunnel ' + ' '.join(a)\n"
        "def pier_dat_text(*a): return 'pier ' + ' '.join(a)\n"
        "def depot_dat_text(d): return 'depot ' + d.name\n"
        "def dat_text(*a, front=None): return 'way ' + ' '.join(a) + f' front={front}'\n"
        "def wall_dat_text(*a, catenary, tram): return 'wall ' + ' '.join(a) + f' catenary={catenary} tram={tram}'\n")

    def test_each_kind(self):
        with tempfile.TemporaryDirectory() as ami:
            os.mkdir(os.path.join(ami, "blender"))
            for name, body in (("ami_dat.py", self.FAKE),
                               ("catalog.py", "class D:\n    name = 'a_b'\nDEPOTS = [D]\n")):
                with open(os.path.join(ami, "blender", name), "w", encoding="utf-8") as f:
                    f.write(body)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            for kind, want in (("road", "way a_b a_b front=None"), ("track", "way a_b a_b front=None"),
                               ("elevated", "way a_b a_b front=True"), ("bridge", "bridge a_b a a_b"),
                               ("tunnel", "tunnel a_b a a_b"), ("pier", "pier a_b a_b"), ("depot", "depot a_b"),
                               ("canal", "way a_b a_b front=None"), ("canal_elevated", "way a_b a_b front=True"),
                               ("canal_bridge", "bridge a_b a a_b"), ("monorail", "way a_b a_b front=None"),
                               ("monorail_elevated", "way a_b a_b front=None"),
                               ("monorail_bridge", "bridge a_b a a_b"),
                               ("monorail_tunnel", "tunnel a_b a a_b"), ("road_elevated", "way a_b a_b front=True"),
                               ("road_bridge", "bridge a_b a a_b"), ("road_tunnel", "tunnel a_b a a_b"),
                               ("tram", "way a_b a_b front=None"), ("catenary", "wall a_b a_b catenary=True tram=False"),
                               ("tram_catenary", "wall a_b a_b catenary=True tram=True")):
                self.assertEqual(ami_way.ami_dat_text(ami, env, "a_b", kind).strip(), want, kind)


class PrepareAmiTest(unittest.TestCase):
    """手元の AMI の clone に無いコミットは、GitHub（ここでは代わりの一時リポジトリ）から取る。"""

    def git(self, repo, *args):
        cmd = ["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args]
        return subprocess.run(cmd, check=True, capture_output=True).stdout.decode().strip()

    def commit(self, repo, name):
        os.makedirs(os.path.join(repo, "addons", "ami"), exist_ok=True)
        with open(os.path.join(repo, "addons", "ami", name), "w", encoding="utf-8") as f:
            f.write(name)
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", name)
        return self.git(repo, "rev-parse", "HEAD")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)  # Windows は git の物が読み取り専用
        self.addCleanup(tmp.cleanup)
        self.github, self.local = os.path.join(tmp.name, "github"), os.path.join(tmp.name, "local")
        subprocess.run(["git", "init", "-q", self.github], check=True)
        self.old = self.commit(self.github, "a")
        subprocess.run(["git", "clone", "-q", self.github, self.local], check=True)
        self.new = self.commit(self.github, "b")
        self.git(self.github, "config", "uploadpack.allowAnySHA1InWant", "true")
        self.work = os.path.join(tmp.name, "work")

    def prepare(self, commit, url):
        with mock.patch.object(ami_way, "WORK", self.work), mock.patch.object(ami_way, "AMI_URL", url):
            return ami_way.prepare_ami(self.local, commit)

    def test_missing_commit_comes_from_github(self):
        refs = self.git(self.local, "for-each-ref")
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            ami = self.prepare(self.new, self.github)
        self.assertIn(self.github, out.getvalue())  # 取った元をログに出す
        self.assertTrue(os.path.isfile(os.path.join(ami, "b")))
        self.assertFalse(ami_way.has_commit(self.local, self.new))
        self.assertEqual(self.git(self.local, "for-each-ref"), refs)

    def test_local_commit_does_not_ask_github(self):
        ami = self.prepare(self.old, os.path.join(self.work, "no-such-repo"))
        self.assertTrue(os.path.isfile(os.path.join(ami, "a")))


class OrderTest(unittest.TestCase):
    def test_icon_sources_are_drawn_first(self):
        """アイコンが読む物（トンネルは中の way、架線は下に敷く道）は先に描く。"""
        found = ami_way.specs()
        self.assertEqual(ami_way.icon_deps("pak256_rail_tunnel", found), ["pak256_rail"])
        self.assertEqual(ami_way.icon_deps("pak256_road_tunnel", found), ["pak256_road_inter"])
        self.assertEqual(ami_way.icon_deps("pak256_monorail_track_tunnel", found), ["pak256_monorail_track"])
        self.assertEqual(ami_way.icon_deps("pak256_rail_catenary", found), ["pak256_rail"])
        self.assertEqual(ami_way.icon_deps("pak256_tram_catenary", found), ["pak256_tram_track"])
        for names in (list(found), list(reversed(list(found)))):
            order = ami_way.render_order(names, found)
            for name in found:
                for dep in ami_way.icon_deps(name, found):
                    self.assertLess(order.index(dep), order.index(name), name)
        self.assertIn("icons_config.json", ami_way.TOOL_FILES)

    def test_floor_tracks_are_drawn_after_the_ground_track(self):
        """高架・橋・坑口は、灰色をそろえる範囲に地上の線路のシートを読むので、後に描く（rail_leveler。#954）。"""
        found = ami_way.specs()
        for way in ("pak256_rail", "pak256_narrow_rail", "pak256_wide_rail"):
            self.assertIsNone(ami_way.level_ground(way, found))
            for suffix in ("_elev", "_bridge", "_tunnel"):
                name = way + suffix
                self.assertEqual(ami_way.level_ground(name, found), way)
                self.assertEqual(ami_way.render_order([name, way], found), [way, name])
                self.assertEqual(ami_way.waits_for(name, found, list(found)), {way}, name)
                self.assertEqual(ami_way.waits_for(name, found, [name]), set())

    def test_monorail_bridge_is_drawn_after_the_ground_track(self):
        """モノレールの橋は、端の境の帯に地上の軌道のシートを写すので、後に描く（extend_bridge_ends。#1253）。"""
        found = ami_way.specs()
        name, way = "pak256_monorail_track_bridge", "pak256_monorail_track"
        self.assertEqual(ami_way.ground_sheet(name, found), way)
        self.assertIsNone(ami_way.ground_sheet(way, found))
        self.assertEqual(ami_way.ground_sheet("pak256_rail_bridge", found), "pak256_rail")
        self.assertEqual(ami_way.render_order([name, way], found), [way, name])
        self.assertEqual(ami_way.waits_for(name, found, [name, way]), {way})
        self.assertIsNotNone(ami_way.done_state(name, found, "0" * 40)["ground"])

    def test_crossings_are_last(self):
        kinds = {"a_depot": "depot", "b": "track", "c": "road", "a_crossing": "crossing", "a_bridge": "canal_crossing"}
        with mock.patch.object(ami_way, "load_spec", lambda p: {"kind": kinds[p]}):
            self.assertEqual(ami_way.render_order(["a_crossing", "a_depot", "a_bridge", "b", "c"], {n: n for n in kinds}),
                             ["a_depot", "b", "c", "a_crossing", "a_bridge"])


class ParallelTest(unittest.TestCase):
    """並べて描くときの順（#593）。AMI・Blender は使わない。"""

    def go(self, waits, draw, jobs=3, names=("a", "b", "c"), limit=None):
        with mock.patch.object(ami_way, "waits_for", lambda n, *_: waits.get(n, set())), \
                mock.patch.object(ami_way, "done_state", return_value={}), mock.patch.object(ami_way, "mark_done"), \
                mock.patch.object(ami_way, "is_done", return_value=False):
            ami_way.run("render", list(names), {n: n for n in names}, "1" * 40, lambda n: None, draw, jobs=jobs, limit=limit)

    def test_crossing_and_tunnel_wait_for_what_they_read(self):
        found = ami_way.specs()
        for name, way in (("pak256_rail_tunnel", "pak256_rail"), ("pak256_rail_catenary", "pak256_rail"),
                          ("pak256_tram_catenary", "pak256_tram_track")):
            self.assertEqual(ami_way.waits_for(name, found, list(found)), {way}, name)
        for name in found:
            spec = ami_way.load_spec(found[name])
            if spec.get("kind") in ami_way.CROSSING_KINDS:
                ways = {n for n, _, _ in ami_way.way_files(found[name], spec)}
                self.assertEqual(ami_way.waits_for(name, found, list(found)), ways, name)
        self.assertEqual(ami_way.waits_for("pak256_rail_tunnel", found, ["pak256_rail_tunnel"]), set())  # 今回描かない物は待たない

    def test_runs_side_by_side_after_the_things_it_reads(self):
        together = threading.Barrier(2, timeout=10)  # a と b が同時に走らなければ失敗
        order = []

        def draw(name):
            if name != "c":
                together.wait()
                if name == "a":
                    time.sleep(0.2)
            order.append(name)

        self.go({"c": {"a", "b"}}, draw)
        self.assertEqual(order[-1], "c")

    def test_failure_while_others_run_starts_nothing_new(self):
        """b を流している間に a が失敗しても、a を待つ c は始めない。2 件の失敗はどちらも出る。"""
        together = threading.Barrier(2, timeout=10)
        order = []

        def draw(name):
            order.append(name)
            together.wait()
            if name == "b":
                time.sleep(0.3)
            ami_way.die(f"NG {name}")

        with mock.patch("sys.stdout", new_callable=io.StringIO) as out, self.assertRaises(SystemExit):
            self.go({"c": {"a"}}, draw, jobs=2)
        self.assertEqual(sorted(order), ["a", "b"])
        self.assertIn("NG a", out.getvalue())
        self.assertIn("NG b", out.getvalue())

    def test_limit_counts_in_parallel_too(self):
        order = []
        with mock.patch("sys.stdout", new_callable=io.StringIO):
            self.go({}, order.append, limit=2)
        self.assertEqual(sorted(order), ["a", "b"])

    def test_failure_stops_new_things_and_is_raised(self):
        order = []

        def draw(name):
            order.append(name)
            if name == "a":
                ami_way.die("NG")

        with self.assertRaises(SystemExit):
            self.go({"b": {"a"}, "c": {"b"}}, draw)
        self.assertEqual(order, ["a"])


class ResumeTest(unittest.TestCase):
    """分けて流す・続きから流す（#398）。AMI・Blender は使わない。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.found = {}
        for name, kind, extra in (("pak256_a", "canal", {"base": "ami_canal"}), ("pak256_b", "road", {"profile": {}}),
                                  ("pak256_d", "depot", {"base": "ami_rail_depot"})):
            folder = os.path.join(self.root, name)
            os.mkdir(folder)
            spec = dict({"kind": kind, "base": "ami_road_local", "dat": VALUES}, **extra)
            self.found[name] = os.path.join(folder, "way.json")
            self.write(self.found[name], json.dumps(spec))
        patch = mock.patch.object(ami_way, "WORK", os.path.join(self.root, "work"))
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, path, text):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def sheet(self, name):
        return os.path.join(self.root, name, name + ".png")

    def go(self, names=("pak256_a", "pak256_b", "pak256_d"), commit="1" * 40, stop_at=None, **kwargs):
        drawn = []

        def draw(name):
            if name == stop_at:
                raise KeyboardInterrupt
            drawn.append(name)
            self.write(self.sheet(name), name)

        with mock.patch("sys.stdout", new_callable=io.StringIO):
            ami_way.run("render", list(names), self.found, commit, lambda n: None, draw, **kwargs)
        return drawn

    def test_limit_continues_with_the_rest(self):
        self.assertEqual(self.go(limit=2), ["pak256_a", "pak256_b"])
        self.assertEqual(self.go(limit=2), ["pak256_d"])
        self.assertEqual(self.go(limit=2), [])
        self.assertEqual(self.go(force=True), ["pak256_a", "pak256_b", "pak256_d"])

    def test_stopped_run_continues(self):
        with self.assertRaises(KeyboardInterrupt):
            self.go(stop_at="pak256_b")
        self.assertEqual(self.go(), ["pak256_b", "pak256_d"])

    def test_changed_source_is_drawn_again(self):
        self.go()
        self.assertEqual(self.go(commit="2" * 40), ["pak256_a", "pak256_b", "pak256_d"])
        self.go()
        self.write(self.sheet("pak256_a"), "手で変えた")
        self.assertEqual(self.go(), ["pak256_a"])
        os.remove(self.sheet("pak256_a"))
        self.assertEqual(self.go(), ["pak256_a"])
        with open(self.found["pak256_a"], encoding="utf-8") as f:
            spec = json.load(f)
        self.write(self.found["pak256_a"], json.dumps(dict(spec, dims={"road.half": 1})))
        self.assertEqual(self.go(["pak256_a"]), ["pak256_a"])
        # dims が別のファイルでも、中身の変化で描き直す
        dims = os.path.join(self.root, "dims.json")
        self.write(dims, '{"road.half": 1}')
        self.write(self.found["pak256_a"], json.dumps(dict(spec, dims="../dims.json")))
        self.go(["pak256_a"])
        self.assertEqual(self.go(["pak256_a"]), [])
        self.write(dims, '{"road.half": 2}')
        self.assertEqual(self.go(["pak256_a"]), ["pak256_a"])

    def test_tool_change_and_change_while_drawing(self):
        self.go(["pak256_a"])
        tool = os.path.join(self.root, "tool.py")
        self.write(tool, "1")
        with mock.patch.object(ami_way, "TOOL_FILES", (tool,)):
            self.assertEqual(self.go(["pak256_a"]), ["pak256_a"])
            self.write(tool, "2")
            self.assertEqual(self.go(["pak256_a"]), ["pak256_a"])

            def draw(name):
                self.write(tool, "3")  # 描いている間に道具を直した
                self.write(self.sheet(name), name)

            ami_way.run("render", ["pak256_a"], self.found, "1" * 40, lambda n: None, draw, force=True)
            self.assertEqual(self.go(["pak256_a"]), ["pak256_a"])

    def test_child_env_change_draws_again(self):
        """描画の環境を決める ami_env.child_env と SCRUB が変われば、描き直す（#469）。"""
        self.go(["pak256_a"])
        self.assertEqual(self.go(["pak256_a"]), [])
        scrub = ami_way.ami_env.SCRUB + ("SHEET_X",)
        with mock.patch.object(ami_way.ami_env, "SCRUB", scrub):
            self.assertEqual(self.go(["pak256_a"]), ["pak256_a"])
        self.go(["pak256_a"])

        def other_env(blender):
            return {"SHEET_PAK_SIZE": "128"}

        with mock.patch.object(ami_way.ami_env, "child_env", other_env):
            self.assertEqual(self.go(["pak256_a"]), ["pak256_a"])

    def test_stopped_force_continues_without_force(self):
        self.go()
        with self.assertRaises(KeyboardInterrupt):
            self.go(force=True, stop_at="pak256_b")
        self.assertEqual(self.go(), ["pak256_b", "pak256_d"])

    def test_skipped_things_still_get_their_dat(self):
        self.go(["pak256_a"])
        written = []
        with mock.patch("sys.stdout", new_callable=io.StringIO):
            ami_way.run("render", ["pak256_a"], self.found, "1" * 40, written.append, self.fail)
        self.assertEqual(written, ["pak256_a"])

    def test_stopped_dat_leaves_the_old_one(self):
        dat = os.path.join(self.root, "pak256_b", "pak256_b.dat")
        self.write(dat, "前の dat")
        with mock.patch.object(ami_way, "ami_dat_text", return_value=""), mock.patch.object(ami_way, "convert_dat", return_value="x"), \
                mock.patch.object(ami_way.os, "replace", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            ami_way.write_dat("ami", {}, "pak256_b", self.found["pak256_b"])
        with open(dat, encoding="utf-8") as f:
            self.assertEqual(f.read(), "前の dat")

    def test_write_dat_adds_bridge_max_length(self):
        """橋の max_length は AMI の dat に無いので、write_dat が行を足す（#1364）。"""
        folder = os.path.join(self.root, "pak256_bridge")
        os.mkdir(folder)
        spec = {"kind": "bridge", "base": "ami_x", "drop": 4, "pier_box": [1, 1],
                "dat": {"intro_year": 1900, "topspeed": 1, "cost": 1, "maintenance": 1, "max_length": 64}}
        path = os.path.join(folder, "way.json")
        self.write(path, json.dumps(spec))
        text = "obj=bridge\nintro_year=1\ntopspeed=1\ncost=1\nmaintenance=1\npillar_distance=2\n"
        with mock.patch.object(ami_way, "ami_dat_text", return_value=text), mock.patch("sys.stdout", new_callable=io.StringIO), mock.patch.object(ami_way, "ROOT", self.root), \
                mock.patch.object(ami_way.ami_way_hooks, "bridge_front", side_effect=lambda t: t), \
                mock.patch.object(ami_way.ami_way_hooks, "canal_deck_dat", side_effect=lambda t, kind: t):
            ami_way.write_dat("ami", {}, "pak256_bridge", path)
        with open(os.path.join(folder, "pak256_bridge.dat"), encoding="utf-8") as f:
            self.assertIn("\nmax_length=64\n", f.read())

    def test_write_dat_adds_catenary_close_diagonals(self):
        """架線の dat は、write_dat が近い斜めの行を足す（#1417）。"""
        folder = os.path.join(self.root, "pak256_cat")
        os.mkdir(folder)
        spec = {"kind": "tram_catenary", "base": "ami_tram_catenary", "pole_shift": 1, "dat": {"intro_year": 1900, "topspeed": 1, "cost": 1, "maintenance": 1}}
        path = os.path.join(folder, "way.json")
        self.write(path, json.dumps(spec))
        text = "obj=way-object\nintro_year=1\ntopspeed=1\ncost=1\nmaintenance=1\nbackdiagonal[sw]=x.2.0,-128,-64\n"
        with mock.patch.object(ami_way, "ami_dat_text", return_value=text), mock.patch("sys.stdout", new_callable=io.StringIO), \
                mock.patch.object(ami_way, "ROOT", self.root):
            ami_way.write_dat("ami", {}, "pak256_cat", path)
        with open(os.path.join(folder, "pak256_cat.dat"), encoding="utf-8") as f:
            self.assertIn("\nfrontdiagonal[close2]=pak256_cat.8.3,-128,-64\n", f.read())
        # 描き直しの仕上げにも、コマを重ねる段がある（Blender 無しでは render を流せないので、呼んでいることだけ見る）
        self.assertIn("compose_close_diagonals(stage", inspect.getsource(ami_way.render))

    def test_select_by_kind(self):
        self.assertEqual(ami_way.select([], self.found, "road,depot"), ["pak256_b", "pak256_d"])
        self.assertEqual(ami_way.select(["pak256_b"], self.found, "canal"), [])
        for bad in ("raod", ""):
            with self.assertRaises(SystemExit):
                ami_way.select([], self.found, bad)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_depot_is_finished_before_it_replaces_the_sheet(self):
        out = os.path.join(self.root, "out")
        os.mkdir(out)
        sheet, dst = os.path.join(out, "s.png"), self.sheet("pak256_d")
        Image.new("RGB", (8, 8)).save(sheet)
        self.write(dst, "前のシート")
        with self.assertRaises(KeyboardInterrupt):
            ami_way.place_sheet(sheet, dst, mock.Mock(side_effect=KeyboardInterrupt))
        with open(dst, encoding="utf-8") as f:
            self.assertEqual(f.read(), "前のシート")


class RedrawSourcesTest(unittest.TestCase):
    """描き終えた物を描き直すかの判定のうち、ほかの物から読む分（done_state の icons_from と ways。#459）。
    印の書き込みと読み比べ（JSON の往復）も通す。AMI・Blender は使わない。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.found = {}
        self.draws = 0
        self.thing("pak256_road", {"kind": "road", "profile": {}, "dims": "road_dims.json"})
        self.write(self.file("pak256_road", "road_dims.json"), '{"road.half": 1}')
        self.thing("pak256_rail", {"kind": "track", "drop": 4})
        self.thing("pak256_cross", {"kind": "crossing", "ways": ["../pak256_road", "../pak256_rail"], "dat": {"intro_year": 1900}})
        self.thing("pak256_lift", {"kind": "canal_crossing", "ways": ["../pak256_road", "../pak256_rail"], "dat": {"intro_year": 1900}})
        self.thing("pak256_rail_tunnel",{"kind": "tunnel", "drop": 4, "dat": dict(VALUES, way="pak256_rail")})
        self.thing("pak256_rail_elev", {"kind": "elevated", "drop": 4, "pier": {"base": "ami_x", "offset": 0}, "pier_box": [1, 1]})
        self.thing("pak256_wire", {"kind": "catenary", "drop": 4, "pole_shift": 1, "base": "ami_wall_rail_center_catenary"})
        self.thing("pak256_depot", {"kind": "depot", "base": "ami_rail_depot"})
        config = os.path.join(self.root, "icons_config.json")
        self.write(config, json.dumps({"corners": [{"match": "pak256_wire", "under": "pak256_road"}]}))
        for patch in (mock.patch.object(ami_way, "WORK", os.path.join(self.root, "work")),
                      mock.patch.object(ami_way, "ICONS_CONFIG", config)):
            patch.start()
            self.addCleanup(patch.stop)

    def thing(self, name, spec):
        os.mkdir(os.path.join(self.root, name))
        self.found[name] = self.file(name, "way.json")
        self.write(self.found[name], json.dumps(dict({"base": "ami_x", "dat": VALUES}, **spec)))
        self.write(self.file(name, name + ".dat"), "dat")

    def file(self, name, file):
        return os.path.join(self.root, name, file)

    def write(self, path, text):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def edit_spec(self, name, **values):
        with open(self.found[name], encoding="utf-8") as f:
            spec = json.load(f)
        self.write(self.found[name], json.dumps(dict(spec, **values)))

    def go(self):
        """全部を描く順で流して、描いた物を返す。偽の draw は、呼ぶたびに中身の違うシートを書く。"""
        drawn = []

        def draw(name):
            self.draws += 1
            drawn.append(name)
            self.write(self.file(name, name + ".png"), f"{name} {self.draws}")

        with mock.patch("sys.stdout", new_callable=io.StringIO):
            ami_way.run("render", ami_way.select([], self.found, None), self.found, "1" * 40, lambda n: None, draw)
        return sorted(drawn)

    def stale(self):
        """流す前の判定で、描き終えていない物。"""
        return sorted(n for n in self.found if not ami_way.is_done(n, self.found, "1" * 40))

    def assert_redrawn_by(self, path, text, stale, then=()):
        """path を書き換えると、流す前の判定で stale が描き直しになり、流すと続けて then も描き直る。次は何も描かない。"""
        self.write(path, text)
        self.assertEqual(self.stale(), sorted(stale), path)
        self.assertEqual(self.go(), sorted([*stale, *then]), path)
        self.assertEqual(self.go(), [], path)

    def test_unchanged_things_are_skipped(self):
        self.assertEqual(self.go(), sorted(self.found))
        self.assertEqual(self.go(), [])

    def test_crossing_follows_its_ways(self):
        """踏切は、交わる 2 つの道のシート・way.json・dims のファイルが変われば描き直す。"""
        self.go()
        self.assert_redrawn_by(self.file("pak256_road", "pak256_road.png"), "手で変えた",
                               ["pak256_road", "pak256_cross", "pak256_lift", "pak256_wire"])
        self.assert_redrawn_by(self.file("pak256_rail", "pak256_rail.png"), "手で変えた",
                               ["pak256_rail", "pak256_cross", "pak256_lift", "pak256_rail_tunnel", "pak256_rail_elev"])
        # 道を描き直す前から、踏切は描き直しになる（描き直した道のシートが同じでも描き直す）。2 本の道のどちらでも
        for name, values in (("pak256_road", {"dat": dict(VALUES, topspeed=90)}), ("pak256_rail", {"dims": {"rail.in": 0.7}})):
            self.edit_spec(name, **values)
            self.assertEqual(self.stale(), sorted([name, "pak256_cross", "pak256_lift"]))
            self.go()
        self.assert_redrawn_by(self.file("pak256_road", "road_dims.json"), '{"road.half": 2}',
                               ["pak256_road", "pak256_cross", "pak256_lift"], then=["pak256_wire"])

    def test_icons_follow_what_they_read(self):
        """アイコンが読む物（トンネルは中の way、架線は下に敷く道）のシートか dat が変われば描き直す。"""
        self.go()
        # dat は way.json から作るシートの元ではないので、読んでいる物だけが描き直る
        self.assert_redrawn_by(self.file("pak256_rail", "pak256_rail.dat"), "new", ["pak256_rail_tunnel"])
        self.assert_redrawn_by(self.file("pak256_road", "pak256_road.dat"), "new", ["pak256_wire"])

    def test_unread_things_are_not_redrawn(self):
        """車庫はほかの物の絵を読まない（#446 の後）。踏切とトンネルのシートが変わっても、ほかは描き直さない。"""
        self.go()
        for name in ("pak256_depot", "pak256_cross", "pak256_lift", "pak256_rail_tunnel", "pak256_rail_elev"):
            self.assert_redrawn_by(self.file(name, name + ".png"), "手で変えた", [name])


class HooksTest(unittest.TestCase):
    def test_pass_dims(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "d.json"), "w", encoding="utf-8") as f:
                json.dump({"rail.in": 0.7}, f)
            out = os.path.join(folder, "out")
            os.mkdir(out)
            spec_path = os.path.join(folder, "way.json")
            for dims in ({"rail.in": 0.7}, "d.json"):
                env = {"SHEET_DIMS": "old"}
                ami_way_hooks.pass_dims({"dims": dims}, spec_path, out, env)
                self.assertEqual(os.path.dirname(env["SHEET_DIMS"]), os.path.abspath(out))
                with open(env["SHEET_DIMS"], encoding="utf-8") as f:
                    self.assertEqual(json.load(f), {"rail.in": 0.7})
            env = {"SHEET_DIMS": "old"}
            ami_way_hooks.pass_dims({}, spec_path, out, env)
            self.assertNotIn("SHEET_DIMS", env)
            for kind, keys in (("bridge", ("bridge.box_across", "bridge.box_along")),
                               ("road_bridge", ("pier.road_across", "bridge.road_box_along"))):
                for dims, extra in (({}, {}), ({"dims": "d.json"}, {"rail.in": 0.7})):
                    ami_way_hooks.pass_dims(dict(dims, kind=kind, pier_box=[3.2, 1.6]), spec_path, out, env)
                    with open(env["SHEET_DIMS"], encoding="utf-8") as f:
                        self.assertEqual(json.load(f), dict(extra, **{keys[0]: 3.2, keys[1]: 1.6}))

    def test_dims_are_passed_before_ami_is_imported(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertLess(text.index("\nami_way_hooks.pass_dims("), text.index("\nimport render"))

    def test_tunnel_snow_is_only_on_the_roof(self):
        """コミットした坑口のシート（pak256 #445、判断 215）: 雪の行（2・3）が夏の行（0・1）と違うのは屋根だけで、
        口の中の道は夏のまま。屋根はセルの上半分（y 258 まで）にあり、道の雪は y 297〜320 まで出ていた。
        手前を向く口の奥の絵（0 行の 2・5 列）の境の帯だけは、隣の道の季節の絵（#431）なので比べない。
        土の盛り上がる坑口（way.json の mound。#1353）は、口の横の土と雪が y 258 より下まで続くので、手前を向く口は、口の面の穴（半幅は dims、
        高さ 3.03）を通して見える所と、その手前の道だけを比べる。"""
        import numpy as np
        from PIL import Image, ImageChops
        across, down = np.meshgrid(np.arange(512) + 0.5, np.arange(512) + 0.5)

        def mouth(face, half):
            """口の面の穴を通して見える画素と、穴の幅の、口の下の端より下の画素"""
            t = (across - 256) / 12.8 + 5 if face == "n" else (across - 256) / 12.8 - 5  # 口の面の上の、横の位置
            foot = 256 + 6.4 * (5 - abs(across - 256) / 12.8 + 5)
            z = (foot - down) / (64 / ami_way.ami_way_mound.TOP)
            return (abs(t) < half) & (z < 3.03)

        found = ami_way.specs()
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for name in ("rail/pak256_rail_tunnel", "rail/pak256_rail_fast_tunnel", "road/pak256_road_tunnel", "monorail/pak256_monorail_track_tunnel", "narrow/pak256_narrow_rail_tunnel", "wide/pak256_wide_rail_tunnel"):
            with open(os.path.join(root, "infra", name.split("/")[0], "dims.json"), encoding="utf-8") as f:
                dims = json.load(f)
            half = dims.get("tunnel.expressway_bore_half", dims.get("tunnel.bore_half")) / 2.64 - 0.005
            with Image.open(os.path.join(root, "infra", *name.split("/"), name.split("/")[1] + ".png")) as im:
                im = im.convert("RGB")
                for row in (0, 1):
                    for col in (2, 3, 4, 5):
                        summer, snow = (im.crop((col * 512, r * 512, (col + 1) * 512, (r + 1) * 512)) for r in (row, row + 2))
                        diff = ImageChops.difference(summer, snow)
                        face = {2: "n", 5: "w"}.get(col) if row == 0 else None
                        for x, y, _, _ in ami_way_hooks.mouth_seam(face) if face else ():
                            diff.putpixel((x, y), (0, 0, 0))
                        box = diff.getbbox()
                        self.assertIsNotNone(box, f"{name} {row} 行 {col} 列に屋根の雪が無い")
                        if ami_way.load_spec(found[name.split("/")[1]]).get("mound"):
                            changed = (np.asarray(diff) > 0).any(-1)
                            if col in (2, 5):
                                self.assertEqual(int((changed & mouth("n" if col == 2 else "w", half)).sum()), 0, f"{name} {row} 行 {col} 列の口の中が雪の絵で違う")
                            else:
                                self.assertLessEqual(box[3], 258, f"{name} {row} 行 {col} 列の屋根より下が雪の絵で違う")
                        else:
                            self.assertLessEqual(box[3], 258, f"{name} {row} 行 {col} 列の屋根より下が雪の絵で違う")
                        # 坂の上の端まで続く斜面の口は、日陰の向き（w）の雪は周りの日陰の坂の雪の色になる（#1420）。
                        # 草の盛りは、もう 1 つの日陰の向き（s）も日陰の坂の段で塗る（#1723）
                        mound = ami_way.load_spec(found[name.split("/")[1]]).get("mound")
                        shaded = col == 5 and mound or col == 3 and mound == "grass"
                        self.assertGreater(sum(snow.getpixel((256, 192))), 400 if shaded else 580, f"{name} {row} 行 {col} 列の屋根が白くない")

    def test_tunnel_mouth_has_no_dotted_line(self):
        """コミットした線路・モノレールの坑口の奥の絵（北向き。0・2 行の 2 列）で、穴の中の壁の下の辺に点の線が無い（pak256 #457）。
        辺の画素が上下の面より暗い所を数える。直す前は 19、直した後は角の 1 つだけ。"""
        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for name in ("rail/pak256_rail_tunnel", "rail/pak256_rail_fast_tunnel", "monorail/pak256_monorail_track_tunnel", "narrow/pak256_narrow_rail_tunnel", "wide/pak256_wide_rail_tunnel"):
            with Image.open(os.path.join(root, "infra", *name.split("/"), name.split("/")[1] + ".png")) as im:
                gray = im.convert("L")
            for row in (0, 2):
                dots = []
                for x in range(173, 210, 2):
                    y = 273 - (x - 173) // 2
                    around = [gray.getpixel((2 * 512 + x, row * 512 + y + d)) for d in range(-3, 4)]
                    if min(around[0], around[-1]) - min(around[1:-1]) > 8:
                        dots.append((x, y))
                self.assertLessEqual(len(dots), 1, f"{name} {row} 行の穴の中に点の線がある: {dots}")

    def test_tunnel_inside_is_darker_than_face(self):
        """コミットした線路・モノレールの口 x（5 列。夏の 0・1 行と雪の 2・3 行）で、穴の中の壁が口の面の約 0.6 倍で、床も
        暗くしてある（pak256 #465、判断 230）。直す前は壁 ÷ 面が 1.00、床は 161。直した後は 0.61 と 100。"""
        import statistics

        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        def median(im, row, xs, ys):
            return statistics.median(sum(im.getpixel((5 * 512 + x, row * 512 + y))) / 3 for x in xs for y in ys)

        for name in ("rail/pak256_rail_tunnel", "rail/pak256_rail_fast_tunnel", "monorail/pak256_monorail_track_tunnel", "narrow/pak256_narrow_rail_tunnel", "wide/pak256_wide_rail_tunnel"):
            with Image.open(os.path.join(root, "infra", *name.split("/"), name.split("/")[1] + ".png")) as im:
                sheet = im.convert("RGB")
            for row in (0, 2):
                face = median(sheet, row + 1, range(284, 296), range(250, 280))  # 手前の絵の、左の柱の外の面
                wall = median(sheet, row, range(304, 336), range(244, 252))
                floor = median(sheet, row, range(306, 316), range(262, 266))
                self.assertAlmostEqual(wall / face, 0.61, delta=0.05, msg=f"{name} {row} 行の穴の中の壁")
                self.assertLess(floor, 120, f"{name} {row} 行の穴の中の床")

    def test_road_tunnel_inside_is_darker_than_face(self):
        """コミットした道路の口 x でも、穴の中の壁が口の面の約 0.6 倍（pak256 #465、判断 235）。直す前は 1.00。"""
        import statistics

        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        def median(im, row, xs, ys):
            return statistics.median(sum(im.getpixel((5 * 512 + x, row * 512 + y))) / 3 for x in xs for y in ys)

        with Image.open(os.path.join(root, "infra", "road", "pak256_road_tunnel", "pak256_road_tunnel.png")) as im:
            sheet = im.convert("RGB")
        for row in (0, 2):
            face = median(sheet, row + 1, range(336, 345), range(222, 229))  # 手前の絵の、口の面
            wall = median(sheet, row, range(356, 368), range(236, 250))
            self.assertAlmostEqual(wall / face, 0.61, delta=0.05, msg=f"道路の口 {row} 行の穴の中の壁")

    def test_tunnel_mouth_walls_hook_is_wired(self):
        """坑口の暗い壁を外す差し替えが、道路と線路・モノレールの両方の口の描画に当たる（pak256 #457）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("walls = tunnel_mouth_walls()\n"), 2)
        for line in ('**tunnel_split(SPEC["kind"]))), check(), walls(), inside(), lower(), slivers())',
                     'road_profile=profile, **tunnel_split(kind))), check(), walls(),',
                     'dark.visible_camera = False', 'if len(hits) != 4 * len(set(broad_ends()) - {"m"}):'):
            self.assertIn(line, text)

    def test_tunnel_is_lowered_for_rail_and_monorail_only(self):
        """線路・モノレールの坑口の躯体を下げる差し替え（#1210）が、線路の口の描画に当たり、道路の口には当たらない。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("lower = lower_mouth()\n"), 1)
        for line in ("set_anchor(ground)", "camera.data.shift_y - (ground - px - cell_px / 2) / cell_px", "np.roll(own, px, axis=0)", "set_anchor(ground - px)", "if len(hits) != 8 * len(broad_ends()) or len(walls) != 8 * len(set(broad_ends()) - {\"m\"}):"):
            self.assertIn(line, text)

    def test_drop_slivers_removes_only_thin_dark_pixels(self):
        """広い坑口の奥の口から、被りが薄くて暗い画素だけを外す（pak256 #1218）。境目: 被り 31 は外して 32 は残し、明るさ 149 は外して 150 は残す。"""
        import numpy as np
        cases = [  # (絵の灰色, 絵の透明度, 持ち分の被り, 外すか)
            (94, 255, 28, True), (94, 255, 248, False), (176, 255, 28, False), (94, 255, 0, False), (94, 0, 28, False),
            (94, 255, 31, True), (94, 255, 32, False), (149, 255, 28, True), (150, 255, 28, False)]
        rgba = np.array([[(v, v, v, a) for v, a, _, _ in cases]], np.uint8)
        mine = np.array([[(0, 0, 0, m) for _, _, m, _ in cases]], np.uint8)
        out, count = ami_way_hooks.drop_slivers(rgba, mine, 32, 150)
        self.assertEqual(count, sum(hit for *_, hit in cases))
        self.assertEqual(out[0, :, 3].tolist(), [0 if hit else a for _, a, _, hit in cases])
        self.assertEqual(rgba[0, 0, 3], 255)  # 元の配列は書き換えない

    def test_tunnel_mouth_slivers_are_dropped_only_on_far_snow_mouths(self):
        """差し替えが線路の口の描画に当たり、雪の奥の口（手前を向かない向き）だけを扱う（pak256 #1218）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("slivers = drop_mouth_slivers()\n"), 1)
        self.assertIn('if not sides or "_snow_" not in cell or face in scope["_TUNNEL_MOUTH_SEEN"]:', text)

    def test_tunnel_inside_hook_is_wired(self):
        """口 x の穴の中を暗くする差し替えが、線路・モノレールと道路の口の描画に当たる（pak256 #465）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("inside = tunnel_inside()\n"), 1)
        self.assertEqual(text.count("inside = tunnel_inside(road=True)\n"), 1)
        for line in ('**tunnel_split(SPEC["kind"]))), check(), walls(), inside(), lower(), slivers())', 'if face == "w":',
                     'if not (len(walls) == 2 * len(set(broad_ends()) - {"m"}) and len(floors) == (0 if road else 2)):',
                     'road_profile=profile, **tunnel_split(kind))), check(), walls(),\n                        inside(), portal(), surface(), mound_parts(name))'):
            self.assertIn(line, text)

    def test_broad_portal_is_one_mouth(self):
        """隣どうしに並べた坑口（dat の l・r・m。#1007）をゲームの順に重ねると、手前を向く 2 つの向き × 夏・雪で、升の境に柱が無く
        （境の手前の口の中が、躯体の手前の絵に隠れない）、口の奥に地面が見える穴が無い。1 マスの坑口（端の絵）では境に柱が立つ。"""
        import numpy as np
        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        rows = {"": 0, "l": 4, "r": 8, "m": 12}
        clear = np.array((231, 255, 255))
        for name in ("rail/pak256_rail_tunnel", "rail/pak256_rail_fast_tunnel", "road/pak256_road_tunnel", "narrow/pak256_narrow_rail_tunnel", "wide/pak256_wide_rail_tunnel"):
            folder = os.path.join(root, "infra", *name.split("/"))
            self.assertEqual(ami_way.mouth_ends(os.path.join(folder, name.split("/")[1] + ".dat")), ("", "l", "r", "m"), name)
            with Image.open(os.path.join(folder, name.split("/")[1] + ".png")) as im:
                sheet = np.asarray(im.convert("RGB"))
            self.assertEqual(sheet.shape[0], 16 * 512, name)
            for face, col, order, step in (("n", 2, "lmr", (128, 64)), ("w", 5, "rml", (-128, 64))):
                for season in (0, 2):
                    def pillars(ends):
                        """重ねた手前の絵で、升の境（口の辺の真ん中の高さ）に描かれた画素の数"""
                        found = 0
                        for i, end in enumerate(ends):
                            top, left = (rows[end] + season + 1) * 512, col * 512
                            front = (sheet[top:top + 512, left:left + 512] != clear).any(-1)
                            for side in ((i > 0) * -1, (i < len(ends) - 1) * 1):
                                # 口の辺の端（セルの菱形の角）の 24 画素上。手前の側の端は (256, 320)、奥の側の端は左右の角 (128 か 384, 256)
                                if side:
                                    x, y = (256, 320) if side > 0 else (128 if face == "n" else 384, 256)
                                    found += int(front[y - 26:y - 22, x - 3:x + 3].sum())
                        return found

                    self.assertEqual(pillars(order), 0, f"{name} {face} {season} 境に柱がある")
                    self.assertGreater(pillars(("", "", "")), 0, f"{name} {face} {season}")
                    # 3 升を画面のずれ step で重ねた 1 枚にも、隙間が無い
                    joined = np.zeros((512 + 2 * step[1], 512 + 2 * abs(step[0])), dtype=bool)
                    for i, end in enumerate(order):
                        x, y = i * step[0] + (2 * abs(step[0]) if step[0] < 0 else 0), i * step[1]
                        for k in (0, 1):
                            top = (rows[end] + season + k) * 512
                            joined[y:y + 512, x:x + 512] |= (sheet[top:top + 512, col * 512:(col + 1) * 512] != clear).any(-1)
                    self.assertEqual(self.holes(joined), 0, f"{name} {face} {season} 3 升を重ねると隙間がある")
                    first = order[0]
                    cells = [sheet[(rows[first] + season + k) * 512:(rows[first] + season + k + 1) * 512, col * 512:(col + 1) * 512] for k in (0, 1)]
                    drawn = (cells[0] != clear).any(-1) | (cells[1] != clear).any(-1)
                    self.assertEqual(self.holes(drawn), 0, f"{name} {face} {season} の口の奥に穴がある")

    def test_broad_road_portal_has_no_pillar_nor_plate(self):
        """道路の広い坑口（l・r・m）は、中の列にも柱を立てず（口の真ん中が手前の絵に隠れない）、名板（橙色）を付けない。何本並べても
        同じ絵がつながる。1 マスの坑口には名板がある（#1007）"""
        import numpy as np
        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with Image.open(os.path.join(root, "infra", "road", "pak256_road_tunnel", "pak256_road_tunnel.png")) as im:
            sheet = np.asarray(im.convert("RGB")).astype(int)
        for col, x in ((2, 192), (5, 320)):  # 口の辺の真ん中は (192 か 320, 288)
            for row in range(1, 16, 2):
                cell = sheet[row * 512:(row + 1) * 512, col * 512:(col + 1) * 512]
                self.assertTrue((cell[262:266, x - 24:x + 24] == (231, 255, 255)).all(), f"{row} 行 {col} 列の口の真ん中に物がある")
                # 橙は青が赤の半分より小さい（坂の土〔#1353〕の茶色は 6 割ほど）
                orange = int(((cell[..., 0] - cell[..., 2] > 50) & (cell[..., 2] * 2 < cell[..., 0])).sum())
                if row < 4:
                    self.assertGreater(orange, 50, f"{row} 行 {col} 列の名板")
                else:
                    self.assertEqual(orange, 0, f"{row} 行 {col} 列に名板がある")

    def test_level_broad_keeps_the_single_mouth_rows(self):
        """広い口の行だけ端数もそろえる関数が、1 マスの坑口の行（0〜3 行目）は今までと同じ画素を返す（#1007）"""
        import numpy as np
        rgb = np.random.default_rng(1007).integers(60, 70, (5 * ami_way.CELL_SIZE, 8, 3), dtype=np.uint8)
        rgb[..., 2] = rgb[..., 0]
        single = 4 * ami_way.CELL_SIZE
        out = ami_way.level_broad(rgb)
        self.assertEqual(out.shape, rgb.shape)
        np.testing.assert_array_equal(out[:single], ami_way.greys.level_steps(rgb[:single]))
        np.testing.assert_array_equal(out[single:], ami_way.greys.level_steps(rgb[single:], tidy=True))

    @staticmethod
    def holes(drawn):
        """描いた画素（真偽の配列）に囲まれた、描いていない画素の数"""
        import numpy as np
        out = np.zeros_like(drawn)
        out[0] = ~drawn[0]
        while True:
            grown = out.copy()
            grown[1:] |= out[:-1]
            grown[:-1] |= out[1:]
            grown[:, 1:] |= out[:, :-1]
            grown[:, :-1] |= out[:, 1:]
            grown &= ~drawn
            if (grown == out).all():
                return int((~drawn & ~out).sum())
            out = grown

    def test_tunnel_is_split_by_ami(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('**tunnel_split(SPEC["kind"]))',
                     'return {"clearance": tuple(v / UNIT_M for v in TUNNEL_CLEARANCE[kind]), "slope_cut": True}'):
            self.assertIn(line, text)

    def test_crossing_hooks_are_wired(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('"_ASSEMBLIES": lambda v: ami_way_hooks.both_sides(v, ami_way_hooks.POST_NUDGE_M / UNIT_M)}', 'check = trim_deck(',
                     # 白線の無いコンクリートの道には停止線を引かない（#1555）
                     'lined = ami_way_hooks.road_lined(way.get("look"))', 'SPEC["look"], lined, below_half).install()', '        check()\n',
                     # 下の道を見せる踏切は、道床の裾まで踏板を広げる（#1638）
                     '["rail.ballast_bottom_half"] / UNIT_M',
                     'if set(done) != {0, 1}:', 'return crossing(name)', 'return canal_crossing(name)',
                     'v.co.z = max(v.co.z, top - PANEL_SKIN)', 'if len(flat) != len(done):', 'if 0.0 in shifted:', 'PANEL_SKIN = 0.0005 ',
                     'v.co[axis] = max(lo, min(hi, v.co[axis]))',
                     # 手前の端だけを道路の絵の下げ幅の分伸ばす（#467）
                     'R.Datum(scope["ROAD_CY"] - scope["GROUND_CY"], 0)', 'if 0.0 in offsets:',
                     'near = road[axis] if road is not None else 0.0', 'ami_way_hooks.crossing_trim_range(shift, half, near)'):
            self.assertIn(line, text)

    def test_narrow_canal_crossing_puts_water_first(self):
        """狭軌 × 運河の跳ね橋は、番号の小さい水路を waytype[0] にし、向きの絵も入れ替える（さもないと狭軌の線が橋の升で切れる。#636）。"""
        text = "\n".join(["name=x", "waytype[0]=narrowgauge_track", "speed[0]=60", "waytype[1]=water", "speed[1]=45",
                          "openimage[ns][0]=x.0.0,1,2", "front_closedimage[ew][1]=x.3.3,1,2"]) + "\n"
        out = ami_way.ami_way_hooks.water_first(text).splitlines()
        self.assertEqual(out[1:5], ["waytype[0]=water", "speed[0]=45", "waytype[1]=narrowgauge_track", "speed[1]=60"])
        self.assertEqual(out[5:], ["openimage[ew][0]=x.0.0,1,2", "front_closedimage[ns][1]=x.3.3,1,2"])
        with self.assertRaises(ValueError):
            ami_way.ami_way_hooks.water_first("waytype[0]=road\n")

    def test_fixed_drawbridges_point_closed_pictures_at_the_lowered_deck(self):
        """狭軌・広軌 × 運河は床が上がらない（#974）: 閉じた絵の行が、同じ向き・季節の開いた絵のセルを指す。標準軌・道路は別のセル（立った床）のまま。"""
        fixed = []
        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            if spec.get("kind") != "canal_crossing":
                continue
            with open(os.path.join(os.path.dirname(path), name + ".dat"), encoding="utf-8") as f:
                refs = dict(l.split("=", 1) for l in f.read().splitlines() if "image[" in l)
            self.assertEqual(len(refs), 16, name)
            same = {refs[k] == refs[k.replace("closed", "open")] for k in refs if "closed" in k}
            self.assertEqual(same, {ami_way.ami_way_hooks.fixed_drawbridge(spec)}, name)
            if same == {True}:
                fixed.append(name)
        self.assertEqual(sorted(fixed), ["pak256_crossing_narrow_canal", "pak256_crossing_wide_canal"])
        with self.assertRaises(ValueError):
            ami_way.ami_way_hooks.always_down("closedimage[ns][0]=x.0.1,1,2\n")

    def test_wide_crossings_waytypes(self):
        """広軌の踏切の dat: 運河は水路が waytype[0]、道路・標準軌は広軌（maglev_track）が waytype[1]（#657）。"""
        root = os.path.join(ami_way.ROOT, "infra", "crossing")
        def lines(name):
            with open(os.path.join(root, name, name + ".dat"), encoding="utf-8") as f:
                return f.read().splitlines()
        self.assertIn("waytype[0]=water", lines("pak256_crossing_wide_canal"))
        self.assertIn("waytype[1]=maglev_track", lines("pak256_crossing_wide_canal"))
        for name in ("pak256_crossing_wide_road_city", "pak256_crossing_wide_road_inter", "pak256_crossing_wide_road_concrete", "pak256_crossing_wide_rail"):
            self.assertIn("waytype[1]=maglev_track", lines(name))
        # 狭軌 × 広軌は、番号の小さい広軌が下（waytype[0]）（#1639）
        self.assertIn("waytype[0]=maglev_track", lines("pak256_crossing_narrow_wide"))
        self.assertIn("waytype[1]=narrowgauge_track", lines("pak256_crossing_narrow_wide"))

    def test_every_year_has_a_road_rail_crossing(self):
        """道路と線路の組は、両方の道がある年のどれにも踏切がある（無い年に交差させると本体が止まる。#1676）。
        同じ速さの門の踏切と今の踏切は、名前の後の今の踏切が勝つ（本体の compare_crossing は名前の順、後が勝つ）"""
        def dats(kind):
            for path in glob.glob(os.path.join(ami_way.ROOT, "infra", kind, "*", "*.dat")):
                with open(path, encoding="utf-8") as f:
                    yield dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))

        crossings = list(dats("crossing"))
        for folder, waytype in (("rail", "track"), ("narrow", "narrowgauge_track"), ("wide", "maglev_track")):
            start = max(min(int(d["intro_year"]) for d in dats("road") if d.get("waytype") == "road"),
                        min(int(d["intro_year"]) for d in dats(folder) if d.get("waytype") == waytype))
            pair = [d for d in crossings if {d.get("waytype[0]"), d.get("waytype[1]")} == {"road", waytype}]
            self.assertLessEqual(min(int(d["intro_year"]) for d in pair), start, waytype)
            self.assertFalse([d["name"] for d in pair if int(d.get("retire_year", 2999)) < 2999 and "gate" not in d["name"]])
            # 1950 年の境: 門は 1950 年より前、同じ道の今の踏切と土の道の踏切は 1950 年（#1676）
            intro = {d["name"]: int(d["intro_year"]) for d in pair}
            gates = [n for n in intro if "_crossing_gate_" in n]
            self.assertEqual(len(gates), 3, waytype)
            for n in gates:
                self.assertLess(intro[n], 1950, n)
                self.assertEqual(intro[n.replace("_gate_", "_")], 1950, n)
            self.assertEqual([y for n, y in intro.items() if n.endswith("_road_dirt")], [1950], waytype)
            by_speed = {}
            for d in pair:
                by_speed.setdefault((d["speed[0]"], d["speed[1]"]), []).append((d["name"], int(d["intro_year"])))
            for speeds, found in by_speed.items():
                found.sort()
                self.assertEqual([year for _, year in found], sorted(year for _, year in found), (waytype, speeds))

    def test_rail_crossing_takes_the_under_rail_dims(self):
        """線路どうしの交差は、下の道（ways[0]）のレールの寸法で描く。寸法は後の道が勝つので、順を逆にして重ねる。"""
        with tempfile.TemporaryDirectory() as tmp:
            for n, v in (("a", 0.7), ("b", 0.25)):
                os.makedirs(os.path.join(tmp, "x", n))
                with open(os.path.join(tmp, "x", n, "way.json"), "w", encoding="utf-8") as f:
                    json.dump({"dims": {"rail.in": v}}, f)
            ami_way.ami_way_hooks.pass_dims({"kind": "rail_crossing", "ways": ["a", "b"]}, os.path.join(tmp, "x", "way.json"), tmp, {})
            # a が先（下の道）。b を先に重ね、a が勝つ
            with open(os.path.join(tmp, "dims.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"rail.in": 0.7})

    def test_crossing_trim_extends_only_the_near_end(self):
        trim = ami_way.ami_way_hooks.crossing_trim_range
        self.assertEqual(trim(1.0, 7.0, 0.5), (-6.0, 8.5))
        self.assertEqual(trim(-1.0, 7.0, -0.5), (-8.5, 6.0))

    def test_crossing_posts_move_to_the_right_side(self):
        left = {"ns": (("w", "e"), [((-4, -2), (1, 0), (0, -1), True)]), "ew": (("s", "n"), [((-2, 4), (0, -1), (-1, 0), False)])}
        right = ami_way.ami_way_hooks.right_hand(left)
        self.assertEqual(right["ns"], (("w", "e"), [((4, -2), (-1, 0), (0, -1), True)]))
        self.assertEqual(right["ew"], (("s", "n"), [((-2, -4), (0, 1), (-1, 0), False)]))

    def test_crossing_has_gates_on_both_sides(self):
        """遮断機は 1 つの踏切に 4 基（線路の両側 × 道の左右。#1555）。右側通行の並びが先（制御の箱は最初の奥の柱に付く）。
        架線の柱に近い 1 基（南北の道路の北東）だけ、道路の側へ寄せる。"""
        hooks = ami_way.ami_way_hooks
        left = {"ns": (("w", "e"), [((-4, -2), (1, 0), (0, -1), True), ((4, 2), (-1, 0), (0, 1), False)]),
                "ew": (("s", "n"), [((-2, 4), (0, -1), (-1, 0), False), ((2, -4), (0, 1), (1, 0), True)])}
        both = hooks.both_sides(left, 0.5)
        self.assertEqual(both["ns"], (("w", "e"), [((4, -2), (-1, 0), (0, -1), True), ((-4, 2), (1, 0), (0, 1), False),
                                                   ((-4, -2), (1, 0), (0, -1), True), ((3.5, 2), (-1, 0), (0, 1), False)]))
        self.assertEqual(both["ew"], (("s", "n"), hooks.right_hand(left)["ew"][1] + left["ew"][1]))
        for _, posts in both.values():  # 線路の側（奥・手前）ごとに、向かい合う腕が 1 組
            for front in (True, False):
                a, b = [p[1] for p in posts if p[3] is front]
                self.assertEqual((a[0] + b[0], a[1] + b[1]), (0, 0))
        # 寄せる量は画面の横で 1px 以上（タイル 1 辺 26.4m が 128px）。寄せても、柱（太さ 0.42）は舗装の端（9.0）の外
        self.assertGreaterEqual(round(hooks.POST_NUDGE_M * 128 / 26.4, 6), 1.0)
        self.assertGreater(9.6 - hooks.POST_NUDGE_M - 0.42 / 2, 9.0)

    CROSSING_POSTS = {"ns": (("w", "e"), [((-4, -2), (1, 0), (0, -1), True), ((4, 2), (-1, 0), (0, 1), False)]),
                      "ew": (("s", "n"), [((-2, 4), (0, -1), (-1, 0), False), ((2, -4), (0, 1), (1, 0), True)])}  # AMI の並び

    def test_open_crossing_splits_posts_by_the_road(self):
        """開いた絵は、道路の手前の側（南北の道路は東、東西の道路は南）の 2 本が手前の絵。線路の奥・手前とは別の分け方（#1555）"""
        hooks = ami_way.ami_way_hooks
        both = hooks.both_sides(self.CROSSING_POSTS)
        near = {road: sorted(pos for pos, a, _, _ in posts if hooks.open_front(a)) for road, (_, posts) in both.items()}
        self.assertEqual(near, {"ns": [(4, -2), (4, 2)], "ew": [(-2, -4), (2, -4)]})
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_crossing.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('"front" if ami_way_hooks.open_front(a) else "back"', 'cname.endswith(("_open_back", "_open_front"))', "if self.split != 8:",
                     'ami_way_hooks.cabinet_posts(s["_ASSEMBLIES"])', 'if not self.lined or "gate" in self.look:', "ami_way_hooks.stop_line_boxes(assemblies, "):
            self.assertIn(line, text)

    def test_crossing_has_one_cabinet_per_direction(self):
        """制御の箱は道路の向きごとに 1 個で、線路の奥の柱に付く"""
        hooks = ami_way.ami_way_hooks
        both = hooks.both_sides(self.CROSSING_POSTS)
        self.assertEqual(hooks.cabinet_posts(both), [(-4, 2), (-2, -4)])
        for (_, posts), spot in zip(both.values(), hooks.cabinet_posts(both)):
            self.assertEqual([front for pos, _, _, front in posts if pos == spot], [False])

    def test_crossing_stop_lines_span_the_road(self):
        """停止線は線路の両側に、道の幅いっぱい（中心線の両側に long ずつ）、すき間も重なりも無く引く。白線の無いコンクリートの道には引かない"""
        hooks = ami_way.ami_way_hooks
        self.assertFalse(hooks.road_lined("concrete"))
        self.assertFalse(hooks.road_lined("dirt"))
        for look in (None, "smooth", "setts"):
            self.assertTrue(hooks.road_lined(look))
        for road, (_, posts) in hooks.both_sides(self.CROSSING_POSTS).items():
            across, along = (0, 1) if road == "ns" else (1, 0)
            boxes = hooks.stop_line_boxes(posts, 5.0, 0.4, 3.0)
            self.assertEqual({b[along] for b in boxes}, {5.0, -5.0})
            self.assertEqual({b[2 + along] for b in boxes}, {0.4})
            for side in (5.0, -5.0):
                spans = sorted((b[across] - b[2 + across] / 2, b[across] + b[2 + across] / 2) for b in boxes if b[along] == side)
                self.assertAlmostEqual(spans[0][0], -3.0)
                self.assertAlmostEqual(spans[-1][1], 3.0)
                for (_, end), (start, _) in zip(spans, spans[1:]):
                    self.assertAlmostEqual(end, start)

    def test_ballast_width_matches_the_standard(self):
        """道床の半幅（site/spec/rail.md の「断面」。#497、判断 301・302）。踏切の踏板は道床の上面と同じ幅。"""
        def dims(kind):
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "infra", kind, "dims.json"),
                      encoding="utf-8") as f:
                return json.load(f)

        rail = dims("rail")
        self.assertEqual((rail["rail.ballast_top_half"], rail["rail.ballast_bottom_half"]), (2.5, 3.1))
        self.assertEqual(dims("crossing")["crossing.panel_half"], rail["rail.ballast_top_half"])
        # 低速の線路（#1511）は、道床の幅のほかは標準軌と同じ寸法
        light = dims(os.path.join("rail", "pak256_rail_light"))
        width = ("rail.ballast_top_half", "rail.ballast_bottom_half")
        self.assertEqual({k: v for k, v in light.items() if k not in width}, {k: v for k, v in rail.items() if k not in width})
        for key in width:
            self.assertLess(light[key], rail[key], key)

    def test_crossing_values_match_the_standard(self):
        """踏切の寸法（site/spec/rail.md の「踏切」。#436）。変えるときは規格の表も直す。"""
        def read(*parts):
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", *parts), encoding="utf-8") as f:
                return f.read()

        dims = json.loads(read("infra", "crossing", "dims.json"))
        self.assertEqual([dims["crossing." + k] for k in ("post_side", "post_track", "post_h", "panel_half", "flange_w",
                                                          "stop_w", "stop_d", "sign_z", "lamp_z", "gate_in", "arm_len")],
                         [9.6, 3.3, 4.2, 2.5, 0.2, 0.45, 12.975, 3.54, 1.96, 0.92, 7.88])
        hook = read("tools", "ami_way_blender.py")
        for line in ('SIGN_M.update({"POST_W": 0.42, "POST_STRIPE": 0.79, "SIGN_T": 0.10, "ARM_W": 0.36})',
                     "SIGN_ANGLE_DEG = 30  #",
                     'override(R.crossing_sheet, {"SIGN_ANGLE": lambda v: SIGN_ANGLE_DEG})\n'):
            self.assertIn(line, hook)
        for line in ('SIGN_M = {"SIGN_L": 2.06, "SIGN_W": 0.30, "LAMP_GAP": 0.55, "LAMP_SIZE": 0.54}',
                     'SIGN_BOX_M = {"GATE_BOX": (0.48, 0.48, 1.35)}',
                     "override(R.crossing_sheet, {k: (lambda v, m=m: m / UNIT_M) for k, m in SIGN_M.items()})",
                     "override(R.crossing_sheet, {k: (lambda v, m=m: tuple(x / UNIT_M for x in m)) for k, m in SIGN_BOX_M.items()})",
                     'check = trim_deck(way_specs()[0][1]["dims"]["road.paved_half"])\n'):
            self.assertIn(line, hook)

    def test_drawbridge_values_match_the_standard(self):
        """跳ね橋の床・欄干・まくらぎ（site/spec/canal-monorail-depot.md の「踏切」。#438）。変えるときは規格の表も直す。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            hook = f.read()
        for line in ("ROAD_DECK_HALF_M, RAIL_DECK_HALF_M = 9.0, 2.4 ", "FIXED_DECK_HALF_M = 3.8 ",
                     "(FIXED_DECK_HALF_M if fixed else RAIL_DECK_HALF_M) / UNIT_M",
                     "ROAD_RAILING_H_M, RAIL_RAILING_H_M = 1.1, 1.84 ",
                     "railing = RAIL_RAILING_H_M if rail_kind else ROAD_RAILING_H_M",
                     # 線路の岸には線路の way の絵を写し、橋のレールは way の色（判断 217）。当たらなければ止める
                     'check = drawbridge_track(way + ".png", ami_way_rail.rail_colors(spec))', "rail=(render.RAIL_IN, render.RAIL_OUT, render.RAIL_Z1), road_sheet=way + \".png\", **parts)\n            check()",
                     'override(func, {"_bank": no_bank, "_road_cell": banks_only})', '"_M_RAIL": lambda v: colors[0], "_M_RAIL_SIDE": lambda v: (v[0], colors[1], 0.8)',
                     '["rail.sleeper_len"]\n        override(deck, {"SLEEPER": lambda v: (sleeper / UNIT_M,) + tuple(v[1:])})'):
            self.assertIn(line, hook)

    def test_drawbridge_water_hook_is_wired(self):
        """道路と線路の両方の跳ね橋で、運河の下地を抜いて、当たったことを確かめる（#496。描き直すまでシートの検査には出ない）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count('check_water = water_from_way(canal + ".png")'), 2)
        self.assertEqual([line.strip() for line in text.splitlines()].count("check_water()"), 2)
        # 差し替えの本体（当たっても透明にしなければ、描き直すまでシートの検査に出ない）
        for line in ("                pixels[..., 3] = 0\n", '    override(func, {"_road_cell": water_off})\n'):
            self.assertIn(line, text)

    def test_drawbridge_deck_hook_is_wired(self):
        """道路の跳ね橋で、床を専用の物に差し替えて、当たったことを確かめる（#1657。描き直すまでシートの検査には出ない）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            lines = [line.strip() for line in f.read().splitlines()]
        self.assertEqual(sum(line.startswith("check_deck = ami_way_crossing.deck_cells(R.canal_crossing_sheet)") for line in lines), 1)
        self.assertEqual(lines.count("check_deck()"), 1)

    def test_drawbridges_leave_the_water_to_the_way_below(self):
        """コミットした跳ね橋のシート: 踏切は水の way の種類だけで選ばれ川にも出るので、下地に水を持たない（#496）。"""
        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for name in ("pak256_crossing_rail_canal", "pak256_crossing_road_city_canal", "pak256_crossing_road_inter_canal"):
            with Image.open(os.path.join(root, "infra", "crossing", name, name + ".png")) as im:
                sheet = im.convert("RGB")
            # 奥の絵（夏 0 行・雪 2 行、開いた絵の列 0・2 と閉じた絵の列 1・3）で、床の外の水面の位置（床の中ほど、横へ 4.5）。南北は右下、東西は右上
            for row in (0, 2):
                for col, at in ((0, (314, 285)), (1, (314, 285)), (2, (314, 227)), (3, (314, 227))):
                    with self.subTest(name=name, row=row, col=col):
                        self.assertEqual(sheet.getpixel((col * 512 + at[0], row * 512 + at[1])), (231, 255, 255))

    def test_rail_drawbridge_track_has_no_gap_to_the_banks(self):
        """コミットした線路の跳ね橋のシート: 開いた絵の線路の帯は、橋の床から岸まで運河の絵が覗かず、透けもしない（#438・#496）。"""
        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sheets = []
        for parts in (("crossing", "pak256_crossing_rail_canal"), ("canal", "pak256_canal")):
            with Image.open(os.path.join(root, "infra", *parts, parts[1] + ".png")) as im:
                sheets.append(im.convert("RGB"))
        bridge, canal = sheets
        # 夏と雪の (跳ね橋の行, 運河の行)、南北と東西の (跳ね橋の列, 運河の列, 画面の傾き)
        for row, canal_row in ((0, 0), (2, 4)):
            for col, canal_col, slope in ((0, 3, -1), (2, 2, 1)):
                seen = []
                # 画面の画素の中心を、線路に沿う向き along と横切る向き across に直す（式は drawbridge_track と同じ。床は 3px 下）
                for px in range(128, 384):
                    for py in range(180, 340):
                        x, y = (px + 0.5 - 256) / 12.8, (py + 0.5 - 256) / 6.4
                        along, across = (x + slope * y) / 2, (x - slope * y) / 2
                        if abs(across) > 0.5 or not 3.2 <= abs(along) <= 4.4:
                            continue
                        pixel = bridge.getpixel((col * 512 + px, row * 512 + py))
                        # 透ける画素（下地は運河の絵を持たないので、床の切れ目は透過色になる）と、水の画素（青い）を見る。雪の岸は白どうしがたまたま一致する
                        if pixel == (231, 255, 255) or (pixel[2] - pixel[0] > 30 and pixel == canal.getpixel((canal_col * 512 + px, canal_row * 512 + py))):
                            seen.append((px, py))
                self.assertEqual(seen, [], f"{row} 行 {col} 列")

    def test_crossing_takes_the_dims_of_both_ways(self):
        with tempfile.TemporaryDirectory() as root:
            for name, dims in (("a", {"road.edge_line": 8.9}), ("b", {"rail.in": 0.7})):
                os.mkdir(os.path.join(root, name))
                with open(os.path.join(root, name, "way.json"), "w", encoding="utf-8") as f:
                    json.dump({"dims": dims}, f)
            os.mkdir(os.path.join(root, "c"))
            env = {}
            ami_way.ami_way_hooks.pass_dims({"kind": "crossing", "ways": ["../a", "../b"], "dims": {"crossing.post_h": 4.2}},
                                            os.path.join(root, "c", "way.json"), root, env)
            with open(env["SHEET_DIMS"], encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"road.edge_line": 8.9, "rail.in": 0.7, "crossing.post_h": 4.2})

    def test_tram_poles_move_along_straight_only(self):
        class V(tuple):
            x = property(lambda s: s[0])
            y = property(lambda s: s[1])

            def __add__(s, o):
                return V((s[0] + o[0], s[1] + o[1]))

            def __mul__(s, k):
                return V((s[0] * k, s[1] * k))

        spots = [(V((0, 0)), V((1, 0)), "side", None, False),  # 直線（x 軸）
                 (V((0, 0)), V((0, -1)), "side", None, False),  # 直線（y 軸）
                 (V((0, 0)), V((-1, 0)), "side", None, False),  # 経路の向きが逆でも、同じ側へ
                 (V((0, 0)), V((0, 1)), "side", None, False),
                 (V((0, 0)), V((0.6, 0.8)), "side", None, False),  # 斜め
                 (V((1, 1)), V((1, 0)), "side", 3.0, True)]  # 曲がり
        wrapped, hits = ami_way_hooks.shift_tram_poles(lambda paths: spots, 4, V((0.7, -0.7)))
        cross = [[V((-5, 0)), V((5, 0))], [V((0, -5)), V((0, 5))]]
        self.assertEqual([tuple(s[0]) for s in wrapped(cross)], [(-4, 0), (0, 4), (-4, 0), (0, 4), (0, 0), (1, 1)])
        self.assertEqual(hits, {"x", "y"})
        # 行き止まり: ずらした先に線があるときだけ動かす
        dead, _ = ami_way_hooks.shift_tram_poles(lambda paths: spots[:1], 4, V((0.7, -0.7)))
        self.assertEqual(tuple(dead([[V((0, 0)), V((5, 0))]])[0][0]), (0, 0))
        self.assertEqual(tuple(dead([[V((-5, 0)), V((0, 0))]])[0][0]), (-4, 0))

    def test_shift_mast_spots(self):
        """線路の架線の柱（pak256 #405）: 軸に沿う直線だけ、画面の奥の向きへずらす。"""
        class V(tuple):
            x = property(lambda s: s[0])
            y = property(lambda s: s[1])

            def __add__(s, o):
                return V((s[0] + o[0], s[1] + o[1]))

            def __mul__(s, k):
                return V((s[0] * k, s[1] * k))

        spots = [(V((0, 0)), V((1, 0)), "n"), (V((0, 0)), V((0, -1)), "n"), (V((0, 0)), V((-1, 0)), "n"),
                 (V((0, 0)), V((0.6, 0.8)), "n")]  # x 軸・y 軸・逆向き・斜め
        wrapped, hits = ami_way_hooks.shift_mast_spots(lambda paths: spots, 4, V((0.7, -0.7)))
        cross = [[V((-5, 0)), V((5, 0))], [V((0, -5)), V((0, 5))]]
        self.assertEqual([tuple(s[0]) for s in wrapped(cross)], [(-4, 0), (0, 4), (-4, 0), (0, 0)])
        self.assertEqual(hits, {"x", "y"})
        # 軸ごと（x 軸と y 軸で量と向きが違う）
        wrapped, hits = ami_way_hooks.shift_mast_spots(lambda paths: spots, {"x": -3, "y": 4}, V((0.7, -0.7)))
        self.assertEqual([tuple(s[0]) for s in wrapped(cross)], [(3, 0), (0, 4), (3, 0), (0, 0)])
        self.assertEqual(hits, {"x", "y"})
        dead, _ = ami_way_hooks.shift_mast_spots(lambda paths: spots[:1], 4, V((0.7, -0.7)))  # 行き止まり
        self.assertEqual(tuple(dead([[V((0, 0)), V((5, 0))]])[0][0]), (0, 0))
        self.assertEqual(tuple(dead([[V((-5, 0)), V((0, 0))]])[0][0]), (-4, 0))

    def test_road_lines_per_object(self):
        """物ごとの線種と、路側線・角の寸法（#386 の決定）。"""
        found = ami_way.specs()
        for name, center, edge in (("pak256_road_city", "solid", 8.9), ("pak256_road_cobble", None, 8.9), ("pak256_road_inter", "dash", 8.65)):
            spec = ami_way.load_spec(found[name])
            dims = spec["dims"]
            self.assertEqual(spec["profile"]["center"], center, name)
            self.assertEqual(bool(spec["profile"].get("road_curb")), name.endswith(("city", "cobble")), name)
            self.assertEqual((dims["road.edge_line"], dims["road.corner_r"]), (edge, 0), name)
            # 縁石のある街の道路は、AMI の口で路側線を外し、縁石の角を丸める
            curb = name.endswith(("city", "cobble"))
            self.assertEqual(spec["profile"].get("edge_line", True), not curb, name)
            self.assertEqual(dims.get("road.edge_curb_corner_r", 0), 4.2 if curb else 0, name)
            if curb:  # 角の丸めの中心はタイルの半幅（13.2m）。舗装の半幅だけを変えると、角が内へ寄る
                self.assertAlmostEqual(dims["road.paved_half"] + dims["road.edge_curb_corner_r"], 13.2, msg=name)

    def test_canal_is_wired(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('check = canal_bank()', 'R.canal_sheet(name, label=render.CANAL_LABEL)\n            check()\n',
                     'if len(bank.data.polygons):', 'scope["canal_build"] = with_bank',
                     'if kind == "monorail":\n        copy_track_profile(name, SPEC["base"])\n        return lambda: R.track_sheet(name)',
                     'if kind == "monorail_elevated":\n        copy_track_profile(name, SPEC["base"])\n        return monorail_elevated(name)',
                     'sheetlib["monorail_gate_fills"] = fills', 'parts["_gate_frames"]', 'if max(hits, default=0) < 4 or 1 in hits:',
                     'copy_track_profile(name, SPEC["base"])["ex_switches"] = False',
                     'profile = wayobj_profile(name, catalog.profile("ami_tram") + "_catenary")',
                     'install_tram(profile)\n        check = shift_tram_poles()\n        return lambda: (mask(lambda: R.track_sheet(name)), check())',
                     'SPEC["pole_shift"] / UNIT_M', 'if hits != {"x", "y"}:', 'cat_mast=True',
                     'check = shift_rail_poles() if SPEC.get("pole_shift") else None'):
            self.assertIn(line, text)

    def test_tunnel_sheet_has_no_slivers_on_far_snow_mouths(self):
        """コミットした線路のトンネルのシート: 雪の広い坑口の奥の口（3・4 列）の縁に、余分な暗い画素が無い（pak256 #1218）。"""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        clear = (231, 255, 255)
        # (行, 列, 外した画素, その隣の残る画素)。行は l の 6・7、r の 10・11、m の 14・15（奥・手前の順）
        spots = [(row, 3, (129, 193), (130, 193)) for row in (6, 7, 14, 15)]
        spots += [(row, 4, (382, 193), (381, 193)) for row in (10, 11, 14, 15)]
        for folder, name in (("rail", "pak256_rail_tunnel"), ("rail", "pak256_rail_fast_tunnel"), ("narrow", "pak256_narrow_rail_tunnel"), ("wide", "pak256_wide_rail_tunnel")):
            with Image.open(os.path.join(root, "infra", folder, name, name + ".png")) as im:
                im = im.convert("RGB")
                at = lambda row, col, xy: im.getpixel((col * 512 + xy[0], row * 512 + xy[1]))
                for row, col, gone, kept in spots:
                    self.assertEqual(at(row, col, gone), clear, f"{name} {row} 行 {col} 列")
                    self.assertNotEqual(at(row, col, kept), clear, f"{name} {row} 行 {col} 列")

    def test_tunnel_sheet_is_split_around_the_vehicle(self):
        """コミットした線路のトンネルのシート: 口が手前の向き（2・5 列）の口の奥の側の柱は奥の絵だけにあり、
        躯体は坂の面より下にはどちらの絵にも無い（長い箱になって坂から突き出ない）。"""
        from PIL import Image
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "infra", "rail", "pak256_rail_tunnel", "pak256_rail_tunnel.png")
        clear = (231, 255, 255)
        with Image.open(path) as im:
            im = im.convert("RGB")
            at = lambda row, col, xy: im.getpixel((col * 512 + xy[0], row * 512 + xy[1]))
            for row in (1, 3):  # 手前の絵の夏と雪（奥の絵は 1 行上）
                for col, jamb in ((2, (150, 252)), (5, (361, 252))):
                    self.assertEqual(at(row, col, jamb), clear, f"{row} 行 {col} 列")
                    self.assertNotEqual(at(row - 1, col, jamb), clear, f"{row - 1} 行 {col} 列")
                for col in (2, 3, 4, 5):  # 奥の絵は口の全体: 手前の絵にある画素は奥の絵にもある
                    front, back = (im.crop((col * 512, r * 512, (col + 1) * 512, (r + 1) * 512)).tobytes() for r in (row, row - 1))
                    lost = sum(front[i:i + 3] != bytes(clear) and back[i:i + 3] == bytes(clear) for i in range(0, len(front), 3))
                    self.assertEqual(lost, 0, f"{row} 行 {col} 列")
                for col, cut in ((2, (314, 266)), (3, (320, 258)), (4, (192, 258)), (5, (197, 266))):  # 坂より下は切れている
                    self.assertEqual(at(row, col, cut), clear, f"{row} 行 {col} 列")
                for col, hole in ((2, (172, 274)), (5, (339, 274))):  # 口の中に坂の草が見える穴が無い
                    self.assertNotEqual(at(row - 1, col, hole), clear, f"{row - 1} 行 {col} 列")
                for col, below in ((2, (330, 300)), (5, (181, 300))):  # 口の横の壁は坂の線より下に広がらない
                    self.assertEqual(at(row, col, below), clear, f"{row} 行 {col} 列")
                    self.assertEqual(at(row - 1, col, below), clear, f"{row - 1} 行 {col} 列")

    def test_road_tunnel_sheet_is_split_around_the_vehicle(self):
        """道路のトンネル: 道路の寸法で奥と手前を分けて確かめる。コミットしたシートは、口が手前の向き（2・5 列）の
        奥の絵が口の全体で、穴の中の奥の壁が灰色（暗い三角が覗かない）。"""
        from PIL import Image
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "tools", "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('road_profile=profile, **tunnel_split(kind))', '"road_tunnel": (8.8, 5.8), "canal_tunnel": (9.5, 8.0)}'):
            self.assertIn(line, text)
        clear = (231, 255, 255)
        with Image.open(os.path.join(root, "infra", "road", "pak256_road_tunnel", "pak256_road_tunnel.png")) as im:
            im = im.convert("RGB")
            at = lambda row, col, xy: im.getpixel((col * 512 + xy[0], row * 512 + xy[1]))
            for col, jamb, wall in ((2, (139, 243), (150, 245)), (5, (357, 243), (361, 243))):
                self.assertEqual(at(1, col, jamb), clear, col)
                self.assertNotEqual(at(0, col, jamb), clear, col)
                # 暗い三角（明るさ約 27）でないこと。口 x（5 列）の壁は面の約 0.6 倍の約 67 に暗くしてある（#465）
                self.assertGreater(sum(at(0, col, wall)), 150, col)
            # 通る空間の半幅 8.8（#438）で手前の絵から抜ける所。7.5 の絵に戻ると透明でない
            for col, widened in ((2, (149, 237)), (5, (367, 237))):
                for row in (1, 3):
                    self.assertEqual(at(row, col, widened), clear, f"{row} 行 {col} 列")
            for col in (2, 3, 4, 5):
                front, back = (im.crop((col * 512, r * 512, (col + 1) * 512, (r + 1) * 512)).tobytes() for r in (1, 0))
                lost = sum(front[i:i + 3] != bytes(clear) and back[i:i + 3] == bytes(clear) for i in range(0, len(front), 3))
                self.assertEqual(lost, 0, col)


class Vec(tuple):
    """平面の点・向き（Blender の Vector の代わり）。"""
    x = property(lambda s: s[0])
    y = property(lambda s: s[1])

    def __add__(s, o):
        return Vec((s[0] + o[0], s[1] + o[1]))

    def __sub__(s, o):
        return Vec((s[0] - o[0], s[1] - o[1]))

    def __mul__(s, k):
        return Vec((s[0] * k, s[1] * k))


class EdgeGateFramesTest(unittest.TestCase):
    """曲がり・丁字・十字の門は、桁が出入りする辺ごとに、辺から脚の太さの半分だけ内に置く（#424）。"""

    def test_one_gate_per_edge_inset_by_half_the_post(self):
        edges = [(Vec((0, 13.0)), Vec((0, 1))), (Vec((13.0, 0)), Vec((1, 0)))]
        frames = ami_way_hooks.edge_gate_frames(edges, 0.5)
        self.assertEqual([(tuple(c), tuple(o)) for c, o in frames], [((0, 12.75), (0, 1)), ((12.75, 0), (1, 0))])

    def test_corner_images_point_at_their_own_cells(self):
        """曲がりは辺ごとの門、斜めは直交の門なので、曲がりの絵だけを列 5〜8 のコマへ向ける（#333）。"""
        text = "".join(f"{key}[{way}][{season}]=a.{2 + 4 * season}.{col},-128,-64\n" for key in ("diagonal", "image")
                       for season in (0, 1) for col, way in enumerate(("sw", "nw", "ne", "se")))
        lines = ami_way_hooks.corner_cells(text).splitlines()
        self.assertEqual(lines[0], "diagonal[sw][0]=a.2.0,-128,-64")
        self.assertEqual([x for x in lines if x.startswith("image")][::5], ["image[sw][0]=a.2.5,-128,-64",
                                                                           "image[nw][1]=a.6.6,-128,-64"])
        with self.assertRaises(ValueError):
            ami_way_hooks.corner_cells("image[sw][0]=a.2.0\n")

    def test_committed_corner_cells_are_split_from_diagonal_cells(self):
        path = ami_way.specs()["pak256_monorail_track_elev"]
        dat = os.path.join(os.path.dirname(path), "pak256_monorail_track_elev.dat")
        for season, row in ((0, 2), (1, 6)):
            for col, way in enumerate(("sw", "nw", "ne", "se")):
                self.assertEqual(ami_way.dat_cell(dat, f"diagonal[{way}][{season}]"), (row, col))
                self.assertEqual(ami_way.dat_cell(dat, f"image[{way}][{season}]"), (row, col + 5))

    def test_only_a_single_diagonal_line_counts_as_diagonal(self):
        """斜めのタイルは辺ごとに置かず、AMI の中央の直交の門を残す（#333）。曲がりの弧と直線は斜めでない。"""
        def path(*points):
            return [SimpleNamespace(x=x, y=y) for x, y in points]

        self.assertTrue(ami_way_hooks.straight_diagonal([path((0, -13), (-13, 0))]))
        self.assertTrue(ami_way_hooks.straight_diagonal([path((0, 13), (6, 7), (13, 0))]))
        self.assertFalse(ami_way_hooks.straight_diagonal([path((0, -13), (-4, -4), (-13, 0))]))
        self.assertFalse(ami_way_hooks.straight_diagonal([path((0, -13), (0, 13))]))
        self.assertFalse(ami_way_hooks.straight_diagonal([path((0, -13), (-13, 0)), path((0, 13), (13, 0))]))


class MoundTest(unittest.TestCase):
    """坑口の上を草の盛りかコンクリートの覆いにする部品（ami_way_mound.py。#1353）。AMI・Blender は使わない。"""

    def test_wiring(self):
        """道具と地面の絵が変わったら描き直す。塗り替えは灰色をそろえた後、アイコンの前。"""
        self.assertLessEqual({"ami_way_mound.py", "ami_way_mound_parts.py"}, set(ami_way.TOOL_FILES))
        spec = {"kind": "tunnel", "drop": 4, "base": "ami_x", "dat": dict(KindTest.DAT, way="pak256_x")}
        self.assertTrue(KindTest().load(dict(spec, mound="grass"))["mound"])
        bridge = {k: v for k, v in spec.items() if k != "drop"}
        for bad in (dict(spec, mound=True), dict(bridge, kind="road_bridge", mound="grass")):
            with self.assertRaises(SystemExit), mock.patch("sys.stderr", new_callable=io.StringIO):
                KindTest().load(bad)
        found = ami_way.specs()
        tunnels = [n for n, p in found.items() if ami_way.load_spec(p)["kind"] in ami_way.TUNNEL_KINDS]
        self.assertEqual(len(tunnels), 7)
        for name in tunnels:  # 坑口は全部この形
            self.assertTrue(ami_way.load_spec(found[name]).get("mound"), name)
            self.assertIsNotNone(ami_way.done_state(name, found, "1" * 40)["climate"], name)
        self.assertIsNone(ami_way.done_state("pak256_rail_bridge", found, "1" * 40)["climate"])
        text = inspect.getsource(ami_way.render)
        self.assertLess(text.index("level_sheet(stage"), text.index("mound_mouths(stage"))
        self.assertLess(text.index("mound_mouths(stage"), text.index("icons(stage)"))

    CORNERS = {"n": (0, 0, 2, 2), "s": (2, 2, 0, 0), "e": (0, 2, 2, 0), "w": (2, 0, 0, 2)}  # 口の升の角の高さ（sw・se・ne・nw）

    @staticmethod
    def unground(corners, ribi):
        """本体が口の升の地面のうち描かない画素（256 の升）。道が ribi（"n"・"w" の並び）へつながるとき、grund.cc の clip_way_background は
        升の北・西の辺（nw の角の高さだけ上げる）の外を切り抜く。口の線から数えるので、ami_way_mound.unground とは別に書く"""
        import numpy as np
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "objects", "ground", "temperate"))
        try:
            import draw_ground
        finally:
            del sys.path[0]
        ground = np.asarray(draw_ground.lightmap(*corners))[..., 3] > 0
        y, x = np.mgrid[0:256, 0:256]
        top, out = 128 - 32 * corners[3], np.zeros((256, 256), bool)
        if "n" in ribi:
            out |= y < top + (x - 128) / 2
        if "w" in ribi:
            out |= y < top + (127 - x) / 2
        return ground & out

    def test_no_gap_where_the_game_draws_no_ground(self):
        """口の升の地面は、道が横にもつながると（並んだ運河）本体が一部を描かず、前の画面の色が残る。そこは手前の絵を透明にしない
        （奥の絵も同じ線で切り抜かれるので、手前の絵で見る）。6 種 × 4 向き × 端 × 夏・雪のすべてで（#1353）"""
        import numpy as np
        from PIL import Image
        areas = {face: self.unground(c, "nw") for face, c in self.CORNERS.items()}
        self.assertEqual({face: int(a.sum()) > 1500 for face, a in areas.items()}, {"n": False, "s": True, "e": True, "w": False})
        tunnels = [p for p in ami_way.specs().values() if ami_way.load_spec(p)["kind"] in ami_way.TUNNEL_KINDS]
        self.assertEqual(len(tunnels), 7)
        for path in tunnels:
            base = os.path.join(os.path.dirname(path), os.path.basename(os.path.dirname(path)))
            with Image.open(base + ".png") as im:
                solid = (np.asarray(im.convert("RGB")) != (231, 255, 255)).any(-1)
            for face, area in areas.items():
                for end in ami_way.mouth_ends(base + ".dat"):
                    for season in (0, 1):
                        row, col = ami_way.dat_cell(base + ".dat", f"frontimage[{face}{end}][{season}]")
                        cell = solid[row * 512 + 64:row * 512 + 320, col * 512 + 128:col * 512 + 384]
                        self.assertEqual(int((area & ~cell).sum()), 0, f"{base} {face}{end} {season}: 地面の無い所が透明")

    def test_shape_fits_the_bore(self):
        """壁の上の縁は、下がっても穴の角に掛からない。土は正面の壁より高くなく、坂の面より低くない。"""
        import numpy as np
        M = ami_way.ami_way_mound
        s, t = np.meshgrid(np.linspace(M.DEEP, M.TILE, 60), np.linspace(-5, 5, 61), indexing="ij")
        for bore in (1.70, 2.2, 3.60, 4.66):  # 線路・モノレール、間、運河、道路
            shape = M.Shape.around(bore, 1.5, 2.9)
            self.assertGreater(float(shape.wall_top(bore)) - M.COPING, 3.03, bore)  # 笠石の下の端が、穴（高さ 8m）の角より上
            self.assertLess(shape.wing, M.TILE / 2)
            for face in M.DIRS:
                for opened in ((), (1,), (-1,), (1, -1)):
                    z = shape.height(s, t, *M.world(face, s, t), opened)
                    self.assertLessEqual(float(z.max()), M.TOP + 0.02, (bore, face, opened))
                    self.assertGreaterEqual(float((z - M.slope(s)).min()), -0.2, (bore, face, opened))
                    # 真ん中は、手前から奥まで壁の上の高さ（坂の面のままだと、手前で 2 段ほど低い）
                    self.assertGreater(float(z[(abs(t) < 1) & (s < 9)].min()), M.TOP - 0.45, (bore, face, opened))
                    for u in (1, -1):  # 隣に口の無い側の端は、坂の面へ落ちる。口のある側は落ちない
                        rise = (z - M.slope(s))[(t * u > 4.99) & (s > 3.5) & (s < 7)]
                        self.assertTrue(rise.min() > 0.8 if u in opened else rise.max() < 0.8, (bore, face, opened, u))

    def test_neighbours_meet_at_the_border(self):
        """並べた口の土は、升の境で高さがつながり、壁の上の高さのまま（両方とも坂の面まで落ちていても差は 0 なので、高さも見る）。"""
        import numpy as np
        M = ami_way.ami_way_mound
        shape, s = M.Shape.around(1.70, 1.5, 2.9), np.linspace(M.DEEP, M.TILE, 80)
        for face in M.DIRS:
            a, b = (shape.height(s, t, *M.world(face, s, t), (1, -1)) for t in (np.full_like(s, 5.0), np.full_like(s, -5.0)))
            self.assertLess(float(abs(a - b).max()), 1e-6, face)
            self.assertGreater(float(min(a.min(), b.min())), M.TOP - 0.45, face)
        for u in (1, -1):  # 片側だけに隣があるときも、その側の境は同じ高さ。壁の上の縁も下がらない
            z = shape.height(s, np.full_like(s, 5.0 * u), *M.world("n", s, np.full_like(s, 5.0 * u)), (u,))
            self.assertGreater(float(z.min()), M.TOP - 0.45, u)
            self.assertAlmostEqual(float(shape.wall_top(5.0 * u, (u,))), M.TOP)
            self.assertLess(float(shape.wall_top(-5.0 * u, (u,))), M.TOP - 1)

    def test_slab_is_flat_and_as_wide_as_the_road(self):
        """コンクリートの覆いは、上の面が壁の上の縁より下がらず、奥の端で坂の上の端の高さに届き、穴の狭い口も道路の幅（#1615）。"""
        import numpy as np
        M = ami_way.ami_way_mound
        narrow, road = M.Slab.around(1.70, 1.5, 2.9), M.Slab.around(M.ROAD_BORE, 1.5, 2.9)
        self.assertEqual(narrow.wing, road.wing)
        s, t = np.meshgrid(np.linspace(M.DEEP, M.TILE, 60), np.linspace(-5, 5, 61), indexing="ij")
        for opened in ((), (1,), (1, -1)):
            top = narrow.top(s, t, opened)
            self.assertGreaterEqual(float((top - narrow.wall_top(t, opened)).min()), -1e-6, opened)
            np.testing.assert_allclose(top[-1], M.TOP, atol=1e-6)
            z = narrow.height(s, t, *M.world("n", s, t), opened)
            self.assertGreaterEqual(float((z - M.slope(s)).min()), -1e-6, opened)

    # 口の壁の、画面で奥（上）になる側（t の符号）。この側の上の角は、後ろに土が重ならず、外形の角になる
    FAR = {"n": 1, "s": -1, "e": 1, "w": -1}

    @staticmethod
    def pixel(face, s, t, z):
        """口の座標 (s, t, z) の、升の絵（512）の上の (行, 列)"""
        M = ami_way.ami_way_mound
        x, y = M.world(face, s, t)
        return int(256 + 6.4 * (x - y) - 64 / M.TOP * z), int(256 + 12.8 * (x + y))

    def test_committed_sheets_are_mounds(self):
        """コミットした 6 種の絵が、箱でなく土の形。箱の壁の上の奥の角だった所は、隣に口が無ければ透明、あれば絵がある。
        壁の真ん中は上まで絵がある。4 向き × 端 × 夏・雪。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        checked = 0
        for name, path in ami_way.specs().items():
            if ami_way.load_spec(path)["kind"] not in ami_way.TUNNEL_KINDS:
                continue
            checked += 1
            base = os.path.join(os.path.dirname(path), name)
            with Image.open(base + ".png") as im:
                solid = (np.asarray(im.convert("RGB")) != M.CLEAR).any(-1)
            for face in M.DIRS:
                for end in ami_way.mouth_ends(base + ".dat"):
                    for season in (0, 1):
                        row, col = ami_way.dat_cell(base + ".dat", f"frontimage[{face}{end}][{season}]")
                        cell = solid[row * 512:(row + 1) * 512, col * 512:(col + 1) * 512]
                        where = (name, face, end, season)
                        joined = end in ("m", "r" if self.FAR[face] > 0 else "l")
                        self.assertEqual(bool(cell[self.pixel(face, 0.0, 4.9 * self.FAR[face], M.TOP - 0.25)]), joined, where)
                        self.assertTrue(cell[self.pixel(face, 0.0, 0.0, M.TOP - 0.15)], where)
        self.assertEqual(checked, 7)

    def test_committed_seen_mouths_hide_the_bank(self):
        """コミットした 6 種の手前を向く口（n・w）の手前の絵は、口の升の車両が坂の面の上に出る所を塞ぐ（#1420）。
        車両の屋根の高さの点を、奥行きを変えて見る。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        checked = 0
        for name, path in ami_way.specs().items():
            if ami_way.load_spec(path)["kind"] not in ami_way.TUNNEL_KINDS:
                continue
            checked += 1
            base = os.path.join(os.path.dirname(path), name)
            with Image.open(base + ".png") as im:
                solid = (np.asarray(im.convert("RGB")) != M.CLEAR).any(-1)
            for face in M.SEEN:
                for end in ami_way.mouth_ends(base + ".dat"):
                    for season in (0, 1):
                        row, col = ami_way.dat_cell(base + ".dat", f"frontimage[{face}{end}][{season}]")
                        cell = solid[row * 512:(row + 1) * 512, col * 512:(col + 1) * 512]
                        # 口の面から奥へ (s)、横 (t)、高さ (z)。盛りだけだった前の絵では、10 より奥が抜ける
                        for point in ((5.0, 0.0, 2.8), (10.0, 0.0, 2.8), (11.0, -1.2, 2.0), (11.0, 1.2, 2.8), (12.0, 0.0, 2.0), (13.0, 0.0, 1.0)):
                            self.assertTrue(cell[self.pixel(face, *point)], (name, face, end, season, point))
        self.assertEqual(checked, 7)

    def test_apply_repaints_only_the_outside(self):
        """計算で作った箱の坑口を塗り替える。壁の低い所・穴の中は同じ画素のまま、外形の外へ出ず、車両の届く所は隠したまま、
        本体が地面を描かないことのある所も塗る。上の角は消え、壁は渡した素材の色、土は夏と雪で違う色になる。隣に口のある側は、
        壁の角も、その奥の土も、升の端まで続く。奥の絵も同じに塗り替わり、手前の絵との違いは、奥を向く口の車両より後ろの土だけ
        （車両の空間は、実装の vehicle を使わずに数える）。寸法は、その画素がいちばん多い道路の口。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        bore, opened = 4.66, {"": (), "m": (1, -1)}
        shape = M.Shape.around(bore, 3.598, 3.03)

        def cast(face, inside):
            """視線を上から降ろして、inside(s, t, z) に初めて入る点。(座標と有無) の配列"""
            out = np.zeros((M.CELL, M.CELL, 4), np.float32)
            part = out[M.WINDOW]
            for z in np.arange(M.TOP, -0.001, -0.02):
                x, y = M.point(z)
                new = (part[..., 3] == 0) & inside(*M.along(face, x, y), z)
                part[new] = np.stack([x, y, np.full_like(x, z), np.ones_like(x)], -1)[new]
            return out

        def at(face, end, season, front):
            return "nsew".index(face), ("", "m").index(end) * 4 + season * 2 + front

        wall_rgb, inner = (200, 40, 40), (10, 10, 60)
        sheet = np.empty((4 * M.CELL, 8 * M.CELL, 3), np.uint8)
        sheet[:] = M.CLEAR
        with Image.open(os.path.join(ami_way.ROOT, M.GROUND)) as im:
            ground = np.asarray(im.convert("RGB"))
        noise = np.random.default_rng(1353).integers(-12, 13, (M.CELL, M.CELL, 1))
        boxes = {}
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "shape.json"), "w", encoding="utf-8") as f:
                json.dump(vars(shape), f)
            for face in M.DIRS:
                hole = lambda s, t, z: (abs(t) < bore) & (z < 3.2)
                box = cast(face, lambda s, t, z: (s >= 0) & (s <= M.TILE) & (abs(t) <= 5) & ~hole(s, t, z))
                boxes[face] = box
                paint = np.clip(np.array((150, 130, 100)) + noise, 0, 255)
                s, t = M.along(face, box[..., 0], box[..., 1])
                inside = (s > 0.06) & (s < 9.9) & (abs(t) < bore + 0.05) & (box[..., 2] < 3.2)
                paint = np.where(inside[..., None], inner, paint)
                for end, sides in opened.items():
                    low = cast(face, lambda s, t, z: (s >= 0) & (s <= M.DEEP) & (abs(t) <= 5) & (z <= shape.wall_top(t, sides)) & ~hole(s, t, z))
                    color = np.zeros((M.CELL, M.CELL, 4), np.float32)
                    color[..., :3], color[..., 3] = np.array(wall_rgb) / 255, low[..., 3]
                    np.savez(os.path.join(folder, f"{face}{end}.npz"), opened=np.array(sides, int), box=box, wall=color, wall_snow=color, wall_pos=low)
                    for season in (0, 1):
                        for front in (0, 1):
                            r, c = at(face, end, season, front)
                            cell = sheet[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512]
                            cell[box[..., 3] > 0] = paint[box[..., 3] > 0]
            before = sheet.copy()
            out = M.apply(sheet, ground, folder, at, tuple(opened), "grass")
            slab = M.apply(sheet, ground, folder, at, tuple(opened), "concrete")
        np.testing.assert_array_equal(sheet, before)  # 渡した配列は変えない
        self.assertFalse(((slab != M.CLEAR).any(-1) & (sheet == M.CLEAR).all(-1)).any())  # 覆いも外形の外へ出ない
        self.assertTrue((slab != sheet).any())
        for face, box in boxes.items():
            s, t = M.along(face, box[..., 0], box[..., 1])
            had, z = box[..., 3] > 0, box[..., 2]
            keep = had & ((s > 0.06) & (s < 9.9) & (abs(t) < bore + 0.05) & (z < 3.2) | (s < 0.05) & (abs(t) < 4.9) & (z < 1.4))
            car = cast(face, lambda s, t, z: (s > -5) & (s < 10) & (abs(t) < shape.car_half) & (z < shape.car_tall))
            need = cast(face, lambda s, t, z: (s > 0) & (s < 16) & (abs(t) < shape.car_half) & (z < shape.car_tall))[..., 3] > 0
            near = np.zeros_like(need)
            near[M.WINDOW] = M.along(face, *M.point(M.TOP))[0] < M.TILE
            need &= near  # 坂の上の端より手前（先は、奥の升の地面が隠す）
            self.assertGreater(int((need & had).sum()), 5000, face)
            bare = np.zeros_like(had)
            bare[64:320, 128:384] = self.unground(self.CORNERS[face], "nw")
            for end in opened:
                shown, cells = [], {}
                for season in (0, 1):
                    for front in (0, 1):
                        r, c = at(face, end, season, front)
                        old, new = (v[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512].astype(int) for v in (sheet, out))
                        solid, where = (new != M.CLEAR).any(-1), (face, end, season, front)
                        self.assertFalse((solid & ~had).any(), where)
                        self.assertTrue((new == old)[keep].all(), where)
                        cells[season, front] = new, solid
                        if front:
                            self.assertTrue(solid[(need | bare) & had].all(), where)
                            for depth, down in ((0.0, 0.25), (5.0, 0.35)):  # 壁の角と、奥の土
                                corner = self.pixel(face, depth, 4.9 * self.FAR[face], M.TOP - down)
                                self.assertEqual(bool(solid[corner]), bool(end), (where, depth))
                            wall = (abs(new - np.array(wall_rgb)) < 10).all(-1)
                            self.assertGreater(int(wall.sum()), 200, where)
                            shown.append(new[solid & had & ~keep & ~wall & (z > M.TOP - 0.1) & (s > 3)])
                    (back, on), (new, seen) = cells[season, 0], cells[season, 1]
                    self.assertTrue((back == new)[seen].all(), (face, end, season))  # 奥の絵も同じに塗り替わる
                    behind = on & ~seen & (car[..., 3] > 0)
                    # 手前を向く口の土は、必ず手前の絵に入る（#1420）。奥を向く 1 本の口（s・e）の裾は車両の後ろになる所がある（27〜59 画素）
                    if face in "se" and not end:
                        self.assertGreater(int(behind.sum()), 20, (face, end, season))
                    else:
                        self.assertEqual(int(behind.sum()), 0, (face, end, season))
                summer, snow = (v.mean(0) for v in shown)
                self.assertGreater(summer[0] - summer[2], 20, (face, end))   # 土と草は赤が青より強い（黄緑の草。#1615）
                self.assertGreater(snow[2] - snow[0], 5, (face, end))        # 雪は青白い
                self.assertGreater(snow[2], summer[2] + 40, (face, end))

    def test_grass_tufts_on_the_seen_side_only(self):
        """裾の草の株は、見える側の裾の、土のある升の範囲だけに出る。隣に坑口のある側には出ない（#1697）"""
        import types
        import numpy as np
        M = ami_way.ami_way_mound
        for face, u in M.VISIBLE.items():
            x, y = M.point(1.0)
            s, t = M.along(face, x, y)
            mouth = types.SimpleNamespace(face=face, opened=(), x=x, y=y, s=s, t=t)
            hill = np.ones_like(s, bool)
            tufts = M.Mouth._tufts(mouth, hill)
            self.assertGreater(int(tufts.sum()), 100, face)
            self.assertTrue((t * u > 3.4)[tufts].all(), (face, "見える側の外"))
            self.assertEqual(int(M.Mouth._tufts(mouth, ~hill).sum()), 0, face)
            mouth.opened = (u,)
            self.assertEqual(int(M.Mouth._tufts(mouth, hill).sum()), 0, (face, "隣に口"))

    def test_grass_snow_is_stepped_with_a_rim(self):
        """草の盛りの雪は、本体の雪の明るさの段だけで塗り（ぼかしで坂へ薄れない）、上の縁に影があり、奥を向く口の下の縁には影が無い（#1723）。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        shape = M.Shape.around(4.66, 3.598, 3.03)
        drawn = []
        real = M.Mouth._snow

        def keep(mouth, paint):
            out = real(mouth, paint)
            drawn.append((mouth, paint, out))
            return out

        def cast(face):
            out = np.zeros((M.CELL, M.CELL, 4), np.float32)
            part = out[M.WINDOW]
            for z in np.arange(M.TOP, -0.001, -0.02):
                x, y = M.point(z)
                s, t = M.along(face, x, y)
                new = (part[..., 3] == 0) & (s >= 0) & (s <= M.TILE) & (abs(t) <= 5)
                part[new] = np.stack([x, y, np.full_like(x, z), np.ones_like(x)], -1)[new]
            return out

        def at(face, end, season, front):
            return "nsew".index(face), season * 2 + front

        with Image.open(os.path.join(ami_way.ROOT, M.GROUND)) as im:
            ground = np.asarray(im.convert("RGB"))
        sheet = np.empty((4 * M.CELL, 4 * M.CELL, 3), np.uint8)
        sheet[:] = M.CLEAR
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(M.Mouth, "_snow", keep):
            with open(os.path.join(folder, "shape.json"), "w", encoding="utf-8") as f:
                json.dump(vars(shape), f)
            for face in M.DIRS:
                box = cast(face)
                blank = np.zeros((M.CELL, M.CELL, 4), np.float32)
                np.savez(os.path.join(folder, f"{face}.npz"), opened=np.array((), int), box=box, wall=blank, wall_snow=blank, wall_pos=blank)
                for season in (0, 1):
                    for front in (0, 1):
                        r, c = at(face, "", season, front)
                        sheet[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512][box[..., 3] > 0] = (150, 130, 100)
            M.apply(sheet, ground, folder, at, ("",), "grass")
        self.assertEqual(len(drawn), 4)
        for mouth, paint, out in drawn:
            level = round(mouth.ground * 16)
            dim = level * 0.76 if level >= 16 else level - 1  # 日陰の坂の影は 1 段だけ暗い（3 段だと濃い灰色の線に見える。#1697）
            steps = [level - 1, level, level + 1, level + 2 * np.sign(16 - level), min(level * 1.2, 17.0), dim]
            colors = np.stack([paint.snow(np.full_like(mouth.s, k / 16)) for k in steps])
            earth = mouth.earth
            self.assertTrue((colors == out).all(-1).any(0)[earth].all(), (mouth.face, "段に無い色"))
            shadow = mouth.rim
            self.assertTrue((out == colors[-1]).all(-1)[shadow].all(), (mouth.face, "縁の影の段"))
            self.assertGreater(int(shadow.sum()), 50, (mouth.face, "縁の影が無い"))
            if mouth.face not in M.SEEN:
                below = ~np.roll(mouth.earth | mouth.wall, -6, 0)
                self.assertEqual(int((shadow & below).sum()), 0, (mouth.face, "下の縁に影"))

    def test_light_is_the_grounds(self):
        """面の明るさは、本体が地面の絵に掛ける光（LightTexture を 8 段に切った値 ÷ 16）と、平らと 2 段の坂で同じ。"""
        import numpy as np
        M = ami_way.ami_way_mound
        with open(os.path.join(ami_way.ROOT, "objects", "ground", "temperate", "draw_ground.py"), encoding="utf-8") as f:
            text = f.read()
        shade, lit = (int(re.search(rf"^{name} = \{{1: \d+, 2: (\d+)\}}", text, re.M)[1]) for name in ("SHADE", "LIT"))
        n = float(np.hypot(M.TILE, M.TOP))
        want = {"n": lit // 8 / 16, "e": lit // 8 / 16, "s": shade // 8 / 16, "w": shade // 8 / 16}
        self.assertAlmostEqual(float(M.daylight(0.0, 0.0, 1.0)), 134 // 8 / 16, delta=0.01)
        for face, (dx, dy) in M.DIRS.items():
            self.assertAlmostEqual(float(M.daylight(-dx * M.TOP / n, -dy * M.TOP / n, M.TILE / n)), want[face], delta=0.02, msg=face)


class SwitchMouthTest(unittest.TestCase):
    """高架の道路の切り替わった絵は、枝の口の壁が開く（#557）。"""

    AMI = ("        if wall_sheet:\n            # 説明\n            tee_paths = {}\n"
           "        if wall_sheet and write_walls:\n            pass\n")

    def test_open_switch_mouths_hook_is_wired(self):
        """呼び出しが抜けると、描き直すまでシートの検査には出ない。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            source = f.read()
        for line in ('if kind == "road_elevated":  # 橋の描き分けは分岐の絵を持たない\n            open_switch_mouths()\n',
                     "source = ami_way_hooks.open_switch_mouths(inspect.getsource(original))\n",
                     'exec(compile(source, original.__code__.co_filename, "exec"), scope)\n'):
            self.assertIn(line, source)

    def test_rewrites_only_the_switch_branch(self):
        self.assertEqual(ami_way_hooks.open_switch_mouths(self.AMI), self.AMI.replace("if wall_sheet:\n", "if True:\n"))
        for broken in ("        if wall_sheet:\n            pass\n", self.AMI + self.AMI):
            with self.assertRaises(ValueError):
                ami_way_hooks.open_switch_mouths(broken)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_committed_switch_cells_have_the_junction_shape(self):
        """コミットしたシートの切り替わった絵（1・2）の透明の形（壁・床）は、元の T 字・十字と同じ。夏と雪、奥と手前。"""
        checked = 0
        for name, path in ami_way.specs().items():
            if ami_way.load_spec(path).get("kind") != "road_elevated":
                continue
            stem = os.path.join(os.path.dirname(path), name)
            with open(stem + ".dat", encoding="utf-8") as f:
                refs = {(m[1], m[2].lower(), m[3]): (int(m[4]), int(m[5])) for m in re.finditer(
                    r"^(front|back)?image\[(\w+)\]\[(\d)\]=[> ]*\S+?\.(\d+)\.(\d+)", f.read(), re.M)}
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")

            def shape(key):
                """透明色でない画素が 255 の絵。"""
                row, col = refs[key]
                size = ami_way.CELL_SIZE
                cell = sheet.crop((col * size, row * size, (col + 1) * size, (row + 1) * size))
                diff = ImageChops.difference(cell, Image.new("RGB", cell.size, ami_way_trim.CLEAR))
                return diff.point(lambda v: 255 if v else 0).convert("L").point(lambda v: 255 if v else 0).tobytes()

            for layer, junction, season in refs:
                base = junction[:-1]
                if junction[-1] in "12" and base in ("nse", "new", "nsw", "sew", "nsew"):
                    self.assertEqual(shape((layer, junction, season)), shape((layer, base, season)),
                                     (name, layer, junction, season))
                    checked += 1
        self.assertGreaterEqual(checked, 40)  # T 字・十字の 5 つ × 1・2 × 夏と雪 × 奥と手前


class DiagonalPoleTest(unittest.TestCase):
    """斜めの柱は動かさない判定（#411。#405 のレビューの残り）。ずらした先が経路の上でも動かさないことを見る
    （経路が斜めの柱の先に無いと、判定を外しても動かず、退行を拾えない）。"""
    VIEWER = Vec((0.7, -0.7))
    DIAGONAL = Vec((0.6, 0.8))
    PATHS = [[Vec((0, 0)), Vec((6, 8))]]  # 斜めの柱が 4 ずらした先（2.4, 3.2）が経路の上に来る

    def test_diag_pier_cap_is_narrowed_and_straight_is_not(self):
        """線路の橋脚の梁は、斜め（diag_・close）だけ長さを縮め、柱の太さは変えない（#434）。"""
        calls = []
        wrapped, hits = ami_way_hooks.narrow_diag_pier_cap(lambda *a: calls.append(a), 0.5)
        for name in ("ns", "ew", "up12", "nsew", "diag_sw", "close1"):
            wrapped("c", "d", 1.0, 2.4, 10, None, name, None)
        self.assertEqual([c[2] for c in calls], [1.0, 1.0, 1.0, 1.0, 0.5, 0.5])
        self.assertEqual([c[3] for c in calls], [2.4] * 6)
        self.assertEqual(hits, {"diag_sw", "close1"})

    def test_rail_diagonal_stays_even_when_the_shifted_point_is_on_a_path(self):
        wrapped, hits = ami_way_hooks.shift_mast_spots(lambda paths: [(Vec((0, 0)), self.DIAGONAL, "n")], 4, self.VIEWER)
        self.assertEqual([tuple(s[0]) for s in wrapped(self.PATHS)], [(0, 0)])
        self.assertEqual(hits, set())
        # 同じ経路でも、向きが軸なら動く（経路の上かの判定は効いている）
        wrapped, hits = ami_way_hooks.shift_mast_spots(lambda paths: [(Vec((0, 0)), Vec((1, 0)), "n")], 4, self.VIEWER)
        self.assertEqual([tuple(s[0]) for s in wrapped([[Vec((-5, 0)), Vec((5, 0))]])], [(-4, 0)])
        self.assertEqual(hits, {"x"})

    def test_tram_diagonal_stays_even_when_the_shifted_point_is_on_a_path(self):
        wrapped, hits = ami_way_hooks.shift_tram_poles(lambda paths: [(Vec((0, 0)), self.DIAGONAL, "side", None, False)], 4, self.VIEWER)
        self.assertEqual([tuple(s[0]) for s in wrapped(self.PATHS)], [(0, 0)])
        self.assertEqual(hits, set())

    def test_masts_behind_drops_only_the_mast_parts(self):
        """奥の側の柱と腕は、手前の絵から外す。ほかの部品（吊り金具・線）は残す（pak256 #680）。"""
        obs = [{"pname": "cat_pole_mast"}, {"pname": "cat_arm_mast"}, {"pname": "cat_hanger"}, {"pname": "cat_wire"}]
        seen = []

        def near(o, frame):
            seen.append(frame)
            return list(o)

        wrapped, hits = ami_way_hooks.masts_behind(near, ("cat_pole_mast", "cat_arm_mast"))
        self.assertEqual([o["pname"] for o in wrapped(obs, "f")], ["cat_hanger", "cat_wire"])
        self.assertEqual(hits, {"cat_pole_mast", "cat_arm_mast"})
        self.assertEqual(seen, ["f"])
        # 元の関数が選ばなかった部品は、当たりに数えない
        wrapped, hits = ami_way_hooks.masts_behind(lambda o, f: [o[2]], ("cat_pole_mast",))
        self.assertEqual(wrapped(obs, None), [obs[2]])
        self.assertEqual(hits, set())

    def test_masts_behind_is_wired(self):
        """奥の側の柱を奥の絵にする差し替えが、線路の架線の描画に当たる（pak256 #680）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('names = ("cat_pole_mast", "cat_arm_mast")', 'cells.near_camera, hits = ami_way_hooks.masts_behind(cells.near_camera, names)',
                     'behind = far_masts_back()\n        return lambda: (mask(lambda: R.track_sheet(name)), check and check(), behind())'):
            self.assertIn(line, text)

    def test_pole_shift_units(self):
        """way.json の pole_shift（m）は AMI の単位（1 単位が unit_m m）にする。数は数、軸ごとの形は軸ごと。"""
        self.assertEqual(ami_way_hooks.to_ami_units(3.0, 1.5), 2.0)
        self.assertEqual(ami_way_hooks.to_ami_units({"x": 3.0, "y": -1.5}, 1.5), {"x": 2.0, "y": -1.0})
        self.assertEqual(ami_way_hooks.to_ami_units(0, 1.5), 0)

    def test_scale_height_keeps_the_base_and_the_plan(self):
        """車止めの高さは、基準の高さ（レールの頭）を動かさず、水平の位置も変えない（pak256 #437）。"""
        shape = ami_way_hooks.scale_height(lambda path, k: ([(1, 2, 10.0), (3, 4, 14.0), (5, 6, 8.0)], ["face"]), 10.0, 0.5)
        self.assertEqual(shape(None, 1), ([(1, 2, 10.0), (3, 4, 12.0), (5, 6, 9.0)], ["face"]))
        self.assertIsNone(ami_way_hooks.scale_height(lambda path, k: None, 0, 0.5)(None, 1))

    def test_shift_from_end_moves_along_the_track(self):
        """高架のモノレールの車止めは、閉じた端から線路の側へずらし、高さは変えない（pak256 #888）。"""
        class P:
            def __init__(self, x, y):
                self.x, self.y = x, y

        shape = ami_way_hooks.shift_from_end(lambda path, k: ([(1.0, 1.0, 5.0)], ["face"]), 2.0)
        self.assertEqual(shape([P(0, 0), P(0, 4)], 1), ([(1.0, 3.0, 5.0)], ["face"]))
        self.assertEqual(shape([P(3, 0), P(1, 0)], 1), ([(-1.0, 1.0, 5.0)], ["face"]))
        self.assertIsNone(ami_way_hooks.shift_from_end(lambda path, k: None, 1.0)(None, 1))

    def test_endstop_inward_is_wired(self):
        """高架のモノレールの描画が、車止めを内側へ寄せる差し替えを掛けて、当たりを確かめる（pak256 #888）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertGreater(ami_way_hooks.ENDSTOP_INWARD, 0.08)  # AMI の灯箱の端の側のはみ出し
        for line in ('ami_way_hooks.shift_from_end(part.shape, ami_way_hooks.ENDSTOP_INWARD)',
                     'endstop_check = endstop_inward(R.TRACK_PROFILES[name])', 'endstop_check()\n'):
            self.assertIn(line, text)

    def test_ami_bump_hooks_are_wired(self):
        """AMI v1.6 に合わせた差し替えが、描画と dat の書き出しに掛かる（#1000）。"""
        here = os.path.dirname(os.path.abspath(__file__))
        for name, line in (("ami_way_rail.py", 'near = tuple(self.render._NEAR_LITS)'),
                           ("ami_way_rail.py", 'profile["parts"] = tuple(p for p in profile["parts"] if p.name not in near)'),
                           ("ami_way_mono.py", 'end = (lambda s: s) if self.elevated else self.p.to_end_wall_shape'),
                           ("ami_way_mono.py", 'out = [Part(name, "rail", "bed", material, end(shape)')):
            with open(os.path.join(here, name), encoding="utf-8") as f:
                self.assertIn(line, f.read(), (name, line))

    def test_buffer_hook_is_wired(self):
        """車止めの高さの差し替えが、地面と高架の線路の描画に当たる（pak256 #437）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('BUFFER_Z_SCALE = 0.59\n', 'ami_way_hooks.scale_height(part.shape, render.RAIL_Z1, BUFFER_Z_SCALE)',
                     'check = (lambda: None) if kind == "bridge" else lower_buffers(profile)',
                     'return lambda: (mask(lambda: R.track_sheet(name)), check(), deck(), piers())',
                     'if not parts or hits != {p.name for p in parts}:'):
            self.assertIn(line, text)

    def test_switch_bed_hook_is_wired(self):
        """切り替わった絵の道床の差し替えが、地面・高架・路面軌道の描画に当たる（pak256 #558）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        for line in ('if kind != "bridge":  # 橋の dat は切り替わった絵を指さない\n            switch_bed_on_rails()\n',
                     'switch_bed_on_rails()\n        surface = ami_way_surface.install_tram(R, SPEC["look"])',
                     "source = ami_way_hooks.switch_bed_on_rails(inspect.getsource(original))\n"):
            self.assertIn(line, text)

    def test_rewrites_only_the_bed_and_gore_lines(self):
        bed = '                on_bed = lambda p: p.name in bed_fills and p.group == "body"\n'
        gore = "                    if not any(p.datum == fpart.datum for p in ps):\n"
        out = ami_way_hooks.switch_bed_on_rails(bed + gore)
        self.assertIn('(p.name in (*(bed_fills or BED_FILLS), "tram_bed", "tram_edge") or p.solid) and', out)
        self.assertIn('if (not fill and fpart.name == "tram_gore") or not any(', out)
        for broken in ("", bed, gore, bed + bed + gore):
            with self.assertRaises(ValueError):
                ami_way_hooks.switch_bed_on_rails(broken)

    def test_missing_tram_parts(self):
        source = 'Part("tram_bed", Part("tram_edge", Part("tram_gore",'
        self.assertEqual(ami_way_hooks.missing_tram_parts(source), [])
        self.assertEqual(ami_way_hooks.missing_tram_parts(source.replace("tram_gore", "tram_fill")), ["tram_gore"])

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_committed_switch_cells_have_no_bed_off_the_route(self):
        """コミットした地面の線路と路面軌道の切り替わった絵は、元の T 字・十字より描いた画素が少ない（pak256 #558）。"""
        checked = 0
        for name, path in ami_way.specs().items():
            if name not in ("pak256_rail", "pak256_tram_track"):
                continue
            stem = os.path.join(os.path.dirname(path), name)
            with open(stem + ".dat", encoding="utf-8") as f:
                refs = {(m[1].lower(), m[2]): (int(m[3]), int(m[4])) for m in re.finditer(
                    r"^image\[(\w+)\]\[(\d)\]=[> ]*\S+?\.(\d+)\.(\d+)", f.read(), re.M)}
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")

            def drawn(key):
                row, col = refs[key]
                size = ami_way.CELL_SIZE
                cell = sheet.crop((col * size, row * size, (col + 1) * size, (row + 1) * size))
                clear = dict((c, n) for n, c in cell.getcolors(size * size)).get(tuple(ami_way_trim.CLEAR), 0)
                return size * size - clear

            for junction, season in refs:
                base = junction[:-1]
                if junction[-1] in "12" and base in ("nse", "new", "nsw", "sew", "nsew"):
                    self.assertLess(drawn((junction, season)), drawn((base, season)), (name, junction, season))
                    checked += 1
        self.assertEqual(checked, 40)

    def test_tunnel_snow_hook_is_wired(self):
        """坑口の雪の差し替えが、道路と線路・モノレールの両方の口の描画に当たる（pak256 #445）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("check = tunnel_snow()\n"), 2)
        for line in ('**tunnel_split(SPEC["kind"]))), check(), walls(), inside(), lower(), slivers())',
                     'road_profile=profile, **tunnel_split(kind))), check(), walls(),',
                     'scope.update(build_road=summer_road, track_profile_skin=summer_track, render_cell=snow_roof)',
                     'if not roads or set(roofs) != set(broad_ends()):'):
            self.assertIn(line, text)

    def test_blender_script_uses_the_unit_conversion(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_way_blender.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn('ami_way_hooks.to_ami_units(SPEC["pole_shift"], UNIT_M)', text)


class IconFixture(unittest.TestCase):
    """render()・draw_icons の試し。Blender の代わりに偽の run_blender を置き、置き場・作業フォルダは一時のフォルダ。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.work = os.path.join(self.tmp, "work")
        self.sheet = {}  # 名前 → way.json のパス
        self.kinds = {}
        self.calls = []
        for patch in (mock.patch.object(ami_way, "WORK", self.work), mock.patch.object(ami_way, "ROOT", self.tmp),
                      mock.patch.object(ami_way, "load_spec", lambda p: self.kinds[os.path.basename(os.path.dirname(p))]),
                      mock.patch.object(sys, "path", list(sys.path))):
            patch.start()
            self.addCleanup(patch.stop)

    def thing(self, name, spec, png=b"old", dat="obj=way\nimage[n][0]=a.0.0\nimage[ns][0]=a.0.2\n"):
        """置き場に物（way.json・シート・dat）を作る。"""
        folder = os.path.join(self.tmp, "infra", name)
        os.makedirs(folder)
        for file, data in ((name + ".png", png), (name + ".dat", dat.encode()), ("way.json", b"{}")):
            with open(os.path.join(folder, file), "wb") as f:
                f.write(data)
        self.kinds[name] = spec
        self.sheet[name] = os.path.join(folder, "way.json")
        return folder

    def read(self, *parts):
        with open(os.path.join(*parts), "rb") as f:
            return f.read()


class DrawIconsTest(IconFixture):
    def setUp(self):
        super().setUp()
        self.given = None
        self.config =os.path.join(self.tmp, "icons_config.json")
        with open(self.config, "w", encoding="utf-8") as f:
            json.dump({"corners": [{"match": "pak256_cat", "under": "pak256_way"}], "kinds": {"pak256": "x"}}, f)
        patch = mock.patch.object(ami_way, "ICONS_CONFIG", self.config)
        patch.start()
        self.addCleanup(patch.stop)

    def draw(self, name, log="[icon] wrote {name}.png\n", write=b"icon"):
        """draw_icons を偽の Blender で流す。返すのはシートの置き場の中身。"""
        out = os.path.join(self.tmp, "stage")
        os.makedirs(out, exist_ok=True)
        sheet = os.path.join(out, "stage.png")
        with open(sheet, "wb") as f:
            f.write(b"drawn")

        def fake(cmd, cwd, env, logfile):
            self.calls.append((cmd, cwd, env))
            self.given = self.read(cwd, name, name + ".png")  # icons.py が読む、自分のシート
            if write is not None:
                with open(os.path.join(cwd, name, name + ".png"), "wb") as f:
                    f.write(write)
            return log.format(name=name)

        with mock.patch.object(ami_way, "run_blender", fake):
            ami_way.draw_icons("ami", {"E": "1"}, "blender", name, self.sheet, sheet)
        return sheet

    def test_copies_work_files_and_writes_the_sheet_back(self):
        self.thing("pak256_way", {"kind": "track"}, png=b"way-sheet")
        self.thing("pak256_cat", {"kind": "catenary"})
        self.thing("pak256_other", {"kind": "track"})
        sheet = self.draw("pak256_cat")
        work = os.path.join(self.tmp, "stage", "icons")
        # icon_deps に挙げた物だけを写す（足りない物は resolve が止まることで分かる。#469）
        self.assertEqual(sorted(n for n in os.listdir(work) if os.path.isdir(os.path.join(work, n))), ["pak256_cat", "pak256_way"])
        # 自分のシートは描いた物（stage）、下に敷く道は置き場の物の写し。dat も写す
        self.assertEqual(self.given, b"drawn")  # 渡すのは、置き場の古いシートでなく、描いたシート
        self.assertEqual(self.read(work, "pak256_cat", "pak256_cat.png"), b"icon")  # icons.py が書き換えた物
        self.assertEqual(self.read(work, "pak256_way", "pak256_way.png"), b"way-sheet")
        self.assertTrue(os.path.isfile(os.path.join(work, "pak256_way", "pak256_way.dat")))
        self.assertEqual(self.read(sheet), b"icon")
        # 設定は root を「.」、path を「{name}」にして作業フォルダへ写し、環境で渡す
        cmd, cwd, env = self.calls[0]
        self.assertEqual(cwd, work)
        self.assertEqual(env["ICONS_CONFIG"], os.path.join(work, "config.json"))
        self.assertEqual(env["E"], "1")
        with open(env["ICONS_CONFIG"], encoding="utf-8") as f:
            config = json.load(f)
        self.assertEqual((config["root"], config["path"]), (".", "{name}"))
        self.assertEqual(config["corners"], [{"match": "pak256_cat", "under": "pak256_way"}])
        self.assertEqual(cmd[-2:], ["--", "pak256_cat"])
        self.assertTrue(cmd[cmd.index("--python") + 1].endswith(os.path.join("ami", "blender", "icons.py")))

    def test_missing_judgment_is_the_one_in_ami_env(self):
        """欠けの判定は ami_env.parse_icons_missing 1 つ（#411）。差し替えると、こちらの止まり方も変わる。"""
        self.thing("pak256_way", {"kind": "track"})
        with mock.patch.object(ami_way.ami_env, "parse_icons_missing", lambda text: ([], [])):
            with self.assertRaises(SystemExit):
                self.draw("pak256_way")  # 書いた行はあるが、欠けの合図ありと読まれて止まる
        self.draw("pak256_way")  # 差し替えなしなら通る

    def test_missing_icons_log_stops_and_keeps_the_sheet(self):
        self.thing("pak256_way", {"kind": "track"})
        with self.assertRaises(SystemExit):
            self.draw("pak256_way", log="[icon] 読むシートが無いので 1 物を飛ばした\n")
        with self.assertRaises(SystemExit):
            self.draw("pak256_way", log="")
        self.assertEqual(self.read(self.tmp, "stage", "stage.png"), b"drawn")  # 止まったときは、描いたシートを書き換えない


class RenderTest(IconFixture):
    """render() の分岐: 踏切の下地と控え、アイコンを作らない物、シートが描かれないとき。"""

    def render(self, name, sheet=True, stamp=False):
        """render を偽の Blender で流す。draw_icons は呼び出しを記録するだけ。"""
        def fake(cmd, cwd, env, log):
            self.calls.append(("blender", cmd, cwd, env))
            if sheet:
                os.makedirs(os.path.join(cwd, "src256"), exist_ok=True)
                with open(os.path.join(cwd, "src256", name + ".png"), "wb") as f:
                    f.write(b"new")
                if stamp:
                    with open(os.path.join(cwd, "src256", name + ".road_cells.txt"), "wb") as f:
                        f.write(b"cells")
            return ""

        def icons(ami, env, blender, n, found, stage):
            self.calls.append(("icons", n, self.read(stage)))
            with open(stage, "wb") as f:
                f.write(b"iconed")

        def small_icon(stage, n, found):  # pak256 の 48px のアイコン。呼び出しを記録するだけ
            self.calls.append(("way_icons", n, self.read(stage)))

        def tint(stage, mask, style=None):  # 会社の色と、カーソルの色を戻す呼び出しは、それまでの呼び出しと一緒に覚える
            self.tints.append((os.path.basename(mask), [c[0] for c in self.calls], style))

        def cursor(stage, dat, steps=None, level=True):
            self.cursors.append(([c[0] for c in self.calls], steps, level))

        self.tints, self.cursors = [], []
        with mock.patch.object(ami_way, "run_blender", fake), mock.patch.object(ami_way, "draw_icons", icons), \
                mock.patch.object(ami_way.way_icons, "write", small_icon), mock.patch.object(ami_way, "compose_bridge_walls") as walls, \
                mock.patch.object(ami_way, "tint_sheet", tint), mock.patch.object(ami_way, "deck_sheet", tint), mock.patch.object(ami_way, "finish_cursor", cursor), \
                mock.patch.object(ami_way, "ground_stamp", lambda n, f: "stamp\n" if n.endswith("_bridge") and n.startswith("pak256_rail") else None), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as shown:
            ami_way.render("ami", {"E": "1"}, "blender", name, self.sheet)
        self.walls = walls
        return shown.getvalue()

    def out(self, name):
        return os.path.join(self.work, "out", name)

    def test_bridge_sheet_gets_the_wall_in_front(self):
        for name, kind, called in (("pak256_bridge_x", "bridge", True), ("pak256_bridge_y", "road_bridge", True),
                                   ("pak256_road_y", "road", False)):
            folder = self.thing(name, {"kind": kind})
            with mock.patch.object(ami_way, "rail_leveler", return_value=None), mock.patch.object(ami_way, "level_sheet"):  # 色そろえ（#954・#988）はここでは見ない
                self.render(name)
            with self.subTest(kind):
                self.assertEqual(self.walls.called, called)
                if called:
                    self.assertEqual(self.walls.call_args[0][1], os.path.join(folder, name + ".dat"))

    def test_deck_gets_the_company_color_before_the_icons(self):
        """高架と鉄道の橋の桁は、アイコンの前に塗り、カーソルの色をアイコンの後で戻す。道路の橋は塗らない（#1709）。"""
        for name, spec, monorail in (("pak256_rail_elev_x", {"kind": "elevated"}, False),
                                     ("pak256_bridge_x", {"kind": "bridge"}, False),
                                     ("pak256_mono_bridge_x", {"kind": "monorail_bridge"}, True),
                                     ("pak256_road_bridge_x", {"kind": "road_bridge"}, None)):
            self.thing(name, spec)
            self.calls.clear()
            with mock.patch.object(ami_way, "rail_leveler", return_value=None), mock.patch.object(ami_way, "level_sheet"), \
                    mock.patch.object(ami_way, "extend_bridge_ends"):
                self.render(name)
            with self.subTest(name):
                if monorail is None:
                    self.assertEqual((self.tints, self.cursors), ([], []))
                    continue
                (mask, before, style), = self.tints
                self.assertEqual((mask, "icons" in before), (name + "_player.png", False))
                self.assertEqual(style, playercolor.deck_style(spec["kind"]))
                (after, steps, level), = self.cursors
                self.assertEqual(("icons" in after, steps, level), (True, playercolor.DECK_STEPS, monorail))

    def test_deck_gets_the_ground_stamp(self):
        """型に地上のシートを使う物には、控え（.ground.txt。#1598）を書く。使わない物には書かない。"""
        for name, kind, written in (("pak256_rail_x", "track", False), ("pak256_rail_x_bridge", "bridge", True)):
            folder = self.thing(name, {"kind": kind})
            with mock.patch.object(ami_way, "rail_leveler", return_value=None), mock.patch.object(ami_way, "level_sheet"), \
                    mock.patch.object(ami_way.ami_way_trim, "trim_file"):
                self.render(name)
            with self.subTest(kind):
                path = os.path.join(folder, name + ami_way.GROUND_STAMP)
                self.assertEqual(os.path.isfile(path), written)
                if written:
                    self.assertEqual(self.read(path), b"stamp\n")

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_ground_stamp_ignores_the_icon_and_cursor_cells(self):
        folder = self.thing("pak256_rail_x", {"kind": "track"})
        self.thing("pak256_rail_x_bridge", {"kind": "bridge"})
        with open(os.path.join(folder, "pak256_rail_x.dat"), "w", encoding="utf-8") as f:
            f.write("icon=> pak256_rail_x.0.0\ncursor=pak256_rail_x.0.1,-128,-64\n")
        size = ami_way.CELL_SIZE

        def stamp(cell=None):
            sheet = Image.new("RGB", (size * 3, size))
            if cell is not None:
                sheet.putpixel((size * cell, 0), (255, 0, 0))
            sheet.save(os.path.join(folder, "pak256_rail_x.png"))
            return ami_way.ground_stamp("pak256_rail_x_bridge", self.sheet)

        base = stamp()
        self.assertEqual([stamp(0), stamp(1)], [base, base])  # アイコンとカーソルの升
        self.assertNotEqual(stamp(2), base)  # 線路の升

    def test_plain_sheet_gets_icons_and_replaces_the_old_one(self):
        folder = self.thing("pak256_road_x", {"kind": "road"})
        os.makedirs(self.out("pak256_road_x"))
        with open(os.path.join(self.out("pak256_road_x"), "old.txt"), "w") as f:
            f.write("x")
        self.render("pak256_road_x")
        self.assertEqual(self.read(folder, "pak256_road_x.png"), b"iconed")
        self.assertEqual([c[0] for c in self.calls], ["blender", "icons", "way_icons"])
        self.assertEqual(self.calls[1][2], b"new")  # アイコンは描いた直後のシートに足す
        self.assertEqual(self.calls[2][2], b"iconed")  # 48px のアイコンは AMI のアイコンの後に描き直す
        _, cmd, cwd, env = self.calls[0]
        self.assertEqual((cwd, env["AMI_ADDON"], env["PAK256_WAY_SPEC"]), (self.out("pak256_road_x"), "ami", self.sheet["pak256_road_x"]))
        self.assertEqual(env["SHEET_BOOL_CACHE"], "1")
        self.assertEqual(cmd[-2:], ["--", "pak256_road_x"])
        self.assertFalse(os.path.exists(os.path.join(self.out("pak256_road_x"), "old.txt")))  # 前の描き出しは消す

    def test_tunnel_mouths_are_extended_after_the_icons(self):
        folder = self.thing("pak256_rail_tunnel_x", {"kind": "tunnel"})

        def extend(stage, name, found):
            self.calls.append(("extend", name, self.read(stage)))

        def level(stage, mask=None, level=None, outside=None):
            self.calls.append(("level", os.path.basename(mask), self.read(stage)))

        with mock.patch.object(ami_way, "extend_mouths", extend), mock.patch.object(ami_way, "level_sheet", level), \
                mock.patch.object(ami_way, "rail_leveler"):
            self.render("pak256_rail_tunnel_x")
        self.assertEqual(self.calls[0][3]["SHEET_BOOL_CACHE"], "0")  # 坑口の雪（#558）
        self.assertEqual([c[0] for c in self.calls], ["blender", "level", "icons", "extend", "way_icons"])  # 48px のアイコンは加工の後
        self.assertEqual(self.calls[1][1:], ("pak256_rail_tunnel_x_deck.png", b"new"))  # 灰色は、部品のマスクの中だけを、アイコンの前にそろえる（#953）
        self.assertEqual(self.calls[3][2], b"iconed")  # カーソルは写す前の口から描く
        self.assertEqual(self.read(folder, "pak256_rail_tunnel_x.png"), b"iconed")

    def test_monorail_bridge_ends_are_extended_after_the_icons(self):
        self.thing("pak256_mono_bridge_x", {"kind": "monorail_bridge"})
        with mock.patch.object(ami_way, "extend_bridge_ends", lambda stage, *_: self.calls.append(("extend", self.read(stage)))), \
                mock.patch.object(ami_way, "level_sheet", lambda stage, **_: self.calls.append(("level",))):
            self.render("pak256_mono_bridge_x")
        # 写す軌道の絵は、段をそろえた後の色。モノレールの橋は会社の色を塗る前にそろえる（#1709）ので、アイコンより前
        self.assertEqual([c[0] for c in self.calls], ["blender", "level", "icons", "extend", "way_icons"])

    def finishing(self, name):
        """name を描いて、灰色そろえと角の切り取りの呼び出しを記録する。返すのは rail_leveler の偽物と、その返り値。"""
        leveled = object()
        self.aprons = []

        def level(stage, mask=None, level=None, outside=None):
            self.calls.append(("level", mask and os.path.basename(mask), level, outside))

        def trim(stage, kind, rail_only=False, apron=False, rail_m=None):
            self.aprons.append(apron)
            self.calls.append(("trim", kind, rail_only))

        with mock.patch.object(ami_way, "level_sheet", level), mock.patch.object(ami_way.ami_way_trim, "trim_file", trim), \
                mock.patch.object(ami_way.ami_way_hooks, "corner_cells", lambda text: text), \
                mock.patch.object(ami_way, "rail_leveler", return_value=leveled) as leveler:
            self.render(name)
        return leveler, leveled

    def test_ground_track_is_levelled_before_the_corners_are_trimmed(self):
        for name, spec, rail_only in (("pak256_rail_x", {"kind": "track", "trim_ends": True}, False),
                                      ("pak256_over_x", {"kind": "track", "trim_ends": True, "profile": {"rail_only": True}}, True)):
            self.thing(name, spec)
            self.calls.clear()
            self.finishing(name)
            self.assertEqual([c[0] for c in self.calls], ["blender", "icons", "level", "trim", "way_icons"], name)
            self.assertEqual(self.calls[2][1:], (None, ami_way_hooks.level_track, None), name)
            self.assertEqual(self.calls[3][1:], ("track", rail_only), name)
            self.assertEqual(self.aprons, [False], name)
        self.thing("pak256_rail_branch_x", {"kind": "track", "trim_ends": True, "look": "branch"})
        self.finishing("pak256_rail_branch_x")
        self.assertEqual(self.aprons, [True])

    def test_floor_track_is_levelled_outside_the_deck_parts(self):
        self.thing("pak256_rail_elev_x", {"kind": "elevated"})
        leveler, leveled = self.finishing("pak256_rail_elev_x")
        self.assertEqual(leveler.call_args[0][0], "pak256_rail_elev_x")
        self.assertEqual(self.calls[1][:2], ("level", "pak256_rail_elev_x_deck.png"))
        self.assertIs(self.calls[1][3], leveled)
        # 道路の高架には線路が無い
        self.thing("pak256_road_elev_y", {"kind": "road_elevated"})
        self.calls.clear()
        leveler, _ = self.finishing("pak256_road_elev_y")
        leveler.assert_not_called()
        self.assertEqual(self.calls[1][:2], ("level", "pak256_road_elev_y_deck.png"))
        self.assertIsNone(self.calls[1][3])

    def test_pavement_gets_the_grain(self):
        """道と路面軌道の絵と、道路の橋・高架・坑口の床には、舗装の段そろえと粒（pave）を掛ける。坑口の中の影は上げない（#1193）"""
        for name, kind in (("pak256_road_x", "road"), ("pak256_tram_x", "tram")):
            self.thing(name, {"kind": kind, "look": "smooth"})
            self.calls.clear()
            self.finishing(name)
            levels = [c[2] for c in self.calls if c[0] == "level"]
            self.assertIn(ami_way_hooks.pave, levels, name)
        for name, kind, lift in (("pak256_road_bridge_x", "road_bridge", True), ("pak256_road_elev_z", "road_elevated", True),
                                 ("pak256_road_tunnel_x", "road_tunnel", False)):
            self.thing(name, {"kind": kind, "look": "smooth"})
            self.calls.clear()
            with mock.patch.object(ami_way, "extend_mouths"):
                self.finishing(name)
            outside = next(c[3] for c in self.calls if c[0] == "level" and c[1])
            self.assertIs(outside.func, ami_way_hooks.pave, name)
            self.assertEqual(outside.keywords, {"only": True, "lift": lift}, name)

    def test_road_surfaces_are_levelled_before_the_icons(self):
        """土・コンクリート・石畳と石の路面軌道の色ぞろえは、カーソルを作る icons.py より前。舗装（pave）は後（#1681）"""
        for name, kind, look, first in (("pak256_road_dirt_x", "road", "dirt", True), ("pak256_road_concrete_x", "road", "concrete", True),
                                        ("pak256_road_setts_x", "road", "setts", True), ("pak256_tram_cobble_x", "tram", "cobble", True),
                                        ("pak256_road_smooth_x", "road", "smooth", False)):
            self.thing(name, {"kind": kind, "look": look})
            self.calls.clear()
            self.finishing(name)
            order = ["blender", "level", "icons", "way_icons"] if first else ["blender", "icons", "level", "way_icons"]
            self.assertEqual([c[0] for c in self.calls], order, name)

    def test_canal_deck_water_is_levelled(self):
        """運河のトンネルの口・高架の運河・運河の橋の水面は、地上の運河と同じ段そろえを掛ける（#1222・#1276）"""
        for kind in ("canal_tunnel", "canal_elevated", "canal_bridge"):
            name = f"pak256_{kind}_x"
            self.thing(name, {"kind": kind, "look": "stone"})
            self.calls.clear()
            with mock.patch.object(ami_way, "extend_mouths"):
                self.finishing(name)
            self.assertIs(next(c[3] for c in self.calls if c[0] == "level" and c[1]), ami_way_hooks.level_canal, kind)

    def test_depot_sheet_is_not_drawn_here(self):
        """車庫の絵は objects/station/depots/blender/render_depots.py が描く（#956）。この道具はシートに触らず、描くスクリプトの名前を出す。"""
        folder = self.thing("pak256_rail_depot", {"kind": "depot"})
        before = self.read(folder, "pak256_rail_depot.png")
        shown = self.render("pak256_rail_depot")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.read(folder, "pak256_rail_depot.png"), before)
        self.assertIn(ami_way.DEPOT_RENDER, shown)
        self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ami_way.DEPOT_RENDER)))

    def test_pier_pictures_are_levelled_before_they_go_under_the_floor(self):
        self.thing("pak256_road_elev_x", {"kind": "road_elevated", "pier": {"base": "b"}})
        levelled = []

        def level(stage, mask=None, level=None, outside=None):
            levelled.append(os.path.basename(stage))

        with mock.patch.object(ami_way, "level_sheet", level), mock.patch.object(ami_way, "compose_piers", lambda *a: None), \
                mock.patch.object(ami_way, "ami_dat_text", lambda *a: ""):
            self.render("pak256_road_elev_x")
        self.assertEqual(levelled[1:], ["pak256_road_elev_x_pier.png", "pak256_road_elev_x_legs.png"])

    def test_crossing_copies_ways_and_stamp_and_has_no_icons(self):
        folder = self.thing("pak256_crossing_x", {"kind": "crossing", "ways": ["../a", "../b"]})
        for name in ("a", "b"):
            self.thing(name, {"kind": "road"}, png=name.encode())
        ways = [(n, os.path.join(self.tmp, "infra", n), {}) for n in ("a", "b")]
        with mock.patch.object(ami_way, "way_files", lambda path, spec: ways):
            self.render("pak256_crossing_x", stamp=True)
        src = os.path.join(self.out("pak256_crossing_x"), "src256")
        self.assertEqual((self.read(src, "a.png"), self.read(src, "b.png")), (b"a", b"b"))  # AMI は道のシートを下地に写す
        self.assertEqual(self.read(folder, "pak256_crossing_x.png"), b"new")  # アイコンは作らない
        self.assertEqual(self.read(folder, "pak256_crossing_x.road_cells.txt"), b"cells")
        self.assertEqual([c[0] for c in self.calls], ["blender"])

    def test_missing_sheet_stops_without_touching_the_old_one(self):
        folder = self.thing("pak256_road_x", {"kind": "road"})
        with self.assertRaises(SystemExit):
            self.render("pak256_road_x", sheet=False)
        self.assertEqual(self.read(folder, "pak256_road_x.png"), b"old")
        self.assertEqual([c[0] for c in self.calls], ["blender"])


@unittest.skipUnless(Image, "Pillow が無い")
class RailLevelerTest(IconFixture):
    """床の上の線路の灰色をそろえる範囲（rail_leveler と、セルの表。#954）。"""

    def leveler_args(self, kind, name, dat="", ground_dat=""):
        """rail_leveler の関数をかけて、level_track_in に渡る地上の絵の色とセルを返す。"""
        stream = io.BytesIO()
        Image.new("RGB", (4, 4), (1, 2, 3)).save(stream, "PNG")
        self.thing("pak256_rail", {"kind": "track"}, png=stream.getvalue(), dat=ground_dat)
        self.thing(name, {"kind": kind}, dat=dat)
        with mock.patch.object(ami_way_hooks, "level_track_in", return_value="out") as level:
            self.assertEqual(ami_way.rail_leveler(name, {"kind": kind}, self.sheet)("rgb"), "out")
        rgb, ground, cells = level.call_args[0]
        self.assertEqual((rgb, tuple(ground[0, 0])), ("rgb", (1, 2, 3)))
        return cells

    def test_elevated(self):
        self.assertEqual(self.leveler_args("elevated", "pak256_rail_elev"), ami_way_hooks.ELEVATED_CELLS)

    def test_bridge(self):
        self.assertEqual(self.leveler_args("bridge", "pak256_rail_bridge"), ami_way_hooks.BRIDGE_CELLS)

    def test_tunnel_reads_the_cells_from_both_dats(self):
        faces = list(ami_way_hooks.MOUTH_FACES.items())
        dat = "".join(f"backimage[{face}][{s}]=a.{s}.{i},0,0\n" for i, (face, _) in enumerate(faces) for s in (0, 1))
        ground_dat = "".join(f"image[{direction}][0]=b.2.{i},0,0\n" for i, (_, (direction, _, _)) in enumerate(faces))
        self.assertEqual(self.leveler_args("tunnel", "pak256_rail_tunnel", dat, ground_dat),
                         [((s, i), (2, i)) for i in range(len(faces)) for s in (0, 1)])

    def test_cell_tables_match_the_committed_dats(self):
        """高架・橋の dat が指すセルと、地上の線路の dat の同じ形のセルが、表の組になっている。"""
        def cells(name):
            with open(os.path.splitext(ami_way.specs()[name])[0].removesuffix("way") + name + ".dat", encoding="utf-8") as f:
                found = re.findall(r"^(\w+(?:\[[^\]]*\])+)=\S+?\.(\d+)\.(\d+)(?:,|$)", f.read(), re.M)
            return {key: (int(row), int(col)) for key, row, col in found}

        for way in ("pak256_rail", "pak256_narrow_rail", "pak256_wide_rail"):
            ground, elevated, bridge = cells(way), cells(way + "_elev"), cells(way + "_bridge")
            pairs = [(cell, ground[key]) for key, cell in elevated.items() if not key.startswith("front")]
            self.assertEqual(len(pairs), 76, way)
            self.assertEqual([p for p in pairs if p not in ami_way_hooks.ELEVATED_CELLS], [], way)
            ramps = {cell for key, cell in ground.items() if key.startswith("imageup")}
            back = dict(ami_way_hooks.BRIDGE_CELLS)
            checked = 0
            for key, cell in bridge.items():
                m = re.match(r"back(image|start2?|ramp2?)\[(\w+)\]\[(\d)\]$", key)
                if not m:
                    continue
                kind, direction, season = m.groups()
                checked += 1
                if kind.startswith("ramp"):
                    self.assertIn(back.get(cell), ramps, (way, key))
                else:
                    axis = "ns" if direction in ("ns", "n", "s") else "ew"
                    self.assertEqual(back.get(cell), ground[f"image[{axis}][{season}]"], (way, key))
            self.assertEqual(checked, 36, way)


class SheetTest(unittest.TestCase):
    def test_icons_log_is_checked(self):
        """icons.py が書いた行が無いか、読むシートが無くて飛ばした行があれば止める。"""
        ami_way.check_icons_log("[icon] x: y\n[icon] wrote pak256_d.png\n", "pak256_d", "log")
        for bad in ("", "[icon] wrote pak256_other.png\n",
                    "[icon] wrote pak256_d.png\n[icon] 読むシートが無いので 1 物を飛ばした\n"):
            with self.assertRaises(SystemExit):
                ami_way.check_icons_log(bad, "pak256_d", "log")


class PierTest(unittest.TestCase):
    """高架の道の絵の下に描き込む橋脚（#480）。"""

    DECK = ("image[ns][0]=d.0.2,-128,-64\nimage[ew][0]=d.0.3,-128,-64\nimage[ne][0]=d.2.2,-128,-64\n"
            "image[sw][1]=d.4.0,-128,-64\nimageup[3][0]=d.1.2,-128,-64\nimageup2[6][0]=d.1.8,-128,-64\n")
    PIER = ("image[ns][0]=p.0.2\nimage[ew][0]=p.0.3\nimage[ne][0]=p.2.2\nimage[sw][0]=p.2.0\n"
            "imageup[3][0]=p.1.2\nimageup2[6][0]=p.1.8\n")

    def test_plan_takes_the_same_key_and_the_leg_axis(self):
        plan = ami_way_hooks.pier_plan(self.DECK, self.PIER)
        self.assertEqual(plan, {(0, 2): ((0, 2), "ns"), (0, 3): ((0, 3), "ew"), (2, 2): ((2, 2), None),
                                (4, 0): ((2, 0), None),  # 雪の絵は夏の橋脚
                                (1, 2): ((1, 2), "ns"), (1, 8): ((1, 8), "ew")})

    def test_plan_stops_on_missing_or_conflicting_cells(self):
        for deck, pier in (("image[nse][0]=d.0.1\n", self.PIER), ("", self.PIER),
                           ("image[ns][0]=d.0.1\nimage[ne][0]=d.0.1\n", self.PIER)):
            with self.assertRaises(ValueError):
                ami_way_hooks.pier_plan(deck, pier)

    def test_floating_pier_drops_only_what_ends_above_the_foot(self):
        column = {(10, y) for y in range(20, 60)}  # 足元は y=59
        cap = {(10, 19), (11, 18)}  # 柱につながる梁
        strip = {(40, y) for y in (30, 31)} | {(41, 32)}  # 桁の横に浮く梁の端
        side = {(60, 58), (61, 58)}  # 足元の高さに届く基礎の端
        self.assertEqual(ami_way_hooks.floating_pier(column | cap | strip | side), strip)
        self.assertEqual(ami_way_hooks.floating_pier(set()), set())

    def test_corner_tips_keep_what_a_neighbor_would_leave_open(self):
        edge = {(x, y) for x in range(200, 252) for y in range(100, 160)}  # 曲がり sw。縦の縁は x=251
        mirror = {(511 - x, y) for x, y in edge}  # 曲がり ne。縦の縁は x=260
        edge |= {(253, 136)}  # 縁の先でも曲がりが塗る所は残す。短い列は縁にしない
        tip = {(x, 200) for x in range(370, 384)}  # 直線の東の端
        west = {(x, 200) for x in range(128, 136)}  # 直線の西の端
        under = lambda pixels, dx, dy: {(x + dx, y + dy) for x, y in pixels}  # 曲がりの升から見た位置
        # (383, 210) は次の直線が塗らない。(382, 200) は行き止まり w が塗らない。どちらも残す
        ew = tip | west | {(383, 210)} | under(tip, -128, -64) | under(west, 128, 64)
        pictures = {("image", "sw", 0): edge, ("image", "ne", 0): mirror, ("image", "ew", 0): ew,
                    ("image", "ns", 0): set(), ("image", "w", 0): under(tip, -128, -64) - {(254, 136)},
                    ("image", "e", 0): under(west, 128, 64)}
        pictures.update({(kind, ribi, 1): v for (kind, ribi, _), v in list(pictures.items())})
        pictures[("image", "w", 1)] = set()  # 雪の行き止まりが何も塗らなければ、雪の東の端は切らない
        tips = ami_way_hooks.corner_tips(pictures)
        ew_east, ew_west = {(380, 200), (383, 200)}, {(x, 200) for x in range(128, 132)}
        self.assertEqual(tips[("ew", 0)], ew_east | ew_west)
        self.assertEqual(tips[("ew", 1)], ew_west)
        self.assertEqual(tips[("ns", 0)], set())
        # 直線 ns は曲がりの南（-128,+64）と北（+128,-64）。次の升は曲がりと同じ向き s・n を持つ絵
        ns = tip | west | under(tip, -128, 64) | under(west, 128, -64)
        pictures.update({("image", "ew", 0): set(), ("image", "w", 0): set(), ("image", "e", 0): set(),
                         ("image", "ns", 0): ns, ("image", "s", 0): under(tip, -128, 64),
                         ("image", "n", 0): under(west, 128, -64)})
        self.assertEqual(ami_way_hooks.corner_tips(pictures)[("ns", 0)],
                         {(x, 200) for x in range(380, 384)} | ew_west)
        with self.assertRaises(ValueError):
            ami_way_hooks.corner_tips({("image", "ew", 0): ew})

    def test_leg_shifts_go_far_then_near(self):
        for axis in ("ns", "ew"):
            (x0, y0), (x1, y1) = ami_way_hooks.leg_shifts(axis, 5.28)
            self.assertLess(y0, y1)  # 奥を先に貼る
        # 線を横切る向き。東西の線は南が画面の左下、南北の線は右下
        self.assertEqual(ami_way_hooks.leg_shifts("ew", 5.28), [(26, -13), (-26, 13)])
        self.assertEqual(ami_way_hooks.leg_shifts("ns", 5.28), [(-26, -13), (26, 13)])

    def test_leg_unders_step_back_along_the_line(self):
        # 奥の向き（東西の線は左上、南北の線は右上）へ 1 段。最後が元の位置
        self.assertEqual(ami_way_hooks.leg_unders("ew"), [(-2, -1), (0, 0)])
        self.assertEqual(ami_way_hooks.leg_unders("ns"), [(2, -1), (0, 0)])

    def test_ground_foot_keeps_the_top_and_records_the_call(self):
        at_ground, hits = ami_way_hooks.ground_foot(lambda: (3.0, -0.5))
        self.assertEqual(hits, [])  # 呼ばれないうちは当たりが無い
        self.assertEqual(at_ground(), (3.0, 0.0))
        self.assertEqual(hits, [True])

    def test_leg_axis_of_every_straight_and_slope(self):
        self.assertEqual({axis: sorted(keys) for axis, keys in ami_way_hooks.PIER_AXES.items()}, {
            "ns": sorted(["image[ns]", "imageup[3]", "imageup[12]", "imageup2[3]", "imageup2[12]"]),
            "ew": sorted(["image[ew]", "imageup[6]", "imageup[9]", "imageup2[6]", "imageup2[9]"])})

    def test_bad_pier_stops(self):
        base = {"kind": "elevated", "drop": 4, "pier_box": [2.4, 1.6], "base": "ami_x",
                "dat": {"intro_year": 1900, "topspeed": 1, "cost": 1, "maintenance": 1}}
        for pier in ({"base": "ami_x"}, {"base": 1, "offset": 5}, {"base": "ami_x", "offset": True}, "ami_x"):
            with self.assertRaises(SystemExit):
                with tempfile.TemporaryDirectory() as folder:
                    path = os.path.join(folder, "way.json")
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(dict(base, pier=pier), f)
                    ami_way.load_spec(path)


@unittest.skipUnless(Image, "Pillow が無い")
class ComposePierTest(unittest.TestCase):
    def test_straight_pastes_two_legs_from_the_legs_sheet(self):
        size, clear = ami_way.CELL_SIZE, (231, 255, 255)
        with tempfile.TemporaryDirectory() as folder:
            def sheet(path, box, color, width=1):
                im = Image.new("RGB", (size * width, size), clear)
                im.paste(color, box)
                im.save(path)
                return path

            with open(os.path.join(folder, "pak256_x.dat"), "w", encoding="utf-8") as f:
                f.write("image[ew][0]=pak256_x.0.0,-128,-64\n")
            deck = sheet(os.path.join(folder, "deck.png"), (0, 0, 1, 1), (10, 10, 10))
            sheet(os.path.join(folder, "pak256_x_pier.png"), (size + 250, 100, size + 260, 110), (200, 0, 0), 2)
            legs = sheet(os.path.join(folder, "pak256_x_legs.png"), (size + 250, 100, size + 260, 110), (0, 200, 0), 2)
            with Image.open(legs) as im:
                marked = im.copy()
            marked.putpixel((size + 250, 100), (0, 0, 200))  # 柱の左上の 1px に印（貼る順番を見る）
            marked.save(legs)
            ami_way.compose_piers(deck, "pak256_x", {"pier": {"base": "ami_x", "offset": 5.28}},
                                  {"pak256_x": os.path.join(folder, "way.json")}, folder, "image[ew][0]=p.0.1\n")
            with Image.open(deck) as out:
                for x, y in ((255 + 26, 105 - 13 + 64), (255 - 26, 105 + 13 + 64)):
                    self.assertEqual(out.getpixel((x, y)), (0, 200, 0))
                self.assertEqual(out.getpixel((255, 105 + 64)), clear)  # 中央には立たない
                # 東西の線の柱は左上へ 2px・1px ずらした 1 枚を下に重ねる（#499）。印は下の 1 枚と、上に貼る元の位置の両方
                for x, y in ((250 + 26 - 2, 100 - 13 + 64 - 1), (250 + 26, 100 - 13 + 64)):
                    self.assertEqual(out.getpixel((x, y)), (0, 0, 200))

    def test_elevated_trims_the_back_image_only_and_drops_floating_pier(self):
        size, clear, grey = ami_way.CELL_SIZE, (231, 255, 255), (10, 10, 10)
        with tempfile.TemporaryDirectory() as folder:
            def sheet(path, cols, rows, boxes, color):
                im = Image.new("RGB", (size * cols, size * rows), clear)
                for col, row, (x0, y0, x1, y1) in boxes:
                    im.paste(color, (col * size + x0, row * size + y0, col * size + x1, row * size + y1))
                im.save(path)
                return path

            with open(os.path.join(folder, "pak256_x.dat"), "w", encoding="utf-8") as f:
                f.write("image[ew][0]=pak256_x.0.0,-128,-64\nfrontimage[ew][0]=pak256_x.1.0,-128,-64\n"
                        "image[sw][0]=pak256_x.0.1,-128,-64\nimage[ne][0]=pak256_x.0.2,-128,-64\n"
                        "image[ns][0]=pak256_x.0.3,-128,-64\n")
            tip = (370, 200, 384, 201)
            deck = sheet(os.path.join(folder, "deck.png"), 4, 2,
                         [(0, 0, tip), (0, 0, (242, 136, 256, 137)), (0, 1, tip),
                          (1, 0, (200, 100, 252, 160)), (2, 0, (260, 100, 312, 160))], grey)
            # 曲がり sw の柱: 足元まで届く柱と、床の下に浮く塊
            sheet(os.path.join(folder, "pak256_x_pier.png"), 4, 1,
                  [(0, 0, (100, 200, 101, 300)), (0, 0, (400, 100, 404, 104))], (200, 0, 0))
            sheet(os.path.join(folder, "pak256_x_legs.png"), 4, 1, [], (0, 200, 0))
            ami_way.compose_piers(deck, "pak256_x", {"kind": "elevated", "pier": {"base": "ami_x", "offset": 5}},
                                  {"pak256_x": os.path.join(folder, "way.json")}, folder,
                                  "image[ew][0]=p.0.1\nimage[sw][0]=p.0.0\nimage[ne][0]=p.0.2\nimage[ns][0]=p.0.3\n")
            with Image.open(deck) as out:
                drop = ami_way_hooks.PIER_DROP
                self.assertEqual(out.getpixel((381, 200)), clear)  # 後ろの絵の角の先を切る
                self.assertEqual(out.getpixel((375, 200)), grey)
                self.assertEqual(out.getpixel((381, size + 200)), grey)  # 手前の絵は切らない
                self.assertEqual(out.getpixel((size + 401, 101 + drop)), clear)  # 浮いた塊
                self.assertEqual(out.getpixel((size + 100, 250 + drop)), (200, 0, 0))  # 柱は残す

    def test_pier_goes_under_the_deck(self):
        size, clear = ami_way.CELL_SIZE, (231, 255, 255)
        with tempfile.TemporaryDirectory() as folder:
            def sheet(path, box, color):
                im = Image.new("RGB", (size, size), clear)
                im.paste(color, box)
                im.save(path)
                return path

            with open(os.path.join(folder, "pak256_x.dat"), "w", encoding="utf-8") as f:
                f.write("image[ne][0]=pak256_x.0.0,-128,-64\n")
            deck = sheet(os.path.join(folder, "deck.png"), (0, 100, size, 200), (10, 10, 10))
            sheet(os.path.join(folder, "pak256_x_pier.png"), (200, 100, 210, 300), (200, 0, 0))
            sheet(os.path.join(folder, "pak256_x_legs.png"), (0, 0, 1, 1), (0, 200, 0))
            ami_way.compose_piers(deck, "pak256_x", {"pier": {"base": "ami_x", "offset": 5}},
                                  {"pak256_x": os.path.join(folder, "way.json")}, folder, "image[ne][0]=p.0.0\n")
            with Image.open(deck) as out:
                drop = ami_way_hooks.PIER_DROP
                self.assertEqual(out.getpixel((205, 150)), (10, 10, 10))  # 床が手前
                self.assertEqual(out.getpixel((205, 299 + drop)), (200, 0, 0))  # 下げて貼る
                self.assertEqual(out.getpixel((0, 0)), clear)

    def test_road_diagonal_pier_has_no_bright_line_under_the_deck(self):
        """道路の高架の斜めで、床のすぐ下にのぞく梁の上の面が、梁の端の面より明るい線にならない（#1000）。"""
        path = os.path.join(ami_way.ROOT, "infra", "road", "pak256_road_elev", "pak256_road_elev.png")
        size = ami_way.CELL_SIZE
        with Image.open(path) as im:
            sheet = im.convert("RGB")
        for row in (2, 10):  # 夏・雪
            for col, y in ((1, 257), (3, 321)):  # diagonal[nw]・[se] と、床の下の最初の行
                for x in range(251, 261):
                    top, face = (sum(sheet.getpixel((col * size + x, row * size + v))) / 3 for v in (y, y + 2))
                    self.assertLess(abs(top - face), 24, (row, col, x))
                    for v in (y, y + 2):  # 比べる 2 点が、どちらも絵の上にある（空の所では通らない）
                        self.assertNotEqual(sheet.getpixel((col * size + x, row * size + v)), (231, 255, 255), (row, col, x, v))


class InfraBuildTest(unittest.TestCase):
    """自前のインフラも build/pak/ に組み、配布の zip の材料に入る。"""

    def test_infra_is_built_into_pak_folder(self):
        with mock.patch.object(build, "makeobj") as makeobj, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(build, "stage", side_effect=lambda d, *a: (d, "/".join(a))) as stage:
            build.build_all()
        infra = [call.args for call in stage.call_args_list if len(call.args) > 1]
        self.assertTrue(infra)
        self.assertEqual({args[1:] for args in infra}, {(build.INFRA, build.INFRA_DAT_OUT)})
        for args in infra:  # 写した先を、そのまま makeobj に渡す（pak の置き場は既定の build/pak/）
            self.assertIn(mock.call(args[0], "/".join(args[1:])), makeobj.call_args_list)

    def test_build_main_builds_objects_and_infra(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(build, "DAT_OUT", os.path.join(tmp, "dat")), \
                mock.patch.object(build, "PAK_OUT", os.path.join(tmp, "pak")), \
                mock.patch.object(build, "INFRA_DAT_OUT", os.path.join(tmp, "dat_infra")), \
                mock.patch.object(build, "makeobj") as makeobj, \
                mock.patch.object(build, "stage", side_effect=lambda d, *a: (d, d)), \
                mock.patch.object(sys, "argv", ["build.py"]):
            build.main()
        built = [call.args[0] for call in makeobj.call_args_list]
        self.assertEqual(sorted(built), sorted(build.object_dirs() + build.object_dirs(build.INFRA)))


class BridgeFrontTest(unittest.TestCase):
    TEXT = "\n".join([
        "backimage[ns][0]=a.0.2,-128,-64",
        "frontimage[ns][0]=a.0.9,-128,-64",
        "backimage[ns][1]=a.1.2,-128,-64",
        "frontimage[ns][1]=a.0.9,-128,-64",
        "backpillar[s][0]=a.2.0,-128,-64",
        "frontpillar[s][0]=a.0.9,-128,-64",
        "backpillar[s][1]=a.2.1,-128,-64",
        "frontpillar[s][1]=a.0.9,-128,-64",
        "backstart[n][0]=a.3.3,-128,-64",
        "frontstart[n][0]=a.0.9,-128,-64",
        "backramp[n][1]=a.1.5,-128,-64",
        "frontramp[n][1]=a.0.9,-128,-64",
        "frontimage2[ns][0]=a.0.9,-128,-64",
    ])

    def test_front_goes_to_front_rows_and_snow_back_shifts(self):
        out = ami_way_hooks.bridge_front(self.TEXT).splitlines()
        self.assertIn("frontimage[ns][0]=a.4.2,-128,-64", out)
        self.assertIn("backimage[ns][1]=a.5.2,-128,-64", out)
        self.assertIn("frontimage[ns][1]=a.9.2,-128,-64", out)
        self.assertIn("backpillar[s][1]=a.2.1,-128,-64", out)
        self.assertIn("frontpillar[s][1]=a.0.9,-128,-64", out)
        self.assertIn("frontstart[n][0]=a.7.3,-128,-64", out)
        self.assertIn("backramp[n][1]=a.5.5,-128,-64", out)
        self.assertIn("frontramp[n][1]=a.9.5,-128,-64", out)
        self.assertIn("frontimage2[ns][0]=a.0.9,-128,-64", out)

    def test_no_backimage2_is_added(self):
        out = ami_way_hooks.bridge_front(self.TEXT)
        self.assertNotIn("backimage2", out)
        self.assertNotIn("backpillar2", out)

    def test_without_backimage_is_error(self):
        with self.assertRaises(ValueError):
            ami_way_hooks.bridge_front("frontimage[ns][0]=a.0.9,-128,-64")

    def test_canal_bridge_columns_are_in_front(self):
        """運河の橋の柱は升の両端に毎升立つので、下をくぐる車両より手前に描かせる（#1276）。直線の手前の絵は空のセル（#1308）"""
        fronts = "".join(f"frontimage[{d}][{n}]=a.{n * 8 + 4}.2,-128,-64\n" for d in ("ns", "ew") for n in (0, 1))
        text = "obj=bridge\npillar_distance=1\n" + fronts + "frontramp[n][0]=a.5.0,-128,-64\n"
        out = ami_way_hooks.canal_deck_dat(text, "canal_bridge")
        self.assertIn("\npillar_distance=1\npillar_asymmetric=1\n", out)
        self.assertEqual(out.count("=a.0.9,-128,-64"), 4)
        self.assertIn("frontramp[n][0]=a.5.0,", out)
        self.assertEqual(ami_way_hooks.canal_deck_dat(text, "road_bridge"), text)
        with self.assertRaises(ValueError):
            ami_way_hooks.canal_deck_dat("obj=bridge\n", "canal_bridge")
        with open(os.path.join(ami_way.INFRA, "canal", "pak256_canal_bridge", "pak256_canal_bridge.dat"), encoding="utf-8") as f:
            dat = f.read()
        self.assertIn("\npillar_distance=1\npillar_asymmetric=1\n", dat)
        self.assertEqual(len(re.findall(r"(?m)^frontimage\[(?:ns|ew)\]\[\d\]=pak256_canal_bridge\.0\.9,", dat)), 4)

    def test_canal_deck_dat_drops_only_straight_and_end_fronts(self):
        """高架の運河の dat の加工は、直線と行き止まりの手前の行だけを消し、ほかの行はそのまま残す（#1308）"""
        gone = "".join(f"frontimage[{d}][{n}]=a.{n * 8 + 4}.{i},-128,-64\n"
                       for n in (0, 1) for i, d in enumerate(("ns", "ew", "n", "s", "e", "w")))
        kept = ("obj=way\nimage[ns][0]=a.0.0,-128,-64\nfrontimage[-][0]=a.4.9,-128,-64\nfrontimage[sw][0]=a.5.0,-128,-64\n"
                "frontimageup[12][0]=a.6.0,-128,-64\nfrontdiagonal[sw][0]=a.7.0,-128,-64\n")
        self.assertEqual(ami_way_hooks.canal_deck_dat(kept + gone, "canal_elevated"), kept)

    def test_canal_elevated_has_no_front_on_wharf_tiles(self):
        """船着き場を置ける直線と行き止まりは、手前の欄干が板の上に重ならないように、手前の絵を持たない（#1308）"""
        with open(os.path.join(ami_way.INFRA, "canal", "pak256_canal_elev", "pak256_canal_elev.dat"), encoding="utf-8") as f:
            dat = f.read()
        self.assertNotRegex(dat, r"(?m)^frontimage\[(?:ns|ew|n|s|e|w)\]\[")
        self.assertRegex(dat, r"(?m)^frontdiagonal\[sw\]\[0\]=")
        self.assertRegex(dat, r"(?m)^frontimageup\[12\]\[0\]=")
        self.assertRegex(dat, r"(?m)^frontimage\[sw\]\[0\]=")
        with self.assertRaises(ValueError):
            ami_way_hooks.canal_deck_dat("obj=way\n", "canal_elevated")

    def test_canal_deck_matches_the_elevated_canal(self):
        """運河の橋の水槽の下面と側面は、高架の運河の桁（橋脚の寸法の元）と同じ。境の升で段差を作らない（#1276 #1313）"""
        spec = ami_way.load_spec(ami_way.specs()["pak256_canal_elev"])
        dims = spec["dims"]
        with open(os.path.join(ami_way.HERE, "ami_way_canal_deck.py"), encoding="utf-8") as f:
            text = f.read()
        for line in (f"SOFFIT = -{dims['elevated.base_h'] + dims['elevated.body_d']}", f"BODY = {dims['pier.cap_across'] / 2}",
                     f"LEG_U = ({round(spec['pier']['offset'] - spec['pier_box'][0] / 2, 2)}, {round(spec['pier']['offset'] + spec['pier_box'][0] / 2, 2)})",
                     f"LEG_ALONG = {dims['pier.along']}"):
            self.assertRegex(text, "(?m)^" + re.escape(line) + r"\s+#")


class CloseDiagonalTest(unittest.TestCase):
    """架線の近い斜めの絵（#1417）。無いと本体が、近い斜めの 2 本が通る 4 方向の升に十字の架線を描く。"""

    def test_dat_lines(self):
        text = "".join(f"{side}diagonal[{r}]=w.{row}.{i},-128,-64\n" for side, row in (("back", 2), ("front", 6))
                       for i, r in enumerate(("sw", "nw", "ne", "se")))
        out = ami_way_hooks.close_diagonal_dat(text, "w")
        self.assertTrue(out.startswith(text))
        self.assertEqual(out[len(text):].split(), [f"backdiagonal[close1]=w.8.0,-128,-64", "backdiagonal[close2]=w.8.1,-128,-64",
                                                   "frontdiagonal[close1]=w.8.2,-128,-64", "frontdiagonal[close2]=w.8.3,-128,-64"])
        with self.assertRaises(ValueError):
            ami_way_hooks.close_diagonal_dat("obj=way-object\n", "w")

    @unittest.skipIf(Image is None, "Pillow が無い")
    def test_sheet_overlays_the_facing_pair(self):
        import numpy as np
        clear, size = (231, 255, 255), 4
        cells = {(side, key): (row, col) for side, row in (("back", 0), ("front", 1))
                 for col, key in enumerate(("sw", "nw", "ne", "se"))}
        rgb = np.full((2 * size, 4 * size, 3), clear, np.uint8)
        for (row, col) in cells.values():  # セルごとに違う画素を 1 つ
            rgb[row * size + col, col * size + row] = (10 + row, 20 + col, 30)
        out = ami_way_hooks.close_diagonal_sheet(rgb, cells, size, clear)
        self.assertEqual(out.shape, ((ami_way_hooks.CLOSE_ROW + 1) * size, 4 * size, 3))
        self.assertTrue((out[:2 * size] == rgb).all())
        for column, (row, first, second) in enumerate(((0, 1, 3), (0, 2, 0), (1, 1, 3), (1, 2, 0))):
            cell = out[ami_way_hooks.CLOSE_ROW * size:, column * size:(column + 1) * size]
            drawn = {tuple(map(int, v)) for v in cell[(cell != clear).any(axis=2)]}
            self.assertEqual(drawn, {(10 + row, 20 + first, 30), (10 + row, 20 + second, 30)})
        self.assertTrue((ami_way_hooks.close_diagonal_sheet(out, cells, size, clear) == out).all())

    @unittest.skipIf(Image is None, "Pillow が無い")
    def test_committed_catenaries_match_their_diagonals(self):
        """コミットした架線の dat とシートが、組み合わせの結果と一致する。"""
        import numpy as np
        for folder, name in (("tram", "pak256_tram_catenary"), ("rail", "pak256_rail_catenary"),
                             ("narrow", "pak256_narrow_catenary"), ("wide", "pak256_wide_catenary")):
            base = os.path.join(ami_way.INFRA, folder, name, name)
            for column, ref in enumerate(f"{side}diagonal[{key}]" for side in ("back", "front") for key in ("close1", "close2")):
                self.assertEqual(ami_way.dat_cell(base + ".dat", ref), (ami_way_hooks.CLOSE_ROW, column), (name, ref))
            cells = {(side, key): ami_way.dat_cell(base + ".dat", f"{side}diagonal[{key}]")
                     for side in ("back", "front") for key in ("sw", "nw", "ne", "se")}
            with Image.open(base + ".png") as im:
                rgb = np.asarray(im.convert("RGB"))
            self.assertTrue((ami_way_hooks.close_diagonal_sheet(rgb, cells, ami_way.CELL_SIZE) == rgb).all(), name)

    @unittest.skipIf(Image is None, "Pillow が無い")
    def test_gauge_catenaries_share_the_rail_catenary(self):
        """狭軌・広軌の架線（#1546）は、道の種類と値段のほかは標準軌の架線と同じ指定で、絵もアイコンとカーソルのコマのほかは同じ。"""
        import numpy as np
        rail = os.path.join(ami_way.INFRA, "rail", "pak256_rail_catenary")
        with open(os.path.join(rail, "way.json"), encoding="utf-8") as f:
            base = json.load(f)
        with Image.open(os.path.join(rail, "pak256_rail_catenary.png")) as im:
            expected = np.array(im.convert("RGB"))
        size = ami_way.CELL_SIZE
        for gauge, waytype, money in (("narrow", "narrowgauge_track", (1000, 40)), ("wide", "maglev_track", (2250, 90))):
            name = f"pak256_{gauge}_catenary"
            folder = os.path.join(ami_way.INFRA, gauge, name)
            with open(os.path.join(folder, "way.json"), encoding="utf-8") as f:
                spec = json.load(f)
            self.assertEqual(spec["dat"].pop("waytype"), waytype)
            self.assertEqual((spec["dat"]["cost"], spec["dat"]["maintenance"]), money, name)
            for key in ("cost", "maintenance"):
                spec["dat"][key] = base["dat"][key]
            self.assertEqual(spec, base, name)
            with Image.open(os.path.join(folder, name + ".png")) as im:
                got = np.array(im.convert("RGB"))
            self.assertEqual(got.shape, expected.shape, name)
            want = expected.copy()
            want[:size, :2 * size] = got[:size, :2 * size]  # 0 行目の 0・1 列はアイコンとカーソル（道の種類で地の色が違う）
            differs = sorted({(int(y) // size, int(x) // size) for y, x in zip(*np.nonzero((got != want).any(axis=2)))})
            self.assertEqual(differs, [], f"{name}: 標準軌の架線と違うコマ（行, 列）")


class WithThreadsTest(unittest.TestCase):
    """Blender の直後に --threads を足す（#798）。引数の残りは順番もそのまま。"""

    def test_threads_follow_the_executable(self):
        cmd = ["blender", "-b", "--factory-startup", "--python", "x.py", "--", "name"]
        self.assertEqual(ami_way.with_threads(cmd, 1), ["blender", "--threads", "1", *cmd[1:]])
        self.assertEqual(ami_way.with_threads(cmd, 4)[1:3], ["--threads", "6"])
        self.assertEqual(cmd[0], "blender")  # 渡した物は変えない


class OwnOfLayersTest(unittest.TestCase):
    """AMI #1314 の差し替え。写した持ち分マスクは make_sheet の前に消す（残ると、壁の上の部分が透明になる）。"""

    def scope(self, work, output="_full.png"):
        def render_layers(name, *args):
            with open(os.path.join(work, name + "_own.png"), "w", encoding="utf-8") as f:
                f.write("own")
            return os.path.join(work, name + output), None

        return {"render_layers": render_layers, "make_sheet": lambda: os.listdir(work)}

    def test_copy_is_readable_and_removed_before_make_sheet(self):
        with tempfile.TemporaryDirectory() as work:
            scope = self.scope(work)
            check = ami_way_hooks.own_of_layers(scope)
            path = scope["render_layers"]("a")[0]
            self.assertTrue(os.path.exists(path[:-4] + "_own.png"))
            self.assertNotIn("a_full_own.png", scope["make_sheet"]())
            check()

    def test_stops_when_never_hit(self):
        with tempfile.TemporaryDirectory() as work:
            scope = self.scope(work, ".png")
            check = ami_way_hooks.own_of_layers(scope)
            scope["render_layers"]("a")
            self.assertRaises(SystemExit, check)

    def test_stops_when_the_mask_already_exists(self):
        with tempfile.TemporaryDirectory() as work:
            scope = self.scope(work)
            ami_way_hooks.own_of_layers(scope)
            open(os.path.join(work, "a_full_own.png"), "w").close()
            self.assertRaises(SystemExit, scope["render_layers"], "a")


if __name__ == "__main__":
    unittest.main()
