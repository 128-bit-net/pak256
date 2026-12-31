# 食品の産業の音（2026-12-31、#1668）

食料品店 2 つは家具店と同じ `pak256_shop.wav`。農場と食品工場は、`tools/make_sounds.py` で 2 案ずつ合成し、今の製材所・家具工場の音と並べた聞き比べの WAV でユーザーが選んだ。

| 産業 | 選んだ音 | 選ばなかった案 |
|---|---|---|
| 穀物の農場 | 脱穀場で唐竿（からざお）を打つ（`pak256_threshing.wav`） | 穀物を空けて袋を下ろす（雑音が続くので、蒸気の音に聞こえうる） |
| 食品工場 | 缶詰の機械（`pak256_cannery.wav`） | 缶を煮る蒸し釜（蒸気が製油所・発電所の音と似る） |

本番の 2 つの WAV は、聞き比べに使った物とバイト単位で同じ。ほかの WAV は変わらない。

## ゲームでの読み込み

`sim-WinGDI64-OTRPv64_3_1.exe`（SHA256 `7c24527e…`）、`flat_512_left_v64`、このブランチで組んだ pak を、`sound="load"`・`front=True`・`-debug 3` で起動した。ログの `Successfully loaded sound` に `pak256_threshing.wav`・`pak256_cannery.wav`・`pak256_shop.wav` があり、`not found` は環境の音の名前だけだった。
