#!/usr/bin/env python3
"""The trailer's music and sound, synthesised from nothing, so there is no licence to worry about.

Written on the same 120 BPM grid as trailer.html (a bar is 2 s). The app's own sound cues mark the
story: connect when the phone is found, pause when the cable comes out, done at the end.

    video/score.py     writes video/out/score.wav
"""
import pathlib, wave
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
RATE = 44100
LENGTH = 94.0
SIZE = int(LENGTH * RATE)
random = np.random.default_rng(7)

CHORDS = [[57, 60, 64, 72], [53, 57, 60, 69], [48, 55, 64, 72], [55, 59, 62, 71]]  # Am F C G
BASS = [33, 29, 36, 31]
LIFT = [[60, 64, 67, 76], [55, 59, 62, 74], [57, 60, 64, 76], [53, 57, 60, 77]]    # C G Am F


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def bus():
    return np.zeros((SIZE, 2))


def place(target, signal, start, pan=0.0, gain=1.0):
    begin = int(start * RATE)
    end = min(SIZE, begin + len(signal))
    if end <= begin:
        return
    left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    target[begin:end, 0] += signal[:end - begin] * left * gain
    target[begin:end, 1] += signal[:end - begin] * right * gain


def tone(freq, seconds, harmonics, tilt, attack=0.005, decay=None, brightness=0.0):
    """Additive: a saw-like stack whose top falls away first, like a closing filter."""
    t = np.arange(int(seconds * RATE)) / RATE
    wave_ = np.zeros_like(t)
    phase = random.uniform(0, 6.28)
    for k in range(1, harmonics + 1):
        if freq * k > 16000:
            break
        wave_ += np.sin(2 * np.pi * freq * k * t + phase * k) / k ** tilt * np.exp(-brightness * (k - 1) * t)
    envelope = np.minimum(t / attack, 1.0)
    if decay:
        envelope = envelope * np.exp(-t / decay)
    release = np.minimum((seconds - t) / min(0.03, seconds / 2), 1.0)
    return wave_ * envelope * release


def pad(target, chord, start, seconds, level):
    for index, note in enumerate(chord):
        for detune, pan in ((-0.07, -0.6), (0.07, 0.6)):
            sound = tone(hz(note + detune), seconds + 0.9, 6, 1.9, attack=0.5)
            sound[-int(1.2 * RATE):] *= np.linspace(1, 0, int(1.2 * RATE))
            place(target, sound, start, pan * (1 if index % 2 else -1), level / 5)


def pluck(target, note, start, level, pan=0.0, decay=0.22):
    place(target, tone(hz(note), decay * 4, 8, 1.3, attack=0.003, decay=decay, brightness=7), start, pan, level)


def bass(target, note, start, level, seconds=0.24):
    sound = tone(hz(note), seconds, 6, 1.4, attack=0.004, decay=0.16, brightness=7) * 0.5
    sound += tone(hz(note), seconds, 1, 1, attack=0.004) * 1.15  # The sub: what makes it feel big.
    place(target, sound, start, 0, level)


def kick(target, start, level=1.0):
    t = np.arange(int(0.34 * RATE)) / RATE
    phase = 2 * np.pi * (46 * t + 18 * (1 - np.exp(-t * 34)))
    place(target, np.sin(phase) * np.exp(-t * 7) * 1.25 + 0.25 * np.exp(-t * 380) * random.normal(size=len(t)), start, 0, level)


def noise(seconds, decay, bright=2):
    t = np.arange(int(seconds * RATE)) / RATE
    sound = random.normal(size=len(t) + bright)
    return np.diff(sound, n=bright) * np.exp(-t / decay)


def riser(target, start, seconds, level):
    t = np.arange(int(seconds * RATE)) / RATE
    x = t / seconds
    sound = np.diff(random.normal(size=len(t) + 1)) * x ** 3 * 0.35
    sound += np.sin(2 * np.pi * np.cumsum(90 + 1500 * x ** 3) / RATE) * x ** 3 * 0.25
    place(target, sound, start, 0, level)


def impact(target, start, level):
    t = np.arange(int(2.6 * RATE)) / RATE
    sound = np.sin(2 * np.pi * (40 * t + 12 * (1 - np.exp(-t * 16)))) * np.exp(-t * 2.4)
    sound += noise(2.6, 0.32, 1) * 0.3
    place(target, sound, start, 0, level)


def whoosh(target, start, seconds, level, pan=0.0):
    """Air moving past: soft noise swelling and falling away."""
    t = np.arange(int(seconds * RATE)) / RATE
    sound = np.convolve(random.normal(size=len(t)), np.ones(9) / 9, mode="same") * np.sin(np.pi * t / seconds) ** 2
    place(target, sound, start, pan, level)


