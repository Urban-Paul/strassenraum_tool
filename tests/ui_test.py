"""UI-Test für index.html mit synthetischem Plan (kein echter Plan).
Aufruf: python3 tests/ui_test.py   Exitcode 0 = bestanden."""
import os, re, sys, tempfile
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
from make_plan import make

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html")
TMP = tempfile.mkdtemp()
PLAN = os.path.join(TMP, "plan.png"); make(PLAN)
fails = []

def check(ok, msg):
    print(("OK   " if ok else "FAIL ") + msg)
    if not ok: fails.append(msg)

def inter(a, b, pad=0):
    return not (a["x"] + a["width"] <= b["x"] + pad or b["x"] + b["width"] <= a["x"] + pad or
                a["y"] + a["height"] <= b["y"] + pad or b["y"] + b["height"] <= a["y"] + pad)

def pt(pg, fx, fy):
    pg.evaluate("document.querySelector('#ov').scrollIntoView({block:'center'})")
    b = pg.locator("#ov").bounding_box()
    return b["x"] + b["width"] * fx, b["y"] + b["height"] * fy

def run(p, vp, scheme, mobile):
    tag = f"{vp[0]}px {scheme}"
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme, has_touch=False)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append(m.text))
    pg.goto(URL); pg.wait_for_timeout(400)
    pg.set_input_files("#fb", PLAN); pg.wait_for_timeout(2500)
    n0 = pg.evaluate("circ.length")
    check(n0 >= 5, f"[{tag}] Plan erkannt, {n0} Kronen")
    check(pg.locator("#undo").is_disabled(), f"[{tag}] Zurück ausgegraut ohne Änderung")

    # Baum: setzen, Zurück, löschen, Zurück
    pg.click('#ptb .tb[data-p="p1"]'); pg.wait_for_timeout(200)
    check(not pg.locator("#sub").is_visible(), f"[{tag}] Baum ohne Untermenü")
    x, y = pt(pg, .5, .12); pg.mouse.click(x, y); pg.wait_for_timeout(300)
    check(pg.evaluate("circ.length") == n0 + 1, f"[{tag}] Baum setzen")
    check(pg.locator("#tdel").is_visible(), f"[{tag}] Papierkorb am Baum sichtbar")
    pg.click("#tdel"); pg.wait_for_timeout(300)
    check(pg.evaluate("circ.length") == n0, f"[{tag}] Baum per Papierkorb löschen")
    pg.click("#undo"); pg.wait_for_timeout(300)
    check(pg.evaluate("circ.length") == n0 + 1, f"[{tag}] Zurück stellt gelöschten Baum her")
    pg.click("#undo"); pg.wait_for_timeout(300)
    check(pg.evaluate("circ.length") == n0, f"[{tag}] Zurück nimmt gesetzten Baum zurück")
    check(pg.locator("#undo").is_disabled(), f"[{tag}] Zurück wieder ausgegraut")

    # Straße: Pinsel, Umriss
    pg.click('#ptb .tb[data-p="p3"]'); pg.wait_for_timeout(200)
    ids = pg.evaluate("[...document.querySelectorAll('#sub .fm:not([hidden]) button')].map(b=>b.id)")
    check(ids == ["sAdd", "sDel", "aStart"], f"[{tag}] Straße: Pinsel, Radierer, Umriss ({ids})")
    e0 = pg.evaluate("stE.length")
    x1, y1 = pt(pg, .3, .4); x2, y2 = pt(pg, .5, .45)
    pg.click("#sAdd"); pg.mouse.move(x1, y1); pg.mouse.down(); pg.mouse.move((x1 + x2) / 2, (y1 + y2) / 2, steps=5); pg.mouse.move(x2, y2, steps=5); pg.mouse.up(); pg.wait_for_timeout(500)
    check(pg.evaluate("stE.length") == e0 + 1, f"[{tag}] Pinselstrich")
    pg.click("#undo"); pg.wait_for_timeout(400)
    check(pg.evaluate("stE.length") == e0, f"[{tag}] Zurück nach Pinselstrich")
    a0 = pg.evaluate("areas.length")
    pg.click("#aStart")
    for fx, fy in [(.1, .3), (.9, .3), (.9, .7), (.1, .7)]:
        pg.mouse.click(*pt(pg, fx, fy)); pg.wait_for_timeout(80)
    pg.mouse.click(*pt(pg, .1, .3)); pg.wait_for_timeout(500)
    check(pg.evaluate("areas.length") == a0 + 1, f"[{tag}] Umriss schließt per Klick auf ersten Punkt")
    pg.click("#undo"); pg.wait_for_timeout(400)
    check(pg.evaluate("areas.length") == a0, f"[{tag}] Zurück nach Umriss")

    # Fläche: Chip + Einzeichnen (Doppelklick), Anklicken
    pg.click('#ptb .tb[data-p="p2"]'); pg.wait_for_timeout(200)
    pg.click('.zch[data-z="r"]'); check(pg.evaluate("$('#zt').value") == "r", f"[{tag}] Flächentyp-Chip setzt Typ")
    z0 = pg.evaluate("zones.length")
    pg.evaluate("document.querySelector('#zStart').classList.contains('on')||document.querySelector('#zStart').click()")
    for fx, fy in [(.2, .5), (.4, .5), (.4, .62)]:
        pg.mouse.click(*pt(pg, fx, fy)); pg.wait_for_timeout(80)
    pg.mouse.dblclick(*pt(pg, .2, .62)); pg.wait_for_timeout(500)
    check(pg.evaluate("zones.length") == z0 + 1, f"[{tag}] Fläche schließt per Doppelklick")
    pg.click("#undo"); pg.wait_for_timeout(400)
    check(pg.evaluate("zones.length") == z0, f"[{tag}] Zurück nach Fläche")
    pg.click("#wStart"); pg.mouse.click(*pt(pg, .5, .95)); pg.wait_for_timeout(600)
    check(pg.evaluate("zones.length") == z0 + 1, f"[{tag}] Fläche anklicken")
    pg.click("#undo"); pg.wait_for_timeout(400)
    check(pg.evaluate("zones.length") == z0, f"[{tag}] Zurück nach Anklicken")

    # Mischfolge: Baum, Fläche, Zurück, Zurück
    pg.click('#ptb .tb[data-p="p1"]'); pg.mouse.click(*pt(pg, .7, .1)); pg.wait_for_timeout(300)
    pg.click('#ptb .tb[data-p="p3"]'); pg.click("#aStart")
    for fx, fy in [(.1, .2), (.3, .2), (.3, .35)]: pg.mouse.click(*pt(pg, fx, fy)); pg.wait_for_timeout(60)
    pg.mouse.click(*pt(pg, .1, .2)); pg.wait_for_timeout(400)
    pg.click("#undo"); pg.wait_for_timeout(300); pg.click("#undo"); pg.wait_for_timeout(300)
    check(pg.evaluate("circ.length") == n0 and pg.evaluate("areas.length") == a0, f"[{tag}] Zurück über Werkzeuge hinweg")
    pg.keyboard.press("Escape")

    # Untermenüs: keine Überlagerung
    for g in ["p3", "p2"]:
        pg.click(f'#ptb .tb[data-p="{g}"]'); pg.wait_for_timeout(250)
        boxes = pg.evaluate("[...document.querySelectorAll('#sub .fm:not([hidden]) button')].map(b=>{const r=b.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}})")
        ok = all(not inter(boxes[i], boxes[j]) for i in range(len(boxes)) for j in range(i + 1, len(boxes)))
        check(ok, f"[{tag}] Untermenü {g}: Knöpfe überlappen nicht")
        sub = pg.locator("#sub").bounding_box(); tb = pg.locator("#ptb").bounding_box(); cv = pg.locator("#ov").bounding_box()
        check(not inter(sub, tb) and not inter(sub, cv), f"[{tag}] Untermenü {g}: Feld überlappt weder Leiste noch Plan")
    tbb = pg.evaluate("[...document.querySelectorAll('#ptb .tb')].filter(b=>b.offsetParent).map(b=>{const r=b.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}})")
    check(all(not inter(tbb[i], tbb[j], 1) for i in range(len(tbb)) for j in range(i + 1, len(tbb))), f"[{tag}] Leistenknöpfe überlappen nicht")
    pg.click('#ptb .tb[data-p="p2"]')

    # Zahnrad
    pg.click("#gearb"); pg.wait_for_timeout(200)
    check(pg.locator("#sClr").is_visible() and pg.locator("#zClr").is_visible() and pg.locator("#aClr").is_visible(), f"[{tag}] Zahnrad enthält Zurücksetzen")
    pg.click("#gearb")

    # Zielwert, Details, Amsel
    pg.select_option("#tzw", "wsb")
    BIRD = """(()=>{const b=document.getElementById('bird');if(!b)return null;const r=b.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height,fly:b.classList.contains('fly'),vis:getComputedStyle(b).display!=='none'}})()"""
    HIT = """b=>[...document.querySelectorAll('h1,h2,p,label,button,summary,input,select,.kpi,td,th')].filter(e=>{const r=e.getBoundingClientRect();if(!r.width||!r.height||!e.offsetParent)return false;const dt=e.tagName!=='SUMMARY'&&e.closest('details:not([open])');if(dt)return false;
          const ix=Math.min(r.right+scrollX,b.x+b.width)-Math.max(r.left+scrollX,b.x),iy=Math.min(r.bottom+scrollY,b.y+b.height)-Math.max(r.top+scrollY,b.y);return ix>6&&iy>6}).map(e=>e.tagName+':'+(e.textContent||'').trim().slice(0,30))"""
    # Amsel: warten bis sie gelandet ist, Schnitt mit allen Textknoten muss leer sein, auch nach Aufklappen
    TXT = """b=>{const hits=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){if(!n.textContent.trim())continue;const p=n.parentElement;if(!p||p.id==='bird'||p.closest('#bird,script,style,[hidden]')||!p.offsetParent&&getComputedStyle(p).position!=='fixed')continue;if(p.closest('details:not([open])')&&p.tagName!=='SUMMARY'&&!p.closest('summary'))continue;const r=document.createRange();r.selectNodeContents(n);for(const q of r.getClientRects()){if(!q.width||!q.height)continue;const ix=Math.min(q.right+scrollX,b.x+b.width)-Math.max(q.left+scrollX,b.x),iy=Math.min(q.bottom+scrollY,b.y+b.height)-Math.max(q.top+scrollY,b.y);if(ix>4&&iy>4){hits.push(n.textContent.trim().slice(0,25));break}}}return hits}"""
    pg.evaluate("window.scrollTo(0,0)")
    landed = False
    try:
        pg.wait_for_function("(()=>{const b=document.getElementById('bird');return !b||getComputedStyle(b).display==='none'||(!b.classList.contains('fly'))})()", timeout=25000)
        pg.wait_for_timeout(1200); landed = True
    except Exception: pass
    bird = pg.evaluate(BIRD)
    if bird and bird["vis"]:
        check(landed, f"[{tag}] Amsel gelandet")
        check(not pg.evaluate(TXT, bird), f"[{tag}] Amsel schneidet keinen Textknoten {pg.evaluate(TXT, bird)[:3]}")
        for d in pg.query_selector_all("#ev details"): d.evaluate("e=>e.open=true")
        pg.wait_for_timeout(1200); b2 = pg.evaluate(BIRD)
        if b2: check(not pg.evaluate(TXT, b2), f"[{tag}] Amsel schneidet nach Aufklappen keinen Textknoten {pg.evaluate(TXT, b2)[:3]}")
    else:
        check(True, f"[{tag}] Amsel ausgeblendet (Handy oder fertig)")
        for d in pg.query_selector_all("#ev details"): d.evaluate("e=>e.open=true")
        pg.wait_for_timeout(500)

    # Lärmkarte schlank, Bestand in Kühlzeile, Was fehlt
    check(pg.evaluate("document.querySelector('#k3').closest('.card').classList.contains('slim')"), f"[{tag}] Lärmkarte ohne Aussage schlank")
    pg.evaluate("document.querySelectorAll('#ev details').forEach(d=>d.open=false)"); pg.wait_for_timeout(200)
    check(pg.evaluate("document.querySelector('#k3').closest('.card').getBoundingClientRect().height")<(150 if mobile else 110), f"[{tag}] Lärmkarte niedrig")
    check("bis zum ziel fehlen" in pg.evaluate("document.querySelector('#k1').innerText").lower(), f"[{tag}] Was fehlt bis zum Ziel sichtbar")
    # Ergebniskarten, Spalte, Flächentyp-Name
    check(pg.evaluate("document.querySelectorAll('#ev .bg').length")==3, f"[{tag}] Bullet Graphs für Kühlung, Regen, Natur (Lärm ohne Aussage ausgeblendet)")
    check(pg.evaluate("!document.getElementById('bhint').hidden"), f"[{tag}] Hinweis Bestand speichern einmal über den Karten")
    check("Versiegelungsgrad" not in pg.evaluate("document.querySelector('#ev').innerText"), f"[{tag}] nur eine Versiegelungszahl")
    pg.evaluate("document.querySelector('#ev .resgrid').scrollIntoView()")
    dy = pg.evaluate("document.querySelector('.resl').getBoundingClientRect().top-document.querySelector('.resgrid').getBoundingClientRect().top")
    check(abs(dy) < 2, f"[{tag}] Kennzahlen-Spalte oben ausgerichtet ({dy:.0f})")
    pg.click('#ptb .tb[data-p="p2"]')
    nm = pg.evaluate("(document.querySelector('.zname')||{}).textContent||''")
    check(len(nm) > 3, f"[{tag}] Flächentyp-Name neben Chips: {nm}")
    pg.click('#ptb .tb[data-p="p2"]')

    # Moduswechsel
    sw = pg.locator("[data-mode],#modeSw button,.msw button").first
    pg.evaluate("window.scrollTo(0,0)")
    check(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), f"[{tag}] kein horizontaler Seitenscroll")

    # Bericht
    pg.evaluate("fillReport()"); pg.emulate_media(media="print")
    pdf = pg.pdf(format="A4", print_background=True)
    if os.environ.get("SHOTS"): open(os.path.join(os.environ["SHOTS"], f"rep1_{vp[0]}_{scheme}.pdf"), "wb").write(pdf)
    pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf))
    check(pages == 1, f"[{tag}] Bericht eine A4-Seite ({pages})")
    pg.emulate_media(media="screen")
    # Vergleich: zwei Pläne, Small Multiples, Bericht mit Vergleichsseite (zwei Seiten)
    pg.click("#cadd"); pg.wait_for_timeout(300)
    pg.click('#ptb .tb[data-p="p1"]'); pg.mouse.click(*pt(pg, .6, .1)); pg.wait_for_timeout(300)
    pg.click("#cadd"); pg.wait_for_timeout(400)
    check(pg.evaluate("document.querySelectorAll('#ctab .cmr .bg').length")==6, f"[{tag}] Small Multiples: 3 Kennwerte x 2 Pläne")
    gl = pg.evaluate("[...document.querySelectorAll('#ctab .cmg')].map(g=>[...g.querySelectorAll('.bgs')].map(b=>Math.round(b.getBoundingClientRect().width)))")
    check(all(len(set(w))==1 for w in gl) and len(gl)>0, f"[{tag}] Small Multiples: alle Spuren je Kennwert gleich lang {gl}")
    cm = pg.evaluate("[...document.querySelectorAll('#ctab .cmr')].every(r=>{const a=r.getBoundingClientRect(),c=r.parentElement.getBoundingClientRect();return a.right<=c.right+1&&r.scrollWidth<=r.clientWidth+1})")
    check(cm, f"[{tag}] Small Multiples ohne Überlauf")
    if os.environ.get("DBG"): print(pg.evaluate("""(()=>{let e=document.querySelector('#cmpl'),o=[];while(e&&e!==document.documentElement){const r=e.getBoundingClientRect();o.push(e.tagName+'.'+e.className+' '+Math.round(r.left)+'-'+Math.round(r.right)+' '+getComputedStyle(e).display);e=e.parentElement}return o})()"""))
    off = pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1&&!e.closest('.ctw,#bird,.adv-map')&&getComputedStyle(e).position!=='fixed').slice(0,5).map(e=>e.tagName+'.'+e.className+' '+Math.round(e.getBoundingClientRect().right))")
    check(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), f"[{tag}] Vergleich ohne horizontalen Scroll {off}")
    if os.environ.get("SHOTS"): pg.locator("#cmpl").screenshot(path=os.path.join(os.environ["SHOTS"], f"cmp_{vp[0]}_{scheme}.png"))
    ks = pg.evaluate("[...document.querySelectorAll('#ctab .ctb thead .cmk')].map(e=>e.textContent)")
    check(ks == ["A", "B"], f"[{tag}] Kennungen A/B in der Vergleichstabelle {ks}")
    g = pg.evaluate("(()=>{const r=q=>document.querySelector(q).getBoundingClientRect();return{k1:r('#k1').top,cm:r('#cmpl').top,bs:r('.bsv').top,pr:r('#prt').top,rl:r('.resl').right,cl:r('#cmpl').left,ou:r('#out').top}})()")
    if mobile: check(g["ou"] < g["k1"] < g["bs"] < g["cm"] < g["pr"], f"[{tag}] Handy-Reihenfolge: Kennzahl, Karten, Bestand, Vergleich, Bericht")
    else: check(g["cl"] >= g["rl"] - 1, f"[{tag}] Vergleich liegt in der rechten Spalte")
    def lum(c):
        v = [x / 255 for x in c]; v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]; return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    cc = pg.evaluate("(()=>{const s=getComputedStyle(document.querySelector('#cadd'));const p=x=>x.match(/\\d+/g).slice(0,3).map(Number);return[p(s.color),p(s.backgroundColor)]})()")
    l1, l2 = lum(cc[0]), lum(cc[1]); cr = (max(l1, l2) + .05) / (min(l1, l2) + .05)
    check(cr >= 4.5, f"[{tag}] Knopf Vergleichsliste Kontrast {cr:.1f}:1")
    pg.evaluate("fillReport()"); pg.emulate_media(media="print")
    pdf2 = pg.pdf(format="A4", print_background=True)
    if os.environ.get("SHOTS"): open(os.path.join(os.environ["SHOTS"], f"rep_{vp[0]}_{scheme}.pdf"), "wb").write(pdf2)
    pages2 = len(re.findall(rb"/Type\s*/Page[^s]", pdf2))
    check(pages2 == 2, f"[{tag}] Bericht mit Vergleich: Plan-Seite plus Vergleichsseite ({pages2})")
    pg.emulate_media(media="screen")
    check(not errs, f"[{tag}] keine Konsolenfehler {errs[:2]}")
    ctx.close(); br.close()

with sync_playwright() as p:
    for vp, sc, mob in [c for c in [((1440, 900), "light", False), ((1440, 900), "dark", False), ((390, 844), "light", True), ((390, 844), "dark", True)] if not os.environ.get("ONLY") or str(c[0][0])==os.environ["ONLY"]]:
        run(p, vp, sc, mob)
print("\nErgebnis:", "BESTANDEN" if not fails else f"{len(fails)} Fehler")
sys.exit(1 if fails else 0)
