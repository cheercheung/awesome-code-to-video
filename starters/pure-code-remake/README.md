# Pure-code remake starter

Tooling for the [pure-code remake workflow](../../docs/pure-code-remake.md): measure a reference shot, rebuild it in Remotion + SVG, score each round against the original, and render an `ORIGINAL | 100% CODE` side-by-side film with a wireframe wipe and live source code.

The example scene in `src/Scene.tsx` is a placeholder (sky, sun, sea, one inked shape) that shows the building blocks; replace it with your shot.

## Requirements

- Node 18+ and `npm install`
- Python 3 with `pip install -r requirements.txt` (NumPy, OpenCV, scikit-image)
- ffmpeg and ffprobe on the PATH
- Optional, for the model review: an API key for a Gemini-native `generateContent` endpoint

## Steps

```bash
npm install
pip install -r requirements.txt

# 1. register the reference: probes size/fps/frame count, copies it to public/, extracts frames + a contact sheet
python3 gen/setup.py path/to/reference.mp4

# 2. measure the camera -> src/camera.json; lists duplicated (pulldown) frames;
#    iter/track-check.png shows the last frame warped onto the first: what lines up is one painted layer
python3 gen/track.py --mask-top 0.45

# 3. draw the shot in src/Scene.tsx (world coordinates = the reference's last frame), then each round:
gen/still.sh 40 r1         # one frame + the reference's edges overlaid, to check positions
gen/render.sh r1           # render out/r1.mp4, print mean SSIM / delta-E, write iter/r1/
python3 gen/heat.py r1     # where the error is: 8x6 delta-E grid + worst cells with L/a/b offsets
VISION_API_KEY=... python3 gen/review.py r1   # optional second opinion, writes iter/r1/review.md

# 4. the side-by-side film (set sceneLabel, sceneName, codeTitle, codeFiles in src/remake.config.json)
gen/film.sh side-by-side   # out/side-by-side.mp4, with the reference's audio
```

`npx remotion studio` previews both compositions: `Remake` (the shot at the reference's size) and `Compare` (1920x1080 film).

## Files

| File | Does |
| --- | --- |
| `gen/setup.py` | Probe the reference, write `src/remake.config.json`, copy to `public/reference.mp4`, extract frames |
| `gen/track.py` | Chained affine registration (OpenCV ECC); world space = last frame; one 2x3 matrix per frame |
| `gen/still.sh` | Render one frame and overlay the reference's Canny edges |
| `gen/render.sh`, `gen/compare.py` | Render a round and score it (SSIM at half size, delta-E on blurred Lab) |
| `gen/heat.py` | Region delta-E heatmap for the first, middle and last frame |
| `gen/review.py`, `gen/review_prompt.txt` | Vision-model review from full-size stills plus a 4x slowed side-by-side video |
| `gen/code-lines.py`, `gen/film.sh` | Collect real source lines and render the side-by-side film |
| `src/Scene.tsx` | Your shot: measured camera, world-space blur, bloom and per-frame grain |
| `src/brush.tsx` | Seeded brush strokes and filters for rough edges, streaks and ink wobble |
| `src/Compare.tsx` | The side-by-side layout; fits any reference size into the two panels |

## Notes

- The review endpoint defaults to EvoLink's Gemini-native endpoint; set `VISION_ENDPOINT` to Google's `generativelanguage.googleapis.com/v1beta/models/<model>:generateContent` to call Google directly. Scores vary between runs, so average several and measure any size or position claim before acting on it.
- If Remotion cannot download its headless browser, uncomment `setBrowserExecutable` in `remotion.config.ts`.
- `ref/`, `public/`, `out/` and `iter/` are git-ignored: only commit footage you have the rights to.
