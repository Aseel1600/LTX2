# RAXE Kids Coloring Product — SPORTS / Football

| Field | Value |
|---|---|
| Main Category | SPORTS (catalog 01, subcategory 1) |
| Subcategory | Football |
| Author | Assil_Muh |
| Brand | RAXE (typographic wordmark — no logo asset supplied) |
| Website | none configured → omitted, not invented |
| Page size | A4 Landscape, 297 × 210 mm |
| Deliverables | `01_COLORING_BOOK.pdf` (12 p) · `02_COLORING_REFERENCE.pdf` (1 p, 2×5) · `03_PRINT_GUIDE.pdf` (1 p) |

Specification source: <https://github.com/Aseel1600/Bicka-> (reference input only — this connected
repository is the implementation target, per the spec's PR rule).

## Layout

```
OUTPUT/SPORTS__Football/
├── PROMPTS.md                 the 14 generated image prompts (Master Prompt Generator output)
├── MANIFEST.txt               page manifest  (01 -> coloring_01 … 10 -> coloring_10)
├── 01_COLORING_BOOK.pdf       final PDFs (runtime outputs, git-ignored)
├── 02_COLORING_REFERENCE.pdf
├── 03_PRINT_GUIDE.pdf
├── tools/
│   ├── product_spec.py        metadata, immutable coloring template, 10 scenes, prompt builders
│   ├── build_product.py       assembles the three PDFs (reportlab) from source/
│   └── validate_product.py    quality gates (page counts, size, orientation, order, 2×5 grid)
├── source/                    generated artwork (PNG, git-ignored)
│   ├── coloring/coloring_01..10.png   black line art (prompts 02–11)
│   ├── colored_ref/colored_01..10.png coloured versions made by image-editing each coloring page
│   └── art/cover_art.png, closing_art.png
└── fonts/                     Fredoka One (OFL) display font + DejaVu Sans body font
```

## Validation status (final build)

`tools/validate_product.py` → **32/32 quality gates passed**: 3 PDFs open · 12 / 1 / 1 pages ·
every page A4 Landscape (841.89 × 595.28 pt) · no blank pages · cover / closing detected · coloring
pages 1–10 in order · no duplicate pages · one artwork per page · no art within 8 mm of the trim edge ·
coloring pages black-and-white only · reference sheet exactly 2 × 5, identical cells, no overlap, no
cropping, labelled 01–10 in reading order, every cell coloured · print guide covers A4 / Landscape /
100 % / one page per sheet / single-sided / assembly · manifest correct.

## Rebuild

```bash
cd OUTPUT/SPORTS__Football/tools
python3 product_spec.py            # regenerates ../PROMPTS.md
python3 build_product.py           # final build (needs all artwork)   → ../*.pdf
python3 build_product.py --draft   # placeholder build                → ../_draft/
python3 validate_product.py        # quality gates
```
