"""Tekent kledingstukken (productfoto-stijl 'flat lay') en een paspop die de outfit draagt.

Alles wordt op 3x resolutie getekend en daarna verkleind, voor zachte randen.
Coördinaten zijn genormaliseerd (0..1) binnen het vak van het kledingstuk.
"""
from __future__ import annotations

import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SS = 3  # supersampling

OUTERWEAR = ["blazer", "double_breasted_blazer", "overcoat", "puffer_jacket"]
TOPS = ["dress_shirt", "crewneck_knit", "turtleneck_knit", "polo_knit", "quarter_zip_knit", "tshirt"]
BOTTOMS = ["tailored_trousers", "pleated_trousers", "jeans", "chinos"]
SHOES = ["derby", "oxford", "loafer", "horsebit_loafer", "chelsea_boot", "sneaker"]
ACCESSORIES = ["tie", "pocket_square", "scarf", "belt", "watch"]
GARMENTS = OUTERWEAR + TOPS + BOTTOMS + SHOES + ACCESSORIES
PATTERNS = ["solid", "pinstripe", "chalkstripe", "windowpane", "glen_check", "herringbone",
            "micro_dot", "knit_rib", "denim", "suede", "leather"]

# vakgrootte (breedte, hoogte) in px op het 1920x1080 bord
FLAT_SIZE = {
    "blazer": (200, 262), "double_breasted_blazer": (232, 262), "overcoat": (190, 300),
    "puffer_jacket": (215, 250),
    "dress_shirt": (150, 215), "crewneck_knit": (172, 225), "turtleneck_knit": (172, 235),
    "polo_knit": (172, 220), "quarter_zip_knit": (172, 228), "tshirt": (180, 190),
    "tailored_trousers": (118, 270), "pleated_trousers": (118, 270), "jeans": (100, 265),
    "chinos": (112, 265),
    "derby": (150, 80), "oxford": (150, 80), "loafer": (150, 74), "horsebit_loafer": (150, 74),
    "chelsea_boot": (140, 110), "sneaker": (150, 80),
    "tie": (36, 185), "pocket_square": (122, 86), "scarf": (70, 210), "belt": (190, 48),
    "watch": (52, 118),
}

SKIN = (224, 194, 162)


# ----------------------------------------------------------------- kleur helpers
def rgb(hex_color: str) -> tuple[int, int, int]:
    h = (hex_color or "#333333").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return (60, 60, 60)


def shade(c, f: float):
    """f<1 donkerder, f>1 lichter (richting wit)."""
    if f <= 1:
        return tuple(max(0, int(v * f)) for v in c)
    t = f - 1
    return tuple(min(255, int(v + (255 - v) * t)) for v in c)


def lum(c) -> float:
    return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255


def contrast_line(c, amount=0.35):
    return shade(c, 1 + amount) if lum(c) < 0.45 else shade(c, 1 - amount)


