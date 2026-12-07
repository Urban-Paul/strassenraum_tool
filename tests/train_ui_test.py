"""Farben anlernen und Stil wiedererkennen. Aufruf: python3 tests/train_ui_test.py"""
import os,sys,shutil,tempfile
sys.path.insert(0,os.path.dirname(__file__))
from make_plan import make
from playwright.sync_api import sync_playwright
U="file://"+os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"index.html")
T=tempfile.mkdtemp(); P1=os.path.join(T,"a.png"); P2=os.path.join(T,"b.png"); make(P1); shutil.copy(P1,P2)
fails=[]
def check(ok,m):
    print(("OK   " if ok else "FAIL ")+m)
    if not ok: fails.append(m)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":900}); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e))); pg.route("**/gc.zgo.at/**",lambda r:r.abort()); pg.goto(U)
    pg.set_input_files("#fb",P1); pg.wait_for_timeout(2500)
    pg.locator("#ov").scroll_into_view_if_needed(); bb=pg.locator("#ov").bounding_box()
    cx,cy=pg.evaluate("[circ[0].x/W,circ[0].y/H]")
    def click(fx,fy):
        b2=pg.locator("#ov").bounding_box(); pg.mouse.click(b2["x"]+b2["width"]*fx,b2["y"]+b2["height"]*fy); pg.wait_for_timeout(1200)
    pg.click('#ptb .tb[data-p="p1"]'); pg.click("#bAll"); check(pg.evaluate("ed")=="trl","Anlernen: Werkzeug aktiv")
    click(cx,cy); check(pg.evaluate("TRN.length")==1 and pg.evaluate("TRN[0].cat")=="b","Krone angelernt")
    check(pg.evaluate("ed")=="trl","kein Sprung zur nächsten Kategorie")
    pg.evaluate("setTool(null)"); pg.click('#ptb .tb[data-p="p3"]'); pg.click("#sWand")
    click(.5,.5); check(pg.evaluate("TRN.length")==2 and pg.evaluate("TRN[1].cat")=="v","Fahrbahn über Strasse › Anklicken angelernt")
    pg.keyboard.press("Escape"); pg.evaluate("setTool(null)")
    check(pg.evaluate("circ.length")>=5,"Kronen nach Anlernen erkannt")
    pg.click("#gearb"); pg.click("#ftr summary"); pg.fill("#trnm","Test"); pg.click("#trsv"); check(pg.evaluate("JSON.parse(localStorage.getItem('ssty')).length")==1,"Stil gespeichert")
    pg.set_input_files("#fb",P2); pg.wait_for_timeout(2500)
    pg.wait_for_timeout(1500)
    check("Test" in pg.inner_text("#trh2") and pg.evaluate("TRN.length")==2,"Stil erkannt und angewendet")
    pg.click("#trh2 button"); check(pg.evaluate("TRN.length")==0,"Rückgängig entfernt Stil")
    pg.click("#trst button[data-a=d]"); check(pg.evaluate("JSON.parse(localStorage.getItem('ssty')).length")==0,"Stil gelöscht")
    check(not errs,"keine Konsolenfehler "+str(errs))
sys.exit(1 if fails else 0)
