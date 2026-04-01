#!/usr/bin/env python3
"""Batch-generate Roman-themed flavor art for Glory to Rome cards using Gemini 2.5 Flash."""

import argparse
import csv
import os
import re
import sys
import time
from pathlib import Path

from google import genai
from google.genai import types

# Load .env file if present
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    for line in _env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

STYLE_PREFIX = (
    "Oil painting style, no signatures."
    "Ancient Roman Empire setting, classical architecture and aesthetics. "
    "Rich warm lighting, detailed and painterly, dramatic composition. "
    "Fantasy art style, highly detailed, vibrant colors."
    "Make statues and art painted in historically accurate fashion."
    "4:3 Aspect ratio."
    "Naturalistic, no fantasy figures except depicted in artwork"
    "The Roman Empire aesthetic in visual art is defined by a sense of power, order, grandeur, and permanence. It often features monumental architecture like columns, arches, domes, and vast stone spaces, along with marble statues, bronze figures, mosaics, military imagery, laurel wreaths, imperial banners, and rich materials like gold, porphyry, and polished stone. The style tends to combine realism with idealization, so people, especially rulers, look believable but also nobler, calmer, and more commanding than ordinary life. It gives the impression of a civilization that is disciplined, wealthy, victorious, and meant to endure. There is often a fusion of civic, military, and sacred imagery, so political authority feels not just practical but almost divine. In modern imagination, this aesthetic is often simplified into white marble, red and gold accents, stern emperors, legionary symbols, and perfectly ordered public spaces, even though actual Roman art was often much more colorful and varied. Overall, the Roman Empire look in art is the visual language of organized authority made luxurious and beautiful."
)

