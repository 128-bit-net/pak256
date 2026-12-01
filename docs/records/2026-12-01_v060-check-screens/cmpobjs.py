"""2 つの zip の pak を、中の物（ルートの子のノード）ごとのバイト列で比べる。並び順の違いは見ない。MIT License。

使い方: python -X utf8 docs/records/2026-12-01_v060-check-screens/cmpobjs.py <zip A> <zip B>
pak の形: 文の頭 + 0x1A + 版（4 バイト）の後にノード。ノードは 種類（4 字）・子の数（16bit）・大きさ（16bit。0xFFFF なら次の 32bit）・
中身・子の順。pak ごとに、ルートの子（1 つが 1 つの物）のバイト列を集めて、並べ替えて比べる。
"""
import struct
import sys
import zipfile


def node(data, i):
    """i から始まるノードの終わりの位置と、(中身の始まり, 子の数)。"""
    children, size = struct.unpack_from("<HH", data, i + 4)
    body = i + 8
    if size == 0xFFFF:
        size = struct.unpack_from("<I", data, body)[0]
        body += 4
    end = body + size
    first = end
    for _ in range(children):
        end = node(data, end)[0]
    return end, (first, children)


def objects(data):
    start = data.index(b"\x1a") + 5
    end, (i, children) = node(data, start)
    assert end == len(data), (end, len(data))
    out = []
    for _ in range(children):
        j = node(data, i)[0]
        out.append(data[i:j])
        i = j
    return data[:start], sorted(out)


a, b = zipfile.ZipFile(sys.argv[1]), zipfile.ZipFile(sys.argv[2])
names = sorted(n for n in a.namelist() if not n.endswith("/"))
assert names == sorted(n for n in b.namelist() if not n.endswith("/"))
same, order_only, differ = [], [], []
for n in names:
    x, y = a.read(n), b.read(n)
    if x == y:
        same.append(n)
    elif n.endswith(".pak") and objects(x) == objects(y):
        order_only.append((n, len(objects(x)[1])))
    else:
        differ.append(n)
print("files", len(names), "same", len(same), "order only", len(order_only), "differ", len(differ))
for n, count in order_only:
    print("  order only:", n, "objects", count)
for n in differ:
    print("  differ:", n)
