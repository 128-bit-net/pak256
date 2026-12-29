"""公開した版の物と、組んだ pak を比べ、前の版の地図が壊れる変更を止める（docs/layout.md の「物を消す・名前を変えるとき」）。MIT License。

保存データは物を名前で引くので、物を消す・名前を変えると、前の版の保存データでその物が欠ける。
名前が同じでも、建物の大きさ・向きの数、道の種類を変えると、置いてある物が壊れる。
ある種類の道・橋・踏切が 1 つも無くなると、それを置いた地図は開けなくなる。
公開した全部の版（プレリリースも）の物は tools/released_objects.json に持ち、build/pak/ と比べる。

止める（終了コード 1）:
- 名前の (種類, 名前) が消えた。消してよい物は tools/removed_names.txt に理由と一緒に書くと通る。
- 同じ名前のまま、建物・産業の大きさ、向きの数の減り・並べ替え、道の種類（waytype・system_type）、乗り降りの建物の種類が変わった。
- 道・橋・トンネルの種類ごと、踏切の道の組ごとの数が 0 になった。道と橋は、道具の欄に出る（アイコンのある）物が 0 になった。
  removed_names.txt に書いても止める。
知らせるだけ: 道・橋・トンネルの最高速度と、道と道の組に使う踏切が、直前の版から変わった。

表に無い公開済みの版があれば、その zip を取って比べる（tools/released_objects.py で表に足す）。
表や zip が取れない・読めないときは失敗する（黙って通さない）。

使い方（先に tools/build.py を流す。表に無い版があるときは gh のログインか GH_TOKEN が要る）:
    python -X utf8 tools/check_names.py
    python -X utf8 tools/check_names.py --prev <前の版の zip か pak のフォルダ>    その 1 つとだけ比べる
"""
import argparse
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pak_meta  # noqa: E402
import pakimage  # noqa: E402
import released_objects  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOW = os.path.join(ROOT, "tools", "removed_names.txt")
PAK_OUT = os.path.join(ROOT, "build", "pak")
# 数える種類（本体が、名前の無い物の代わりを選ぶ単位。1 つも無いと地図が開けないか、別の種類の物に替わる）
COUNTED = ("way", "bridge", "tunnel", "crossing")
# 道具の欄から消える（アイコンが無くなる）のも止める種類
MENU = ("way", "bridge")
# 向きの番号 i と i^8（0〜7 と 8〜15）の絵を、そうと決めて入れ替えた建物（#1550。片側ホームの駅の手前と奥）。
# この入れ替えだけを、入れ替える前の版（SWAPPED_SINCE より前）との比べで通す。ほかの並べ替えは止める。
SWAPPED_SINCE = (0, 25, 0)
SWAPPED = frozenset("pak256_" + name for name in (
    "freight_station", "freight_station_elev", "monorail_freight_station", "monorail_station", "monorail_station_elev",
    "narrow_freight_station", "narrow_train_station", "narrow_train_station_open", "narrow_train_station_wait",
    "train_station", "train_station_elev", "train_station_open", "train_station_wait",
    "wide_freight_station", "wide_train_station", "wide_train_station_open", "wide_train_station_wait"))


def swapped(key, version):
    """version の版の物 key は、今の pak と向き i と i^8 が入れ替わっていてよい。"""
    return (key[0] == "building" and key[1] in SWAPPED
            and tuple(int(n) for n in re.findall(r"\d+", version)[:3]) < SWAPPED_SINCE)


def read_allow(path=ALLOW):
    """消してよい物の一覧 {(種類, 名前): 理由}。1 行は「種類 名前 # 理由」。# で始まる行と空の行は飛ばす。"""
    allow = {}
    if not os.path.isfile(path):
        return allow
    with open(path, encoding="utf-8-sig") as f:
        for number, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            head, _, reason = line.partition("#")
            words = head.split(None, 1)
            if len(words) != 2 or not reason.strip():
                raise ValueError(f"{os.path.basename(path)} の {number} 行目が「種類 名前 # 理由」の形でない: {line}")
            allow[(words[0], words[1].strip())] = reason.strip()
    return allow


def old_keys(table):
    return {tuple(key.split(" ", 1)): entry for key, entry in table["objects"].items()}


def check_removed(table, new, allow):
    """(止める物, 一覧で通した物, どの版の消えた物にも当たらない一覧の行) を返す。どれも並べた一覧。"""
    removed = set(old_keys(table)) - set(new)
    return sorted(removed - set(allow)), sorted(removed & set(allow)), sorted(set(allow) - removed)


