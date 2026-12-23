# 絵の移り変わり: 車両（2026-12-23）

[#976](https://github.com/128-bit-net/pak256/issues/976)。車両の絵が版ごとにどう変わってきたかを、代表の 4 つ（バス・気動車・客船・小型の旅客機）で並べる。見る頁は #976 の本文で、ここは画像の作り方と、モデルの欄の取り方。

## 画像の作り方

```bash
python -X utf8 tools/art_history.py tools/art_history_vehicles.json docs/records/2026-12-23_art-history-vehicles-screens
```

- 版のタグの絵のシートから、斜め前の向きの 1 コマ（シートの先頭）を切り抜き、2 倍にして横に並べる。
- 物ごとの枠の中央に絵の外枠の中心を合わせる。ゲームの中の位置（基準点）の違いは画像に出ない。
- 前の版から形か色が変わった物の下に白い線を引く。
- 会社の色は、何も選んでいない最初の会社の色がシートの色と同じ（[player-color.md](../player-color.md)）なので、置き換えない。
- 夜の図は、本体の夜の計算（`display/simgraph16.cc` の `calc_base_pal_from_night_shift` を読んで、夜の深さ 4・明るさの設定 0）と夜に光る色をスクリプトで当てた物で、ゲームの画面ではない。
- v0.18.0 の行は `origin/main` を読む。公開までに車両の絵が変わったら、上のコマンドで作り直す。
- ほかの種類の頁では、設定の JSON の `items`（シートと切り抜く場所）と `versions` を差し替える。

![最初の絵と今の絵](2026-12-23_art-history-vehicles-screens/first-and-last.png)

## モデルの欄の取り方

- 「進めたモデル」は、その版で絵のシートを変えた PR のコミットの `Co-Authored-By`。effort は、手元の会話の記録で、その PR の作業をした行の effort の欄。
- 「形を作ったモデル」は、手元の会話の記録で、絵を描くコード（`draw_*.py`・`blender/` の下の `.py`）を書き換えた行（ファイルの書き込み・編集と、書き込みをするコマンド）の、モデルと effort の欄。名前が文の中に出てくるだけの物と、読むだけ・流すだけのサブエージェント（レビューなど）は数えない。

| 版 | 物 | PR | 進めた（コミット） | 形を作った（記録） | effort |
|---|---|---|---|---|---|
| v0.2.0 | バス | #56 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.3.0 | 気動車 | #69 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.4.0 | バス・気動車 | #113 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.5.0 | 客船 | #162 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.5.0 | 旅客機 | #163 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.12.0 | 旅客機 | #566・#575 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.12.0 | 客船 | #571 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.13.0 | バス | #584 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.16.0 | バス | #690 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | バス | #843 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.17.0 | 気動車 | #801 | Opus 5.5 | Opus 5.5 | medium |
| v0.17.0 | 気動車 | #828 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | 客船 | #788 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | 旅客機 | #773 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | 客船・旅客機 | #852 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.18.0 | 気動車 | #971 | Sonnet 5.6 | Opus 5.6 | medium |

- #801 は、コミットの `Co-Authored-By` が Opus 5.5。
- #843・#852 の形を作ったのは、作業を進めたのと同じ Sonnet 5.5。
- v0.12.0 の #571・#575 は基準点（絵の位置）の直し、#566 のプロペラは並べた向きと別の向きの直し。画像は v0.5.0 と同じで、白い線は付かない。
