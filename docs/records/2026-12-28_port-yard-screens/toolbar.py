"""#1391 年代設定を有効にした 1900 年と 1957 年の地図で、船の道具の並びを撮る台本。MIT License。

先に `python -X utf8 tools/build.py` で pak を組む。リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-28_port-yard-screens/toolbar.py <検証環境> <ポート>

検証の地図（flat_1024_left_3。1930 年・年代設定なし）の作業フォルダの写しを、年代設定あり・1900 年に書き換えて開き、撮ってから 1957 年へ進めてもう 1 枚撮る。
"""
import glob
import gzip
import os
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, os.path.join("tools", "vehicle_check"))
import balance_run  # noqa: E402
import game  # noqa: E402

SHIP = (360, 24)   # 上のツールバーの船の道具（2560x1440）
OUT = "work/port-yard"


def to_1900(sve):
    """保存データの今の年（4 バイトの 1930）を 1900 にする。"""
    with open(sve, "rb") as f:
        data = gzip.decompress(f.read())
    old = b"\x00\x00\x00\x00\x8a\x07\x00\x00"
    if data[:4000].count(old) != 1:
        raise ValueError(f"今の年の場所が {data[:4000].count(old)} か所")
    with open(sve, "wb") as f:
        f.write(gzip.compress(data.replace(old, old[:4] + (1900).to_bytes(4, "little"), 1)))


def main():
    env, port = sys.argv[1], int(sys.argv[2])
    balance_run.patch_prepare()   # 年代設定を有効にする
    original = game.prepare_workdir

    def prepare(env_, work, save, *a, **kw):
        placed = original(env_, work, save, *a, **kw)
        to_1900(glob.glob(os.path.join(work, "save", save + ".sve"))[0])
        return placed

    game.prepare_workdir = prepare
    os.makedirs(OUT, exist_ok=True)
    with game.Game(env, "flat_1024_left_3", port, step_year=True, screensize="2560x1440", lang="ja") as g:
        for year in (1900, 1957):
            g.step_years(year - int(g.sq("return world.get_time().year")))
            print("year", g.sq("return world.get_time().year"), "timeline", g.sq("return world.use_timeline()"))
            g.sq(f"gui.click({SHIP[0]}, {SHIP[1]}); return 1")
            time.sleep(3)
            g.capture(os.path.join(OUT, f"toolbar-{year}.png"))
            g.sq(f"gui.click({SHIP[0]}, {SHIP[1]}); return 1")
            time.sleep(2)


if __name__ == "__main__":
    main()
