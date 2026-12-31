"""page_shot.py の検査（ブラウザは起動しない）。"""
import json
import os
import socket
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import page_shot  # noqa: E402


def server_frame(payload, opcode=1, fin=True):
    """サーバーから来る形（マスク無し）のフレーム。"""
    n = len(payload)
    head = bytes([(0x80 if fin else 0) | opcode])
    if n < 126:
        head += bytes([n])
    elif n < 1 << 16:
        head += bytes([126]) + n.to_bytes(2, "big")
    else:
        head += bytes([127]) + n.to_bytes(8, "big")
    return head + payload


def unmask(frame):
    """ws_frame の出力を読み戻す（opcode, payload）。"""
    op = frame[0] & 0x0F
    n = frame[1] & 0x7F
    i = 2
    if n == 126:
        n, i = int.from_bytes(frame[2:4], "big"), 4
    elif n == 127:
        n, i = int.from_bytes(frame[2:10], "big"), 10
    assert frame[1] & 0x80, "クライアントのフレームはマスクが要る"
    mask = frame[i:i + 4]
    body = frame[i + 4:i + 4 + n]
    return op, bytes(b ^ mask[k % 4] for k, b in enumerate(body))


class PageUrl(unittest.TestCase):
    def test_path_with_port(self):
        self.assertEqual(page_shot.page_url("/trees.html", 4173), "http://127.0.0.1:4173/pak256/trees.html")

    def test_full_url_kept(self):
        self.assertEqual(page_shot.page_url("http://localhost:1/a", None), "http://localhost:1/a")

    def test_path_without_port_fails(self):
        with self.assertRaises(ValueError):
            page_shot.page_url("/trees.html", None)

    def test_bare_name_fails(self):
        with self.assertRaises(ValueError):
            page_shot.page_url("trees.html", 4173)


class OutName(unittest.TestCase):
    def test_names(self):
        self.assertEqual(page_shot.out_name("http://127.0.0.1:1/pak256/trees.html"), "trees.png")
        self.assertEqual(page_shot.out_name("http://127.0.0.1:1/pak256/spec/tree.html"), "spec-tree.png")
        self.assertEqual(page_shot.out_name("http://127.0.0.1:1/pak256/"), "index.png")


class Plan(unittest.TestCase):
    def test_out_dir_many(self):
        jobs = page_shot.plan(["/a.html", "/b.html"], 1, None, "o")
        self.assertEqual([j[1] for j in jobs], [os.path.join("o", "a.png"), os.path.join("o", "b.png")])

    def test_out_single(self):
        self.assertEqual(page_shot.plan(["/a.html"], 1, "x.png", None)[0][1], "x.png")

    def test_out_with_many_fails(self):
        with self.assertRaises(ValueError):
            page_shot.plan(["/a.html", "/b.html"], 1, "x.png", None)

    def test_need_one_output(self):
        with self.assertRaises(ValueError):
            page_shot.plan(["/a.html"], 1, None, None)
        with self.assertRaises(ValueError):
            page_shot.plan(["/a.html"], 1, "x.png", "d")

    def test_name_clash_fails(self):
        with self.assertRaises(ValueError):
            page_shot.plan(["/a.html", "/a.html"], 1, None, "o")


class Probe(unittest.TestCase):
    def test_ok_returns_height(self):
        self.assertEqual(page_shot.check_probe(json.dumps({"bad": [], "height": 5000, "count": 3}), "u"), 5000)

    def test_bad_images_listed_and_fail(self):
        raw = json.dumps({"bad": ["http://x/a.png", "http://x/b.png"], "height": 100, "count": 3})
        with self.assertRaises(RuntimeError) as cm:
            page_shot.check_probe(raw, "u")
        self.assertIn("http://x/a.png", str(cm.exception))
        self.assertIn("http://x/b.png", str(cm.exception))

    def test_height_out_of_range_fails(self):
        for h in (0, page_shot.MAX_HEIGHT + 1):
            with self.assertRaises(RuntimeError):
                page_shot.check_probe(json.dumps({"bad": [], "height": h, "count": 0}), "u")


class Tiles(unittest.TestCase):
    def test_short_page_is_one_tile(self):
        self.assertEqual(page_shot.tiles(16000), [(0, 16000)])

    def test_long_page_is_split_without_gap(self):
        self.assertEqual(page_shot.tiles(17800), [(0, 16000), (16000, 1800)])

    def test_part_name(self):
        self.assertEqual(page_shot.part_name(os.path.join("d", "play.png"), 2), os.path.join("d", "play.part2.png"))


class Shoot(unittest.TestCase):
    def test_long_page_writes_parts_with_clip_offsets(self):
        clips = []

        class FakeCdp:
            events = []

            def __init__(self, ws):
                pass

            def call(self, method, **params):
                if method == "Runtime.evaluate":
                    return {"result": {"value": json.dumps({"bad": [], "height": 17800, "count": 0})}}
                if method == "Page.captureScreenshot":
                    clips.append((params["clip"]["y"], params["clip"]["height"]))
                    return {"data": "eA=="}
                return {}

            def wait_event(self, name, timeout):
                return {}

            def close(self):
                pass

        class Pages:
            def new_page(self):
                return "ws://x"

        saved = (page_shot.Cdp, page_shot.check_status)
        page_shot.Cdp, page_shot.check_status = FakeCdp, lambda events, url: 200
        try:
            with tempfile.TemporaryDirectory() as d:
                page_shot.shoot(Pages(), "u", os.path.join(d, "play.png"), 390)
                self.assertEqual(sorted(os.listdir(d)), ["play.part1.png", "play.part2.png"])
        finally:
            page_shot.Cdp, page_shot.check_status = saved
        self.assertEqual(clips, [(0, 16000), (16000, 1800)])


