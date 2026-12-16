"""Zet een outfit op een bord in de Double F-stijl en exporteert naar PNG en PowerPoint (Canva).

Layout (zoals de voorbeelden): donkerrode achtergrond, links per rij het merklogo,
daarnaast de producten, rechts een paspop in een lichtgrijs vlak.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .brands import Brand, get_brand
from .garments import (ACCESSORIES, BOTTOMS, FLAT_SIZE, OUTERWEAR, SHOES, TOPS, draw_backdrop, draw_flat,
                       draw_mannequin, rgb)

HERE = Path(__file__).parent
FONTS = HERE / "assets" / "fonts"
LOGOS = HERE / "assets" / "logos"

BOARD_W, BOARD_H = 1920, 1080
BG = "#690C0C"
PANEL = (1045, 145, 475, 790)   # x, y, w, h van het paspop-vlak
LOGO_CX = 195                    # midden van de logokolom
ITEMS_X = 370                    # linkerrand van de productkolom
ROW_GAP = 34
ITEM_GAP = 42
EXPORT_RES = 2                   # resolutie van de losse afbeeldingen voor Canva


@dataclass
class Element:
    kind: str          # "logo" | "product" | "backdrop" | "mannequin"
    x: float
    y: float
    w: float
    h: float
    name: str
    brand: Brand | None = None
    item: dict | None = None
    image: Image.Image | None = None   # in hoge resolutie


# ----------------------------------------------------------------- logo's
def _font(file: str, size: float, weight: int | None = None) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONTS / file), max(1, int(round(size))))
    if weight:
        try:
            axes = f.get_variation_axes()
            vals = [max(a["minimum"], min(a["maximum"], weight)) if a["name"] in (b"Weight", "Weight")
                    else a["default"] for a in axes]
            f.set_variation_by_axes(vals)
        except OSError:
            pass
    return f


def logo_file(brand: Brand) -> Path | None:
    for ext in ("png", "webp"):
        p = LOGOS / f"{brand.slug}.{ext}"
        if p.exists():
            return p
    return None


def render_logo(brand: Brand, res: int = 1) -> Image.Image:
    """Echt logo uit assets/logos indien aanwezig, anders het typografische woordmerk."""
    f = logo_file(brand)
    if f:
        im = Image.open(f).convert("RGBA")
        im.thumbnail((240 * res, 95 * res), Image.LANCZOS)
        return im
    s = 3 * res
    font = _font(brand.font, brand.size * s, brand.weight)
    track = brand.tracking * brand.size * s
    widths = [font.getlength(ch) for ch in brand.name]
    tw = sum(widths) + track * (len(brand.name) - 1)
    asc, desc = font.getmetrics()
    sub_h = 0
    sub_font = None
    if brand.subline:
        sub_font = _font(brand.sub_font or brand.font, brand.sub_size * s,
                         None if brand.sub_font else max(400, brand.weight - 200))
        sa, sd = sub_font.getmetrics()
        sub_h = sa + sd + int(4 * s)
        sub_tw = sub_font.getlength(brand.subline) + (0 if brand.sub_font else 0.3 * brand.sub_size * s
                                                       * (len(brand.subline) - 1))
        tw = max(tw, sub_tw)
    W, H = int(tw + 4 * s), int(asc + desc + sub_h + 4 * s)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = rgb(brand.color)
    x = (W - (sum(widths) + track * (len(brand.name) - 1))) / 2
    for ch, cw in zip(brand.name, widths):
        d.text((x, 2 * s), ch, font=font, fill=col)
        x += cw + track
    if sub_font:
        y = asc + desc + 2 * s
        if brand.sub_font:
            sw = sub_font.getlength(brand.subline)
            d.text(((W - sw) / 2, y - 6 * s), brand.subline, font=sub_font, fill=col)
        else:
            st = 0.3 * brand.sub_size * s
            sw = sum(sub_font.getlength(c) for c in brand.subline) + st * (len(brand.subline) - 1)
            x = (W - sw) / 2
            for ch in brand.subline:
                d.text((x, y), ch, font=sub_font, fill=col)
                x += sub_font.getlength(ch) + st
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    return img.resize((max(1, img.width // 3), max(1, img.height // 3)), Image.LANCZOS)


# ----------------------------------------------------------------- producten
def product_image(item: dict, scale: float, res: int) -> Image.Image:
    """Eigen productfoto (item['image'], transparante PNG) of een getekend product."""
    w, h = FLAT_SIZE[item["garment"]]
    path = item.get("image")
    if path:
        p = Path(path)
        if not p.is_absolute():
            p = (HERE / p) if (HERE / p).exists() else Path.cwd() / p
        if p.exists():
            im = Image.open(p).convert("RGBA")
            bbox = im.getbbox()
            if bbox:
                im = im.crop(bbox)
            im.thumbnail((int(w * scale * res), int(h * scale * res)), Image.LANCZOS)
            return im
    return draw_flat(item, scale, res)


# ----------------------------------------------------------------- layout
def _rows(items: list[dict]) -> list[list[dict]]:
    def pick(kinds):
        return [it for it in items if it["garment"] in kinds]
    rows = [
        pick(OUTERWEAR),
        pick(TOPS) + pick(["tie", "pocket_square", "scarf"]),
        pick(BOTTOMS) + pick(["belt"]),
        pick(SHOES) + pick(["watch"]),
    ]
    return [r for r in rows if r]


def layout(outfit: dict, res: int = 1) -> list[Element]:
    items = [it for it in outfit["items"] if it.get("garment") in FLAT_SIZE]
    rows = _rows(items)
    heights = [max(FLAT_SIZE[it["garment"]][1] for it in r) for r in rows]
    total = sum(heights) + ROW_GAP * (len(rows) - 1)
    avail = BOARD_H - 90
    scale = min(1.0, avail / total)
    y = (BOARD_H - total * scale) / 2
    els: list[Element] = []
    for row, rh in zip(rows, heights):
        rh *= scale
        cy = y + rh / 2
        # producten
        x = ITEMS_X
        for it in row:
            img = product_image(it, scale, res)
            w, h = img.width / res, img.height / res
            # kleine accessoires niet tegen het grote stuk aan plakken
            els.append(Element("product", x, cy - h / 2, w, h, f"{it.get('brand')} – {it.get('product_name', '')}",
                               get_brand(it["brand"]), it, img))
            x += w + ITEM_GAP
        # logo's: één per merk in deze rij, onder elkaar
        brands = []
        for it in row:
            b = get_brand(it["brand"])
            if b not in brands:
                brands.append(b)
        logos = [render_logo(b, res) for b in brands]
        gap = 22
        lh = sum(l.height / res for l in logos) + gap * (len(logos) - 1)
        ly = cy - lh / 2
        for b, l in zip(brands, logos):
            w, h = l.width / res, l.height / res
            els.append(Element("logo", LOGO_CX - w / 2, ly, w, h, b.name, b, None, l))
            ly += h + gap
        y += rh + ROW_GAP * scale
    px, py, pw, ph = PANEL
    els.append(Element("backdrop", px, py, pw, ph, "Achtergrond paspop", image=draw_backdrop(pw, ph, res)))
    els.append(Element("mannequin", px, py, pw, ph, "Paspop met outfit", image=draw_mannequin(items, pw, ph, res)))
    return els


# ----------------------------------------------------------------- export
def render_png(outfit: dict, path: Path) -> Path:
    els = layout(outfit, res=1)
    board = Image.new("RGBA", (BOARD_W, BOARD_H), rgb(BG) + (255,))
    for e in sorted(els, key=lambda e: e.kind in ("backdrop", "mannequin")):
        im = e.image.resize((round(e.w), round(e.h)), Image.LANCZOS) if e.image.size != (round(e.w), round(e.h)) else e.image
        board.alpha_composite(im, (round(e.x), round(e.y)))
    board.convert("RGB").save(path, quality=95)
    return path


def export_pptx(outfits: list[dict], path: Path, workdir: Path) -> Path:
    """Eén dia per outfit; ieder logo, product, paspop en achtergrond is een los object.

    Logo's zonder eigen logobestand worden échte tekstvakken (lettertype + letterafstand),
    zodat je ze in Canva/PowerPoint kunt aanpassen.
    """
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.util import Emu, Pt

    px = 9525  # EMU per pixel (96 dpi)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(BOARD_W * px), Emu(BOARD_H * px)
    blank = prs.slide_layouts[6]
    workdir.mkdir(parents=True, exist_ok=True)
    for n, outfit in enumerate(outfits, 1):
        slide = prs.slides.add_slide(blank)
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor(*rgb(BG))
        els = layout(outfit, res=EXPORT_RES)
        order = {"backdrop": 0, "mannequin": 1, "product": 2, "logo": 3}
        for i, e in enumerate(sorted(els, key=lambda e: order[e.kind])):
            if e.kind == "logo" and e.brand and not logo_file(e.brand):
                _add_logo_text(slide, e, px, Pt, Emu, RGBColor, PP_ALIGN, MSO_ANCHOR)
                continue
            f = workdir / f"outfit{n}_{i:02d}_{e.kind}.png"
            e.image.save(f)
            pic = slide.shapes.add_picture(str(f), Emu(int(e.x * px)), Emu(int(e.y * px)),
                                           Emu(int(e.w * px)), Emu(int(e.h * px)))
            pic.name = e.name
        notes = slide.notes_slide.notes_text_frame
        notes.text = outfit_notes(outfit)
    prs.save(path)
    return path


def _add_logo_text(slide, e: Element, px, Pt, Emu, RGBColor, PP_ALIGN, MSO_ANCHOR):
    b = e.brand
    pad = 40
    box = slide.shapes.add_textbox(Emu(int((LOGO_CX - 150) * px)), Emu(int((e.y - 6) * px)),
                                   Emu(int(300 * px)), Emu(int((e.h + 12) * px)))
    box.name = f"Logo {b.name}"
    tf = box.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    lines = [(b.name, b.canva_font, b.size, b.weight, b.tracking)]
    if b.subline:
        sub_canva = "Great Vibes" if b.sub_font == "GreatVibes.ttf" else b.canva_font
        lines.append((b.subline, sub_canva, b.sub_size if not b.sub_font else b.sub_size * 0.9,
                      400, 0.0 if b.sub_font else 0.3))
    for j, (text, font, size, weight, track) in enumerate(lines):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.line_spacing = 0.95
        r = p.add_run()
        r.text = text
        r.font.name = font
        r.font.size = Pt(size * 0.75)
        r.font.bold = weight >= 600
        r.font.color.rgb = RGBColor(*rgb(b.color))
        r._r.get_or_add_rPr().set("spc", str(int(track * size * 0.75 * 100)))
    _ = pad


def outfit_notes(outfit: dict) -> str:
    lines = [outfit.get("title", "Outfit")]
    if outfit.get("occasion"):
        lines.append(f"Gelegenheid: {outfit['occasion']}")
    if outfit.get("styling_notes"):
        lines += ["", outfit["styling_notes"]]
    lines.append("")
    total = 0
    for it in outfit["items"]:
        price = it.get("price_eur_estimate")
        total += price or 0
        lines.append(f"- {get_brand(it['brand']).name}: {it.get('product_name', it['garment'])}"
                     + (f" (± €{price:,})".replace(",", ".") if price else ""))
    if total:
        lines.append(f"Totaal ± €{total:,}".replace(",", "."))
    return "\n".join(lines)


def load_outfits(path: Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["outfits"] if isinstance(data, dict) and "outfits" in data else (data if isinstance(data, list) else [data])
