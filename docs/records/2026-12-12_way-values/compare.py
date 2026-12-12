"""収支の 8 場面の直す前と後を、会社の表の 1 年あたりの値で並べる（13〜36 か月目の 24 か月を 2 で割る）。"""
import json
import os
import sys

base = sys.argv[1]
print("| 場面 | 版 | 会社の収入/年 | 走行費/年 | 道・駅などの維持費/年 | 月数 |")
print("|---|---|---|---|---|---|")
for scene in "rail rail1 mail lines wood tram monorail ship".split():
    for side, label in (("before", "直す前"), ("after", "直した後")):
        with open(os.path.join(base, f"{side}_{scene}.json"), encoding="utf-8") as f:
            d = json.load(f)
        rows = d["player"].values()
        tot = {k: sum(r[k] for r in rows) / 2 for k in ("income", "vehicle_maint", "maintenance")}
        print(f"| {scene} | {label} | {tot['income']:,.0f} | {tot['vehicle_maint']:,.0f} | {tot['maintenance']:,.0f} | {len(rows)} |")
