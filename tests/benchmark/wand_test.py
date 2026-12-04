# Straße › Anklicken: Aufruf im Ordner mit plans/ (gen.py), z. B. python3 wand_test.py A_flach_0
import sys,os,numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
U="file:///home/claude/strassenraum_tool/index.html"
clicks=[(0.1,0.5),(0.5,0.42),(0.5,0.6),(0.55,0.1),(0.52,0.9)]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":950})
    errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.route("**/gc.zgo.at/**", lambda r: r.abort()); pg.goto(U)
    for f in sys.argv[1:]:
        import json
        pg.goto(U); pg.set_input_files("#fb", f"plans/{f}.png"); pg.wait_for_timeout(5000)
        t=json.load(open(f"plans/{f}.json"))
        st=np.load(f"plans/{f}_street.npy").mean()
        m0=pg.evaluate("metrics()")
        pg.click('#ptb .tb[data-p="p3"]'); pg.click("#sWand")
        bb=pg.locator("#ov").bounding_box()
        for fx,fy in clicks:
            pg.mouse.click(bb["x"]+fx*bb["width"],bb["y"]+fy*bb["height"]); pg.wait_for_timeout(600)
        m=pg.evaluate("metrics()")
        print(f,"wahr Raum",round(100*st,1),"kd",round(100*t['kd'],1),"| vorher kd",round(100*m0['ue'],1),"| nachher kd",round(100*m['ue'],1),"Raum",pg.inner_text("#urp"),"Hinweis",pg.evaluate("document.querySelector('#swn').hidden"),errs)
        pg.screenshot(path=f"/tmp/w/bm/{f}.png")
    b.close()
