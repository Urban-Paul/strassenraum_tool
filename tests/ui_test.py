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
    # Anleitung 1-2-3: eingeklappt, weich aufklappbar, Zustand wird gemerkt
    check(pg.get_attribute("#howb", "aria-expanded") == "false" and pg.evaluate("document.querySelector('#howp').getBoundingClientRect().height") < 2, f"[{tag}] Anleitung zu Beginn eingeklappt")
    check(pg.inner_text("#howb").strip().startswith("So geht"), f"[{tag}] Anleitung: Zeile 'So geht's'")
    check("Entwurf laden" in pg.inner_text("#sec1 h2") and "Vorentwürfe in der Draufsicht, PDF, PNG oder JPG" in pg.inner_text("label.req"), f"[{tag}] Schritt 1 heisst 'Entwurf laden', Hinweis am Knopf")
    check("beta" in pg.inner_text("#mB").lower() and "alpha" in pg.inner_text("#mA").lower() and "Alpha" in pg.get_attribute("#eA", "aria-label") and "Beta" in pg.get_attribute("#eB", "aria-label"), f"[{tag}] Kennzeichen: Basic Beta, Advanced Alpha")
    pg.click("#howb"); pg.wait_for_timeout(700)
    check(pg.get_attribute("#howb", "aria-expanded") == "true" and pg.evaluate("document.querySelector('#howp').getBoundingClientRect().height") > 20, f"[{tag}] Anleitung klappt auf")
    pg.reload(); pg.wait_for_timeout(500)
    check(pg.get_attribute("#howb", "aria-expanded") == "true", f"[{tag}] Anleitung merkt den Zustand (aufgeklappt)")
    pg.click("#howb"); pg.wait_for_timeout(600)
    pg.reload(); pg.wait_for_timeout(500)
    check(pg.get_attribute("#howb", "aria-expanded") == "false", f"[{tag}] Anleitung merkt den Zustand (eingeklappt)")
    pg.set_input_files("#fb", PLAN); pg.wait_for_timeout(2500)
    n0 = pg.evaluate("circ.length")
    check(n0 >= 5, f"[{tag}] Plan erkannt, {n0} Kronen")
    check(pg.locator("#undo").is_disabled(), f"[{tag}] Zurück ausgegraut ohne Änderung")

    # Baum: setzen, Zurück, löschen, Zurück
    pg.click('#ptb .tb[data-p="p1"]'); pg.wait_for_timeout(200)
    check(pg.locator("#sub #bWand").count()==1 and pg.locator("#sub button:visible").count()==2, f"[{tag}] Baum-Untermenü Anklicken und Alle gleichen")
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

    # Strasse: Pinsel, Umriss
    pg.click('#ptb .tb[data-p="p3"]'); pg.wait_for_timeout(200)
    ids = pg.evaluate("[...document.querySelectorAll('#sub .fm:not([hidden]) button')].map(b=>b.id)")
    check(ids == ["sAdd", "sDel", "sWand", "aStart"], f"[{tag}] Strasse: Pinsel, Radierer, Anklicken, Umriss ({ids})")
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
    check(pg.evaluate("areas.length") == a0 + 1, f"[{tag}] Umriss schliesst per Klick auf ersten Punkt")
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
    check(pg.evaluate("zones.length") == z0 + 1, f"[{tag}] Fläche schliesst per Doppelklick")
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
    pg.select_option("#tzw", "wsb"); pg.wait_for_timeout(600)
    # Skalenrichtung: Natur und Kühlung grün nach rechts, Regen grün links
    def bandcols(sel):
        return pg.evaluate("(q=>[...document.querySelectorAll(q+' .bgb')].map(e=>{const m=getComputedStyle(e).backgroundColor.match(/[\\d.]+/g).map(Number);return m.slice(0,3)}))", sel)
    for sel, nm, good_right in [("#k4", "Natur", True), ("#k1", "Kühlung", True), ("#k2", "Regen", False)]:
        c = bandcols(sel)
        if len(c) >= 2:
            gl, gr = c[0][1] - c[0][0], c[-1][1] - c[-1][0]
            check((gr > gl) if good_right else (gl > gr), f"[{tag}] Skala {nm}: grün {'rechts' if good_right else 'links'} ({c[0]} / {c[-1]})")
        else:
            check(pg.evaluate("(q=>/linear-gradient/.test(getComputedStyle(document.querySelector(q+' .bgb')).backgroundImage))", sel), f"[{tag}] Skala {nm}: Verlauf")
    # Torte: Muster statt Plaketten
    pp = pg.evaluate("(()=>{const s=document.querySelector('#out .pie svg');return{pat:s.querySelectorAll('pattern').length,badge:s.querySelectorAll('.bd circle[r=\"18\"]').length,fills:[...s.querySelectorAll('.sg')].map(e=>e.getAttribute('stroke')),cars:s.querySelectorAll('.sy[data-k=v]').length,line:s.querySelectorAll('.bd path[stroke=\"#f5d547\"],.bd circle[stroke=\"#f5d547\"]').length,park:s.querySelectorAll('.bd path[stroke=\"#fff\"]').length,sym:s.querySelectorAll('.sy').length,side:s.querySelectorAll('use').length}})()")
    check(pp["pat"] == 5 and pp["badge"] == 0, f"[{tag}] Torte: 5 Muster, keine Plaketten ({pp['pat']}/{pp['badge']})")
    check(any(f.startswith("url(#p") for f in pp["fills"]) and any(f.startswith("url(#pv") for f in pp["fills"]), f"[{tag}] Torte: Segmente mit Muster {pp['fills']}")
    check(pp["cars"] >= 1 and pp["line"] == 1 and pp["park"] >= 2, f"[{tag}] Torte: Strasse mit Mittellinie, Stellplatzmarkierung und {pp['cars']} stehenden Autos")
    check(pp["sym"] >= 3 and pp["side"] >= 5, f"[{tag}] Torte 2,5D: {pp['sym']} stehende Symbole, Seitenkante aus {pp['side']} Lagen")
    rr = pg.evaluate("(()=>{const r=document.querySelector('#out .pie svg .sg').getBoundingClientRect();return r.height/r.width})()")
    check(rr >= 0.75, f"[{tag}] Torte: Seitenverhältnis des Rings {rr:.2f} >= 0,75")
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
    check(pg.evaluate("!!document.querySelector('#k1b .bg')") and "bis zum ziel fehlen" not in pg.evaluate("document.querySelector('#k1').innerText").lower(), f"[{tag}] Mikroklima: zweiter Balken Begrünung, kein Fehlt-Satz")
    # Ergebniskarten, Spalte, Flächentyp-Name
    check(pg.evaluate("document.querySelectorAll('#ev .bg').length")==4, f"[{tag}] Bullet Graphs für Kronendeckung, Begrünung, Regen, Natur (Lärm ohne Aussage ausgeblendet)")
    check(pg.evaluate("!document.getElementById('bhint')"), f"[{tag}] kein doppelter Vergleichshinweis über den Karten")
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

    # Regenzeile
    rt = pg.evaluate("document.querySelector('#k2').innerText")
    check(re.search(r"Von 100 Litern Regen müssen \d+ Liter in die Kanalisation abgeleitet werden", rt) is not None, f"[{tag}] Regenzeile neu: {rt[:80]!r}")
    check("alles versickert" in rt and "alles im Kanal" in rt, f"[{tag}] Regenskala mit Endbeschriftung")
    check(pg.evaluate("!!document.querySelector('#k2 .bgl b')"), f"[{tag}] Regenzahl fett")
    ob = pg.evaluate("[...document.querySelectorAll('#k2 .bgb')].map(e=>+e.style.opacity)")
    check(len(ob) == 4 and ob == sorted(ob) and ob[0] < ob[-1], f"[{tag}] Regenbänder hell bei 0, dunkel bei 100 {ob}")

    # Kronen ausserhalb der Strasse werden ganz gezeichnet
    pg.click('#ptb .tb[data-p="p3"]'); pg.click("#aStart")
    for fx, fy in [(.05, .3), (.45, .3), (.45, .7), (.05, .7)]:
        pg.mouse.click(*pt(pg, fx, fy)); pg.wait_for_timeout(80)
    pg.mouse.click(*pt(pg, .05, .3)); pg.wait_for_timeout(600)
    ue0 = pg.evaluate("metrics().ue")
    arcs = pg.evaluate("""()=>{let n=0;const o=CanvasRenderingContext2D.prototype.arc;CanvasRenderingContext2D.prototype.arc=function(x,y,r,...a){if(circ.some(c=>Math.abs(c.r-r)<1e-6&&Math.abs(c.x-x)<1e-6&&Math.abs(c.y-y)<1e-6))n++;return o.call(this,x,y,r,...a)};drawOv();CanvasRenderingContext2D.prototype.arc=o;return [n,circ.length,vis().length]}""")
    check(arcs[1] > arcs[2] and arcs[0] >= arcs[1], f"[{tag}] Kronen ausserhalb der Strasse gezeichnet (Bögen {arcs[0]}, Kronen {arcs[1]}, gerechnet {arcs[2]})")
    check(abs(pg.evaluate("metrics().ue") - ue0) < 1e-12, f"[{tag}] Kennwert unverändert durch Zeichnen")
    pg.click("#undo"); pg.wait_for_timeout(400); pg.keyboard.press("Escape")

    # Randstreifen Basic/Advanced
    eA = pg.locator("#eA").bounding_box()
    check(pg.locator("#eA").is_visible() and eA["height"] >= vp[1] - 2 and eA["x"] + eA["width"] >= vp[0] - 1, f"[{tag}] Basic: Streifen rechts, volle Höhe, sichtbar")
    check(not pg.locator("#eB").is_visible(), f"[{tag}] Basic: kein Streifen links")
    check(pg.evaluate("document.getElementById('eA').getAttribute('aria-label')").startswith("Zu Advanced"), f"[{tag}] Streifen mit Screenreader-Name")
    pg.focus("#eA"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    check(pg.evaluate("document.body.classList.contains('adv')"), f"[{tag}] Streifen rechts (Tastatur) wechselt zu Advanced")
    eB = pg.locator("#eB").bounding_box()
    check(pg.locator("#eB").is_visible() and eB["height"] >= vp[1] - 2 and eB["x"] <= 1 and not pg.locator("#eA").is_visible(), f"[{tag}] Advanced: Streifen links, volle Höhe")
    pg.evaluate("document.querySelector('#area').value=2000"); pg.evaluate("document.querySelector('#as5').open=true"); pg.wait_for_timeout(500)
    bo = pg.inner_text("#bOut")
    check("P411" in bo and "B311" in bo and pg.locator("#as5").is_visible(), f"[{tag}] Advanced: Schritt Biotopwert zeigt Codes P411 und B311")
    pg.click('.bsb[data-k="a"][data-v="2"]'); pg.click('.bsb[data-k="h"][data-v="1"]'); pg.wait_for_timeout(200)
    check("B323" in pg.inner_text("#bOut"), f"[{tag}] Biotopwert: alt und gebietsfremd gibt B323")
    n0 = pg.evaluate("circ.length")
    if n0 >= 2:
        pg.evaluate("__adv.ATS.clear();__adv.ATS.add(circ[0]);__adv.atDraw()"); pg.wait_for_timeout(150)
        check("1 Element gewählt" in pg.inner_text("#btn"), f"[{tag}] Biotopwert: Auswahl zeigt 1 Element")
        pg.click('.bsb[data-k="t"][data-v="1"]'); pg.wait_for_timeout(200)
        bo = pg.inner_text("#bOut")
        check("B112" in bo and "B323" in bo and pg.evaluate("circ[0].bt===1&&circ[1].bt===undefined"), f"[{tag}] Biotopwert: Gebüsch nur für gewählten Baum, Rest B323")
        pg.click("#btx"); pg.wait_for_timeout(100)
        pg.click('.bsb[data-k="t"][data-v="0"]'); pg.wait_for_timeout(200)
        check("B112" not in pg.inner_text("#bOut") and pg.evaluate("circ.every(c=>c.bt===undefined)"), f"[{tag}] Biotopwert: ohne Auswahl gilt Wahl für alle")
    pg.evaluate("document.querySelector('#as1').open=true")
    # Karte: Plan fest in der Mitte, Radzoom stufenlos
    pg.evaluate("document.querySelector('#aMap').scrollIntoView({block:'center'})"); pg.wait_for_timeout(500)
    def cen():
        return pg.evaluate("(()=>{const m=document.getElementById('aMap').getBoundingClientRect(),p=document.getElementById('aPl').getBoundingClientRect();return [p.x+p.width/2-(m.x+m.width/2),p.y+p.height/2-(m.y+m.height/2),p.width,document.getElementById('aPl').hidden]})()")
    c0 = cen()
    check(not c0[3] and abs(c0[0]) < 2 and abs(c0[1]) < 2, f"[{tag}] Plan liegt in der Kartenmitte {c0[:2]}")
    z0 = pg.evaluate("__adv.getZ()")
    pg.evaluate("(()=>{const m=document.getElementById('aMap');for(let i=0;i<10;i++)m.dispatchEvent(new WheelEvent('wheel',{deltaY:-10,bubbles:true,cancelable:true}))})()")
    z1 = pg.evaluate("__adv.getZ()")
    check(0 < z1 - z0 < 1, f"[{tag}] 10 kleine Radereignisse ändern Zoom um weniger als 1 Stufe ({z1 - z0:.2f})")
    pg.wait_for_timeout(600)
    mb = pg.locator("#aMap").bounding_box(); L0 = pg.evaluate("__adv.getLoc()")
    pg.mouse.move(mb["x"] + mb["width"] / 2, mb["y"] + mb["height"] / 2); pg.mouse.down(); pg.mouse.move(mb["x"] + mb["width"] / 2 + 60, mb["y"] + mb["height"] / 2 + 30, steps=6)
    mv = pg.evaluate("[document.getElementById('aMap').classList.contains('mv'),+getComputedStyle(document.getElementById('aPl')).opacity]")
    pg.wait_for_timeout(350)
    mv2 = pg.evaluate("+getComputedStyle(document.getElementById('aPl')).opacity")
    c1 = cen(); pg.mouse.up(); pg.wait_for_timeout(600)
    L1 = pg.evaluate("__adv.getLoc()")
    check(mv[0] and abs(mv2 - .4) < .05, f"[{tag}] Plan beim Ziehen halbtransparent ({mv2:.2f})")
    check(abs(c1[0]) < 2 and abs(c1[1]) < 2 and (L1["lat"] != L0["lat"] or L1["lon"] != L0["lon"]), f"[{tag}] Plan bleibt beim Kartenziehen in der Mitte, Karte bewegt sich")
    check(abs(pg.evaluate("+getComputedStyle(document.getElementById('aPl')).opacity") - .6) < .05, f"[{tag}] Deckkraft danach wie eingestellt")
    pg.fill("#aRot", "0"); pg.evaluate("(()=>{const r=document.getElementById('aRot');r.value=40;r.dispatchEvent(new Event('input',{bubbles:true}))})()")
    ar = pg.evaluate("document.getElementById('aArr').getAttribute('transform')")
    check(ar == "rotate(320)", f"[{tag}] Nordpfeil folgt Drehung ({ar})")
    pg.evaluate("document.getElementById('aRot').value=0;document.getElementById('aRot').dispatchEvent(new Event('input',{bubbles:true}))")
    # Version 1.85: Seitenleiste, Griffe, Baumauswahl in der Karte (technischer Test)
    pg.evaluate("document.getElementById('as2').open=true"); pg.wait_for_timeout(300)
    check(pg.evaluate("document.getElementById('as1').open") is False, f"[{tag}] Seitenleiste: immer nur ein Schritt offen")
    pg.evaluate("document.getElementById('as1').open=true"); pg.wait_for_timeout(300)
    hv = pg.evaluate("[!document.getElementById('aHr').hidden,!document.getElementById('aHs').hidden]")
    check(hv == [True, True], f"[{tag}] Griffe Drehen und Skalieren sichtbar im Schritt Verorten")
    mb2 = pg.locator("#aMap").bounding_box(); hb = pg.locator("#aHr").bounding_box()
    pg.mouse.move(hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2); pg.mouse.down()
    pg.mouse.move(mb2["x"] + mb2["width"] / 2 + 200, mb2["y"] + mb2["height"] / 2, steps=6); pg.mouse.up(); pg.wait_for_timeout(300)
    check(pg.evaluate("__adv.getOv().rot") == 90, f"[{tag}] Drehgriff: Zeiger rechts der Mitte ergibt 90 Grad")
    pg.evaluate("document.getElementById('aRot').value=0;document.getElementById('aRot').dispatchEvent(new Event('input',{bubbles:true}))")
    pg.evaluate("document.getElementById('as2').open=true"); pg.wait_for_timeout(300)
    check(pg.evaluate("document.getElementById('aHr').hidden") is True and pg.evaluate("document.getElementById('aMap').classList.contains('tr')"), f"[{tag}] Schritt Bäume: Griffe aus, Auswahlfläche aktiv")
    mb2 = pg.locator("#aMap").bounding_box()
    pg.mouse.move(mb2["x"] + 5, mb2["y"] + 5); pg.mouse.down(); pg.mouse.move(mb2["x"] + mb2["width"] - 5, mb2["y"] + mb2["height"] - 5, steps=6); pg.mouse.up(); pg.wait_for_timeout(200)
    check("gewählt" in pg.inner_text("#atn") or pg.evaluate("circ.length") == 0, f"[{tag}] Rahmen in der Karte wählt Bäume ({pg.inner_text('#atn')})")
    pg.evaluate("document.getElementById('as1').open=true")
    # Advanced: Sonnenstand und Kronenschatten (Version 1.70)
    pg.evaluate("__adv.setLoc(48.2082,16.3738)")
    sn = pg.evaluate("""(()=>{const A=__adv,R={};let b=null;for(let h=12;h<14.5;h+=.005){const s=A.sun(48.2082,16.3738,'2026-06-21',h);if(!b||s.alt>b.alt)b={h,...s}}R.max=b;
      R.eN=A.sun(48,15,'2026-11-03',12).eot;R.eF=A.sun(48,15,'2026-02-11',12).eot;R.d1=A.sun(48,15,'2026-06-21',12).decl;R.d2=A.sun(48,15,'2026-12-21',12).decl;
      R.am=A.sun(48.2,16.37,'2026-06-21',9).az;R.pm=A.sun(48.2,16.37,'2026-06-21',18).az;R.tw=A.sun(48,16,'2026-01-15',12).tz;R.ts=A.sun(48,16,'2026-07-15',12).tz;return R})()""")
    check(abs(sn["max"]["alt"] - (90 - 48.2082 + 23.44)) < 0.15 and abs(sn["max"]["az"] - 180) < 0.5, f"[{tag}] Sonnenstand Wien 21.06.: Mittagshöhe {sn['max']['alt']:.2f}° (erwartet 65,23°), Azimut {sn['max']['az']:.1f}°")
    check(abs(sn["max"]["h"] - 12.94) < 0.03, f"[{tag}] Sonnenmittag Wien 21.06. um {sn['max']['h']:.2f} h Uhrzeit (MESZ)")
    check(abs(sn["eN"] - 16.4) < 0.3 and abs(sn["eF"] + 14.2) < 0.3, f"[{tag}] Zeitgleichung 03.11. {sn['eN']:.1f} min, 11.02. {sn['eF']:.1f} min")
    check(abs(sn["d1"] - 23.44) < 0.05 and abs(sn["d2"] + 23.44) < 0.05, f"[{tag}] Deklination Sonnenwenden ±23,44°")
    check(sn["am"] < 120 and sn["pm"] > 240 and sn["tw"] == 1 and sn["ts"] == 2, f"[{tag}] Azimut morgens Ost, abends West; MEZ/MESZ")
    pg.evaluate("""(()=>{circ.length=0;[[300,300],[700,350],[900,300]].forEach(([x,y])=>circ.push({x,y,r:40,man:true}));buildArea();summary()})()""")
    pg.wait_for_timeout(500)
    sh = pg.evaluate("""(()=>{const A=__adv,m=.1,ds='2026-06-21',R={};const r0=A.shade(12.94,ds,0,8,m,false),r90=A.shade(12.94,ds,90,8,m,false);R.s0=[r0.sx,r0.sy];R.s90=[r90.sx,r90.sy];
      R.h5=A.shade(15,ds,0,5,m,false).f;R.h15=A.shade(15,ds,0,15,m,false).f;R.low=A.shade(4,ds,0,8,m,false).f;return R})()""")
    check(abs(sh["s0"][0]) <= 2 and sh["s0"][1] < -10, f"[{tag}] Sonne im Süden: Schatten liegt nördlich der Krone (oben) {sh['s0']}")
    check(sh["s90"][0] > 10 and abs(sh["s90"][1]) <= 2, f"[{tag}] Plan um 90° gedreht: Schatten dreht mit {sh['s90']}")
    check(sh["h15"] is not None and sh["h5"] is not None and sh["h15"] > sh["h5"], f"[{tag}] Schattenanteil steigt mit Kronenhöhe ({sh['h5']:.3f} < {sh['h15']:.3f})")
    check(sh["low"] is None, f"[{tag}] Sonne unter 5°: kein Schatten gerechnet")
    ee = pg.evaluate("""(()=>{const A=__adv,m=.1,ds='2026-06-21';const a=A.shade(15,ds,0,8,m,false,0).f,b=A.shade(15,ds,0,8,m,false,3).f,c=A.shade(15,ds,0,8,m,false,5).f;return {a,b,c}})()""")
    check(ee["a"] is not None and ee["b"] >= ee["a"] - 1e-9 and ee["c"] >= ee["b"] - 1e-9, f"[{tag}] Ellipsoid-Schatten nie kleiner als Scheibe, wächst mit Kronenhöhe ({ee['a']:.3f} ≤ {ee['b']:.3f} ≤ {ee['c']:.3f})")
    gr = pg.evaluate("""(()=>{const lat0=48.2,lon0=16.37,mpp=.08,rot=30*Math.PI/180,Wd=W,Hd=H,c=Math.cos(rot),s=Math.sin(rot);
      const fw=P=>{const vx=(P[0]-Wd/2)*mpp,vy=(P[1]-Hd/2)*mpp,x=c*vx-s*vy,y=s*vx+c*vy;return [lat0-y/111132,lon0+x/(111320*Math.cos(lat0*Math.PI/180))]};
      const P1=[200,300],P2=[900,500],g=__adv.georef(P1,P2,fw(P1),fw(P2));return {g,mpp}})()""")
    check(abs(gr["g"]["mpp"] / gr["mpp"] - 1) < .02 and abs(gr["g"]["rot"] - 30) < 1 and abs(gr["g"]["lat"] - 48.2) < 2e-4, f"[{tag}] Passpunkte: Massstab {gr['g']['mpp']:.4f} (0,08), Drehung {gr['g']['rot']:.2f} (30°), Lage")
    check(pg.locator("#aGp").count() == 1, f"[{tag}] Passpunkt-Knopf vorhanden")
    check(pg.locator("#aK").count() == 1 and pg.locator("#aH").count() == 1, f"[{tag}] Advanced: Baumhöhe und Kronenansatz einstellbar")
    pg.evaluate("__adv.setLoc(48.2082,16.3738)"); pg.wait_for_timeout(400)
    pw0 = pg.evaluate("(()=>{const o=__adv.getOv();return o.mpp*W})()")
    check(20 <= pw0 <= 2000, f"[{tag}] Verorten ohne Strassenfläche: Planbreite plausibel ({pw0:.0f} m)")
    pg.evaluate("document.getElementById('as3').open=true"); pg.evaluate("__adv.setZ(8)"); pg.wait_for_timeout(300)
    check("Massstab prüfen" in pg.inner_text("#aOut") and "Beschattete" not in pg.inner_text("#aOut"), f"[{tag}] Planbreite unplausibel: Hinweis, keine Schattenzahl")
    pg.evaluate("(()=>{const a=document.getElementById('area');a.value=2300;a.dispatchEvent(new Event('input',{bubbles:true}));document.getElementById('aFit').click()})()"); pg.wait_for_timeout(500)
    pg.evaluate("__adv.setLoc(48.2082,16.3738)"); pg.evaluate("(()=>{const a=document.getElementById('area');a.value=2300;a.dispatchEvent(new Event('input',{bubbles:true}))})()"); pg.wait_for_timeout(900)
    pg.evaluate("document.getElementById('as3').open=true"); pg.wait_for_timeout(300)
    ao = pg.inner_text("#aOut")
    check("Beschattete Strassenfläche 15:00" in ao and pg.locator("#aOut svg.acv").count() == 1 and pg.evaluate("!document.getElementById('aSh').hidden"), f"[{tag}] Advanced: Kennzahl 15:00, Tageskurve und Schatten auf dem Plan")
    pg.evaluate("(()=>{const t=document.getElementById('aT');t.value=10;t.dispatchEvent(new Event('input',{bubbles:true}))})()")
    check("Strassenfläche 10:00" in pg.inner_text("#aOut"), f"[{tag}] Uhrzeit-Schieber ändert Kennzahl")
    fb = pg.locator(".fitw button")
    if fb.is_visible():
        check(fb.evaluate("e=>e.scrollHeight<=e.clientHeight+1"), f"[{tag}] Knopf 'Zoom passend' ohne überlaufenden Text")
    pg.focus("#eB"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    check(not pg.evaluate("document.body.classList.contains('adv')"), f"[{tag}] Streifen links wechselt zurück zu Basic")

    # Draufsicht-Logik und Untersuchungsraum (Pauls Anmerkung Teil 2)
    pg.evaluate("""(()=>{const c={x:W*.5,y:H*.5,r:50,man:true};circ.push(c);const r=c.r*1.6;zones.push({t:'r',p:[[c.x-r,c.y-r],[c.x+r,c.y-r],[c.x+r,c.y+r],[c.x-r,c.y+r]]});buildArea();summary()})()""")
    def chips():
        return pg.evaluate("Object.fromEntries([...document.querySelectorAll('#vchips small[data-k]')].map(e=>[e.dataset.k,parseFloat(e.textContent.replace(',','.'))]))")
    def legend():
        return pg.evaluate("Object.fromEntries([...document.querySelectorAll('#out .pl li')].map(e=>[e.dataset.k,parseFloat(e.querySelector('b').textContent.replace(',','.'))]))")
    ch = chips(); lg = legend()
    check(abs(sum(ch.values()) - 100) <= 0.2, f"[{tag}] Chips Draufsicht summieren auf 100 % ({sum(ch.values()):.1f})")
    ml = {"b": "k"}; check(all(abs(ch[k] - lg.get(ml.get(k, k), 0)) <= 0.11 for k in ch), f"[{tag}] Chips und Torte gleich {ch} {lg}")
    dbl = pg.evaluate("[LAST.S.r/LAST.A*100, LAST.P.r/LAST.A*100]")
    check(dbl[0] > dbl[1] + 0.2, f"[{tag}] Beet unter Krone zählt nicht doppelt (Begrünung {dbl[0]:.1f} > Draufsicht {dbl[1]:.1f})")
    check(not pg.evaluate("!!document.querySelector('#vchips [data-w=street],#vchips [data-w=h]')"), f"[{tag}] Strassenfläche und Ausserhalb nicht mehr als Chips")
    check(pg.locator("#urA").is_disabled() and "einzeichnen" in (pg.get_attribute("#urA", "title") or ""), f"[{tag}] Ganzer Ausschnitt ohne Eingriff ausgegraut mit Hinweis")
    pg.click('#ptb .tb[data-p="p3"]'); pg.click("#sAdd")
    x1, y1 = pt(pg, .3, .4); x2, y2 = pt(pg, .5, .45)
    pg.mouse.move(x1, y1); pg.mouse.down(); pg.mouse.move(x2, y2, steps=8); pg.mouse.up(); pg.wait_for_timeout(500)
    check(not pg.locator("#urA").is_disabled(), f"[{tag}] Ganzer Ausschnitt nach Pinselstrich aktiv")
    up0 = pg.inner_text("#urp"); A0 = pg.evaluate("LAST.A")
    pg.click("#urA"); pg.wait_for_timeout(500)
    A1 = pg.evaluate("LAST.A"); ch2 = chips()
    check(A1 >= A0 and abs(sum(ch2.values()) - 100) <= 0.2, f"[{tag}] Ganzer Ausschnitt: Raum {A0}->{A1}, Summe {sum(ch2.values()):.1f}")
    check("ganzer ausschnitt" in pg.inner_text("#out .kl").lower() and pg.evaluate("document.querySelector('#urA').getAttribute('aria-pressed')") == "true", f"[{tag}] Ergebnis nennt gewählten Raum")
    pg.evaluate("fillReport()"); check("Ganzer Ausschnitt" in pg.evaluate("document.getElementById('rep').innerText"), f"[{tag}] Bericht nennt Untersuchungsraum")
    pg.click("#urS"); pg.wait_for_timeout(400)
    check(pg.evaluate("LAST.A") == A0 and pg.inner_text("#urp") == up0, f"[{tag}] Zurück auf Strassenraum stellt Werte wieder her")
    pg.evaluate("zones.pop();circ.pop();buildArea();summary()")

    # Park neben Strasse: Radierer über den Grünstreifen, Ganzer Ausschnitt muss Fläche, Rasen und Kronen mehren
    if not pg.locator("#sDel").is_visible(): pg.click('#ptb .tb[data-p="p3"]'); pg.wait_for_timeout(200)
    e1 = pg.evaluate("stE.length"); xa, ya = pt(pg, .05, .41); xb, yb = pt(pg, .95, .41)
    pg.click("#sDel"); pg.mouse.move(xa, ya); pg.mouse.down(); pg.mouse.move(xb, yb, steps=20); pg.mouse.up(); pg.wait_for_timeout(500)
    s1 = pg.evaluate("[LAST.A,LAST.S.r+LAST.S.s,LAST.K]")
    pg.click("#urA"); pg.wait_for_timeout(500)
    s2 = pg.evaluate("[LAST.A,LAST.S.r+LAST.S.s,LAST.K]")
    check(s2[0] > s1[0] and s2[1] > s1[1] and s2[2] >= s1[2], f"[{tag}] Ganzer Ausschnitt mit Park neben Strasse: Fläche {s1[0]}->{s2[0]}, Grün {s1[1]}->{s2[1]}, Krone {s1[2]}->{s2[2]}")
    pg.click("#urS"); pg.wait_for_timeout(400)
    pg.click("#undo"); pg.wait_for_timeout(400)
    check(pg.evaluate("stE.length") == e1, f"[{tag}] Zurück nach Radierer")

    # Bericht
    pg.evaluate("fillReport()"); pg.emulate_media(media="print")
    pdf = pg.pdf(format="A4", print_background=True)
    if os.environ.get("SHOTS"): open(os.path.join(os.environ["SHOTS"], f"rep1_{vp[0]}_{scheme}.pdf"), "wb").write(pdf)
    pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf))
    check(pages == 1, f"[{tag}] Bericht eine A4-Seite ({pages})")
    rp = pg.evaluate("(()=>{const r=document.querySelector('#rep .rp'),i=r.querySelector('.ri img'),k=[...r.children].map(e=>e.className);return{nat:i?i.naturalWidth:0,order:k,fazit:(r.querySelector('.rs')||{}).textContent||'',sym:r.querySelectorAll('.rr .csy').length}})()")
    check(rp["nat"] > 100, f"[{tag}] Bericht enthält Planbild ({rp['nat']} px)")
    check(rp["order"].index("rs") > rp["order"].index("rq") and rp["order"][1] == "ri", f"[{tag}] Bericht: Planbild oben, Fazit unten {rp['order']}")
    check("Wiener Zielwert für Strassen im Bestand (20 %)" in rp["fazit"], f"[{tag}] Fazit: flüssige Formulierung ({rp['fazit'][:90]})")
    check("Prozentpunkte" in rp["fazit"] and rp["sym"] == 1, f"[{tag}] Bericht: fazit mit Zielwert, Stadtsymbol ({rp['fazit'][:60]})")
    pg.emulate_media(media="screen")
    # Vergleich: zwei Pläne, Small Multiples, Bericht mit Vergleichsseite (zwei Seiten)
    # Plan A läuft live mit, „Stand festhalten“ friert den Ausgangsstand als B ein, danach ändert sich A
    pg.click("#cadd"); pg.wait_for_timeout(300)
    pg.click('#ptb .tb[data-p="p1"]'); pg.mouse.click(*pt(pg, .6, .1)); pg.wait_for_timeout(700)
    check(pg.evaluate("document.querySelectorAll('#ctab .cmr .bg').length")==6, f"[{tag}] Small Multiples: 3 Kennwerte x 2 Pläne")
    pg.evaluate("CL.forEach(c=>c.a=0);cRender()")
    check(pg.evaluate("![...document.querySelectorAll('#ctab th')].some(t=>/ m²$/.test(t.textContent))"), f"[{tag}] Bilanz in m² nur mit Strassenfläche (hier ohne: keine Zeilen)")
    pg.evaluate("CL.forEach((c,i)=>c.a=2000+i*500);cRender()")
    check(pg.evaluate("[...document.querySelectorAll('#ctab th')].filter(t=>/ m²$/.test(t.textContent)).length")==3 and "+" in pg.inner_text("#ctab tbody tr:has(th:text-is('Versiegelt m²'))"), f"[{tag}] Bilanz in m²: drei Zeilen mit Differenz")
    pg.evaluate("CL.forEach(c=>c.a=0);cRender()")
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
    if mobile: check(g["ou"] < g["k1"] < g["cm"] < g["pr"], f"[{tag}] Handy-Reihenfolge: Kennzahl, Karten, Vergleich, Bericht")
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
    for vp, sc, mob in [] if os.environ.get("LEAK") else [c for c in [((1440, 900), "light", False), ((1440, 900), "dark", False), ((390, 844), "light", True), ((390, 844), "dark", True)] if not os.environ.get("ONLY") or str(c[0][0])==os.environ["ONLY"]]:
        run(p, vp, sc, mob)
