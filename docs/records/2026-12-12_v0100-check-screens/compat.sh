#!/usr/bin/env bash
# MIT License。v0.9.0 の zip で場面を置いて保存し、v0.9.0 と今の zip の両方で読む。リポジトリの直下から:
#   bash docs/records/2026-12-12_v0100-check-screens/compat.sh <検証環境>
set -u
ENV_DIR=$1
D=docs/records/2026-12-12_v0100-check-screens
V8=docs/records/2026-12-03_v080-check-screens
OUT=work/logs
port=47823
for k in land ship freight; do
  timeout 900 python -X utf8 $D/make_new.py "$ENV_DIR" $port $k v070 > $OUT/old_$k.log 2>&1; echo "make $k rc=$?"
done
timeout 600 python -X utf8 $D/piers.py make "$ENV_DIR" 47824 > $OUT/pier_make.log 2>&1; echo "make pier rc=$?"

# 保存データを置いた、検証環境の写し（検証環境には書かない）
mkdir -p work/a08/env/save
cp "$ENV_DIR"/sim-WinGDI64-OTRPv64.exe work/a08/env/
cp "$ENV_DIR"/*.dll work/a08/env/ 2>/dev/null
for d in config font themes text script music; do
  [ -d "$ENV_DIR/$d" ] && cp -r "$ENV_DIR/$d" work/a08/env/
done
cp work/a08/saves/v070_*.sve work/a08/env/save/

for side in v070 ci; do
  timeout 600 python -X utf8 $D/piers.py load work/a08/env 47825 $side > $OUT/pier_load_$side.log 2>&1; echo "load $side pier rc=$?"
  for k in land ship freight; do
    timeout 600 python -X utf8 $V8/load_save.py work/a08/env 47826 $side $k > $OUT/load_${side}_$k.log 2>&1; echo "load $side $k rc=$?"
  done
done
echo ALLDONE
