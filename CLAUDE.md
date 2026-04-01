# Glory to Rome - Card Game

## Key Facts
- There are **48 active cards** in `cards.csv` (2 inactive: Tribunal, Bandit)
- `PROMPT_MAP` in `generate_art.py` must have exactly **48 entries** — one per active card
- 6 card types: Wood (8), Brick (8), Concrete (8), Stone (8), Marble (8), Rubble (10)
- Cost distribution: Cost 1 (18), Cost 2 (16), Cost 3 (16) — but only among the 48 active

## Pipeline
1. `generate_art.py` — generates flavor art via Gemini API (output: `art/<model>/`)
2. `generate_mpc_pack.py` — renders card PNGs with art + text (output: `mpc_pack/fronts/`)
3. `generate_pdf.py` — lays out cards in 3x3 grids on printable PDF pages

## Environment
- `GEMINI_API_KEY` stored in `.env` (gitignored)
- Dependencies: `pillow`, `google-genai`, `fpdf2`
