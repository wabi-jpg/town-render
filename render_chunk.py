#!/usr/bin/env python3
"""Runs inside GitHub Actions: render one frame range of one segment.

Env: SLUG, SEG, START, END (1-based frames within segment), BLENDER (path)
Bakes the segment, streams Blender output with per-frame progress prints,
writes frames to ./chunk_out/frames and timing JSON to ./chunk_out/timing.json
Quality locked: 1080x1920, samples 12, EEVEE final.
"""
import glob, json, os, subprocess, sys, time

slug, seg = os.environ["SLUG"], int(os.environ["SEG"])
start, end = int(os.environ["START"]), int(os.environ["END"])
t0 = time.time()
root = os.path.join(os.getcwd(), "engine")
clip = os.path.join(root, "bounce/clips", slug)
out = os.path.join(os.getcwd(), "chunk_out")
fdir = os.path.join(out, "frames")
os.makedirs(fdir, exist_ok=True)

cfg = {"voice": {"provider": "edge", "speed": 1.0, "edge_voice": "en-US-AndrewNeural"},
       "blender": os.environ["BLENDER"], "render_jobs": 1}
json.dump(cfg, open(os.path.join(root, "settings.json"), "w"))

# bake segment (same path as bounce/run.py)
sys.path.insert(0, os.path.join(root, "bounce", "core"))
sys.path.insert(0, os.path.join(root, "bounce", "moves"))
sys.path.insert(0, os.path.join(root, "bounce", "tools"))
os.environ["SEG"] = str(seg)
import importlib.util
spec = importlib.util.spec_from_file_location("story", os.path.join(clip, "story.py"))
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)
sc = story.build(seg)
data = sc.bake(story.FPS)
import anim
bake = os.path.join(out, "bake.json")
anim.save(data, bake)
print(f"baked seg {seg} {len(data['frames'])} frames, rendering {start}-{end}", flush=True)

env = dict(os.environ)
if sys.platform.startswith("linux"):
    env.update(LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe",
               EGL_PLATFORM="surfaceless")
cmd = [os.environ["BLENDER"], "-b", "--python",
       os.path.join(root, "bounce/render/blender_render.py"), "--", bake, fdir,
       "--res", "1080x1920", "--samples", "12", "--blur", "0.0", "--dof", "0",
       "--frames", f"{start}-{end}", "--quality", "final"]
print("$", " ".join(cmd), flush=True)
tr = time.time()
p = subprocess.Popen(cmd, env=env, text=True, stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT)
done = 0
for line in p.stdout:
    line = line.rstrip()
    if "Saved:" in line or "RENDERED" in line or "Error" in line or "LOOK" in line:
        if "Saved:" in line:
            done += 1
            print(f"frame {done}/{end-start+1} elapsed {time.time()-tr:.0f}s "
                  f"avg {(time.time()-tr)/done:.1f}s/frame", flush=True)
        else:
            print(line, flush=True)
p.wait()
render_s = time.time() - tr
frames = sorted(glob.glob(os.path.join(fdir, "*.png")))
# captions for this chunk range (segment bake captions), like run.py sheet-only
try:
    import post
    post.captions(fdir, data)
    post.sheet(fdir, out, data["fps"])
except Exception as e:
    print("post captions/sheet skipped:", e, flush=True)
timing = {"slug": slug, "seg": seg, "start": start, "end": end,
          "frames_rendered": len(frames), "render_seconds": round(render_s, 1),
          "seconds_per_frame": round(render_s / max(1, len(frames)), 2),
          "total_chunk_seconds": round(time.time() - t0, 1),
          "cpus": os.cpu_count(), "rc": p.returncode}
json.dump(timing, open(os.path.join(out, "timing.json"), "w"), indent=1)
print("TIMING", json.dumps(timing), flush=True)
if p.returncode != 0 or len(frames) != end - start + 1:
    sys.exit(1)
