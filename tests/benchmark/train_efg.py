"""Farben anlernen: je Stil an Plan _0 anlernen (häufigste Kronenfarbe, häufigste Farbe der Straßenfläche), auf _1 bis _4 anwenden.
Aufruf im Ordner tests/benchmark nach gen.py: python3 train_test.py"""
import json,os,glob,numpy as np
from collections import Counter
from PIL import Image
from playwright.sync_api import sync_playwright
U="file://"+os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","strassenraum_tool","index.html"))
def mode(img,mask):
    px=img[mask]; k=Counter(map(tuple,px)).most_common(1)[0][0]; return list(map(int,k))
def iou(circ,cr,W,H):
    yy,xx=np.mgrid[0:H,0:W]; tc=np.zeros((H,W),bool)
    for x,y,r in circ: tc|=(xx-x)**2+(yy-y)**2<=r*r
    return (tc&cr).sum()/max(1,(tc|cr).sum()),tc
out=[]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":950}); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e))); pg.route("**/gc.zgo.at/**",lambda r:r.abort()); pg.goto(U)
    for st in ["E_schatten","F_dunkel","G_textur"]:
        img0=np.array(Image.open(f"plans/{st}_0.png").convert("RGB")); cr0=np.load(f"plans/{st}_0_crown.npy"); st0=np.load(f"plans/{st}_0_street.npy")
        from scipy.ndimage import binary_erosion
        core=binary_erosion(cr0,iterations=6); 
        crc=mode(img0,core if core.any() else cr0)
        res=[]
        for i in range(1,5):
            f=f"plans/{st}_{i}.png"; cr=np.load(f"plans/{st}_{i}_crown.npy"); sts=np.load(f"plans/{st}_{i}_street.npy")
            row={}
            for mode_,trn in [("auto",[]),("angelernt",[{"c":crc,"cat":"b","tol":12}])]:
                pg.goto(U); pg.set_input_files("#fb",f); pg.wait_for_timeout(4000)
                if trn: pg.evaluate("t=>{TRN=t;trPal();recompute();runDet()}",trn); pg.wait_for_timeout(2500)
                W,H=pg.evaluate("[W,H]"); circ=pg.evaluate("circ.map(q=>[q.x,q.y,q.r])")
                crs=np.array(Image.fromarray(cr.astype(np.uint8)*255).resize((W,H),Image.NEAREST))>127
                v,_=iou(circ,crs,W,H); row[mode_]=round(float(v),2)
            res.append(row); print(st,i,row)
        out.append({"stil":st,"anlernfarbe":crc,"iou_auto":round(float(np.mean([r["auto"] for r in res])),2),"iou_angelernt":round(float(np.mean([r["angelernt"] for r in res])),2)})
    b.close()
print(out,errs); json.dump(out,open("ergebnis_training_EFG.json","w"),indent=1)
