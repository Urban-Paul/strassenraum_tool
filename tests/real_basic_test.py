"""Basic aus Sicht der Planenden (Version 1.95) an realen Plänen.
Aufruf: python3 tests/real_basic_test.py <ordner_testdaten>   (Ordner mit plaene/ und pdf/)
Läuft über einen lokalen HTTP-Server, weil pdf.js als Modul geladen wird."""
import sys, os, threading, functools, http.server, socketserver
from playwright.sync_api import sync_playwright

TD = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/strassenraum-testdaten"
PL, PD = os.path.join(TD, "plaene"), os.path.join(TD, "pdf")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
H = functools.partial(Q, directory=ROOT)
srv = socketserver.TCPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f"http://127.0.0.1:{port}/index.html"
fails = []

def check(ok, msg):
    print(("OK   " if ok else "FAIL ") + msg, flush=True)
    if not ok: fails.append(msg)

def num(t):
    return float(t.replace("%", "").replace(" ", "").replace(" ", "").replace(",", "."))

def chips(pg):
    return {e: num(pg.inner_text(f'#vchips small[data-k="{e}"]')) for e in "vbsru"}

def page(b):
    pg = b.new_page(viewport={"width": 1440, "height": 900}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.route("**/gc.zgo.at/**", lambda r: r.abort())
    pg.goto(U); pg.wait_for_timeout(600)
    return pg, errs

with sync_playwright() as p:
    b = p.chromium.launch()

    # 1  Wiener Präsentationsplan: Baublöcke ausserhalb, Linien zählen zur Fläche darunter
    pg, errs = page(b)
    pg.set_input_files("#fb", os.path.join(PL, "wien_seidengasse_praesentationsplan_ma28.png")); pg.wait_for_timeout(7000)
    ur = num(pg.inner_text("#urp")); c = chips(pg)
    check(ur < 50, f"[Seidengasse] Untersuchungsraum ohne Dächer ({ur} %)")
    check(c["u"] < 10, f"[Seidengasse] Sonstiges klein ({c['u']} %)")
    check(c["v"] > 60, f"[Seidengasse] Versiegelt plausibel ({c['v']} %)")
    check(pg.evaluate("pal.some(q=>q.geb===1&&q.cat==='h')"), "[Seidengasse] gelbe Baublöcke als Ausserhalb erkannt")
    check(pg.evaluate("!document.getElementById('gebw')"), "[Seidengasse] kein Hinweiskasten über dem Plan")
    check(pg.locator("#urh").is_hidden(), "[Seidengasse] kein Dächer-Hinweis nötig")
    # Massstab: zwei Punkte, 50 m
    pg.click("#mStart"); pg.evaluate("document.querySelector('#ov').scrollIntoView({block:'center'})"); pg.wait_for_timeout(200)
    bb = pg.locator("#ov").bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] * .2, bb["y"] + bb["height"] * .5); pg.wait_for_timeout(100)
    pg.mouse.click(bb["x"] + bb["width"] * .6, bb["y"] + bb["height"] * .5); pg.wait_for_timeout(200)
    check(pg.locator("#msf").is_visible(), "[Massstab] Eingabe der Länge erscheint")
    pg.fill("#msv", "50"); pg.press("#msv", "Enter"); pg.wait_for_timeout(600)
    exp = pg.evaluate("Math.round(LAST.A*mppC()**2)"); got = pg.evaluate("+$('#area').value")
    check(exp > 0 and abs(exp - got) <= 1, f"[Massstab] Fläche aus Massstab ({got} m², erwartet {exp})")
    check("Massstab" in pg.inner_text("#msl") and "m²" in pg.inner_text("#urp"), "[Massstab] Untersuchungsraum in m², Massstabzeile")
    # gleicher Plan nochmals: Massstab bleibt
    pg.set_input_files("#fb", os.path.join(PL, "wien_seidengasse_praesentationsplan_ma28.png")); pg.wait_for_timeout(7000)
    dbg = pg.evaluate("[!!window.MPPI,window.MSKEEP,$('#msl').hidden,$('#msl').textContent,im.b.width]")
    check(dbg[0] and "wie beim letzten Plan" in pg.inner_text("#msl"), f"[Massstab] bleibt bei gleichem Planformat {dbg}")
    # anderer Plan: Massstab zurückgesetzt
    pg.set_input_files("#fb", os.path.join(PL, "wien_bernardgasse_abschnitt2_gestaltungsplan.png")); pg.wait_for_timeout(7000)
    check(pg.evaluate("!window.MPPI") and pg.locator("#msl").is_hidden(), "[Massstab] neuer Plan anderes Format: zurückgesetzt")
    check(not errs, f"[Seidengasse] keine Skriptfehler {errs[:2]}")
    pg.close()

    # 1b  Pauls Plan vom 08.12.: Rasen und Baumscheiben in der Strasse zählen mit, auch nach „Strasse anklicken“
    pg, errs = page(b)
    pg.set_input_files("#fb", os.path.join(TD, "nutzer", "paul_2026-12-08_platz_baumscheiben.png")); pg.wait_for_timeout(6500)
    pg.click('#ptb .tb[data-p="p3"]'); pg.wait_for_timeout(200); pg.click("#sWand"); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#ov').scrollIntoView({block:'center'})"); bb = pg.locator("#ov").bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] * 300 / 997, bb["y"] + bb["height"] * 560 / 808); pg.wait_for_timeout(1500)
    c = chips(pg)
    tri = pg.evaluate("(()=>{const f=W/997,p=Math.round(420*f)*W+Math.round(150*f);return [catOf(idx[p]),SMASK[p]]})()")
    check(tri == ["r", 1] and c["r"] >= 0.3, f"[Paul 08.12.] Rasen in der Strasse zählt nach 'Strasse anklicken' ({c['r']} %, Dreieck {tri})")
    check(not errs, f"[Paul 08.12.] keine Skriptfehler {errs[:2]}")
    pg.close()

    # 2  PDF laden (erste Seite), Hinweis bei mehreren Seiten
    pg, errs = page(b)
    pg.set_input_files("#fb", os.path.join(PD, "zwei_seiten_seidengasse_bernardgasse.pdf")); pg.wait_for_timeout(9000)
    check(pg.evaluate("W>0&&!!D&&circ.length>5"), f"[PDF] Plan aus PDF ausgewertet ({pg.evaluate('circ.length')} Kronen)")
    check("2 Seiten" in pg.inner_text("#ptn"), "[PDF] Hinweis 'PDF mit 2 Seiten'")
    wh1 = pg.evaluate("[W,H]")
    pg.select_option("#pdfpg", "2"); pg.wait_for_timeout(9000)
    wh2 = pg.evaluate("[W,H]")
    check(wh2 != wh1 and pg.evaluate("$('#pdfpg').value") == "2", f"[PDF] Seite 2 gewählt und ausgewertet ({wh1} → {wh2})")
    pg.select_option("#pdfpg", "1"); pg.wait_for_timeout(9000)
    pg.click("#mStart"); pg.wait_for_timeout(300)
    check(pg.locator("#msp").is_visible(), "[PDF] Massstab: Feld für Planmassstab erscheint")
    pg.fill("#msm", "200"); pg.press("#msm", "Enter"); pg.wait_for_timeout(700)
    mp = pg.evaluate("[window.MPPI, 0.000352778*200*im.b.width/document.querySelector('#cv').width]")
    pdfw = pg.evaluate("window.PDFU")
    check(pdfw and abs(mp[0] - pdfw * 200) < 1e-9, f"[PDF] Massstab 1:200 gesetzt ({mp[0]:.5f} m je Pixel)")
    check("1:200 aus dem PDF" in pg.inner_text("#msl") and "m²" in pg.inner_text("#urp"), "[PDF] Zeile 'Massstab 1:200 aus dem PDF', Fläche in m²")
    check(not errs, f"[PDF] keine Skriptfehler {errs[:2]}")
    pg.close()

    # 3  Drei Vorentwürfe auf einmal: Ludwigstrasse München, 1. bis 3. Preis
    ctx = b.new_context(viewport={"width": 1440, "height": 900}); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.route("**/gc.zgo.at/**", lambda r: r.abort()); pg.goto(U); pg.wait_for_timeout(600)
    names = [os.path.join(PL, n) for n in ["muenchen_ludwigstrasse_1preis_lageplan.png", "muenchen_ludwigstrasse_2preis_lageplan.png", "muenchen_ludwigstrasse_3preis_lageplan.png"]]
    pg.set_input_files("#fb", names)
    try: pg.wait_for_function("CL.length===3", timeout=60000)
    except Exception: pass
    pg.wait_for_timeout(600)
    check(pg.evaluate("CL.map(c=>c.k).join('')") == "ABC" and pg.evaluate("plCur()") == 0, f"[Pläne] drei Pläne geladen und ausgewertet, A offen ({pg.evaluate('CL.map(c=>c.k)')})")
    check(pg.evaluate("document.querySelectorAll('#plst .plc').length") == 3 and "%" in pg.inner_text("#plst"), "[Pläne] Leiste mit A, B, C und Kronendeckung")
    pg.select_option("#tzw", "wsb"); pg.wait_for_timeout(600)
    check(pg.evaluate("document.querySelectorAll('#ctab .ctb thead .cmk').length") == 3, "[Vergleich] Tabelle mit A, B, C ohne Speichern")
    check(pg.locator("#k1b .bg").count() == 1 and "15 %" in pg.inner_text("#k1b") and pg.locator("#k1b .bgt").count() == 1, "[Wien] zweiter Balken Begrünung mit Zielmarke 15 %")
    check("fehlen" not in pg.inner_text("#k1").lower(), "[Wien] kein Satz 'Bis zum Ziel fehlen'")
    pg.click('.plc[data-i="1"]'); pg.wait_for_timeout(5000)
    check(pg.evaluate("plCur()") == 1 and "Variante A" in pg.inner_text("#out .ks") and "Plan 1" not in pg.inner_text("#ev"), "[Pläne] B offen, Kennzahl im Vergleich zu Variante A")
    n0 = pg.evaluate("circ.length")
    pg.click('#ptb .tb[data-p="p1"]'); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#ov').scrollIntoView({block:'center'})"); bb = pg.locator("#ov").bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] * .5, bb["y"] + bb["height"] * .03); pg.wait_for_timeout(900)
    n1 = pg.evaluate("circ.length")
    check(n1 == n0 + 1, f"[Merken] Baum in B gesetzt ({n0} → {n1})")
    pg.click('.plc[data-i="2"]'); pg.wait_for_timeout(5000); pg.click('.plc[data-i="1"]'); pg.wait_for_timeout(5000)
    check(pg.evaluate("circ.length") == n1, "[Merken] Korrektur in B bleibt beim Wechsel zwischen den Plänen")
    pg.evaluate("window.__cp='';navigator.clipboard.writeText=t=>{window.__cp=t;return Promise.resolve()}")
    pg.click("#ccopy"); pg.wait_for_timeout(300); cp = pg.evaluate("window.__cp")
    check(cp.startswith("Kennwert\tA ") and cp.count("\n") == 7 and "Kronendeckung %" in cp, "[Vergleich] Tabelle kopieren (Tabulatoren, 7 Kennwerte)")
    pg.click("#cadd"); pg.wait_for_timeout(500)
    check(pg.evaluate("CL.length") == 4 and "festgehalten" in pg.inner_text("#cstat"), "[Vergleich] Stand festhalten ergibt Variante D")
    pg.click("#cadd"); pg.wait_for_timeout(400)
    check(pg.evaluate("CL.length") == 4 and "schon festgehalten" in pg.inner_text("#cstat"), "[Vergleich] gleicher Stand nicht doppelt")
    pg.click('.plx[data-i="2"]'); pg.wait_for_timeout(600)
    check(pg.evaluate("CL.map(c=>c.k).join('')") == "ABD" and pg.evaluate("PLANS.length") == 2, f"[Pläne] C entfernt ({pg.evaluate('CL.map(c=>c.k)')})")
    check(not errs, f"[Pläne] keine Skriptfehler {errs[:2]}")
    # neue Sitzung: dieselbe Datei wieder laden, Bearbeitung ist gemerkt
    pg2 = ctx.new_page(); pg2.route("**/gc.zgo.at/**", lambda r: r.abort()); pg2.goto(U); pg2.wait_for_timeout(500)
    pg2.set_input_files("#fb", names[1]); pg2.wait_for_timeout(6500)
    check(pg2.evaluate("circ.length") == n1 and "übernommen" in pg2.inner_text("#ptn"), f"[Merken] nach Neustart wieder da ({pg2.evaluate('circ.length')})")
    pg2.click("#plfr"); pg2.wait_for_timeout(6500)
    check(pg2.evaluate("circ.length") == n0, "[Merken] „Neu erkennen“ verwirft die Bearbeitung")
    ctx.close()
    b.close()

srv.shutdown()
print(f"\nErgebnis: {len(fails)} Fehler")
sys.exit(1 if fails else 0)
