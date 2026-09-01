# reel-cutter

Cut long-form videos into short **9:16 vertical clips** (Reels / TikTok /
Shorts) with **burned-in Arabic captions**. Fully offline — speech-to-text runs
locally with [whisper.cpp](https://github.com/ggerganov/whisper.cpp).

## What it does

1. **Transcribe** a video locally (`transcribe.py`) → timed segments JSON.
2. **Hand-edit** the segments to fix recognition errors and pick clip windows.
3. **Render** 9:16 reels (`make_clips.py`): the original frame is kept whole
   and centered over a blurred, dimmed copy of itself ("blur fill"), with
   bold white Kufi captions + black outline burned in via libass.

## Install

```bash
python -m venv .venv && . .venv/bin/activate
pip install pywhispercpp imageio-ffmpeg
# or use a system ffmpeg on PATH.
```

A whisper.cpp model (`ggml-*.bin`) is needed for transcription. `small`
(`ggml-small.bin`, ~487 MB) gives good Arabic. Media/model binaries are not
committed here; place `source.mp4` and the model next to the scripts.

## Usage

```bash
# 1. transcribe (creates segments.json with {"t0","t1","text"})
python transcribe.py source.mp4 --model ggml-small.bin --lang ar --out segments.json

# 2. edit segments.json (fix wording), then describe clips in a config
#    (see examples/musaylama_5min_config.json). Caption times are relative to
#    the clip start; clip start/end are global seconds in source.mp4.

# 3. render
python make_clips.py examples/musaylama_5min_config.json
```

Output is H.264/AAC `.mp4` at 1080×1920, 30 fps, `+faststart` — ready to
upload directly.

## Config

```jsonc
{
  "src": "source.mp4",        // input video
  "out_dir": "reels",         // output folder
  "font": "Noto Kufi Arabic", // must match a name fonts/ can resolve
  "margin_v": 360,            // caption distance from bottom (libass units)
  "clips": [
    {
      "name": "reel1",
      "start": 0.0,           // global start (s)
      "end": 46.0,            // global end (s)  -> 46 s clip
      "captions": [
        {"t0": 0.2, "t1": 4.8, "text": "بدأت الأرض تتهيّأ …"}
      ]
    }
  ]
}
```

Captions are rendered with libass/ASS, so Arabic shaping, joining and vowels
work correctly. `fonts/NotoKufiArabic.ttf` is bundled (SIL OFL 1.1); pass the
directory to fontconfig via the `subtitles` filter automatically — if your
build ignores it, install the font system-wide.

## Notes / tips

- **Caption timing:** always audit auto-transcribed timings against the audio
  (whisper segment boundaries can drift a few seconds). Short, punchy lines
  that follow the speech beat read best on reels.
- **Pick self-contained moments** with a hook in the first 2 seconds.
- Cut at natural sentence/music boundaries, never mid-word.
- Blur-fill keeps on-screen speakers/animation fully visible; adjust
  `margin_v` and the `-150`-style vertical offset in `render_clip` if you want
  the caption higher/lower.
- 720p source is plenty for a 1080-wide blurred-background 9:16 output.

## Layout

```
reel-cutter/
├── transcribe.py                      # offline whisper.cpp -> segments.json
├── make_clips.py                      # segments/config -> 9:16 captioned mp4
├── fonts/NotoKufiArabic.ttf           # bundled Arabic display font (OFL)
└── examples/musaylama_5min_config.json
```

Large binaries (`source.mp4`, the whisper model, rendered `.mp4` reels) are
intentionally not committed — this repo's `.gitattributes` routes media
through Git LFS / `.gitignore`; regenerate outputs with the commands above.
