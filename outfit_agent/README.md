# Double F – Outfit-agent

Een AI-stylist (Claude) die complete outfits samenstelt uit luxe merken en ze op een bord zet in de
Double F-stijl: donkerrode achtergrond, links per rij het merklogo, daarnaast de producten, rechts een
paspop die de hele outfit draagt.

## Installeren

```bash
pip install -r outfit_agent/requirements.txt
```

Inloggen bij de Claude API (eenmalig):

```bash
ant auth login   # of: export ANTHROPIC_API_KEY=...
```

## Gebruiken

```bash
python -m outfit_agent "zakelijk diner in december, klant houdt van navy, budget 3000 euro"
```

```bash
python -m outfit_agent "bruiloft in Toscane in juni, licht en elegant" -n 3
```

```bash
python -m outfit_agent "smart casual voor kantoor" --foto inspiratie.jpg
```

Elke run maakt een map in `output/` met:

| bestand | wat |
|---|---|
| `outfit_1.png`, ... | het bord (1920×1080), klaar voor Instagram/WhatsApp |
| `outfits.pptx` | alle borden als dia's. **Sleep dit in Canva** (Uploaden): ieder logo, product, de paspop en de grijze achtergrond zijn losse elementen die je kunt aanklikken, verplaatsen en vergroten. Logo's zijn echte tekst. |
| `outfits.json` | de keuzes van de stylist (merk, product, kleur, dessin, prijs) |
| `advies.txt` | stylingadvies + prijsindicatie per outfit (staat ook in de notities van elke dia) |

### Zelf aanpassen en opnieuw tekenen

Pas `outfits.json` aan (ander merk, andere kleur, ...) en render opnieuw:

```bash
python -m outfit_agent --from-json output/<map>/outfits.json
```

### Echte logo's en productfoto's

- **Logo's:** zet de officiële logo's als transparante PNG in `outfit_agent/assets/logos/<slug>.png`
  (bijv. `prada.png`, `hugo-boss.png`). Ze vervangen dan automatisch het getekende woordmerk.
- **Productfoto's:** zet in `outfits.json` bij een item `"image": "pad/naar/foto.png"` (vrijstaand,
  transparante achtergrond). De paspop blijft getekend.

## Merken

Corneliani, Hugo Boss, Prada, Jacob Cohën, Vesper, Brunello Cucinelli, Zegna, Loro Piana, Canali,
Tom Ford, Giorgio Armani, Ralph Lauren Purple Label, Moncler, Stone Island, Gucci, Santoni, Tod's,
Church's, Hermès, Dior, Burberry, Kiton, Eton, Paul & Shark. Toevoegen kan in `brands.py`.

## Hoe het werkt

- `agent.py`: stuurt de vraag naar Claude (`claude-opus-5-5`) met een vast antwoordformaat (JSON-schema),
  zodat de stylist alleen bestaande merken, kledingtypes en dessins kiest.
- `garments.py`: tekent elk kledingstuk (colberts, truien, overhemden, broeken, schoenen, accessoires,
  met krijtstreep, ruit, visgraat, denim, ...) en de paspop.
- `board.py`: zet alles op het bord en exporteert PNG + PowerPoint.
- Lettertypen in `assets/fonts` zijn open source (SIL Open Font License).

Voorbeelden van de twee referentie-outfits staan in `voorbeelden/`.
