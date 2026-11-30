#!/usr/bin/env python3
"""Build the final challenge video locally from REAL recordings, never simulated footage.

Example:
  python3 submission/build_final_demo.py \
    --demo /home/rlopez/uipath_submission_assets/inneros_uipath_demo_walkthrough.mp4 \
    --presenter /home/rlopez/uipath_submission_assets/rafa_white_polo.mp4 \
    --intro-voice /home/rlopez/uipath_submission_assets/intro_es.wav \
    --outro-voice /home/rlopez/uipath_submission_assets/outro_es.wav \
    --output /home/rlopez/uipath_submission_assets/InnerOS_UiPath_Maestro_FINAL.mp4

Presenter: a licensed, genuine recording of Rafael Lopez in a white polo.
Voiceovers must be supplied in advance; this script DOES NOT impersonate anyone.
The presenter source is deliberately muted so unrelated old dialogue is never misrepresented.
"""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
]
W, H, FPS = 1920, 1080, 30

def run(*args):
    subprocess.run(args, check=True)

def probe(p):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-show_format",
                                  "-show_streams", "-of", "json", str(p)])
    return json.loads(raw)

def text_filter(font, title, sub):
    # Use textfile so arbitrary apostrophes/colons never break drawtext escaping.
    return (
      f"drawtext=fontfile='{font}':textfile='{title}':fontsize=57:"
      "fontcolor=white:x=105:y=H-230:box=1:boxcolor=0x0c1d2c@0.83:boxborderw=25,"
      f"drawtext=fontfile='{font}':textfile='{sub}':fontsize=30:"
      "fontcolor=0x9de7e2:x=130:y=H-125"
    )

def make_bookend(source, voice, dest, duration, title, subtitle, working, font, from_end=False):
    tf = working / ("title_"+dest.stem+".txt")
    sf = working / ("subtitle_"+dest.stem+".txt")
    tf.write_text(title, encoding="utf-8")
    sf.write_text(subtitle, encoding="utf-8")
    meta = probe(source)
    vd = float(meta["format"]["duration"])
    seek = max(0, vd-duration) if from_end else 0
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
          f"crop={W}:{H},fps={FPS},format=yuv420p,")
    vf += text_filter(font, tf, sf)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-ss", str(seek), "-stream_loop", "-1", "-i", str(source)]
    if voice:
        cmd += ["-i", str(voice)]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
    cmd += ["-t", str(duration), "-vf", vf]
    if voice:
        cmd += ["-filter_complex", f"[1:a]apad,atrim=0:{duration},aresample=48000[a]",
                "-map", "0:v:0", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v:0", "-map", "1:a:0"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest", str(dest)]
    run(*cmd)

def normalize_demo(source, dest):
    run("ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(source),
        "-map","0:v:0","-map","0:a:0",
        "-vf",f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
              f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,fps={FPS},format=yuv420p",
        "-c:v","libx264","-preset","medium","-crf","19",
        "-c:a","aac","-b:a","192k","-ar","48000","-ac","2",
        "-movflags","+faststart",str(dest))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--demo",required=True,type=pathlib.Path)
    p.add_argument("--presenter",required=True,type=pathlib.Path)
    p.add_argument("--intro-voice",type=pathlib.Path)
    p.add_argument("--outro-voice",type=pathlib.Path)
    p.add_argument("--output",required=True,type=pathlib.Path)
    args=p.parse_args()
    for f in (args.demo,args.presenter,args.intro_voice,args.outro_voice):
        if f and not f.is_file(): raise SystemExit(f"Missing source: {f}")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("ffmpeg and ffprobe required")
    font=next((x for x in FONT_CANDIDATES if os.path.isfile(x)),None)
    if not font: raise SystemExit("No font found; install fonts-dejavu-core")
    demo_meta=probe(args.demo)
    if not any(x["codec_type"]=="audio" for x in demo_meta["streams"]):
        raise SystemExit("Base demo has no audio: review first; no silent video.")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="uipath-video-") as temp:
        d=pathlib.Path(temp)
        intro=d/"intro.mp4"; base=d/"base.mp4"; outro=d/"outro.mp4"
        make_bookend(args.presenter,args.intro_voice,intro,15,
                      "Rafael López | CEO, InnerChispa LLC",
                      "InnerOS × UiPath Maestro | Local AI + Human Oversight",
                      d,font)
        normalize_demo(args.demo,base)
        make_bookend(args.presenter,args.outro_voice,outro,12,
                      "InnerChispa",
                      "Local AI. Human approval. Verifiable outcomes.",
                      d,font,from_end=True)
        filelist=d/"concat.txt"
        filelist.write_text("".join(f"file '{f}'\n" for f in [intro,base,outro]))
        run("ffmpeg","-y","-hide_banner","-loglevel","error",
            "-f","concat","-safe","0","-i",str(filelist),"-c","copy",
            "-movflags","+faststart",str(args.output))
    output_meta=probe(args.output)
    duration=float(output_meta["format"]["duration"])
    if duration>420: raise SystemExit(f"Too long: {duration:.2f}s > 420s")
    sha=hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(json.dumps({"file":str(args.output),"duration_seconds":duration,
                      "size_bytes":args.output.stat().st_size,"sha256":sha},indent=2))
    print("NEXT: visually inspect full video, verify narration/subtitles, upload to YouTube Studio as Unlisted.")

if __name__=="__main__": main()
