# 絵の移り変わり: 駅・港・空港（#980）

2026-12-23。[#980](https://github.com/128-bit-net/pak256/issues/980) の本文に載せる画像と、その作り方。頁の形と手順は [art-history.md](../art-history.md)。

## 並べた物

左上が旅客駅、右上がバス停、左下が岸壁、右下が空港の駅。線路や道は敷かず、建物の絵だけを 2 倍で並べた。切り抜きの高さは、物ごとに全部の版の絵が入る値にして、段ごとに詰めた（`tools/art_history_stations.json`）。空港の駅の灯りは高さ 1 の絵なので、高さ 0 の絵に重ねた。

画像は `2026-12-23_art-history-stations-screens/` に置く。

```bash
python -X utf8 tools/art_history.py tools/art_history_stations.json docs/records/2026-12-23_art-history-stations-screens
```

v0.18.0 は公開前の `origin/main` から作った。公開のときに絵が変わっていれば、`--version v0.18.0` で作り直す。夜の図は本体の夜の色の計算をまねて作った物で、ゲームの画面ではない。

## モデル

手元の会話の記録で、PR を作った会話の本体と、絵を描くコードを書き換えた行を調べた。effort はどれも medium。記録の無い PR は `Co-Authored-By` を使った。

| 版 | 絵を変えた PR | 進めた | 形を作った |
|---|---|---|---|
| v0.2.0〜v0.13.0 | #53・#69・#117・#145・#162・#163・#477・#575・#584 | Sonnet 5.5 | Sonnet 5.5 |
| v0.17.0 | #851・#853・#879 | バス停は Sonnet 5.5、旅客駅と岸壁は Sonnet 5.6 | 旅客駅は Opus 5.6、バス停は Sonnet 5.5・5.6、岸壁は Sonnet 5.5・5.6 |
| v0.18.0 | #909・#910・#950・#958・#968・#972 | Sonnet 5.6 | Sonnet 5.6・Opus 5.6 |

#853 は `Co-Authored-By` が Sonnet 5.5 だが、会話の本体は Sonnet 5.6（途中で切り替わり、両方が絵を書いた）。表は会話の記録のとおり。

バス停を AMI の物に替えた変更（#88）と戻した変更（#97）は、どちらも最初に入ったタグが v0.3.1 で、AMI の絵を載せた版は無い。