def leak_test(p):
    """Anklicken darf nicht durch dünne Brücken in Nachbarflächen laufen (Version 1.66)."""
    from PIL import Image, ImageDraw
    lp = os.path.join(TMP, "leak.png")
    im = Image.new("RGB", (600, 300), (236, 232, 222)); d = ImageDraw.Draw(im)
    roof = (190, 170, 150)
    d.rectangle([20, 20, 140, 120], fill=roof)            # Dach
    d.rectangle([150, 150, 560, 280], fill=roof)          # Platz in Dachfarbe
    d.rectangle([80, 120, 81, 150], fill=roof)            # 2 px breite Brücke
    d.rectangle([80, 149, 152, 150], fill=roof)
    d.line([(100, 20), (100, 120)], fill=(150, 130, 110))  # 1 px First: wird übersprungen
    im.save(lp)
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1440, "height": 900}); pg.goto(URL)
    pg.set_input_files("#fb", lp); pg.wait_for_timeout(2500)
    r = pg.evaluate("""()=>{const m=wand(60,60,30);let a=0,o=0;for(let p=0;p<m.length;p++)if(m[p]){a++;const x=p%W,y=(p/W)|0;if(!(x>=18&&x<=142&&y>=18&&y<=122))o++}return [a,o]}""")
    check(r[0] > 11500 and r[1] / max(r[0], 1) < .05, f"[Anklicken] Dach gefüllt ({r[0]} px), ausserhalb {r[1]} px (< 5 %)")
    # Ziehen füllt jedes berührte Dach
    dr = pg.evaluate("()=>{const n0=zones.length;wdgAdd(60,60);wdgAdd(60,60);return zones.length-n0}")
    check(dr == 1, 'Ziehen: bereits gefüllte Stelle wird nicht doppelt gefüllt')
    sh = pg.evaluate("parseFloat($('#urp').textContent.replace(',','.'))")
    check(pg.evaluate("$('#urh').hidden") == (not sh > 75), f"[Hinweis Dächer] Untersuchungsraum {sh} %, Hinweis {'sichtbar' if sh > 75 else 'versteckt'} korrekt")
    check(pg.get_attribute('.zch[data-z="h"]', "title") == "Ausserhalb, z. B. Gebäude", "[Chip] Ausserhalb, z. B. Gebäude")
    if sh > 75:
        pg.click("#urh2")
        check(pg.evaluate("document.querySelector('.zch[data-z=\"h\"]').getAttribute('aria-checked')") == "true", "[Hinweis] zweite Möglichkeit wählt Ausserhalb")
        pg.click("#urh")
        check(pg.evaluate("document.querySelector('#sWand').classList.contains('on')"), "[Hinweis] Klick startet Strasse › Anklicken")
    # Strasse › Anklicken: Klick fügt Fläche zur Strasse hinzu, Zurück macht es rückgängig, Ziehen füllt nicht doppelt
    pg.evaluate("setTool('#sWand')")
    box = pg.locator("#ov").bounding_box(); k = box["width"] / pg.evaluate("W")
    pg.evaluate("document.querySelector('#ov').scrollIntoView({block:'center'})"); box = pg.locator("#ov").bounding_box()
    pg.evaluate("()=>{const b=[];for(let y=0;y<H;y+=6)for(let x=0;x<W;x+=6)b.push([x,y]);stE.push({a:false,b});stV++;summary()}"); pg.wait_for_timeout(600)
    e0 = pg.evaluate("stE.length"); a0 = pg.evaluate("(()=>{const m=stGet();let a=0;for(let i=0;i<m.length;i++)a+=m[i];return a})()")
    pg.mouse.click(box["x"] + 60 * k, box["y"] + 60 * k); pg.wait_for_timeout(600)
    a1 = pg.evaluate("(()=>{const m=stGet();let a=0;for(let i=0;i<m.length;i++)a+=m[i];return a})()")
    check(pg.evaluate("stE.length") == e0 + 1 and a1 - a0 > 11000, f"[Strasse Anklicken] Dach als Strasse gefüllt (+{a1 - a0} px)")
    check(pg.evaluate("()=>{const n=stE.length;wdg={s:true};wdgAdd(60,60);const d=stE.length-n;wdg=null;return d}") == 0, "[Strasse Anklicken] Ziehen: bereits gefüllte Stelle wird nicht doppelt gefüllt")
    pg.click("#undo"); pg.wait_for_timeout(400)
    check(pg.evaluate("stE.length") == e0, "[Strasse Anklicken] Zurück")
    br.close()

