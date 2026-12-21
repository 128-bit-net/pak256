"""tools/blender/device.py（Blender の描画の装置 GPU・CPU の選び方。#794）の検査。Blender も GPU も無しで流す。MIT License。"""
import os
import subprocess
import sys
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "blender"))
import device  # noqa: E402

ENV = device.ENV


def quiet(line):
    pass


class ModeTest(unittest.TestCase):
    def test_default_is_auto(self):
        self.assertEqual(device.mode({}), "auto")
        self.assertEqual(device.mode({ENV: ""}), "auto")

    def test_values_are_read_without_case_or_spaces(self):
        for value in ("auto", "gpu", "cpu"):
            self.assertEqual(device.mode({ENV: f" {value.upper()} "}), value)

    def test_unknown_value_stops(self):
        with self.assertRaises(SystemExit) as stop:
            device.mode({ENV: "cuda"})
        self.assertIn(ENV, str(stop.exception))


class ProbeTest(unittest.TestCase):
    def test_no_driver_tool_means_no_gpu(self):
        self.assertEqual(device.probe_gpu(which=lambda name: None), [])

    def test_names_are_read_from_nvidia_smi(self):
        out = b"GPU 0: NVIDIA GeForce RTX 4070 Ti (UUID: GPU-1234)\nGPU 1: NVIDIA RTX A2000 (UUID: GPU-5678)\n"
        run = mock.Mock(return_value=types.SimpleNamespace(returncode=0, stdout=out))
        self.assertEqual(device.probe_gpu(run=run, which=lambda name: "nvidia-smi"), ["NVIDIA GeForce RTX 4070 Ti", "NVIDIA RTX A2000"])
        self.assertEqual(run.call_args.args[0][1:], ["-L"])

    def test_failure_of_the_tool_means_no_gpu(self):
        bad = mock.Mock(return_value=types.SimpleNamespace(returncode=9, stdout=b"GPU 0: x (UUID: y)"))
        self.assertEqual(device.probe_gpu(run=bad, which=lambda name: "x"), [])
        for error in (OSError("no"), subprocess.TimeoutExpired("x", 1)):
            with self.subTest(error):
                self.assertEqual(device.probe_gpu(run=mock.Mock(side_effect=error), which=lambda name: "x"), [])

    def test_output_without_gpu_lines_means_no_gpu(self):
        run = mock.Mock(return_value=types.SimpleNamespace(returncode=0, stdout=b"No devices found.\n"))
        self.assertEqual(device.probe_gpu(run=run, which=lambda name: "x"), [])


class ChooseTest(unittest.TestCase):
    def test_default_is_the_gpu_when_one_is_found(self):
        self.assertEqual(device.choose({}, probe=lambda: ["RTX"]), ("gpu", "RTX"))

    def test_default_without_a_gpu_is_the_cpu_with_a_notice(self):
        dev, why = device.choose({}, probe=lambda: [])
        self.assertEqual(dev, "cpu")
        self.assertIn("GPU が見つからない", why)

    def test_cpu_is_pinned_without_asking_the_driver(self):
        probe = mock.Mock(return_value=["RTX"])
        self.assertEqual(device.choose({ENV: "cpu"}, probe=probe)[0], "cpu")
        probe.assert_not_called()

    def test_gpu_is_kept_even_when_none_is_found(self):
        # gpu と決めたら CPU に替えない（Blender の側で、OptiX が無ければ止まる）
        self.assertEqual(device.choose({ENV: "gpu"}, probe=lambda: [])[0], "gpu")


class Prefs:
    """bpy.context.preferences.addons["cycles"].preferences の代わり。"""

    def __init__(self, devices, optix_ok=True):
        self.devices, self.optix_ok, self.compute_device_type = devices, optix_ok, None
        self.got = 0

    def get_devices(self):
        self.got += 1


def fake_bpy(prefs):
    addons = {"cycles": types.SimpleNamespace(preferences=prefs)}
    return types.SimpleNamespace(context=types.SimpleNamespace(preferences=types.SimpleNamespace(addons=addons)))


def dev(name, kind):
    return types.SimpleNamespace(name=name, type=kind, use=False)


def scene():
    return types.SimpleNamespace(cycles=types.SimpleNamespace(device="CPU", denoising_use_gpu=False))


class ApplyTest(unittest.TestCase):
    def devices(self):
        return [dev("RTX", "CUDA"), dev("CPU", "CPU"), dev("RTX", "OPTIX")]

    def test_gpu_uses_only_the_optix_device_and_denoises_on_the_gpu(self):
        prefs, sc, said = Prefs(self.devices()), scene(), []
        self.assertEqual(device.apply(sc, {ENV: "gpu"}, fake_bpy(prefs), said.append), "gpu")
        self.assertEqual(prefs.compute_device_type, "OPTIX")
        self.assertEqual([(d.type, d.use) for d in prefs.devices], [("CUDA", False), ("CPU", False), ("OPTIX", True)])
        self.assertEqual((sc.cycles.device, sc.cycles.denoising_use_gpu), ("GPU", True))
        self.assertIn("装置: GPU", said[0])

    def test_cpu_leaves_the_gpu_alone(self):
        prefs, sc, said = Prefs(self.devices()), scene(), []
        self.assertEqual(device.apply(sc, {ENV: "cpu"}, fake_bpy(prefs), said.append), "cpu")
        self.assertEqual((prefs.got, prefs.compute_device_type), (0, None))
        self.assertEqual((sc.cycles.device, sc.cycles.denoising_use_gpu), ("CPU", False))
        self.assertIn("装置: CPU", said[0])

    def test_gpu_without_optix_stops_instead_of_falling_back(self):
        sc = scene()
        with self.assertRaises(RuntimeError) as stop:
            device.apply(sc, {ENV: "gpu"}, fake_bpy(Prefs([dev("CPU", "CPU")])), quiet)
        self.assertIn(ENV, str(stop.exception))
        self.assertEqual(sc.cycles.device, "CPU")

    def test_gpu_stops_when_blender_refuses_optix(self):
        class Refusing(Prefs):
            def __init__(self, devices):
                self.devices = devices

            @property
            def compute_device_type(self):
                return None

            @compute_device_type.setter
            def compute_device_type(self, value):
                raise TypeError("enum not found")

        with self.assertRaises(RuntimeError):
            device.apply(scene(), {ENV: "gpu"}, fake_bpy(Refusing([dev("RTX", "OPTIX")])), quiet)

    def test_auto_without_optix_falls_back_to_the_cpu_with_a_notice(self):
        said = []
        self.assertEqual(device.apply(scene(), {}, fake_bpy(Prefs([dev("CPU", "CPU")])), said.append), "cpu")
        self.assertIn("見つからない", said[0])

    def test_auto_with_optix_is_the_gpu(self):
        self.assertEqual(device.apply(scene(), {}, fake_bpy(Prefs(self.devices())), quiet), "gpu")


if __name__ == "__main__":
    unittest.main()