def check_shapes(table, new):
    """同じ名前のまま置いてある物が壊れる変更を、文の一覧で返す。"""
    problems = []
    for key, entry in sorted(old_keys(table).items()):
        if key not in new:
            continue
        shape, extra = new[key]
        name = f"{key[0]} {key[1]}"
        found = []
        for old in entry["shapes"]:
            for field, value in old.items():
                if field == "layouts":
                    if shape.get(field, 0) < value:
                        found.append(f"{name}: 向きの数が {value} から {shape.get(field)} に減った")
                elif field != "icon" and shape.get(field) != value:
                    found.append(f"{name}: {field} が {value} から {shape.get(field)} に変わった")
        if key[0] in ("building", "factory") and "type" in shape and any("type" not in old for old in entry["shapes"]):
            found.append(f"{name}: 建物の種類が車庫・停留所などに変わった")
        before = entry.get("extra", {}).get("pictures")
        now = extra.get("pictures", [])
        for i, picture in enumerate(before or []):
            if i >= len(now) or now[i] == picture:
                continue
            # 前はその番号に無かった所に、向き i の絵が現れた（同じ絵の向きを描き分けるだけなら当たらない）
            moved = [j for j, p in enumerate(now) if p == picture and (j >= len(before) or before[j] != picture)]
            if swapped(key, entry["last"]) and i ^ 8 < len(now) and now[i ^ 8] == picture:
                continue  # 決めた入れ替えのとおりに、i^8 にある
            if moved:
                found.append(f"{name}: {entry['last']} の向き {i} の絵が、向き {moved[0]} の絵になった（並べ替え・差し込み）")
        problems += dict.fromkeys(found)
    return problems


def groups(items):
    """{(種類, waytype, 踏切は相手の waytype・ほかは system_type): (数, アイコンのある数)}。items は (種類, 形の値)。"""
    out = {}
    for kind, shape in items:
        if kind in COUNTED:
            if kind == "crossing":
                key = (kind, *sorted((shape["waytype"], shape["waytype2"])))
            else:
                key = (kind, shape["waytype"], shape.get("system", 0))
            count, icons = out.get(key, (0, 0))
            out[key] = (count + 1, icons + bool(shape.get("icon")))
    return out


def check_groups(table, new):
    """道・橋・トンネル・踏切の種類が無くなる、道と橋が道具の欄から消える変更を、文の一覧で返す。"""
    before = groups((key[0], shape) for key, entry in old_keys(table).items() for shape in entry["shapes"])
    now = groups((key[0], value[0]) for key, value in new.items())
    problems = []
    for key, (_, had_icon) in sorted(before.items()):
        count, icons = now.get(key, (0, 0))
        if key[0] == "crossing":
            label = f"waytype {key[1]} と {key[2]} の踏切"
        else:
            label = f"{key[0]} の waytype {key[1]}・system_type {key[2]}"
        if count == 0:
            problems.append(f"{label} が 1 つも無い。置いてある地図が開けないか、別の物に替わる")
        elif key[0] in MENU and had_icon and icons == 0:
            problems.append(f"{label} が道具の欄から消える（アイコンのある物が無い）")
    return problems


def pick_crossing(crossings, speeds):
    """2 つの道（waytype の小さい順の速さ speeds）に使う踏切の名前。本体の crossing_logic_t::get_crossing の順。"""
    best = None
    for name, s0, s1 in sorted(crossings, key=lambda c: (-c[1], -c[2], c[0])):
        if best:
            if (s0 < speeds[0] or best[1] < s0) and (speeds[0] < best[1] or s0 < best[1]):
                continue
            if (s1 < speeds[1] or best[2] < s1) and (speeds[1] < best[2] or s1 < best[2]):
                continue
        best = (name, s0, s1)
    return best[0] if best else None


def crossing_pairs(items):
    """{(道の名前, 道の名前): 踏切の名前}。items は (種類, 名前, 形の値, そのほかの値)。"""
    ways, crossings = [], {}
    for kind, name, shape, extra in items:
        if kind == "way" and shape.get("system") == 0:  # 踏切ができる地上の道
            ways.append((shape["waytype"], name, extra["speed"]))
        elif kind == "crossing":
            key = tuple(sorted((shape["waytype"], shape["waytype2"])))
            crossings.setdefault(key, []).append((name, extra["speed"], extra["speed2"]))
    pairs = {}
    for wt1, name1, speed1 in ways:
        for wt2, name2, speed2 in ways:
            if wt1 < wt2 and (wt1, wt2) in crossings:
                pairs[(name1, name2)] = pick_crossing(crossings[(wt1, wt2)], (speed1, speed2))
    return pairs