PROMPT_MAP = {
    "Academy": "A Roman philosophical academy garden with marble benches, scholars in debate under old olive trees, scrolls and geometric instruments",
    "Amphitheatre": "A Roman amphitheatre filled with spectators, the arena floor with gladiators saluting, awnings stretched overhead, imperial box visible",
    "Aqueduct": "A towering Roman concrete aqueduct with three tiers of arches spanning a valley, water channel visible on top, a rural landscape below. It should be utilitarian in aesthetic.",
    "Archway": "A grand Roman stone archway with ornate Corinthian columns and carved reliefs, framing a view of a sunlit Roman street beyond",
    "Atrium": "A wealthy Roman villa's atrium with an impluvium pool reflecting the sky through the compluvium opening, frescoed walls, a household shrine",
    "Bar": "A Roman tavern with a marble counter set with terracotta pots of food, patrons drinking wine, painted walls, oil lamps",
    "Barracks": "Roman legionary barracks with rows of bunk rooms opening onto a courtyard, soldiers maintaining armor and weapons, a training ground beyond",
    "Basilica": "The interior of a grand Roman basilica with towering columns, a coffered ceiling, light streaming through clerestory windows, magistrates on a raised platform",
    "Bath": "The interior of a grand Roman bathhouse with a steaming pool, vaulted ceilings with mosaic patterns, bathers relaxing on marble benches",
    "Bazaar": "An exotic covered bazaar in a Roman trading city, stalls draped with colored fabrics, spices in clay bowls, traders from many lands haggling",
    "Bridge": "A multi-arched Roman stone bridge spanning a rushing river, ox carts crossing, reflected in the water below, hills with vineyards in the distance",
    "Circus": "A Roman circus arena viewed from the stands showing the oval track, decorated spina divider with obelisk, charioteers preparing at the gates",
    "Circus Maximus": "The Circus Maximus during a chariot race, four-horse chariots rounding the spina running in the same direction, roaring crowds in the massive stands, dust clouds rising. Seen from high in the sky above to appreciate it's massive size, over 2 football fields long.",
    "Colosseum": "The Roman Colosseum in its full splendor, golden hour light streaming through the arched tiers, the hypogeum visible below the arena floor. It should be seen form above so it's full circumfrence is visible",
    "Crane": "A towering wooden crane with rope pulleys lifting cut stone blocks at a Roman construction site, workers in tunics operating the mechanism, a half-built temple visible beyond",
    "Cross": "A Roman crossroads marker with a stone shrine to Mercury, two roads diverging through rolling Italian countryside, cypress trees lining the paths",
    "Dock": "A Roman harbor with wooden docks stretching into turquoise Mediterranean waters, merchant galleys moored alongside, amphorae and crates stacked on the pier",
    "Encampment": "A Roman military encampment with orderly rows of leather tents, a wooden palisade perimeter, the eagle standard visible at the commander's tent. There should be no fancy art.",
    "Foundry": "A Roman bronze foundry with a blazing furnace, workers pouring molten metal into clay molds, sparks flying, weapons and tools lining the walls. It should look utilitarian and have blacked brick walls",
    "Fountain": "A monumental Roman fountain with water cascading from marble tiers, carved nymphs and dolphins, citizens filling clay vessels it should be centered in the image",
    "Garden": "An elaborate Roman rose garden with trimmed hedges, rose trellises, peacocks",
    "Insula": "A tall Roman apartment building of five stories with balconies, laundry hanging from windows, a busy narrow street below",
    "Junkyard": "A Roman scrapyard at the edge of the city with piles of broken pottery, discarded building materials, and old timber, workers sorting salvageable materials",
    "Keep": "A fortified Roman stronghold on a rocky promontory, thick walls with battlements, an iron-studded gate, the imperial eagle banner flying",
    "Latrine": "An ornate Roman public latrine with a long marble bench, running water channel below, decorative mosaic floor, surprisingly elegant architecture. There should be no fancy art.",
    "Library": "The interior of a grand personal Roman library with floor-to-ceiling shelving of scrolls, reading tables, natural light from high windows, a scholar reading. Shelving should line the background.",
    "Ludus Magnus": "The Ludus Magnus gladiator training school with an oval practice arena, gladiators sparring with wooden swords, barracks surrounding the arena",
    "Market": "A crowded Roman marketplace under canvas awnings, merchants displaying goods on stone counters, baskets of grain and amphorae of wine, the Forum visible behind",
    "Palace": "An imperial Roman palace throne room with purple-draped marble columns, a golden throne on a dais, mosaic floor depicting Roman victories",
    "Palisade": "A defensive wooden palisade of sharpened stakes encircling a Roman military camp at dusk, legionary sentries on a raised walkway",
    "Prison": "A grim Roman prison carved into rock beneath a public building, heavy iron doors, chains on the walls, a single torch providing light. There should be no fancy art.",
    "Quarry": "A vast Roman marble quarry carved into a hillside, blocks of white stone being extracted, ox carts carrying stone down a switchback road. There should be no fancy art.",
    "Road": "A perfectly straight Roman road stretching to the horizon, paved with fitted stones, mile markers along the side, legionaries marching in formation",
    "Sanctuary": "A sacred Roman sanctuary temple set in a mountainous landscape, white marble gleaming, priests in ceremonial robes, smoke rising from an altar",
    "School": "A Roman school with a teacher lecturing seated students in an open-air colonnade, wax tablets and styluses, a mosaic floor",
    "Scriptorium": "A Roman scriptorium with scholars seated at wooden desks copying scrolls by lamplight, shelves of papyrus rolls, an inkwell and reed pens in the foreground",
    "Senate": "The interior of the Roman Senate house, senators in white togas debating from tiered seats, marble floor, bronze doors ajar",
    "Sewer": "The vast underground tunnels of the Roman Cloaca Maxima sewer system, arched stone passages, a channel of flowing water, flickering torchlight. There should be no fancy art.",
    "Shrine": "A small roadside Roman shrine with a marble altar, offerings of fruit and wine, flickering oil lamps, laurel wreaths, a carved relief of household gods",
    "Stage": "A Roman theater stage with ornate multi-story facade of columns and niches, actors in masks performing, audience in tiered seats",
    "Stairway": "A grand marble stairway ascending to a Roman temple, with balustrades and carved reliefs, processional figures climbing, columns at the top",
    "Statue": "A massive bronze statue of a Roman emperor on horseback in a public forum",
    "Temple": "A majestic Roman temple with a full colonnade of Corinthian columns, triangular pediment with carved gods, priests ascending the broad steps",
    "Tower": "A Roman watchtower on a frontier hilltop, a signal fire burning at its top, a vast landscape stretching beyond, legionaries on guard",
    "Vat": "Large Roman concrete mixing vats with workers stirring volcanic ash and lime, a partially completed aqueduct rising in the background. There should be no fancy art. The people should standing outside the vats.",
    "Villa": "A luxurious Roman countryside villa with red-tiled roof, surrounded by gardens and a vineyard, a fountain in the courtyard, rolling hills behind",
    "Vomitorium": "A grand Roman vomitorium passageway in an amphitheater, crowds streaming through a massive arched tunnel, sunlight at the far end",
    "Wall": "A massive Roman defensive wall stretching across a green landscape, guard towers at intervals, misty hills beyond. It should be viewed straight on.",
}


