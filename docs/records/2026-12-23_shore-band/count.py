"""海岸の帯（Shore）が水から外れる升を、読み込んだ地図で数える（#1021）。

本体は Shore を坂の形だけで選び、水が出る向き（水の隅）は見ない。坂の低い隅と水の隅が食い違う升を「外れ」にする。

    python -X utf8 count.py <ゲームのフォルダ> <保存データの名前> <MCP のポート> [pak のフォルダ] [除く幅]

リポジトリの直下から流す（tools/game.py を使う）。水のある地図の保存データを指定する。
「除く幅」N を渡すと、x と y がどちらも N 以下の升（マップの拡張の前からあった地図とその境）を数えない。
"""
import collections
import os
import sys

# 隣の升の向き（nw, w, sw, s, se, e, ne, n。本体の koord::neighbours と同じ順）
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]
# 升ごとに「高さ 坂 水の升か 水の気候か」を返す
DUMP = ('local r=""; for(local y=Y0;y<Y1;y++){ local s=""; for(local x=0;x<SX;x++){ local q=square_x(x,y); '
        'local t=q.get_ground_tile(); s+=t.z+" "+t.get_slope()+" "+(t.is_water()?1:0)+" "+(q.get_climate()==0?1:0)+","; } '
        'r+=s+";"; } return r')


def corners_of(slope):
    """坂の番号から四隅（南西, 南東, 北東, 北西）の高さ。"""
    return (slope % 3, slope // 3 % 3, slope // 9 % 3, slope // 27)


def water_corners(tiles, x, y):
    """本体が水を出す隅（boden/grund.cc の水際の描画と同じ）。同じ高さで接する 3 升に水の気候があれば 1。"""
    z, slope = tiles[y][x][0], tiles[y][x][1]
    heights = corners_of(slope)
    mask = []
    for i in range(4):
        h = z + heights[i]
        water = 0
        for j in (1, 2, 3):
            dx, dy = DIRS[(i * 2 + j) & 7]
            near = tiles[y + dy][x + dx]
            if h == near[0] + corners_of(near[1])[(i + j) & 3] and near[3]:
                water = 1
        mask.append(water)
    return tuple(mask)


def count(tiles, skip=-1):
    """(Shore を重ねる升, 外れる升, 水際なのに重ねない平らな升の数)。前の 2 つは坂の番号ごと。
    地図の外周と、x・y がどちらも skip 以下の升は見ない。"""
    drawn, off, flat = collections.Counter(), collections.Counter(), 0
    for y in range(1, len(tiles) - 1):
        for x in range(1, len(tiles[0]) - 1):
            _, slope, is_water, _ = tiles[y][x]
            if is_water or (x <= skip and y <= skip):
                continue
            water = water_corners(tiles, x, y)
            if not any(water):
                continue
            if slope == 0:
                flat += 1
                continue
            drawn[slope] += 1
            if water != tuple(0 if h else 1 for h in corners_of(slope)):
                off[slope] += 1
    return drawn, off, flat


def main():
    env, save, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
    pak = sys.argv[4] or None if len(sys.argv) > 4 else None
    skip = int(sys.argv[5]) if len(sys.argv) > 5 else -1
    root = os.getcwd()
    sys.path.insert(0, os.path.join(root, "tools"))
    from game import Game  # noqa: E402

    tiles = []
    with Game(env, save, port, work=os.path.join(root, "work", "game", str(port)), pak_dir=pak) as g:
        sx, sy = map(int, g.sq('local s=world.get_size(); return s.x+" "+s.y', timeout=300).split())
        for y0 in range(0, sy, 24):
            rows = g.sq(f"local Y0={y0}, Y1={min(y0 + 24, sy)}, SX={sx};" + DUMP, timeout=300)
            for row in rows.split(";")[:-1]:
                tiles.append([tuple(map(int, c.split())) for c in row.split(",")[:-1]])
    drawn, off, flat = count(tiles, skip)
    total, bad = sum(drawn.values()), sum(off.values())
    print(f"Shore を重ねる升 {total}、外れる升 {bad}（{100 * bad / max(1, total):.1f}%）、帯の出ない平らな水際 {flat}")
    for slope in sorted(drawn):
        print(f"  坂 {slope}: {off[slope]}/{drawn[slope]}")


if __name__ == "__main__":
    main()
