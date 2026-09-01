#!/usr/bin/env python3
"""Viral Shorts Autopilot — builds 3 vertical shorts from the analyzed source.

Pipeline per short:
  * contiguous source windows (cut at verified speech pauses -> clean audio)
  * punch-in zoom sub-clips (hard cuts, anchor L/C/R)
  * 9:16 recompose: blurred-fill background + 1080-wide foreground at y=430
  * kinetic Arabic captions (ASS, Cairo family, libass shaping)
  * synthesized SFX (boom / whoosh / riser) mixed at cut points
  * dialogue cleanup (highpass + afftdn) + EBU R128 loudnorm to -14 LUFS
"""
import subprocess, os, sys

FF = "/home/user/.venv/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2"
SRC = "/tmp/vs_work/proxy.mov"
OUT = "/home/user/LTX2/viral-shorts/out"
FONTSDIR = "/home/user/LTX2/viral-shorts/fonts"
SFXDIR = "/home/user/LTX2/viral-shorts/scripts/sfx"
os.makedirs(OUT, exist_ok=True)

W, H, FG_Y, FG_H = 1080, 1920, 430, 607

STYLES = """
Style: HOOK,CairoViralBlack,116,&H00FFFFFF,&H000000FF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,1,9,0,2,60,60,330,1
Style: EMPH,CairoViralBold,92,&H0000FFFF,&H000000FF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,1,8,0,2,60,60,340,1
Style: RED,CairoViralBlack,110,&H003030FF,&H000000FF,&H00FFFFFF,&HA0000000,0,0,0,0,100,100,0,0,1,9,0,2,60,60,330,1
Style: KICK,CairoViralBold,58,&H004FD2FF,&H000000FF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,1,6,0,8,60,60,150,1
Style: CTA,CairoViralBold,56,&H00FFFFFF,&H000000FF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,1,6,0,2,60,60,210,1
"""

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

SHORTS = {
 "SHORT1": dict(
   segs=[(24.4,27.0,1.00,"C"),(27.0,30.8,1.15,"L"),(30.8,57.5,1.00,"C"),
         (57.5,64.0,1.12,"L"),(64.0,67.7,1.00,"C")],
   awins=[(24.4,67.7)],
   caps=[(0.0,2.6,"KICK","ملحمة حديقة الموت"),
         (0.3,6.4,"HOOK","{\\c&H003030FF&}٢٢ ألف{\\c&H00FFFFFF&} قتيل وشهيد?!"),
         (33.1,35.6,"EMPH","٣ آلاف صحابي"),
         (35.6,37.6,"EMPH","٦ آلاف صحابي"),
         (37.6,39.6,"EMPH","أكثر من ٤٠ ألف!"),
         (39.6,43.3,"RED","مسيلمة الكذاب")],
   sfx=[(2.6,"boom",1.0),(6.4,"whoosh",0.7),(37.6,"riser",0.8),(39.6,"boom",1.0)],
 ),
 "SHORT2": dict(
   segs=[(168.0,172.8,1.00,"C"),(172.8,175.2,1.20,"C"),(175.2,181.5,1.00,"C"),
         (181.5,192.1,1.10,"R"),(196.6,207.1,1.00,"C")],
   awins=[(168.0,192.14),(196.59,207.1)],
   dips=[4],
   caps=[(0.0,3.4,"HOOK","أكذب رجل في التاريخ؟!"),
         (3.4,5.0,"EMPH","مسيلمة بن حبيب الحنفي"),
         (5.0,7.2,"RED","مسيلمة الكذاب"),
         (7.2,9.2,"EMPH","أبو ثمامة"),
         (9.2,11.2,"EMPH","أبو هارون"),
         (11.2,13.4,"EMPH","من قبيلة حنيفة"),
         (13.4,22.0,"KICK","موطنه: اليمامة"),
         (29.6,34.6,"CTA","شاهد القصة كاملة على القناة")],
   sfx=[(0.0,"boom",1.0),(5.0,"whoosh",0.7),(24.1,"boom",0.9)],
 ),
 "SHORT3": dict(
   segs=[(68.9,78.0,1.05,"C"),(78.0,86.9,1.12,"C"),
         (279.2,282.2,1.00,"C"),(282.2,293.0,1.15,"C"),(293.0,300.0,1.00,"C")],
   awins=[(68.9,86.9),(279.2,300.0)],
   dips=[2],  # segment index where a dip-to-black transition starts (boundary)
   caps=[(0.0,2.4,"KICK","حديث عن القرآن الكريم"),
         (0.4,6.0,"HOOK","من قرأ حرفاً من كتاب الله فله حسنة"),
         (6.0,10.0,"EMPH","والحسنة بعشر أمثالها"),
         (10.0,16.0,"EMPH","ألف حرف ولام حرف وميم حرف"),
         (17.8,20.5,"KICK","لكن في اليمامة..."),
         (20.5,24.5,"RED","بيضة؟!"),
         (34.0,38.8,"CTA","شاهد القصة كاملة على القناة")],
   sfx=[(0.0,"boom",0.9),(17.9,"whoosh",0.8),(19.3,"riser",0.7),(20.5,"boom",0.9)],
 ),
}

