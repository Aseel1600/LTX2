#!/usr/bin/env python3
"""Cut vertical 9:16 reels from a (usually horizontal) source video.

Each clip is defined by a global start/end time (seconds) and a list of caption
lines whose times are *relative to the clip start*. Captions are rendered with
libass using an Arabic-capable bold Kufi font, white text with a black outline.
The horizontal frame is kept whole, centered over a blurred copy of itself
("blur fill") so nothing important is cropped away.

Config format (JSON)::

    {
      "src": "source.mp4",
      "out_dir": "reels",
      "font": "/path/to/NotoKufiArabic.ttf",
      "clips": [
        {"name": "reel1", "start": 0.0, "end": 46.0,
         "captions": [{"t0": 0.2, "t1": 4.8, "text": "بدأت الأرض تتهيّأ ..."}]}
      ]
    }

Example
-------
    python make_clips.py reels_config.json
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile


def get_ffmpeg() -> str:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover
        return "ffmpeg"


def ass_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},80,&H00FFFFFF,&H000000FF,&H00101010,&H78000000,1,0,0,0,100,100,0,0,1,5,2,2,70,70,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def write_ass(path: str, captions: list[dict], font: str, margin_v: int) -> None:
    text = ASS_HEADER.format(font=font, margin_v=margin_v)
    for c in captions:
        text += (f"Dialogue: 0,{ass_time(c['t0'])},{ass_time(c['t1'])},"
                 f"Cap,,0,0,0,,{c['text']}\n")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def render_clip(ffmpeg: str, src: str, clip: dict, font: str,
                out_dir: str, margin_v: int, fonts_dir: str | None) -> str:
    name = clip["name"]
    gstart, gend = float(clip["start"]), float(clip["end"])
    dur = gend - gstart
    work = out_dir if os.access(out_dir, os.W_OK) else tempfile.gettempdir()
    ass_path = os.path.join(work, f"{name}.ass")
    write_ass(ass_path, clip.get("captions", []), font, margin_v)

    out = os.path.join(out_dir, f"{name}.mp4")
    sub = f"subtitles={ass_path}"
    if fonts_dir:
        sub += f":fontsdir={fonts_dir}"
    filter_complex = (
        "[0:v]split=2[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,gblur=sigma=30,eq=brightness=-0.20:saturation=0.75[bgb];"
        "[fg]scale=1080:-1:flags=lanczos[fgs];"
        f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2-{margin_v // 2}[ov];"
        f"[ov]{sub}[v]"
    )
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "warning",
        "-ss", str(gstart), "-i", src, "-t", f"{dur:.3f}",
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        out,
    ]
    print(f"\u25b6 rendering {name} ({dur:.1f}s) ...", flush=True)
    subprocess.run(cmd, check=True)
    print(f"  \u2713 {out}", flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="JSON config file")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as fh:
        cfg = json.load(fh)

    src = cfg["src"]
    font = cfg.get("font", "Noto Kufi Arabic")
    out_dir = cfg.get("out_dir", "reels")
    margin_v = int(cfg.get("margin_v", 360))
    os.makedirs(out_dir, exist_ok=True)

    # Default the libass font directory to the bundled fonts/ folder.
    here = os.path.dirname(os.path.abspath(__file__))
    bundled = os.path.join(here, "fonts")
    fonts_dir = cfg.get("fonts_dir", bundled if os.path.isdir(bundled) else None)

    ffmpeg = get_ffmpeg()
    for clip in cfg["clips"]:
        render_clip(ffmpeg, src, clip, font, out_dir, margin_v, fonts_dir)
    print("ALL CLIPS RENDERED")


if __name__ == "__main__":
    main()
