#!/usr/bin/env python3
import argparse
import csv
import os
import re
import textwrap
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


DEFAULT_BORDER = "#546E7A"


def _load_action_colors(xlsx_path: str = "actionMaterialColors.xlsx"):
    """Load TYPE_COLORS, TYPE_COLORS_LIGHT, and TYPE_ACTIONS from the Excel file."""
    colors = {}
    colors_light = {}
    actions = {}
    try:
        import openpyxl
        wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return colors, colors_light, actions
        headers = [str(h or "").strip() for h in rows[0]]
        for row in rows[1:]:
            data = dict(zip(headers, row))
            material = str(data.get("Material") or "").strip()
            action = str(data.get("Action") or "").strip()
            hex_color = str(data.get("Hex") or "").strip()
            hex_light = str(data.get("Hex Light") or "").strip()
            if not material:
                continue
            colors[material] = hex_color or DEFAULT_BORDER
            colors_light[material] = hex_light or hex_color or DEFAULT_BORDER
            actions[material] = action
        wb.close()
    except FileNotFoundError:
        pass
    return colors, colors_light, actions


TYPE_COLORS, TYPE_COLORS_LIGHT, TYPE_ACTIONS = _load_action_colors()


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
    all_lines = []
    # Respect explicit newlines in the text, then wrap each paragraph
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            continue
        current = words[0]
        for word in words[1:]:
            trial = f"{current} {word}"
            trial_width = draw.textbbox((0, 0), trial, font=font)[2]
            if trial_width <= max_width:
                current = trial
            else:
                all_lines.append(current)
                current = word
        all_lines.append(current)
    return all_lines


def draw_outlined_text(draw, xy, text, font, fill, outline_fill, outline_width=2, **kwargs):
    """Draw text with a colored outline/stroke for contrast."""
    x, y = xy
    for dx in range(-outline_width, outline_width + 1):
        for dy in range(-outline_width, outline_width + 1):
            if dx == 0 and dy == 0:
                continue
            draw.text((x + dx, y + dy), text, font=font, fill=outline_fill, **kwargs)
    draw.text((x, y), text, font=font, fill=fill, **kwargs)


