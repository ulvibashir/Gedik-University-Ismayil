"""Mix every participant's audio stream of a lesson into one class recording.

Usage: python3 -I mix_audio.py <workdir> <lesson folder>

Each stream wav in <workdir>/streams (named NN_<start>_<who>.wav, 16 kHz mono) is delayed to its
start time on the player clock and mixed, so the lecturer and the students' questions play
together as in the live class. Writes "<lesson folder>/Ders kaydi - ses (tum sinif).m4a" and
prints the lecturer: the speaker with the longest total audio.
"""
import os
import re
import subprocess
import sys
from collections import defaultdict

work, dest = sys.argv[1], sys.argv[2]
streams = os.path.join(work, "streams")
wavs = sorted(f for f in os.listdir(streams) if f.endswith(".wav") and "ekran" not in f.lower())
if not wavs:
    sys.exit("no audio streams")


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


starts, totals = {}, defaultdict(float)
for f in wavs:
    m = re.match(r"\d+_(\d+)_(.+)\.wav", f)
    starts[f] = int(m.group(1))
    totals[m.group(2)] += duration(os.path.join(streams, f))
lecturer = max(totals, key=totals.get)
t0 = min(starts.values())

for old in os.listdir(dest):
    if old.startswith("Ders kaydi - ses") and old.endswith(".m4a"):
        os.remove(os.path.join(dest, old))

inputs, chains = [], []
for i, f in enumerate(wavs):
    inputs += ["-i", os.path.join(streams, f)]
    chains.append(f"[{i}:a]adelay={(starts[f] - t0) * 1000}:all=1[a{i}]")
graph = ";".join(chains) + ";" + "".join(f"[a{i}]" for i in range(len(wavs))) + f"amix=inputs={len(wavs)}:normalize=0:dropout_transition=0[out]"
out = os.path.join(dest, "Ders kaydi - ses (tum sinif).m4a")
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[out]", "-ac", "1", "-c:a", "aac", "-b:a", "64k", out], check=True)
print(f"lecturer={lecturer} mixed {len(wavs)} streams from player time {t0}s into {out}")
