"""Bericht als eine A4-Seite an allen realen Plänen (strassenraum-testdaten/plaene). Aufruf: python3 tests/real_a4_test.py <ordner_plaene>"""
import sys,os,re
from playwright.sync_api import sync_playwright
TD=sys.argv[1] if len(sys.argv)>1 else "/home/claude/strassenraum-testdaten/plaene"
U="file://"+os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"index.html")
bad=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    for n in sorted(os.listdir(TD)):
        pg=b.new_page(viewport={"width":1440,"height":900});errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)));pg.route("**/gc.zgo.at/**",lambda r:r.abort());pg.goto(U)
        pg.set_input_files("#fb",os.path.join(TD,n));pg.wait_for_timeout(6500)
        pg.evaluate("(()=>{const o=[...document.querySelectorAll('#tz option')].find(x=>x.value);if(o)document.querySelector('#tz').value=o.value;fillReport()})()")
        pg.emulate_media(media="print");pdf=pg.pdf(format="A4",print_background=True)
        pages=len(re.findall(rb"/Type\s*/Page[^s]",pdf));ok=pages==1 and not errs
        print(n,pages,"OK" if ok else "FAIL",errs[:2],flush=True)
        if not ok:bad.append(n)
        pg.close()
    b.close()
sys.exit(1 if bad else 0)
