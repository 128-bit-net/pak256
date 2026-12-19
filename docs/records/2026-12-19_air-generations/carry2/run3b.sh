#!/bin/sh
# 新 3 機 × 距離 90 を並べて流す（#732）。リポジトリの直下から。
cd "$(dirname "$0")/../.."
mkdir -p work/b732/out work/b732/logs
port=47840
run() { # name plane year dist speed
  python -X utf8 work/b731/air_kappa.py --dist $4 --env F:/Simutrans/addon_check --port $port --pak work/b732/build/pak \
    --scene air --plane $2 --year $3 --speed $5 --year-timeout 3600 --out work/b732/out/$1.json > work/b732/logs/$1.log 2>&1 &
  port=$((port + 1))
}
run comet_90 pak256_airliner_comet 1952 90 64
run b727_90 pak256_airliner_727 1966 90 64
run dc10_90 pak256_airliner_dc10 1971 90 64
wait
echo done
