# Glory to Rome — Card Generator

Generate print-ready playing cards for a modified [Glory to Rome](https://boardgamegeek.com/boardgame/19857/glory-to-rome) board game. The pipeline produces AI-generated Roman-themed flavor art, renders full card images with text and layout, and assembles them into printable PDFs or MakePlayingCards-ready zip archives.

## Pipeline

```
cards.csv ──► generate_art.py ──► generate_mpc_pack.py ──► generate_pdf.py
                 (Gemini API)        (card PNGs)              (printable PDF)
```

1. **`generate_art.py`** — Generates flavor art for each card using the Google Gemini image API
2. **`generate_mpc_pack.py`** — Renders card PNGs combining art, title, cost, type/action line, and power text
3. **`generate_pdf.py`** — Lays out cards in a 3x3 grid on printable US Letter or A4 pages

## Setup

```bash
pip install -r requirements.txt
```

Create a `.env` file with your Gemini API key:

```
GEMINI_API_KEY=your_key_here
```

## Usage

### 1. Generate art

```bash
# Generate all card art (uses Gemini 2.5 Flash by default)
python3 generate_art.py

# Generate art for specific cards
python3 generate_art.py --cards "Colosseum" "Temple" "Garden"

# Use a different model
python3 generate_art.py --model 3.1-flash

# Limit number of images (useful for testing)
python3 generate_art.py --limit 5
```

### 2. Render cards

```bash
# Render all cards (4 copies each for a full deck)
python3 generate_mpc_pack.py --art-dir art/2.5-flash

# Render single copies for review
python3 generate_mpc_pack.py --copies 1 --art-dir art/2.5-flash

# Render without art (text-only cards)
python3 generate_mpc_pack.py --no-art
```

### 3. Generate printable PDF

```bash
# Default: US Letter, sorted by material type then cost
python3 generate_pdf.py

# With crop marks for cutting
python3 generate_pdf.py --crop-marks

# A4 paper size
python3 generate_pdf.py --page-size a4

# Multiple copies of each card
python3 generate_pdf.py --copies 4
```

## Card Data

- **`cards.csv`** — Card definitions (name, type, cost, power text, active status)
- **`actionMaterialColors.xlsx`** — Color mappings for each material type (hex colors for borders and light fills)
- **`actionMaterialColors.csv`** — Flat CSV version of color mappings

### Card Types

| Material | Color | Action | Count |
|----------|-------|--------|-------|
| Wood | Green | Craftsman | 8 |
| Rubble | Yellow | Laborer | 10 |
| Brick | Red | Legionary | 8 |
| Concrete | Grey | Architect | 8 |
| Stone | Blue | Merchant | 8 |
| Marble | Purple | Patron | 8 |

48 active cards total (2 inactive: Tribunal, Bandit).

## Card Dimensions

- **Card size:** 2.5" x 3.5" (standard poker) at 300 DPI = 750 x 1050 px
- **Art window:** 4:3 aspect ratio, fitted to card width
- **PDF layout:** 3x3 grid, centered on page

## Utilities

- **`sync_colors.py`** — Re-applies cell fill colors in `actionMaterialColors.xlsx` based on Hex column values (run after editing colors)

## Project Structure

```
├── cards.csv                      # Card definitions
├── actionMaterialColors.xlsx      # Color/action mappings (with cell colors)
├── actionMaterialColors.csv       # Flat CSV color mappings
├── generate_art.py                # Step 1: AI art generation
├── generate_mpc_pack.py           # Step 2: Card image rendering
├── generate_pdf.py                # Step 3: PDF assembly
├── sync_colors.py                 # Utility: sync Excel cell colors
├── requirements.txt               # Python dependencies
├── CLAUDE.md                      # AI assistant project notes
└── .env                           # Gemini API key (gitignored)
```
