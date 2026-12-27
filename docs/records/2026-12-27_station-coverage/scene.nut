// #1399 の場面。MIT License。
// #1292 の比べと同じ配置（町 3 つ・鉄道 6 升のホーム・バス停）に、郵便（郵便車とトラック）と
// 石炭の貨物を足した。flat_1024_left_3.sve の写しに敷く。measure.py が TRAINS・CARS・BUSES・
// MAIL_TRUCKS（台数）と BUS_STOP（バス停の名前）を前に足し、「//===」で分けて 1 つずつ流す（まとめると本体が止める）。
local pl = player_x(0), pu = player_x(1)
function P(x,y) { local t=square_x(x,y).get_ground_tile(); return coord3d(x,y,t.z) }
function S(x0) { foreach (dx in [0,1,-1,2,-2,3,-3]) if (square_x(x0+dx,596).get_ground_tile().get_halt()) return x0+dx; throw "no bus stop near " + x0 }
function V(wt,n) { foreach (x in vehicle_desc_x.get_available_vehicles(wt)) if (x.get_name()==n) return x; throw "no vehicle " + n }
local E = {s=""}
function ok(r, what) { if (r != null) E.s += what + ": " + r + "; " }

//===
// 鉄道と駅と町
ok(command_x(tool_build_way).work(pl, P(100,600), P(280,600), "pak256_rail"), "rail")
ok(command_x(tool_build_depot).work(pl, P(100,600), "pak256_rail_depot"), "rail depot")
foreach (x0 in [118,188,258]) for (local x=x0;x<x0+6;x++) ok(command_x(tool_build_station).work(pl, P(x,600), "pak256_train_station"), "station " + x)
return "ok " + E.s

//===
// バス停（バス 4 台と郵便トラック）。町の道は町を作る前に敷く（後から敷くと町役場を避けて曲がり、バスが詰まる）
ok(command_x(tool_build_way).work(pu, P(108,596), P(274,596), "pak256_road_city"), "road")
ok(command_x(tool_build_way).work(pu, P(107,596), P(108,596), "pak256_road_city"), "road stub")
ok(command_x(tool_build_depot).work(pl, P(107,596), "pak256_road_depot"), "road depot")
// 町の道が交差する升には通り抜けの停留所を置けないので、置けるまで隣の升を試す
foreach (x0 in [120,190,261]) {
  local done = false
  foreach (dx in [0,1,-1,2,-2,3,-3]) if (!done && command_x(tool_build_station).work(pl, P(x0+dx,596), BUS_STOP) == null) done = true
  if (!done) E.s += "bus stop " + x0 + " failed; "
}
return "ok " + E.s

//===
// 町（町役場は道から離して置く）
foreach (x0 in [120,190,260]) ok(command_x(tool_add_city).work(pu, P(x0,591)), "city " + x0)
foreach (c in city_list_x()) c.change_size(2500)
return "ok " + E.s

//===
// 町の道路と建物（置き方は #1292 の場面と同じ）
local res = ["pak256_house_small","pak256_house_dormer","pak256_house_wide","pak256_row_house","pak256_house_bungalow","pak256_apartment_gable","pak256_house_flat_roof","pak256_shop","pak256_house_garage","pak256_apartment"]
local rows = [594,595,597,598,599,601,602,603]
local k = 0, placed = 0
foreach (x0 in [118,188,258]) {
  foreach (y in rows) for (local x=x0-6;x<=x0+11;x++) {
    local t = square_x(x,y).get_ground_tile()
    if (t.find_object(mo_building) || t.has_way(wt_road)) continue
    if ((x+y*3)%3 == 0) continue
    if (command_x(tool_build_house).work(pu, P(x,y), "0A" + res[k++ % res.len()]) == null) placed++
  }
}
return "ok " + E.s

