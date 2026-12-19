# 郵便バンのゲームでの確かめ（#677）

2026-12-19。OTRP v64 の `F:\Simutrans\addon_check`（`sim-WinGDI64-OTRPv64.exe`）、保存データ `flat_1024_left_3`（年代設定なし）、右側通行（`settings.get_drive_on_left()` が false）、1600x900、拡大 3。`tools/vehicle_check/road_stop_bus.nut` の車両の指定だけ `pak256_post_truck` と `pak256_mail_truck` に替えて流した（街 2 つ・道 y=60・バス停 2 つ・車庫）。形と画像の判断は Opus のサブエージェント。

## 結果

- `pak256_post_truck` は車庫から出て、バス停の間（x=60〜100 の道 y=60）を往復し、郵便を運んだ（`get_transported_goods` の運んだ量 2）。`pak256_mail_truck`（今の郵便トラック）は同じ時間では 0 だった（先に着いたのが郵便バンで、先に郵便を受け取ったため。理由は確かめていない）。 [走行中](2026-12-19_post-truck-screens/running.png)・[見本（3 倍）](2026-12-19_post-truck-screens/sample_3x.png)
- 速さの読み（`get_speed`）は 40 で、`pak256_mail_truck` と同じ。道が `pak256_road_city`（`topspeed` 40）なので 40 で止まる。65km/h が出るのは `pak256_road_inter` などの上（この確かめでは走らせていない）。
- 右側通行の車線を走り、道の上の位置・向きの絵は破綻して見えない。

## 確かめていないこと

- 65km/h で走る道（`pak256_road_inter`）での走り。
- 曲がり・坂・橋・トンネルでの見え方。
- 年代設定を有効にしたときの購入の一覧（`mail_truck` が 1965 年に消えること）。検査は表の値だけ（`test_post_truck_every_year`）。
