# Whisper sometimes loops on a filler line ("İzlediğiniz için teşekkür ederim", "Altyazı M.K.") for many minutes
# while the speaker is talking. find_gaps.py lists stretches with no real transcript text but speech-level audio;
# re-transcribe each with: python3 -I fix_gaps.py <workdir> <stream index> <from player s> <to player s>
import json, os, re, subprocess, sys
MODEL = os.environ.get("WHISPER_MODEL", os.path.expanduser("~/.cache/whisper/ggml-large-v3-turbo.bin"))
work, idx, g0, g1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
m = json.load(open(os.path.join(work, "manifest.json"), encoding="utf-8"))
s = m["streams"][idx]
s = s if isinstance(s, list) else [s["who"], s.get("type", "C"), s["start"]]
base = os.path.join(work, "streams", f"{idx:02d}_{s[2]:05d}_{re.sub(r'[^A-Za-z]', '', s[0])}")
off = s[2]
a, b = max(0, g0 - off - 2), g1 - off + 2
out = os.path.join(work, f"gap_{idx}_{g0}")
# -mc 0: no text context between windows, which is what breaks the filler loop
subprocess.run(["whisper-cli", "-m", MODEL, "-f", base + ".wav", "-l", "tr", "-t", "8", "-mc", "0", "-ot", str(a * 1000), "-d", str((b - a) * 1000),
                "-osrt", "-of", out, "--prompt", m.get("prompt", "")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def ts(t):
    h, mm, rest = t.strip().split(":"); sec, ms = rest.split(",")
    return int(h) * 3600 + int(mm) * 60 + int(sec) + int(ms) / 1000
new = []
for block in open(out + ".srt", encoding="utf-8").read().strip().split("\n\n"):
    lines = block.strip().split("\n")
    if len(lines) < 3: continue
    x, y = [ts(v) for v in lines[1].split("-->")]
    # whisper-cli reports times relative to file start when -ot is used
    new.append({"who": s[0], "start": off + x, "end": off + y, "text": " ".join(l.strip() for l in lines[2:]).strip()})
segs = json.load(open(os.path.join(work, "segments.json"), encoding="utf-8"))
lo, hi = off + a, off + b
kept = [q for q in segs if not (q["who"] == s[0] and lo <= q["start"] < hi)]
removed = len(segs) - len(kept)
new = [q for q in new if lo <= q["start"] < hi]
segs = sorted(kept + new, key=lambda q: q["start"])
json.dump(segs, open(os.path.join(work, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
words = sum(len(q["text"].split()) for q in new)
print(f"{work[-5:]} gap {g0}-{g1}: removed {removed}, added {len(new)} segs, {words} words | {' '.join(q['text'] for q in new)[:160]}")