//===
// 線路の列車: 蒸気機関車 + 客車 3 両 + 郵便車 1 両
local d = depot_x(100,600,square_x(100,600).get_ground_tile().z)
pl.create_line(wt_rail)
local rl=null; foreach (x in pl.get_line_list()) if (x.get_waytype()==wt_rail) rl=x
rl.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(P(120,600),0,0), schedule_entry_x(P(190,600),0,0), schedule_entry_x(P(260,600),0,0), schedule_entry_x(P(190,600),0,0)]))
for (local i=0;i<TRAINS;i++) {
  local before = {}; foreach (x in d.get_convoy_list()) before[x.id] <- true
  d.append_vehicle(pl, convoy_x(0), V(wt_rail,"pak256_steam_loco"))
  local c=null; foreach (x in d.get_convoy_list()) if (!(x.id in before)) c=x
  for (local j=0;j<3*CARS;j++) d.append_vehicle(pl, c, V(wt_rail,"pak256_passenger_coach"))
  for (local j=0;j<CARS;j++) d.append_vehicle(pl, c, V(wt_rail,"pak256_mail_van"))
  c.set_line(pl, rl)
  d.start_convoy(pl, c)
}
return "ok " + E.s

//===
local r = depot_x(107,596,square_x(107,596).get_ground_tile().z)
function road_line(name, n) {
  pl.create_line(wt_road)
  local l=null; foreach (x in pl.get_line_list()) if (x.get_waytype()==wt_road && x.get_schedule().entries.len()==0) l=x
  l.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(P(S(120),596),0,0), schedule_entry_x(P(S(190),596),0,0), schedule_entry_x(P(S(261),596),0,0), schedule_entry_x(P(S(190),596),0,0)]))
  for (local i=0;i<n;i++) {
    local before = {}; foreach (x in r.get_convoy_list()) before[x.id] <- true
    r.append_vehicle(pl, convoy_x(0), V(wt_road,name))
    local c=null; foreach (x in r.get_convoy_list()) if (!(x.id in before)) c=x
    c.set_line(pl, l)
    r.start_convoy(pl, c)
  }
}
road_line("pak256_bus", BUSES)
road_line("pak256_mail_truck", MAIL_TRUCKS)
return "ok " + E.s

//===
try {
// 石炭: 炭鉱 → 石炭火力。町から離れた y=365 の道で、トラック 10 台
ok(command_x(tool_build_factory).work(pu, P(296,365), "00200,pak256_coal_mine"), "mine")
ok(command_x(tool_build_factory).work(pu, P(96,365), "00800,pak256_coal_kraftwerk"), "plant")
ok(command_x(tool_link_factory).work(pu, P(296,365), P(96,365), ""), "link")
ok(command_x(tool_build_way).work(pu, P(99,365), P(294,365), "pak256_road_city"), "coal road")
ok(command_x(tool_build_depot).work(pl, P(99,365), "pak256_road_depot"), "coal depot")
ok(command_x(tool_build_station).work(pl, P(100,365), "pak256_truck_stop"), "truck stop w")
ok(command_x(tool_build_station).work(pl, P(294,365), "pak256_truck_stop"), "truck stop e")
pl.create_line(wt_road)
local cl=null; foreach (x in pl.get_line_list()) if (x.get_waytype()==wt_road && x.get_schedule().entries.len()==0) cl=x
cl.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(P(294,365),100,0), schedule_entry_x(P(100,365),0,0)]))
local cd = depot_x(99,365,square_x(99,365).get_ground_tile().z)
for (local i=0;i<10;i++) {
  local before = {}; foreach (x in cd.get_convoy_list()) before[x.id] <- true
  cd.append_vehicle(pl, convoy_x(0), V(wt_road,"pak256_coal_truck"))
  local c=null; foreach (x in cd.get_convoy_list()) if (!(x.id in before)) c=x
  c.set_line(pl, cl)
  cd.start_convoy(pl, c)
}
local n=0; foreach (c in world.get_convoy_list()) n++
return "bus=" + S(120) + "," + S(190) + "," + S(261) + " convoys=" + n + " " + E.s
} catch (e) { return "ERR " + e + " " + E.s }
