"""Zusammenführen gewählter Kreise und Markierung unsicherer Kreise an realen Plänen (Version 2.09).
Aufruf: python3 tests/real_merge_test.py <ordner_plaene> [screenshot_ordner]
Prüft den Ablauf (Rahmen, Knopf, Rückgängig, Markierung), keine Genauigkeit."""
import sys,os
from playwright.sync_api import sync_playwright
TD=sys.argv[1] if len(sys.argv)>1 else "/home/claude/strassenraum-testdaten/plaene"
SH=sys.argv[2] if len(sys.argv)>2 else None
U="file://"+os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"index.html")
PL=["wien_bernardgasse_abschnitt3_gestaltungsplan.png","wien_seidengasse_praesentationsplan_ma28.png"]
fails=[]
def check(ok,msg):
    print(("OK   " if ok else "FAIL ")+msg,flush=True)
    if not ok: fails.append(msg)
with sync_playwright() as p:
    b=p.chromium.launch()
    for n in PL:
        pg=b.new_page(viewport={"width":1440,"height":900});errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)));pg.route("**/gc.zgo.at/**",lambda r:r.abort());pg.goto(U)
        pg.set_input_files("#fb",os.path.join(TD,n));pg.wait_for_timeout(7000)
        pg.click('#ptb .tb[data-p="p1"]');pg.click("#bWand");pg.locator("#ov").scroll_into_view_if_needed();pg.wait_for_timeout(300)
        n0=pg.evaluate("vis().length");ns=pg.evaluate("__sus().length")
        check(ns>0,f"[{n[:20]}] unsichere Kreise markiert ({ns} von {n0})")
        # zwei nahe Kreise per Rahmen wählen
        box=pg.evaluate("""(()=>{const s=__sus(),v=vis();for(const q of s){const a=v.filter(c=>c!==q).sort((u,w)=>Math.hypot(u.x-q.x,u.y-q.y)-Math.hypot(w.x-q.x,w.y-q.y))[0];if(a&&Math.hypot(a.x-q.x,a.y-q.y)<a.r+q.r){const g=[q,a];
          const o=v.filter(c=>!g.includes(c)&&g.some(h=>Math.hypot(h.x-c.x,h.y-c.y)<h.r+c.r+6));if(o.length)continue;
          return [Math.min(...g.map(c=>c.x-c.r-2))/W,Math.min(...g.map(c=>c.y-c.r-2))/H,Math.max(...g.map(c=>c.x+c.r+2))/W,Math.max(...g.map(c=>c.y+c.r+2))/H]}}return null})()""")
        check(box is not None,f"[{n[:20]}] Paar gefunden")
        if not box: continue
        bb=pg.locator("#ov").bounding_box()
        pg.mouse.move(bb["x"]+bb["width"]*box[0],bb["y"]+bb["height"]*box[1]);pg.mouse.down();pg.mouse.move(bb["x"]+bb["width"]*box[2],bb["y"]+bb["height"]*box[3],steps=6);pg.mouse.up();pg.wait_for_timeout(500)
        check(pg.evaluate("msel.length")>=2,"Rahmen wählt mindestens 2")
        check(pg.locator("#tmrg").is_visible(),"Zusammenführen-Knopf sichtbar")
        if SH: pg.screenshot(path=f"{SH}/merge_{n[:12]}_vor.png")
        pg.click("#tmrg");pg.wait_for_timeout(1500)
        n1=pg.evaluate("vis().length");check(n1==n0-1,f"Zusammengeführt ({n0} → {n1})")
        check(pg.evaluate("!!sel&&sel.man"),"Neue Krone ist gewählt und manuell")
        check(pg.locator("#tmrg").is_hidden(),"Knopf nach dem Zusammenführen weg")
        pg.click("#undo");pg.wait_for_timeout(1500)
        check(pg.evaluate("vis().length")==n0,"Rückgängig stellt die Kreise wieder her")
        check(not errs,f"keine Seitenfehler {errs[:2]}")
        pg.close()
    b.close()
sys.exit(1 if fails else 0)
