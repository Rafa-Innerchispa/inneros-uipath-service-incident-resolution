#!/usr/bin/env python3
"""Build the final challenge video locally from REAL recordings, never simulated footage.

Example:
  python3 submission/build_final_demo.py \
    --demo /home/rlopez/uipath_submission_assets/inneros_uipath_demo_walkthrough.mp4 \
    --presenter submission/assets/rafael_polo_blanco_heygen.mp4 \
    --intro-voice submission/assets/intro_es.mp3 \
    --outro-voice submission/assets/outro_es.mp3 \
    --output submission/inneros_uipath_maestro_final_demo.mp4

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
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SUBMISSION_DIR = BASE_DIR / "submission"
ASSETS_DIR = SUBMISSION_DIR / "assets"
BUILD_DIR = SUBMISSION_DIR / "_build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_PRESENTER = ASSETS_DIR / "rafael_polo_blanco_heygen.mp4"
DEFAULT_INTRO = ASSETS_DIR / "intro_es.mp3"
DEFAULT_OUTRO = ASSETS_DIR / "outro_es.mp3"
DEFAULT_DEMO = Path("/home/rlopez/uipath_submission_assets/inneros_uipath_demo_walkthrough.mp4")
DEFAULT_OUTPUT = SUBMISSION_DIR / "inneros_uipath_maestro_final_demo.mp4"

PUBLIC_EVIDENCE_DIR = Path("/home/rlopez/inneros/inneros_core/var/evidence")
ASSETS_OUTPUT_DIR = Path("/home/rlopez/uipath_submission_assets")

W, H, FPS = 1920, 1080, 25

def run(*args):
    subprocess.run(args, check=True)

def probe(p):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format",
        "-show_streams", "-of", "json", str(p)
    ])
    return json.loads(raw)

def get_duration(file_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(file_path)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, check=True)
    return float(res.stdout.strip())

def main():
    p = argparse.ArgumentParser(description="Assemble definitive InnerOS UiPath Maestro hackathon video")
    p.add_argument("--demo", default=DEFAULT_DEMO, type=pathlib.Path)
    p.add_argument("--presenter", default=DEFAULT_PRESENTER, type=pathlib.Path)
    p.add_argument("--intro-voice", default=DEFAULT_INTRO, type=pathlib.Path)
    p.add_argument("--outro-voice", default=DEFAULT_OUTRO, type=pathlib.Path)
    p.add_argument("--output", default=DEFAULT_OUTPUT, type=pathlib.Path)
    args = p.parse_args()

    for f in (args.demo, args.presenter, args.intro_voice, args.outro_voice):
        if f and not f.is_file():
            raise SystemExit(f"Missing source file: {f}")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("ffmpeg and ffprobe required")

    intro_dur = get_duration(args.intro_voice)
    outro_dur = get_duration(args.outro_voice)
    demo_dur = get_duration(args.demo)

    print("=== Step 1: Validating Input Assets ===")
    print(f"Presenter Video (Rafael White Polo) : {args.presenter}")
    print(f"Intro Spanish Audio                 : {intro_dur:.2f}s")
    print(f"Core E2E Demo Video                 : {demo_dur:.2f}s")
    print(f"Outro Spanish Audio                 : {outro_dur:.2f}s")
    print(f"Target Total Duration               : {intro_dur + demo_dur + outro_dur:.2f}s ({(intro_dur + demo_dur + outro_dur)/60:.2f} min)")

    # 1. Part 1 (Intro)
    part1_mp4 = BUILD_DIR / "part1_intro.mp4"
    print(f"\n=== Step 2: Rendering Part 1 (Intro, {intro_dur:.2f}s) ===")
    cmd_part1 = [
        "ffmpeg", "-y",
        "-ss", "0", "-t", str(intro_dur), "-i", str(args.presenter),
        "-i", str(args.intro_voice),
        "-filter_complex",
        "[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0a0e14,"
        "drawbox=y=0:color=black@0.70:width=iw:height=85:t=fill,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='INNEROS SERVICE INCIDENT RESOLUTION':fontcolor=white@0.8:fontsize=20:x=45:y=18,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='UIPATH MAESTRO AUTOMATE CHALLENGE 2026':fontcolor=#38bdf8:fontsize=24:x=45:y=45,"
        "drawbox=y=ih-75:color=black@0.65:width=iw:height=75:t=fill,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Rafael Lopez | CEO & Founder InnerChispa AI Labs':fontcolor=white@0.9:fontsize=20:x=45:y=h-50,"
        "format=yuv420p[v]",
        "-map", "[v]",
        "-map", "1:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest",
        str(part1_mp4)
    ]
    run(*cmd_part1)
    print(f"Part 1 ready: {part1_mp4} ({get_duration(part1_mp4):.2f}s)")

    # 2. Part 2 (Demo)
    part2_mp4 = BUILD_DIR / "part2_e2e.mp4"
    if not part2_mp4.is_file() or os.path.getsize(part2_mp4) < 1000:
        print(f"\n=== Step 3: Normalizing Part 2 (Demo, {demo_dur:.2f}s) ===")
        cmd_part2 = [
            "ffmpeg", "-y",
            "-i", str(args.demo),
            "-filter_complex",
            "[0:v]scale=1920:1080,format=yuv420p[v];[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a]",
            "-map", "[v]",
            "-map", "[a]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(part2_mp4)
        ]
        run(*cmd_part2)
    print(f"Part 2 ready: {part2_mp4} ({get_duration(part2_mp4):.2f}s)")

    # 3. Part 3 (Outro)
    part3_mp4 = BUILD_DIR / "part3_outro.mp4"
    print(f"\n=== Step 4: Rendering Part 3 (Outro, {outro_dur:.2f}s) ===")
    cmd_part3 = [
        "ffmpeg", "-y",
        "-ss", "50", "-t", str(outro_dur), "-i", str(args.presenter),
        "-i", str(args.outro_voice),
        "-filter_complex",
        "[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0a0e14,"
        "drawbox=y=0:color=black@0.70:width=iw:height=85:t=fill,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='INNEROS & UIPATH MAESTRO 2026':fontcolor=white@0.8:fontsize=20:x=45:y=18,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='SOBERANÍA LOCAL + GOBERNANZA EN ACTION CENTER':fontcolor=#10b981:fontsize=24:x=45:y=45,"
        "drawbox=y=ih-75:color=black@0.65:width=iw:height=75:t=fill,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='InnerChispa AI Labs | https://mcp.pcdoctor.ai/uipath/mission-control-v2':fontcolor=white@0.9:fontsize=20:x=45:y=h-50,"
        "format=yuv420p[v]",
        "-map", "[v]",
        "-map", "1:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest",
        str(part3_mp4)
    ]
    run(*cmd_part3)
    print(f"Part 3 ready: {part3_mp4} ({get_duration(part3_mp4):.2f}s)")

    # 4. Concat All Parts
    print("\n=== Step 5: Assembling Final MP4 via Concat Stream Copy ===")
    concat_txt = BUILD_DIR / "concat_parts.txt"
    with open(concat_txt, "w") as f:
        f.write(f"file '{part1_mp4}'\n")
        f.write(f"file '{part2_mp4}'\n")
        f.write(f"file '{part3_mp4}'\n")

    cmd_concat = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_txt),
        "-c", "copy",
        str(args.output)
    ]
    run(*cmd_concat)

    # 5. Distribute
    print("\n=== Step 6: Distributing Final Deliverables ===")
    PUBLIC_EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    target_public_mp4 = PUBLIC_EVIDENCE_DIR / "inneros_uipath_maestro_final_demo.mp4"
    target_legacy_mp4 = PUBLIC_EVIDENCE_DIR / "inneros-uipath-maestro-challenge-20261119-final.mp4"
    target_assets_mp4 = ASSETS_OUTPUT_DIR / "inneros_uipath_maestro_final_demo.mp4"
    workspace_screenshots_mp4 = BASE_DIR / "docs" / "screenshots" / "demo_walkthrough.mp4"

    shutil.copy2(str(args.output), str(target_public_mp4))
    shutil.copy2(str(args.output), str(target_legacy_mp4))
    shutil.copy2(str(args.output), str(target_assets_mp4))
    shutil.copy2(str(args.output), str(workspace_screenshots_mp4))

    final_dur = get_duration(args.output)
    final_size_mb = os.path.getsize(args.output) / (1024 * 1024)

    print("\n=======================================================")
    print(f"SUCCESS: Final Video Built: {args.output}")
    print(f"Duration : {final_dur:.2f}s ({final_dur/60:.2f} min)")
    print(f"File Size: {final_size_mb:.2f} MB")
    print(f"Public Download URL 1: https://mcp.pcdoctor.ai/uipath/demo_walkthrough.mp4")
    print(f"Public Download URL 2: https://mcp.pcdoctor.ai/uipath/download/inneros_uipath_maestro_final_demo.mp4")
    print("=======================================================")

if __name__ == "__main__":
    main()
