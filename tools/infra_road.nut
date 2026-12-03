// 自前の仮の道路を、AMI の生活道路と並べて敷く（docs/layout.md の「自前のインフラ」）。MIT License。
// 平らな保存データ flat_512_left_v64 の (140,140) からが新しい道、(140,152) からが AMI の道。
// 直線・十字・T 字・L 字のカーブ・斜め。tools/game.py の --script で流す。
function lay(ox, oy, way) {
	local segs = [[0, 3, 8, 3], [3, 0, 3, 7], [8, 0, 8, 6], [3, 7, 6, 7], [10, 0, 14, 4]]
	foreach (s in segs) {
		local err = command_x(tool_build_way).work(player_x(0), coord3d(ox + s[0], oy + s[1], 0), coord3d(ox + s[2], oy + s[3], 0), way)
		if (err) return way + ": " + err
	}
	local w = square_x(ox, oy + 3).get_ground_tile().find_object(mo_way)
	if (!w || w.get_desc().get_name() != way) return way + ": 敷けていない"
	return null
}

local err = lay(140, 140, "pak256_road_trial")
if (!err) err = lay(140, 152, "ami_road_local")
gui.set_zoom(3)
gui.jump(coord3d(145, 144, 0))
return err ? err : "OK"