def ur_test(p):
    """Pauls Ablauf (Version 1.75): Strassenwerkzeuge im Modus 'Ganzer Ausschnitt', Fläche ändert den Untersuchungsraum nie."""
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1440, "height": 900}); pg.goto(URL)
    pg.set_input_files("#fb", PLAN); pg.wait_for_timeout(2500)
    urp = lambda: pg.evaluate("parseFloat($('#urp').textContent.replace(',','.'))")
    pg.evaluate("()=>{const b=[];for(let x=0;x<W;x+=6)for(let y=0;y<H*.3;y+=6)b.push([x,y]);stE.push({a:true,b});stV++;summary()}"); pg.wait_for_timeout(500)
    pg.click("#urS"); pg.wait_for_timeout(400)
    u0 = urp()  # Strasse vor dem Radieren (Baublöcke zählen seit 1.95 in beiden Modi als ausserhalb)
    pg.click("#urA"); pg.wait_for_timeout(400)
    check(pg.evaluate("UR") == "a", "[Ganzer Ausschnitt] gewählt")
    pg.evaluate("setTool('#sDel')"); pg.evaluate("document.querySelector('#ov').scrollIntoView({block:'center'})")
    box = pg.locator("#ov").bounding_box()
    for fy in (.6, .65, .7, .75, .8, .85):
        pg.mouse.move(box["x"] + box["width"] * .1, box["y"] + box["height"] * fy); pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * .9, box["y"] + box["height"] * fy, steps=8); pg.mouse.up(); pg.wait_for_timeout(200)
    pg.wait_for_timeout(400)
    check(pg.evaluate("UR") == "s", "[Radierer] schaltet im Modus 'Ganzer Ausschnitt' auf Strasse um")
    check(pg.evaluate("$('#swn').hidden") is False and "umgestellt" in pg.inner_text("#swn"), "[Radierer] Hinweis 'Auf Strasse umgestellt'")
    u1 = urp()
    check(u1 < u0 - 1, f"[Radierer] Untersuchungsraum sinkt ({u0} → {u1} %)")
    pg.click("#urA"); pg.wait_for_timeout(300)
    pg.evaluate("setTool('#sWand')")
    pg.mouse.click(box["x"] + box["width"] * .5, box["y"] + box["height"] * .5); pg.wait_for_timeout(600)
    check(pg.evaluate("UR") == "s", "[Anklicken] schaltet im Modus 'Ganzer Ausschnitt' auf Strasse um")
    # Fläche darf den Untersuchungsraum nie verändern
    u2 = urp()
    pg.evaluate("()=>{zones.push({t:'v',p:[[0,0],[W*.25,0],[W*.25,H*.25],[0,H*.25]]});buildArea();summary()}"); pg.wait_for_timeout(500)
    check(abs(urp() - u2) < .05, f"[Fläche] Versiegelt-Polygon ändert den Untersuchungsraum nicht ({u2} → {urp()} %)")
    br.close()

