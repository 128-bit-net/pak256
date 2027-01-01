"""tools/blender/slots.py（1 本が使う枠をまとめて取る。#783）の検査。Blender も AMI の道具も無しで流す。MIT License。"""
import os
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "blender"))
import slots  # noqa: E402


class Pool:
    """render_slots.SlotPool の代わり（try_acquire は空きが無ければ None）。"""

    def __init__(self, total, used=0):
        self.total, self.used, self.lock = total, used, threading.Lock()
        self.directory = "pool"
        self.sync = None  # 2 本が 1 枠ずつ交互に取る順を作る（鍵が無ければ、必ず半分ずつ持って固まる）

    def try_acquire(self):
        if self.sync:
            try:
                self.sync.wait(0.05)
            except threading.BrokenBarrierError:
                pass
        with self.lock:
            if self.used >= self.total:
                return None
            self.used += 1
        return Slot(self)


class Slot:
    def __init__(self, pool):
        self.pool = pool

    def release(self):
        if self.pool:
            with self.pool.lock:
                self.pool.used -= 1
            self.pool = None


def quiet(line):
    pass


class AcquireTest(unittest.TestCase):
    def test_takes_eight_when_free_and_fewer_when_crowded(self):
        for used, got in ((0, 8), (8, 8), (10, 6), (12, 4)):
            pool, gate = Pool(16, used), Pool(1)
            held = slots.acquire(pool, gate, report=quiet)
            self.assertEqual(len(held), got, used)
            self.assertEqual(gate.used, 0)
            slots.release(held)
            self.assertEqual(pool.used, used)

    def test_small_total(self):
        self.assertEqual(len(slots.acquire(Pool(2), Pool(1), report=quiet)), 2)

    def test_gpu_takes_two_slots(self):
        pool, gate = Pool(16, 0), Pool(1)
        held = slots.acquire(pool, gate, report=quiet, low=slots.GPU_SLOTS, high=slots.GPU_SLOTS)
        self.assertEqual((len(held), pool.used), (2, 2))
        self.assertEqual(slots.threads(len(held)), 3)
        slots.release(held)

    def test_gpu_waits_for_two_free_slots(self):
        pool, gate = Pool(16, used=15), Pool(1)
        calls = []

        def sleep(seconds):
            calls.append(seconds)
            with pool.lock:
                pool.used = 14   # 2 個空く

        held = slots.acquire(pool, gate, sleep=sleep, report=quiet, low=2, high=2)
        self.assertEqual((len(held), len(calls)), (2, 1))

    def test_threads(self):
        self.assertEqual([slots.threads(n) for n in (1, 4, 6, 8)], [1, 6, 9, 12])

    def test_two_waiters_do_not_deadlock(self):
        """空きが 3 個で 2 本が同時に待っても、片方ずつ 4 個を集めて終わる。"""
        pool, gate = Pool(16, used=13), Pool(1)
        done = []

        def run():
            held = slots.acquire(pool, gate, sleep=lambda s: threading.Event().wait(0.005), report=quiet)
            done.append(len(held))
            slots.release(held)

        workers = [threading.Thread(target=run, daemon=True) for _ in range(2)]
        for w in workers:
            w.start()
        threading.Event().wait(0.05)
        self.assertEqual(done, [])  # 足りないうちは待つ
        with pool.lock:
            pool.used -= 1  # ほかの 1 本が終わって 1 個空く
        for w in workers:
            w.join(10)
        self.assertEqual(done, [4, 4])
        self.assertEqual((pool.used, gate.used), (12, 0))

    def test_gate_stops_two_gatherers_from_splitting_the_slots(self):
        """空きが 6 個で、2 本が 1 枠ずつ交互に取る順でも、鍵のおかげで片方が 6 個を取って終わり、もう片方が続く。"""
        pool, gate = Pool(16, used=10), Pool(1)
        pool.sync = threading.Barrier(2)
        done = []

        def run():
            held = slots.acquire(pool, gate, sleep=lambda s: threading.Event().wait(0.005), report=quiet)
            done.append(len(held))
            slots.release(held)

        workers = [threading.Thread(target=run, daemon=True) for _ in range(2)]
        for w in workers:
            w.start()
        for w in workers:
            w.join(10)
        self.assertEqual(done, [6, 6])

    def test_wait_is_reported_once_per_kind(self):
        pool, gate = Pool(16, used=13), Pool(1)
        busy = gate.try_acquire()
        lines, calls = [], []

        def sleep(seconds):
            calls.append(seconds)
            if len(calls) == 3:
                busy.release()  # 鍵が空く。この後は、枠が足りない待ち
            elif len(calls) == 6:
                with pool.lock:
                    pool.used = 8

        held = slots.acquire(pool, gate, sleep=sleep, report=lines.append)
        self.assertEqual(len(held), 8)
        self.assertEqual(len(lines), 2)
        self.assertIn("集めている", lines[0])
        self.assertIn("足りない", lines[1])

    def test_interrupted_wait_returns_every_slot(self):
        pool, gate = Pool(16, used=13), Pool(1)

        def stop(seconds):
            self.assertEqual(pool.used, 16)  # 3 個を持って待っている
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            slots.acquire(pool, gate, sleep=stop, report=quiet)
        self.assertEqual((pool.used, gate.used), (13, 0))


