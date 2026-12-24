"""2x2 升の大きな市内建築物（百貨店・高層の事務所）の表（.yaml）を書き出す（#1052）。MIT License。

絵（PNG）は Blender で描く（blender/render_large_buildings.py）。登場年・シートの並びは、ここの BUILDINGS と ref を両方が読む。
使い方（標準ライブラリだけ。書き出した表は git に入れる）:
    python -X utf8 objects/city/large_buildings/draw_large_buildings.py

シートの並び（本社と同じ）: 行 = 季節（夏・雪） × 2 + タイルの y、列 = 配置（0 南・1 東・2 北・3 西） × 2 + タイルの x。
下の 4 行は、同じ並びの front（夜の灯り。半透明の光る色。tools/lights.py）。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUTS = 4
SEASONS = ("summer", "winter")
N = 2         # 敷地の一辺（タイル）
CELL = 512    # セルの px（256 では、奥の升に来た屋上がセルの上へはみ出す）

# 引退年は、後継（百貨店 1956 年・高層 1988 年）が出て 10 年ほど後。段 4 の商業が 1 種も建てられない年を作らない（tools/test_large_buildings.py）
BUILDINGS = (
    {"key": "department_store_arcade", "level": 4, "chance": 100, "intro": 1936, "retire": 1965,
     "note": "十字のガラスのアーケードの百貨店。れんがの 4 棟（4 階建てと銅の腰折れ屋根）、4 つの面の大きなアーチの入口、真ん中のガラスの丸屋根（37.9m）"},
    {"key": "office_tower_white", "level": 4, "chance": 100, "intro": 1970, "retire": 2000,
     "note": "白い縦の柱の高層の事務所。2 階建ての低層部の上に 9 階の塔（屋上 43.6m、機械室 46.5m）、正面に深い庇と池の広場"},
    {"key": "department_store_rooftop", "level": 4, "chance": 100, "intro": 1956,
     "note": "屋上に遊園地（観覧車・回転木馬。動かない）のある百貨店。白いタイルと横に連なる窓の 5 階建て、丸い角、奥に 3 階高い棟と赤い昇降機の塔（41.3m）"},
    {"key": "office_tower_twin", "level": 4, "chance": 100, "intro": 1988,
     "note": "赤い石の双子の塔の高層の事務所。2 階建ての低層部の上に、段々に細る高さの違う塔（銅の屋根の頂 48.6m と 41.4m）、角にガラスの吹き抜け"},
    {"key": "department_store_corner", "level": 4, "chance": 100, "intro": 1932, "retire": 1960,
     "note": "角に段々の八角の塔（44.2m）のある、石張りの 5 階建ての百貨店。赤い布の庇の飾り窓、正面の縦長の大窓、屋上に庭園と回転木馬"},
    {"key": "office_tower_curved", "level": 4, "chance": 100, "intro": 2003,
     "note": "前へふくらむ弧のガラスの塔を L 字の石の棟が包む高層の事務所（屋上 42.7m、塔屋 47.1m）。手前の弧に沿う低層部に店、屋上は庭"},
)


def ref(b, layout, y, x, winter, front=False):
    """絵の参照（<シート>.<行>.<列> と、512 のセルの位置合わせ）"""
    return f'"{b["key"]}.{(len(SEASONS) * front + winter) * N + y}.{layout * N + x},-128,-128"'


def images(b, front=False):
    """backimage か frontimage の中身の行"""
    out = []
    for d in range(LAYOUTS):
        out.append(f"  {d}:")
        for y in range(N):
            out.append(f"    {y}:")
            for x in range(N):
                out.append(f"      {x}: {{0: {{0: {{" + ", ".join(f"{s}: {ref(b, d, y, x, s == 2, front)}" for s in range(4)) + "}}}")
    return out


def table(b):
    return "\n".join([
        "# 2x2 升の大きな市内建築物。この表は draw_large_buildings.py が、PNG は blender/render_large_buildings.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。",
        "obj: building",
        f"name: pak256_{b['key']}",
        "copyright: pak256.LongScale チーム",
        f"# {b['note']}",
        "type: com",
        f"level: {b['level']}",
        f"chance: {b['chance']}",
        f"intro_year: {b['intro']}",
        *([f"retire_year: {b['retire']}"] if "retire" in b else []),
        "# 下の地面（気候・雪）は本体に描かせる（docs/buildings.md）",
        "needs_ground: 1",
        f"cell_size: {CELL}",
        f"dims: {N},{N},{LAYOUTS}",
        "backimage:        # backimage[配置 0 南・1 東・2 北・3 西][y][x][高さ][コマ][季節 0〜3。0・1・3 = 夏、2 = 雪]",
        *images(b),
        "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ",
        *images(b, front=True)]) + "\n"


def main():
    for b in BUILDINGS:
        with open(os.path.join(HERE, f"{b['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(b))
        print(f"[large_buildings] {b['key']}.yaml を書いた", flush=True)


if __name__ == "__main__":
    main()
