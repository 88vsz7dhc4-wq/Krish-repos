# Floating Pen product film: source

Procedural pipeline for the 31 s, 1080p / 24 fps film. All tools are free and open source.

| Step | Script | Tool |
|---|---|---|
| Straighten and even out the label photo | `rect.py`, `flat.py` (yellow mask), `flat2.py` | OpenCV |
| AI restoration of the label, 4x | `sr.py` | Real-ESRGAN (GitHub: xinntao/Real-ESRGAN) |
| Pack textures and window cut-out | `pack.py` | OpenCV |
| Hand-drawn ink characters | `draw.py` | NumPy / OpenCV |
| 3D set, water, caustics, shots A-G | `lib.py`, `shots.py`, `final.sh` | Blender Cycles (`pip install bpy`) |
| AI voiceover | `tts.py` | Kokoro (GitHub: thewh1teagle/kokoro-onnx) |
| Pen timing (strokes and lifts) | `sched.py` | NumPy |
| Original score, foley, mix | `music.py`, `mix.py` | NumPy / SciPy |
| Edit, grade, titles, encode | `post.py` | OpenCV, FFmpeg |

Titles use Fredoka and Outfit (SIL Open Font License) from `@fontsource`, converted to TTF in `fonts/`.

Not included, because this repository is public: the source photos, the label artwork and the
finished film. `rect.py` expects the photos as `p0.png` and `p2.png`; model weights go in `../models`.

## Second film: 20 s vertical montage (`montage/`)

1080x1920 render, AI-upscaled to 2160x3840, 24 fps, 120 BPM, drop at 8.0 s.

| Step | Script |
|---|---|
| Liquid simulation (FLIP solver written for this film, Numba) | `flip.py burst`, `slam`, `crown`, `pour` |
| Particles to water surface and droplets | `meshit.py` |
| Floating lettering | `txtart.py` |
| 3D shots (Blender Cycles) | `shots2.py`, `render.sh` |
| Voice, original score and sound design | `tts2.py`, `music2.py` |
| Edit, motion blur, transitions | `comp.py` |
| AI upscale (Real-ESRGAN general x4v3) | `up2.py` |
| 4K grade, bloom, kinetic type, encode | `post2.py` |

Expects the first film's working folder (`lib.py`, textures, ink art, fonts) next to it as `../work`.

`pitch/index.html` is the interactive pitch page. It expects `film.mp4` and `poster.jpg` beside it.

`pitchvo.py` reads the pitch from the page and makes `pitch.mp3`. `qc.py` checks a finished film (frames, cuts, loudness, sound sync).