# ----------------------------------------------------------------- textuur
def texture(size, base, sec, pattern: str, unit: float, seed: int = 7) -> Image.Image:
    w, h = size
    img = Image.new("RGB", size, base)
    d = ImageDraw.Draw(img)
    sec = sec or contrast_line(base, 0.45)
    u = max(2.0, unit)
    lw = max(1, int(u * 0.12))
    if pattern == "pinstripe":
        x = 0.0
        while x < w:
            d.line([(x, 0), (x, h)], fill=sec, width=lw)
            x += u * 1.6
    elif pattern == "chalkstripe":
        soft = tuple((a * 2 + b) // 3 for a, b in zip(sec, base))
        x = 0.0
        while x < w:
            d.line([(x, 0), (x, h)], fill=soft, width=lw * 3)
            x += u * 2.4
    elif pattern == "windowpane":
        step = u * 5
        x = 0.0
        while x < w:
            d.line([(x, 0), (x, h)], fill=sec, width=lw)
            x += step
        y = 0.0
        while y < h:
            d.line([(0, y), (w, y)], fill=sec, width=lw)
            y += step
    elif pattern == "glen_check":
        faint = tuple((a + b * 2) // 3 for a, b in zip(sec, base))
        step = u * 0.9
        x = 0.0
        i = 0
        while x < w:
            d.line([(x, 0), (x, h)], fill=faint if i % 4 else sec, width=lw)
            x += step
            i += 1
        y = 0.0
        i = 0
        while y < h:
            d.line([(0, y), (w, y)], fill=faint if i % 4 else sec, width=lw)
            y += step
            i += 1
    elif pattern == "micro_dot":
        step = u * 0.9
        r = max(1, int(u * 0.12))
        y = 0.0
        row = 0
        while y < h:
            x = (step / 2) * (row % 2)
            while x < w:
                d.ellipse([x - r, y - r, x + r, y + r], fill=sec)
                x += step
            y += step
            row += 1
    elif pattern == "herringbone":
        step = u * 0.7
        x = 0.0
        col = 0
        while x < w:
            y = 0.0
            while y < h:
                if col % 2:
                    d.line([(x, y), (x + step, y + step * 0.6)], fill=shade(base, 1.18), width=lw)
                else:
                    d.line([(x, y + step * 0.6), (x + step, y)], fill=shade(base, 0.82), width=lw)
                y += step * 0.45
            x += step
            col += 1
    elif pattern == "knit_rib":
        x = 0.0
        while x < w:
            d.line([(x, 0), (x, h)], fill=shade(base, 0.86), width=max(1, int(u * 0.22)))
            x += u * 0.55
    elif pattern == "denim":
        y = -float(w)
        while y < h:
            d.line([(0, y), (w, y + w * 0.6)], fill=shade(base, 1.12), width=lw)
            y += u * 0.35
    # stof-ruis
    sigma = {"suede": 26, "herringbone": 22, "denim": 22, "leather": 6}.get(pattern, 12)
    noise = Image.effect_noise(size, sigma).convert("RGB")
    noise = ImageChops.subtract(noise, Image.new("RGB", size, (128, 128, 128)), 1, 128)
    img = Image.blend(img, ImageChops.add(img, noise, 1, -128), 0.35)
    return img


# ----------------------------------------------------------------- canvas
class Canvas:
    """RGBA-laag op 3x, met genormaliseerde coördinaten binnen (ox,oy,w,h)."""

    def __init__(self, w: int, h: int):
        self.W, self.H = w * SS, h * SS
        self.img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.box = (0, 0, self.W, self.H)

    def p(self, pts, box=None):
        bx, by, bw, bh = box or self.box
        return [(bx + x * bw, by + y * bh) for x, y in pts]

    def fill(self, pts_list, color, pattern="solid", sec=None, unit=None, outline=True,
             shading=0.55, box=None, outline_color=None, highlight=0.0):
        bw = (box or self.box)[2]
        bh = (box or self.box)[3]
        unit = unit or max(bw, bh) / 36
        mask = Image.new("L", (self.W, self.H), 0)
        md = ImageDraw.Draw(mask)
        polys = [self.p(pts, box) for pts in pts_list]
        for poly in polys:
            md.polygon(poly, fill=255)
        tex = texture((self.W, self.H), color, sec, pattern, unit)
        if shading:
            blur = mask.filter(ImageFilter.GaussianBlur(max(bw, bh) * 0.035))
            edge = ImageChops.subtract(mask, blur).point(lambda v: int(min(255, v * 2.2 * shading)))
            tex = Image.composite(Image.new("RGB", tex.size, shade(color, 0.55)), tex, edge)
            # licht van linksboven
            grad = Image.linear_gradient("L").rotate(90).resize((self.W, self.H))
            tex = Image.composite(Image.new("RGB", tex.size, shade(color, 0.7)), tex,
                                  grad.point(lambda v: int(v * 0.22 * shading)))
        if highlight:
            hl = Image.new("L", (self.W, self.H), 0)
            ImageDraw.Draw(hl).ellipse(self.p([(0.45, 0.35), (0.85, 0.6)], box), fill=int(255 * highlight))
            hl = hl.filter(ImageFilter.GaussianBlur(bw * 0.06))
            tex = Image.composite(Image.new("RGB", tex.size, (255, 255, 255)), tex, hl)
        layer = tex.convert("RGBA")
        self.img.paste(layer, (0, 0), mask)
        if outline:
            oc = outline_color or shade(color, 0.6)
            for poly in polys:
                ImageDraw.Draw(self.img).line(poly + [poly[0]], fill=oc, width=SS, joint="curve")

    def line(self, pts, color, width=1.0, box=None):
        ImageDraw.Draw(self.img).line(self.p(pts, box), fill=color, width=max(1, int(width * SS)),
                                      joint="curve")

    def dashed(self, pts, color, width=1.0, dash=0.012, box=None):
        pp = self.p(pts, box)
        d = ImageDraw.Draw(self.img)
        dl = dash * self.H
        for (x1, y1), (x2, y2) in zip(pp, pp[1:]):
            L = max(1e-6, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
            n = int(L / dl)
            for i in range(0, n, 2):
                a, b = i / n, min(1, (i + 1) / n)
                d.line([(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a), (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b)],
                       fill=color, width=max(1, int(width * SS)))

    def ellipse(self, bbox_pts, color, outline=None, box=None):
        (x1, y1), (x2, y2) = self.p(bbox_pts, box)
        ImageDraw.Draw(self.img).ellipse([x1, y1, x2, y2], fill=color, outline=outline,
                                         width=SS if outline else 0)

    def button(self, x, y, r, color, box=None):
        bx, by, bw, bh = box or self.box
        cx, cy, rr = bx + x * bw, by + y * bh, r * bw
        c = shade(color, 0.45) if lum(color) > 0.25 else shade(color, 1.35)
        ImageDraw.Draw(self.img).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=c,
                                         outline=shade(c, 0.7), width=SS)

    def result(self, w: int, h: int) -> Image.Image:
        return self.img.resize((w, h), Image.LANCZOS)


def smooth(pts, n: int = 10, closed: bool = True):
    """Catmull-Rom spline door de punten: vloeiende rondingen i.p.v. hoekjes."""
    P = list(pts)
    m = len(P)
    out = []
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        if not closed:
            p0 = P[max(i - 1, 0)]
            p3 = P[min(i + 2, m - 1)]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    if not closed:
        out.append(P[-1])
    return out


def mirror(pts):
    return [(1 - x, y) for x, y in pts]


# ----------------------------------------------------------------- flats
def _jacket_flat(cv: Canvas, it: dict, kind: str):
    c, pat, sec = it["c"], it["pattern"], it["sec"]
    long = kind == "overcoat"
    db = kind == "double_breasted_blazer"
    body = [(0.40, 0.02), (0.60, 0.02), (0.88, 0.07), (0.86, 0.36), (0.88, 0.985), (0.12, 0.985),
            (0.14, 0.36), (0.12, 0.07)]
    sleeve = [(0.12, 0.07), (0.035, 0.15), (0.0, 0.90 if not long else 0.80), (0.11, 0.925 if not long else 0.83),
              (0.17, 0.38)]
    cv.fill([sleeve, mirror(sleeve)], c, pat, sec)
    cv.fill([body], c, pat, sec)
    # binnenkant (voering) in de V
    close_y = 0.55 if db else (0.42 if long else 0.49)
    cv.fill([[(0.40, 0.02), (0.60, 0.02), (0.5, close_y)]], shade(c, 0.55), "solid", outline=False, shading=0)
    if db:
        lap = [(0.40, 0.02), (0.32, 0.05), (0.29, 0.22), (0.22, 0.17), (0.28, 0.27), (0.5, close_y)]
        lapr = [(0.60, 0.02), (0.68, 0.05), (0.71, 0.22), (0.78, 0.17), (0.72, 0.27), (0.60, close_y + 0.02)]
    else:
        lap = [(0.40, 0.02), (0.32, 0.05), (0.30, 0.21), (0.355, 0.225), (0.335, 0.245), (0.5, close_y)]
        lapr = mirror(lap)
    cv.fill([lap, lapr], shade(c, 1.06), pat, sec, shading=0.3)
    line = shade(c, 0.55)
    if db:
        cv.line([(0.60, close_y + 0.02), (0.60, 0.985)], line, 1.2)
        for y in (close_y + 0.03, close_y + 0.15):
            cv.button(0.40, y, 0.018, c)
            cv.button(0.60, y, 0.018, c)
        cv.button(0.36, close_y - 0.08, 0.016, c)
        cv.button(0.64, close_y - 0.08, 0.016, c)
    else:
        cv.line([(0.5, close_y), (0.5, 0.93), (0.44, 0.985)], line, 1.2)
        n = 4 if long else 2
        for i in range(n):
            cv.button(0.515, close_y + 0.05 + i * (0.12 if not long else 0.11), 0.018, c)
    py = 0.70 if not long else 0.58
    for x0 in (0.19, 0.61):
        cv.line([(x0, py), (x0 + 0.2, py), (x0 + 0.2, py + 0.045), (x0, py + 0.045), (x0, py)], line, 1)
    cv.line([(0.63, 0.34), (0.79, 0.32)], line, 1.3)
    for s in (sleeve, mirror(sleeve)):  # knoopjes op de mouw
        x = (s[2][0] + s[3][0]) / 2
        y = s[3][1] - 0.04
        cv.button(x + (0.02 if x < 0.5 else -0.02), y, 0.01, c)


def _puffer_flat(cv: Canvas, it: dict):
    c = it["c"]
    body = [(0.36, 0.06), (0.64, 0.06), (0.88, 0.12), (0.86, 0.95), (0.14, 0.95), (0.12, 0.12)]
    sleeve = [(0.12, 0.12), (0.02, 0.2), (0.0, 0.92), (0.13, 0.95), (0.18, 0.38)]
    cv.fill([sleeve, mirror(sleeve), body], c, "solid", shading=0.8)
    cv.fill([[(0.36, 0.0), (0.64, 0.0), (0.64, 0.08), (0.36, 0.08)]], shade(c, 0.95))
    glans = shade(c, 1.25) if lum(c) < 0.5 else shade(c, 1.08)
    for i in range(1, 7):
        y = 0.08 + i * 0.125
        cv.line([(0.16, y - 0.06), (0.84, y - 0.06)], glans, 2.5)
        cv.line([(0.13, y), (0.87, y)], shade(c, 0.45), 1.4)
        cv.line([(0.03, y), (0.14, y - 0.01)], shade(c, 0.45), 1.0)
        cv.line([(0.97, y), (0.86, y - 0.01)], shade(c, 0.45), 1.0)
    cv.line([(0.5, 0.0), (0.5, 0.95)], (40, 40, 40), 1.5)


def _top_flat(cv: Canvas, it: dict, kind: str):
    c, pat, sec = it["c"], it["pattern"], it["sec"]
    knit = kind.endswith("_knit")
    if knit and pat == "solid":
        pat = "knit_rib"
    y0 = 0.10 if kind == "turtleneck_knit" else 0.04
    sh = y0 + 0.06
    short = kind == "tshirt"
    shirt = kind == "dress_shirt"
    bw = 0.20 if not shirt else 0.17
    body = [(0.38, y0), (0.62, y0), (1 - 0.17, sh), (1 - 0.22, 0.32), (1 - bw, 0.97), (bw, 0.97), (0.22, 0.32),
            (0.17, sh)]
    if short:
        sleeve = [(0.17, sh), (0.02, 0.24), (0.08, 0.36), (0.22, 0.30)]
    else:
        sleeve = [(0.17, sh), (0.06, sh + 0.10), (0.0, 0.93), (0.12, 0.96), (0.21, 0.34)]
    cv.fill([sleeve, mirror(sleeve)], c, pat, sec)
    cv.fill([body], c, pat, sec)
    dark = shade(c, 0.7)
    if knit:  # boord onderaan en manchetten
        cv.fill([[(bw, 0.91), (1 - bw, 0.91), (1 - bw, 0.97), (bw, 0.97)]], shade(c, 0.93), "knit_rib",
                unit=cv.W / 60, shading=0.2)
        if not short:
            for s in (sleeve, mirror(sleeve)):
                a, b = s[2], s[3]
                cv.fill([[(a[0], a[1] - 0.05), (b[0], b[1] - 0.05), b, a]], shade(c, 0.93), "knit_rib",
                        unit=cv.W / 60, shading=0.2)
    if kind in ("crewneck_knit", "tshirt"):
        cv.ellipse([(0.39, y0 - 0.03), (0.61, y0 + 0.07)], shade(c, 0.55))
        ImageDraw.Draw(cv.img).arc(
            [*cv.p([(0.385, y0 - 0.035)])[0], *cv.p([(0.615, y0 + 0.075)])[0]], 0, 180,
            fill=shade(c, 0.85), width=int(cv.W * 0.035))
    elif kind == "turtleneck_knit":
        cv.fill([[(0.37, 0.0), (0.63, 0.0), (0.64, y0 + 0.02), (0.36, y0 + 0.02)]], shade(c, 0.95), "knit_rib",
                unit=cv.W / 60)
        cv.line([(0.365, 0.05), (0.635, 0.05)], dark, 1)
    elif kind in ("polo_knit", "quarter_zip_knit"):
        cv.ellipse([(0.40, y0 - 0.02), (0.60, y0 + 0.05)], shade(c, 0.55))
        if kind == "polo_knit":
            cv.fill([[(0.38, y0), (0.5, y0 + 0.07), (0.33, y0 + 0.11)], [(0.62, y0), (0.5, y0 + 0.07), (0.67, y0 + 0.11)]],
                    shade(c, 1.05), shading=0.2)
            cv.line([(0.5, y0 + 0.07), (0.5, y0 + 0.24)], dark, 1)
            for i in range(3):
                cv.button(0.5, y0 + 0.11 + i * 0.05, 0.012, c)
        else:
            cv.fill([[(0.38, y0 - 0.04), (0.62, y0 - 0.04), (0.62, y0 + 0.03), (0.38, y0 + 0.03)]], shade(c, 0.95))
            cv.line([(0.5, y0 - 0.04), (0.5, y0 + 0.28)], (180, 180, 180) if lum(c) < 0.5 else (60, 60, 60), 1.3)
    elif shirt:
        cv.line([(0.5, y0 + 0.04), (0.5, 0.97)], dark, 1)
        cv.line([(0.47, y0 + 0.06), (0.47, 0.97)], shade(c, 0.85), 0.7)
        for i in range(7):
            cv.button(0.485, y0 + 0.10 + i * 0.12, 0.012, shade(c, 0.97))
        collar_l = [(0.38, y0), (0.5, y0 + 0.05), (0.40, y0 + 0.13), (0.33, y0 + 0.07)]
        cv.fill([collar_l, mirror(collar_l)], shade(c, 1.02), shading=0.25)
        cv.fill([[(0.40, y0 - 0.025), (0.60, y0 - 0.025), (0.62, y0 + 0.005), (0.38, y0 + 0.005)]], shade(c, 0.96))
        for s in (sleeve, mirror(sleeve)):
            a, b = s[2], s[3]
            cv.fill([[(a[0], a[1] - 0.06), (b[0], b[1] - 0.06), b, a]], shade(c, 0.98), shading=0.2)


def _trousers_flat(cv: Canvas, it: dict, kind: str):
    c, pat, sec = it["c"], it["pattern"], it["sec"]
    if kind == "jeans" and pat == "solid":
        pat = "denim"
    outline = [(0.07, 0.045), (0.93, 0.045), (0.97, 0.40), (0.92, 1.0), (0.535, 1.0), (0.5, 0.33), (0.465, 1.0),
               (0.08, 1.0), (0.03, 0.40)]
    cv.fill([outline], c, pat, sec, unit=cv.W / 9)
    cv.fill([[(0.07, 0.0), (0.93, 0.0), (0.93, 0.05), (0.07, 0.05)]], shade(c, 0.95), pat, sec, unit=cv.W / 9)
    dark = shade(c, 0.6)
    cv.line([(0.5, 0.05), (0.5, 0.27), (0.44, 0.31)], dark, 1)
    for x in (0.2, 0.42, 0.58, 0.8):  # riemlussen
        cv.line([(x, 0.0), (x, 0.06)], dark, 1.4)
    if kind == "jeans":
        st = (205, 160, 90)
        cv.dashed([(0.07, 0.065), (0.93, 0.065)], st, 0.7)
        cv.dashed([(0.08, 0.06), (0.10, 0.10), (0.30, 0.13)], st, 0.7)
        cv.dashed([(0.92, 0.06), (0.90, 0.10), (0.70, 0.13)], st, 0.7)
        cv.dashed([(0.5, 0.06), (0.5, 0.25), (0.42, 0.30)], st, 0.7)
        cv.dashed([(0.10, 1.0 - 0.02), (0.46, 1.0 - 0.02)], st, 0.7)
        cv.dashed([(0.54, 1.0 - 0.02), (0.90, 1.0 - 0.02)], st, 0.7)
    else:
        cv.line([(0.07, 0.06), (0.17, 0.20)], dark, 0.9)
        cv.line([(0.93, 0.06), (0.83, 0.20)], dark, 0.9)
        cv.line([(0.27, 0.06 if kind == "pleated_trousers" else 0.12), (0.27, 1.0)], shade(c, 1.12) if lum(c) < .4 else shade(c, 0.85), 0.8)
        cv.line([(0.73, 0.06 if kind == "pleated_trousers" else 0.12), (0.73, 1.0)], shade(c, 1.12) if lum(c) < .4 else shade(c, 0.85), 0.8)
        if kind == "pleated_trousers":
            cv.line([(0.33, 0.05), (0.33, 0.14)], dark, 1)
            cv.line([(0.67, 0.05), (0.67, 0.14)], dark, 1)
            cv.button(0.07, 0.025, 0.03, c)
            cv.button(0.93, 0.025, 0.03, c)


def _shoe_profile(cv: Canvas, it: dict, kind: str, box):
    c = it["c"]
    leather = it["pattern"] if it["pattern"] in ("suede", "leather") else "leather"
    boot = kind == "chelsea_boot"
    sneaker = kind == "sneaker"
    loafer = "loafer" in kind
    if boot:
        top = [(0.03, 0.06), (0.30, 0.05), (0.36, 0.30), (0.46, 0.42)]
    elif loafer:
        top = [(0.035, 0.42), (0.20, 0.47), (0.36, 0.49), (0.48, 0.47)]
    elif sneaker:
        top = [(0.04, 0.30), (0.18, 0.36), (0.30, 0.26), (0.50, 0.38)]
    else:  # derby / oxford: hielkap, kraag, tong, veters
        top = [(0.04, 0.36), (0.19, 0.42), (0.31, 0.30), (0.52, 0.42)]
    toe = [(0.68, 0.53), (0.84, 0.62), (0.95, 0.71), (0.99, 0.81)]
    upper = smooth([(0.30, 0.89), (0.03, 0.89), (0.0, 0.66)] + top + toe + [(0.95, 0.89), (0.70, 0.89)], 8)
    cv.fill([upper], c, leather, shading=0.7, box=box,
            highlight=0.0 if leather == "suede" or sneaker else 0.35, outline_color=shade(c, 0.5))
    if sneaker:
        sole_c = (245, 245, 242)
        cv.fill([smooth([(0.02, 0.82), (0.985, 0.80), (0.995, 0.92), (0.95, 0.98), (0.05, 0.98), (0.0, 0.92)], 6)],
                sole_c, shading=0.25, box=box)
        cv.line([(0.02, 0.90), (0.99, 0.90)], (205, 205, 200), 0.6, box=box)
    else:
        sole_c = (18, 15, 13) if lum(c) < 0.5 else shade(c, 0.45)
        cv.fill([[(0.02, 0.87), (0.965, 0.87), (0.997, 0.895), (0.975, 0.93), (0.02, 0.93)]],
                sole_c, shading=0.15, box=box)
        cv.fill([[(0.03, 0.925), (0.22, 0.925), (0.215, 1.0), (0.035, 1.0)]], sole_c, shading=0.15, box=box)
    dark = shade(c, 0.5) if lum(c) > 0.15 else (80, 80, 80)
    if kind in ("derby", "oxford", "sneaker"):
        lace = (238, 238, 232) if sneaker else (shade(c, 0.55) if lum(c) > .15 else (70, 70, 70))
        (x0, y0), (x1, y1) = top[2], top[3]
        for i in range(5):
            t = 0.12 + i * 0.18
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            cv.line([(x - 0.02, y - 0.02), (x + 0.025, y + 0.045)], lace, 1.1, box=box)
        if kind == "oxford":
            cv.line(smooth([(0.29, 0.33), (0.33, 0.60), (0.22, 0.87)], 6, closed=False), dark, 0.7, box=box)
            cv.line(smooth([(0.80, 0.59), (0.77, 0.75), (0.78, 0.87)], 6, closed=False), dark, 0.7, box=box)
        elif kind == "derby":
            cv.line(smooth([(0.27, 0.33), (0.24, 0.62), (0.34, 0.87)], 6, closed=False), dark, 0.7, box=box)
        elif sneaker:
            cv.line(smooth([(0.10, 0.80), (0.30, 0.55), (0.55, 0.62), (0.80, 0.80)], 6, closed=False),
                    shade(c, 0.85), 0.8, box=box)
    if loafer:
        cv.line(smooth([(0.46, 0.48), (0.62, 0.50), (0.80, 0.62)], 6, closed=False), dark, 0.8, box=box)
        cv.line(smooth([(0.40, 0.56), (0.58, 0.58), (0.72, 0.66)], 6, closed=False), dark, 0.7, box=box)
        if kind == "horsebit_loafer":
            cv.line([(0.47, 0.52), (0.62, 0.53)], (215, 180, 100), 2.2, box=box)
    if boot:
        cv.fill([[(0.15, 0.10), (0.26, 0.10), (0.30, 0.54), (0.15, 0.58)]], shade(c, 0.5), "knit_rib",
                shading=0.2, box=box, unit=box[2] / 40)
        cv.line([(0.06, 0.07), (0.06, 0.0)], dark, 2, box=box)


def _shoes_flat(cv: Canvas, it: dict, kind: str):
    back = (cv.W * 0.15, cv.H * 0.0, cv.W * 0.82, cv.H * 0.82)
    front = (cv.W * 0.0, cv.H * 0.15, cv.W * 0.85, cv.H * 0.85)
    _shoe_profile(cv, {**it, "c": shade(it["c"], 0.8)}, kind, back)
    _shoe_profile(cv, it, kind, front)


def _accessory_flat(cv: Canvas, it: dict, kind: str):
    c, pat, sec = it["c"], it["pattern"], it["sec"]
    if kind == "tie":
        cv.fill([[(0.25, 0.0), (0.75, 0.0), (0.64, 0.07), (0.36, 0.07)]], shade(c, 0.9), pat, sec, unit=cv.W / 5)
        cv.fill([[(0.36, 0.07), (0.64, 0.07), (0.92, 0.90), (0.5, 1.0), (0.08, 0.90)]], c, pat, sec, unit=cv.W / 5)
    elif kind == "pocket_square":
        pts = [(0.04, 0.30), (0.70, 0.02), (0.98, 0.74), (0.30, 0.98)]
        cv.fill([pts], c, pat, sec, shading=0.3)
        cv.line([(0.20, 0.36), (0.80, 0.70)], shade(c, 0.85), 0.8)
        cv.line([(0.30, 0.98), (0.36, 0.86), (0.98, 0.74)], shade(c, 0.88), 0.8)
    elif kind == "scarf":
        cv.fill([[(0.05, 0.0), (0.95, 0.0), (0.95, 0.92), (0.05, 0.92)]], c, pat, sec, unit=cv.W / 6)
        cv.line([(0.5, 0.0), (0.5, 0.92)], shade(c, 0.8), 0.7)
        for i in range(12):
            x = 0.08 + i * 0.075
            cv.line([(x, 0.92), (x, 1.0)], c, 1.2)
    elif kind == "belt":
        cv.fill([[(0.0, 0.28), (0.86, 0.28), (0.86, 0.72), (0.0, 0.72)]], c, "leather", shading=0.4)
        metal = (200, 175, 110) if it.get("sec") is None else it["sec"]
        cv.fill([[(0.70, 0.12), (0.84, 0.12), (0.84, 0.88), (0.70, 0.88)]], metal, shading=0.4, highlight=0.4)
        cv.fill([[(0.73, 0.30), (0.81, 0.30), (0.81, 0.70), (0.73, 0.70)]], c, "leather", shading=0.2)
        cv.dashed([(0.02, 0.36), (0.68, 0.36)], shade(c, 1.4), 0.5)
        cv.dashed([(0.02, 0.64), (0.68, 0.64)], shade(c, 1.4), 0.5)
    elif kind == "watch":
        cv.fill([[(0.25, 0.0), (0.75, 0.0), (0.75, 1.0), (0.25, 1.0)]], c, "leather", shading=0.4)
        metal = it["sec"] or (200, 200, 205)
        cv.ellipse([(0.0, 0.29), (1.0, 0.71)], metal, outline=shade(metal, 0.6))
        cv.ellipse([(0.1, 0.33), (0.9, 0.67)], (245, 244, 238))
        cv.line([(0.5, 0.5), (0.5, 0.39)], (30, 30, 30), 1.2)
        cv.line([(0.5, 0.5), (0.68, 0.53)], (30, 30, 30), 1.2)


def draw_flat(item: dict, scale: float = 1.0, res: int = 1) -> Image.Image:
    """Teken één kledingstuk als vrijstaand product (transparante PNG).

    res = extra resolutie-factor (2 voor scherpe export naar Canva)."""
    kind = item["garment"]
    w, h = FLAT_SIZE[kind]
    w, h = int(w * scale * res), int(h * scale * res)
    cv = Canvas(w, h)
    it = _norm(item)
    if kind in ("blazer", "double_breasted_blazer", "overcoat"):
        _jacket_flat(cv, it, kind)
    elif kind == "puffer_jacket":
        _puffer_flat(cv, it)
    elif kind in TOPS:
        _top_flat(cv, it, kind)
    elif kind in BOTTOMS:
        _trousers_flat(cv, it, kind)
    elif kind in SHOES:
        _shoes_flat(cv, it, kind)
    else:
        _accessory_flat(cv, it, kind)
    return cv.result(w, h)


def _norm(item: dict) -> dict:
    return {
        "c": rgb(item.get("color_hex", "#333333")),
        "sec": rgb(item["secondary_color_hex"]) if item.get("secondary_color_hex") else None,
        "pattern": item.get("pattern", "solid") if item.get("pattern") in PATTERNS else "solid",
        "garment": item["garment"],
    }


# ----------------------------------------------------------------- paspop
def draw_backdrop(w: int, h: int, res: int = 1) -> Image.Image:
    W, H = w * res, h * res
    grad = Image.linear_gradient("L").resize((W, H))
    top, bot = (218, 217, 214), (196, 194, 190)
    bg = Image.composite(Image.new("RGB", (W, H), bot), Image.new("RGB", (W, H), top), grad)
    return bg.convert("RGBA")


def draw_mannequin(items: list[dict], w: int = 475, h: int = 790, res: int = 1) -> Image.Image:
    """Faceless paspop (zoals in de voorbeelden) die de outfit draagt. Transparante achtergrond."""
    W, H = w * res, h * res
    cv = Canvas(W, H)
    by = {it["garment"]: _norm(it) for it in items}
    outer = next((by[g] for g in OUTERWEAR if g in by), None)
    tops = [_norm(it) for it in items if it["garment"] in TOPS]
    bottom = next((by[g] for g in BOTTOMS if g in by), None)
    shoe = next((by[g] for g in SHOES if g in by), None)
    skin = SKIN

    # vloerschaduw
    sh = Image.new("L", (cv.W, cv.H), 0)
    ImageDraw.Draw(sh).ellipse(cv.p([(0.30, 0.915), (0.70, 0.955)]), fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(cv.W * 0.02))
    cv.img.paste(Image.new("RGBA", (cv.W, cv.H), (60, 55, 50, 255)), (0, 0), sh)

    # nek, hoofd
    cv.fill([[(0.472, 0.115), (0.528, 0.115), (0.53, 0.175), (0.47, 0.175)]], skin, shading=0.6, outline=False)
    head = Image.new("L", (cv.W, cv.H), 0)
    ImageDraw.Draw(head).ellipse(cv.p([(0.443, 0.040), (0.557, 0.135)]), fill=255)
    cv.img.paste(_skin_tex(cv, head), (0, 0), head)

    # broek
    bc = bottom or {"c": (40, 40, 45), "pattern": "solid", "sec": None, "garment": "tailored_trousers"}
    bpat = "denim" if bc["garment"] == "jeans" and bc["pattern"] == "solid" else bc["pattern"]
    legs = [(0.383, 0.47), (0.617, 0.47), (0.628, 0.60), (0.618, 0.905), (0.522, 0.905), (0.5, 0.575),
            (0.478, 0.905), (0.382, 0.905), (0.372, 0.60)]
    cv.fill([legs], bc["c"], bpat, bc["sec"], unit=cv.W / 75)
    cr = shade(bc["c"], 1.15) if lum(bc["c"]) < .4 else shade(bc["c"], .85)
    if bc["garment"] != "jeans":
        cv.line([(0.43, 0.52), (0.43, 0.905)], cr, 0.8)
        cv.line([(0.57, 0.52), (0.57, 0.905)], cr, 0.8)

    # schoenen (vooraanzicht)
    sc = shoe or {"c": (20, 20, 20), "pattern": "leather", "sec": None, "garment": "derby"}
    for side in (0, 1):
        s = [(0.385, 0.900), (0.47, 0.900), (0.482, 0.915), (0.49, 0.935), (0.478, 0.947), (0.43, 0.952),
             (0.38, 0.947), (0.366, 0.935), (0.372, 0.915)]
        if side:
            s = mirror(s)
        white = sc["garment"] == "sneaker"
        cv.fill([s], sc["c"], "leather" if sc["pattern"] != "suede" else "suede", shading=0.5,
                highlight=0 if white else 0.25)
        sole = [(0.366, 0.94), (0.49, 0.94), (0.484, 0.953), (0.43, 0.957), (0.372, 0.953)]
        cv.fill([sole if not side else mirror(sole)], (240, 240, 236) if white else (15, 13, 12), shading=0)

    # bovenstukken (onderste laag eerst)
    has_shirt = any(t["garment"] == "dress_shirt" for t in tops)
    for t in tops:
        pat = "knit_rib" if t["garment"].endswith("_knit") and t["pattern"] == "solid" else t["pattern"]
        short = t["garment"] == "tshirt"
        torso = [(0.458, 0.165), (0.542, 0.165), (0.665, 0.183), (0.652, 0.30), (0.632, 0.49), (0.368, 0.49),
                 (0.348, 0.30), (0.335, 0.183)]
        arm = [(0.335, 0.183), (0.305, 0.215), (0.287, 0.48), (0.318, 0.488), (0.353, 0.27)]
        if short:
            arm = [(0.335, 0.183), (0.305, 0.215), (0.30, 0.29), (0.345, 0.29), (0.353, 0.25)]
        cv.fill([arm, mirror(arm), torso], t["c"], pat, t["sec"], unit=cv.W / 75)
        if t["garment"] == "turtleneck_knit":
            cv.fill([[(0.466, 0.13), (0.534, 0.13), (0.545, 0.18), (0.455, 0.18)]], shade(t["c"], 0.96),
                    "knit_rib", unit=cv.W / 90, shading=0.15)
        elif t["garment"] in ("crewneck_knit", "tshirt") and not has_shirt:
            cv.fill([[(0.47, 0.165), (0.53, 0.165), (0.5, 0.18)]], skin, shading=0.3, outline=False)
        elif t["garment"] == "quarter_zip_knit":
            cv.fill([[(0.462, 0.14), (0.538, 0.14), (0.545, 0.18), (0.455, 0.18)]], shade(t["c"], 0.95))
            cv.line([(0.5, 0.14), (0.5, 0.26)], (150, 150, 150), 1)
    shirt = next((t for t in tops if t["garment"] == "dress_shirt"), None)
    if shirt:  # kraag bovenop eventuele trui
        col = [(0.462, 0.152), (0.5, 0.178), (0.478, 0.205), (0.452, 0.18)]
        cv.fill([col, mirror(col)], shade(shirt["c"], 1.02), shading=0.3)

    # accessoires op de paspop
    tie = by.get("tie")
    if tie and shirt:
        end = 0.375 if outer else 0.46
        cv.fill([[(0.49, 0.176), (0.51, 0.176), (0.506, 0.19), (0.494, 0.19)]], shade(tie["c"], 0.9), shading=0.2)
        cv.fill([[(0.494, 0.19), (0.506, 0.19), (0.515, end - 0.012), (0.5, end), (0.485, end - 0.012)]],
                tie["c"], tie["pattern"], tie["sec"], unit=cv.W / 200, shading=0.3)
    belt = by.get("belt")
    if belt and not (outer and outer["garment"] in ("overcoat",)):
        cv.fill([[(0.383, 0.47), (0.617, 0.47), (0.618, 0.485), (0.382, 0.485)]], belt["c"], "leather", shading=0.2)
        cv.fill([[(0.488, 0.468), (0.512, 0.468), (0.512, 0.487), (0.488, 0.487)]], (200, 175, 110), shading=0.2)

    # jas / colbert
    if outer:
        c, pat, sec = outer["c"], outer["pattern"], outer["sec"]
        g = outer["garment"]
        hem = {"overcoat": 0.76, "puffer_jacket": 0.55}.get(g, 0.585)
        db = g == "double_breasted_blazer"
        close = 0.40 if db else 0.37
        if g == "puffer_jacket":
            body = [(0.45, 0.15), (0.55, 0.15), (0.685, 0.183), (0.672, 0.30), (0.66, hem), (0.34, hem), (0.328, 0.30),
                    (0.315, 0.183)]
            sleeve = [(0.315, 0.183), (0.285, 0.22), (0.27, 0.50), (0.318, 0.505), (0.345, 0.30)]
            cv.fill([sleeve, mirror(sleeve), body], c, "solid", shading=0.8, highlight=0.12)
            for i in range(1, 6):
                y = 0.18 + i * 0.065
                cv.line([(0.33, y), (0.67, y)], shade(c, 0.6), 1)
            cv.line([(0.5, 0.15), (0.5, hem)], (40, 40, 40), 1.2)
        else:
            wx = 0.0 if g == "overcoat" else 0.012
            body = [(0.456, 0.16), (0.5, close), (0.544, 0.16), (0.682, 0.181), (0.668, 0.30), (0.652 - wx, 0.43),
                    (0.655, hem), (0.345, hem), (0.348 + wx, 0.43), (0.332, 0.30), (0.318, 0.181)]
            if db:
                body = [(0.456, 0.16), (0.52, close + 0.01), (0.544, 0.16), (0.682, 0.181), (0.668, 0.30),
                        (0.64, 0.43), (0.655, hem), (0.345, hem), (0.36, 0.43), (0.332, 0.30), (0.318, 0.181)]
            sleeve = [(0.318, 0.181), (0.29, 0.22), (0.272, 0.50), (0.316, 0.506), (0.346, 0.30)]
            if shirt:  # stukje manchet
                for s in ([(0.274, 0.497), (0.312, 0.503), (0.311, 0.51), (0.274, 0.505)],):
                    cv.fill([s, mirror(s)], shirt["c"], shading=0.1)
            cv.fill([sleeve, mirror(sleeve), body], c, pat, sec, unit=cv.W / 75)
            line = shade(c, 0.55)
            if db:
                lap = [(0.456, 0.16), (0.43, 0.17), (0.414, 0.245), (0.395, 0.228), (0.414, 0.265), (0.52, close + 0.01)]
                lapr = [(0.544, 0.16), (0.57, 0.17), (0.586, 0.245), (0.605, 0.228), (0.586, 0.265), (0.53, close + 0.03)]
            else:
                lap = [(0.456, 0.16), (0.43, 0.17), (0.415, 0.24), (0.432, 0.246), (0.426, 0.256), (0.5, close)]
                lapr = mirror(lap)
            cv.fill([lap, lapr], shade(c, 1.07), pat, sec, unit=cv.W / 75, shading=0.3)
            if db:
                cv.line([(0.52, close + 0.01), (0.52, hem)], line, 1)
                for y in (close + 0.06, close + 0.12):
                    cv.button(0.46, y, 0.007, c)
                    cv.button(0.56, y, 0.007, c)
            else:
                cv.line([(0.5, close), (0.5, hem - 0.035), (0.47, hem)], line, 1)
                n = 3 if g == "overcoat" else 2
                for i in range(n):
                    cv.button(0.507, close + 0.04 + i * 0.06, 0.007, c)
            py = 0.49 if g != "overcoat" else 0.50
            cv.line([(0.37, py), (0.45, py)], line, 1)
            cv.line([(0.55, py), (0.63, py)], line, 1)
            cv.line([(0.565, 0.285), (0.625, 0.28)], line, 1)
            ps = by.get("pocket_square")
            if ps:
                cv.fill([[(0.57, 0.285), (0.585, 0.27), (0.597, 0.278), (0.612, 0.268), (0.62, 0.281)]],
                        ps["c"], shading=0.2)
        hands_y = 0.505
        hx = (0.272, 0.316)
    else:
        hands_y = 0.485
        hx = (0.287, 0.318)
    scarf = by.get("scarf")
    if scarf:  # sjaal over de schouders, bovenop de jas
        cv.fill([[(0.44, 0.15), (0.56, 0.15), (0.565, 0.185), (0.435, 0.185)]], scarf["c"], scarf["pattern"],
                scarf["sec"], unit=cv.W / 80, shading=0.3)
        for s in ([(0.452, 0.17), (0.478, 0.17), (0.474, 0.44), (0.446, 0.44)],
                  [(0.522, 0.17), (0.548, 0.17), (0.556, 0.44), (0.528, 0.44)]):
            cv.fill([s], scarf["c"], scarf["pattern"], scarf["sec"], unit=cv.W / 80, shading=0.3)
    for side in (0, 1):
        x1, x2 = hx if not side else (1 - hx[1], 1 - hx[0])
        hand = Image.new("L", (cv.W, cv.H), 0)
        ImageDraw.Draw(hand).ellipse(cv.p([(x1 + 0.002, hands_y), (x2 - 0.002, hands_y + 0.055)]), fill=255)
        cv.img.paste(_skin_tex(cv, hand), (0, 0), hand)
    if by.get("watch"):
        cv.fill([[(1 - hx[1], hands_y - 0.01), (1 - hx[0], hands_y - 0.012), (1 - hx[0], hands_y + 0.002),
                  (1 - hx[1], hands_y + 0.004)]], by["watch"]["c"], shading=0.2)
    return cv.result(W, H)


def _skin_tex(cv: Canvas, mask: Image.Image) -> Image.Image:
    box = mask.getbbox() or (0, 0, 1, 1)
    w = box[2] - box[0]
    base = Image.new("RGB", mask.size, SKIN)
    blur = mask.filter(ImageFilter.GaussianBlur(max(2, w * 0.18)))
    edge = ImageChops.subtract(mask, blur).point(lambda v: int(min(255, v * 1.6)))
    dark = Image.new("RGB", mask.size, shade(SKIN, 0.72))
    out = Image.composite(dark, base, edge)
    hl = Image.new("L", mask.size, 0)
    ImageDraw.Draw(hl).ellipse([box[0] + w * 0.2, box[1] + (box[3] - box[1]) * 0.12,
                                box[0] + w * 0.55, box[1] + (box[3] - box[1]) * 0.5], fill=90)
    hl = hl.filter(ImageFilter.GaussianBlur(max(2, w * 0.12)))
    out = Image.composite(Image.new("RGB", mask.size, (250, 232, 212)), out, hl)
    return out.convert("RGBA")
