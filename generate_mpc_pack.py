#!/usr/bin/env python3
import argparse
import csv
import os
import re
import textwrap
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


# Colors from actionMaterialColors.csv: Color -> Action -> Material
# Border color is the action/material color; panel bg is a lighter tint.
TYPE_COLORS = {
    "Wood":     ("#2E7D32", "#E8F5E9"),   # Forest Green  — Craftsman
    "Brick":    ("#B71C1C", "#FFEBEE"),   # Brick Red     — Legionary
    "Concrete": ("#757575", "#F5F5F5"),   # Grey          — Architect
    "Stone":    ("#1565C0", "#E3F2FD"),   # Blue          — Merchant
    "Marble":   ("#1A0033", "#EDE7F6"),   # Dark Purple   — Patron
    "Rubble":   ("#F9A825", "#FFFDE7"),   # Yellow        — Laborer
}

# Material -> Action role mapping (from actionMaterialColors.csv)
TYPE_ACTIONS = {
    "Wood":     "Craftsman",
    "Brick":    "Legionary",
    "Concrete": "Architect",
    "Stone":    "Merchant",
    "Marble":   "Patron",
    "Rubble":   "Laborer",
}


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if bold:
        candidates += [
            "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
            "DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/Library/Fonts/Arial Bold.ttf",
        ]
    else:
        candidates += [
            "DejaVuSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
        ]
    for font_path in candidates:
        try:
            return ImageFont.truetype(font_path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def safe_name(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value or "card"


def wrapped_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int):
    words = text.split()
    if not words:
        return []
    lines = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        trial_width = draw.textbbox((0, 0), trial, font=font)[2]
        if trial_width <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def render_card(row: dict, width: int, height: int, art_dir: str | None = None) -> Image.Image:
    card_type = (row.get("Type") or "").strip()
    border_color, panel_bg = TYPE_COLORS.get(card_type, ("#546E7A", "#ECEFF1"))

    image = Image.new("RGB", (width, height), color="#FDFDFB")
    draw = ImageDraw.Draw(image)

    margin = int(width * 0.045)
    x0, y0 = margin, margin
    x1, y1 = width - margin, height - margin

    # Main card panel
    draw.rounded_rectangle((x0, y0, x1, y1), radius=24, fill=panel_bg, outline=border_color, width=8)

    # --- Zone 1: Title bar ---
    title_h = int(height * 0.08)
    draw.rounded_rectangle(
        (x0 + 8, y0 + 8, x1 - 8, y0 + title_h),
        radius=18, fill=border_color,
    )

    title_font = load_font(int(height * 0.038), bold=True)
    meta_font = load_font(int(height * 0.024), bold=False)
    body_font = load_font(int(height * 0.036), bold=False)

    name = (row.get("Name") or "").strip()
    cost = (row.get("Cost") or "").strip()
    power = (row.get("Power") or "").strip()
    action = TYPE_ACTIONS.get(card_type, "")

    draw.text((x0 + 20, y0 + 16), name, font=title_font, fill="#FFFFFF")
    draw.text((x1 - 20, y0 + 16), f"Cost {cost}", font=title_font, fill="#FFFFFF", anchor="ra")

    # --- Zone 2: Art window (4:3 aspect ratio, fitted to card width) ---
    art_top = y0 + title_h + 6
    art_left = x0 + 12
    art_right = x1 - 12
    art_width = art_right - art_left
    art_height = int(art_width * 3 / 4)  # 4:3 ratio
    art_bottom = art_top + art_height

    # Draw art border
    draw.rectangle((art_left - 2, art_top - 2, art_right + 2, art_bottom + 2), outline=border_color, width=3)

    art_loaded = False
    if art_dir:
        art_path = Path(art_dir) / f"{safe_name(name)}.png"
        if art_path.exists():
            try:
                art_img = Image.open(art_path).convert("RGB")
                # Center-crop and resize to fit art window
                src_w, src_h = art_img.size
                target_ratio = art_width / art_height
                src_ratio = src_w / src_h
                if src_ratio > target_ratio:
                    # Source is wider: crop sides
                    new_w = int(src_h * target_ratio)
                    offset = (src_w - new_w) // 2
                    art_img = art_img.crop((offset, 0, offset + new_w, src_h))
                else:
                    # Source is taller: crop top/bottom
                    new_h = int(src_w / target_ratio)
                    offset = (src_h - new_h) // 2
                    art_img = art_img.crop((0, offset, src_w, offset + new_h))
                art_img = art_img.resize((art_width, art_height), Image.LANCZOS)
                image.paste(art_img, (art_left, art_top))
                art_loaded = True
            except Exception:
                pass

    if not art_loaded:
        # Gradient placeholder
        for y in range(art_top, art_bottom):
            frac = (y - art_top) / max(art_height - 1, 1)
            r = int(int(border_color[1:3], 16) * (1 - frac * 0.3))
            g = int(int(border_color[3:5], 16) * (1 - frac * 0.3))
            b = int(int(border_color[5:7], 16) * (1 - frac * 0.3))
            draw.line([(art_left, y), (art_right, y)], fill=(r, g, b))
        placeholder_font = load_font(int(height * 0.03), bold=True)
        draw.text(
            ((art_left + art_right) // 2, (art_top + art_bottom) // 2),
            name, font=placeholder_font, fill="#FFFFFF88", anchor="mm",
        )

    # --- Zone 3: Type line ---
    type_y = art_bottom + 6
    type_h = int(height * 0.035)
    draw.rounded_rectangle(
        (x0 + 12, type_y, x1 - 12, type_y + type_h),
        radius=8, fill=border_color,
    )
    type_label = f"{card_type}  |  {action}" if action else card_type
    draw.text((x0 + 24, type_y + 4), type_label, font=meta_font, fill="#FFFFFF")

    # --- Zone 4: Text box ---
    body_x = x0 + 24
    body_y = type_y + type_h + 12
    body_width = (x1 - x0) - 48
    line_height = int(height * 0.034)

    # Auto-size: if text is long, try smaller font
    text_area_bottom = y1 - 20
    available_height = text_area_bottom - body_y
    current_body_font = body_font
    current_line_height = line_height

    lines = wrapped_lines(draw, power, current_body_font, body_width)
    total_text_height = len(lines) * current_line_height

    # Shrink font if text overflows
    if total_text_height > available_height:
        smaller_size = int(height * 0.030)
        current_body_font = load_font(smaller_size, bold=False)
        current_line_height = int(height * 0.035)
        lines = wrapped_lines(draw, power, current_body_font, body_width)

    for line in lines:
        draw.text((body_x, body_y), line, font=current_body_font, fill="#222222")
        body_y += current_line_height

    return image


def main():
    parser = argparse.ArgumentParser(description="Generate MPC-ready card images from CSV.")
    parser.add_argument("--csv", default="cards.csv", help="Input CSV file.")
    parser.add_argument("--out", default="mpc_pack/fronts", help="Output directory for card fronts.")
    parser.add_argument("--copies", type=int, default=4, help="Copies per row.")
    parser.add_argument("--width", type=int, default=750, help="Image width in pixels (750 = 2.5in @ 300 DPI).")
    parser.add_argument("--height", type=int, default=1050, help="Image height in pixels (1050 = 3.5in @ 300 DPI).")
    parser.add_argument("--zip", default="mpc_pack/fronts.zip", help="Zip output path.")
    parser.add_argument("--art-dir", default="art", help="Directory containing flavor art images.")
    parser.add_argument("--no-art", action="store_true", help="Disable art (text-only cards).")
    parser.add_argument("--include-inactive", action="store_true", help="Include inactive cards.")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(args.csv, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("Name") or "").strip()]

    if not args.include_inactive:
        rows = [r for r in rows if (r.get("Active?") or "").strip().lower() == "yes"]

    art_dir = None if args.no_art else args.art_dir

    idx = 1
    for row in rows:
        img = render_card(row, args.width, args.height, art_dir=art_dir)
        base_name = safe_name(row["Name"])
        for copy_num in range(1, args.copies + 1):
            filename = f"{idx:03d}_{base_name}_c{copy_num}.png"
            img.save(out_dir / filename, format="PNG", optimize=True, dpi=(300, 300))
            idx += 1

    zip_path = Path(args.zip)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(out_dir.glob("*.png")):
            zf.write(file_path, arcname=file_path.name)

    print(f"Generated {idx - 1} cards in {out_dir}")
    print(f"Zip archive: {zip_path}")


if __name__ == "__main__":
    main()
