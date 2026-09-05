#!/usr/bin/env python3
"""Assemble the three RAXE coloring-product PDFs for SPORTS / Football.

    python build_product.py            # final build -> OUTPUT/SPORTS__Football/*.pdf
    python build_product.py --draft    # placeholder build -> OUTPUT/SPORTS__Football/_draft/

Inputs (relative to the product folder):
    source/coloring/coloring_01.png .. coloring_10.png   black line art, prompts 02-11
    source/colored_ref/colored_01.png .. colored_10.png  coloured versions (prompt 14)
    source/art/cover_art.png                              cover illustration (prompt 01)
    source/art/closing_art.png                            closing illustration (prompt 12)

Outputs:
    01_COLORING_BOOK.pdf     12 pages  A4 Landscape  (cover + 10 coloring pages + closing)
    02_COLORING_REFERENCE.pdf 1 page   A4 Landscape  (2 columns x 5 rows)
    03_PRINT_GUIDE.pdf        1 page   A4 Landscape
    MANIFEST.txt              machine-readable page manifest
"""
from __future__ import annotations

import argparse
import io
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from reportlab.lib.colors import Color, HexColor, black, white
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

import product_spec as spec

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "source"
FONT_DIR = ROOT / "fonts"
PAGE_W, PAGE_H = landscape(A4)  # 841.89 x 595.28 pt = 297 x 210 mm

# ---------------------------------------------------------------- palette
GREEN = HexColor("#2E9E4F")
GREEN_DARK = HexColor("#1B6E35")
GREEN_LIGHT = HexColor("#6CCB7B")
SKY = HexColor("#8FD3F4")
SKY_LIGHT = HexColor("#EAF8FF")
ORANGE = HexColor("#FF8A3D")
YELLOW = HexColor("#FFD23F")
RED = HexColor("#E5484D")
NAVY = HexColor("#1F2A44")
INK = HexColor("#222222")
GRAY = HexColor("#6B7280")
GRAY_LIGHT = HexColor("#DDE3EA")
PANEL = Color(1, 1, 1, alpha=0.93)

# ---------------------------------------------------------------- layout constants
# Coloring pages: binding-safe inner (left) margin, generous margins everywhere.
ART_LEFT, ART_RIGHT, ART_TOP, ART_BOTTOM = 18 * mm, 14 * mm, 12 * mm, 16 * mm
FRAME_RADIUS = 4 * mm
FOOTER_BASELINE = 8 * mm
LINEART_TARGET_WIDTH_PX = 3040  # ~ 300 dpi at the placed width
REF_COLS, REF_ROWS = 2, 5


# ---------------------------------------------------------------- fonts
def register_fonts() -> dict[str, str]:
    fonts: dict[str, str] = {}
    fredoka = FONT_DIR / "FredokaOne-Regular.ttf"
    if fredoka.exists():
        pdfmetrics.registerFont(TTFont("Display", str(fredoka)))
        fonts["display"] = "Display"
    else:
        fonts["display"] = "Helvetica-Bold"
    for d in (FONT_DIR, Path("/usr/share/fonts/truetype/dejavu")):
        if (d / "DejaVuSans.ttf").exists() and (d / "DejaVuSans-Bold.ttf").exists():
            pdfmetrics.registerFont(TTFont("Body", str(d / "DejaVuSans.ttf")))
            pdfmetrics.registerFont(TTFont("BodyBold", str(d / "DejaVuSans-Bold.ttf")))
            fonts["body"], fonts["bold"] = "Body", "BodyBold"
            break
    else:
        fonts["body"], fonts["bold"] = "Helvetica", "Helvetica-Bold"
    return fonts


F = register_fonts()


# ---------------------------------------------------------------- image helpers
def prepare_lineart(path: Path) -> Image.Image:
    """Upscale to print resolution and normalise to crisp black-on-white."""
    im = Image.open(path).convert("L")
    scale = LINEART_TARGET_WIDTH_PX / im.width
    im = im.resize((LINEART_TARGET_WIDTH_PX, round(im.height * scale)), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32)
    lo, hi = 70.0, 190.0  # everything lighter than `hi` -> paper white, darker than `lo` -> ink
    a = np.clip((a - lo) / (hi - lo), 0.0, 1.0) * 255.0
    return Image.fromarray(a.astype(np.uint8), "L")


def load_rgb(path: Path, max_width: int | None = None) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if max_width and im.width > max_width:
        im = im.resize((max_width, round(im.height * max_width / im.width)), Image.LANCZOS)
    return im


A4_RATIO = 297 / 210


