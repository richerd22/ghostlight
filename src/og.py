"""OG image + touch icon for The Ghost Light."""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get("GHOSTLIGHT_OUT", ".")
F = lambda n, s: ImageFont.truetype(f"{H}/ttf/{n}.ttf", int(s))
def scene(W, Hh, lx, ly, k, text):
    im = Image.new("RGB", (W, Hh), "#3d4a8e"); d = ImageDraw.Draw(im); fy = int(Hh * .78); bh, bw = int(22 * k), int(64 * k)
    for r, y in enumerate(range(0, fy, bh)):
        d.line([(0, y), (W, y)], fill="#2a3470", width=int(3 * k))
        for x in range(-(bw // 2) * (r % 2), W, bw): d.line([(x, y), (x, y + bh)], fill="#2a3470", width=int(3 * k))
    d.rectangle([0, fy, W, Hh], fill="#1b2150")
    for x in range(0, W, int(74 * k)): d.rectangle([x, Hh - 12 * k, x + 48 * k, Hh], fill="#d8ff3e")
    if text: text(d)
    m = Image.new("L", (W, Hh), 40); g = ImageDraw.Draw(m)
    for i in range(40): r = (820 - i * 18) * k; g.ellipse([lx - r, ly - r, lx + r, ly + r], fill=40 + int(i * 5.4))
    m = m.filter(ImageFilter.GaussianBlur(20 * k)); im = Image.composite(im, Image.new("RGB", (W, Hh), "#04071e"), m)
    glow = Image.new("L", (W, Hh), 0); ImageDraw.Draw(glow).ellipse([lx - 120 * k, ly - 120 * k, lx + 120 * k, ly + 120 * k], fill=150); glow = glow.filter(ImageFilter.GaussianBlur(45 * k))
    im = Image.composite(Image.new("RGB", (W, Hh), "#ffd36a"), im, glow); d = ImageDraw.Draw(im); b = int(Hh * .9)
    d.line([(lx, ly), (lx, b)], fill="#b9bfe6", width=int(8 * k)); d.line([(lx - 50 * k, b + 30 * k), (lx, b - 8 * k), (lx + 50 * k, b + 30 * k)], fill="#b9bfe6", width=int(9 * k), joint="curve")
    d.ellipse([lx - 32 * k, ly - 32 * k, lx + 32 * k, ly + 32 * k], fill="#fff6cf")
    for w in (46, 18): d.ellipse([lx - w * k, ly - 54 * k, lx + w * k, ly + 54 * k], outline="#3b4170", width=int(4 * k))
    return im
n = sys.argv[1] if len(sys.argv) > 1 else ""
def t(d):
    f = F("big-shoulders-stencil-display-latin-900-normal", 500); s = F("big-shoulders-stencil-display-latin-900-normal", 190)
    d.text((90, 30), "THE", font=s, fill="#f6f2dc"); d.text((84, 150), "GHOST", font=f, fill="#f6f2dc"); d.text((84, 560), "LIGHT", font=f, fill="#f6f2dc")
im = scene(2400, 1260, 1840, 480, 2, None); d = ImageDraw.Draw(im); t(d); d.text((92, 1130), "ghostlight.cold.fyi" + (f"   {n} sources" if n else ""), font=F("courier-prime-latin-700-normal", 50), fill="#d8ff3e")
im.resize((1200, 630), Image.LANCZOS).save(f"{OUT}/og.png"); scene(720, 720, 360, 260, 2, None).resize((180, 180), Image.LANCZOS).save(f"{OUT}/apple-touch-icon.png"); print("og ok")
