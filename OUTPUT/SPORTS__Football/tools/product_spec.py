"""RAXE Kids Coloring Product — SPORTS / Football — product specification.

Single source of truth for the metadata, the immutable coloring-page template,
the ten scene specifications and the 14 image-generation prompts
(see prompts/MASTER_PROMPT_GENERATOR.md in the RAXE spec repository).

Run ``python product_spec.py`` to (re)write ../PROMPTS.md.
"""
from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------
# PRODUCT METADATA (supplied by the user — never invented / substituted)
# --------------------------------------------------------------------------
MAIN_CATEGORY = "SPORTS"
SUBCATEGORY = "Football"
AUTHOR = "Assil_Muh"
BRAND = "RAXE"
# No RAXE website value or logo asset is configured in the specification repo
# and none was supplied by the user -> no URL is printed and the brand is set
# as a typographic "RAXE" wordmark (no invented logo art).
WEBSITE: str | None = None
LOGO_ASSET: str | None = None

PAGE_SIZE = "A4 Landscape (297 × 210 mm)"
COLORING_PAGES = 10
REFERENCE_LAYOUT = "2×5"          # 2 columns × 5 rows
PDF_COUNT = 3
TOTAL_PDF_PAGES = 14               # 12 + 1 + 1

# --------------------------------------------------------------------------
# GLOBAL ART DIRECTION (shared by every generated piece of art)
# --------------------------------------------------------------------------
GLOBAL_ART_DIRECTION = (
    "Professional commercial children's printable product quality. Clean, friendly, "
    "age-appropriate visual language. A4 Landscape composition (297 × 210 mm, wide "
    "horizontal format). Print-safe composition: keep all essential artwork inside a "
    "generous safe area, no important detail near the binding/inner edge, nothing "
    "essential touching the trim edge, no accidental cropping. Strong composition with "
    "one clear focal subject. No watermarks, no mockups, no desk scene, no hands holding "
    "paper, no frame, no phone screen, no photographed sheet. Do not add unrequested "
    "text. Theme: kids' football (soccer)."
)

# --------------------------------------------------------------------------
# IMMUTABLE COLORING-PAGE TEMPLATE (identical for prompts 02–11)
# --------------------------------------------------------------------------
COLORING_TEMPLATE = (
    "Children's coloring-book page. FORMAT: A4 Landscape, 297 × 210 mm ratio, wide "
    "horizontal composition, 300 DPI production resolution. STYLE: pure black line art "
    "on a clean pure white background; no color; no gray fill; no gradients; no shading; "
    "no photographic rendering; no colored shadows; no cross-hatching or dark filled "
    "masses. LINES: crisp, smooth, consistent outlines; uniform medium-thin line weight "
    "of about 1.0–1.5 pt at final A4 size — clearly printable on an ordinary home "
    "printer, never hairline-thin. CONTENT: child-friendly open shapes with plenty of "
    "room to color, moderate detail (no microscopic details), balanced negative space, a "
    "visually coherent complete scene rather than an isolated object floating in empty "
    "space. MARGINS: generous safe margins on every side with clean white space around "
    "the whole scene, binding-safe inner margin, no important object crossing the safe "
    "margin, no object touching the picture edge, no clipped limbs, balls, tools, "
    "animals, vehicles, or scenery. TEXT: no text, letters, numbers, logos, crests, "
    "watermarks, signatures, frames, borders, or mockups anywhere in the picture. "
    "CHARACTER STYLE (keep identical across the whole set): cute, friendly cartoon "
    "children with rounded shapes, big expressive eyes and simple happy faces; plain "
    "football jerseys, shorts, socks and boots with at most simple stripes — no brand "
    "logos, no crests, no shirt numbers; classic panelled football (soccer ball) drawn "
    "with clean outlined panels left white to color."
)

