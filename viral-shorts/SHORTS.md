# Viral Shorts Autopilot — Deliverables

Source: `source/source.mp4` — "مسيلمة الكذاب | ملحمة حديقة الموت | أنس آكشن" (5:00, 1280×720@50fps, Arabic narration).
Outputs: `out/SHORT1.mp4`, `out/SHORT2.mp4`, `out/SHORT3.mp4` — 1080×1920 (9:16), 30 fps, H.264 + AAC, −14 LUFS.
Pipeline: `scripts/build_shorts.py` (reproducible; fonts in `fonts/`, SFX in `scripts/sfx/`).

## Analysis summary (source timeline)

| Range | Content |
|---|---|
| 0–25s | Cold-open montage: battlefield aftermath, army aerials, studio narrator |
| 25–30s | Narrator hook line + caption "٢٢ ألف قتيل وشهيد" |
| 30–58s | Battle montage (swords, cavalry, shields) |
| 58–68s | Numbers captions "٣ آلاف صحابي / ٦ آلاف صحابي / أكثر من ٤٠ ألف" → "مسيلمة الكذاب" reveal |
| 68–87s | Red hadith board (Quran letters hadith, calligraphy) |
| 80–151s | **Sponsor ad block — excluded from all shorts** |
| 152–168s | Story restart, name calligraphy |
| 168–182s | Silhouette dossier: real name + epithets + kunyas + tribe |
| 182–197s | Map of Arabia → اليمامة |
| 197–240s | B&W Yamama establishing (city, palms, market, caravan) |
| 240–280s | B&W story scenes (divination stones, scribe) |
| 280–300s | Egg cinematic (absurd-claim visual) + narrator |

Cuts placed at verified speech pauses (silencedetect), so narration stays sentence-clean.

## SHORT 1 — "The Numbers" (viral/curiosity)
- **Source timestamps:** 24.4–67.7 (single continuous window)
- **Final duration:** 43.4 s
- **Hook:** "٢٢ ألف قتيل وشهيد?!" — kinetic caption on screen from 0.3 s, spoken line lands at ~2.6 s over punch-in.
- **Editing strategy:** opens mid-story on the death-toll line → battle montage carries momentum → stacked army-number captions → payoff reveal "مسيلمة الكذاب" over the lone-figure cinematic (loops back to the hook on replay). Punch-ins at 27.0/57.5 (left-anchored to protect burned captions), boom/whoosh/riser SFX at cut points, blurred-fill 9:16 recompose.

## SHORT 2 — "The Dossier" (character/identity)
- **Source timestamps:** 168.0–192.1 + 196.6–207.1 (jump cut at 192.1→196.6 pause pair)
- **Final duration:** 34.7 s
- **Hook:** "أكذب رجل في التاريخ?!" over the red-sky silhouette.
- **Editing strategy:** identity-card reveal rhythm — silhouette → real name → epithet "الكذاب" (punch-in + boom) → stacked kunyas (أبو ثمامة / أبو هارون) → tribe → map zoom to اليمامة → B&W city reveal. Ends with follow CTA.

## SHORT 3 — "The Contrast" (value + absurdity / comment-bait)
- **Source timestamps:** 68.9–86.9 + 279.2–300.0 (dip-to-black at the join)
- **Final duration:** 38.9 s
- **Hook:** the red calligraphy hadith board with kinetic phrase highlights ("من قرأ حرفاً…", "والحسنة بعشر أمثالها", "ألف حرف ولام حرف وميم حرف").
- **Editing strategy:** beauty-of-the-Quran hadith first (value), then hard contrast cut to the absurd egg cinematic with the deadpan "بيضة؟!" reaction caption — the juxtaposition drives comments/shares. Ends with follow CTA.

## Technical QC (measured, not assumed)
- Durations 43.4 / 34.7 / 38.9 s (30–45 s ✓)
- 1080×1920, 9:16 DAR, 30 fps, yuv420p, faststart ✓
- Integrated loudness −14.4 / −14.3 / −14.5 LUFS, peaks ≤ −0.8 dBFS ✓
- Captions: Arabic Cairo (Black/Bold) via libass (fribidi shaping), bottom-third above UI zones, top kicker below status-bar zone ✓
- No ad footage, no misleading reordering inside any window ✓
