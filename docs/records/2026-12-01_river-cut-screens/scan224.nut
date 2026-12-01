// 224: X0〜X1 の川の升を調べる。向きの先に川も水も無い(A)、川はあるが向き返しが無い(B)
local out = "";
local total = 0;
local ex = [[1, 0, -1, 4], [2, 1, 0, 8], [4, 0, 1, 1], [8, -1, 0, 2]];
for (local x = X0; x < X1; x++) {
	for (local y = 0; y < 640; y++) {
		local g = square_x(x, y).get_ground_tile();
		if (g.is_water()) continue;
		local w = g.get_way(wt_water);
		if (w == null) continue;
		total++;
		local d = g.get_way_dirs(wt_water);
		foreach (e in ex) {
			if (!(d & e[0])) continue;
			local nx = x + e[1];
			local ny = y + e[2];
			if (!world.is_coord_valid(coord(nx, ny))) continue;
			local n = square_x(nx, ny).get_ground_tile();
			local nw = n.get_way(wt_water);
			local kind = null;
			if (nw == null) {
				if (!n.is_water()) kind = "A";
			}
			else if (!n.is_water() && !(n.get_way_dirs(wt_water) & e[3])) {
				kind = "B";
			}
			if (kind != null) {
				out += kind + " " + x + " " + y + " " + g.z + " " + d + " " + g.get_slope() + " " + w.get_desc().get_name() + " " + e[0] + " " + n.z + " " + (nw == null ? "-" : nw.get_desc().get_name() + ":" + n.get_way_dirs(wt_water)) + " " + n.get_slope() + ";";
			}
		}
	}
}
return "total=" + total + ";" + out;
