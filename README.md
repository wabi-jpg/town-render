# town-render

Render jobs for the Town Story Engine: a Blender (EEVEE) pipeline that makes
vertical 1080x1920 animated story shorts at 24 fps.

## How it works

- `render_chunk.py` bakes one segment of a clip from its plan/timings and
  renders a frame range with Blender 5.0.1 at final quality (samples 12).
- `.github/workflows/render.yml` runs frame-range chunks as a matrix of
  parallel jobs on Ubuntu runners (Mesa llvmpipe software GL), so one video
  is split across many machines and the frames come back as artifacts.
- Engine + clip packages are published as release assets (`pkg-<slug>`) and
  downloaded by the workflow. Packages contain engine code, avatar/texture
  assets and clip staging only: no credentials, no music, no voice audio.
  Audio mix, captions, grade and encode happen locally after frames return.

## Notes

- Frame ranges are 1-based inside a segment; artifact names are
  `frames-<slug>-seg<seg>-<start>-<end>` with a `timing.json` per chunk.
- Quality is locked: 1080x1920, samples 12, EEVEE final. Previews are never
  rendered here.
