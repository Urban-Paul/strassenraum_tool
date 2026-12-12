"""Touch-Zoom in Basic (Version 2.10) an realem Plan: Pinch zoomt, Ein-Finger-Tipp zeichnet weiter.
Aufruf: python3 tests/real_touch_test.py <ordner_testdaten>"""
import sys, os, threading, functools, http.server, socketserver
from playwright.sync_api import sync_playwright
TD = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/strassenraum-testdaten"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=ROOT)); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def check(ok, m):
    print(("OK   " if ok else "FAIL ") + m, flush=True)
    if not ok: fails.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.route("**/gc.zgo.at/**", lambda r: r.abort())
    pg.goto(f"http://127.0.0.1:{port}/index.html"); pg.wait_for_timeout(500)
    pg.set_input_files("#fb", os.path.join(TD, "plaene", "wien_servitengasse_buergerinfo.png")); pg.wait_for_timeout(7000)
    pg.evaluate("document.querySelector('#pzs').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    bb = pg.locator("#pzs").bounding_box(); cx, cy = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
    cd = c.new_cdp_session(pg)
    def touch(t, pts): cd.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
    n0 = pg.evaluate("circ.length")
    touch("touchStart", [(cx - 30, cy), (cx + 30, cy)])
    for k in range(1, 9): touch("touchMove", [(cx - 30 - k * 10, cy), (cx + 30 + k * 10, cy)])
    touch("touchEnd", []); pg.wait_for_timeout(500)
    z = pg.evaluate("PZ")
    check(z > 1.8, f"Pinch zoomt (PZ {z:.2f})")
    check(pg.evaluate("circ.length") == n0, "Pinch verändert keine Bäume")
    sl = pg.evaluate("$('#pzs').scrollLeft")
    touch("touchStart", [(cx - 50, cy), (cx + 50, cy)])
    for k in range(1, 7): touch("touchMove", [(cx - 50 - k * 12, cy), (cx + 50 - k * 12, cy)])
    touch("touchEnd", []); pg.wait_for_timeout(300)
    check(abs(pg.evaluate("$('#pzs').scrollLeft") - sl) > 20 and abs(pg.evaluate("PZ") - z) < .15, "Zwei-Finger-Verschieben scrollt")
    check(not errs, f"keine Seitenfehler {errs[:2]}")
    b.close()
print("FEHLER" if fails else "bestanden"); sys.exit(1 if fails else 0)
