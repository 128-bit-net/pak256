"""#371 の撮影（#421 の lib421.py に INFRA の差し替えを足した物）の共通部品。MIT License。

リポジトリの直下から、各 shoot_*.py が読み込む（sys.path に tools/ とこのフォルダを足す）。
温暖の側と、x を SNOW 足した雪の側（flat_512_left_v64 は x>=256 が雪）に同じ場面を作る。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

SNOW = 360
INFRA = os.environ.get("INFRA_DIR", "build/pak_infra")  # 前の pak を撮るときは INFRA_DIR で別のフォルダを渡す


def paks(*names):
    """build/pak_infra/ の pak を名前（rail.pak256_rail など、.pak を除く）で並べる。"""
    return [f"{INFRA}/{n}.pak" for n in names]


class Shoot:
    def __init__(self, g, out):
        self.g, self.out = g, out
        os.makedirs(out, exist_ok=True)

    def sq(self, code, quiet=False):
        r = self.g.sq(code)
        if not quiet:
            print(code[:150].replace("\n", " "), "->", r, flush=True)
        return r

    def way(self, name, x1, y1, x2, y2, z=0):
        r = self.g.road(x1, y1, x2, y2, way=name, z=z)
        print("way", name, (x1, y1, x2, y2, z), repr(r), flush=True)
        return r

    def grid(self, x1, x2, y1, y2, times=1):
        for _ in range(times):
            self.sq(f"for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) "
                    "command_x.grid_raise(player_x(0), coord3d(x, y, 0)); return 1", quiet=True)

    def shoot(self, name, x, y, zoom=3, wait=1.0):
        # 拡大 0（2 倍）は、飛んだ升の中心が画面の下 (768, 768) に来て、下半分が見えない。1 升南東（x+1, y+1）へ飛ぶと
        # 目的の升の中心は (768, 512) に来る（compose.py の 2 倍の切り出しの中心。2026-12-09 に作ったスクリプトの
        # 古い 2 倍の画像は目的の升に飛んでいて、中心は (768, 700) 付近）
        if zoom == 0 and os.environ.get("SHIFT2X", "1") == "1":
            x, y = x + 1, y + 1
        self.g.jump(x, y, zoom)
        time.sleep(wait)
        self.g.capture(f"{self.out}/{name}.png")
        print("shot", name, flush=True)

    def both(self, name, x, y, zooms=None, dxs=(("warm", 0), ("snow", SNOW))):
        """温暖と雪を撮る。環境変数 SCENES（カンマ区切り）があれば、その名前の場面だけ。
        2 倍（拡大 0）は環境変数 TWOX（カンマ区切り）の場面だけ（1 枚に約 20 秒かかるので絞る）。"""
        only = os.environ.get("SCENES")
        if only and name not in only.split(","):
            return
        if zooms is None:
            zooms = ((3, ""), (0, "_2x")) if name in os.environ.get("TWOX", "").split(",") else ((3, ""),)
        for climate, dx in dxs:
            for zoom, suffix in zooms:
                self.shoot(f"{name}_{climate}{suffix}", x + dx, y, zoom)

    def ways_at(self, x, y, wt="wt_rail"):
        """(x, y) の z=0〜5 の升にある道（名前）を返す。"""
        return self.sq(
            f'local r = ""; for (local z = 0; z <= 5; z++) {{ local t = tile_x({x},{y},z); '
            f'if (t.is_valid() && t.has_way({wt})) r += z + ":" + t.get_way({wt}).get_desc().get_name() + " " }} return r',
            quiet=True)