def normalise_reference(path: Path, max_width: int = 1100, pad_frac: float = 0.02) -> Image.Image:
    """Trim near-white borders, then letterbox onto a white A4-landscape canvas.

    The image-edited coloured versions come back in slightly different aspect ratios;
    this guarantees ten identical, uncropped cells on the reference sheet.
    """
    im = load_rgb(path)
    g = np.asarray(im.convert("L"))
    ink = g < 235
    rows, cols = np.where(ink.any(axis=1))[0], np.where(ink.any(axis=0))[0]
    if len(rows) and len(cols):
        pad = int(max(im.size) * pad_frac)
        box = (max(cols[0] - pad, 0), max(rows[0] - pad, 0),
               min(cols[-1] + pad + 1, im.width), min(rows[-1] + pad + 1, im.height))
        im = im.crop(box)
    if im.width / im.height >= A4_RATIO:
        cw, ch = im.width, round(im.width / A4_RATIO)
    else:
        cw, ch = round(im.height * A4_RATIO), im.height
    canvas_im = Image.new("RGB", (cw, ch), "white")
    canvas_im.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
    if canvas_im.width > max_width:
        canvas_im = canvas_im.resize((max_width, round(max_width / A4_RATIO)), Image.LANCZOS)
    return canvas_im


def jpeg_reader(im: Image.Image, quality: int = 92) -> ImageReader:
    """Embed RGB artwork as a JPEG stream (DCT) instead of raw Flate — much smaller PDFs.

    Line art is NOT routed through here: it stays lossless 8-bit grey so edges remain crisp.
    """
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True, subsampling=0)
    buf.seek(0)
    return ImageReader(buf)


def fit(iw: float, ih: float, bw: float, bh: float) -> tuple[float, float]:
    s = min(bw / iw, bh / ih)
    return iw * s, ih * s


def draw_image_cover(c: canvas.Canvas, im: Image.Image, x: float, y: float, w: float, h: float,
                     radius: float = 0.0) -> None:
    """Scale the image to fully cover the box (centre crop) inside an optional rounded clip."""
    s = max(w / im.width, h / im.height)
    dw, dh = im.width * s, im.height * s
    c.saveState()
    p = c.beginPath()
    if radius:
        p.roundRect(x, y, w, h, radius)
    else:
        p.rect(x, y, w, h)
    c.clipPath(p, stroke=0, fill=0)
    c.drawImage(jpeg_reader(im), x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)
    c.restoreState()


def draw_image_fit(c: canvas.Canvas, im: Image.Image, x: float, y: float, w: float, h: float,
                   radius: float = 0.0) -> tuple[float, float, float, float]:
    dw, dh = fit(im.width, im.height, w, h)
    ix, iy = x + (w - dw) / 2, y + (h - dh) / 2
    c.saveState()
    if radius:
        p = c.beginPath()
        p.roundRect(ix, iy, dw, dh, radius)
        c.clipPath(p, stroke=0, fill=0)
    c.drawImage(ImageReader(im), ix, iy, dw, dh)
    c.restoreState()
    return ix, iy, dw, dh


# ---------------------------------------------------------------- vector art helpers
def draw_ball(c: canvas.Canvas, cx: float, cy: float, r: float) -> None:
    c.saveState()
    p = c.beginPath()
    p.circle(cx, cy, r)
    c.clipPath(p, stroke=0, fill=0)
    c.setFillColor(white)
    c.circle(cx, cy, r, stroke=0, fill=1)
    c.setFillColor(INK)

    def pentagon(px: float, py: float, pr: float, rot: float) -> None:
        path = c.beginPath()
        for k in range(5):
            ang = rot + k * 2 * math.pi / 5
            vx, vy = px + pr * math.cos(ang), py + pr * math.sin(ang)
            (path.moveTo if k == 0 else path.lineTo)(vx, vy)
        path.close()
        c.drawPath(path, stroke=0, fill=1)

    pentagon(cx, cy, r * 0.34, math.pi / 2)
    c.setStrokeColor(INK)
    c.setLineWidth(max(0.8, r * 0.05))
    for k in range(5):
        ang = math.pi / 2 + k * 2 * math.pi / 5
        x0, y0 = cx + r * 0.34 * math.cos(ang), cy + r * 0.34 * math.sin(ang)
        x1, y1 = cx + r * 0.72 * math.cos(ang), cy + r * 0.72 * math.sin(ang)
        c.line(x0, y0, x1, y1)
        pentagon(cx + r * 1.02 * math.cos(ang), cy + r * 1.02 * math.sin(ang), r * 0.34, ang + math.pi)
    c.restoreState()
    c.setStrokeColor(INK)
    c.setLineWidth(max(1.0, r * 0.06))
    c.circle(cx, cy, r, stroke=1, fill=0)


def draw_cloud(c: canvas.Canvas, x: float, y: float, s: float) -> None:
    c.setFillColor(white)
    for dx, dy, r in ((0, 0, 1.0), (0.9, 0.2, 0.8), (-0.9, 0.15, 0.75), (0.3, 0.6, 0.7), (-0.35, 0.55, 0.65)):
        c.circle(x + dx * s, y + dy * s, r * s, stroke=0, fill=1)
    c.rect(x - 1.3 * s, y - 0.9 * s, 2.7 * s, 0.9 * s, stroke=0, fill=1)