def notices(table, new):
    """止めないが知らせる変更（直前の版から）を、文の一覧で返す。"""
    latest = table["versions"][-1]
    before = {key: e for key, e in old_keys(table).items() if e["last"] == latest}
    out = []
    for key in sorted(set(before) & set(new)):
        old, now = before[key].get("extra", {}).get("speed"), new[key][1].get("speed")
        if key[0] != "crossing" and old != now:
            effect = ("置いてある地上の道と高架は前の速さのまま。橋とトンネルの上は、橋・トンネルの速さのまま"
                      if key[0] == "way" else "置いてある橋・トンネルの上にも新しい速さが効く")
            out.append(f"{key[0]} {key[1]} の最高速度が {old} から {now} に変わった（{effect}）")
    old_pairs = crossing_pairs((k[0], k[1], e["shapes"][-1], e.get("extra", {})) for k, e in before.items())
    new_pairs = crossing_pairs((k[0], k[1], v[0], v[1]) for k, v in new.items())
    for pair in sorted(set(old_pairs) & set(new_pairs)):
        if old_pairs[pair] != new_pairs[pair]:
            out.append(f"{pair[0]} と {pair[1]} の踏切が {old_pairs[pair]} から {new_pairs[pair]} に変わった"
                       "（置いてある踏切も替わりうる）")
    return out


def released_table(repo, current=None, path=released_objects.TABLE):
    """表に、表に無い公開済みの版を足して返す。"""
    table = released_objects.load(path)
    tags = released_objects.release_tags(repo, current)
    for tag in tags:
        if tag not in table["versions"]:
            released_objects.add_version(table, tag, released_objects.release_objects(repo, tag))
            print(f"[check_names] {tag} は表に無いので取って比べた。python -X utf8 tools/released_objects.py で表に足す")
    return table


def prev_table(path):
    """1 つの zip か pak のフォルダだけの表。"""
    table = released_objects.empty_table()
    objects = pak_meta.read_dir(path) if os.path.isdir(path) else pak_meta.read_zip(path)
    released_objects.add_version(table, "v0", objects)
    return table


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prev", help="前の版の zip か pak のフォルダ（省くと公開した全部の版の表）")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY") or released_objects.REPO)
    a = ap.parse_args(argv)
    try:
        allow = read_allow()
        if a.prev:
            label, table = a.prev, prev_table(a.prev)
        else:
            current = os.environ.get("GITHUB_REF_NAME") if os.environ.get("GITHUB_REF_TYPE") == "tag" else None
            table = released_table(a.repo, current)
            label = f"公開した版（{table['versions'][0]}〜{table['versions'][-1]}）"
        new = pak_meta.read_dir(PAK_OUT)
        stop, passed, unused = check_removed(table, new, allow)
        broken = check_shapes(table, new)
        lost = check_groups(table, new)
        told = notices(table, new)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, pakimage.PakError) as e:
        sys.exit(f"[check_names] {e}")

    for text in told:
        print(f"[check_names] 知らせ: {text}")
    for key in [] if a.prev else unused:  # 1 つの版とだけ比べるときは、それより前に消えた物の行が当たらない
        print(f"[check_names] 一覧の行は {label} の消えた物に当たらない（種類・名前の書き違いを見る）: {key[0]} {key[1]}")
    errors = []
    if stop:
        errors.append(f"{label} にある物が build/pak/ に無い（{len(stop)} 個）。前の版の保存データで欠ける:\n"
                      + "\n".join(f"    {kind} {name}" for kind, name in stop)
                      + "\n    消してよいなら tools/removed_names.txt に「種類 名前 # 理由」の行で足す。")
    if broken:
        errors.append(f"名前が同じまま、置いてある物が壊れる変更（{len(broken)} 件）。別の名前で足し、古い物は隠して残す:\n"
                      + "\n".join("    " + p for p in broken))
    if lost:
        errors.append(f"道・橋・トンネル・踏切の種類が無くなる（{len(lost)} 件。removed_names.txt に書いても通らない）:\n"
                      + "\n".join("    " + p for p in lost))
    if errors:
        sys.exit("[check_names] " + "\n".join(errors))
    print(f"[check_names] {label} の {len(table['objects'])} 個の物は、一覧で通した {len(passed)} 個を除いて全部 build/pak/ にあり、"
          f"大きさ・向き・道の種類も変わっていない（増えた物 {len(set(new) - set(old_keys(table)))} 個）")


if __name__ == "__main__":
    main()
