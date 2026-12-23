# 絵の移り変わり: 車両（2026-12-23）

[#976](https://github.com/128-bit-net/pak256/issues/976)。車両の絵が版ごとにどう変わってきたかを、代表の 4 つ（バス・気動車・客船・小型の旅客機）で並べる。見る頁は #976 の本文で、ここは画像の作り方と、モデルの欄の取り方。

## 画像の作り方

作り方と、版を足す手順は [art-history.md](../art-history.md)。車両の設定は `tools/art_history_vehicles.json`、画像は `docs/records/2026-12-23_art-history-vehicles-screens/`。

- 版のタグの絵のシートから、斜め前の向きの 1 コマ（シートの先頭）を切り抜き、2 倍にして横に並べる。
- 物ごとの枠の中央に絵の外枠の中心を合わせる。ゲームの中の位置（基準点）の違いは画像に出ない。
- 前の版から形か色が変わった物の下に白い線を引く。
- 会社の色は、何も選んでいない最初の会社の色がシートの色と同じ（[player-color.md](../player-color.md)）なので、置き換えない。
- 夜の図は、本体の夜の計算（`display/simgraph16.cc` の `calc_base_pal_from_night_shift` を読んで、夜の深さ 4・明るさの設定 0）と夜に光る色をスクリプトで当てた物で、ゲームの画面ではない。
- v0.18.0 の行は公開前の `origin/main` を読んで作った。公開までに車両の絵が変わったら `--version v0.18.0` で作り直す。2026-12-24 に #1054 の後の `origin/main` で作り直し、並べた 4 つは 1 画素も同じだったので画像は差し替えていない。

![最初の絵と今の絵](2026-12-23_art-history-vehicles-screens/first-and-last.png)

## モデルの欄の取り方

- 「進めたモデル」と effort は、手元の会話の記録で、その版で絵のシートを変えた PR を作った会話の本体（サブエージェントでない行）の、モデルと effort の欄。コミットの `Co-Authored-By` と食い違うときは、会話の記録を正にする。下の表の版はすべて突き合わせた。表の effort は、この本体の値（形を作った行も全部同じ値だった）。
- 「形を作ったモデル」は、手元の会話の記録で、絵を描くコード（`draw_*.py`・`blender/` の下の `.py`）を書き換えた行（ファイルの書き込み・編集と、書き込みをするコマンド）の、モデルと effort の欄。名前が文の中に出てくるだけの物と、読むだけ・流すだけのサブエージェント（レビューなど）は数えない。

| 版 | 物 | PR | 進めた | 形を作った（記録） | effort |
|---|---|---|---|---|---|
| v0.2.0 | バス | #56 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.3.0 | 気動車 | #69 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.4.0 | バス・気動車 | #113 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.5.0 | 客船 | #162 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.5.0 | 旅客機 | #163 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.13.0 | バス | #584 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.16.0 | バス | #690 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | バス | #843 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.17.0 | 気動車 | #801 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | 気動車 | #828 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | 客船 | #788 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | 旅客機 | #773 | Sonnet 5.5 | Opus 5.5 | medium |
| v0.17.0 | 客船・旅客機 | #852 | Sonnet 5.5 | Sonnet 5.5 | medium |
| v0.18.0 | 気動車 | #971 | Sonnet 5.6 | Opus 5.6 | medium |
| v0.18.0 | バス | #995 | Sonnet 5.6 | Opus 5.6 | medium |
| v0.18.0 | バス | #1006 | Sonnet 5.6 | Opus 5.6 | medium |
| v0.18.0 | 客船・旅客機 | #1013 | Sonnet 5.6 | Opus 5.6 | medium |
| v0.18.0 | バス・気動車 | #1023 | Sonnet 5.6 | Opus 5.6 | medium |
| v0.18.0 | 気動車 2・付随車 2・ディーゼル機関車 2・郵便車（並べていない） | #1054 | Sonnet 5.6 | Opus 5.6・Sonnet 5.6 | medium |

- #801 は `Co-Authored-By` が Opus 5.5 だが、会話の本体は Sonnet 5.5（形を作ったサブエージェントが Opus 5.5）。表は会話の記録のとおり。
- v0.12.0 の行は置かない。客船と旅客機の位置（#571・#575）と、ほかの向きのプロペラ（#566）だけの直しで、並べる向きの絵は v0.5.0 と同じ。
