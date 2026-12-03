"""手本の pak128 の車両を同じ場面で走らせるための作業用の変種を作る（#350）。MIT License。

手本の値は #347 で写してあるので、違いは length だけのはず。先に dat の値が一致することを確かめ、
作業用の写し（git archive で展開した木）の車両の yaml の length だけを手本の値（dat に無ければ makeobj の既定の 8）に書き換える。
写しは組むためだけに使い、コミットしない。

    python -X utf8 docs/records/2026-12-03_balance-check/hand_variant.py <pak128 の vehicles フォルダ> <写しの根>
"""
import glob
import os
import re
import sys

# pak256 の車両のフォルダ名 → 手本（PR 355 の表）
MODELS = {
    "bus": "RVg-KS_4510-69", "sample_bus": "Twin_Coach_40", "mail_truck": "RVg_Post_Truck_0",
    "coal_truck": "Praga_N_bulk", "log_truck": "Wood_Truck_1", "furniture_truck": "Goods_Truck_5",
    "railcar": "CPH_Motorcar", "railcar_trailer": "Passanger_waggon_0", "diesel_loco": "EMD-FT_(A)",
    "mail_van": "Post_waggon_0", "coal_wagon": "RVg_Bulk_Waggon_00", "log_wagon": "Holzwagen_0",
    "mixed_wagon": "Goods_waggon_1", "tramcar": "MHz_TRAM_1930", "ferry": "RVg-Steam_Passanger_Ship_0",
    "cargo_ship": "Eaglescliffe_Hall", "monorail": "yoshi_wup1900",
}
KEYS = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "fixed_cost")


def read_pak128(root):
    """name → {小文字のキー: 値}。"""
    found = {}
    for path in glob.glob(os.path.join(root, "**", "*.dat"), recursive=True):
        with open(path, encoding="utf-8", errors="replace") as f:
            for block in re.split(r"(?m)^-{3,}.*$", f.read()):
                kv = {}
                for line in block.splitlines():
                    m = re.match(r"\s*([A-Za-z_]+)\s*=\s*(.*?)\s*$", line)
                    if m:
                        kv[m[1].lower()] = m[2]
                if "name" in kv:
                    found[kv["name"]] = kv
    return found


def main():
    pak128, tree = sys.argv[1], sys.argv[2]
    models = read_pak128(pak128)
    for folder, model in MODELS.items():
        hits = glob.glob(os.path.join(tree, "objects", "vehicle", "*", folder, "*.yaml"))
        assert len(hits) == 1, (folder, hits)
        with open(hits[0], encoding="utf-8", newline="") as f:
            text = f.read()
        mine = dict(re.findall(r"(?m)^([a-z_]+):[ \t]*([^\s#]+)", text))
        ref = models[model]
        diff = [f"{k}: {mine.get(k)} / {ref.get(k)}" for k in KEYS
                if int(mine.get(k) or (100 if k == "gear" else 0)) != int(ref.get(k) or (100 if k == "gear" else 0))]
        length = int(ref.get("length", 8))
        print(f"{folder}: {model} length {mine.get('length')} -> {length}" + (f"  値の違い {diff}" if diff else ""))
        text, n = re.subn(r"(?m)^length:[ \t]*\d+", f"length: {length}", text)
        assert n == 1, folder
        with open(hits[0], "w", encoding="utf-8", newline="") as f:
            f.write(text)


if __name__ == "__main__":
    main()
