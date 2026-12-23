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
