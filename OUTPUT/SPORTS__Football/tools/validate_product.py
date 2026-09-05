#!/usr/bin/env python3
"""Quality gates for the RAXE coloring product (AGENT_EXECUTION_SPEC.md, "Quality gates").

    python validate_product.py [product_dir]

Exits non-zero if any gate fails.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pymupdf

import product_spec as spec

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
A4_LANDSCAPE_PT = (841.89, 595.28)
TOL_PT = 1.0
MIN_INK_FRACTION = 0.002  # a page darker than this is not blank

EXPECTED = {
    "01_COLORING_BOOK.pdf": 12,
    "02_COLORING_REFERENCE.pdf": 1,
    "03_PRINT_GUIDE.pdf": 1,
}

results: list[tuple[bool, str]] = []


def gate(ok: bool, msg: str) -> None:
    results.append((ok, msg))
    print(("PASS " if ok else "FAIL ") + msg)


def page_gray(page: pymupdf.Page, dpi: int = 40) -> np.ndarray:
    pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
    return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)


def is_landscape_a4(page: pymupdf.Page) -> bool:
    w, h = page.rect.width, page.rect.height
    return abs(w - A4_LANDSCAPE_PT[0]) <= TOL_PT and abs(h - A4_LANDSCAPE_PT[1]) <= TOL_PT and page.rotation == 0


def main() -> int:
    docs: dict[str, pymupdf.Document] = {}
    # -- existence + openability
    for name in EXPECTED:
        path = ROOT / name
        exists = path.exists() and path.stat().st_size > 0
        gate(exists, f"{name} exists")
        if not exists:
            continue
        try:
            docs[name] = pymupdf.open(path)
            gate(True, f"{name} opens successfully")
        except Exception as exc:  # noqa: BLE001
            gate(False, f"{name} opens successfully ({exc})")
    gate(len(docs) == 3, "3 PDFs exist and open")

    # -- page counts, size, orientation, no blank pages
    for name, doc in docs.items():
        gate(doc.page_count == EXPECTED[name], f"{name} has exactly {EXPECTED[name]} page(s) (found {doc.page_count})")
        gate(all(is_landscape_a4(p) for p in doc), f"{name}: every page is A4 Landscape (841.89 × 595.28 pt)")
        blank = [i + 1 for i, p in enumerate(doc) if (page_gray(p) < 128).mean() < MIN_INK_FRACTION]
        gate(not blank, f"{name}: no blank pages" + (f" (blank: {blank})" if blank else ""))

    # -- coloring book order / duplicates / footer text
    book = docs.get("01_COLORING_BOOK.pdf")
    if book is not None and book.page_count == 12:
        cover_text = book[0].get_text()
        gate(spec.SUBCATEGORY.upper() in cover_text.upper() and spec.AUTHOR in cover_text and spec.BRAND in cover_text,
             "page 1 is the cover (subcategory, author and brand present)")
        order_ok = True
        for i in range(1, 11):
            text = book[i].get_text()
            title = spec.SCENES[i - 1][0]
            if f"Coloring page {i} of 10" not in text or title not in text:
                order_ok = False
                print(f"      page {i + 1}: expected footer for coloring page {i} '{title}', got: {text.strip()[:80]!r}")
        gate(order_ok, "pages 2–11 are coloring pages 1–10 in order (footer labels)")
        closing_text = book[11].get_text()
        gate("Thank you" in closing_text and spec.AUTHOR in closing_text, "page 12 is the closing page")
        # duplicate detection on downsampled raster of the artwork pages
        masks = []
        for i in range(1, 11):
            g = page_gray(book[i], dpi=30) < 128
            # dilate slightly so tiny raster differences do not matter
            d = g.copy()
            d[1:] |= g[:-1]; d[:-1] |= g[1:]; d[:, 1:] |= g[:, :-1]; d[:, :-1] |= g[:, 1:]
            masks.append(d)
        def iou(a, b):
            return (a & b).sum() / max((a | b).sum(), 1)
        dupes = [(a + 1, b + 1) for a in range(10) for b in range(a + 1, 10) if iou(masks[a], masks[b]) > 0.80]
        gate(not dupes, "no accidental duplicate coloring pages" + (f" (dupes: {dupes})" if dupes else ""))
        # one artwork per page: exactly one raster image placed per coloring page
        multi = [i + 1 for i in range(1, 11) if len(book[i].get_images(full=True)) != 1]
        gate(not multi, "each coloring page carries exactly one artwork image" + (f" (pages: {multi})" if multi else ""))
        # safe margins: ink of the coloring pages must stay >= 8 mm from every trim edge
        margin_px = int(8 / 25.4 * 40)  # 8 mm at 40 dpi
        bad_margin = []
        for i in range(1, 11):
            g = page_gray(book[i], dpi=40) < 128
            if g[:margin_px].any() or g[-margin_px:].any() or g[:, :margin_px].any() or g[:, -margin_px:].any():
                bad_margin.append(i + 1)
        gate(not bad_margin, "no art within 8 mm of the trim edge on coloring pages" + (f" (pages: {bad_margin})" if bad_margin else ""))
        # line-art pages must be black & white (no colour)
        colourful = []
        for i in range(1, 11):
            pix = book[i].get_pixmap(dpi=30, alpha=False)
            rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).astype(int)
            sat = (rgb.max(2) - rgb.min(2))
            if (sat > 40).mean() > 0.002:
                colourful.append(i + 1)
        gate(not colourful, "coloring pages are black-and-white only" + (f" (colour found on: {colourful})" if colourful else ""))

    # -- reference sheet: exactly 2 x 5 images in reading order
    ref = docs.get("02_COLORING_REFERENCE.pdf")
    if ref is not None and ref.page_count == 1:
        page = ref[0]
        infos = page.get_image_info(xrefs=True)
        rects = [pymupdf.Rect(i["bbox"]) for i in infos]
        gate(len(rects) == 10, f"reference sheet contains exactly 10 images (found {len(rects)})")
        if len(rects) == 10:
            # cluster into columns and rows by centres
            xs = sorted(r.x0 for r in rects)
            ys = sorted(r.y0 for r in rects)
            cols = len({round(x, 0) for x in xs})
            rows = len({round(y, 0) for y in ys})
            gate(cols == 2 and rows == 5, f"reference grid is exactly 2 columns × 5 rows (found {cols} × {rows})")
            widths = {round(r.width, 1) for r in rects}
            heights = {round(r.height, 1) for r in rects}
            gate(max(widths) - min(widths) < 1.5 and max(heights) - min(heights) < 1.5,
                 "reference cells have consistent dimensions")
            overlap = any(rects[a].intersects(rects[b]) for a in range(10) for b in range(a + 1, 10))
            gate(not overlap, "reference cells do not overlap")
            gate(all(r.x0 >= 0 and r.y0 >= 0 and r.x1 <= page.rect.width and r.y1 <= page.rect.height for r in rects),
                 "no reference image is cropped by the page")
            # order: reading order (row-major) must follow scene order -> check label text positions
            text_words = page.get_text("words")
            order_ok = True
            ordered = sorted(rects, key=lambda r: (round(r.y0), r.x0))
            for idx, r in enumerate(ordered, start=1):
                # the label sits to the right of the image, vertically centred
                label_zone = pymupdf.Rect(r.x1, r.y0, r.x1 + 200, r.y1)
                words = [w[4] for w in text_words if label_zone.intersects(pymupdf.Rect(w[:4]))]
                if f"{idx:02d}" not in words:
                    order_ok = False
                    print(f"      cell {idx}: label words {words[:6]}")
            gate(order_ok, "reference cells are labelled 01–10 in reading order")
            # colourfulness: every one of the ten cells must be a coloured illustration, not line art
            dpi = 60
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).astype(int)
            sat = (rgb.max(2) - rgb.min(2)) > 40
            k = dpi / 72.0
            per_cell = []
            for r in ordered:
                cell = sat[int(r.y0 * k):int(r.y1 * k), int(r.x0 * k):int(r.x1 * k)]
                per_cell.append(float(cell.mean()) if cell.size else 0.0)
            uncoloured = [i + 1 for i, f in enumerate(per_cell) if f < 0.25]
            gate(not uncoloured, "all 10 reference cells are coloured illustrations (min "
                 f"{min(per_cell):.0%} saturated pixels per cell)" + (f" (uncoloured: {uncoloured})" if uncoloured else ""))

    # -- print guide content
    guide = docs.get("03_PRINT_GUIDE.pdf")
    if guide is not None and guide.page_count == 1:
        t = " ".join(guide[0].get_text().split())
        needed = ["A4", "Landscape", "100%", "one PDF page per physical sheet", "single-sided", "staple"]
        missing = [n for n in needed if n.lower() not in t.lower()]
        gate(not missing, "print guide covers A4, Landscape, 100%, one page per sheet, single-sided, assembly"
             + (f" (missing: {missing})" if missing else ""))

    # -- manifest
    manifest = ROOT / "MANIFEST.txt"
    if manifest.exists():
        lines = [ln for ln in manifest.read_text().splitlines() if ln and not ln.startswith("#")]
        gate(lines == [f"{i:02d} -> coloring_{i:02d}" for i in range(1, 11)], "MANIFEST.txt maps 01–10 to coloring_01–10")
    else:
        gate(False, "MANIFEST.txt exists")

    failed = [m for ok, m in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} gates passed")
    if failed:
        print("FAILED:\n  - " + "\n  - ".join(failed))
        return 1
    print("ALL QUALITY GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
