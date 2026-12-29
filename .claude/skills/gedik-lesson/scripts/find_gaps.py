# Whisper sometimes loops on a filler line ("İzlediğiniz için teşekkür ederim", "Altyazı M.K.") for many minutes
# while the speaker is talking. find_gaps.py lists stretches with no real transcript text but speech-level audio;
# re-transcribe each with: python3 -I fix_gaps.py <workdir> <stream index> <from player s> <to player s>
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_session_report import clean
def unloop(segs):
    # Any sentence one speaker repeats 5+ times in a row is a loop too, not only the known filler lines.
    by, bad = {}, set()
    for x in segs:
        by.setdefault(x["who"], []).append(x)
    for l in by.values():
        i = 0
        while i < len(l):
            n = i
            while n + 1 < len(l) and l[n + 1]["text"] == l[i]["text"]:
                n += 1
            if n - i >= 4:
                bad |= {id(x) for x in l[i:n + 1]}
            i = n + 1
    return [x for x in segs if id(x) not in bad]
for work in sys.argv[1:]:
    m = json.load(open(os.path.join(work, "manifest.json"), encoding="utf-8"))
    segs = clean(unloop(json.load(open(os.path.join(work, "segments.json"), encoding="utf-8"))))
    for i, s in enumerate(m["streams"]):
        s = s if isinstance(s, list) else [s["who"], s.get("type", "C"), s["start"]]
        base = os.path.join(work, "streams", f"{i:02d}_{s[2]:05d}_{re.sub(r'[^A-Za-z]', '', s[0])}")
        if not os.path.exists(base + ".wav"):
            continue
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base + ".wav"], capture_output=True, text=True).stdout or 0)
        mine = sorted(x["start"] - s[2] for x in segs if x["who"] == s[0] and s[2] <= x["start"] < s[2] + dur + 1)
        pts = [0] + mine + [dur]
        for a, b in zip(pts, pts[1:]):
            if b - a < 90:
                continue
            # fraction of 1-second windows louder than -38 dB
            out = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(a + 3), "-t", str(b - a - 6), "-i", base + ".wav", "-af", "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level", "-f", "null", "-"], capture_output=True, text=True).stderr
            lv = [float(v) for v in re.findall(r"RMS_level=(-?[\d.]+|-inf)", out) if v != "-inf"]
            loud = sum(1 for v in lv if v > -38) / max(1, len(lv))
            # A listener's long gap is mostly silent, so also accept 12+ seconds of speech in total.
            if loud > 0.25 or sum(1 for v in lv if v > -38) * (b - a - 6) / max(1, len(lv)) >= 12:
                print(f"python3 -I fix_gaps.py {work} {i} {int(s[2]+a)} {int(s[2]+b)}   # {s[0][:16]} {int(b-a)}s loud={loud:.2f}", flush=True)
