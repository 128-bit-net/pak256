#!/bin/sh
# 4 機 × 距離 90 を並べて流す（#731）。リポジトリの直下から。
cd "$(dirname "$0")/../.."
port=47840
run() { # name plane year dist speed
  python -X utf8 work/b731/air_kappa.py --dist $4 --env F:/Simutrans/addon_check --port $port --pak work/b731/build/pak \
    --scene air --plane $2 --year $3 --speed $5 --year-timeout 3600 --out work/b731/out/$1.json > work/b731/logs/$1.log 2>&1 &
  port=$((port + 1))
}
run large_90 pak256_airliner_large 1998 90 64
run jet_90 pak256_airliner_jet 1958 90 64
run prop_90 pak256_airliner_prop 1947 90 64
run small_90 pak256_airliner 1930 90 64
wait
echo done
