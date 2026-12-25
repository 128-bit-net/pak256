"""Blender の中で、描く直前の場面の中身を 1 つの値（ハッシュ）にする部品。MIT License。

`redraw_check.py --blender --changed` が、絵を描かずに「場面が同じ」を言うために使う（#1143）。
物・メッシュ・材質のノードと値・光・カメラ・描く設定など、場面の全部の値を読む。読み方は RNA を総なめにする形なので、
項目を足しても数え落とさない。知らない種類のデータがあれば例外にする（呼ぶ側は、描く方に倒す）。
"""
import array
import hashlib

import bpy
import numpy

# 中身を読む bpy.data の種類。ここに無い種類に物があれば例外
KINDS = ("cameras", "collections", "curves", "images", "lights", "materials", "meshes", "node_groups", "objects",
         "scenes", "textures", "worlds")
ALWAYS = ("collections", "objects", "scenes", "worlds")
# 中身が絵に関わらない種類（画面の設定など）
IGNORED_KINDS = ("brushes", "linestyles", "palettes", "screens", "window_managers", "workspaces", "libraries")
# 起動のたびに違いうる値・画面だけの値
SKIPPED = frozenset(("rna_type", "session_uid", "users", "original", "is_evaluated", "preview", "is_library_indirect", "tag",
                     "use_fake_user", "use_extra_user", "is_runtime_data", "is_embedded_data", "asset_data", "library_weak_reference",
                     "override_library", "library", "is_missing", "is_editable", "id_type", "name_full",
                     "depsgraph", "users_collection", "users_scene", "users_group", "children_recursive", "bindcode", "has_data",
                     "is_dirty", "tool_settings", "keying_sets", "keying_sets_all", "cursor", "statistics"))
# メッシュは属性をまとめて読むので、この一覧の項目は 1 要素ずつ読まない
MESH_SKIPPED = frozenset(("vertices", "edges", "loops", "polygons", "loop_triangles", "loop_triangle_polygons", "uv_layers",
                          "color_attributes", "attributes", "vertex_normals", "polygon_normals", "corner_normals",
                          "uv_layer_stencil", "uv_layer_clone"))
# 属性の型 → (foreach_get の名前, 配列の型, 1 要素の数)
ATTRIBUTES = {"FLOAT": ("value", "f", 1), "INT": ("value", "i", 1), "INT8": ("value", "i", 1), "BOOLEAN": ("value", "b", 1),
              "FLOAT_VECTOR": ("vector", "f", 3), "FLOAT2": ("vector", "f", 2), "INT32_2D": ("value", "i", 2),
              "INT16_2D": ("value", "h", 2),
              "FLOAT_COLOR": ("color", "f", 4), "BYTE_COLOR": ("color", "f", 4), "QUATERNION": ("value", "f", 4)}
DEPTH = 12


def _key(item):
    """「もう読んだ」を見る鍵。型も入れる: 構造体の先頭の項目は、親と同じ番地になる（RenderData と image_settings など）。"""
    return type(item).__name__, item.as_pointer()


def _walk(value, seen, depth, out):
    """RNA の値を out（bytes の並び）に書く。データブロック（ID）は名前だけ（中身は KINDS の側で読む）。
    ノードの木やビューレイヤーのように ID の中にある ID（埋め込み）は、ここで中身を読む。"""
    if isinstance(value, bpy.types.ID):
        out.append(f"@{type(value).__name__}:{value.name}".encode())
        if getattr(value, "is_embedded_data", False) and _key(value) not in seen:
            _struct(value, seen, depth, out)
        return
    if isinstance(value, bpy.types.bpy_struct):
        _struct(value, seen, depth, out)
        return
    out.append(repr(value).encode("utf-8", "surrogateescape"))


# 種類ごとの、読む項目の一覧（[(名前, "c" 並び | "p" 参照 | "a" 配列 | "v" 値)]）
_PLANS = {}


def _plan(item):
    """item の種類の、読む項目。読み取り専用の数は、ほかの項目から決まる値なので読まない。
    ノードとソケットは、画面の上の項目が多く、時間がかかるので、絵に関わる物だけを読む。"""
    cls = type(item)
    plan = _PLANS.get(cls)
    if plan is not None:
        return plan
    skipped = SKIPPED | MESH_SKIPPED if isinstance(item, bpy.types.Mesh) else SKIPPED
    if isinstance(item, bpy.types.Node):
        skipped = skipped | (_NODE_UI - {"name", "bl_idname", "mute", "inputs", "outputs"})
    elif isinstance(item, bpy.types.NodeTree):
        skipped = skipped | {"links"}   # つながりは _links が書く
    plan = []
    for prop in item.bl_rna.properties:
        name = prop.identifier
        if name in skipped or (isinstance(item, bpy.types.NodeSocket) and name not in _SOCKET_READ):
            continue
        kind = {"COLLECTION": "c", "POINTER": "p"}.get(prop.type)
        if kind is None:
            if prop.is_readonly and not isinstance(item, bpy.types.NodeSocket):
                continue
            kind = "a" if getattr(prop, "is_array", False) else "v"
        plan.append((name, kind))
    _PLANS[cls] = plan
    return plan


_SOCKET_READ = ("identifier", "default_value", "is_linked", "enabled")
_NODE_UI = frozenset(p.identifier for p in bpy.types.Node.bl_rna.properties)


