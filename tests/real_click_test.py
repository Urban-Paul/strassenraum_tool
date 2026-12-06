"""Anklicken in der Werkzeugleiste an realen Plänen (strassenraum-testdaten/plaene).
Aufruf: python3 tests/real_click_test.py <ordner_plaene> [ausgabe.md]
Prüft je Plan: Klick auf eine Krone (Baum › Anklicken) lässt die Baumzahl nicht fallen,
Klick auf Rasen (Fläche › Rasen › Anklicken) lässt den Rasenanteil steigen, Werkzeug springt nicht weiter."""
import sys,os
from playwright.sync_api import sync_playwright
TD=sys.argv[1] if len(sys.argv)>1 else "/home/claude/strassenraum-testdaten/plaene"
OUT=sys.argv[2] if len(sys.argv)>2 else None
U="file://"+os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"index.html")
PL=[("wien_seidengasse_praesentationsplan_ma28.png",10),("wien_bernardgasse_abschnitt2_gestaltungsplan.png",34),("wien_bernardgasse_abschnitt3_gestaltungsplan.png",15),("muenchen_ludwigstrasse_2preis_lageplan.png",None),("zuerich_dufourstrasse_situation_planauflage.png",36)]
CROWN="""(()=>{const {Hh,S,V}=FT;for(const ci of [0,Math.floor(circ.length/2),circ.length-1]){const c=circ[ci];if(!c)continue;let best=null,bs=-1;for(let y=Math.max(0,Math.floor(c.y-c.r));y<Math.min(H,c.y+c.r);y++)for(let x=Math.max(0,Math.floor(c.x-c.r));x<Math.min(W,c.x+c.r);x++){if(Math.hypot(x-c.x,y-c.y)>c.r)continue;const p=y*W+x;if(Hh[p]>=55&&Hh[p]<=145&&S[p]>=.25){const sc=S[p]-Math.hypot(x-c.x,y-c.y)/c.r*.2;if(sc>bs){bs=sc;best=[x/W,y/H]}}}if(best)return best}const c=circ[0];return c?[c.x/W,c.y/H]:null})()"""
LAWN="""(()=>{const {Hh,S,V}=FT;const inC=(x,y)=>circ.some(c=>Math.hypot(c.x-x,c.y-y)<c.r*1.2);let best=null,bs=0;for(let y=6;y<H-6;y+=3)for(let x=6;x<W-6;x+=3){const p=y*W+x;if(D[p*4+3]<20)continue;if(!(Hh[p]>=70&&Hh[p]<=140&&S[p]>=.2&&S[p]<=.8&&V[p]>=.6)||S[p]<bs)continue;if(catAt(p)==='r'||inC(x,y))continue;let ok=true;for(const[dx,dy]of[[5,0],[-5,0],[0,5],[0,-5]]){const q=(y+dy)*W+x+dx;if(Math.abs(Hh[q]-Hh[p])>10||Math.abs(S[q]-S[p])>.06)ok=false}if(ok){bs=S[p];best=[x/W,y/H]}}return best})()"""
ST="({n:circ.length,k:LAST&&LAST.K,A:LAST&&LAST.A,r:(()=>{let c=0;for(let p=0;p<idx.length;p++)if(catAt(p)==='r')c++;return c/idx.length})()})"
fails=[];rows=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    for n,ref in PL:
        pg=b.new_page(viewport={"width":1440,"height":900});errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)));pg.route("**/gc.zgo.at/**",lambda r:r.abort());pg.goto(U)
        pg.set_input_files("#fb",os.path.join(TD,n));pg.wait_for_timeout(7000)
        s0=pg.evaluate(ST)
        pg.click('#ptb .tb[data-p="p1"]');pg.click("#bWand")
        pg.locator("#ov").scroll_into_view_if_needed();bb=pg.locator("#ov").bounding_box()
        pos=pg.evaluate(CROWN)
        s1=s0;note=""
        if pos:
            pg.mouse.click(bb["x"]+bb["width"]*pos[0],bb["y"]+bb["height"]*pos[1]);pg.wait_for_timeout(6000)
            s1=pg.evaluate(ST)
        ok1=s1["n"]>=s0["n"] and pg.evaluate("ed")=="tr"
        pg.keyboard.press("Escape");pg.evaluate("setTool(null)")
        pg.click('#ptb .tb[data-p="p2"]');pg.click('.zch[data-z="r"]');pg.click("#wStart")
        pl=pg.evaluate(LAWN);s2=s1
        if pl:
            bb=pg.locator("#ov").bounding_box();pg.mouse.click(bb["x"]+bb["width"]*pl[0],bb["y"]+bb["height"]*pl[1]);pg.wait_for_timeout(2500);s2=pg.evaluate(ST);note="Klickfarbe "+pg.evaluate("JSON.stringify((TRN.find(e=>e.cat==='r')||{}).c)")
        else: note="keine Rasenfläche gefunden"
        ok2=(s2["r"]>s1["r"]) if pl else True
        res=("OK" if ok1 and ok2 and not errs else "FAIL")
        if res=="FAIL": fails.append(n)
        d0=abs(s0["n"]-ref) if ref else None;d1=abs(s1["n"]-ref) if ref else None
        rows.append((n,ref,s0["n"],s1["n"],"%.1f"%(100*s1["k"]/s1["A"]) if s1["A"] else "-","%.2f"%(100*s0["r"]),"%.2f"%(100*s2["r"]),res+(" "+note if note else "")+(" "+str(errs) if errs else "")))
        print(rows[-1]);pg.close()
hdr="| Plan | Referenz Bäume | Bäume vorher | Bäume nach Krone-Klick | Überschirmung nach % | Rasen vorher % | Rasen nach Klick % | Ergebnis |\n|---|---|---|---|---|---|---|---|\n"
tab=hdr+"\n".join("| "+" | ".join("-" if v is None else str(v) for v in r)+" |" for r in rows)
print(tab)
if OUT:open(OUT,"w").write(tab+"\n")
sys.exit(1 if fails else 0)
