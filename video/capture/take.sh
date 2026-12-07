#!/bin/bash
# One filmed take of the real app on its simulated phone. Press Copy in the window when asked; the
# rest follows the bytes on disk: cable out and back, two force-quits, phone locked, to the end.
cd "$(dirname "$0")/../.."
HOME_DIR=/tmp/claude/pulli-home; CUE=/tmp/claude/pulli-cue; OUT=/tmp/claude/take; REC=/tmp/claude/record-window
TOTAL=$((1462 * 1024))   # Camera: 1.46 GB, in KB.
mkdir -p "$OUT"
done_kb() { du -sk "$HOME_DIR/Downloads" 2>/dev/null | cut -f1; }
wait_for() { while [ "$(done_kb)" -lt "$1" ]; do sleep 0.1; done; }
app() { video/capture/launch.sh >/tmp/claude/pulli.log 2>&1 & APP=$!; }
stop() { touch "$OUT/$1.mov.stop"; wait "$2"; }

pkill -9 -f 'build/Pulli.app/Contents/MacOS/Pulli' 2>/dev/null
sleep 1
rm -rf "$HOME_DIR"; echo in > "$CUE"
app; sleep 5
"$REC" pulli 300 "$OUT/take1.mov" & R=$!
echo "PRESS COPY NOW"
wait_for 2000
echo copying
wait_for $((TOTAL * 62 / 100)); echo out > "$CUE"; echo cable out; sleep 6
echo in > "$CUE"; echo cable in
wait_for $((TOTAL * 80 / 100)); sleep 0.5
stop take1 $R; kill -9 $APP; echo killed once; sleep 2
export PULLI_START_ON_COPIES=1
app
"$REC" pulli 120 "$OUT/take2.mov" & R=$!
wait_for $((TOTAL * 88 / 100))
stop take2 $R; kill -9 $APP; echo killed twice; sleep 2
app
"$REC" pulli 120 "$OUT/take3.mov" & R=$!
wait_for $((TOTAL * 94 / 100)); echo lock > "$CUE"; echo locked; sleep 5
echo unlock > "$CUE"; echo unlocked
wait_for $((TOTAL * 99 / 100)); sleep 12
stop take3 $R
echo TAKE DONE
ls -la "$OUT"