def _links(tree, out):
    """ノードのつながり（ソケットの中身はノードの側で読むので、両端の名前だけ）。"""
    for link in tree.links:
        out.append(f"|link={link.from_node.name}:{link.from_socket.identifier}>"
                   f"{link.to_node.name}:{link.to_socket.identifier}:{link.is_muted}".encode("utf-8", "surrogateescape"))


def _struct(item, seen, depth, out):
    if depth > DEPTH:   # 名前だけで済ませると読み落とすので、描く方に倒す
        raise ValueError(f"入れ子が深すぎる: {type(item).__name__}")
    key = _key(item)
    if key in seen:
        out.append(f"^{type(item).__name__}:{getattr(item, 'name', '')}".encode())
        return
    seen.add(key)
    for name, kind in _plan(item):
        out.append(f"|{name}=".encode())
        try:
            value = getattr(item, name)
        except Exception as error:  # 読めない項目は、読めないことを値にする
            out.append(type(error).__name__.encode())
            continue
        if kind == "c":
            out.append(b"[")
            for entry in value:
                _walk(entry, seen, depth + 1, out)
                out.append(b",")
            out.append(b"]")
        elif kind == "p":
            _walk(value, seen, depth + 1, out)
        elif kind == "a":
            out.append(repr(_plain(value)).encode())
        else:
            out.append(repr(sorted(value) if isinstance(value, set) else value).encode("utf-8", "surrogateescape"))
    if isinstance(item, bpy.types.NodeTree):
        _links(item, out)
    if isinstance(item, bpy.types.Object) and item.vertex_groups:
        raise ValueError(f"頂点グループの重みは読めない: {item.name}")
    # 利用者の項目（pc_step・light など）。モディファイアはジオメトリノードの入力
    if isinstance(item, (bpy.types.ID, bpy.types.Node, bpy.types.Modifier)):
        try:
            names = sorted(item.keys())
        except TypeError:   # 利用者の項目を持てない種類のモディファイア（BEVEL など）
            names = ()
        for name in names:
            out.append(f"|[{name}]=".encode())
            value = item[name]
            _walk(value.to_dict() if hasattr(value, "to_dict") else value.to_list() if hasattr(value, "to_list") else value,
                  seen, depth + 1, out)
    seen.discard(key)


def _plain(value):
    """配列（色・ベクトル・行列）を、数の並びにする。"""
    if isinstance(value, (bool, int, float, str)):
        return value
    return tuple(_plain(v) for v in value)


def _rounded(data, step=1):
    """小数の並びを 1e-5 の刻みにした bytes。角の丸め（BEVEL）の UV が、組むたびに 1e-7 ほど揺れるため。
    境は半端な所にずらす（k/128 のような値がちょうど境に乗ると、揺れで上下に分かれる。apartment_gable）。
    step: 刻みを粗くする倍数。境は step=1 の境の一部になるので、粗くしても、今まで分かれなかった値は分かれない。"""
    scaled = numpy.frombuffer(data, dtype=numpy.float32).astype(numpy.float64) * 1e5
    return (numpy.floor(scaled + 0.3137).astype(numpy.int64) // step).tobytes()


def _mesh(me, out):
    starts = array.array("i", [0]) * len(me.polygons)
    me.polygons.foreach_get("loop_start", starts)
    out.append(b"|loop_start=" + starts.tobytes())
    out.append(f"|counts={len(me.vertices)},{len(me.edges)},{len(me.loops)},{len(me.polygons)}".encode())
    for a in me.attributes:
        if a.data_type not in ATTRIBUTES:
            raise ValueError(f"読み方の無い属性の型: {a.data_type}（{me.name}.{a.name}）")
        field, code, size = ATTRIBUTES[a.data_type]
        data = array.array(code, [0]) * (len(a.data) * size)
        a.data.foreach_get(field, data)
        out.append(f"|{a.name}:{a.data_type}:{a.domain}=".encode())
        # UV は刻みを 1e-4 にする（1e-5 の境に乗る値が house_small の冬にある。#1183）
        step = 10 if a.data_type == "FLOAT2" else 1
        out.append(_rounded(data, step) if code == "f" else data.tobytes())


def scene():
    """今の場面の中身のハッシュ（16 進の文字）。"""
    for name in dir(bpy.data):
        coll = getattr(bpy.data, name)
        if isinstance(coll, bpy.types.bpy_prop_collection) and name not in KINDS and name not in IGNORED_KINDS and len(coll):
            raise ValueError(f"読み方の無いデータがある: {name}")
    h = hashlib.sha256()
    h.update(bpy.app.version_string.encode())
    for kind in KINDS:
        for item in getattr(bpy.data, kind):   # bpy.data は名前の順
            if kind not in ALWAYS and item.users == 0:   # どこからも使われない物（前の変種の残り）は絵に出ない
                continue
            out = [f"\n{kind}:{item.name}".encode("utf-8", "surrogateescape")]
            _struct(item, set(), 0, out)
            if kind == "meshes":
                _mesh(item, out)
            elif kind == "images":
                pixels = array.array("f", [0.0]) * len(item.pixels)
                if pixels:
                    item.pixels.foreach_get(pixels)
                out.append(pixels.tobytes())
            h.update(b"".join(out))
    return h.hexdigest()
