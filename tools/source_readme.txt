pak256.LongScale {version} の dat と PNG
https://github.com/128-bit-net/pak256

makeobj だけで pak を組めます。Python は要りません。
遊ぶだけのときは、この zip は要りません。配布の zip（pak256-{version}.zip）を使ってください。

■ 要るもの
makeobj 60.12（本家の Simutrans 125.0 に付く版）
  Windows: https://github.com/simutrans/simutrans/releases/download/125.0/makeobj-win-60.12.zip
  Linux  : https://sourceforge.net/projects/simutrans/files/makeobj/60-12%20for%20125-0%20up/makeobj_linux-x64-60.12.zip/download

■ 全部の pak を組む
1. makeobj（Windows は makeobj.exe）を、この readme.txt と同じフォルダに置きます。
2. Windows は build.bat をダブルクリックします。
   Linux は、このフォルダで sh build.sh を実行します。
   makeobj に実行の権限が無いときは、先に chmod +x makeobj を実行します。
3. pak フォルダに pak ができます。

makeobj の警告（Warning）か誤り（ERROR）が出ると、そこで止まります。
別の場所の makeobj を使うときは、環境変数 MAKEOBJ にパスを入れます。

■ 1 つだけ組む
1. このフォルダに pak フォルダを作ります。
2. このフォルダで、次を実行します（貨物の定義の例です）。
   Windows: .\makeobj pak256 pak/goods.pak objects/goods/goods.dat
   Linux  : ./makeobj pak256 pak/goods.pak objects/goods/goods.dat

dat が複数あるフォルダは、dat を名前の順に全部並べます。
build.sh の中に、pak ごとの指定があります。

■ 組んだ pak を使う
1. 配布の zip を展開します。
2. 展開した pak256 フォルダの pak を、組んだ pak で上書きします。

この zip には pak だけの元が入っています。
config・text・sound・demo.sve は、配布の zip にあります。

■ 元を直すとき
dat の一部は、表（YAML）から作った物です。
値を直して送るときは、GitHub のリポジトリの YAML を直して tools/build.py で組んでください。

■ 許諾
LICENSE.md と LICENSES フォルダを見てください。作者は CREDITS.md にあります。
