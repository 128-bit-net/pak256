"""pak の中の物の、保存データの互換に効く値を読む（check_names.py が使う）。MIT License。

保存データは物を名前で引くが、名前が同じでも、建物の大きさ・向きの数、道の種類を変えると、
置いてある物が壊れる（docs/layout.md の「物を消す・名前を変えるとき」）。

makeobj list は、power.pak のように途中の節で一覧を打ち切ることがあるので、節を直に読む。
節の中の値の位置は、本体の descriptor/reader/*_reader.cc の、makeobj 60.12 が書く版のもの。
makeobj を上げて版が変わると PakError で止まるので、読む位置を直す。
"""
import glob
import hashlib
import os
import struct
import zipfile

import check_zip
import pakimage

# pak の節の名前 → makeobj list の種類の名前（removed_names.txt と同じ言葉）
KINDS = {"BRDG": "bridge", "BUIL": "building", "CCAR": "citycar", "CRSS": "crossing", "FACT": "factory", "FIEL": "field",
         "GOBJ": "ground_obj", "GOOD": "good", "PASS": "pedestrian", "SIGN": "roadsign", "TREE": "tree",
         "TUNL": "tunnel", "VHCL": "vehicle", "WAY": "way", "WYOB": "way-object"}
# 名前の一覧に出ない節。地面・GUI・煙の pak
UNLISTED = {"CURS", "GRND", "MENU", "MISC", "SMOK", "SYMB"}

# 建物の type（本体の building_desc.h）。この種類の建物は extra_data が way の種類か、乗り降りの仕方を決める
TYPED_BUILDINGS = {11, 33, 34, 35, 36}  # dock・depot・generic_stop・generic_extension・flat_dock

# 送電線。本体の leitung_t::rdwr は名前だけで引き、system_type を見ないので、比べない（地下の電線にしても地図は壊れない）
POWERLINE_WT = 128

# 道の節の版と、その中の位置は check_zip.py。その他は本体の各 reader から
NODE_VERSION = {"BUIL": 12, "BRDG": 11, "TUNL": 6, "SIGN": 6, "WYOB": 2, "VHCL": 13, "CRSS": 2}


def check_version(node, name):
    if len(node.body) < 2 or struct.unpack_from("<H", node.body)[0] & 0x7FFF != NODE_VERSION[node.kind]:
        raise pakimage.PakError(f"{name}: {node.kind} の節の版が {NODE_VERSION[node.kind]} でない"
                                "（makeobj を上げたら pak_meta.py の読む位置を直す）")


def has_icon(node):
    """道具の欄に出るアイコン（カーソルの節の 2 枚目の画像）があるか。"""
    for child in node.children:
        if child.kind == "CURS":
            found = [n for _, n in pakimage.images(child)]
            if len(found) > 1 and not pakimage.Picture(found[1].body).empty:
                return True
    return False


def building_values(node, name):
    """建物の節から (大きさなどの形, 向きごとの絵のハッシュ)。升の節は、向きごとに size.x*size.y 個ずつ並ぶ。"""
    check_version(node, name)
    size_x, size_y = struct.unpack_from("<HH", node.body, 9)
    layouts, btype = node.body[13], node.body[2]
    shape = {"size": [size_x, size_y], "layouts": layouts}
    if btype in TYPED_BUILDINGS:
        shape["type"] = btype
        shape["extra"] = struct.unpack_from("<I", node.body, 5)[0]
    tiles = [c for c in node.children if c.kind == "TILE"]
    per = size_x * size_y
    if len(tiles) != per * layouts:
        raise pakimage.PakError(f"{name}: 建物の升の節の数 {len(tiles)} が {per}×{layouts} でない")
    pictures = []
    for i in range(layouts):
        digest = hashlib.sha1()
        for tile in tiles[i * per:(i + 1) * per]:
            for _, image in pakimage.images(tile):
                digest.update(struct.pack("<I", len(image.body)) + image.body)
        pictures.append(digest.hexdigest()[:12])
    return shape, {"pictures": pictures}


def values(node, name):
    """物の節から (形の値, そのほかの値)。形の値は変わると置いてある物が壊れ、そのほかは知らせるか並べ替えを見るのに使う。"""
    kind, body = node.kind, node.body
    if kind == "BUIL":
        return building_values(node, name)
    if kind == "FACT":
        buildings = [c for c in node.children if c.kind == "BUIL"]
        if len(buildings) != 1:
            raise pakimage.PakError(f"{name}: 産業の建物の節が 1 つでない")
        return building_values(buildings[0], name)
    if kind == "WAY":
        wt, styp = check_zip.way_type(body)
        shape = {"waytype": wt, "system": styp, "icon": has_icon(node)}
        if wt == POWERLINE_WT:
            del shape["system"]
        return shape, {"speed": struct.unpack_from("<I", body, 18)[0]}
    if kind not in NODE_VERSION:  # 名前のほかに守る形の無い種類（木・貨物など）
        return {}, {}
    check_version(node, name)
    if kind == "BRDG":
        return {"waytype": body[20], "icon": has_icon(node)}, {"speed": struct.unpack_from("<H", body, 2)[0]}
    if kind == "TUNL":
        return {"waytype": body[22], "icon": has_icon(node)}, {"speed": struct.unpack_from("<I", body, 2)[0]}
    if kind == "SIGN":
        return {"waytype": body[23]}, {}
    if kind == "WYOB":
        return {"waytype": body[26], "own_waytype": body[27]}, {}
    if kind == "VHCL":
        return {"waytype": body[50]}, {}
    speed1, speed2 = struct.unpack_from("<HH", body, 4)  # CRSS
    return {"waytype": body[2], "waytype2": body[3]}, {"speed": speed1, "speed2": speed2}


def read_paks(paks):
    """[(ファイル名, バイト列)] の全部の物の {(種類, 名前): (形の値, そのほかの値)}。"""
    found = {}
    for filename, data in paks:
        try:
            for node in pakimage.parse_pak(data).children:
                if node.kind in UNLISTED:
                    continue
                if node.kind not in KINDS:
                    raise pakimage.PakError(f"知らない種類の節 {node.kind}（pak_meta.py の KINDS に足す）")
                name = pakimage.object_name(node)
                found[(KINDS[node.kind], name)] = values(node, name)
        except (pakimage.PakError, struct.error, IndexError) as e:
            raise pakimage.PakError(f"{filename}: {e}") from None
    return found


def read_dir(pak_dir):
    paths = sorted(glob.glob(os.path.join(glob.escape(pak_dir), "*.pak")))
    if not paths:
        raise ValueError(f"{pak_dir} に pak が無い（先に tools/build.py を流す）")

    def data(path):
        with open(path, "rb") as f:
            return f.read()

    return read_paks((os.path.basename(p), data(p)) for p in paths)


def read_zip(path):
    """配布の zip の pak256/ 直下の pak の物。"""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.startswith("pak256/") and n.endswith(".pak") and n.count("/") == 1]
        if not names:
            raise ValueError(f"{os.path.basename(path)} の pak256/ に pak が無い")
        return read_paks((n, z.read(n)) for n in sorted(names))
