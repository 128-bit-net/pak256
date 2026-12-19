#!/bin/sh
# 新 2 機（DC-3・Constellation）× 距離 90 を並べて流す（#732）。リポジトリの直下から。
cd "$(dirname "$0")/../.."
mkdir -p work/b732/out work/b732/logs
port=47840
run() { # name plane year dist speed
  python -X utf8 work/b731/air_kappa.py --dist $4 --env F:/Simutrans/addon_check --port $port --pak work/b732/build/pak \
    --scene air --plane $2 --year $3 --speed $5 --year-timeout 3600 --out work/b732/out/$1.json > work/b732/logs/$1.log 2>&1 &
  port=$((port + 1))
}
run dc3_90 pak256_airliner_dc3 1935 90 64
run constellation_90 pak256_airliner_constellation 1942 90 64
wait
echo done
