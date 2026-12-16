"""Luxe merken die de stylist mag gebruiken, met de opmaak van hun woordmerk.

Elk merk krijgt een typografisch woordmerk (lettertype, gewicht, spatiëring).
Wil je het échte logo? Zet dan een transparante PNG in assets/logos/<slug>.png
(bijv. assets/logos/prada.png). Die wordt dan automatisch gebruikt, zowel in de
PNG als in het Canva/PowerPoint-bestand.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Brand:
    slug: str
    name: str            # zoals het woordmerk wordt geschreven
    font: str            # bestandsnaam in assets/fonts
    canva_font: str      # naam van hetzelfde lettertype in Canva / PowerPoint
    weight: int = 400
    size: int = 34       # lettergrootte in px op een 1920x1080 bord
    tracking: float = 0.04   # extra letterafstand, als fractie van de lettergrootte
    color: str = "#121212"
    subline: str = ""    # klein regeltje onder het merk, bijv. MILANO
    sub_font: str = ""   # lettertype voor de subline (leeg = zelfde)
    sub_size: int = 13
    specialties: tuple = field(default_factory=tuple)


BRANDS: dict[str, Brand] = {b.slug: b for b in [
    Brand("corneliani", "CORNELIANI", "CormorantGaramond.ttf", "Cormorant Garamond", 500, 40, 0.02,
          subline="Cerimonia", sub_font="GreatVibes.ttf", sub_size=26,
          specialties=("colberts", "pakken", "dassen", "pochettes")),
    Brand("hugo-boss", "HUGO BOSS", "Montserrat.ttf", "Montserrat", 800, 36, 0.03,
          specialties=("pakken", "overhemden", "pantalons", "knitwear")),
    Brand("prada", "PRADA", "BodoniModa.ttf", "Bodoni Moda", 800, 30, 0.08,
          specialties=("schoenen", "leer", "nylon jassen", "knitwear")),
    Brand("jacob-cohen", "JACOB COHËN", "Montserrat.ttf", "Montserrat", 600, 27, 0.08,
          color="#16224a", subline="MILANO", sub_size=11,
          specialties=("jeans", "chino's", "pantalons")),
    Brand("vesper", "VESPER", "JosefinSans.ttf", "Josefin Sans", 400, 32, 0.22, color="#161616",
          specialties=("knitwear", "kasjmier")),
    Brand("brunello-cucinelli", "BRUNELLO CUCINELLI", "Cinzel.ttf", "Cinzel", 500, 22, 0.12,
          specialties=("kasjmier", "knitwear", "smart casual")),
    Brand("zegna", "ZEGNA", "Montserrat.ttf", "Montserrat", 600, 34, 0.35,
          specialties=("pakken", "overjassen", "knitwear")),
    Brand("loro-piana", "LORO PIANA", "CormorantGaramond.ttf", "Cormorant Garamond", 600, 34, 0.12,
          specialties=("kasjmier", "overjassen", "loafers")),
    Brand("canali", "CANALI", "BodoniModa.ttf", "Bodoni Moda", 500, 34, 0.14,
          subline="1934", sub_size=12, specialties=("pakken", "colberts", "overhemden")),
    Brand("tom-ford", "TOM FORD", "Montserrat.ttf", "Montserrat", 500, 32, 0.32,
          specialties=("pakken", "avondkleding", "schoenen")),
    Brand("giorgio-armani", "GIORGIO ARMANI", "JosefinSans.ttf", "Josefin Sans", 300, 28, 0.22,
          specialties=("pakken", "colberts", "knitwear")),
    Brand("ralph-lauren-purple-label", "RALPH LAUREN", "CormorantGaramond.ttf", "Cormorant Garamond",
          600, 32, 0.08, subline="PURPLE LABEL", sub_size=11,
          specialties=("pakken", "overhemden", "knitwear")),
    Brand("moncler", "MONCLER", "Montserrat.ttf", "Montserrat", 700, 32, 0.10,
          specialties=("donsjassen", "knitwear")),
    Brand("stone-island", "STONE ISLAND", "ArchivoBlack.ttf", "Archivo Black", 400, 28, 0.04,
          specialties=("overshirts", "jassen", "sweaters")),
    Brand("gucci", "GUCCI", "CormorantGaramond.ttf", "Cormorant Garamond", 700, 42, 0.10,
          specialties=("loafers", "riemen", "accessoires")),
    Brand("santoni", "SANTONI", "Cinzel.ttf", "Cinzel", 600, 32, 0.16,
          specialties=("schoenen", "loafers", "boots")),
    Brand("tods", "TOD'S", "BodoniModa.ttf", "Bodoni Moda", 700, 34, 0.06,
          specialties=("loafers", "drivers")),
    Brand("churchs", "CHURCH'S", "PlayfairDisplay.ttf", "Playfair Display", 700, 32, 0.04,
          specialties=("oxfords", "derby's", "brogues")),
    Brand("hermes", "HERMÈS", "CormorantGaramond.ttf", "Cormorant Garamond", 600, 36, 0.12,
          subline="PARIS", sub_size=11, specialties=("dassen", "riemen", "sjaals")),
    Brand("dior", "DIOR", "BodoniModa.ttf", "Bodoni Moda", 500, 40, 0.10,
          specialties=("pakken", "sneakers", "accessoires")),
    Brand("burberry", "BURBERRY", "Cinzel.ttf", "Cinzel", 700, 32, 0.10,
          specialties=("trenchcoats", "sjaals", "overjassen")),
    Brand("kiton", "KITON", "JosefinSans.ttf", "Josefin Sans", 600, 34, 0.30,
          specialties=("pakken", "colberts", "overhemden")),
    Brand("eton", "ETON", "Cinzel.ttf", "Cinzel", 600, 34, 0.20,
          specialties=("overhemden",)),
    Brand("paul-and-shark", "PAUL & SHARK", "Montserrat.ttf", "Montserrat", 700, 26, 0.06,
          subline="YACHTING", sub_size=11, specialties=("knitwear", "jassen", "polo's")),
]}


def get_brand(slug: str) -> Brand:
    if slug in BRANDS:
        return BRANDS[slug]
    # tolerant: ook "Hugo Boss" of "HUGO BOSS" accepteren
    norm = slug.lower().replace(" ", "-").replace("'", "").replace("&", "and")
    for b in BRANDS.values():
        if norm in (b.slug, b.name.lower().replace(" ", "-")):
            return b
    raise KeyError(f"Onbekend merk: {slug!r}. Kies uit: {', '.join(BRANDS)}")
