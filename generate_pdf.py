#!/usr/bin/env python3
"""Lay out Glory to Rome card images in a 3x3 grid on printable PDF pages."""

import argparse
import csv
import re
from math import ceil
from pathlib import Path

from fpdf import FPDF

# Standard poker card size in inches
CARD_W_IN = 2.5
CARD_H_IN = 3.5
COLS = 3
ROWS = 3
CARDS_PER_PAGE = COLS * ROWS

# Page sizes in inches
PAGE_SIZES = {
    "letter": (8.5, 11.0),
    "a4": (8.267, 11.692),  # 210mm x 297mm
}

CROP_MARK_LEN = 0.2  # inches (doubled from 0.1)


def safe_name(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value or "card"


def draw_crop_marks(pdf, x, y, w, h):
    """Draw crop marks at the four corners of a card."""
    pdf.set_draw_color(128, 128, 128)
    pdf.set_line_width(0.02)
    m = CROP_MARK_LEN
    corners = [
        (x, y, -m, 0, 0, -m),          # top-left
        (x + w, y, m, 0, 0, -m),        # top-right
        (x, y + h, -m, 0, 0, m),        # bottom-left
        (x + w, y + h, m, 0, 0, m),     # bottom-right
    ]
    for cx, cy, dx1, dy1, dx2, dy2 in corners:
        pdf.line(cx, cy, cx + dx1, cy + dy1)
        pdf.line(cx, cy, cx + dx2, cy + dy2)


def main():
    parser = argparse.ArgumentParser(description="Generate printable PDF with cards in a 3x3 grid.")
    parser.add_argument("--input", default="mpc_pack/fronts", help="Directory containing card PNGs.")
    parser.add_argument("--csv", default="cards.csv", help="CSV file to determine card order.")
    parser.add_argument("--output", default="glory_to_rome.pdf", help="Output PDF file.")
    parser.add_argument("--copies", type=int, default=1, help="Copies of each card to include.")
    parser.add_argument("--crop-marks", action="store_true", help="Draw crop marks around cards.")
    parser.add_argument("--page-size", choices=["letter", "a4"], default="letter", help="Page size.")
    args = parser.parse_args()

    page_w, page_h = PAGE_SIZES[args.page_size]

    # Center the 3x3 grid on the page
    left_margin = (page_w - COLS * CARD_W_IN) / 2
    top_margin = (page_h - ROWS * CARD_H_IN) / 2

    input_dir = Path(args.input)

    # Collect card images: use CSV order, pick the c1 copy for each card
    with open(args.csv, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("Name") or "").strip()]

    active_rows = [r for r in rows if (r.get("Active?") or "").strip().lower() == "yes"]

    # Sort by material type, then by cost
    TYPE_ORDER = {"Wood": 0, "Rubble": 1, "Brick": 2, "Concrete": 3, "Stone": 4, "Marble": 5}
    active_rows.sort(key=lambda r: (
        TYPE_ORDER.get((r.get("Type") or "").strip(), 99),
        int((r.get("Cost") or "0").strip()),
    ))

    # Build ordered list of image paths
    card_images = []
    for row in active_rows:
        sname = safe_name(row["Name"].strip())
        # Find matching file (c1 copy)
        matches = sorted(input_dir.glob(f"*_{sname}_c1.png"))
        if matches:
            img_path = matches[0]
        else:
            # Try any copy
            matches = sorted(input_dir.glob(f"*_{sname}_c*.png"))
            if matches:
                img_path = matches[0]
            else:
                print(f"WARNING: No image found for {row['Name'].strip()}, skipping.")
                continue

        for _ in range(args.copies):
            card_images.append(img_path)

    if not card_images:
        print("No card images found.")
        return

    num_pages = ceil(len(card_images) / CARDS_PER_PAGE)
    print(f"Laying out {len(card_images)} cards across {num_pages} pages.")

    pdf = FPDF(unit="in", format=(page_w, page_h))
    pdf.set_auto_page_break(auto=False)

    for page_idx in range(num_pages):
        pdf.add_page()
        start = page_idx * CARDS_PER_PAGE
        page_cards = card_images[start : start + CARDS_PER_PAGE]

        for i, img_path in enumerate(page_cards):
            col = i % COLS
            row = i // COLS
            x = left_margin + col * CARD_W_IN
            y = top_margin + row * CARD_H_IN

            pdf.image(str(img_path), x=x, y=y, w=CARD_W_IN, h=CARD_H_IN)

            if args.crop_marks:
                draw_crop_marks(pdf, x, y, CARD_W_IN, CARD_H_IN)

    pdf.output(args.output)
    print(f"PDF saved to {args.output}")


if __name__ == "__main__":
    main()