class Status(unittest.TestCase):
    @staticmethod
    def ev(status, kind="Document"):
        return [("Network.responseReceived", {"type": kind, "response": {"status": status}})]

    def test_ok(self):
        self.assertEqual(page_shot.check_status(self.ev(200), "u"), 200)

    def test_404_and_500_fail(self):
        for s in (404, 500):
            with self.assertRaises(RuntimeError):
                page_shot.check_status(self.ev(s), "u")

    def test_no_document_response_fails(self):
        with self.assertRaises(RuntimeError):
            page_shot.check_status(self.ev(200, "Image"), "u")


class FakeBrowser:
    def __init__(self):
        self.exited = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.exited = True


class Run(unittest.TestCase):
    def test_one_failure_does_not_stop_the_rest_and_old_png_removed(self):
        with tempfile.TemporaryDirectory() as d:
            old = os.path.join(d, "a.png")
            with open(old, "wb") as f:
                f.write(b"old")
            old_part = os.path.join(d, "a.part2.png")
            with open(old_part, "wb") as f:
                f.write(b"old")
            shot = []

            def shooter(b, url, out, width):
                if url == "bad":
                    raise RuntimeError("読めない")
                shot.append(out)

            browser = FakeBrowser()
            jobs = [("ok1", old), ("bad", os.path.join(d, "b.png")), ("ok2", os.path.join(d, "c.png"))]
            failed = page_shot.run(jobs, 1280, browser, shooter)
            self.assertEqual(failed, ["bad"])
            self.assertEqual(shot, [old, os.path.join(d, "c.png")])
            self.assertFalse(os.path.exists(old))  # 古い PNG を残さない（shooter は何も書かない）
            self.assertFalse(os.path.exists(old_part))
            self.assertTrue(browser.exited)


class BrowserCleanup(unittest.TestCase):
    def setUp(self):
        self.killed = []
        self.saved = (page_shot.subprocess.Popen, page_shot.kill_tree, page_shot.wait_port)

        class Proc:
            pid = 4242

        page_shot.subprocess.Popen = lambda *a, **k: Proc()
        page_shot.kill_tree = lambda p: self.killed.append(p.pid)

    def tearDown(self):
        page_shot.subprocess.Popen, page_shot.kill_tree, page_shot.wait_port = self.saved

    def test_closed_and_profile_removed_after_error_in_body(self):
        page_shot.wait_port = lambda profile, proc, timeout=0: 1
        b = page_shot.Browser("edge.exe")
        with self.assertRaises(ValueError):
            with b:
                profile = b.profile
                self.assertTrue(os.path.isdir(profile))
                raise ValueError("x")
        self.assertEqual(self.killed, [4242])
        self.assertFalse(os.path.exists(profile))

    def test_closed_when_start_fails(self):
        def boom(profile, proc, timeout=0):
            raise RuntimeError("起動しない")

        page_shot.wait_port = boom
        b = page_shot.Browser("edge.exe")
        with self.assertRaises(RuntimeError):
            b.__enter__()
        self.assertEqual(self.killed, [4242])
        self.assertFalse(os.path.exists(b.profile))


class WebSocket(unittest.TestCase):
    def test_client_frame_roundtrip(self):
        for n in (0, 5, 125, 126, 70000):
            payload = bytes(range(256)) * (n // 256 + 1)
            payload = payload[:n]
            op, body = unmask(page_shot.ws_frame(payload, 1, mask=b"\x01\x02\x03\x04"))
            self.assertEqual((op, body), (1, payload))

    def test_read_message_sizes_and_fragments(self):
        a, b = socket.socketpair()
        try:
            big = b"x" * 70000
            b.sendall(server_frame(b"hi") + server_frame(big) + server_frame(b"ab", fin=False)
                      + server_frame(b"cd", opcode=0))
            self.assertEqual(page_shot.ws_read_message(a), "hi")
            self.assertEqual(page_shot.ws_read_message(a), big.decode())
            self.assertEqual(page_shot.ws_read_message(a), "abcd")
        finally:
            a.close()
            b.close()

    def test_ping_answered(self):
        a, b = socket.socketpair()
        try:
            b.sendall(server_frame(b"p", opcode=9) + server_frame(b"ok"))
            self.assertEqual(page_shot.ws_read_message(a), "ok")
            op, body = unmask(b.recv(100))
            self.assertEqual((op, body), (10, b"p"))
        finally:
            a.close()
            b.close()

    def test_closed_connection_fails(self):
        a, b = socket.socketpair()
        b.close()
        with self.assertRaises(RuntimeError):
            page_shot.ws_read_message(a)
        a.close()


class Edge(unittest.TestCase):
    def test_command_has_own_profile_and_headless(self):
        cmd = page_shot.edge_command("edge.exe", "P")
        self.assertIn("--user-data-dir=P", cmd)
        self.assertIn("--headless=new", cmd)
        self.assertIn("--remote-debugging-port=0", cmd)

    def test_find_edge_env_wins_and_missing_fails(self):
        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as f:
            path = f.name
        try:
            self.assertEqual(page_shot.find_edge(path), path)
        finally:
            os.remove(path)

    def test_wait_port_reads_file_and_notices_exit(self):
        class Proc:
            def __init__(self, code):
                self.code, self.returncode = code, code

            def poll(self):
                return self.code

        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "DevToolsActivePort"), "w") as f:
                f.write("9222\n/devtools/browser/x\n")
            self.assertEqual(page_shot.wait_port(d, Proc(None), 2), 9222)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError):
                page_shot.wait_port(d, Proc(1), 2)


if __name__ == "__main__":
    unittest.main()
