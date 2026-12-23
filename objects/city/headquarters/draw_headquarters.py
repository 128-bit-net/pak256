"""本社 3 段（`pak256_hq_1`〜`pak256_hq_3`）の表（.yaml）を書き出す（docs/buildings.md の「本社」）。MIT License。

絵（PNG）は Blender で描く（blender/render_headquarters.py）。段ごとの大きさ・セル・シートの並びは、ここの STAGES を両方が読む。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/city/headquarters/draw_headquarters.py

シートの並び: 行 = 季節（夏・雪） × n + タイルの y、列 = 配置（0 南・1 東・2 北・3 西） × n + タイルの x。
夜の灯りのある段（lit）は、下に同じ並びの front（半透明の光る色。tools/lights.py）の行が足る。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUTS = 4
SEASONS = ("summer", "winter")

# n: 敷地の一辺（タイル）、cell: セルの px（256 に入らない高さの段は 512。時計台が奥の升に来る向きで、セルの上をはみ出すため）、
# lit: 夜の窓の灯り（点ける窓は blender/headquarters.py の LIT1〜LIT3）。どのタイルも高さ 0 の 1 枚だけなので、タイルごとに frontimage を持てる（#965）、
# level: 建設費は (level − 1) × 升の数 × 10,000 クレジット、維持費は (level − 1) × 升の数 × 18 クレジット（docs/buildings.md）
# anim: 旗がなびく段のコマ。phases コマで 1 コマ time ミリ秒。tiles は TILES
# 段ごと・向き（配置）ごとの、旗の動くタイル (x, y)。描いた絵で違うタイルと合うかは tools/test_headquarters.py が見る
TILES = {
    "hq_1": {d: [(0, 0)] for d in range(LAYOUTS)},
    "hq_2": {0: [(0, 1), (1, 1)], 1: [(1, 0)], 2: [(0, 0)], 3: [(0, 1)]},
    "hq_3": {0: [(0, 2), (1, 2), (2, 2)], 1: [(2, 0), (2, 1)], 2: [(0, 0), (1, 0)], 3: [(0, 1), (0, 2)]},
}
STAGES = (
    {"key": "hq_1", "n": 1, "cell": 256, "level": 6, "lit": True,
     "anim": {"phases": 4, "time": 200, "tiles": TILES["hq_1"]}, "note": "1 段目。2 階建ての事務所の角に時計台（19.5m）。1x1 タイル"},
    {"key": "hq_2", "n": 2, "cell": 512, "level": 10, "lit": True,
     "anim": {"phases": 4, "time": 200, "tiles": TILES["hq_2"]}, "note": "2 段目。3 階建ての社屋と左の翼、時計台（29.7m）、丸い花壇の前庭。2x2 タイル"},
    {"key": "hq_3", "n": 3, "cell": 512, "level": 15, "lit": True,
     "anim": {"phases": 4, "time": 200, "tiles": TILES["hq_3"]}, "note": "3 段目。4 階建ての本社と左の翼・右の角の棟、時計台（36.0m）、広場。3x3 タイル"},
)


def ref(st, layout, y, x, winter, front=False, phase=0):
    """絵の参照（<シート>.<行>.<列>。512 のセルは位置合わせ付き）"""
    s = f"{st['key']}.{(len(SEASONS) * (front + phase) + winter) * st['n'] + y}.{layout * st['n'] + x}"
    return s if st["cell"] == 256 else f'"{s},-128,-128"'


def images(st, front=False):
    """backimage か frontimage の中身の行"""
    out = []
    for d in range(LAYOUTS):
        out.append(f"  {d}:")
        for y in range(st["n"]):
            out.append(f"    {y}:")
            for x in range(st["n"]):
                anim = st.get("anim")
                n = anim["phases"] if front and anim and (x, y) in anim["tiles"].get(d, ()) else 1
                leaf = ", ".join(f"{p}: {{" + ", ".join(f"{s}: {ref(st, d, y, x, s == 2, front, p)}" for s in range(4)) + "}" for p in range(n))
                out.append(f"      {x}: {{0: {{{leaf}}}}}")
    return out


def table(i, st):
    n = st["n"]
    out = [
        "# 本社。この表は draw_headquarters.py が、PNG は blender/render_headquarters.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。",
        "# 会社に 1 つで、財務の窓のボタンから建て、hq_level の順に上げる（docs/buildings.md の「本社」）。",
        "obj: building",
        f"name: pak256_{st['key']}",
        "copyright: pak256.LongScale チーム",
        f"# {st['note']}",
        "type: hq",
        f"hq_level: {i}",
        f"level: {st['level']}",
        "needs_ground: 1",
    ]
    if st.get("anim"):
        out.append(f"animation_time: {st['anim']['time']}")
    if st["cell"] != 256:
        out.append(f"cell_size: {st['cell']}")
    out += [f"dims: {n},{n},{LAYOUTS}",
            "backimage:        # backimage[配置 0 南・1 東・2 北・3 西][y][x][高さ][コマ][季節 0〜3。0・1・3 = 夏、2 = 雪]"]
    out += images(st)
    if st.get("lit"):
        out.append("frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ")
        out += images(st, front=True)
    return "\n".join(out) + "\n"


def main():
    for i, st in enumerate(STAGES):
        with open(os.path.join(HERE, f"{st['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(i, st))
        print(f"[headquarters] {st['key']}.yaml を書いた", flush=True)


if __name__ == "__main__":
    main()
