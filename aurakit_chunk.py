#!/usr/bin/env python3
"""Runs inside GitHub Actions: render one frame range of an Aura Kit film.

Env: SLUG, START, END (1-based frames), BLENDER (path),
     FILM (default milo_shadow), RES (default 540x960), SAMPLES (default 12)
Package is unzipped to ./engine with aura/out/<film>/bake.json inside.
Calls Blender directly on aura/aura_render.py with --stills <chunk frames>
(same call aura/film.py makes locally; no voice/sound deps needed,
Blender's bundled numpy covers the render chain).
Writes frames to ./chunk_out/frames and timing to ./chunk_out/timing.json.
"""
import glob, json, os, subprocess, sys, time

slug = os.environ["SLUG"]
start, end = int(os.environ["START"]), int(os.environ["END"])
film = os.environ.get("FILM", "milo_shadow")
res = os.environ.get("RES", "540x960")
samples = os.environ.get("SAMPLES", "12")
t0 = time.time()
root = os.path.join(os.getcwd(), "engine")
bake = os.path.join(root, "aura/out", film, "bake.json")
out = os.path.join(os.getcwd(), "chunk_out")
fdir = os.path.join(out, "frames")
os.makedirs(fdir, exist_ok=True)
assert os.path.exists(bake), bake
n_bake = len(json.load(open(bake))["frames"])
assert 1 <= start <= end <= n_bake, (start, end, n_bake)
print(f"film {film} bake {n_bake} frames, rendering {start}-{end} "
      f"at {res} samples {samples}", flush=True)

env = dict(os.environ)
env.update(LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe",
           EGL_PLATFORM="surfaceless")
stills = ",".join(str(i) for i in range(start, end + 1))
cmd = [os.environ["BLENDER"], "-b", "--python",
       os.path.join(root, "aura/aura_render.py"), "--", bake, fdir,
       "--res", res, "--samples", samples, "--blur", "0",
       "--stills", stills]
print("$", " ".join(cmd), flush=True)
tr = time.time()
p = subprocess.Popen(cmd, env=env, text=True, stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT)
done = 0
for line in p.stdout:
    line = line.rstrip()
    if "Saved:" in line:
        done += 1
        print(f"frame {done}/{end-start+1} elapsed {time.time()-tr:.0f}s "
              f"avg {(time.time()-tr)/done:.1f}s/frame", flush=True)
    elif any(w in line for w in ("RENDERED", "Error", "error", "Traceback", "LOOK")):
        print(line, flush=True)
p.wait()
render_s = time.time() - tr
frames = sorted(glob.glob(os.path.join(fdir, "*.png")))
timing = {"slug": slug, "film": film, "start": start, "end": end,
          "res": res, "samples": int(samples),
          "frames_rendered": len(frames), "render_seconds": round(render_s, 1),
          "seconds_per_frame": round(render_s / max(1, len(frames)), 2),
          "total_chunk_seconds": round(time.time() - t0, 1),
          "cpus": os.cpu_count(), "rc": p.returncode}
json.dump(timing, open(os.path.join(out, "timing.json"), "w"), indent=1)
print("TIMING", json.dumps(timing), flush=True)
if p.returncode != 0 or len(frames) != end - start + 1:
    sys.exit(1)
