# 前の版のリニア・狭軌の読み替え用の道（2026-12-11）

[#484](https://github.com/128-bit-net/pak256/issues/484)。v0.8.0（AMI を同梱）の保存データにリニアか狭軌の線路があると、AMI の同梱をやめた pak では、本体が `maglev_t::rwdr() - No maglev way available`／`narrowgauge_t::rwdr() - No narrowgauge way available` で止まった。読み替え先になる道を 1 つずつ足した（ユーザーの決定、2026-12-11）。

## 足した物

- `pak256_legacy_narrow`（`waytype=narrowgauge_track`）と `pak256_legacy_maglev`（`waytype=maglev_track`）。dat は `infra/rail/pak256_rail/` の `pak256_legacy_*.dat`（手で書いた物。`tools/ami_way.py` は書かない）。絵は `pak256_rail` のシートをそのまま引く。速さ・費用・維持費も `pak256_rail` と同じ。
- 走らせる車両と車庫は無い。
- **icon と cursor は消さない。** 本体の読み替え（`bauer/wegbauer.cc` の `weg_search`）は、cursor の無い道を選ばない。ツールバーに出ないのは、`config/menuconf.tab` にリニア・狭軌の道の欄（`ways(6,…)`・`ways(8,…)`）が無いため。この欄を足すと出る。

## 確かめ

本体は `sim-WinGDI64-OTRPv64.exe`。v0.8.0 の zip でリニア（地上 3 種・高架・トンネル・車庫）と狭軌（地上 2 種・トンネル・車庫）を含む AMI の物を置いて保存したデータを、この変更を組んだ配布の zip で読んだ。

- 本体は止まらずに読めて、速さ 16 で 60 秒走らせた前後で、置いた升の物は変わらなかった。
- リニアの道（高架を含む）は `pak256_legacy_maglev`、狭軌の道は `pak256_legacy_narrow` になった。トンネルは `pak256_rail_tunnel`、車庫は町の家の絵になった。
- 線路のツールバーは、直す前の main（`84e2f4e`）と同じ並びだった。上のツールバーにリニア・狭軌のボタンは無い。

![線路のツールバー](2026-12-11_legacy-ways-screens/rail_toolbar.png)

- `check_names`（v0.8.0 より増えた物は 31 個）・`check_demo`・`lint_config`・`tools/` の単体テスト 701 件が通った。

## 確かめていないこと

- 読み替わった線路の上に車両がある保存データ（AMI の同梱の版にも、リニア・狭軌の車両は無かった。ほかのアドオンの車両は確かめていない）。
- 読み替わった道を撤去・建て直す操作。
- 本家 Simutrans 125.0.1、Windows 以外。
