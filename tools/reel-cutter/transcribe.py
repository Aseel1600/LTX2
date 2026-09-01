#!/usr/bin/env python3
"""Transcribe a video/audio file offline with whisper.cpp and emit timed segments.

The output JSON is a list of {"t0", "t1", "text"} (seconds) that you hand-edit
to fix recognition errors, then feed to ``make_clips.py``.

Example
-------
    python transcribe.py source.mp4 --model ggml-small.bin --lang ar \
        --out segments.json

Dependencies: pywhispercpp, imageio-ffmpeg (or a system ffmpeg on PATH).
The model is a whisper.cpp ``ggml-*.bin`` file (e.g. ``ggml-small.bin``).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile


def get_ffmpeg() -> str:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover - fall back to a system ffmpeg
        return "ffmpeg"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="input video or audio file")
    ap.add_argument("--model", required=True, help="whisper.cpp ggml model (.bin)")
    ap.add_argument("--lang", default="ar", help="language code (default: ar)")
    ap.add_argument("--out", default="segments.json", help="output JSON path")
    ap.add_argument("--threads", type=int, default=8)
    args = ap.parse_args()

    ffmpeg = get_ffmpeg()
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav = tmp.name
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
         "-i", args.src, "-ac", "1", "-ar", "16000", "-vn", wav],
        check=True,
    )

    from pywhispercpp.model import Model

    model = Model(args.model, print_realtime=False, print_progress=False,
                  n_threads=args.threads, language=args.lang)
    segs = model.transcribe(wav, max_len=42, split_on_word=True)

    out = [
        {"t0": round(s.t0 / 100.0, 2), "t1": round(s.t1 / 100.0, 2),
         "text": s.text.strip()}
        for s in segs
    ]
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"wrote {len(out)} segments -> {args.out}")


if __name__ == "__main__":
    main()
