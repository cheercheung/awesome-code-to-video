# Pure-code remake with a side-by-side comparison

[Awesome Code to Video](../README.md) · [Ad and style remakes](../gallery/08-remake.md)

A reusable workflow for rebuilding a short reference shot entirely in code, measuring how close it gets round by round, and presenting the result as an `ORIGINAL | 100% CODE` side-by-side film. Unlike the cases in this collection, this is a maintainer-written workflow, not a prompt copied from a creator's post.

Runnable tooling for every step (setup, camera registration, scoring, heatmap, model review and the side-by-side film) is in [starters/pure-code-remake](../starters/pure-code-remake/README.md).

## When it works

| Good fit | Poor fit |
| --- | --- |
| One painted or designed frame plus a camera move, with a few animated layers (backgrounds, landscapes, poster-like shots) | Live action |
| Flat and vector styles: UI, logos, motion graphics, data animation | Character acting, lip sync, dense frame-by-frame animation |
| Hand-painted cel backgrounds such as skies and sea | Photoreal 3D |
| Shots of a few seconds | Faces in close-up |

Typical uses: turning a reference style into an editable project (colors, text, resolution and looping all become parameters), giving several models the same reference as a coding benchmark, and breaking down how a shot is built.

## Prompt

Replace the values in braces and give the whole block to a coding agent that can run commands (Claude Code, Codex and similar).

```
Rebuild {reference video path} 1:1 in pure code, then make an "original | code" side-by-side comparison film.

Rules
- Every pixel of the remake is drawn by code (Remotion + SVG/Canvas). Do not use image or video generation models, and do not embed frames or traced outlines from the original in the code. You may measure coordinates, colors and camera motion from the original, the way a painter works from a reference.
  - Variant: if tracing the original line art is allowed, state "line art traced from the original" in the deliverables.
- Break the shot down before writing code. Measure; do not estimate.

Step 1: Breakdown (write breakdown.md)
1. Extract every frame and make a contact sheet.
2. Camera: run per-frame affine registration (OpenCV ECC) and warp the last frame back onto the first. Whatever lines up belongs to one layer (a single painting plus a camera move); whatever does not is a separate animated layer. Export a 2x3 camera matrix for every frame.
3. Find duplicated frames (pulldown, animating on twos or threes), and the drawing changes and cycles of each separate animated layer.
4. Sample colors by row and by region and record the main hex values.
5. Overlay a 10 px grid on the frame with the widest view, zoom in, and read coordinates element by element.

Step 2: Build
- World coordinates = the frame with the widest view; drive each frame's camera with the measured matrix.
- Backgrounds: color blocks + displacement filters for rough edges + randomized horizontal strokes for brush texture. Characters and objects: hand-written paths with dark ink lines.
- Post: put the blur in world space (it softens as the camera pushes in, like the source), then add light softening, bloom and per-frame grain in screen space.

Step 3: Iterate (each round targets one kind of problem)
1. Render and compute mean SSIM and mean delta-E over the whole shot.
2. Single-frame edge overlay: draw the original's Canny edges on top of your render to check positions.
3. Region delta-E heatmap: find the worst cells, zoom in, fix the biggest first.
4. Second opinion from a vision model: send full-resolution side-by-side stills of the first, middle and last frame plus a 4x slowed side-by-side video, with a neutral prompt that scores each element 1-10. With video alone the model may sample only about 3 frames. Run it several times and average; measure any size or position claim before acting on it.
5. Log every round: what changed, SSIM, delta-E, model score, time, tokens.

Stop when the average model score is at least 8 and you cannot see a major difference yourself, or when the metrics have not moved for 3 rounds. When stopping, state where the gap is and what different approach would close it.

Step 4: Side-by-side film
- 1920x1080, both panels at native size, played in sync with no cuts.
- Top: large "ORIGINAL" / "100% CODE" titles, each with a colored rule.
- Bottom left: scene number and name.
- Bottom right: real source code scrolling, with file name, total line count and the current line highlighted.
- Very bottom: a progress bar.
- Mid-shot: a vertical line wipes across and swaps the code side to a wireframe (the same SVG with fills removed and strokes only, over a dark grid), then wipes back to color; the title turns gold during the wipe.
- Keep the original audio track.

Deliverables: the remake, the side-by-side film, breakdown.md, and iterations.md (one table row per round).
```

## Worked result

The workflow was run once on a 2.6-second 1980s cel-animation shot (a sunset coast, 78 frames). Registration showed the whole shot is one static painting under a 1.35x to 1x camera pull-out with 3:2 pulldown; only a seagull and the wave lines are separately animated.

| Round | SSIM | Delta-E | Vision model score |
| --- | --- | --- | --- |
| 1 | 0.396 | 18.88 | not run |
| 4 | 0.450 | 13.62 | 6.0 |
| 7 | 0.447 | 13.34 | 6.5 |
| 11 | 0.453 | 12.82 | 6.7 (mean of 3 runs) |

Eleven rounds took about 55 minutes. The camera move, sky, sea, car and seagull came close; hand-written character drawing, especially a face in close-up, was the remaining gap. Hand-painted texture is random, so SSIM levels off around 0.45 without copying pixels; past that point the vision-model review and side-by-side inspection are the more useful signals.
