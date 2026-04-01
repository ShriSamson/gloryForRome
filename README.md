# MPC Image Pack Generator

Generates numbered, print-ready card front images from a CSV and bundles them into a zip for upload to MakePlayingCards.

## Files

- `cards.csv`: source card list (downloaded from your Google Sheet)
- `generate_mpc_pack.py`: image renderer + zip packer
- `mpc_pack/fronts/`: generated PNG fronts
- `mpc_pack/fronts.zip`: upload-ready archive

## Generate

```bash
python3 generate_mpc_pack.py --csv cards.csv --copies 4 --out mpc_pack/fronts --zip mpc_pack/fronts.zip
```

Default size is `822x1122` (MPC-style poker card full-bleed canvas) and `4` copies per row.

## Useful options

- `--copies 3` to generate fewer copies
- `--width 744 --height 1039` to use non-bleed dimensions
- `--out <dir>` to change image output folder
- `--zip <file>` to change zip output file
