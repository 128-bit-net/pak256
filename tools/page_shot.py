"""組んだサイト（`vitepress preview`）のページ全体を撮る道具（docs/layout.md の「サイトのページ全体を撮る」）。MIT License。

Edge の headless を DevTools プロトコルで操り、ページの高さを測って、下端が切れない PNG にする。
16000px を超えるページは、上から分けて <名前>.part1.png・<名前>.part2.png … に撮る。
画像が全部読み込まれてから撮り、読み込めなかった画像があれば、その URL を出して失敗にする。
使い終わった Edge は、自分で起動した PID の木ごと閉じる。標準ライブラリだけで動く（Windows。Edge が要る）。

使い方（先に `vitepress preview` を起動しておく。ポートは preview の出力のもの）:
    python -X utf8 tools/page_shot.py --port 4173 --out-dir work/shots /spec/tree.html /spec/ground.html
    python -X utf8 tools/page_shot.py --port 4173 --width 1024 --out work/tree.png /spec/tree.html
    python -X utf8 tools/page_shot.py --out work/x.png http://localhost:4173/pak256/spec/tree.html

ページは、`/` で始まる物なら `http://127.0.0.1:<ポート>/pak256<ページ>`（サイトの base は /pak256/）、
`http://` で始まる物はそのまま開く。--out は 1 ページのとき、--out-dir は何ページでも使え、ファイル名はページの道筋から付ける。
"""
import argparse
import base64
import glob
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

BASE = "/pak256"  # site/.vitepress/config.mts の base
EDGE = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
HEIGHT0 = 900  # 測る前の窓の高さ
TILE_HEIGHT = 16000  # 1 枚に撮る高さの上限（Chromium の描画面の大きさに近い値。超えるページは分けて撮る）
MAX_HEIGHT = 96000  # ページの高さの上限（これを超えるのは読み違いとみなして失敗にする）
LOAD_TIMEOUT = 60  # 読み込みを待つ秒
START_TIMEOUT = 30  # Edge の起動を待つ秒

# ページの中の画像を全部読み込ませ、読み込めなかった物の URL と、ページの高さを返す。
PROBE_JS = r"""
(async () => {
  const deadline = Date.now() + %(ms)d;
  const imgs = () => [...document.images];
  for (const i of imgs()) { i.loading = 'eager'; }  // 遅延読み込みの画像も読ませる
  for (const i of imgs()) {
    if (i.complete) continue;
    await new Promise(r => {
      const done = () => r();
      i.addEventListener('load', done, {once: true});
      i.addEventListener('error', done, {once: true});
      setTimeout(done, Math.max(0, deadline - Date.now()));
    });
  }
  try { await document.fonts.ready; } catch (e) {}
  const bad = imgs().filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.currentSrc || i.src);
  const d = document.documentElement, b = document.body;
  const height = Math.ceil(Math.max(d.scrollHeight, b ? b.scrollHeight : 0, d.offsetHeight));
  return JSON.stringify({bad, height, count: imgs().length});
})()
"""


def page_url(page, port):
    """ページの指定を開く URL にする。"""
    if re.match(r"^https?://", page):
        return page
    if not page.startswith("/"):
        raise ValueError(f"ページは / か http:// で始める: {page}")
    if not port:
        raise ValueError("/ で始めたページには --port が要る")
    return f"http://127.0.0.1:{port}{BASE}{page}"


def out_name(url):
    """URL から PNG のファイル名を決める（/pak256/spec/tree.html → spec-tree.png）。"""
    path = urllib.parse.urlparse(url).path
    if path.startswith(BASE + "/"):
        path = path[len(BASE):]
    path = re.sub(r"\.html?$", "", path.strip("/")) or "index"
    return re.sub(r"[^0-9A-Za-z._-]+", "-", path).strip("-") + ".png"


def check_probe(raw, url, max_height=MAX_HEIGHT):
    """PROBE_JS の結果を読んで、高さを返す。読めない画像があるか、高すぎるなら RuntimeError。"""
    r = json.loads(raw)
    if r["bad"]:
        lines = "\n".join("  " + u for u in r["bad"])
        raise RuntimeError(f"読み込めなかった画像が {len(r['bad'])} 件ある（{url}）:\n{lines}")
    if not 0 < r["height"] <= max_height:
        raise RuntimeError(f"ページの高さが撮れる範囲でない: {r['height']}px（{url}。上限 {max_height}px）")
    return r["height"]


def tiles(height, tile=TILE_HEIGHT):
    """高さを上から tile ごとに分けた (y, 高さ) の一覧。"""
    return [(y, min(tile, height - y)) for y in range(0, height, tile)]


def part_name(out, n):
    """分けて撮るときの n 枚目の名前（a.png → a.part1.png）。"""
    stem, ext = os.path.splitext(out)
    return f"{stem}.part{n}{ext}"