class AcquireGpuTest(unittest.TestCase):
    def test_takes_the_key_and_gives_it_back(self):
        gpu = Pool(1)
        key = slots.acquire_gpu(gpu, report=quiet)
        self.assertEqual(gpu.used, 1)
        self.assertIsNone(gpu.try_acquire())   # 持っている間は、ほかの 1 本が取れない
        key.release()
        self.assertEqual(gpu.used, 0)

    def test_waits_while_another_gpu_render_runs_and_says_so_once(self):
        gpu = Pool(1)
        other = gpu.try_acquire()
        lines, calls = [], []

        def sleep(seconds):
            calls.append(seconds)
            if len(calls) == 3:
                other.release()

        key = slots.acquire_gpu(gpu, sleep=sleep, report=lines.append)
        self.assertEqual((len(calls), len(lines)), (3, 1))
        self.assertIn("GPU", lines[0])
        key.release()


class GpuTurnTest(unittest.TestCase):
    """Blender の中で描く間だけ鍵を持つ部品。"""

    def env(self, tmp):
        return {slots.KEY_ENV: "key", slots.WAIT_ENV: os.path.join(tmp, "w"), slots.POOL_ENV: "ami"}

    def test_holds_the_key_only_inside_and_frees_it_on_errors(self):
        gate = Pool(1)
        with tempfile.TemporaryDirectory() as tmp:
            for error in (None, RuntimeError, KeyboardInterrupt, SystemExit):
                with self.subTest(error):
                    try:
                        with slots.gpu_turn(self.env(tmp), pool=lambda d, e: gate, report=quiet):
                            self.assertEqual(gate.used, 1)
                            if error:
                                raise error
                    except BaseException as e:  # noqa: B036
                        self.assertIs(type(e), error)
                    self.assertEqual(gate.used, 0)

    def test_without_the_variable_nothing_happens(self):
        with slots.gpu_turn({}, pool=lambda d, e: self.fail("鍵を見ない")):
            pass

    def test_render_stops_when_the_key_cannot_be_read(self):
        """鍵の道具が読めないときは、鍵を無しで描かずに止まる。"""
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(sys.modules, {"render_slots": None}):
            with self.assertRaises(ImportError):
                with slots.gpu_turn(dict(self.env(tmp), **{slots.POOL_ENV: tmp}), report=quiet):
                    self.fail("描かない")

    def test_wait_is_written_and_summed(self):
        gate, now = Pool(1), [100.0]
        other = gate.try_acquire()

        def sleep(seconds):
            now[0] += 7
            other.release()

        with tempfile.TemporaryDirectory() as tmp:
            env = self.env(tmp)
            for _ in range(2):
                with slots.gpu_turn(env, pool=lambda d, e: gate, sleep=sleep, report=quiet, clock=lambda: now[0]):
                    now[0] += 50   # 描いている時間は数えない
                other = gate.try_acquire()
            self.assertEqual(slots.waited(env[slots.WAIT_ENV], now[0]), 14)
            self.assertEqual(slots.waited(os.path.join(tmp, "none"), 0), 0)
            with open(env[slots.WAIT_ENV], "w", encoding="ascii") as f:
                f.write("wait 10.000\ngot 1")   # 待っている最中（書きかけの行は読まない）
            self.assertEqual(slots.waited(env[slots.WAIT_ENV], 25.0), 15)

    def test_the_only_render_call_is_inside_the_turn(self):
        """描く呼び出しは common.render の 1 か所だけで、鍵の中にある。足すときは common.render を通す。"""
        root, found = os.path.dirname(HERE), []
        for folder in ("tools", "objects"):
            for path, _, names in os.walk(os.path.join(root, folder)):
                for name in names:
                    if name.endswith(".py") and not name.startswith("test_"):
                        with open(os.path.join(path, name), encoding="utf-8") as f:
                            lines = f.read().split("\n")
                        found += [(name, lines[i - 1].strip()) for i, line in enumerate(lines) if "bpy.ops.render." in line]
        self.assertEqual([n for n, _ in found], ["common.py"])
        self.assertIn("gpu_turn(", found[0][1])


