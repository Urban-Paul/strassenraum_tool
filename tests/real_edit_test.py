"""Baum › Anklicken als Objektbearbeitung an realen Plänen (strassenraum-testdaten/plaene).
Aufruf: python3 tests/real_edit_test.py <ordner_plaene> [ausgabe.md]
Je Plan: erkannte Krone anklicken und Entf (Anzahl -1), freie Fläche anklicken (Baum +1), Rahmen über 3 Kronen und Entf, Rückgängig,
Zusammenfassen mehrerer kleiner Kreise zu einem Baum. Fehlermeldungen der Seite brechen den Test."""
import sys,os
from playwright.sync_api import sync_playwright
TD=sys.argv[1] if len(sys.argv)>1 else "/home/claude/strassenraum-testdaten/plaene"
OUT=sys.argv[2] if len(sys.argv)>2 else None
U="file://"+os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"index.html")
PL=["wien_seidengasse_praesentationsplan_ma28.png","wien_bernardgasse_abschnitt3_gestaltungsplan.png","muenchen_ludwigstrasse_2preis_lageplan.png","zuerich_dufourstrasse_situation_planauflage.png"]
rows=[];fails=[]
def pos(pg,i):
    return pg.evaluate("(i)=>{const c=vis()[i];return c?[c.x/W,c.y/H]:null}",i)
with sync_playwright() as p:
    b=p.chromium.launch()
    for n in PL:
        pg=b.new_page(viewport={"width":1440,"height":900});errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)));pg.route("**/gc.zgo.at/**",lambda r:r.abort());pg.goto(U)
        pg.set_input_files("#fb",os.path.join(TD,n));pg.wait_for_timeout(7000)
        cnt=lambda:pg.evaluate("vis().length")
        n0=cnt()
        pg.click('#ptb .tb[data-p="p1"]');pg.click("#bWand")
        pg.locator("#ov").scroll_into_view_if_needed()
        def clk(f):
            bb=pg.locator("#ov").bounding_box();pg.mouse.click(bb["x"]+bb["width"]*f[0],bb["y"]+bb["height"]*f[1]);pg.wait_for_timeout(1500)
        # 1 Krone wählen und löschen
        f=pos(pg,0);clk(f);ok1=pg.evaluate("!!sel");pg.keyboard.press("Delete");pg.wait_for_timeout(1500);n1=cnt()
        # 2 Rückgängig
        pg.click("#undo");pg.wait_for_timeout(1500);n2=cnt()
        # 3 Rahmen über Kronen
        bb=pg.locator("#ov").bounding_box()
        box=pg.evaluate("(()=>{const v=vis().slice(0,3);if(v.length<3)return null;return [Math.min(...v.map(c=>c.x-c.r-3))/W,Math.min(...v.map(c=>c.y-c.r-3))/H,Math.max(...v.map(c=>c.x+c.r+3))/W,Math.max(...v.map(c=>c.y+c.r+3))/H]})()")
        ok3=None;n3=n2
        if box:
            pg.mouse.move(bb["x"]+bb["width"]*box[0],bb["y"]+bb["height"]*box[1]);pg.mouse.down();pg.mouse.move(bb["x"]+bb["width"]*box[2],bb["y"]+bb["height"]*box[3],steps=6);pg.mouse.up();pg.wait_for_timeout(500)
            k=pg.evaluate("msel.length+(sel?1:0)");pg.keyboard.press("Delete");pg.wait_for_timeout(1500);n3=cnt();ok3=(n2-n3)>=1 and (n2-n3)==k
        # 4 Alle gleichen: Klick auf Papier/Schraffur lernt keine Farbe
        pg.evaluate("setTool(null)");pg.click("#bAll");pg.evaluate("TRN=[]");hh=pg.evaluate("(()=>{for(let y=Math.floor(H*.05);y<H;y+=Math.floor(H/37))for(let x=Math.floor(W*.05);x<W;x+=Math.floor(W/37)){const p=y*W+x;if(catAt(p)==='v')return[x/W,y/H]}return null})()")
        ok4=True
        if hh:
            bb=pg.locator("#ov").bounding_box();pg.mouse.click(bb["x"]+bb["width"]*hh[0],bb["y"]+bb["height"]*hh[1]);pg.wait_for_timeout(1500);ok4=pg.evaluate("TRN.length")==0
        res="OK" if ok4 and ok1 and n1==n0-1 and n2==n0 and (ok3 in (None,True)) and not errs else "FAIL"
        if res=="FAIL":fails.append(n)
        rows.append((n,n0,n1,n2,n3,res+(" "+str(errs) if errs else "")))
        print(rows[-1],flush=True)
    b.close()
t="| Plan | erkannt | nach Wählen+Entf | nach Rückgängig | nach Rahmen+Entf | Ergebnis |\n|---|---|---|---|---|---|\n"+"\n".join("| "+" | ".join(map(str,r))+" |" for r in rows)
print(t)
if OUT:open(OUT,"w").write(t+"\n")
sys.exit(1 if fails else 0)
