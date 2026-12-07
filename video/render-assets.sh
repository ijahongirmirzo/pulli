#!/bin/bash
# Renders everything the trailer's timeline shows, from the app itself: real screens from its sample
# data (--snapshot, --readme-frames) and the 3D phone (--trailer-art). Output: video/assets/.
set -euo pipefail
cd "$(dirname "$0")/.."

swift build --product Pulli 2>/dev/null | tail -1
app=.build/debug/Pulli
rm -rf video/assets
mkdir -p video/assets/art video/assets/ui video/assets/flow

"$app" --trailer-art video/assets/art
PULLI_SNAPSHOT_SCALE=3 PULLI_README_DENSITY=4 "$app" --readme-frames video/assets/flow
PULLI_SNAPSHOT_SCALE=3 "$app" --snapshot video/assets/ui
rm -f video/assets/flow/*-light.png video/assets/ui/*-light.png

# JPEGs decode faster than PNGs, frame after frame. The window screens have no transparency.
for file in video/assets/flow/*.png video/assets/ui/*.png; do
    case "$file" in */menubar*|*/icon*) continue ;; esac
    sips -s format jpeg -s formatOptions 95 "$file" --out "${file%.png}.jpg" >/dev/null
    rm "$file"
done
du -sh video/assets
