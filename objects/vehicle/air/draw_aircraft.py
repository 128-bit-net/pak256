"""旅客機の表を書き出す（docs/airport.md・#155）。MIT License。
絵は各物の blender/render_<物>.py が Blender で描く（docs/blender-art.md・#766・#767）。ここでは表だけを書く。他の pak の絵は使わない。

- 大きさは実物比例（docs/standards.md の 4 章「船・飛行機」。車両の「手本の 2 倍」は当てはめない）。手本の実物は Junkers Ju 52
  （長さ 18.9m・翼の幅 29.25m・高さ 4.5m）。胴は実物の長さ ÷ 1.65（`vehicles.length_units`）× 1.65m に描く。
  翼の幅と高さも実物の値に倍率を掛けない。
- 表の `length` は、その長さ（`length_of`）を STOP_LENGTH_MAX（16 = 1 升）で頭打ちにした値（#697）。本体は停留所の長さ（升の数 × 16）
  より長い車両を積まず、`pak256_airport`・大型の駐機場の停留所は 1 升（長くする手は見つかっていない）なので、16 を超えると旅客を積めない。
  絵の大きさ・基準点は `length_of` のまま（docs/airport.md・docs/standards.md の 4 章）。
- 描画位置は、胴の真ん中を基準点に置く。飛行機は車線のずれが無いので、道の中心に描く。
  大型機（#525）は #501 の判断 342、小型機は #560 の判断 407 で、胴の真ん中にそろえた（小型機は前は機首が基準点だった）。
- 翼の幅が 1 タイルを超えるので、512 のセルに描く（cell_size と位置合わせ -128,-128）。大型機は 1024 のセル（-384,-384）。
- 影は描かない。飛んでいる間の影は、本体が同じ絵を黒の半透明で地面に描く。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/vehicle/air/draw_aircraft.py
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

CELL = 512

# 値は pak128 の Junkers Ju 52 の機能上の数値（docs/airport.md の表）。登場年だけ pak256 の開始年。runningcost だけ手本の 65 から 55 に下げた（#731）
SPEC = dict(
    name="pak256_airliner", line="narrow", dir="airliner", stem="airliner", engine_type="diesel", sound="pak256_airplane.wav",
    payload=18, speed=211, power=1599, weight=7, gear=50, cost=2110146, runningcost=55, intro_year=1930,
    retire_year=1936,  # L*（90 升）が 100% を超え始める年（1936 年 3 月。後継は 1935 年の DC-3。docs/vehicle-eras.md の 3.5。#732。#697 では 1957 年、#678 では 1965 年だった）
    real_length_m=18.9, real_span_m=29.25,  # Junkers Ju 52 の実物の長さと翼の幅
)


# 表の length の上限。1 升（16）。停留所に積めるのは、停留所の長さに収まる車両だけ（本体の convoi_t::hat_gehalten）で、
# 飛行機の停留所は 1 升（行き止まり型で、長くする手は見つかっていない）。絵は length_of の実物の長さで描く（#697）
STOP_LENGTH_MAX = 16


def length_of(spec=SPEC):
    """実物の長さ ÷ 1.65 を丸めた升の数（絵の胴の長さ。表の length ではない）。"""
    return V.length_units(spec["real_length_m"])


def table_length(spec=SPEC):
    """表の length: 絵の長さ（length_of）を 1 升（STOP_LENGTH_MAX）で頭打ちにした値。"""
    return min(length_of(spec), STOP_LENGTH_MAX)


# 大型機（#525）。777-300ER 級の実物の寸法（長さ 73.9m・翼の幅 64.8m・高さ 18.5m）。値は pak128 の Boeing 777-300 の機能上の数値（判断 381）。runningcost だけ手本の 1994 から 1440 に下げた（#731）
LARGE = dict(
    name="pak256_airliner_large", line="wide", dir="airliner_large", stem="airliner_large", cell=1024,
    engine_type="diesel", sound="pak256_airplane.wav",
    payload=450, speed=905, power=30200, weight=161, gear=80, cost=170830700, runningcost=1440, intro_year=1998,
    retire_year=2021,  # L*（90 升）が 100% を超え始める年（2020 年 8 月。後継は 2018 年の A350-900。docs/vehicle-eras.md の 3.5。#732）
    real_length_m=73.9, real_span_m=64.8, real_height_m=18.5,
)

# 中型の広胴機（#732 の見本）。1974 年ごろの Airbus A300B4 級の実物の寸法（長さ 53.62m・翼の幅 44.84m・高さ 16.53m）。
# 値は pak128 の Airbus A300-B4 の機能上の数値。登場年は窓をつなぐために 1975 年にした。runningcost だけ手本の 1518 から 1060 に下げた（#731 と同じ決まり。#732）
A300 = dict(
    name="pak256_airliner_a300", line="wide", dir="airliner_a300", stem="airliner_a300", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav", family="large",
    yaml_comment="# 中型の広胴機（A300B4 級・胴の真ん中が基準点。#732）。値は pak128 の Airbus A300-B4 の機能上の数値。登場年を 1975 年に、runningcost だけ 1518 → 1060 に（登場年の L*（90 升）80%。#731 と同じ決まり。docs/airport.md）。",
    payload=266, speed=913, power=13500, weight=90, gear=75, cost=115664600, runningcost=1060, intro_year=1975,
    retire_year=2004,  # L*（90 升）が 100% を超え始める年。後継は 1998 年の大型旅客機（docs/vehicle-eras.md の 3.5。#732）
    real_length_m=53.62, real_span_m=44.84, real_height_m=16.53,
)


# 中型のジェット旅客機（#678）。1958 年ごろの Boeing 707-120 級の実物の寸法（長さ 44.07m・翼の幅 39.9m・高さ 12.93m）。
# 値は pak128 の Boeing 707-120 の機能上の数値。速さだけ 972 → 880km/h に下げた（今の大型旅客機 905km/h より遅くする。issue #678）。runningcost も手本の 1945 から 1250 に下げた（#731）
JET = dict(
    name="pak256_airliner_jet", line="narrow", dir="airliner_jet", stem="airliner_jet", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    payload=179, speed=880, power=10500, weight=56, gear=70, cost=122154700, runningcost=1250, intro_year=1958,
    retire_year=1967,  # L*（90 升）が 100% を超え始める年（1966 年 9 月。後継は 1966 年の 727-100。docs/vehicle-eras.md の 3.5。#732）
    real_length_m=44.07, real_span_m=39.9, real_height_m=12.93,
)
PROP = dict(
    name="pak256_airliner_prop", line="narrow", dir="airliner_prop", stem="airliner_prop", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    payload=102, speed=507, power=6800, weight=25, gear=65, cost=18562300, runningcost=560, intro_year=1947,
    retire_year=1953,  # L*（90 升）が 100% を超え始める年（1953 年 3 月。後継は 1952 年の Comet・1958 年の jet。docs/vehicle-eras.md の 3.5。#732。#697 では 1965 年だった）
    real_length_m=32.18, real_span_m=35.81, real_height_m=8.66,
)
def yaml_text(spec=SPEC):
    length = table_length(spec)
    stem = spec["stem"]
    cell = spec.get("cell", CELL)
    pad = (cell - V.CELL) // 2
    lines = [
        spec.get("yaml_head", f"# 旅客機。この表は ../draw_aircraft.py、PNG は blender/render_{stem}.py が書き出す（{'#766' if spec in (SPEC, PROP, DC3, CONSTELLATION) else '#767'}）。直すときはスクリプトを直して流し直す。"),
        spec["yaml_comment"] if "yaml_comment" in spec else
        "# 値は pak128 の Junkers Ju 52 の機能上の数値。runningcost だけ 65 → 55（#731。docs/airport.md）。" if spec is SPEC else
        "# 中型ジェット機（707-120 級・胴の真ん中が基準点。#678）。値は pak128 の Boeing 707-120 の機能上の数値。速さだけ 972 → 880km/h、runningcost だけ 1945 → 1250（#731。docs/airport.md）。" if spec is JET else
        "# プロペラの旅客機の世代 2（DC-6 級・胴の真ん中が基準点。#697）。値は pak128 の Douglas DC-6 の機能上の数値。runningcost だけ 700 → 560（#731。docs/airport.md）。" if spec is PROP else
        "# 大型機（777-300ER 級・胴の真ん中が基準点。#525）。値は pak128 の Boeing 777-300 の機能上の数値。runningcost だけ 1994 → 1440（#731。docs/airport.md）。",
        *vehicle_art.dat_lines(spec, "air", length, cell_size=cell, freight=spec.get("freight", "Passagiere")),
        "constraint:       # 1 機で飛ぶ（前にも後ろにもつながない）",
        "  prev: {0: none}",
        "  next: {0: none}",
        "emptyimage:       # 向きごとの絵（画像名,x の位置合わせ,y の位置合わせ）",
    ]
    offset = spec.get("stop_offset", {})
    if offset:
        lines.insert(-1, "# 位置合わせは、乗り場の停まる丸に合わせる仮の対応（値と理由は ../draw_aircraft.py の ROTOR_STOP_OFFSET。#1168・#1197）")
    if length < length_of(spec):
        i = lines.index(f"length: {length}")
        lines[i] += "  # 停留所（1 升）に積める上限。絵の胴は実物の長さ（docs/standards.md の 4 章）"
    def ref(row, i):
        x, y = offset.get(V.DIRECTIONS[i], (0, 0))
        return f"\"{stem}.{row}.{i},{x - pad},{y - pad}\""

    lines += [f"  {direction}: {ref(0, i)}" for i, direction in enumerate(V.DIRECTIONS)]
    lines += vehicle_art.freight_lines(ref, has_image=spec.get("loaded", False), comment=spec.get("freight_comment", "コンテナをつかんだ絵（1 行）"))
    return "\n".join(lines) + "\n"


# ---------------- 足した機（#732）の仕様 ----------------
# 値は pak128 の同じ機の機能上の数値。登場年は、世代の窓をつなぐために pak256 の側で決めた（docs/airport.md）。runningcost は手本から下げた
# 物がある（登場年の L*（90 升）が 80% になる値。#731 と同じ決まり。MD-90 だけ手本のまま）。絵は各物の blender/ が描く。
A350 = dict(
    name="pak256_airliner_a350", line="wide", dir="airliner_a350", stem="airliner_a350", cell=1024,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 大型の広胴機（A350-900 級・胴の真ん中が基準点。#732）。値は pak128 の Airbus A350-900 の機能上の数値。登場年を 2018 年に、runningcost だけ 1753 → 1060 に（登場年の L*（90 升）68%（ゲームの実測では 69%）。2021 年の基準の速さの跳ねの後も 100% 以下にするため。docs/airport.md）。",
    payload=420, speed=903, power=24650, weight=118, gear=80, cost=126493200, runningcost=1060, intro_year=2018,
    real_length_m=66.8, real_span_m=64.75, real_height_m=17.05,
)
MD90 = dict(
    name="pak256_airliner_md90", line="narrow", dir="airliner_md90", stem="airliner_md90", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 中型ジェット機（MD-90 級・胴の真ん中が基準点。#732）。値は pak128 の McDonnell Douglas MD-90 の機能上の数値のまま（手本の値で登場年の L*（90 升）が 72%）。登場年は pak128 の 1993 年。",
    payload=172, speed=811, power=8235, weight=35, gear=80, cost=38632150, runningcost=439, intro_year=1993,
    retire_year=2021,  # L*（90 升）が 100% を超え始める年（docs/airport.md。#732）
    real_length_m=46.5, real_span_m=32.87, real_height_m=9.33,
)


COMET = dict(
    name="pak256_airliner_comet", line="narrow", dir="airliner_comet", stem="airliner_comet", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# ジェット機の最初の世代（Comet 級・胴の真ん中が基準点。#732）。値は pak128 の De Havilland Comet の機能上の数値。runningcost だけ 580 → 421 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=56, speed=810, power=7200, weight=34, gear=70, cost=63855460, runningcost=421, intro_year=1952,
    retire_year=1960,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=28.35, real_span_m=35.0, real_height_m=8.7,
)
B727 = dict(
    name="pak256_airliner_727", line="narrow", dir="airliner_727", stem="airliner_727", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 中型ジェット機（727-100 級・胴の真ん中が基準点。#732）。値は pak128 の Boeing 727-100 の機能上の数値。登場年を 1966 年に、runningcost だけ 1202 → 833 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=149, speed=861, power=8000, weight=44, gear=75, cost=76034130, runningcost=833, intro_year=1966,
    retire_year=1971,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=40.59, real_span_m=32.92, real_height_m=10.36,
)
DC10 = dict(
    name="pak256_airliner_dc10", line="wide", dir="airliner_dc10", stem="airliner_dc10", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 広胴の 3 発機（DC-10 級・胴の真ん中が基準点。#732）。値は pak128 の McDonnell Douglas DC-10 の機能上の数値。runningcost だけ 1614 → 1168 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=250, speed=908, power=20500, weight=109, gear=80, cost=146814200, runningcost=1168, intro_year=1971,
    retire_year=1976,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=55.5, real_span_m=47.34, real_height_m=17.7,
)

DC3 = dict(
    name="pak256_airliner_dc3", line="narrow", dir="airliner_dc3", stem="airliner_dc3", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# プロペラの旅客機の世代（DC-3 級・胴の真ん中が基準点。#732）。値は pak128 の Douglas DC-3 の機能上の数値。登場年を 1935 年に、runningcost だけ 143 → 122 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=32, speed=274, power=1790, weight=9, gear=55, cost=3359493, runningcost=122, intro_year=1935,
    retire_year=1942,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=19.66, real_span_m=28.96, real_height_m=5.16,
)
CONSTELLATION = dict(
    name="pak256_airliner_constellation", line="narrow", dir="airliner_constellation", stem="airliner_constellation", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# プロペラの旅客機の世代（Constellation 級・胴の真ん中が基準点。#732）。値は pak128 の Lockheed Constellation の機能上の数値。登場年を 1942 年に、runningcost だけ 547 → 454 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=62, speed=547, power=9700, weight=36, gear=60, cost=27784230, runningcost=454, intro_year=1942,
    retire_year=1948,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=29.03, real_span_m=37.49, real_height_m=7.19,
)

PRODUCTION = (SPEC, LARGE, JET, PROP, A300, A350, DC3, CONSTELLATION, COMET, B727, DC10, MD90)

# 回転翼機の停まる所の位置合わせ（仮の対応・#1168。本体が升の中央で止めるようになったら外す: 128-bit-net/pak256#1197）。
# 本体は、南・東の辺につながる駅では機体を升の真ん中で止めるが、北・西の辺につながる駅では出口の辺（0.984 升）で止める。
# 東向き・南向きの絵を半升ほど後ろへ描いて、乗り場の停まる丸（升の中央）に合わせる。代わりに、地上で東向き・南向きの区間の角を
# 曲がる所では半升ほど跳んで見える（docs/airport.md）。値は向きごとの (x, y)（画面の px。正は右・下）。飛行機（固定翼）には入れない。
ROTOR_STOP_OFFSET = dict(s=(62, -31), w=(0, 0), sw=(31, -16), se=(0, -31), n=(0, 0), e=(-62, -31), ne=(-31, -16), nw=(0, 0))
# 旅客ヘリは絵の胴が基準点より前寄りなので、2.16m 後ろへ下げる分を足す
HELICOPTER_BACK = dict(s=(10, -5), w=(10, 5), sw=(10, 0), se=(0, -5), n=(-10, 5), e=(-10, -5), ne=(-10, 0), nw=(0, 5))

# 旅客ヘリコプター（#1081）。実物は Bell 212 級（1968 年・乗客 14 人・そりの脚）。pak128 にヘリは無いので、値は自分で決めた:
# payload・weight・登場年は実物、runningcost は L*（90 升）が 64%。cost は docs/balance.md の 1.2（手本の無い車両）で、元が取れる年 8.0 年。
# 速さ 220km/h は飛行機の基準の速さ（1968 年で 433km/h）の半分ほどで、運賃は下限のまま変わらないので、引退年は置かない（docs/airport.md）
HELICOPTER = dict(
    name="pak256_helicopter", line="rotor", dir="helicopter", stem="helicopter", cell=256, engine_type="diesel", sound="pak256_airplane.wav",
    yaml_head="# 旅客ヘリコプター。この表は ../draw_aircraft.py、PNG は blender/render_helicopter.py が書き出す（#1081）。直すときはスクリプトを直して流し直す。",
    yaml_comment="# Bell 212 級（胴の真ん中が基準点）。pak128 にヘリは無い。値の決め方は docs/airport.md。",
    payload=14, speed=220, power=1300, weight=5, gear=50, cost=73000, runningcost=3, intro_year=1968,
    real_length_m=13.2,
    stop_offset={d: (x + HELICOPTER_BACK[d][0], y + HELICOPTER_BACK[d][1]) for d, (x, y) in ROTOR_STOP_OFFSET.items()},
)
# 貨物ドローン（#1081）。差し渡し 4.2m の実物を 2 倍（8.4m）にした。pak128 にドローンは無いので、値は自分で決めた:
# 郵便 4、速さは実物の最高 80km/h 前後、runningcost は L*（90 升）が 65%。cost は docs/balance.md の 1.2（手本の無い車両）。
# 速さは飛行機の基準の速さより遅く、運賃は下限のまま変わらないので、引退年は置かない（docs/airport.md）
CARGO_DRONE = dict(
    name="pak256_cargo_drone", line="rotor", dir="cargo_drone", stem="cargo_drone", cell=256, engine_type="diesel", sound="pak256_airplane.wav",
    yaml_head="# 貨物ドローン。この表は ../draw_aircraft.py、PNG は blender/render_cargo_drone.py が書き出す（#1081）。直すときはスクリプトを直して流し直す。",
    yaml_comment="# 腕 8 本の機体（胴の真ん中が基準点）。pak128 にドローンは無い。値の決め方は docs/airport.md。",
    freight="Post", payload=4, speed=80, power=100, weight=1, gear=50, cost=12000, runningcost=1, intro_year=2025,
    real_length_m=8.4,
    stop_offset=ROTOR_STOP_OFFSET,
)
# 大型の貨物ドローン（#1169）。20 フィートのコンテナをつかむ 6 基の機体（差し渡し 11.1m）。pak128 にドローンは無いので、値は自分で決めた:
# 家具 16（コンテナに入る分類）、速さ 100km/h、runningcost は L*（90 升・κ 1.74）が 63%、cost は docs/balance.md の 1.2（手本の無い車両）で
# 元が取れる年 16.7 年。速さは飛行機の基準の速さより遅く、運賃は下限のまま変わらないので、引退年は置かない（docs/airport.md）
CARGO_DRONE_HEAVY = dict(
    name="pak256_cargo_drone_heavy", line="rotor", dir="cargo_drone_heavy", stem="cargo_drone_heavy", cell=256, engine_type="diesel",
    sound="pak256_airplane.wav", loaded=True,
    yaml_head="# 大型の貨物ドローン。この表は ../draw_aircraft.py、PNG は blender/render_cargo_drone_heavy.py が書き出す（#1169）。直すときはスクリプトを直して流し直す。",
    yaml_comment="# 回転翼 6 基の機体（胴の真ん中が基準点）。pak128 にドローンは無い。値の決め方は docs/airport.md。",
    freight="Moebel", payload=16, speed=100, power=600, weight=6, gear=50, cost=300000, runningcost=12, intro_year=2035,
    real_length_m=11.1,
    stop_offset=ROTOR_STOP_OFFSET,
)
ROTORCRAFT = (HELICOPTER, CARGO_DRONE, CARGO_DRONE_HEAVY)

# 小型の飛行船（#1713）。旅客機の出る前の空の旅客で、特定の機体は写さない pak256 の機体。
# pak128 に飛行船は無いので、値は自分で決めた（docs/airport.md の「飛行船」・docs/records/2026-12-31_airship.md）。
# 停車の位置の補正は、ゴンドラが地面に着くので、回転翼機と同じ値を入れる（胴の位置の分は足さない）。
AIRSHIP = dict(
    name="pak256_airship", line="airship", dir="airship", stem="airship", cell=512, engine_type="diesel", sound="pak256_airplane.wav",
    yaml_head="# 小型の飛行船。この表は ../draw_aircraft.py、PNG は blender/render_airship.py が書き出す（#1713）。直すときはスクリプトを直して流し直す。",
    yaml_comment="# 布張りの胴とゴンドラ（胴の真ん中が基準点）。pak128 に飛行船は無い。値の決め方は docs/airport.md の「飛行船」。",
    payload=20, speed=70, power=300, weight=8, gear=50, cost=100000, runningcost=4, intro_year=1910,
    retire_year=1940,
    real_length_m=46.2,
    stop_offset=ROTOR_STOP_OFFSET,
)
# 大型の飛行船（#1715）。定員の大きい、客の多い長い路線向けの旅客の飛行船。金属張りのしずく形で、特定の機体は写さない。
# 値は自分で決めた（docs/airport.md の「飛行船」・docs/records/2027-01-01_large-airship.md）。L*（90 升）は登場年 39%、引退の前の最大 100%（45 だと 1938 年の 12 月から 100% を超える）。
# 停車の位置の補正は小型と同じだが、sw・ne（斜めの飛行にしか出ない絵）は入れない（入れると胴が画面の帯の境で切れる）
AIRSHIP_LARGE = dict(
    name="pak256_airship_large", line="airship", dir="airship_large", stem="airship_large", cell=1024, engine_type="diesel", sound="pak256_airplane.wav",
    yaml_head="# 大型の飛行船。この表は ../draw_aircraft.py、PNG は blender/render_airship_large.py が書き出す（#1715）。直すときはスクリプトを直して流し直す。",
    yaml_comment="# 金属張りの胴と腹の中の客室（胴の真ん中が基準点）。値の決め方は docs/airport.md の「飛行船」。",
    payload=70, speed=120, power=1500, weight=30, gear=50, cost=600000, runningcost=39, intro_year=1928,
    retire_year=1940,
    real_length_m=66.0,
    stop_offset={**ROTOR_STOP_OFFSET, "sw": (0, 0), "ne": (0, 0)},
)
# 大型の貨物飛行船（#1715）。滑走路の要らない貨物の運び手で、胴の下の荷台にコンテナを吊る。値は自分で決めた（docs/airport.md の「飛行船」）。
# L*（90 升）は全期間 50%（速さが飛行機の基準より遅く、運賃は下限のまま）。引退年は置かない。停車の位置の補正は大型の旅客と同じ
AIRSHIP_CARGO = dict(
    name="pak256_airship_cargo", line="airship", dir="airship_cargo", stem="airship_cargo", cell=1024, engine_type="diesel",
    sound="pak256_airplane.wav", loaded=True, freight_comment="荷台にコンテナを積んだ絵（1 行）",
    yaml_head="# 大型の貨物飛行船。この表は ../draw_aircraft.py、PNG は blender/render_airship_cargo.py が書き出す（#1715）。直すときはスクリプトを直して流し直す。",
    yaml_comment="# 角ばった胴と尾の輪の翼、下の荷台のコンテナ（胴の真ん中が基準点）。値の決め方は docs/airport.md の「飛行船」。",
    freight="Moebel", payload=80, speed=80, power=2000, weight=40, gear=50, cost=1200000, runningcost=48, intro_year=2035,
    real_length_m=66.0,
    stop_offset={**ROTOR_STOP_OFFSET, "sw": (0, 0), "ne": (0, 0)},
)
AIRSHIPS = (AIRSHIP, AIRSHIP_LARGE, AIRSHIP_CARGO)

# 熱気球（#1714）。ごく遅い少人数の遊覧で、景観の物。特定の機体は写さない。pak128 に気球は無いので値は自分で決めた（docs/airport.md の「気球」）。
# 停車の位置の補正は、籠が地面に着くので、飛行船と同じく回転翼機の値を入れる。real_length_m は球の直径
BALLOON = dict(
    name="pak256_balloon", line="balloon", dir="balloon", stem="balloon", cell=512, engine_type="diesel", sound="pak256_balloon.wav",
    yaml_head="# 熱気球。この表は ../draw_aircraft.py、PNG は blender/render_balloon.py が書き出す（#1714）。直すときはスクリプトを直して流し直す。",
    yaml_comment="# 16 枚の布の球と籠（球の真ん中が基準点）。pak128 に気球は無い。値の決め方は docs/airport.md の「気球」。",
    payload=4, speed=20, power=50, weight=2, gear=50, cost=20000, runningcost=1, intro_year=1900,
    real_length_m=14,
    stop_offset=ROTOR_STOP_OFFSET,
)
BALLOONS = (BALLOON,)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="表の置き場（既定は物のフォルダ）")
    ap.add_argument("--only", action="append", default=[], help="書く機の名前（繰り返せる）")
    args = ap.parse_args()
    for spec in vehicle_art.select(PRODUCTION + ROTORCRAFT + AIRSHIPS + BALLOONS, args.only):
        out = args.out or os.path.join(HERE, spec["dir"])
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, spec["stem"] + ".yaml")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(yaml_text(spec))
        print("wrote", path)


if __name__ == "__main__":
    main()
