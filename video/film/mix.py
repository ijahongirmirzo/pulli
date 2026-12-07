#!/usr/bin/env python3
"""Cuts Bulletin World (Out To The World, Epidemic Sound) to the film and lays the effects on it.

The track is 120 BPM with downbeats at 1.877 + 2k seconds. Film time maps to the track by two
offsets, on bar lines. The music stops dead on each attack and comes back on a beat.
    python3 mix.py    writes assets/music/mix.wav
"""
import pathlib, subprocess, wave
import numpy as np

HERE = pathlib.Path(__file__).parent
RATE = 48000
LENGTH = 58.0

def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(float)

track = load(HERE / "assets/music/full.wav")
size = int(LENGTH * RATE)
music = np.zeros((size, 2))
# Film 0-34 is the track from its tense section; film 34 jumps to its last build and big ending.
for start, end, offset in ((0, 34, 7.877), (34, LENGTH, 129.877)):
    a, b = int(start * RATE), int(end * RATE)
    source = int((start + offset) * RATE)
    chunk = track[source:source + b - a]
    music[a:a + len(chunk)] = chunk

# The silences: the attack lands, the music stops, and it returns on a beat.
for stop, back in ((16.6, 21), (24.4, 26), (29.72, 31), (33.97, 35)):
    a, b, fade = int(stop * RATE), int(back * RATE), int(.012 * RATE)
    music[a:b] = 0
    music[a - fade:a] *= np.linspace(1, 0, fade)[:, None]
    music[b:b + fade] *= np.linspace(0, 1, fade)[:, None]
out = music * .82

def hit(name, at, gain):
    sound = load(HERE / name)
    peak = np.max(np.abs(sound)) or 1
    a = int(at * RATE)
    out[a:a + len(sound)] += sound[:size - a] / peak * gain

for at in (1.25, 2.85, 4.05):
    hit("assets/sfx/error.mp3", at, .22)
hit("assets/music/fx-unplug.wav", 16.57, .85)
hit("assets/sfx/pause.wav", 16.72, .3)
hit("assets/music/fx-plug.wav", 20.72, .85)
hit("assets/sfx/connect.wav", 20.8, .3)
hit("assets/music/fx-lid.wav", 24.34, .9)
for at in (29.7, 30.58, 33.96):
    hit("assets/sfx/click.mp3", at, .45)
hit("assets/sfx/done.wav", 41.75, .4)
hit("assets/sfx/click.mp3", 12.0, .45)

out = np.tanh(out * 1.7) * .95   # Soft limit: brings the quiet film up without clipping.
peak = np.max(np.abs(out))
out = out / peak * .89
with wave.open(str(HERE / "assets/music/mix.wav"), "wb") as file:
    file.setnchannels(2); file.setsampwidth(2); file.setframerate(RATE)
    file.writeframes((out * 32767).astype(np.int16).tobytes())
print("peak was", round(peak, 3))