def click(target, start, level):
    """A plug or a button: a sharp tick on a short low thump."""
    t = np.arange(int(0.16 * RATE)) / RATE
    place(target, np.sin(2 * np.pi * 110 * t) * np.exp(-t * 46) + noise(0.16, 0.004, 2) * 0.5, start, 0, level)


def cue(name):
    with wave.open(str(ROOT.parent / "Sources/Pulli/Resources/Sounds" / f"{name}.wav")) as file:
        data = np.frombuffer(file.readframes(file.getnframes()), dtype=np.int16) / 32768
        return data.reshape(-1, file.getnchannels()).mean(axis=1)


def reverb(signal, seconds=2.6):
    t = np.arange(int(seconds * RATE)) / RATE
    size = SIZE + len(t)
    out = np.zeros_like(signal)
    for channel in range(2):
        tail = random.normal(size=len(t)) * np.exp(-t * 4.2)
        tail = np.convolve(tail, np.ones(14) / 14, mode="same")
        tail /= np.sqrt(np.sum(tail ** 2))
        out[:, channel] = np.fft.irfft(np.fft.rfft(signal[:, channel], size) * np.fft.rfft(tail, size), size)[:SIZE]
    return out


pads, keys, low, drums, fx, lead = bus(), bus(), bus(), bus(), bus(), bus()
kicks = []


def groove(start, end, chords, *, arp=0.0, bassline=0.0, four=0.0, hats=0.0, claps=0.0, pad_level=0.0, melody=0.0):
    time = start
    while time < end - 1e-6:
        bar = int(round(time / 2))
        chord = chords[bar % 4]
        root = BASS[bar % 4] if chords is CHORDS else [36, 31, 33, 29][bar % 4]
        if pad_level:
            pad(pads, chord, time, 2.0, pad_level)
        for sixteenth in range(16):
            at = time + sixteenth * 0.125
            if arp:
                order = [0, 2, 1, 3, 2, 1, 3, 2]
                pluck(keys, chord[order[sixteenth % 8]] + 12, at, arp * (1 if sixteenth % 4 == 0 else 0.62), 0.5 * np.sin(sixteenth * 1.3))
            if bassline and sixteenth % 2 == 0:
                bass(low, root, at, bassline * (1 if sixteenth % 4 == 0 else 0.7))
            if hats and sixteenth % 2 == 1:
                place(drums, noise(0.09, 0.022), at, 0.2, hats * (1 if sixteenth % 4 == 2 else 0.55))
            if four and sixteenth % 4 == 0:
                kick(drums, at, four)
                kicks.append(at)
            if claps and sixteenth in (4, 12):
                place(drums, noise(0.22, 0.05, 1), at, -0.1, claps)
        if melody:
            tune = [(0, 12), (6, 16), (8, 19), (12, 16)] if bar % 2 == 0 else [(0, 19), (4, 17), (8, 16), (14, 12)]
            for sixteenth, step in tune:
                place(lead, tone(hz(chord[0] % 12 + 60 + step), 1.1, 9, 1.0, attack=0.01, decay=0.5, brightness=2.2), time + sixteenth * 0.125, 0.1, melody)
        time += 2.0


# Hook: a slow breath. Promise: the first pulse.
groove(0, 8, CHORDS, pad_level=0.11)
for at, note in ((3.5, 76), (5.5, 79), (7.0, 84)):
    pluck(keys, note, at, 0.34, 0.2, decay=0.6)
groove(8, 12, CHORDS, pad_level=0.13, arp=0.09, hats=0.05)
# Plug in to the copy: it builds.
groove(12, 18, CHORDS, pad_level=0.14, arp=0.11, bassline=0.34, four=0.62, hats=0.08)
groove(18, 30, CHORDS, pad_level=0.15, arp=0.13, bassline=0.38, four=0.72, hats=0.1, claps=0.12)
groove(30, 38, CHORDS, pad_level=0.17, arp=0.15, bassline=0.4, four=0.78, hats=0.13, claps=0.16)
riser(fx, 33.5, 3.6, 0.5)
click(fx, 28.55, 0.5)
whoosh(fx, 29.2, 0.8, 0.7)
for at, pan in ((12, -0.3), (22, 0.4), (36, 0)):
    whoosh(fx, at - 0.2, 0.7, 0.34, pan)
impact(fx, 30, 0.45)

