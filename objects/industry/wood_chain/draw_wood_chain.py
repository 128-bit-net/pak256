"""植林地・製材所・家具工場・家具店の表を書き出す（docs/industry.md）。MIT License。絵は Blender が描く（blender/render_*.py）。

- 連鎖は 植林地 → 製材所 → 家具工場 → 家具店（貨物は Holz・Bretter・Moebel。docs/goods.md）。
- 座標とシートの並び、描く部品、表を書く部品は ../industry_art.py。夏と雪の 2 枚を持つ。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/industry/wood_chain/draw_wood_chain.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_A = os.path.join(os.path.dirname(HERE), "industry_art.py")
_spec = importlib.util.spec_from_file_location("industry_art", _A)
art = importlib.util.module_from_spec(_spec)
sys.modules["industry_art"] = art
_spec.loader.exec_module(art)

SNOW = (213, 218, 224)  # 暗くした雪の地面（#233）になじむ明るさ。前は (232, 237, 244) で、地面より +34 浮いた（#267・#281）
SOIL = (132, 112, 78)
GRAVEL = (162, 152, 132)
CONCRETE = (166, 164, 158)
ASPHALT = (104, 104, 108)
LINE = (214, 214, 208)
TRUNK = (112, 82, 56)
BARK = (122, 88, 58)
CUT = (206, 168, 112)  # 丸太の切り口
LUMBER = (210, 172, 110)
GLASS = (96, 124, 150)


class Scene:
    """1 つの産業の物を集めて、奥（x + y が小さい）から順に描く。雪のときは屋根と地面を白くする。"""

    def __init__(self, tile, snow):
        self.t, self.snow = tile, snow
        self.items = []

    def top(self, rgb):
        return SNOW if self.snow else rgb

    def ground(self, w, d, rgb, z=0.2):
        """敷地の地面。ほかの物より先に描く。"""
        self.t.box(0, w, 0, d, 0, z, rgb, self.top(rgb))

    def mark(self, x0, x1, y0, y1, rgb):
        """地面の上の面（道・白線）。雪のときは描かない。"""
        if not self.snow:
            self.t.box(x0, x1, y0, y1, 0.2, 0.25, rgb, rgb)

    def box(self, x0, x1, y0, y1, z0, z1, wall, roof=None, key=None):
        """箱。roof を省くと、屋根は雪のときに白くなる壁の色。"""
        top = self.top(wall if roof is None else roof)
        self.items.append((x0 + y0 if key is None else key, len(self.items),
                           lambda: self.t.box(x0, x1, y0, y1, z0, z1, wall, top)))

    def raw(self, x0, x1, y0, y1, z0, z1, wall, roof, key):
        """雪でも色を変えない箱（窓・看板・切り口）。key は重ねる相手より後にする。"""
        self.items.append((key, len(self.items), lambda: self.t.box(x0, x1, y0, y1, z0, z1, wall, roof)))

    def draw(self):
        for _, _, fn in sorted(self.items, key=lambda i: i[:2]):
            fn()


def tree(s, x, y, h, r, green):
    """針葉樹。幹と、上へ向けて小さくなる 3 段の葉。h は高さ、r は一番下の葉の半分の幅（m）。"""
    k = x + y
    s.raw(x - 0.3, x + 0.3, y - 0.3, y + 0.3, 0.2, h * 0.3, TRUNK, TRUNK, k)
    for i, w in enumerate((1.0, 0.68, 0.36)):
        z0, z1 = h * (0.3 + 0.7 * i / 3), h * (0.3 + 0.7 * (i + 1) / 3)
        a = r * w
        c = art.db.shade(green, 1.0 + 0.1 * i)
        s.box(x - a, x + a, y - a, y + a, z0, z1, c, art.db.shade(c, 1.18), key=k)


def logs(s, x0, x1, y0, n, rows, d=1.1):
    """x の向きに寝かせた丸太の山。手前から n 本を並べ、上の段ほど 1 本ずつ減らす。右の端は切り口の色。"""
    for level in range(rows):
        for i in range(n - level):
            y = y0 + level * d / 2 + i * d
            z = 0.2 + level * d * 0.8
            k = x0 + y0 + level * 0.1 + i * 0.001
            s.box(x0, x1, y, y + d * 0.86, z, z + d * 0.8, BARK, art.db.shade(BARK, 1.2), key=k)
            s.raw(x1 - 0.05, x1 + 0.12, y + d * 0.1, y + d * 0.76, z + d * 0.08, z + d * 0.72, CUT, CUT, k + 0.0005)


def stack(s, x0, x1, y0, y1, h):
    """板の束。桟を挟んで段に積む。"""
    layers = max(1, int(h / 0.9))
    for i in range(layers):
        z0 = 0.2 + i * 0.9
        s.box(x0, x1, y0, y1, z0, z0 + 0.7, LUMBER, art.db.shade(LUMBER, 1.1), key=x0 + y0 + i * 0.001)


def windows(s, x0, x1, y, z0, z1, n, key):
    """南西の面（y = 一定）に n 枚の窓を並べる。"""
    step = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * step + step * 0.18
        s.raw(a, a + step * 0.64, y, y + 0.15, z0, z1, GLASS, GLASS, key)


def windows_se(s, x, y0, y1, z0, z1, n, key):
    """南東の面（x = 一定）に n 枚の窓を並べる。"""
    step = (y1 - y0) / n
    for i in range(n):
        a = y0 + i * step + step * 0.18
        s.raw(x, x + 0.15, a, a + step * 0.64, z0, z1, GLASS, GLASS, key)


# ---- 植林地（3x3 タイル = 79.2m 四方）。区画ごとに育ちの違う針葉樹・作業の道・作業小屋・伐った丸太 ----

def scene_forest(t, snow):
    s = Scene(t, snow)
    s.ground(79.2, 79.2, SOIL)
    s.mark(0, 79.2, 36.5, 41.5, GRAVEL)  # 区画の間の作業の道
    s.mark(36.5, 41.5, 41.5, 79.2, GRAVEL)
    old = (54, 96, 62)
    young = (92, 134, 66)

    def grove(x0, y0, cols, rows, step, h, r, green):
        for j in range(rows):
            for i in range(cols):
                # 規則どおりの並びに、高さだけ少し差を付ける
                tree(s, x0 + i * step, y0 + j * step, h * (1.0 - 0.08 * ((i + 2 * j) % 3)), r, green)

    grove(5.0, 5.0, 5, 5, 6.6, 11.0, 2.8, old)  # 左奥: 育った木
    grove(45.0, 4.5, 7, 7, 4.9, 6.0, 1.8, young)  # 右奥: 若い木
    grove(4.5, 46.0, 8, 7, 4.2, 2.8, 1.2, young)  # 左手前: 苗
    s.box(46, 55, 45, 52, 0.2, 4.0, (150, 112, 78), (102, 80, 66))  # 作業小屋
    windows(s, 47, 54, 52, 1.2, 2.6, 3, 46 + 52)
    logs(s, 60, 73, 47, 6, 3)
    logs(s, 60, 73, 57, 5, 2)
    grove(47.0, 68.0, 5, 2, 6.6, 9.0, 2.4, old)  # 右手前: 育った木
    s.draw()


FOREST = dict(
    key="forest_plantation", name="pak256_forest_plantation", w=3, h=3, seasons=2, scene=scene_forest,
    lit=True,
    png_by="blender/render_forest_plantation.py",  # 絵は Blender（#883）。ここは表だけ書く（scene_forest は使わない）
    dat={
        "location": "Land", "mapcolor": 87, "distributionweight": 1,
        "outputgood": ["Holz"], "outputcapacity": [300],
        # pak128 は生産量 20・幅 30 に、畑 1 枚ごとの 2 が足される（最低 10 枚）。畑を付けないので、その分を足した
        "productivity": 40, "range": 30,
        "electricity_amount": 0, "electricity_boost": 0,
        "mail_demand": 0, "mail_boost": 0, "passenger_demand": 2, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1600,
    },
    note="植林地。育ちの違う針葉樹の区画・伐った跡・丸太の積み場・積み込み機とトラック・作業小屋。3x3 タイル。値は pak128 の ForestPlantation を目安にした（畑は付けない）",
)


# ---- 製材所（2x2 タイル = 52.8m 四方）。丸太置き場・製材の建屋・乾燥の上屋・端材を燃やすボイラーの煙突 ----

SAW_CHIMNEY = (45, 47.4, 6, 8.4, 16.0)  # 煙突の x0, x1, y0, y1（m）と上端の高さ（m）


def scene_sawmill(t, snow):
    s = Scene(t, snow)
    s.ground(52.8, 52.8, GRAVEL)
    s.box(5, 33, 7, 21, 0.2, 7.0, (170, 126, 84), (112, 116, 120))  # 製材の建屋
    s.box(5, 33, 11.5, 16.5, 7.0, 8.4, (170, 126, 84), (92, 96, 100), key=5 + 7 + 0.5)  # 越屋根
    windows(s, 7, 31, 21, 2.2, 4.4, 6, 5 + 7 + 1)
    s.box(38, 48, 10, 19, 0.2, 5.0, (150, 96, 76), (96, 92, 90))  # ボイラー室
    x0, x1, y0, y1, z = SAW_CHIMNEY
    s.raw(x0, x1, y0, y1, 0.2, z, (118, 112, 108), (70, 66, 64), x0 + y0)  # 煙突
    logs(s, 4, 19, 29, 7, 3)  # 丸太置き場
    logs(s, 4, 19, 40, 8, 3)
    s.box(27, 49, 27, 28, 0.2, 4.2, (120, 126, 132), (120, 126, 132))  # 乾燥の上屋の奥の壁
    for j, y in enumerate((29.0, 33.0)):
        for i, x in enumerate((28.0, 35.0, 42.0)):
            stack(s, x, x + 5.6, y, y + 2.8, 2.7 - 0.9 * ((i + j) % 2))
    for x in (28.0, 38.0):
        for y in (41.0, 46.0):
            stack(s, x, x + 8.0, y, y + 3.2, 1.8)  # 出荷を待つ板
    s.draw()


SAWMILL = dict(
    key="sawmill", name="pak256_sawmill", w=2, h=2, seasons=2, scene=scene_sawmill,
    lit=True,
    png_by="blender/render_sawmill.py",  # 絵は Blender（#832）。ここは表だけ書く（scene_sawmill は使わない。煙突の寸法 SAW_CHIMNEY は表の煙の位置に使う）
    chimney=SAW_CHIMNEY,  # 煙突を持つ物は寸法を持つ。tools/test_smoke.py が、表の煙の位置と合うかを見る
    dat={
        "location": "Land", "mapcolor": 190, "distributionweight": 1,
        "productivity": 100, "range": 160,
        "electricity_amount": 50, "electricity_boost": 1000,
        "mail_demand": 5, "mail_boost": 200, "passenger_demand": 20, "passenger_boost": 500,
        "inputgood": ["Holz"], "inputcapacity": [3000], "inputsupplier": [0], "inputfactor": [125],
        "outputgood": ["Bretter"], "outputcapacity": [500],
        "needs_ground": 1, "intro_year": 1780,
        # 煙（objects/smoke/。docs/smoke.md）
        "smoke": "pak256_smoke_chimney",
        "smoketile": {0: art.smoke_place(SAW_CHIMNEY)[0]},
        "smokeoffset": {0: art.smoke_place(SAW_CHIMNEY)[1]},
        "smokeuplift": 14, "smokelifetime": 6000,
    },
    note="製材所。丸太置き場・製材の建屋・乾燥の上屋・ボイラーの煙突（16m）。2x2 タイル。値は pak128 の Saegewerk を目安にした",
)


# ---- 家具工場（2x2 タイル = 52.8m 四方）。天窓の並ぶ工場の棟・2 階建ての事務所・積み出し場・板の束 ----

def scene_furniture_factory(t, snow):
    s = Scene(t, snow)
    s.ground(52.8, 52.8, CONCRETE)
    wall, roof = (202, 190, 164), (124, 104, 96)
    s.box(6, 46, 6, 28, 0.2, 8.0, wall, roof)  # 工場の棟
    for i in range(5):
        x = 9 + i * 7.6
        s.box(x, x + 3.6, 8, 26, 8.0, 9.6, (110, 134, 156), (136, 140, 146), key=6 + 6 + 0.5 + i * 0.01)  # 天窓
    windows(s, 8, 44, 28, 2.4, 4.6, 8, 6 + 6 + 1)
    windows_se(s, 46, 8, 26, 2.4, 4.6, 4, 6 + 6 + 1)
    s.box(7, 21, 35, 46, 0.2, 7.2, (176, 120, 96), (110, 106, 102))  # 事務所
    for z in (1.2, 4.2):
        windows(s, 8, 20, 46, z, z + 1.8, 5, 7 + 35 + 1)
        windows_se(s, 21, 36, 45, z, z + 1.8, 3, 7 + 35 + 1)
    s.box(27, 47, 28, 31, 4.0, 4.5, (150, 154, 160), (140, 144, 150))  # 積み出し場のひさし
    for i in range(3):
        s.raw(29 + i * 6, 33 + i * 6, 28, 28.15, 0.2, 3.4, (92, 96, 104), (92, 96, 104), 27 + 28 - 0.5)  # 戸口
    for i, x in enumerate((29.0, 34.0, 39.0)):
        s.box(x, x + 3.0, 36, 39, 0.2, 1.8 + 0.6 * (i % 2), (178, 140, 96), (196, 160, 112))  # 荷
    for x in (27.0, 37.0):
        stack(s, x, x + 8.0, 43, 46.4, 2.7)  # 入荷した板
    s.draw()


FURNITURE_FACTORY = dict(
    key="furniture_factory", name="pak256_furniture_factory", w=2, h=2, seasons=2, scene=scene_furniture_factory,
    lit=True,
    png_by="blender/render_furniture_factory.py",  # 絵は Blender（#887）。ここは表だけ書く（scene_furniture_factory は使わない）
    dat={
        "location": "City", "mapcolor": 186, "distributionweight": 1,
        "productivity": 180, "range": 300,
        "electricity_amount": 30, "electricity_boost": 1000,
        "mail_demand": 10, "mail_boost": 200, "passenger_demand": 20, "passenger_boost": 500,
        "inputgood": ["Bretter"], "inputcapacity": [800], "inputsupplier": [0], "inputfactor": [110],
        "outputgood": ["Moebel"], "outputcapacity": [200],
        "needs_ground": 1, "intro_year": 1836,
    },
    note="家具工場。のこぎり屋根 5 連の棟・2 階建ての事務所・家具の並ぶ荷台・板の束。2x2 タイル。値は pak128 の Moebelfabrik を目安にした",
)


# ---- 家具店（2x2 タイル = 52.8m 四方）。街の大きな店。看板の帯・入口のひさし・駐車場 ----

def scene_furniture_store(t, snow):
    s = Scene(t, snow)
    s.ground(52.8, 52.8, ASPHALT)
    wall = (216, 206, 188)
    sign = (150, 62, 66)
    s.box(5, 45, 5, 31, 0.2, 9.0, wall, (128, 130, 134))  # 店の棟
    s.raw(5, 45.2, 31, 31.2, 6.4, 8.4, sign, sign, 5 + 5 + 1)  # 看板の帯（南西の面）
    s.raw(45, 45.2, 5, 31, 6.4, 8.4, sign, sign, 5 + 5 + 1)  # 看板の帯（南東の面）
    for i in range(6):
        x = 12 + i * 4.4
        s.raw(x, x + 2.6, 31.2, 31.35, 6.8, 8.0, (238, 226, 190), (238, 226, 190), 5 + 5 + 2)  # 看板の文字の代わりの印
    windows(s, 6, 44, 31, 0.8, 3.4, 12, 5 + 5 + 1)
    windows_se(s, 45, 8, 28, 3.6, 5.4, 5, 5 + 5 + 1)
    s.box(19, 31, 31, 35, 3.8, 4.4, sign, (170, 90, 92))  # 入口のひさし
    s.box(12, 20, 11, 17, 9.0, 10.4, (170, 172, 176), (150, 152, 156), key=5 + 5 + 3)  # 屋上の設備
    for i in range(10):
        x = 6 + i * 4.4
        s.mark(x, x + 0.25, 40, 47, LINE)  # 駐車の枠の線
    s.mark(6, 45.85, 40, 40.25, LINE)
    for i, c in ((0, (196, 70, 66)), (2, (222, 222, 224)), (3, (70, 96, 150)), (6, (80, 84, 90))):
        x = 6.9 + i * 4.4
        s.box(x, x + 2.6, 41.2, 46, 0.4, 1.4, c, art.db.shade(c, 1.15))  # 客の車
        s.box(x + 0.2, x + 2.4, 42.4, 44.8, 1.4, 2.1, GLASS, art.db.shade(c, 1.15), key=x + 41.2 + 0.1)
    s.draw()


FURNITURE_STORE = dict(
    key="furniture_store", name="pak256_furniture_store", w=2, h=2, seasons=2, scene=scene_furniture_store,
    lit=True,
    # 屋上の室外機の羽根が回る。コマは 4。室外機のあるタイル（描いた絵でコマの違うタイル）
    anim={"phases": 4, "time": 200, "tiles": [(0, 0), (1, 0)]},
    png_by="blender/render_furniture_store.py",  # 絵は Blender（#887）。ここは表だけ書く（scene_furniture_store は使わない）
    dat={
        "location": "City", "mapcolor": 137, "distributionweight": 1,
        "productivity": 420, "range": 120,
        "electricity_amount": 0, "electricity_boost": 0,
        "mail_demand": 20, "mail_boost": 500, "passenger_demand": 70, "passenger_boost": 1200,
        "inputgood": ["Moebel"], "inputcapacity": [800], "inputsupplier": [0], "inputfactor": [100],
        "needs_ground": 1, "intro_year": 1940,
    },
    note="家具店。2 階建ての陳列窓の店・奥の倉庫と荷さばき場・大きな椅子の飾り・駐車場。2x2 タイル。値は pak128 の Moebelhaus を目安にした（受けるのは家具だけ）",
)

OBJECTS = [FOREST, SAWMILL, FURNITURE_FACTORY, FURNITURE_STORE]


def main():
    art.write(HERE, OBJECTS, "draw_wood_chain.py")


if __name__ == "__main__":
    main()
