"""撮った画面（work/1467/ の下で流す）を一覧に並べる。MIT License。"""
from PIL import Image, ImageDraw
keys=["L_cross","L_T","L_corner","L_double_mouth","L_double_T","L_apron","S_cross","S_T","S_corner","S_double","S_mouth"]
def sheet(name, items, cols):
    W,H=800,600
    out=Image.new("RGB",(W*cols,H*((len(items)+cols-1)//cols)),"white")
    for i,(label,path) in enumerate(items):
        im=Image.open(path); w,h=im.size
        c=im.crop((w//2-400,h//2-200,w//2+400,h//2+400))
        ImageDraw.Draw(c).text((6,6),label,fill="yellow")
        out.paste(c,((i%cols)*W,(i//cols)*H))
    out.save(name)
for m in ("day","night","snow"):
    sheet(f"sheet_{m}.png",[(k,f"{m}/{k}_r0.png") for k in keys],3)
sheet("sheet_rot.png",[(f"{k} r{r}",f"day/{k}_r{r}.png") for k in ("L_cross","L_double_T","S_T","S_double") for r in range(4)],4)