def design_test(p):
    """Gestaltung 1.94: Hero, kein Logo, kein Kronenplan, Schweizer Schreibung, Karte unter dem Plan."""
    import io
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1440, "height": 900})
    tiles = []
    def tile(r):
        tiles.append(r.request.url)
        r.fulfill(status=200, content_type="image/png", body=bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
            "1f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082"))
    pg.route("**/tile.openstreetmap.org/**", tile); pg.route("**/gc.zgo.at/**", lambda r: r.abort())
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(1500)
    check(pg.locator(".mark,header .logo").count() == 0, "[Gestaltung] kein Logo oben links")
    check(pg.locator("#hero h1").is_visible() and pg.locator("#hs").is_visible(), "[Gestaltung] Hero mit Strassen-Animation sichtbar")
    check(pg.evaluate("!!(window.__hero&&__hero.life&&__hero.life.cars.length&&__hero.life.peds.length)"), "[Gestaltung] Autos und Personen in der Animation")
    pg.evaluate("__hero.setMode(true)"); v = pg.evaluate("__hero.calc()")
    check(20 < v["can"] < 40 and 60 < v["seal"] < 90, f"[Gestaltung] Hero-Werte aus der Zeichnung ({v['can']:.1f} % / {v['seal']:.1f} %)")
    pg.evaluate("__hero.setMode(false)"); h = pg.evaluate("__hero.calc()")
    check(h["can"] < 5 and h["seal"] > 95, f"[Gestaltung] Hero heute: wenig Krone, fast alles versiegelt ({h['can']:.1f} % / {h['seal']:.1f} %)")
    check("Kronenplan" not in pg.inner_text("body"), "[Gestaltung] Kronenplan entfällt")
    check("ß" not in pg.evaluate("document.body.innerText"), "[Gestaltung] Schweizer Schreibung (kein ß im sichtbaren Text)")
    pg.set_input_files("#fb", PLAN); pg.wait_for_timeout(2500)
    pg.click("#mA"); pg.wait_for_timeout(1500); pg.evaluate("__adv.setLoc(47.3769,8.5417)"); pg.wait_for_timeout(1200)
    z = pg.evaluate("(()=>{const m=document.getElementById('aMap');const t=[...m.querySelectorAll('img')].filter(i=>i.id!=='aPl'&&i.id!=='aSh').map(i=>+getComputedStyle(i).zIndex||0);return [+getComputedStyle(document.getElementById('aPl')).zIndex,Math.max(0,...t),t.length]})()")
    check(z[2] > 0 and z[0] > z[1], f"[Advanced] Plan liegt über den Kartenkacheln (Plan {z[0]}, Kacheln {z[1]})")
    pg.evaluate("__adv.setZ(20)"); pg.wait_for_timeout(800)
    zs = {int(u.split('/')[3]) for u in tiles}
    check(zs and max(zs) <= 19, f"[Advanced] Kacheln höchstens Stufe 19 ({sorted(zs)[-3:]})")
    check(not errs, f"[Gestaltung] keine Seitenfehler {errs[:2]}")
    br.close()

with sync_playwright() as p:
    ur_test(p)
    design_test(p)
    leak_test(p)

print("\nErgebnis:", "BESTANDEN" if not fails else f"{len(fails)} Fehler")
sys.exit(1 if fails else 0)
