"""Erzeugt einen synthetischen Testplan (erfundene Strasse), kein echter Plan."""
import sys, random
from PIL import Image, ImageDraw

def make(path, w=1200, h=700):
    random.seed(7)
    im = Image.new("RGB", (w, h), (236, 232, 222))
    d = ImageDraw.Draw(im)
    for x0 in range(20, w, 260):            # Gebäude oben und unten
        d.rectangle([x0, 20, x0 + 230, 190], fill=(190, 170, 150))
        d.rectangle([x0, h - 190, x0 + 230, h - 20], fill=(190, 170, 150))
    d.rectangle([0, 210, w, h - 210], fill=(150, 152, 156))      # Fahrbahn
    d.rectangle([0, 200, w, 260], fill=(205, 205, 205))          # Gehweg
    d.rectangle([0, h - 260, w, h - 200], fill=(205, 205, 205))
    d.rectangle([0, 262, w, 300], fill=(150, 205, 110))          # Grünstreifen
    for cx in range(120, w, 200):                                # Bäume
        r = random.randint(34, 46)
        d.ellipse([cx - r, 281 - r, cx + r, 281 + r], fill=(38, 120, 62))
    for cx in range(220, w, 300):
        r = 40
        d.ellipse([cx - r, h - 281 - r, cx + r, h - 281 + r], fill=(38, 120, 62))
    im.save(path)

if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "plan.png")
