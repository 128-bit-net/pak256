# 大型の格納庫（pak256_hangar_large）の廃止（#612）

2026-12-17。[#612](https://github.com/128-bit-net/pak256/issues/612)。ユーザーの判断 437「3×3 追加前に入れた大型空港用の格納庫は廃止。通常サイズの格納庫（`pak256_hangar`）は残す」。今の決まりは [飛行機と空港](../airport.md) の「3×3 の格納庫」。

## したこと

- `pak256_hangar_large`（`objects/airport/air_depot_large/`・描画のコード・訳・文書・検査）を消した。`pak256_hangar`・`pak256_hangar_3x3`・`pak256_hangar_3x3_bay` は残した。
- 前の版（v0.13.0）にあった名前なので、`tools/removed_names.txt` に足した（次の版を出したら行を消す）。
- 大型旅客機を出す車庫は、3×3 の格納庫の口の升の車庫だけになった。

## ゲームでの確かめ

addon_check の OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d304…`）、右側通行、`flat_1024_left_3`、等倍。物はスクリプトで置いた。

| 確かめたこと | 結果 |
|---|---|
| 空港の車庫の一覧（`building_desc_x` の車庫のうち `wt_air`） | 廃止後は `pak256_hangar`・`pak256_hangar_3x3_bay` だけ（`pak256_hangar_large` は無い）。廃止前の pak（3×3 を足す前の手元の組み）には `pak256_hangar_large` がある |
| 3×3 の格納庫に大型旅客機 | 建物を建て、口の升の車庫を置き、車庫に `pak256_airliner_large` を入れられた |

| 廃止前（大型の格納庫） | 廃止後（3×3 の格納庫と車庫） |
|---|---|
| ![廃止前](2026-12-17_hangar-large-removal-screens/612_before.png) | ![廃止後](2026-12-17_hangar-large-removal-screens/612_after.png) |

確かめていないこと: 車庫を出た大型旅客機が走る所（3×3 の格納庫の確かめは [記録](2026-12-16_hangar-3x3.md) で済み。今回は車庫に入れるところまで）。`tools/vehicle_check/air.nut` は通常の `pak256_hangar` と `pak256_airliner` を使う道具で、大型旅客機は撮らないので、今回の廃止の影響を受けない。