# --------------------------------------------------------------------------
# TEN SCENES — SPORTS / Football (association football)
# --------------------------------------------------------------------------
SCENES: list[tuple[str, str]] = [
    (
        "Kick-Off at the Stadium",
        "A smiling girl in a striped jersey takes the opening kick at the centre circle of a "
        "football pitch, her boot just touching the ball. Two teammates and one opponent stand "
        "ready around the centre circle, and a referee with a whistle watches nearby. The "
        "centre line and circle are clearly drawn; behind them a simple stadium stand with "
        "rows of cheering fans, a few flags and a big floodlight. Sunny sky with two soft "
        "clouds. Focal subject in the middle third of the page.",
    ),
    (
        "Goalkeeper's Flying Save",
        "A brave young goalkeeper wearing gloves and a cap dives sideways through the air to "
        "catch the ball in front of a large goal with a simple net grid. A striker on the left "
        "has just finished a shot, one leg raised. A few grass tufts, the goal-area lines and "
        "a small crowd of clapping fans behind the goal. Composition flows from the striker on "
        "the left to the goal on the right.",
    ),
    (
        "Dribbling Drill Around the Cones",
        "On a training field a boy dribbles the ball in a zig-zag between five training cones, "
        "tongue-out concentration face, one arm out for balance. A friendly coach with a "
        "whistle, cap and clipboard cheers him on from the right. A row of water bottles, a "
        "ball bag and a small bench sit near the touchline; a low fence and trees form the "
        "background. Cones lead the eye diagonally across the page.",
    ),
    (
        "Corner Kick",
        "A girl with a ponytail places the ball inside the corner arc next to a tall corner "
        "flag and steps back ready to swing the kick. In the penalty area three teammates and "
        "two opponents jostle for position and the goalkeeper waits on the goal line with arms "
        "wide. The pitch lines, the goal and a scoreboard-shaped blank board (no numbers) in the "
        "stadium background. Wide composition using the whole width of the page.",
    ),
    (
        "Keepy-Uppy in the Park",
        "In a sunny park a boy juggles the ball on his knee (keepy-uppy), arms out and big "
        "grin, while two friends sitting on the grass count and cheer. A park bench, a "
        "leafy tree, a small pond with two ducks and a rolling hill with a house in the far "
        "background. Relaxed casual football moment, plenty of open shapes.",
    ),
    (
        "Penalty Kick Showdown",
        "The dramatic moment of a penalty kick: a determined boy in a striped jersey runs up to "
        "strike the ball resting on the penalty spot, while the goalkeeper crouches on the goal "
        "line with knees bent and gloves open. The referee stands to the side pointing at the "
        "spot, players wait at the edge of the penalty box, and a small crowd holds up flags. "
        "Big goal with net grid on the right side, kicker on the left.",
    ),
    (
        "Team Huddle with the Coach",
        "Six young players stand in a tight circle around their coach at the side of the pitch, "
        "arms around each other's shoulders, all looking at the coach's tactics board on which "
        "simple circles and arrows are sketched. A pile of footballs, a stack of cones and a "
        "bag of bibs lie next to the dugout bench. Big smiles, teamwork mood. Circular "
        "composition centred on the page.",
    ),
    (
        "Backyard Football with the Family Dog",
        "In a backyard garden two children play football using two jumpers on the grass as "
        "goalposts. A happy fluffy dog chases the rolling ball with its tongue out while a "
        "younger sibling in a striped shirt laughs and points. A garden fence, a tree with a "
        "tyre swing, flowers along the fence and the corner of a house with a window in the "
        "background. Playful everyday football scene.",
    ),
    (
        "Champions! Lifting the Trophy",
        "A team of boys and girls crowd together on a three-step podium as the captain lifts a "
        "large trophy above her head; every player wears a medal on a ribbon and everyone is "
        "cheering with arms raised. Confetti dots and simple streamers fall from the sky and "
        "a banner-shaped ribbon (left blank, no text) is stretched behind the podium in front "
        "of a stadium stand full of happy fans. Joyful triangular composition with the trophy "
        "at the top centre.",
    ),
    (
        "Getting Ready in the Locker Room",
        "In a tidy locker room a young player sits on a bench tying the laces of his football "
        "boots, a big excited smile on his face. Next to him lie an open kit bag, a pair of "
        "shin guards, a water bottle and a classic football; a jersey and a towel hang on hooks "
        "above a row of lockers, and a window shows the sunny pitch outside. Cosy, "
        "close-up interior scene with plenty of large easy-to-color shapes.",
    ),
]
assert len(SCENES) == COLORING_PAGES, "exactly ten scenes are required"