def safe_name(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value or "card"


MODELS = {
    "2.5-flash": "gemini-2.5-flash-image",
    "3.1-flash": "gemini-3.1-flash-image-preview",
}
DEFAULT_MODEL = "2.5-flash"


def generate_image(client, card_name: str, prompt: str, output_path: Path, model: str, retries: int = 3):
    full_prompt = STYLE_PREFIX + prompt

    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(
                        aspectRatio="4:3",
                    ),
                ),
            )

            for part in response.candidates[0].content.parts:
                if part.inline_data:
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    # Resize to 690x540 for card art window
                    from io import BytesIO
                    from PIL import Image as PILImage
                    img = PILImage.open(BytesIO(part.inline_data.data))
                    img = img.resize((690, 540), PILImage.LANCZOS)
                    img.save(output_path, format="PNG")
                    print(f"  OK: {card_name} -> {output_path.name} (690x540)")
                    return True

            print(f"  WARN: {card_name} - no image in response (attempt {attempt + 1})")

        except Exception as e:
            print(f"  ERROR: {card_name} - {e} (attempt {attempt + 1})")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)

    return False


def main():
    parser = argparse.ArgumentParser(description="Generate flavor art for Glory to Rome cards.")
    parser.add_argument("--csv", default="cards.csv", help="Input CSV file.")
    parser.add_argument("--out", default="art", help="Output directory for art images.")
    parser.add_argument("--force", action="store_true", help="Regenerate even if image exists.")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between API calls.")
    parser.add_argument("--limit", type=int, default=0, help="Max number of images to generate (0 = all).")
    parser.add_argument("--cards", nargs="+", help="Only generate art for these card names.")
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, choices=list(MODELS.keys()),
        help=f"Model to use: {', '.join(f'{k} ({v})' for k, v in MODELS.items())} (default: {DEFAULT_MODEL})",
    )
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is required.", file=sys.stderr)
        sys.exit(1)

    model_id = MODELS[args.model]
    print(f"Using model: {args.model} ({model_id})")

    client = genai.Client(api_key=api_key)
    out_dir = Path(args.out) / args.model
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(args.csv, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("Name") or "").strip()]

    active_rows = [r for r in rows if (r.get("Active?") or "").strip().lower() == "yes"]

    if args.cards:
        card_set = {c.lower() for c in args.cards}
        active_rows = [r for r in active_rows if r["Name"].strip().lower() in card_set]

    print(f"Found {len(active_rows)} cards to process.")

    succeeded = 0
    failed = 0
    skipped = 0
    generated = 0

    for row in active_rows:
        name = row["Name"].strip()
        sname = safe_name(name)
        output_path = out_dir / f"{sname}.png"

        if output_path.exists() and not args.force:
            print(f"  SKIP: {name} (already exists)")
            skipped += 1
            continue

        prompt = PROMPT_MAP.get(name)
        if not prompt:
            prompt = f"A {name.lower()} in ancient Rome, Roman Empire architecture and setting"
            print(f"  NOTE: {name} - using auto-generated prompt")

        if generate_image(client, name, prompt, output_path, model=model_id):
            succeeded += 1
            generated += 1
        else:
            failed += 1
            generated += 1

        if args.limit > 0 and generated >= args.limit:
            print(f"  Reached --limit {args.limit}, stopping.")
            break

        if args.delay > 0:
            time.sleep(args.delay)

    print(f"\nDone: {succeeded} generated, {skipped} skipped, {failed} failed.")


if __name__ == "__main__":
    main()