# The cable comes out at 37.1: everything stops.
CUT = 37.15
quiet = np.ones(SIZE)
fade = int(0.012 * RATE)
quiet[int(CUT * RATE):] = 0
quiet[int(CUT * RATE) - fade:int(CUT * RATE)] = np.linspace(1, 0, fade)
after = bus()  # What plays after the cut.
place(after, cue("pause"), CUT, 0, 0.8)
whoosh(after, CUT - 0.1, 0.5, 0.5)  # The cable whipping out.
click(after, CUT, 0.75)
impact(after, CUT, 0.34)
t = np.arange(int(9.5 * RATE)) / RATE
drone = (np.sin(2 * np.pi * hz(33) * t) + 0.4 * np.sin(2 * np.pi * hz(45.05) * t)) * np.minimum(t / 2.5, 1) * np.minimum((9.5 - t) / 0.8, 1)
place(after, drone, 38.2, 0, 0.1)
for beat in np.arange(42.5, 46, 1.0):  # A waiting pulse under "Pulli just waits".
    pluck(after, 69, beat, 0.1, 0, decay=0.3)
riser(after, 45.6, 2.2, 0.42)
click(after, 47.5, 1.0)  # The plug goes home.
place(after, cue("connect"), 47.5, 0, 0.8)

# It carries on: everything back, bigger.
impact(after, 48, 0.62)
later = (pads, keys, low, drums, fx, lead)
for b in later:
    b *= quiet[:, None]
kicks = [k for k in kicks if k < CUT]
groove(48, 54, LIFT, pad_level=0.17, arp=0.15, bassline=0.42, four=0.84, hats=0.14, claps=0.18, melody=0.11)
place(after, cue("done"), 54, 0, 0.7)
groove(54, 60, LIFT, pad_level=0.18, arp=0.15, bassline=0.42, four=0.84, hats=0.14, claps=0.18, melody=0.11)
groove(60, 66, CHORDS, pad_level=0.17, arp=0.16, bassline=0.42, four=0.84, hats=0.15, claps=0.18)
for second in range(60, 66):  # One hit on each interruption.
    place(fx, noise(0.4, 0.08, 1), second, 0, 0.26)
    click(fx, second, 0.5)
impact(after, 66, 0.4)
pad(pads, LIFT[0], 66, 2.0, 0.22)
pluck(keys, 84, 66, 0.3, 0, decay=0.7)
groove(68, 78, LIFT, pad_level=0.15, arp=0.14, bassline=0.42, four=0.8, hats=0.13, claps=0.16)
for at, pan in ((70.5, 0.3), (73, -0.3), (75, 0.3)):
    whoosh(fx, at - 0.2, 0.6, 0.3, pan)

# Hard cuts on the privacy lines.
for index, at in enumerate((78, 79.5, 81)):
    impact(after, at, 0.3)
    kick(after, at, 0.8)
    pad(pads, LIFT[index], at, 1.0, 0.16)

# The end card: the app's own intro sound, then the last chord fading out.
impact(after, 82, 0.5)
place(after, cue("intro"), 82, 0, 0.75)
pad(pads, [48, 60, 64, 67, 72, 79], 82, 8.5, 0.24)
for at, note in ((83.2, 84), (84.6, 88), (85.6, 91)):
    pluck(keys, note, at, 0.14, 0.2, decay=0.8)

# Sidechain: everything melodic ducks under the kick.
duck = np.ones(SIZE)
for at in kicks:
    begin = int(at * RATE)
    size = int(0.32 * RATE)
    if begin + size < SIZE:
        duck[begin:begin + size] = np.minimum(duck[begin:begin + size], 0.52 + 0.48 * np.linspace(0, 1, size) ** 0.7)

music = pads * 0.9 + keys + lead
wet = reverb(music, 2.6) * 0.34
wet[int(CUT * RATE):int(47.9 * RATE)] = 0  # The silence after the cable is real silence.
mix_ = (music + low) * duck[:, None] + wet + drums + fx * 0.9 + after
mix_ *= 0.9
master = np.tanh(mix_ * 1.05)
tail = int(91.3 * RATE)
master[tail:] *= np.maximum(0, 1 - (np.arange(SIZE - tail) / (0.7 * RATE)))[:, None]
master = master / np.max(np.abs(master)) * 0.89

(ROOT / "out").mkdir(exist_ok=True)
with wave.open(str(ROOT / "out" / "score.wav"), "wb") as file:
    file.setnchannels(2)
    file.setsampwidth(2)
    file.setframerate(RATE)
    file.writeframes((master * 32767).astype(np.int16).tobytes())
print("wrote", ROOT / "out" / "score.wav")