# --------------------------------------------------------------------------
# PROMPT BUILDERS
# --------------------------------------------------------------------------
COVER_ART_PROMPT = (
    f"{GLOBAL_ART_DIRECTION} Finished, fully coloured illustrated COVER artwork for a "
    "children's football (soccer) coloring book — a polished commercial cover illustration, "
    "NOT a coloring page. Wide horizontal A4 Landscape composition. Scene: a cheerful, "
    "diverse group of four cartoon kids in plain colourful football kits (no logos, crests or "
    "numbers) celebrating on a bright green pitch in the lower half of the picture — one "
    "child kicking a classic black-and-white football toward the viewer, one goalkeeper with "
    "gloves, one holding a small trophy, one waving a plain pennant flag. Behind them a simple "
    "sunny stadium with a colourful crowd, a goal with a net, and a wide clear blue sky with "
    "soft clouds occupying the whole upper half to leave a large open area. Bright, clean, "
    "friendly vector-like cartoon style with soft shading, big expressive eyes, warm sunlight. "
    "Absolutely NO text, letters, words, numbers or logos anywhere in the image (the title, "
    "the RAXE brand mark and the author name are added by the layout stage). Nothing essential "
    "touching the edges."
)

COVER_PROMPT = (
    "PROMPT 01 — COVER. "
    f"{GLOBAL_ART_DIRECTION} Create one finished, illustrated A4 Landscape children's "
    "coloring-book cover (297 × 210 mm) — a polished colour illustration, not a coloring "
    "page. It must communicate clearly, with strong hierarchy inside generous safe margins: "
    f"the main category '{MAIN_CATEGORY}' as a small kicker line, the subcategory "
    f"'{SUBCATEGORY}' as the large main title, the words 'Coloring Book' as the subtitle, the "
    f"{BRAND} brand identity as a typographic '{BRAND}' wordmark badge (no logo asset was "
    f"supplied, so no logo art is invented) and the author credit 'By {AUTHOR}' spelled "
    "exactly like that. Artwork: " + COVER_ART_PROMPT.split("Scene: ", 1)[1].split(
        " Absolutely NO text", 1
    )[0]
    + " Use tasteful colour, a friendly rounded display typeface, high contrast between text "
    "and background (place the text on a soft rounded panel if needed), no overcrowding, no "
    "other text, no invented URLs, no copyrighted characters. Production notes: the "
    "illustration is generated without text and the typography is composited exactly as "
    "specified so that names and brand are always spelled correctly."
)


def coloring_prompt(index: int) -> str:
    """Prompt 02–11: the full immutable template followed by ONE unique scene."""
    title, description = SCENES[index - 1]
    return (
        f"{COLORING_TEMPLATE} SCENE {index:02d}: {title}. {description} "
        "Remember: pure black outlines on pure white only, no text, no gray, no color, "
        "generous white margins all around."
    )


CLOSING_ART_PROMPT = (
    f"{GLOBAL_ART_DIRECTION} Finished, fully coloured illustrated background artwork for the "
    "CLOSING / thank-you page of a children's football (soccer) coloring book, in exactly the "
    "same bright friendly cartoon style as the cover. Wide horizontal A4 Landscape "
    "composition. Scene: a soft pastel sky with gentle confetti dots and a few small "
    "streamers; along the bottom edge a green pitch with a classic black-and-white football, "
    "a small golden trophy, a whistle and a pair of colourful football boots arranged as a "
    "cheerful still life on the left and right sides; the whole centre of the picture is left "
    "as a calm, light, almost empty area for a message. Absolutely NO text, letters, words, "
    "numbers or logos anywhere in the image. Nothing essential touching the edges."
)

