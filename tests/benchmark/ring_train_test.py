"""Anlernen für Ringkronen: Stil I (roter Ring, Mitte hohl). Ringfarbe an Plan _0 anlernen, auf _1 bis _4 anwenden.
Aufruf im Ordner tests/benchmark nach gen.py: python3 ring_train_test.py"""
import json,os,numpy as np
from collections import Counter
from PIL import Image
from scipy.ndimage import binary_erosion
from playwright.sync_api import sync_playwright
U="file://"+os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","index.html"))
def iou(circ,cr,W,H):
    yy,xx=np.mgrid[0:H,0:W]; tc=np.zeros((H,W),bool)
    for x,y,r in circ: tc|=(xx-x)**2+(yy-y)**2<=r*r
    return (tc&cr).sum()/max(1,(tc|cr).sum())
st="I_ringrot"
img0=np.array(Image.open(f"plans/{st}_0.png").convert("RGB")); cr0=np.load(f"plans/{st}_0_crown.npy")
ring=cr0&~binary_erosion(cr0,iterations=3)
col=list(map(int,Counter(map(tuple,img0[ring])).most_common(1)[0][0]))
res=[]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":950}); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e))); pg.route("**/gc.zgo.at/**",lambda r:r.abort())
    for i in range(1,5):
        cr=np.load(f"plans/{st}_{i}_crown.npy"); row={}
        for m,trn in [("auto",[]),("angelernt",[{"c":col,"cat":"b","tol":12}])]:
            pg.goto(U); pg.set_input_files("#fb",f"plans/{st}_{i}.png"); pg.wait_for_timeout(4000)
            if trn: pg.evaluate("t=>{TRN=t;trPal();recompute();runDet()}",trn); pg.wait_for_timeout(2500)
            W,H=pg.evaluate("[W,H]"); circ=pg.evaluate("circ.map(q=>[q.x,q.y,q.r])")
            crs=np.array(Image.fromarray(cr.astype(np.uint8)*255).resize((W,H),Image.NEAREST))>127
            row[m]=round(float(iou(circ,crs,W,H)),2)
        res.append(row); print(st,i,row)
    b.close()
print("Anlernfarbe",col,"Mittel auto",round(np.mean([r["auto"] for r in res]),2),"angelernt",round(np.mean([r["angelernt"] for r in res]),2),errs)