class RunProcessTest(unittest.TestCase):
    """打ち切りの時間に、鍵を待った時間を数えないこと（本物のプロセスで）。"""

    def run_child(self, code, timeout, waitfile, *args):
        sys.path.insert(0, HERE)
        try:
            import render
        finally:
            sys.path.remove(HERE)
        with open(os.devnull, "wb") as out:
            return render.run_process([sys.executable, "-c", code, *args], out, dict(os.environ), timeout, waitfile)

    def test_waiting_is_not_counted(self):
        code = ("import sys, time\n"
                "def mark(w):\n"
                "    with open(sys.argv[1], 'a') as f:\n"
                "        f.write(f'{w} {time.time():.3f}\\n')\n"
                "mark('wait')\ntime.sleep(3)\nmark('got')\n")
        with tempfile.TemporaryDirectory() as tmp:
            wait = os.path.join(tmp, "w")
            self.assertEqual(self.run_child(code, 2, wait, wait), 0)

    def children(self):
        """run_process が起こしたプロセスを覚える。"""
        made, real = [], subprocess.Popen

        def popen(*a, **kw):
            made.append(real(*a, **kw))
            return made[-1]

        return made, mock.patch.object(subprocess, "Popen", popen)

    def test_stops_the_child_after_the_limit_without_waiting(self):
        """止めずに返すと、残った Blender が鍵を持ったまま、次の描画が順番と枠を取る。"""
        made, spy = self.children()
        with tempfile.TemporaryDirectory() as tmp, spy, self.assertRaises(subprocess.TimeoutExpired):
            self.run_child("import time; time.sleep(30)", 0.5, os.path.join(tmp, "w"))
        self.assertIsNotNone(made[0].returncode)

    def test_stops_the_child_when_interrupted(self):
        made, spy = self.children()
        with tempfile.TemporaryDirectory() as tmp, spy, \
                mock.patch.object(slots, "waited", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.run_child("import time; time.sleep(30)", 60, os.path.join(tmp, "w"))
        self.assertIsNotNone(made[0].returncode)


class RunBlenderTest(unittest.TestCase):
    """render.run_blender が、取った枠の数に合わせた --threads を渡し、終わったら全部返すこと。"""

    def run_blender(self, found, choice=("cpu", "試験"), log_text="", returncode=0, **kw):
        sys.path.insert(0, HERE)
        try:
            import render
        finally:
            sys.path.remove(HERE)
        def fake_run(cmd, out, env, timeout, waitfile):
            out.write(log_text.encode("utf-8"))
            self.during = {d: g.used for d, g in getattr(self, "gates", {}).items()}   # 描いている間に持っている鍵
            self.envs = env
            self.waitfile = waitfile
            return returncode

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(render, "_slot_pool", return_value=found), \
                mock.patch.object(render, "run_process", side_effect=kw.pop("side_effect", fake_run)) as run, \
                mock.patch("builtins.print"):
            self.log = os.path.join(tmp, "a.log")
            try:
                render.run_blender(["blender", "-b"], self.log, choice=choice)
            finally:
                self.render = render
        return run.call_args.args[0]

    def found(self, used):
        pool = Pool(16, used)
        self.made, self.killed, self.gates = [], [], {}

        def slot_pool(directory, total):
            self.made.append((directory, total))
            return self.gates.setdefault(directory, Pool(total))

        module = types.SimpleNamespace(SlotPool=slot_pool, kill_children_with_parent=lambda: self.killed.append(1),
                                       __file__=os.path.join("ami", "render_slots.py"))
        return module, pool

    def test_threads_follow_slots(self):
        for used, threads in ((0, "12"), (12, "6")):
            module, pool = self.found(used)
            self.assertEqual(self.run_blender((module, pool)), ["blender", "--threads", threads, "-b"])
            self.assertEqual(pool.used, used)
            # 鍵は、枠の場所の下の 1 個だけの枠（プロセスごとの場所や 2 個以上にすると、待ちを 1 本にできない）
            self.assertEqual(self.made, [(os.path.join("pool", "pak256-gather"), 1)])  # CPU は GPU の鍵を取らない
            self.assertEqual(self.killed, [1])

    def test_slots_return_when_blender_is_stopped(self):
        module, pool = self.found(0)
        with self.assertRaises(KeyboardInterrupt):
            self.run_blender((module, pool), side_effect=KeyboardInterrupt)
        self.assertEqual(pool.used, 0)
        module, pool = self.found(0)
        with self.assertRaises(KeyboardInterrupt):
            self.run_blender((module, pool), choice=("gpu", "試験"), side_effect=KeyboardInterrupt)
        self.assertEqual((pool.used, [g.used for g in self.gates.values()]), (0, [0, 0]))

    def test_without_ami_tools_command_is_unchanged(self):
        self.assertEqual(self.run_blender(None), ["blender", "-b"])
        self.assertEqual(self.run_blender(None, choice=("gpu", "試験")), ["blender", "-b"])

    def test_gpu_takes_a_turn_before_the_slots_and_leaves_the_key_to_blender(self):
        module, pool = self.found(0)
        self.assertEqual(self.run_blender((module, pool), choice=("gpu", "RTX")), ["blender", "--threads", "3", "-b"])
        self.assertEqual(pool.used, 0)
        jobs_dir = os.path.join("pool", "pak256-gpu-jobs")
        # 順番は枠より先に取る（枠を持ったまま順番を待たない）。鍵は親では取らない
        self.assertEqual(self.made, [(jobs_dir, 3), (os.path.join("pool", "pak256-gather"), 1)])
        self.assertEqual(self.during[jobs_dir], 1)
        self.assertEqual(self.gates[jobs_dir].used, 0)
        self.assertEqual(self.envs[slots.KEY_ENV], os.path.join("pool", "pak256-gpu"))   # 鍵の場所と名前は今までと同じ
        self.assertEqual(self.envs[slots.POOL_ENV], os.path.abspath("ami"))
        self.assertTrue(self.envs[slots.WAIT_ENV].endswith(".gpuwait"))
        self.assertEqual(self.waitfile, self.envs[slots.WAIT_ENV])   # 打ち切りから引くのは、Blender が書くファイル

    def test_gpu_with_too_few_slots_holds_the_key_for_the_whole_run(self):
        """枠が少なくて並べないときは、鍵を持つ側と待ち合わないように、今までどおり鍵を通しで持つ。"""
        module, _ = self.found(0)
        pool = Pool(5)
        self.run_blender((module, pool), choice=("gpu", "RTX"))
        gpu_dir = os.path.join("pool", "pak256-gpu")
        self.assertEqual((self.made[0], self.during[gpu_dir], self.gates[gpu_dir].used), ((gpu_dir, 1), 1, 0))
        self.assertNotIn(slots.KEY_ENV, self.envs)   # Blender の中でもう一度は取らない

    def test_cpu_and_leftover_variables_give_blender_no_key(self):
        module, pool = self.found(0)
        with mock.patch.dict(os.environ, {slots.KEY_ENV: "x", slots.WAIT_ENV: "y", slots.POOL_ENV: "z"}):
            self.run_blender((module, pool), choice=("cpu", "試験"))
        self.assertFalse({slots.KEY_ENV, slots.WAIT_ENV, slots.POOL_ENV} & set(self.envs))

    def test_only_gpu_renders_keep_the_normal_priority_and_the_variable_wins(self):
        for device, given, want in (("gpu", "", "normal"), ("cpu", "", ""), ("gpu", "low", "low"), ("gpu", "below_normal", "below_normal")):
            with self.subTest((device, given)), mock.patch.dict(os.environ, {"SHEET_PRIORITY": given}):
                module, pool = self.found(0)
                self.run_blender((module, pool), choice=(device, "試験"))
                self.assertEqual(self.envs.get("SHEET_PRIORITY", ""), want)

    def test_the_chosen_device_reaches_blender(self):
        for choice in (("gpu", "RTX"), ("cpu", "試験")):
            module, pool = self.found(0)
            self.run_blender((module, pool), choice=choice)
            self.assertEqual(self.envs["PAK256_BLENDER_DEVICE"], choice[0])

    def test_blenders_run_side_by_side_but_render_one_at_a_time(self):
        """組み立ては並び（3 本まで）、描くのは 1 本ずつ。鍵を持つ側は枠を待たないので、全部終わる。"""
        module, pool = self.found(0)
        sys.path.insert(0, HERE)
        try:
            import render
        finally:
            sys.path.remove(HERE)
        alive, drawing, peak, lock = [0], [0], [0, 0], threading.Lock()
        nap = lambda s: threading.Event().wait(0.005)  # noqa: E731

        def count(box, n, step):
            with lock:
                box[0] += step
                peak[n] = max(peak[n], box[0])

        def blender(cmd, out, env, timeout, waitfile):
            count(alive, 0, 1)
            for _ in range(3):
                threading.Event().wait(0.03)   # 組み立て
                with slots.gpu_turn(env, pool=lambda d, e: module.SlotPool(d, 1), sleep=nap, report=quiet):
                    count(drawing, 1, 1)
                    threading.Event().wait(0.01)
                    count(drawing, 1, -1)
            count(alive, 0, -1)
            return 0

        def one():
            with tempfile.TemporaryDirectory() as tmp:
                render.run_blender(["blender"], os.path.join(tmp, "a.log"), choice=("gpu", "RTX"))

        with mock.patch.object(render, "_slot_pool", return_value=(module, pool)), \
                mock.patch.object(render, "run_process", side_effect=blender), \
                mock.patch.object(render.slots.time, "sleep", nap), \
                mock.patch("builtins.print"):
            workers = [threading.Thread(target=one, daemon=True) for _ in range(5)]
            for w in workers:
                w.start()
            for w in workers:
                w.join(30)
        self.assertFalse(any(w.is_alive() for w in workers))
        self.assertEqual(peak, [3, 1])
        self.assertEqual((pool.used, {g.used for g in self.gates.values()}), (0, {0}))

    def test_a_holder_of_the_whole_run_key_can_still_get_its_slots(self):
        """鍵を通しで持つ古い作業ツリーが混ざっても、並ぶ側が枠を使い切らない。"""
        for total in range(1, 33):
            jobs = slots.gpu_jobs(total)
            self.assertLessEqual(jobs, slots.GPU_JOBS)
            if jobs:
                self.assertGreaterEqual(total - jobs * slots.GPU_SLOTS, slots.MIN, total)   # CPU の 1 本が取れる数が残る
        self.assertEqual([slots.gpu_jobs(n) for n in (4, 5, 6, 8, 10, 16)], [0, 0, 1, 2, 3, 3])

    def test_gpu_error_in_the_log_fails_even_with_exit_code_zero(self):
        for text in ("CUDA error: out of memory\n", "System is out of GPU memory\n", "System is out of GPU and shared host memory\n", "Failed to create OptiX denoiser\n", "OptiX error: Unknown error\n"):
            with self.subTest(text):
                module, pool = self.found(0)
                with self.assertRaises(SystemExit) as stop:
                    self.run_blender((module, pool), choice=("gpu", "RTX"), log_text=text)
                message = str(stop.exception)
                self.assertIn("GPU のエラー", message)
                self.assertIn("PAK256_BLENDER_DEVICE=cpu", message)   # CPU に替えず、戻し方を知らせる
                self.assertEqual(pool.used, 0)

    def test_failure_is_never_turned_into_a_cpu_render(self):
        module, pool = self.found(0)
        calls = []
        with self.assertRaises(SystemExit):
            self.run_blender((module, pool), choice=("gpu", "RTX"), returncode=1,
                             side_effect=lambda cmd, *a: calls.append(cmd) or 1)
        self.assertEqual(len(calls), 1)   # 2 回目（CPU）を流さない

    def test_the_same_words_on_the_cpu_are_not_a_gpu_failure(self):
        module, pool = self.found(0)
        self.run_blender((module, pool), choice=("cpu", "試験"), log_text="Out of memory\n")   # CPU のログは GPU のエラーとして見ない


class ProcessTest(unittest.TestCase):
    """落ちたプロセスの枠と鍵が残らないことを、AMI の実物の render_slots で確かめる（AMI の道具がある所だけ）。"""

    def test_killed_waiter_leaves_nothing(self):
        sys.path.insert(0, HERE)
        try:
            import render
        finally:
            sys.path.remove(HERE)
        with mock.patch.dict(sys.modules):
            found = render._slot_pool()
        if not found:
            self.skipTest("AMI の道具が無い")
        render_slots = found[0]
        code = ("import sys, time\n"
                "sys.path[:0] = sys.argv[1:3]\n"
                "import render_slots, slots\n"
                "pool = render_slots.SlotPool(sys.argv[3], 16)\n"
                "gate = render_slots.SlotPool(sys.argv[3] + '/gate', 1)\n"
                "def stuck(s):\n"
                "    print('waiting', flush=True)\n"
                "    time.sleep(60)\n"
                "slots.acquire(pool, gate, sleep=stuck, report=lambda line: None)\n")
        with tempfile.TemporaryDirectory() as tmp:
            pool = render_slots.SlotPool(tmp, 16)
            gate = render_slots.SlotPool(os.path.join(tmp, "gate"), 1)
            others = [pool.try_acquire() for _ in range(13)]
            p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", code,
                                  os.path.dirname(render_slots.__file__), os.path.join(HERE, "blender"), tmp],
                                 stdout=subprocess.PIPE)
            try:
                self.assertEqual(p.stdout.readline().strip(), b"waiting")
                self.assertIsNone(pool.try_acquire())
                self.assertIsNone(gate.try_acquire())
            finally:
                p.kill()
                p.wait()
                p.stdout.close()
            freed = [pool.try_acquire() for _ in range(3)] + [gate.try_acquire()]
            self.assertNotIn(None, freed)
            slots.release(others + freed)


    def test_killed_blender_frees_the_gpu_key(self):
        sys.path.insert(0, HERE)
        try:
            import render
        finally:
            sys.path.remove(HERE)
        with mock.patch.dict(sys.modules):
            found = render._slot_pool()
        if not found:
            self.skipTest("AMI の道具が無い")
        render_slots = found[0]
        code = ("import sys, time\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import slots\n"
                "with slots.gpu_turn(report=lambda line: None):\n"
                "    print('holding', flush=True)\n"
                "    time.sleep(60)\n")
        with tempfile.TemporaryDirectory() as tmp:
            key = os.path.join(tmp, "key")
            env = dict(os.environ, **{slots.KEY_ENV: key, slots.POOL_ENV: os.path.dirname(render_slots.__file__)})
            env.pop(slots.WAIT_ENV, None)
            gate = render_slots.SlotPool(key, 1)
            p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", code, os.path.join(HERE, "blender")],
                                 stdout=subprocess.PIPE, env=env)
            try:
                self.assertEqual(p.stdout.readline().strip(), b"holding")
                self.assertIsNone(gate.try_acquire())
            finally:
                p.kill()
                p.wait()
                p.stdout.close()
            freed = gate.try_acquire()
            self.assertIsNotNone(freed)
            freed.release()


if __name__ == "__main__":
    unittest.main()