CLOSING_PROMPT = (
    "PROMPT 12 — CLOSING PAGE. "
    f"{GLOBAL_ART_DIRECTION} Create one finished A4 Landscape closing / thank-you page for "
    "the coloring book using the same RAXE visual identity as the cover (same palette, same "
    "rounded friendly typeface, same cartoon style) — this is NOT a coloring page. Content, "
    "centred with clean whitespace and generous safe margins: a simple child-friendly "
    "completion message such as 'Great job, champion!' and 'Thank you for coloring with us', "
    f"the author credit 'Created by {AUTHOR}' spelled exactly like that, and the typographic "
    f"'{BRAND}' wordmark. No website is printed because no RAXE website value is configured; "
    "do not invent social handles, QR codes, URLs or claims. Artwork: "
    + CLOSING_ART_PROMPT.split("Scene: ", 1)[1].split(" Absolutely NO text", 1)[0]
    + " Production notes: the illustration is generated without text and the typography is "
    "composited exactly as specified."
)

PRINT_GUIDE_PROMPT = (
    "PROMPT 13 — PRINT GUIDE. "
    f"{GLOBAL_ART_DIRECTION} Create exactly ONE A4 Landscape instructional page (a single "
    "page — never a multi-page guide and never a second coloring book) that visually explains "
    f"how to print and use the 12-page '{SUBCATEGORY}' coloring book. Use the RAXE visual "
    "identity of the cover (friendly rounded typeface, bright clean palette) and simple flat "
    "icons in a grid of concise step cards: 1) Paper: A4, 210 × 297 mm. 2) Orientation: "
    "Landscape. 3) Scale: print at 100% / Actual Size — switch off 'Fit to page' and any "
    "automatic scaling that changes the intended dimensions. 4) Pages per sheet: exactly one "
    "PDF page per physical sheet. 5) Single-sided printing for the coloring book. 6) Check "
    "your printer's border limitations — the artwork already keeps a safe margin of at least "
    "12 mm; if your printer cannot print close to the edge, keep 100% scale, do not shrink. "
    "7) Ordinary home-printer guidance: standard 80–100 gsm copy paper for crayons and "
    "pencils, 120–160 gsm for markers; normal or draft quality is fine for line art. "
    "8) Optional assembly: stack pages in order (cover on top), staple or clip along the left "
    "edge, or slide into a folder. Also list what is inside: 01_COLORING_BOOK.pdf (12 pages: "
    "cover + 10 coloring pages + closing page — the core product to print), "
    "02_COLORING_REFERENCE.pdf (1 page, optional colour reference) and 03_PRINT_GUIDE.pdf "
    f"(this page). Footer: '{BRAND}' wordmark and 'By {AUTHOR}'. Keep it concise and visual, "
    "generous safe margins, no invented URLs, no other text."
)


def reference_prompt() -> str:
    scene_lines = " ".join(
        f"Cell {i:02d} (row {(i + 1) // 2}, column {2 - (i % 2)}): {title} — {desc}"
        for i, (title, desc) in enumerate(SCENES, start=1)
    )
    return (
        "PROMPT 14 — COLORING REFERENCE SHEET — 2×5. "
        f"{GLOBAL_ART_DIRECTION} Create exactly ONE A4 Landscape coloured reference sheet "
        "showing the ten coloring-page scenes of Prompts 02–11 as attractive, child-friendly "
        "coloured reference illustrations. NON-NEGOTIABLE LAYOUT: exactly 10 illustrations in "
        "a grid of EXACTLY 2 columns × 5 rows (2×5), one illustration per cell, reading order "
        "row by row: row 1 = pages 01 and 02, row 2 = pages 03 and 04, row 3 = pages 05 and "
        "06, row 4 = pages 07 and 08, row 5 = pages 09 and 10. Every cell keeps the exact "
        "composition of its coloring page (same subjects, poses, setting and framing) and "
        "simply adds bright, flat, cheerful colour with soft simple shading — green pitch, "
        "blue sky, white-and-black ball, colourful plain kits. No additional scenes, no "
        "missing scene, no duplicated scene, no overlap between cells, equal clean spacing, "
        "consistent cell size, sufficient clarity at the reduced size, generous safe margins. "
        "Each cell is labelled only with its page number 1–10 and the scene title. This sheet "
        "is a REFERENCE, not a coloring page. Production notes: the ten coloured illustrations "
        "are generated by image-editing each finished coloring page (used as the image "
        "reference so composition is preserved) and the 2×5 grid is composited by the layout "
        f"stage. The ten scenes: {scene_lines}"
    )


