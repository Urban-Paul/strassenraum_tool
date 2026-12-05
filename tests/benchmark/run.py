import json,glob,numpy as np,base64
from PIL import Image
from playwright.sync_api import sync_playwright
import os
U="file://"+os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","index.html"))
res=[]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":950})
    pg.route("**/gc.zgo.at/**", lambda r: r.abort()); pg.goto(U)
    for f in sorted(glob.glob("plans/"+__import__("os").environ.get("PAT","*")+"[0-9].png")):
        stem=f[:-4]; t=json.load(open(stem+".json"))
        pg.set_input_files("#fb", f); pg.wait_for_timeout(5000)
        W,H=pg.evaluate("[W,H]")
        m=pg.evaluate("metrics()"); circ=pg.evaluate("circ.map(q=>[q.x,q.y,q.r])")
        A_auto=pg.evaluate("LAST.A")
        st=np.load(stem+"_street.npy"); cr=np.load(stem+"_crown.npy")
        sts=np.array(Image.fromarray(st.astype(np.uint8)*255).resize((W,H),Image.NEAREST))>127
        b64=base64.b64encode(sts.astype(np.uint8).tobytes()).decode()
        # Kronen des Tools gegen Wahrheit (in Toolauflösung)
        yy,xx=np.mgrid[0:H,0:W]; tc=np.zeros((H,W),bool)
        for x,y,r in circ: tc|=(xx-x)**2+(yy-y)**2<=r*r
        crs=np.array(Image.fromarray(cr.astype(np.uint8)*255).resize((W,H),Image.NEAREST))>127
        iou=(tc&crs).sum()/max(1,(tc|crs).sum())
        kd_truth_circ=(tc&sts).sum()/sts.sum()
        r=dict(plan=f.split('/')[-1][:-4],truth_kd=round(100*t['kd'],1),auto_kd=round(100*m['ue'],1),auto_raum=round(100*A_auto/(W*H),1),truth_raum=round(100*sts.mean(),1),
               kd_kreise_wahre_maske=round(100*kd_truth_circ,1),circles=len(circ),trees=t['trees'],crown_iou=round(iou,2))
        print(r); res.append(r)
    b.close()
json.dump(res,open("ergebnis.json","w"),indent=1)
