# Synthetische Lagepläne mit bekannter Wahrheit (Straßenmaske, Kronen)
import random, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
W,H=1400,900
STYLES={
 "A_flach":   dict(bg=(255,255,255),bld=(236,232,226),bld_ol=(90,90,90),street=(214,214,214),walk=(232,226,214),lawn=(196,222,160),crown=(122,170,98),crown_ol=(70,110,60),fill=True,alpha=255),
 "B_umriss":  dict(bg=(250,250,247),bld=(255,255,255),bld_ol=(40,40,40),street=(240,240,240),walk=(240,240,240),lawn=(220,235,205),crown=None,crown_ol=(40,90,40),fill=False,alpha=255),
 "C_bunt":    dict(bg=(245,243,238),bld=(232,205,200),bld_ol=(120,100,100),street=(200,200,205),walk=(225,215,190),lawn=(170,210,120),crown=(60,140,70),crown_ol=(30,80,40),fill=True,alpha=200),
 "D_transp":  dict(bg=(255,255,255),bld=(225,225,225),bld_ol=(110,110,110),street=(190,190,190),walk=(215,215,215),lawn=(205,228,180),crown=(90,160,90),crown_ol=(50,100,50),fill=True,alpha=120),
}
STYLES.update({
 "E_schatten": dict(bg=(250,248,244),bld=(220,214,206),bld_ol=(60,60,60),street=(205,203,198),walk=(228,222,210),lawn=(185,215,150),crown=(98,150,80),crown_ol=(40,80,40),fill=True,alpha=255,shadow=True),
 "F_dunkel":  dict(bg=(40,42,46),bld=(70,72,78),bld_ol=(20,20,20),street=(95,96,100),walk=(120,120,124),lawn=(70,110,60),crown=(110,170,90),crown_ol=(160,210,140),fill=True,alpha=230),
 "G_textur":  dict(bg=(246,244,240),bld=(232,228,222),bld_ol=(90,90,90),street=(190,188,184),walk=(214,208,196),lawn=(176,206,140),crown=(85,140,75),crown_ol=(50,90,45),fill=True,alpha=255,noise=18),
 "I_ringrot": dict(bg=(252,252,250),bld=(235,230,225),bld_ol=(90,90,90),street=(215,215,215),walk=(235,235,235),lawn=(230,240,220),crown=None,crown_ol=(200,40,40),fill=False,alpha=255),
 "H_ma28":    dict(bg=(255,255,255),bld=(255,239,191),bld_ol=(80,80,80),street=(224,224,224),walk=(153,153,153),lawn=(190,210,168),crown=None,crown_ol=(0,76,0),fill=False,alpha=255),
})
def make(style,seed,out):
    R=random.Random(seed); S=STYLES[style]
    img=Image.new("RGB",(W,H),S["bg"]); d=ImageDraw.Draw(img)
    street=np.zeros((H,W),bool)
    # Straßenkreuz: horizontale Straße + vertikale Straße, Breiten zufällig
    hy=R.randint(330,520); hw=R.randint(110,190); vx=R.randint(500,900); vw=R.randint(90,170)
    rects=[(0,hy,W,hy+hw),(vx,0,vx+vw,H)]
    # Baublöcke
    blocks=[]
    for (x0,x1) in [(0,vx),(vx+vw,W)]:
        for (y0,y1) in [(0,hy),(hy+hw,H)]:
            m=14; blocks.append((x0+m,y0+m,x1-m,y1-m))
    # Gehsteig-Rand gehört zur Straße
    for r in rects: d.rectangle(r,fill=S["walk"]); street[r[1]:r[3],r[0]:r[2]]=True
    for (x0,y0,x1,y1) in blocks:
        # Gehsteig 14px gehört zum Straßenraum
        street[max(0,y0-14):y1+14, max(0,x0-14):x1+14]|=False
    # Fahrbahn
    d.rectangle((0,hy+22,W,hy+hw-22),fill=S["street"]); d.rectangle((vx+20,0,vx+vw-20,H),fill=S["street"])
    for r in [(0,hy+22,W,hy+hw-22),(vx+20,0,vx+vw-20,H)]: d.rectangle(r,outline=(120,120,120),width=2)
    # Mittellinie gestrichelt
    for x in range(0,W,40): d.line((x,hy+hw//2,x+20,hy+hw//2),fill=(255,255,255),width=3)
    # Gebäude mit Umriss, Firstlinien, Schraffur
    for (x0,y0,x1,y1) in blocks:
        n=R.randint(2,4); xs=sorted(R.sample(range(x0+40,x1-40),n-1)) if x1-x0>200 else []
        edges=[x0]+xs+[x1]
        for a,b in zip(edges,edges[1:]):
            d.rectangle((a,y0,b,y1),fill=S["bld"],outline=S["bld_ol"],width=3)
            if R.random()<.6: d.line((a,(y0+y1)//2,b,(y0+y1)//2),fill=S["bld_ol"],width=1)
        # Innenhof Rasen
        cx,cy=(x0+x1)//2,(y0+y1)//2
        if R.random()<.7:
            w2,h2=(x1-x0)//4,(y1-y0)//4
            d.rectangle((cx-w2,cy-h2,cx+w2,cy+h2),fill=S["lawn"],outline=S["bld_ol"],width=2)
    # Grünstreifen in der Straße (Rasen), gehört zur Straße
    gs=(R.randint(40,300),hy+6,R.randint(1000,1350),hy+18)
    d.rectangle(gs,fill=S["lawn"])
    # Bäume: entlang Straßen + einige in Höfen (außerhalb)
    trees=[]
    for x in range(R.randint(30,60),W,R.randint(70,110)):
        if vx-30<x<vx+vw+30: continue
        for yy in [hy+12, hy+hw-12]:
            if R.random()<.8: trees.append((x+R.randint(-8,8),yy+R.randint(-4,4),R.randint(18,34)))
    for y in range(R.randint(30,60),H,R.randint(70,110)):
        if hy-30<y<hy+hw+30: continue
        for xx in [vx+12, vx+vw-12]:
            if R.random()<.8: trees.append((xx+R.randint(-4,4),y+R.randint(-8,8),R.randint(18,34)))
    for (x0,y0,x1,y1) in blocks:
        for _ in range(R.randint(1,3)):
            trees.append((R.randint(x0+60,x1-60),R.randint(y0+60,y1-60),R.randint(20,40)))
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
    if S.get("shadow"):
        for (x,y,r) in trees: od.ellipse((x-r+0.35*r,y-r+0.35*r,x+r+0.35*r,y+r+0.35*r),fill=(60,60,60,90))
    for (x,y,r) in trees:
        if S["fill"]:
            c=S["crown"]+(S["alpha"],); od.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=S["crown_ol"]+(255,),width=2)
        else:
            od.ellipse((x-r,y-r,x+r,y+r),outline=S["crown_ol"]+(255,),width=2)
        od.ellipse((x-2,y-2,x+2,y+2),fill=(60,60,60,255))
    img=Image.alpha_composite(img.convert("RGBA"),ov).convert("RGB")
    if S.get("noise"):
        a=np.array(img).astype(np.int16); a+=np.random.RandomState(seed).randint(-S["noise"],S["noise"]+1,a.shape[:2])[...,None]; img=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    d=ImageDraw.Draw(img)
    # Beschriftung
    try: f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",22)
    except: f=None
    tc=(200,200,200) if style=="F_dunkel" else (80,80,80)
    d.text((60,hy+hw//2-30),"Musterstraße",fill=tc,font=f); d.text((vx+vw//2-10,60),"Ring",fill=tc,font=f)
    img.save(out+".png")
    yy,xx=np.mgrid[0:H,0:W]; cr=np.zeros((H,W),bool)
    for (x,y,r) in trees: cr|=(xx-x)**2+(yy-y)**2<=r*r
    np.save(out+"_street.npy",street); np.save(out+"_crown.npy",cr)
    t=dict(style=style,seed=seed,street_px=int(street.sum()),kd=float((cr&street).sum()/street.sum()),trees=len(trees),trees_in=sum(1 for (x,y,r) in trees if street[min(H-1,y),min(W-1,x)]))
    json.dump(t,open(out+".json","w")); return t
if __name__=="__main__":
    import os; os.makedirs("plans",exist_ok=True)
    for st in STYLES:
        for s in range(5):
            t=make(st,s,f"plans/{st}_{s}"); print(st,s,round(t['kd']*100,1),t['trees'])
