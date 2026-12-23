# 絵の移り変わり: 線路と架線（#978）

2026-12-23。[#978](https://github.com/128-bit-net/pak256/issues/978) の本文に載せる画像と、その作り方。頁の形と手順は [art-history.md](../art-history.md)。

## 並べた物

左上が標準軌、右上が標準軌と架線、左下がモノレール、右下が狭軌。どれも分岐 1 つとその前後の直線を、同じ位置と大きさで切り抜き、2 倍にした。切り抜きの位置と大きさは `tools/art_history_rail.json`。

画像は `2026-12-23_art-history-rail-screens/` に置く。

```bash
python -X utf8 tools/art_history.py tools/art_history_rail.json docs/records/2026-12-23_art-history-rail-screens
```

## AMI の時期

v0.3.0〜v0.8.0 の線路とモノレールは AMI の絵を取り込んだ物で、画像は配布の zip の pak の中にしか無い。zip はダウンロードせず、本文には文だけを載せる（2026-12-23、ユーザー）。この時期の絵の違いは画像で比べていない。

## モデル

手元の会話の記録で、PR を作った会話の本体と、絵を描くコードを書き換えた行を調べた。effort は、v0.9.0 からは medium、AMI の時期は high。AMI の 256px の線路とモノレール（AMI の PR #273・#274）は、本体が Sonnet 5.5。

| 版 | 絵を変えた PR | 進めた | 形を作った |
|---|---|---|---|
| v0.9.0 | #370・#373・#377・#397・#413 | Sonnet 5.5 | Sonnet 5.5 |
| v0.11.0 | #509・#534 | Sonnet 5.5 | Sonnet 5.5 |
| v0.12.0 | #577 | Sonnet 5.5 | Sonnet 5.5 |
| v0.16.0 | #639・#685 | Sonnet 5.5 | Sonnet 5.5 |
| v0.18.0 | #907・#952・#967・#987 | Sonnet 5.6 | Opus 5.6（線路の一部は Sonnet 5.6） |

狭軌は v0.16.0 で加わった。#987 は `Co-Authored-By` が Opus 5.6 だが、会話の本体は Sonnet 5.6（形を作ったサブエージェントが Opus 5.6）。表は会話の記録のとおり。

v0.18.0 は公開前の `origin/main` から作った。公開のときに絵が変わっていれば、`--version v0.18.0` で作り直す。
