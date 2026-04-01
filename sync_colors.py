#!/usr/bin/env python3
"""Re-apply cell fill colors in actionMaterialColors.xlsx based on the Hex column values."""

import openpyxl
from openpyxl.styles import PatternFill, Font

XLSX_PATH = "actionMaterialColors.xlsx"

wb = openpyxl.load_workbook(XLSX_PATH)
ws = wb.active

# Find the Hex column index
headers = [str(cell.value or "").strip() for cell in ws[1]]
hex_col = headers.index("Hex") + 1  # 1-based

for row in ws.iter_rows(min_row=2):
    hex_cell = row[hex_col - 1]
    hex_val = str(hex_cell.value or "").strip()
    if not hex_val.startswith("#") or len(hex_val) != 7:
        continue
    fill_color = hex_val.lstrip("#")
    hex_cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
    r, g, b = int(fill_color[:2], 16), int(fill_color[2:4], 16), int(fill_color[4:6], 16)
    brightness = (r * 299 + g * 587 + b * 114) / 1000
    hex_cell.font = Font(color="FFFFFF" if brightness < 128 else "000000")
    print(f"  {hex_val} -> row {hex_cell.row}")

wb.save(XLSX_PATH)
print(f"Updated {XLSX_PATH}")
