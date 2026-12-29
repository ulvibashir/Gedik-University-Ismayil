"""Save the distinct images shown in a lesson's screen shares.

Usage: python3 -I extract_screens.py <workdir> <lesson folder>

For every screen-share stream in <workdir>/streams (file name contains "ekran"), samples one
64x36 grayscale frame per second, starts a new scene whenever the picture changes sharply,
and saves the LAST frame of each scene (the most complete state of a slide or of a solution
being written) at full resolution into "<lesson folder>/Ekran paylasimi/".
Writes screens.json (player time, file) into <workdir>.
"""
import json
import os
import re
import subprocess
import sys

work, dest = sys.argv[1], sys.argv[2]
W, H = 64, 36
BIG = float(os.environ.get("SCENE_DIFF", "10"))
MIN_LEN = int(os.environ.get("SCENE_MIN_SEC", "6"))
out_dir = os.path.join(dest, "Ekran paylasimi")
streams = os.path.join(work, "streams")
shots = []


def frames(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps=1,scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    data, n = p.stdout, W * H
    return [data[i:i + n] for i in range(0, len(data) - n + 1, n)]


def diff(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def blank(f):
    mean = sum(f) / len(f)
    return sum(abs(x - mean) for x in f) / len(f) < 3


for name in sorted(os.listdir(streams)):
    if not name.endswith(".webm") or "ekran" not in name.lower():
        continue
    start = int(re.match(r"\d+_(\d+)_", name).group(1))
    fr = frames(os.path.join(streams, name))
    if not fr:
        continue
    cuts = [0] + [i for i in range(1, len(fr)) if diff(fr[i - 1], fr[i]) > BIG] + [len(fr)]
    for a, b in zip(cuts, cuts[1:]):
        if b - a < MIN_LEN or blank(fr[b - 1]):
            continue
        t = max(a, b - 2)
        if shots and shots[-1]["src"] == name and diff(shots[-1]["small"], fr[t]) < BIG / 2:
            shots[-1].update(idx=t, player=start + t, small=fr[t])
            continue
        if any(diff(s["small"], fr[t]) < BIG / 3 for s in shots):
            continue
        shots.append({"src": name, "idx": t, "player": start + t, "small": fr[t]})

def crop_filter(src, t):
    """Crop away a dark image-viewer background when the shared content fills less of the frame."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(t), "-i", src, "-frames:v", "3",
                        "-vf", "cropdetect=limit=0.25:round=2:reset=0", "-f", "null", "-"], capture_output=True, text=True)
    found = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", r.stderr)
    size = re.search(r"(\d{3,5})x(\d{3,5})", r.stderr[r.stderr.find("Video:"):])
    if not found or not size:
        return None
    w, h, x, y = map(int, found[-1])
    fw, fh = int(size.group(1)), int(size.group(2))
    if w < 200 or h < 200 or w * h > 0.85 * fw * fh:
        return None
    return f"crop={w}:{h}:{x}:{y}"


os.makedirs(out_dir, exist_ok=True)
for old in os.listdir(out_dir):
    if old.startswith("ekran_") and old.endswith(".jpg"):
        os.remove(os.path.join(out_dir, old))
result = []
for s in shots:
    p = s["player"]
    fn = f"ekran_{p // 3600:02d}-{p // 60 % 60:02d}-{p % 60:02d}.jpg"
    src = os.path.join(streams, s["src"])
    cf = crop_filter(src, s["idx"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["idx"]), "-i", src, "-frames:v", "1", "-q:v", "2"]
                   + (["-vf", cf] if cf else []) + [os.path.join(out_dir, fn)], check=True)
    result.append({"player": p, "file": fn})
json.dump(result, open(os.path.join(work, "screens.json"), "w"), indent=1)
print(f"saved {len(result)} screen images to {out_dir}")
