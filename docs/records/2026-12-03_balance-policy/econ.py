"""#346: 車両ごとの 1 タイルあたりの収支（本体の式。docs/balance.md の 2 章）を出す。MIT License。

    python -X utf8 docs/records/2026-12-03_balance-policy/econ.py

記録（docs/records/2026-12-03_balance-policy.md）の 2.2 の表を Markdown で書き出す。値は 2026-12-03 の objects/ と pak128 の dat から写した。
"""
# 貨物: value, speed_bonus（pak256 = pak128）
GOODS = {"Passagiere": (14, 18), "Post": (16, 15), "Kohle": (32, 0), "Holz": (50, 0), "Moebel": (50, 12)}
# speedbonus.tab（pak256 = pak128）
SB = {"road": [(1920, 30), (1950, 50), (1970, 70), (2020, 100)],
      "track": [(1903, 48), (1950, 85), (2040, 210)],
      "water": [(1900, 24), (1972, 33)],
      "air": [(1925, 150), (1942, 220), (1966, 400)],
      "monorail_track": [(1949, 50), (1950, 60)],
      "tram_track": [(1940, 50), (1970, 70)]}


def ref_speed(wt, year):
    b = SB[wt]
    if year < b[0][0]:
        return b[0][1]
    for (y0, s0), (y1, s1) in zip(b, b[1:]):
        if y0 <= year < y1:
            return s0 + (s1 - s0) * (year - y0) // (y1 - y0)
    return b[-1][1]


def factor(good, kmh, wt, year):
    value, bonus = GOODS[good]
    base = 100 * kmh // ref_speed(wt, year) - 100
    return value * max(125, 1000 + base * bonus)


def tiles_per_month(kmh):
    # kmh_to_speed = kmh*64/5、bits_per_month 19 → speed >> 1
    return ((kmh << 6) // 5 + 1) >> 1


# 名前, 種類, 貨物, length, payload, speed, cost, runningcost, 道の制限（km/h。None は無し）
# 編成の単位で見る: 動力車 + 付随の車両は別に組む
UNITS = [
    ("バス", "road", "Passagiere", 9, 70, 60, 661000, 39, 40),
    ("郵便のトラック", "road", "Post", 6, 44, 60, 863000, 38, 40),
    ("石炭のトラック", "road", "Kohle", 8, 12, 55, 384000, 24, 120),
    ("長物用のトラック", "road", "Holz", 8, 18, 60, 1051000, 46, 120),
    ("混載用のトラック", "road", "Moebel", 8, 18, 60, 1651000, 58, 120),
    ("気動車 1 両", "track", "Passagiere", 12, 80, 90, 8959000, 221, None),
    ("気動車 + 付随車", "track", "Passagiere", 24, 160, 90, 8959000 + 1894000, 221 + 28, None),
    ("機関車 + 石炭の貨車 6", "track", "Kohle", 8 + 30, 138, 75, 52555000 + 6 * 522000, 264 + 6 * 9, None),
    ("路面電車", "tram_track", "Passagiere", 7, 72, 50, 1308000, 55, None),
    ("旅客船", "water", "Passagiere", 18, 300, 37, 800000, 915, None),
    ("貨物船", "water", "Kohle", 22, 165, 25, 2101315, 573, None),
    ("モノレール", "monorail_track", "Passagiere", 9, 82, 100, 482000, 29, None),
    # 比べ: pak128 の 1930 年ごろの車両（length は dat に無ければ makeobj の既定 8）
    ("[128] Twin_Coach_40（1930）", "road", "Passagiere", 8, 40, 45, 839000, 63, 40),
    ("[128] RVg_Type_S_Bulk（1936）", "road", "Kohle", 8, 8, 48, 226000, 16, 120),
    ("[128] RVg_Type_S_Post（1936）", "road", "Post", 8, 40, 50, 735000, 48, 40),
    ("[128] T_104（1940）", "tram_track", "Passagiere", 7, 60, 60, 1463000, 54, None),
    ("[128] 気動車 VT98 + 付随車（1952）", "track", "Passagiere", 16, 160, 90, 8959000 + 1894000, 221 + 28, None),
]

YEAR = 1930
print("| 編成 | length | 定員 | 定員 / 16 単位 | 速さ | ボーナスの速さ | 基準 | 満員の運賃 / タイル | 走る費用 / タイル | 釣り合う乗車率 | 満員で元が取れるタイル | 1 か月に走れるタイル | 乗車率 50%・走る時間 50% で元が取れる年 |")
print("|" + "---|" * 13)
for name, wt, good, length, pay, kmh, cost, rc, limit in UNITS:
    bkmh = min(kmh, limit) if limit else kmh
    rev = factor(good, bkmh, wt, YEAR) * pay / 3000  # 1/100 単位、1 タイル
    be = rc / rev
    payback_tiles = cost / (rev - rc)
    tpm = tiles_per_month(bkmh)  # 道の制限で走る（出力と重さで出せる速さは入れていない）
    net_month = (0.5 * rev - rc) * tpm * 0.5
    years = cost / net_month / 12 if net_month > 0 else float("inf")
    print(f"| {name} | {length} | {pay} | {pay * 16 / length:.0f} | {kmh} | {bkmh} | {ref_speed(wt, YEAR)} | {rev:.0f} | {rc} | {be:.0%} | {payback_tiles:,.0f} | {tpm} | {years:.1f} |")
