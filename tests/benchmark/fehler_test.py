"""Fehler Kronendeckung: Kronenfarbe angelernt (an Plan _0) plus Straße > Anklicken (5 Klicks), Plan _1 bis _4.
Aufruf im Ordner mit plans/ (gen.py): python3 fehler_test.py"""
import json,os,numpy as np
from collections import Counter
from PIL import Image
from scipy.ndimage import binary_erosion
from playwright.sync_api import sync_playwright
U="file://"+os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","index.html"))
clicks=[(0.1,0.5),(0.5,0.42),(0.5,0.6),(0.55,0.1),(0.52,0.9)]
out=[]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":950}); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e))); pg.route("**/gc.zgo.at/**",lambda r:r.abort())
    for st in ["A_flach","C_bunt","D_transp","E_schatten","F_dunkel","G_textur"]:
        img0=np.array(Image.open(f"plans/{st}_0.png").convert("RGB")); cr0=np.load(f"plans/{st}_0_crown.npy")
        core=binary_erosion(cr0,iterations=6); col=list(map(int,Counter(map(tuple,img0[core if core.any() else cr0])).most_common(1)[0][0]))
        errs_=[]
        for i in range(1,5):
            t=json.load(open(f"plans/{st}_{i}.json"))
            pg.goto(U); pg.set_input_files("#fb",f"plans/{st}_{i}.png"); pg.wait_for_timeout(4000)
            pg.evaluate("t=>{TRN=t;trPal();recompute();runDet()}",[{"c":col,"cat":"b","tol":12}]); pg.wait_for_timeout(2500)
            pg.click('#ptb .tb[data-p="p3"]'); pg.click("#sWand")
            bb=pg.locator("#ov").bounding_box()
            for fx,fy in clicks:
                pg.mouse.click(bb["x"]+fx*bb["width"],bb["y"]+fy*bb["height"]); pg.wait_for_timeout(600)
            m=pg.evaluate("metrics()"); e=100*m["ue"]-100*t["kd"]; errs_.append(e)
            print(st,i,"wahr",round(100*t["kd"],1),"Tool",round(100*m["ue"],1),"Fehler",round(e,1),"pp")
        out.append({"stil":st,"fehler_pp":[round(x,1) for x in errs_],"mittel_abs":round(float(np.mean(np.abs(errs_))),1)})
    b.close()
print(out,errs); json.dump(out,open("ergebnis_fehler.json","w"),indent=1)
