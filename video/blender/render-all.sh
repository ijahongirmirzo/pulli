#!/bin/bash
# Renders the film's Blender shots, skipping finished frames, one job at a time so they
# never compete for the GPU. Then encodes them for the timeline in video/film/assets/render.
cd "$(dirname "$0")/../.."
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
OUT=video/film/assets/render
missing() { for i in $(seq 0 $(($3 - 1))); do [ -s "$OUT/$1/$2-$(printf %03d "$i").png" ] || printf '%s,' "$i"; done; }

list() { python3 -c "print(','.join(str(i) for i in [0]+list(range(19,73))))"; }
for attempt in 1 2 3 4; do
  frames=$(for i in $(list | tr , ' '); do [ -s "$OUT/yank/yank-$(printf %03d "$i").png" ] || printf '%s,' "$i"; done)
  [ -z "$frames" ] && break
  "$BLENDER" -b -P video/blender/yank.py -- --out "$OUT/yank" --screen video/blender/screen.png --frames "${frames%,}" --size 1920 1080 --samples 96 --blur 8 >/tmp/claude/blender-yank.log 2>&1
done
for attempt in 1 2 3 4; do
  frames=$(missing lid lid 48)
  [ -z "$frames" ] && break
  "$BLENDER" -b -P video/blender/lid.py -- --out "$OUT/lid" --screen video/blender/lid-screen.png --frames "${frames%,}" --size 1920 1080 --samples 72 >/tmp/claude/blender-lid.log 2>&1
done

enc="-c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -g 6 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -an"
ffmpeg -v error -y -framerate 60 -start_number 19 -i "$OUT/yank/yank-%03d.png" -frames:v 54 $enc "$OUT/yank.mp4"
python3 - <<'PY'
import os, shutil, subprocess, tempfile
OUT = "video/film/assets/render"
def clip(src, frames, out):
    d = tempfile.mkdtemp(dir="/tmp/claude")
    for i, f in enumerate(frames):
        shutil.copyfile(src % f, f"{d}/f{i:03d}.png")
    subprocess.run(f"ffmpeg -v error -y -framerate 60 -i {d}/f%03d.png -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -g 6 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -an {out}", shell=True, check=True)
    shutil.rmtree(d)
clip(f"{OUT}/yank/yank-%03d.png", [round(72 - 52 * (i / 29) ** 1.5) for i in range(30)], f"{OUT}/replug.mp4")
clip(f"{OUT}/lid/lid-%03d.png", [round(47 - 47 * (1 - (1 - i / 29) ** 2)) for i in range(30)], f"{OUT}/lid-open.mp4")
PY
ffmpeg -v error -y -framerate 60 -start_number 0 -i "$OUT/lid/lid-%03d.png" $enc "$OUT/lid-close.mp4"
sips -s format jpeg -s formatOptions 96 "$OUT/yank/yank-000.png" --out "$OUT/yank-first.jpg" >/dev/null
sips -s format jpeg -s formatOptions 96 "$OUT/yank/yank-072.png" --out "$OUT/yank-last.jpg" >/dev/null
sips -s format jpeg -s formatOptions 96 "$OUT/lid/lid-000.png" --out "$OUT/lid-first.jpg" >/dev/null
sips -s format jpeg -s formatOptions 96 "$OUT/lid/lid-047.png" --out "$OUT/lid-last.jpg" >/dev/null
ls "$OUT/yank" | wc -l; ls "$OUT/lid" | wc -l; ls -la "$OUT"/*.mp4
