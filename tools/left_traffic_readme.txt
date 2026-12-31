pak256.LongScale {version} の、左側通行で遊ぶ人向けの腕木式の信号（線路・狭軌・広軌）
https://github.com/128-bit-net/pak256

腕を線路の外へ出した、線路・狭軌・広軌の腕木式の信号 15 種です。今の腕木式の信号と置き換わります。
信号を左に立てる設定（高度な設定の「全般」の signals_on_left）の地図で使います。
この設定にしていない地図では使わないでください（腕が線路の側へ出ます）。

■ 要るもの
同じ版（{version}）の pak256.LongScale を、先に入れておいてください。版の違う物どうしは合いません。

■ 入れる
1. Simutrans のユーザーのフォルダを開きます。ふつうは「ドキュメント」の中の simutrans フォルダです。
   本体のフォルダに保存する設定（singleuser_install）のときは、本体のフォルダです。
2. この zip の addons フォルダを、そこに展開します。
   pak256 フォルダの名前を変えて使っているときは、addons の中の pak256 を同じ名前にします。
3. Simutrans を起動し、pak を選ぶ画面で pak256 の「Load with addons」を押します。
   コマンドで起動するときは -objects pak256/ -addons を付けます。

■ 外す
addons/pak256 の pak256_left_traffic_signals.pak を消します。

■ 許諾
pak256_left_traffic フォルダの LICENSE.md と LICENSES フォルダを見てください。作者は CREDITS.md にあります。
