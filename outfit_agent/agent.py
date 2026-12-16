"""Double F outfit-agent.

Voorbeelden:
    python -m outfit_agent "zakelijk diner in december, klant houdt van navy, budget 3000 euro"
    python -m outfit_agent "bruiloft in Toscane, zomer" -n 3
    python -m outfit_agent "smart casual voor kantoor" --foto inspiratie.jpg
    python -m outfit_agent --from-json output/.../outfits.json      # opnieuw tekenen na handmatige aanpassing

Per run komt er een map in output/ met:
    outfit_1.png ...      het bord in Double F-stijl
    outfits.pptx          alle borden als dia's, alles los verplaatsbaar -> sleep in Canva
    outfits.json          de keuzes van de stylist (pas aan en render opnieuw met --from-json)
    advies.txt            stylingadvies en prijsindicatie per outfit
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import re
import sys
from datetime import datetime
from pathlib import Path

from .board import export_pptx, load_outfits, outfit_notes, render_png
from .brands import BRANDS
from .garments import GARMENTS, PATTERNS

MODEL = "claude-opus-5-5"

SYSTEM = f"""Je bent de personal stylist van Double F, een personal shopping service voor luxe herenmode.
Je stelt complete outfits samen uit luxe merken, die daarna worden getoond op een moodboard:
links per kledingstuk het merklogo, daarnaast het product, rechts een paspop die de hele outfit draagt.

Merken die je mag gebruiken (slug: specialiteiten):
{chr(10).join(f"- {b.slug} ({b.name}): {', '.join(b.specialties)}" for b in BRANDS.values())}

Regels:
- Kies per outfit precies één bovenkleding-stuk (colbert/jas) óf geen, één of twee bovenstukken
  (bijv. overhemd + trui), één broek en één paar schoenen. Accessoires (das, pochette, sjaal,
  riem, horloge) alleen als ze de look echt afmaken.
- Kies per stuk een merk dat dit soort stuk ook echt maakt en waar het om bekend staat.
  Mix merken zoals een goede stylist doet; niet alles van één merk tenzij het een pak is.
- product_name: korte Nederlandse productomschrijving zoals in een webshop
  (stof, pasvorm, detail), geen verzonnen modelnummers.
- color_hex: de realistische hoofdkleur van de stof. secondary_color_hex: kleur van streep/ruit/stip,
  of een lege string bij effen.
- pattern: het stofdessin; voor schoenen 'leather' of 'suede'; voor truien meestal 'solid' of 'knit_rib'.
- price_eur_estimate: realistische winkelprijs in hele euro's voor dat merk.
- Zorg voor kleurharmonie (de borden hebben een donkerrode achtergrond, bordeaux accenten werken mooi).
- Houd rekening met gelegenheid, seizoen, budget en voorkeuren van de klant.
- title: korte catchy titel. styling_notes: 2-4 zinnen Nederlands advies voor de klant,
  in de toon van een luxe personal shopper.
"""

ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "brand": {"type": "string", "enum": list(BRANDS)},
        "product_name": {"type": "string"},
        "garment": {"type": "string", "enum": GARMENTS},
        "color_hex": {"type": "string", "description": "bijv. #1B2233"},
        "secondary_color_hex": {"type": "string", "description": "kleur van dessin, of lege string"},
        "pattern": {"type": "string", "enum": PATTERNS},
        "price_eur_estimate": {"type": "integer"},
    },
    "required": ["brand", "product_name", "garment", "color_hex", "secondary_color_hex", "pattern",
                 "price_eur_estimate"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "outfits": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "occasion": {"type": "string"},
                    "styling_notes": {"type": "string"},
                    "items": {"type": "array", "items": ITEM_SCHEMA},
                },
                "required": ["title", "occasion", "styling_notes", "items"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["outfits"],
    "additionalProperties": False,
}


def ask_stylist(request: str, n: int, photo: Path | None = None) -> list[dict]:
    import anthropic

    client = anthropic.Anthropic()
    content: list[dict] = []
    if photo:
        media = mimetypes.guess_type(photo.name)[0] or "image/jpeg"
        content.append({"type": "image", "source": {"type": "base64", "media_type": media,
                                                     "data": base64.standard_b64encode(photo.read_bytes()).decode()}})
        content.append({"type": "text", "text": "Hierboven een inspiratiefoto / foto van de klant."})
    content.append({"type": "text", "text": f"Vraag van de klant: {request}\n\nStel {n} verschillende outfit(s) samen."})

    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason == "refusal":
        raise SystemExit("De stylist heeft dit verzoek geweigerd. Probeer het anders te formuleren.")
    if response.stop_reason == "max_tokens":
        raise SystemExit("Antwoord afgekapt; vraag om minder outfits tegelijk.")
    text = next(b.text for b in response.content if b.type == "text")
    return clean(json.loads(text)["outfits"])


def clean(outfits: list[dict]) -> list[dict]:
    for o in outfits:
        for it in o["items"]:
            for k in ("color_hex", "secondary_color_hex"):
                v = (it.get(k) or "").strip()
                it[k] = v if re.fullmatch(r"#?[0-9a-fA-F]{6}", v) else ("" if k.startswith("secondary") else "#333333")
                if it[k] and not it[k].startswith("#"):
                    it[k] = "#" + it[k]
    return outfits


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "outfit"


def build(outfits: list[dict], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "outfits.json").write_text(json.dumps({"outfits": outfits}, ensure_ascii=False, indent=2), "utf-8")
    for i, o in enumerate(outfits, 1):
        print("  ->", render_png(o, out / f"outfit_{i}.png"))
    print("  ->", export_pptx(outfits, out / "outfits.pptx", out / "_canva_onderdelen"))
    advies = "\n\n".join(outfit_notes(o) for o in outfits)
    (out / "advies.txt").write_text(advies, "utf-8")
    print("\n" + advies)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="outfit_agent", description="Double F outfit-stylist")
    ap.add_argument("vraag", nargs="?", help="wat zoekt de klant? (gelegenheid, seizoen, budget, smaak)")
    ap.add_argument("-n", type=int, default=1, help="aantal outfits (standaard 1)")
    ap.add_argument("--foto", type=Path, help="inspiratiefoto of foto van de klant")
    ap.add_argument("--from-json", type=Path, help="alleen tekenen vanuit een outfits.json")
    ap.add_argument("--out", type=Path, help="uitvoermap (standaard output/<datum>-<vraag>)")
    a = ap.parse_args(argv)

    if a.from_json:
        outfits = load_outfits(a.from_json)
        out = a.out or a.from_json.parent
    elif a.vraag:
        print(f"Stylist aan het werk voor: {a.vraag!r} ...")
        outfits = ask_stylist(a.vraag, a.n, a.foto)
        out = a.out or Path("output") / f"{datetime.now():%Y%m%d-%H%M}-{slugify(a.vraag)}"
    else:
        ap.print_help()
        sys.exit(1)
    build(outfits, out)


if __name__ == "__main__":
    main()