def render_card(row: dict, width: int, height: int, art_dir: str | None = None) -> Image.Image:
    card_type = (row.get("Type") or "").strip()
    border_color = TYPE_COLORS.get(card_type, DEFAULT_BORDER)
    light_color = TYPE_COLORS_LIGHT.get(card_type, border_color)

    image = Image.new("RGB", (width, height), color="#FDFDFB")
    draw = ImageDraw.Draw(image)

    margin = int(width * 0.045)
    x0, y0 = margin, margin
    x1, y1 = width - margin, height - margin

    # Main card panel — off-white background for consistent readability
    bw = 8  # border width used everywhere
    draw.rounded_rectangle((x0, y0, x1, y1), radius=24, fill="#FDFDFB", outline=border_color, width=bw)

    # Consistent inner edges — all zones share the same left/right and stack flush vertically
    ix0 = x0 + bw // 2  # inner left edge (just inside card border)
    ix1 = x1 - bw // 2  # inner right edge

    # --- Zone 1: Title bar (rounded top corners to match card border) ---
    corner_r = 20  # slightly less than card radius (24) to fit inside
    title_h = int(height * 0.08)
    title_top = y0 + bw // 2
    title_bottom = title_top + title_h
    draw.rounded_rectangle(
        (ix0, title_top, ix1, title_bottom),
        radius=corner_r, fill=light_color, outline=border_color, width=bw,
        corners=(True, True, False, False),  # round top-left, top-right only
    )

    title_font = load_font(int(height * 0.0475), bold=True)  # 25% larger than original
    meta_font = load_font(int(height * 0.0475), bold=True)  # same size as title
    body_font = load_font(int(height * 0.045), bold=False)   # 25% larger than original
    stat_font = load_font(int(height * 0.063), bold=False)  # 75% larger for stat bonus cards

    name = (row.get("Name") or "").strip()
    cost = int((row.get("Cost") or "0").strip())
    power = (row.get("Power") or "").strip()
    action = TYPE_ACTIONS.get(card_type, "")

    # Title text (left-aligned, black)
    title_text_y = title_top + (title_h - int(height * 0.0475)) // 2
    draw.text((ix0 + 16, title_text_y), name, font=title_font, fill="#000000")

    # Cost circles (right-aligned, white filled circles)
    circle_r = int(height * 0.018)
    circle_spacing = int(circle_r * 2.6)
    circle_y = title_top + title_h // 2
    for i in range(cost):
        cx = (ix1 - 16) - circle_r - i * circle_spacing
        draw.ellipse(
            (cx - circle_r, circle_y - circle_r, cx + circle_r, circle_y + circle_r),
            fill="#FFFFFF", outline="#00000066", width=2,
        )

    # --- Zone 2: Art window (4:3, flush below title bar) ---
    art_top = title_bottom
    art_left = ix0
    art_right = ix1
    art_width = art_right - art_left
    art_height = int(art_width * 3 / 4)  # 4:3 ratio
    art_bottom = art_top + art_height

    # Draw art border (flush with adjacent zones)
    draw.rectangle((art_left, art_top, art_right, art_bottom), outline=border_color, width=bw)

    art_loaded = False
    if art_dir:
        art_path = Path(art_dir) / f"{safe_name(name)}.png"
        if art_path.exists():
            try:
                art_img = Image.open(art_path).convert("RGB")
                # Center-crop and resize to fit art window (inside the border)
                inner_w = art_width - bw * 2
                inner_h = art_height - bw * 2
                src_w, src_h = art_img.size
                target_ratio = inner_w / inner_h
                src_ratio = src_w / src_h
                if src_ratio > target_ratio:
                    new_w = int(src_h * target_ratio)
                    offset = (src_w - new_w) // 2
                    art_img = art_img.crop((offset, 0, offset + new_w, src_h))
                else:
                    new_h = int(src_w / target_ratio)
                    offset = (src_h - new_h) // 2
                    art_img = art_img.crop((0, offset, src_w, offset + new_h))
                art_img = art_img.resize((inner_w, inner_h), Image.LANCZOS)
                image.paste(art_img, (art_left + bw, art_top + bw))
                art_loaded = True
            except Exception:
                pass

    if not art_loaded:
        # Gradient placeholder
        for y in range(art_top + bw, art_bottom - bw):
            frac = (y - art_top) / max(art_height - 1, 1)
            r = int(int(border_color[1:3], 16) * (1 - frac * 0.3))
            g = int(int(border_color[3:5], 16) * (1 - frac * 0.3))
            b = int(int(border_color[5:7], 16) * (1 - frac * 0.3))
            draw.line([(art_left + bw, y), (art_right - bw, y)], fill=(r, g, b))
        placeholder_font = load_font(int(height * 0.03), bold=True)
        draw.text(
            ((art_left + art_right) // 2, (art_top + art_bottom) // 2),
            name, font=placeholder_font, fill="#FFFFFF88", anchor="mm",
        )

    # --- Zone 3: Type line (flush below art) ---
    type_y = art_bottom
    type_h = int(height * 0.07)
    draw.rectangle(
        (ix0, type_y, ix1, type_y + type_h),
        fill=light_color, outline=border_color, width=bw,
    )
    type_label = f"{card_type}  |  {action}" if action else card_type
    type_text_y = type_y + (type_h - int(height * 0.0475)) // 2
    draw.text((ix0 + 16, type_text_y), type_label, font=meta_font, fill="#000000")

    # --- Zone 4: Text box (flush below type line, flush to bottom) ---
    text_box_x0 = ix0
    text_box_y0 = type_y + type_h
    text_box_x1 = ix1
    text_box_y1 = y1 - bw // 2
    draw.rounded_rectangle(
        (text_box_x0, text_box_y0, text_box_x1, text_box_y1),
        radius=corner_r, fill="#FDFDFB", outline=border_color, width=bw,
        corners=(False, False, True, True),  # round bottom-left, bottom-right only
    )

    body_x = text_box_x0 + 14
    body_y = text_box_y0 + 10
    body_width = (text_box_x1 - text_box_x0) - 28
    line_height = int(height * 0.048)
    text_area_bottom = text_box_y1 - 10
    available_height = text_area_bottom - body_y

    # Stat bonus cards (text starts with "+") get 75% larger font
    # Exceptions: Insula (multi-line), Refresh Hand Size cards (Cross, Shrine, Temple) use standard font
    STAT_FONT_EXCLUDE = {"Insula", "Cross", "Shrine", "Temple"}
    is_stat_bonus = power.startswith("+") and name not in STAT_FONT_EXCLUDE
    if is_stat_bonus:
        current_body_font = stat_font
        current_line_height = int(height * 0.068)
    else:
        current_body_font = body_font
        current_line_height = line_height

    lines = wrapped_lines(draw, power, current_body_font, body_width)
    total_text_height = len(lines) * current_line_height

    # Shrink font if text overflows
    if total_text_height > available_height:
        smaller_size = int(height * 0.038)
        current_body_font = load_font(smaller_size, bold=False)
        current_line_height = int(height * 0.042)
        lines = wrapped_lines(draw, power, current_body_font, body_width)
        total_text_height = len(lines) * current_line_height

    # Vertically and horizontally center short-text cards
    CENTER_CARDS = {"Cross", "Statue", "Shrine", "Villa", "Colosseum", "Temple", "Garden"}
    if name in CENTER_CARDS and total_text_height < available_height:
        body_y += (available_height - total_text_height) // 2

    for line in lines:
        if name in CENTER_CARDS:
            # Horizontally center
            line_w = draw.textbbox((0, 0), line, font=current_body_font)[2]
            line_x = body_x + (body_width - line_w) // 2
            draw.text((line_x, body_y), line, font=current_body_font, fill="#222222")
        else:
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