def build(name, spec):
    segs, awins, caps, sfx = spec["segs"], spec["awins"], spec["caps"], spec["sfx"]
    dips = set(spec.get("dips", []))
    args = [FF, "-y", "-hide_banner", "-loglevel", "error"]
    fc = []
    # video sub-clip inputs
    for i, (a, b, z, anchor) in enumerate(segs):
        args += ["-ss", f"{a}", "-t", f"{b-a:.3f}", "-i", SRC]
    nseg = len(segs)
    # audio window inputs
    for j, (a, b) in enumerate(awins):
        args += ["-ss", f"{a}", "-t", f"{b-a:.3f}", "-vn", "-i", SRC]
    naw = len(awins)
    # sfx inputs
    for k, (t, kind, vol) in enumerate(sfx):
        args += ["-i", f"{SFXDIR}/{kind}.wav"]
    # compose each segment
    vouts = []
    for i, (a, b, z, anchor) in enumerate(segs):
        dur = b - a
        cw, ch = int(1280 / z), int(720 / z)
        x = {"L": 0, "C": (1280 - cw) // 2, "R": 1280 - cw}[anchor]
        y = (720 - ch) // 2
        f = f"[{i}:v]split=2[b{i}][f{i}];"
        f += f"[b{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=26,eq=brightness=-0.22:saturation=0.9[bg{i}];"
        f += f"[f{i}]crop={cw}:{ch}:{x}:{y},scale={W}:{FG_H}[fg{i}];"
        f += f"[bg{i}][fg{i}]overlay=0:{FG_Y}"
        # dip-to-black at segment boundaries
        if i in dips:
            f += f",fade=t=in:st=0:d=0.18"
        if (i + 1) in dips or (i == nseg - 1 and False):
            f += f",fade=t=out:st={dur-0.18:.3f}:d=0.18"
        f += f",drawbox=x=0:y={FG_Y}:w={W}:h={FG_H}:color=white@0.12:t=3[v{i}];"
        fc.append(f)
        vouts.append(f"[v{i}]")
    fc.append("".join(vouts) + f"concat=n={nseg}:v=1:a=0[vc];")
    # audio windows concat
    if naw > 1:
        ains = "".join(f"[{nseg + j}:a]" for j in range(naw))
        fc.append(f"{ains}concat=n={naw}:v=0:a=1[ac];")
        achain = "[ac]"
    else:
        achain = f"[{nseg}:a]"
    fc.append(f"{achain}highpass=f=90,afftdn=nr=10:nf=-30[ad];")
    # sfx mixing
    total = sum(b - a for a, b, *_ in segs)
    mix_in = "[ad]"
    for k, (t, kind, vol) in enumerate(sfx):
        idx = nseg + naw + k
        fc.append(f"[{idx}:a]volume={vol},adelay={int(t*1000)}|{int(t*1000)},apad=whole_dur={total:.2f}[s{k}];")
        mix_in += f"[s{k}]"
    fc.append(f"{mix_in}amix=inputs={1+len(sfx)}:normalize=0,alimiter=limit=0.5[am];")
    # captions
    ass_path = f"/tmp/vs_work/{name}.ass"
    with open(ass_path, "w") as fh:
        fh.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n")
        fh.write("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
        fh.write(STYLES)
        fh.write("\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
        for (t0, t1, st, txt) in caps:
            fh.write(f"Dialogue: 0,{ts(t0)},{ts(t1)},{st},,0,0,0,,{txt}\n")
    fc.append(f"[vc]ass={ass_path}:fontsdir={FONTSDIR}[vo]")
    args += ["-filter_complex", "".join(fc), "-map", "[vo]", "-map", "[am]",
             "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
             "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", f"{OUT}/{name}.mp4"]
    print("running", name, "...")
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-4000:])
        sys.exit(1)
    print(name, "done")

def final_gain(path):
    """Constant-gain normalize to -14 LUFS (measured), peak-safe."""
    import re as _re
    m = subprocess.run([FF,"-hide_banner","-i",path,"-af",
        "ebur128=framelog=quiet,volumedetect","-f","null","-"],capture_output=True,text=True)
    I = float(_re.search(r"^\s*I:\s+(-?[\d.]+) LUFS", m.stderr, _re.M).group(1))
    pk = float(_re.search(r"max_volume:\s+(-?[\d.]+) dB", m.stderr).group(1))
    gain = -14.0 - I
    if pk + gain > -1.0:
        gain = -1.0 - pk
    r = subprocess.run([FF,"-y","-hide_banner","-loglevel","error","-i",path,
        "-c:v","copy","-af",f"volume={gain:.2f}dB,alimiter=level=disabled:limit=0.89",
        "-c:a","aac","-b:a","192k","-ar","48000",path+".tmp.mp4"],capture_output=True,text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:]); sys.exit(1)
    os.replace(path+".tmp.mp4", path)
    print(f"gain {gain:+.2f} dB applied -> {path}")

for name, spec in SHORTS.items():
    build(name, spec)
    final_gain(f"{OUT}/{name}.mp4")
print("ALL BUILT")
