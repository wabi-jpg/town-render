#!/usr/bin/env python3
"""Runs inside GitHub Actions: render one frame range of one segment.

Env: SLUG, SEG, START, END (1-based frames within segment), BLENDER (path)
Writes frames to ./chunk_out/frames and timing JSON to ./chunk_out/timing.json
"""
import glob, json, os, subprocess, sys, time

slug, seg = os.environ["SLUG"], os.environ["SEG"]
start, end = int(os.environ["START"]), int(os.environ["END"])
t0 = time.time()
root = os.path.join(os.getcwd(), "engine")
clip = os.path.join(root, "bounce/clips", slug)
out = os.path.join(os.getcwd(), "chunk_out")
os.makedirs(out, exist_ok=True)

# settings.json the engine expects (no secrets; voice unused for frames)
cfg = {"voice": {"provider": "edge", "speed": 1.0, "edge_voice": "en-US-AndrewNeural"},
       "blender": os.environ["BLENDER"], "render_jobs": 1}
json.dump(cfg, open(os.path.join(root, "settings.json"), "w"))

env = dict(os.environ, SEG=seg)
if sys.platform.startswith("linux"):
    env.update(LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe",
               EGL_PLATFORM="surfaceless")
cmd = [sys.executable, "-u", os.path.join(root, "bounce/run.py"),
       os.path.join(clip, "story.py"), "--fps", "24", "--res", "1080x1920",
       "--samples", "12", "--quality", "final", "--sheet-only",
       "--frames", f"{start}-{end}", "--out", out]
print("$", " ".join(cmd), flush=True)
tr = time.time()
r = subprocess.run(cmd, env=env, text=True, capture_output=True)
render_s = time.time() - tr
print(r.stdout[-6000:]); print(r.stderr[-3000:])
frames = sorted(glob.glob(os.path.join(out, "frames", "*.png")))
timing = {"slug": slug, "seg": int(seg), "start": start, "end": end,
          "frames_rendered": len(frames), "render_seconds": round(render_s, 1),
          "seconds_per_frame": round(render_s / max(1, len(frames)), 2),
          "total_chunk_seconds": round(time.time() - t0, 1),
          "cpus": os.cpu_count(), "rc": r.returncode}
json.dump(timing, open(os.path.join(out, "timing.json"), "w"), indent=1)
print("TIMING", json.dumps(timing), flush=True)
if r.returncode != 0 or len(frames) != end - start + 1:
    sys.exit(1)
