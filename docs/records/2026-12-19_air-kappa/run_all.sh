#!/bin/sh
# 4 機 × 4 距離（と速さ 16 の確かめ 2 回）を並べて流す。リポジトリの直下から。
cd "$(dirname "$0")/../.."
port=47840
run() { # name plane year dist speed
  python -X utf8 work/b723/air_kappa.py --dist $4 --env F:/Simutrans/addon_check --port $port --pak work/b723/build/pak \
    --scene air --plane $2 --year $3 --speed $5 --year-timeout 3600 --out work/b723/out/$1.json > work/b723/logs/$1.log 2>&1 &
  port=$((port + 1))
}
for d in 30 55 90 140; do
  run large_$d pak256_airliner_large 1998 $d 64
  run jet_$d pak256_airliner_jet 1958 $d 64
  run prop_$d pak256_airliner_prop 1947 $d 64
  run small_$d pak256_airliner 1930 $d 64
done
run small_90_s16 pak256_airliner 1930 90 16
run jet_90_s16 pak256_airliner_jet 1958 90 16
wait
echo done