def draw_vector_backdrop(c: canvas.Canvas, confetti: bool = False) -> None:
    """Clean vector fallback used when no generated illustration is available."""
    c.saveState()
    p = c.beginPath()
    p.rect(0, 0, PAGE_W, PAGE_H)
    c.clipPath(p, stroke=0, fill=0)
    c.linearGradient(0, PAGE_H, 0, PAGE_H * 0.35, (SKY, SKY_LIGHT), extend=True)
    c.restoreState()
    c.setFillColor(YELLOW)
    c.circle(PAGE_W - 48 * mm, PAGE_H - 42 * mm, 15 * mm, stroke=0, fill=1)
    draw_cloud(c, 60 * mm, PAGE_H - 45 * mm, 7 * mm)
    draw_cloud(c, 215 * mm, PAGE_H - 70 * mm, 5 * mm)
    horizon = 78 * mm
    c.setFillColor(GREEN)
    c.rect(0, 0, PAGE_W, horizon, stroke=0, fill=1)
    c.setFillColor(Color(1, 1, 1, alpha=0.10))
    stripes = 10
    for i in range(0, stripes, 2):
        c.rect(i * PAGE_W / stripes, 0, PAGE_W / stripes, horizon, stroke=0, fill=1)
    c.setStrokeColor(white)
    c.setLineWidth(2.4)
    c.line(PAGE_W / 2, 0, PAGE_W / 2, horizon)
    c.ellipse(PAGE_W / 2 - 62 * mm, 14 * mm, PAGE_W / 2 + 62 * mm, 52 * mm)
    c.line(0, horizon - 1, PAGE_W, horizon - 1)
    # goal on the right
    gx, gy, gw, gh = PAGE_W - 92 * mm, horizon - 14 * mm, 66 * mm, 30 * mm
    c.setLineWidth(1.0)
    c.setStrokeColor(Color(1, 1, 1, alpha=0.75))
    for i in range(1, 9):
        c.line(gx + gw * i / 9, gy, gx + gw * i / 9, gy + gh)
    for j in range(1, 5):
        c.line(gx, gy + gh * j / 5, gx + gw, gy + gh * j / 5)
    c.setStrokeColor(white)
    c.setLineWidth(4)
    c.line(gx, gy, gx, gy + gh)
    c.line(gx + gw, gy, gx + gw, gy + gh)
    c.line(gx, gy + gh, gx + gw, gy + gh)
    draw_ball(c, 62 * mm, 30 * mm, 17 * mm)
    if confetti:
        rng = np.random.default_rng(7)
        cols = [ORANGE, YELLOW, RED, SKY, GREEN_LIGHT, NAVY]
        for _ in range(90):
            x, y = rng.uniform(0, PAGE_W), rng.uniform(horizon, PAGE_H)
            c.setFillColor(cols[int(rng.integers(len(cols)))])
            c.saveState()
            c.translate(x, y)
            c.rotate(float(rng.uniform(0, 180)))
            c.rect(-3, -1.5, 6, 3, stroke=0, fill=1)
            c.restoreState()


