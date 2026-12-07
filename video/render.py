#!/usr/bin/env python3
"""Renders video/trailer.html frame by frame with headless Chromium and encodes it with ffmpeg.

    video/render.py                         the final film: video/out/pulli-trailer.mp4
    video/render.py --scale 1 --fps 30      a quick draft (1080p), video/out/draft.mp4
    video/render.py --stills 5,37.5,62      single frames, video/out/still-*.jpg
    video/render.py --from 36 --to 48       only that stretch, with its sound
"""
import argparse, pathlib, subprocess, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "out"

parser = argparse.ArgumentParser()
parser.add_argument("--scale", type=float, default=2, help="1 is 1080p, 2 is 4K")
parser.add_argument("--fps", type=int, default=60)
parser.add_argument("--from", dest="start", type=float, default=0)
parser.add_argument("--to", dest="end", type=float, default=None)
parser.add_argument("--stills", default=None)
parser.add_argument("--output", default=None)
args = parser.parse_args()
OUT.mkdir(exist_ok=True)

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(args=["--allow-file-access-from-files", "--force-color-profile=srgb", "--disable-lcd-text"])
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=args.scale)
    page.on("console", lambda message: print("page:", message.text) if message.type == "error" else None)
    page.on("pageerror", lambda error: print("page error:", error))
    page.goto((ROOT / "trailer.html").as_uri())
    page.evaluate("window.ready")

    if args.stills:
        for t in args.stills.split(","):
            page.evaluate("t => seek(t)", float(t))
            page.screenshot(path=OUT / f"still-{float(t):06.2f}.jpg", type="jpeg", quality=90)
    else:
        duration = page.evaluate("DURATION")
        end = args.end if args.end is not None else duration
        name = args.output or ("pulli-trailer.mp4" if args.scale >= 2 and args.fps >= 60 and args.end is None and args.start == 0 else "draft.mp4")
        score = OUT / "score.wav"
        sound = ["-ss", str(args.start), "-t", str(end - args.start), "-i", str(score)] if score.exists() else []
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(args.fps), "-i", "-", *sound,
             "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             *(["-c:a", "aac", "-b:a", "320k", "-shortest"] if sound else []), "-movflags", "+faststart", str(OUT / name)],
            stdin=subprocess.PIPE)
        frames = round((end - args.start) * args.fps)
        began = time.time()
        for index in range(frames):
            page.evaluate("t => seek(t)", args.start + index / args.fps)
            encoder.stdin.write(page.screenshot(type="jpeg", quality=98))
            if index % (args.fps * 5) == 0:
                print(f"{index}/{frames} frames, {time.time() - began:.0f} s", flush=True)
        encoder.stdin.close()
        encoder.wait()
        print("wrote", OUT / name)
    browser.close()
