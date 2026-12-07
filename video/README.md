# The launch trailer

A 92-second, music-only film: black backgrounds, short lines of text, real app screens. Everything is
made from this repository, so it can be changed and rendered again when the app changes.

| File | What it does |
|---|---|
| `render-assets.sh` | Renders the pictures from the app itself into `assets/`: screens from its sample data (`--snapshot`, `--readme-frames`) and the 3D phone and cable (`--trailer-art`, `Sources/Pulli/TrailerArt.swift`) |
| `trailer.html` | The timeline. `seek(t)` draws any moment, so it can also be opened and stepped through in a browser |
| `score.py` | The music and sound, synthesised, with the app's own sound cues. Writes `out/score.wav` |
| `render.py` | Renders the timeline with headless Chromium and joins it with the sound. Writes `out/` |

```bash
video/render-assets.sh
python3 video/score.py
python3 video/render.py --scale 1 --fps 30     # a quick 1080p draft
python3 video/render.py                        # the final 4K film, out/pulli-trailer.mp4
```

`render.py` needs Python's `playwright` with Chromium, `score.py` needs `numpy`.

The picture and the music share one 120 BPM grid (a bar is 2 s). Moving a scene means moving its
sound in `score.py` too. The key moments: the cable comes out at 37.15 s and the music stops, the
plug goes back in at 47.5 s, the music returns at 48 s, the end card starts at 82 s.

## The HyperFrames film (`film/`) and its 3D shots (`blender/`, `capture/`)

The second version is a HyperFrames project: `film/index.html` places the scenes in
`film/compositions/`, `film/SPEC.md` is the shot list, `STORYLINES.md` the ideas it came from, and
`film/mix.py` cuts the music and sound effects to the timeline. `blender/yank.py` and `blender/lid.py`
render the cable yank and the laptop lid in Blender (`blender/render-all.sh`), and `capture/` films
the real app on its simulated phone (`take.sh` drives `launch.sh` and `record-window.swift`, using
the `PULLI_MOCK_CUE`, `PULLI_MOCK_NAME` and `PULLI_START_ON_COPIES` switches in the app).

This folder was rebuilt on 2026-12-07 from the log of the 1 November session after the local checkout
was deleted, so only the code came back. The media are not in git and have to be made again before
the film renders: the sound effects (`sfx/`, copied from the HyperFrames plugin's media-use library
and the app's own `Sources/Pulli/Resources/Sounds`), the music track and its stems (`music/`, from
the music library the session used), the Blender renders (`render/`), the photo galleries for the
phone screen (made with Gemini), and the filmed takes of the app.