def draw_badge(c: canvas.Canvas, x: float, y: float, w: float = 30 * mm, h: float = 12 * mm,
               text: str = spec.BRAND, size: float = 18) -> None:
    c.setFillColor(NAVY)
    c.roundRect(x, y, w, h, 3 * mm, stroke=0, fill=1)
    c.setFillColor(YELLOW)
    c.circle(x + 5.5 * mm, y + h / 2, 2.2 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont(F["display"], size)
    c.drawCentredString(x + w / 2 + 3 * mm, y + h / 2 - size * 0.36, text)


def draw_star(c: canvas.Canvas, cx: float, cy: float, r: float) -> None:
    p = c.beginPath()
    for k in range(10):
        ang = math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        (p.moveTo if k == 0 else p.lineTo)(cx + rr * math.cos(ang), cy + rr * math.sin(ang))
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def draw_outlined_text(c: canvas.Canvas, x: float, y: float, text: str, font: str, size: float,
                       fill, stroke=white, stroke_w: float = 3.0, align: str = "center") -> None:
    """Text with a soft white halo so it stays legible over illustration."""
    w = pdfmetrics.stringWidth(text, font, size)
    x0 = {"center": x - w / 2, "left": x, "right": x - w}[align]
    c.saveState()
    c.setLineJoin(1)
    c.setLineWidth(stroke_w)
    c.setStrokeColor(stroke)
    c.setFillColor(stroke)
    t = c.beginText(x0, y)
    t.setFont(font, size)
    t.setTextRenderMode(2)  # fill + stroke -> halo
    t.textOut(text)
    c.drawText(t)
    c.setFillColor(fill)
    t = c.beginText(x0, y)
    t.setFont(font, size)
    t.setTextRenderMode(0)
    t.textOut(text)
    c.drawText(t)
    c.restoreState()


def set_metadata(c: canvas.Canvas, title: str) -> None:
    c.setTitle(title)
    c.setAuthor(spec.AUTHOR)
    c.setSubject(f"{spec.BRAND} kids coloring product — {spec.MAIN_CATEGORY} / {spec.SUBCATEGORY}")
    c.setCreator(f"{spec.BRAND} coloring product pipeline")


# ---------------------------------------------------------------- pages
def draw_cover(c: canvas.Canvas, art: Path | None) -> None:
    if art:
        draw_image_cover(c, load_rgb(art), 0, 0, PAGE_W, PAGE_H)
    else:
        draw_vector_backdrop(c)
    top = PAGE_H - 14 * mm
    # brand badge (top-left) and author credit (top-right) — both inside the safe area
    draw_badge(c, 14 * mm, top - 12 * mm)
    label = f"By {spec.AUTHOR}"
    lw = pdfmetrics.stringWidth(label, F["bold"], 13) + 14 * mm
    c.setFillColor(PANEL)
    c.roundRect(PAGE_W - 14 * mm - lw, top - 11 * mm, lw, 11 * mm, 5.5 * mm, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.setFont(F["bold"], 13)
    c.drawCentredString(PAGE_W - 14 * mm - lw / 2, top - 7.4 * mm, label)
    # kicker pill: main category
    kicker = spec.MAIN_CATEGORY.upper()
    c.saveState()
    c.setFont(F["display"], 14)
    kw = pdfmetrics.stringWidth(kicker, F["display"], 14) + 3.5 * (len(kicker) - 1)
    px, py, pw, ph = PAGE_W / 2 - kw / 2 - 6 * mm, top - 11 * mm, kw + 12 * mm, 10 * mm
    c.setFillColor(GREEN_DARK)
    c.roundRect(px, py, pw, ph, 5 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    t = c.beginText()
    t.setFont(F["display"], 14)
    t.setCharSpace(3.5)
    t.setTextOrigin(PAGE_W / 2 - kw / 2, py + 3.1 * mm)
    t.textOut(kicker)
    c.drawText(t)
    c.restoreState()  # restores char spacing (text state persists across text objects otherwise)
    # main title over the sky, with white halo + soft green drop shadow
    title = spec.SUBCATEGORY.upper()
    size = 78
    while pdfmetrics.stringWidth(title, F["display"], size) > PAGE_W - 60 * mm:
        size -= 2
    ty = top - 33 * mm
    c.saveState()
    c.setFillColor(Color(0.11, 0.43, 0.21, alpha=0.55))
    c.setFont(F["display"], size)
    c.drawCentredString(PAGE_W / 2 + 1.6 * mm, ty - 1.8 * mm, title)
    c.restoreState()
    draw_outlined_text(c, PAGE_W / 2, ty, title, F["display"], size, NAVY, stroke_w=4.5)
    # subtitle
    draw_outlined_text(c, PAGE_W / 2, ty - 13 * mm, "Coloring Book", F["display"], 30, ORANGE, stroke_w=4.0)
    # small info pill
    info = f"{spec.COLORING_PAGES} coloring pages inside"
    iw = pdfmetrics.stringWidth(info, F["bold"], 9.5) + 10 * mm
    c.setFillColor(PANEL)
    c.roundRect(PAGE_W / 2 - iw / 2, ty - 22 * mm, iw, 7 * mm, 3.5 * mm, stroke=0, fill=1)
    c.setFillColor(GREEN_DARK)
    c.setFont(F["bold"], 9.5)
    c.drawCentredString(PAGE_W / 2, ty - 19.7 * mm, info)


def draw_coloring_page(c: canvas.Canvas, index: int, img: Image.Image) -> None:
    box_w = PAGE_W - ART_LEFT - ART_RIGHT
    box_h = PAGE_H - ART_TOP - ART_BOTTOM
    w, h = fit(img.width, img.height, box_w, box_h)
    x = ART_LEFT + (box_w - w) / 2
    y = ART_BOTTOM + (box_h - h) / 2
    c.saveState()
    p = c.beginPath()
    p.roundRect(x, y, w, h, FRAME_RADIUS)
    c.clipPath(p, stroke=0, fill=0)
    c.drawImage(ImageReader(img), x, y, w, h)
    c.restoreState()
    c.setStrokeColor(black)
    c.setLineWidth(0.8)
    c.roundRect(x, y, w, h, FRAME_RADIUS, stroke=1, fill=0)
    # footer (outside the artwork, inside the printable area)
    title, _ = spec.SCENES[index - 1]
    c.setFillColor(GRAY)
    c.setFont(F["body"], 8.5)
    c.drawString(x, FOOTER_BASELINE, f"{spec.SUBCATEGORY} · {title}")
    c.drawRightString(x + w, FOOTER_BASELINE, f"Coloring page {index} of {spec.COLORING_PAGES}")


def draw_closing(c: canvas.Canvas, art: Path | None) -> None:
    if art:
        draw_image_cover(c, load_rgb(art), 0, 0, PAGE_W, PAGE_H)
    else:
        draw_vector_backdrop(c, confetti=True)
    pw, ph = 176 * mm, 100 * mm
    px, py = (PAGE_W - pw) / 2, (PAGE_H - ph) / 2 + 6 * mm
    c.setFillColor(Color(1, 1, 1, alpha=0.72))
    c.roundRect(px, py, pw, ph, 9 * mm, stroke=0, fill=1)
    c.setStrokeColor(GREEN)
    c.setLineWidth(1.6)
    c.roundRect(px + 3 * mm, py + 3 * mm, pw - 6 * mm, ph - 6 * mm, 7 * mm, stroke=1, fill=0)
    c.setFillColor(YELLOW)
    for dx in (-14 * mm, 0, 14 * mm):
        draw_star(c, PAGE_W / 2 + dx, py + ph - 14 * mm, 4.2 * mm if dx == 0 else 3.2 * mm)
    c.setFillColor(NAVY)
    c.setFont(F["display"], 40)
    c.drawCentredString(PAGE_W / 2, py + ph - 34 * mm, "Great job, champion!")
    c.setFillColor(INK)
    c.setFont(F["body"], 15)
    c.drawCentredString(PAGE_W / 2, py + ph - 47 * mm, "Thank you for coloring with us!")
    c.setFont(F["body"], 11.5)
    c.setFillColor(GRAY)
    c.drawCentredString(PAGE_W / 2, py + ph - 57 * mm,
                        f"You finished all {spec.COLORING_PAGES} {spec.SUBCATEGORY.lower()} pages — "
                        "hang your favourite one on the wall!")
    c.setStrokeColor(GRAY_LIGHT)
    c.setLineWidth(1)
    c.line(PAGE_W / 2 - 50 * mm, py + 28 * mm, PAGE_W / 2 + 50 * mm, py + 28 * mm)
    c.setFillColor(NAVY)
    c.setFont(F["bold"], 14)
    c.drawCentredString(PAGE_W / 2, py + 18.5 * mm, f"Created by {spec.AUTHOR}")
    draw_badge(c, PAGE_W / 2 - 15 * mm, py + 5 * mm, w=30 * mm, h=10 * mm, size=15)
    if spec.WEBSITE:
        c.setFont(F["body"], 10)
        c.setFillColor(GRAY)
        c.drawCentredString(PAGE_W / 2, py - 6 * mm, spec.WEBSITE)


# ------------------------------------------------ print guide icons (vector)
def icon_sheet(c: canvas.Canvas, x: float, y: float, w: float, h: float, landscape_: bool = True) -> None:
    c.setFillColor(white)
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.4)
    c.roundRect(x, y, w, h, 1.5 * mm, stroke=1, fill=1)


def draw_icon(c: canvas.Canvas, kind: str, cx: float, cy: float) -> None:
    s = 6 * mm  # half-size scale
    if kind == "a4":
        icon_sheet(c, cx - 0.72 * s, cy - s, 1.44 * s, 2 * s)
        c.setFillColor(NAVY)
        c.setFont(F["display"], 11)
        c.drawCentredString(cx, cy - 4, "A4")
    elif kind == "landscape":
        icon_sheet(c, cx - 1.05 * s, cy - 0.72 * s, 2.1 * s, 1.44 * s)
        c.setStrokeColor(ORANGE)
        c.setLineWidth(2)
        c.arc(cx - 0.6 * s, cy - 0.5 * s, cx + 0.6 * s, cy + 0.5 * s, 200, 250)
        c.setFillColor(ORANGE)
        p = c.beginPath()
        p.moveTo(cx + 0.62 * s, cy + 0.05 * s)
        p.lineTo(cx + 0.28 * s, cy + 0.02 * s)
        p.lineTo(cx + 0.55 * s, cy - 0.30 * s)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
    elif kind == "scale":
        c.setFillColor(ORANGE)
        c.circle(cx, cy, 1.05 * s, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont(F["display"], 12)
        c.drawCentredString(cx, cy - 4, "100%")
    elif kind == "one":
        icon_sheet(c, cx - 1.05 * s, cy - 0.72 * s, 2.1 * s, 1.44 * s)
        c.setStrokeColor(GREEN)
        c.setLineWidth(1.2)
        c.setDash(2, 2)
        c.rect(cx - 0.85 * s, cy - 0.52 * s, 1.7 * s, 1.04 * s, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(GREEN)
        c.setFont(F["display"], 12)
        c.drawCentredString(cx, cy - 4, "1")
    elif kind == "single":
        icon_sheet(c, cx - 1.15 * s, cy - 0.85 * s, 1.7 * s, 1.2 * s)
        c.setFillColor(GRAY_LIGHT)
        c.rect(cx - 1.15 * s, cy - 0.85 * s, 1.7 * s, 1.2 * s, stroke=0, fill=1)
        c.setStrokeColor(GRAY)
        c.setLineWidth(1.4)
        c.line(cx - 0.9 * s, cy - 0.6 * s, cx + 0.3 * s, cy + 0.1 * s)
        c.line(cx - 0.9 * s, cy + 0.1 * s, cx + 0.3 * s, cy - 0.6 * s)
        icon_sheet(c, cx - 0.55 * s, cy - 0.35 * s, 1.7 * s, 1.2 * s)
        c.setFillColor(GREEN)
        c.setStrokeColor(GREEN)
        c.setLineWidth(2)
        c.line(cx - 0.2 * s, cy + 0.2 * s, cx + 0.1 * s, cy - 0.05 * s)
        c.line(cx + 0.1 * s, cy - 0.05 * s, cx + 0.75 * s, cy + 0.55 * s)
    elif kind == "border":
        icon_sheet(c, cx - 1.05 * s, cy - 0.72 * s, 2.1 * s, 1.44 * s)
        c.setStrokeColor(RED)
        c.setLineWidth(1)
        c.setDash(2, 1.5)
        c.rect(cx - 0.82 * s, cy - 0.5 * s, 1.64 * s, 1.0 * s, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(GRAY_LIGHT)
        c.rect(cx - 0.62 * s, cy - 0.32 * s, 1.24 * s, 0.64 * s, stroke=0, fill=1)
    elif kind == "paper":
        for i, dy in enumerate((-0.35 * s, -0.1 * s, 0.15 * s)):
            icon_sheet(c, cx - 1.0 * s + i * 0.08 * s, cy - 0.5 * s + dy, 1.9 * s, 0.9 * s)
        c.setFillColor(ORANGE)
        c.saveState()
        c.translate(cx + 0.55 * s, cy - 0.55 * s)
        c.rotate(35)
        c.rect(-0.18 * s, -0.9 * s, 0.36 * s, 1.6 * s, stroke=0, fill=1)
        p = c.beginPath()
        p.moveTo(-0.18 * s, 0.7 * s)
        p.lineTo(0, 1.05 * s)
        p.lineTo(0.18 * s, 0.7 * s)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
        c.restoreState()
    elif kind == "staple":
        for i in range(3):
            icon_sheet(c, cx - 1.0 * s + i * 0.12 * s, cy - 0.7 * s + i * 0.14 * s, 2.0 * s, 1.3 * s)
        c.setStrokeColor(GRAY)
        c.setLineWidth(2.4)
        c.line(cx - 0.72 * s, cy + 0.42 * s, cx - 0.72 * s, cy + 0.02 * s)
        c.line(cx - 0.72 * s, cy - 0.30 * s, cx - 0.72 * s, cy - 0.65 * s)


GUIDE_STEPS = [
    ("a4", "Paper: A4", "Use standard A4 sheets (210 × 297 mm). Select 'A4' as the paper size in the print dialog."),
    ("landscape", "Orientation: Landscape", "All pages are landscape (wide). Choose 'Landscape' so nothing is rotated or shrunk."),
    ("scale", "Scale: 100% / Actual Size", "Set scaling to 100% or 'Actual size'. Turn off 'Fit to page' and any automatic scaling."),
    ("one", "One page per sheet", "Print exactly one PDF page per physical sheet. Do not use 2-up, booklet or multi-page layouts."),
    ("single", "Single-sided", "Print the coloring book single-sided so markers never bleed through onto another picture."),
    ("border", "Check printer borders", "Home printers cannot print right to the edge. The art keeps a safe margin — keep 100% scale, do not shrink."),
    ("paper", "Home-printer friendly", "80–100 gsm copy paper suits crayons and pencils; 120–160 gsm is better for markers. Draft quality is fine."),
    ("staple", "Assemble & enjoy", "Stack pages in order with the cover on top, then staple or clip the left edge or slide into a folder."),
]


def draw_print_guide(c: canvas.Canvas) -> None:
    margin = 12 * mm
    # header band
    band_h = 26 * mm
    c.setFillColor(GREEN)
    c.roundRect(margin, PAGE_H - margin - band_h, PAGE_W - 2 * margin, band_h, 5 * mm, stroke=0, fill=1)
    c.setFillColor(Color(1, 1, 1, alpha=0.85))
    c.setFont(F["display"], 11)
    c.drawString(margin + 9 * mm, PAGE_H - margin - 9 * mm, "PRINT GUIDE")
    c.setFillColor(white)
    c.setFont(F["display"], 23)
    c.drawString(margin + 9 * mm, PAGE_H - margin - 19.5 * mm,
                 f"How to print your {spec.SUBCATEGORY} Coloring Book")
    draw_badge(c, PAGE_W - margin - 9 * mm - 30 * mm, PAGE_H - margin - band_h / 2 - 6 * mm)

    # step cards 4 x 2
    top = PAGE_H - margin - band_h - 7 * mm
    cols, rows = 4, 2
    gap = 5 * mm
    inside_h = 30 * mm
    grid_bottom = margin + inside_h + 7 * mm
    card_w = (PAGE_W - 2 * margin - (cols - 1) * gap) / cols
    card_h = (top - grid_bottom - (rows - 1) * gap) / rows
    for i, (kind, title, body) in enumerate(GUIDE_STEPS):
        col, row = i % cols, i // cols
        x = margin + col * (card_w + gap)
        y = top - (row + 1) * card_h - row * gap
        c.setFillColor(white)
        c.setStrokeColor(GRAY_LIGHT)
        c.setLineWidth(1)
        c.roundRect(x, y, card_w, card_h, 4 * mm, stroke=1, fill=1)
        # number
        c.setFillColor(ORANGE)
        c.circle(x + 7 * mm, y + card_h - 7 * mm, 4 * mm, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont(F["display"], 12)
        c.drawCentredString(x + 7 * mm, y + card_h - 7 * mm - 4, str(i + 1))
        # icon
        draw_icon(c, kind, x + card_w / 2, y + card_h - 22 * mm)
        # title
        c.setFillColor(NAVY)
        c.setFont(F["display"], 12.5)
        c.drawCentredString(x + card_w / 2, y + card_h - 35 * mm, title)
        # body
        c.setFillColor(INK)
        c.setFont(F["body"], 8.6)
        lines = simpleSplit(body, F["body"], 8.6, card_w - 10 * mm)
        ty = y + card_h - 41 * mm
        for line in lines[:4]:
            c.drawCentredString(x + card_w / 2, ty, line)
            ty -= 4.3 * mm

    # "what's inside" box
    bx, by, bw, bh = margin, margin, PAGE_W - 2 * margin, inside_h
    c.setFillColor(SKY_LIGHT)
    c.setStrokeColor(SKY)
    c.roundRect(bx, by, bw, bh, 4 * mm, stroke=1, fill=1)
    c.setFillColor(NAVY)
    c.setFont(F["display"], 12.5)
    c.drawString(bx + 7 * mm, by + bh - 8.5 * mm, "What is inside this product")
    items = [
        ("01_COLORING_BOOK.pdf", "12 pages · cover + 10 coloring pages + closing page · THIS is the part to print"),
        ("02_COLORING_REFERENCE.pdf", "1 page · the ten pictures in colour, 2 × 5 grid · optional colour inspiration"),
        ("03_PRINT_GUIDE.pdf", "1 page · this guide"),
    ]
    col_w = (bw - 14 * mm) / 3
    for i, (name, desc) in enumerate(items):
        ix = bx + 7 * mm + i * col_w
        c.setFillColor(GREEN_DARK)
        c.setFont(F["bold"], 9.2)
        c.drawString(ix, by + bh - 16 * mm, name)
        c.setFillColor(INK)
        c.setFont(F["body"], 8.2)
        for j, line in enumerate(simpleSplit(desc, F["body"], 8.2, col_w - 6 * mm)[:2]):
            c.drawString(ix, by + bh - 20.5 * mm - j * 4 * mm, line)
    c.setFillColor(GRAY)
    c.setFont(F["body"], 8)
    c.drawRightString(PAGE_W - margin, by + 2.5 * mm, f"{spec.BRAND} · {spec.MAIN_CATEGORY} / {spec.SUBCATEGORY} · By {spec.AUTHOR}")


def draw_reference_sheet(c: canvas.Canvas, images: list[Image.Image]) -> list[tuple[float, float, float, float]]:
    assert len(images) == REF_COLS * REF_ROWS == 10
    margin = 9 * mm
    header_h = 10 * mm
    row_gap, col_gap = 2.6 * mm, 6 * mm
    # header
    c.setFillColor(NAVY)
    c.setFont(F["display"], 15)
    c.drawString(margin, PAGE_H - margin - 6.2 * mm, f"{spec.SUBCATEGORY} — Coloring Reference")
    c.setFillColor(GRAY)
    c.setFont(F["body"], 8.5)
    c.drawString(margin + pdfmetrics.stringWidth(f"{spec.SUBCATEGORY} — Coloring Reference", F["display"], 15) + 5 * mm,
                 PAGE_H - margin - 6.2 * mm,
                 f"the ten coloring pages in colour · page order 1–10 · {REF_COLS} × {REF_ROWS} grid")
    c.drawRightString(PAGE_W - margin, PAGE_H - margin - 6.2 * mm, f"{spec.BRAND} · By {spec.AUTHOR}")
    # grid
    grid_top = PAGE_H - margin - header_h
    grid_h = grid_top - margin
    cell_h = (grid_h - (REF_ROWS - 1) * row_gap) / REF_ROWS
    cell_w = (PAGE_W - 2 * margin - (REF_COLS - 1) * col_gap) / REF_COLS
    img_h = cell_h - 2 * 1.6 * mm
    placed = []
    for i, im in enumerate(images):
        col, row = i % REF_COLS, i // REF_COLS
        x = margin + col * (cell_w + col_gap)
        y = grid_top - (row + 1) * cell_h - row * row_gap
        c.setFillColor(white)
        c.setStrokeColor(GRAY_LIGHT)
        c.setLineWidth(0.9)
        c.roundRect(x, y, cell_w, cell_h, 2.5 * mm, stroke=1, fill=1)
        iw, ih = fit(im.width, im.height, cell_w, img_h)
        ix, iy = x + 1.6 * mm, y + (cell_h - ih) / 2
        c.saveState()
        p = c.beginPath()
        p.roundRect(ix, iy, iw, ih, 1.5 * mm)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(jpeg_reader(im), ix, iy, iw, ih)
        c.restoreState()
        c.setStrokeColor(GRAY_LIGHT)
        c.setLineWidth(0.6)
        c.roundRect(ix, iy, iw, ih, 1.5 * mm, stroke=1, fill=0)
        placed.append((ix, iy, iw, ih))
        # label
        title, _ = spec.SCENES[i]
        tx = ix + iw + 4.5 * mm
        c.setFillColor(ORANGE)
        c.setFont(F["display"], 20)
        c.drawString(tx, y + cell_h / 2 - 1.5 * mm, f"{i + 1:02d}")
        c.setFillColor(NAVY)
        c.setFont(F["display"], 11.5)
        num_w = pdfmetrics.stringWidth("00", F["display"], 20) + 4 * mm
        c.drawString(tx + num_w, y + cell_h / 2 + 1.2 * mm, title)
        c.setFillColor(GRAY)
        c.setFont(F["body"], 7.8)
        c.drawString(tx + num_w, y + cell_h / 2 - 3.6 * mm, f"Coloring page {i + 1} · book page {i + 2}")
    return placed


# ---------------------------------------------------------------- build
def build(out_dir: Path, draft: bool) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    coloring = [SRC / "coloring" / f"coloring_{i:02d}.png" for i in range(1, 11)]
    colored = [SRC / "colored_ref" / f"colored_{i:02d}.png" for i in range(1, 11)]
    cover_art = SRC / "art" / "cover_art.png"
    closing_art = SRC / "art" / "closing_art.png"

    missing = [p for p in coloring if not p.exists()]
    if missing:
        sys.exit("missing coloring pages: " + ", ".join(str(m) for m in missing))
    missing_extra = [p for p in colored + [cover_art, closing_art] if not p.exists()]
    if missing_extra and not draft:
        sys.exit("final build needs all artwork; missing: " + ", ".join(str(m) for m in missing_extra)
                 + "\n(use --draft to build with placeholders)")
    if missing_extra:
        print(f"DRAFT build — {len(missing_extra)} artwork file(s) missing, using placeholders")

    manifest = [f"{i:02d} -> coloring_{i:02d}" for i in range(1, 11)]

    # -- 01 coloring book
    pdf1 = out_dir / "01_COLORING_BOOK.pdf"
    c = canvas.Canvas(str(pdf1), pagesize=(PAGE_W, PAGE_H))
    set_metadata(c, f"{spec.SUBCATEGORY} Coloring Book — {spec.BRAND}")
    draw_cover(c, cover_art if cover_art.exists() else None)
    c.showPage()
    for i, path in enumerate(coloring, start=1):
        draw_coloring_page(c, i, prepare_lineart(path))
        c.showPage()
    draw_closing(c, closing_art if closing_art.exists() else None)
    c.showPage()
    c.save()
    print("wrote", pdf1)

    # -- 02 reference sheet
    pdf2 = out_dir / "02_COLORING_REFERENCE.pdf"
    ref_images = [normalise_reference(p if p.exists() else coloring[i]) for i, p in enumerate(colored)]
    c = canvas.Canvas(str(pdf2), pagesize=(PAGE_W, PAGE_H))
    set_metadata(c, f"{spec.SUBCATEGORY} Coloring Reference (2×5) — {spec.BRAND}")
    draw_reference_sheet(c, ref_images)
    if draft and any(not p.exists() for p in colored):
        c.setFillColor(Color(0.9, 0.2, 0.2, alpha=0.5))
        c.setFont(F["display"], 60)
        c.saveState()
        c.translate(PAGE_W / 2, PAGE_H / 2)
        c.rotate(25)
        c.drawCentredString(0, 0, "DRAFT — COLOUR ART PENDING")
        c.restoreState()
    c.showPage()
    c.save()
    print("wrote", pdf2)

    # -- 03 print guide
    pdf3 = out_dir / "03_PRINT_GUIDE.pdf"
    c = canvas.Canvas(str(pdf3), pagesize=(PAGE_W, PAGE_H))
    set_metadata(c, f"{spec.SUBCATEGORY} Coloring Book — Print Guide — {spec.BRAND}")
    draw_print_guide(c)
    c.showPage()
    c.save()
    print("wrote", pdf3)

    (out_dir / "MANIFEST.txt").write_text(
        "\n".join(
            [
                f"# {spec.BRAND} coloring product — {spec.MAIN_CATEGORY} / {spec.SUBCATEGORY} — {spec.AUTHOR}",
                "# 01_COLORING_BOOK.pdf: page 1 = cover, pages 2-11 = coloring pages 1-10, page 12 = closing",
                "# 02_COLORING_REFERENCE.pdf: one page, 2 columns x 5 rows, cells in the same order",
                "# 03_PRINT_GUIDE.pdf: one page",
                *manifest,
                "",
            ]
        ),
        encoding="utf-8",
    )
    print("wrote", out_dir / "MANIFEST.txt")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", action="store_true", help="build with placeholders into _draft/")
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args()
    out = args.out_dir or (ROOT / "_draft" if args.draft else ROOT)
    build(out, draft=args.draft)
