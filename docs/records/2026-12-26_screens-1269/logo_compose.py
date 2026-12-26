"""起動の画面から gui-screen-biglogo.png と docs/images/title.png を作る（#1269）。MIT License。

    python -X utf8 docs/records/2026-12-26_screens-1269/logo_compose.py <読み込み中のコマ> <title_shot.py のバナー>
切り出しの箱は、画面 1600×900 のときの本体の置き方（BigLogo は中央寄せ、Logo はバナーの右）。
"""
import sys

from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc',18)
load=Image.open(sys.argv[1]).convert('RGB'); ban=Image.open(sys.argv[2]).convert('RGB')
big=load.crop((608,33,992,417)); small=ban.crop((818,292,946,420))
def lab(im,t):
    o=Image.new('RGB',(im.width,im.height+28),'black'); o.paste(im,(0,28)); ImageDraw.Draw(o).text((7,2),t,font=F,fill='white'); return o
old=Image.open('site/public/spec/gui-screen-biglogo.png').convert('RGB')
out=Image.new('RGB',old.size,'white'); out.paste(lab(big,'BigLogo'),(0,0)); out.paste(lab(small,'Logo'),(390,0))
out.save('site/public/spec/gui-screen-biglogo.png',optimize=True)
ban.save('docs/images/title.png',optimize=True)