def check_status(events, url):
    """ページ本体の HTTP の状態が 4xx・5xx なら RuntimeError（404 のページを成功の画像にしない）。"""
    for method, params in events:
        if method == "Network.responseReceived" and params.get("type") == "Document":
            status = params["response"]["status"]
            if status >= 400:
                raise RuntimeError(f"ページが HTTP {status} を返した（{url}）")
            return status
    raise RuntimeError(f"ページの応答を確かめられない（{url}）")


# ---- WebSocket（標準ライブラリだけの、DevTools に要る分の最小の実装）----

def ws_frame(payload, opcode=1, mask=None):
    """クライアントから送る 1 つのフレーム（マスクが要る）。"""
    mask = os.urandom(4) if mask is None else mask
    n = len(payload)
    head = bytes([0x80 | opcode])
    if n < 126:
        head += bytes([0x80 | n])
    elif n < 1 << 16:
        head += bytes([0x80 | 126]) + struct.pack(">H", n)
    else:
        head += bytes([0x80 | 127]) + struct.pack(">Q", n)
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))


def _read(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(min(n - len(buf), 1 << 20))
        if not chunk:
            raise RuntimeError("DevTools の接続が切れた")
        buf += chunk
    return bytes(buf)


def ws_read_message(sock):
    """サーバーからの 1 つのメッセージ（分割・ping を処理）。テキストは str、そのほかは bytes。"""
    data, kind = b"", 1
    while True:
        b0, b1 = _read(sock, 2)
        fin, op, n = b0 & 0x80, b0 & 0x0F, b1 & 0x7F
        if n == 126:
            n = struct.unpack(">H", _read(sock, 2))[0]
        elif n == 127:
            n = struct.unpack(">Q", _read(sock, 8))[0]
        payload = _read(sock, n)  # サーバーからはマスクされない
        if op == 9:  # ping
            sock.sendall(ws_frame(payload, 10))
            continue
        if op == 8:
            raise RuntimeError("DevTools が接続を閉じた")
        if op in (1, 2):
            kind = op
        data += payload
        if fin:
            return data.decode("utf-8") if kind == 1 else data


class Cdp:
    """DevTools プロトコルの呼び出し（返事を待つ。途中のイベントは取っておく）。"""

    def __init__(self, ws_url, timeout=LOAD_TIMEOUT + 30):
        u = urllib.parse.urlparse(ws_url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += _read(self.sock, 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("DevTools に接続できない: " + head.split(b"\r\n")[0].decode(errors="replace"))
        self.timeout = timeout
        self.next_id = 0
        self.events = []  # (method, params)

    def call(self, method, **params):
        self.next_id += 1
        mid = self.next_id
        self.sock.sendall(ws_frame(json.dumps({"id": mid, "method": method, "params": params}).encode()))
        while True:
            msg = json.loads(ws_read_message(self.sock))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error'].get('message')}")
                return msg.get("result", {})
            if "method" in msg:
                self.events.append((msg["method"], msg.get("params", {})))

    def wait_event(self, name, timeout):
        """name のイベントが来るまで待つ。フレームの途中では切らないので、待つ間のタイムアウトは長くしてある。"""
        end = time.time() + timeout
        self.sock.settimeout(timeout + 5)
        try:
            while not any(m == name for m, _ in self.events):
                if time.time() > end:
                    raise RuntimeError(f"{name} が来ない（{timeout} 秒）")
                msg = json.loads(ws_read_message(self.sock))
                if "method" in msg:
                    self.events.append((msg["method"], msg.get("params", {})))
        except socket.timeout:
            raise RuntimeError(f"{name} が来ない（{timeout} 秒）") from None
        finally:
            self.sock.settimeout(self.timeout)
        for i, (m, p) in enumerate(self.events):
            if m == name:
                del self.events[i]
                return p

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


# ---- Edge の起動と後片付け ----

def find_edge(env=None):
    env = os.environ.get("PAK256_EDGE") if env is None else env
    for p in ([env] if env else []) + EDGE:
        if p and os.path.isfile(p):
            return p
    raise RuntimeError("Edge が見つからない（環境変数 PAK256_EDGE で msedge.exe を渡す）")


def edge_command(edge, profile):
    return [edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
            "--no-default-browser-check", "--remote-debugging-port=0", "--remote-allow-origins=*",
            f"--user-data-dir={profile}", "about:blank"]


def wait_port(profile, proc, timeout=START_TIMEOUT):
    """Edge が書く DevToolsActivePort からポートを読む。"""
    path = os.path.join(profile, "DevToolsActivePort")
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"Edge が起動の途中で終わった（終了コード {proc.returncode}）")
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                first = f.readline().strip()
            if first.isdigit():
                return int(first)
        time.sleep(0.2)
    raise RuntimeError("Edge の DevTools のポートが分からない（時間切れ）")


def kill_tree(proc):
    """自分で起動した PID を、子ごと閉じる。残っていたら RuntimeError。"""
    if proc.poll() is None:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Edge（PID {proc.pid}）が閉じない")


class Browser:
    """with で使う: Edge を起動し、抜けるときに閉じて、作業用のプロファイルを消す。"""

    def __init__(self, edge=None):
        self.edge = edge or find_edge()
        self.proc = None
        self.profile = None

    def __enter__(self):
        self.profile = tempfile.mkdtemp(prefix="page_shot_")
        self.proc = subprocess.Popen(edge_command(self.edge, self.profile), stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        print(f"[page_shot] edge pid={self.proc.pid}", flush=True)
        try:
            self.port = wait_port(self.profile, self.proc)
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *exc):
        err = None
        if self.proc is not None:
            try:
                kill_tree(self.proc)
                print(f"[page_shot] stopped pid={self.proc.pid}", flush=True)
            except RuntimeError as e:
                err = e
        if self.profile:
            shutil.rmtree(self.profile, ignore_errors=True)
        if err:
            print(f"[page_shot] 後片付けに失敗: {err}", file=sys.stderr, flush=True)
            if exc[0] is None:
                raise err

    def new_page(self):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/json/new?about:blank", method="PUT")
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)["webSocketDebuggerUrl"]


def shoot(browser, url, out, width):
    """1 ページを撮って out に書く。"""
    cdp = Cdp(browser.new_page())
    try:
        cdp.call("Page.enable")
        cdp.call("Network.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=HEIGHT0, deviceScaleFactor=1, mobile=False)
        nav = cdp.call("Page.navigate", url=url)
        if nav.get("errorText"):
            raise RuntimeError(f"開けない: {nav['errorText']}（{url}）")
        cdp.wait_event("Page.loadEventFired", LOAD_TIMEOUT)
        check_status(cdp.events, url)
        probe = cdp.call("Runtime.evaluate", expression=PROBE_JS % {"ms": LOAD_TIMEOUT * 1000}, awaitPromise=True,
                         returnByValue=True)
        if "exceptionDetails" in probe:
            raise RuntimeError(f"ページを調べられない: {probe['exceptionDetails'].get('text')}")
        height = check_probe(probe["result"]["value"], url)
        # 画像が揃うとレイアウトが変わることがあるので、高さは揃った後のものを使い、窓もその高さにする
        cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=min(height, TILE_HEIGHT),
                 deviceScaleFactor=1, mobile=False)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        parts = tiles(height)
        for n, (y, h) in enumerate(parts, 1):
            shot = cdp.call("Page.captureScreenshot", format="png", fromSurface=True, captureBeyondViewport=True,
                            clip={"x": 0, "y": y, "width": width, "height": h, "scale": 1})
            path = out if len(parts) == 1 else part_name(out, n)
            with open(path, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print(f"[page_shot] {path}  {width}x{h}（上から {y}px）", flush=True)
    finally:
        cdp.close()


def plan(pages, port, out, out_dir):
    """(URL, 出力先) の一覧を作る。"""
    if bool(out) == bool(out_dir):
        raise ValueError("--out か --out-dir のどちらか 1 つを渡す")
    if out and len(pages) != 1:
        raise ValueError("--out は 1 ページのとき。複数なら --out-dir")
    urls = [page_url(p, port) for p in pages]
    if out:
        return [(urls[0], out)]
    names = [out_name(u) for u in urls]
    if len(set(names)) != len(names):
        raise ValueError("出力のファイル名が重なる: " + ", ".join(names))
    return [(u, os.path.join(out_dir, n)) for u, n in zip(urls, names)]


def run(jobs, width, browser=None, shooter=None):
    """全ページを撮り、撮れなかった URL の一覧を返す（1 ページの失敗で残りを止めない）。"""
    shooter = shooter or shoot
    for _, o in jobs:  # 古い物で成功と見誤らない
        stem, ext = os.path.splitext(o)
        for old in [o] + glob.glob(glob.escape(stem) + ".part*" + ext):
            if os.path.isfile(old):
                os.remove(old)
    failed = []
    with (browser or Browser()) as b:
        for url, o in jobs:
            try:
                shooter(b, url, o, width)
            except RuntimeError as e:
                failed.append(url)
                print(f"[page_shot] 失敗 {url}: {e}", file=sys.stderr, flush=True)
    return failed


def main():
    ap = argparse.ArgumentParser(description="サイトのページ全体を PNG にする（Edge の headless）")
    ap.add_argument("pages", nargs="+", help="/trees.html のようなページ（--port と合わせる）か http:// の URL")
    ap.add_argument("--port", type=int, help="vitepress preview のポート")
    ap.add_argument("--width", type=int, default=1280, help="ページの幅（既定 1280）")
    ap.add_argument("--out", help="出力の PNG（1 ページのとき）")
    ap.add_argument("--out-dir", help="出力のフォルダ（ファイル名はページの道筋から）")
    a = ap.parse_args()
    try:
        jobs = plan(a.pages, a.port, a.out, a.out_dir)
        failed = run(jobs, a.width)
    except (RuntimeError, ValueError, OSError) as e:
        sys.exit(f"[page_shot] {e}")
    if failed:
        sys.exit(f"[page_shot] {len(failed)} ページが撮れなかった")


if __name__ == "__main__":
    main()