def colorize_prompt(index: int) -> str:
    """Image-editing prompt used per coloring page to produce its coloured reference."""
    title, _ = SCENES[index - 1]
    return (
        "Colour this exact black-and-white children's coloring-book line drawing "
        f"('{title}', a kids' football / soccer scene) to make a coloured reference "
        "illustration. Keep the composition, every character, pose, object, outline and the "
        "white margins EXACTLY the same — do not add, remove, move, crop or redraw anything, "
        "and do not add any text, numbers or logos. Fill the shapes with bright, cheerful, "
        "flat, child-friendly colours: green grass pitch, blue sky, white-and-black panelled "
        "football, colourful plain jerseys, warm skin tones, brown or dark hair, with soft "
        "simple shading only. Keep the black outlines visible and clean. Wide horizontal "
        "landscape picture on a white background."
    )


def all_prompts() -> list[tuple[str, str]]:
    prompts: list[tuple[str, str]] = [("PROMPT 01 — COVER", COVER_PROMPT)]
    for i in range(1, COLORING_PAGES + 1):
        prompts.append((f"PROMPT {i + 1:02d} — COLORING PAGE {i:02d}", coloring_prompt(i)))
    prompts.append(("PROMPT 12 — CLOSING PAGE", CLOSING_PROMPT))
    prompts.append(("PROMPT 13 — PRINT GUIDE", PRINT_GUIDE_PROMPT))
    prompts.append(("PROMPT 14 — COLORING REFERENCE SHEET — 2×5", reference_prompt()))
    assert len(prompts) == 14
    return prompts


def render_prompts_md() -> str:
    lines = [
        "# RAXE Coloring Product — Master Prompt Output",
        "",
        "PRODUCT_METADATA",
        f"- Main Category: {MAIN_CATEGORY}",
        f"- Subcategory: {SUBCATEGORY}",
        f"- Author: {AUTHOR}",
        f"- Page Size: {PAGE_SIZE}",
        f"- Coloring Pages: {COLORING_PAGES}",
        f"- Reference Layout: {REFERENCE_LAYOUT}",
        f"- PDF Count: {PDF_COUNT}",
        f"- Total PDF Pages: {TOTAL_PDF_PAGES}",
        f"- Brand: {BRAND} (typographic wordmark — no logo asset supplied)",
        f"- Website: {WEBSITE or 'none configured — omitted, not invented'}",
        "",
    ]
    for heading, text in all_prompts():
        lines += [heading, "", text, ""]
    lines += [
        "---",
        "",
        "## Execution helpers (not counted as prompts)",
        "",
        "Image-editing prompt applied to each finished coloring page (01–10) to produce the",
        "ten coloured reference illustrations for Prompt 14:",
        "",
        colorize_prompt(1).replace("'Kick-Off at the Stadium'", "'<scene title>'"),
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "PROMPTS.md"
    out.write_text(render_prompts_md(), encoding="utf-8")
    prompts = all_prompts()
    print(f"wrote {out} with {len(prompts)} prompts")
    for heading, text in prompts:
        print(f"  {heading}: {len(text)} chars")
