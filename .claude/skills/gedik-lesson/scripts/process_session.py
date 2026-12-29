import json
import os
import re
import subprocess
import sys

work, dest = sys.argv[1], sys.argv[2]
SCR = os.path.dirname(os.path.abspath(__file__))
MODEL = os.environ.get("WHISPER_MODEL", os.path.expanduser("~/.cache/whisper/ggml-large-v3-turbo.bin"))
m = json.load(open(os.path.join(work, "manifest.json"), encoding="utf-8"))
S3 = ("https://s3.cloud2biz.com/prod-tr-groups-001/streams/{id}.webm?X-Amz-Expires=7200&X-Amz-Algorithm=AWS4-HMAC-SHA256"
      "&X-Amz-Credential={cred}%2F{day}%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date={date}&X-Amz-SignedHeaders=host&X-Amz-Signature={sig}")
TYPES = {"C": "Camera", "S": "Screen"}
m["streams"] = [s if isinstance(s, dict) else {"who": s[0], "type": TYPES.get(s[1], s[1]), "start": s[2], "id": m["sess"] + "_" + s[3], "date": s[4], "sig": s[5]} for s in m["streams"]]
m["files"] = [f if isinstance(f, dict) else {"t": f[0], "name": f[1], "path": f[2]} for f in m.get("files", [])]
for s in m["streams"]:
    if "url" not in s and "sig" in s:
        s["url"] = S3.format(id=s["id"], cred=m["cred"], day=s["date"][:8], date=s["date"], sig=s["sig"])
for f in m.get("files", []):
    if "url" not in f and "path" in f:
        f["url"] = f"https://gedik.perculus.com/iapi/files/{f['path']}?t={m['tok']}"
os.makedirs(os.path.join(work, "streams"), exist_ok=True)
os.makedirs(dest, exist_ok=True)

COURSE = re.split(r"\s+-\s+(?:TBG\s+-\s+)?\d+\.\s*Hafta", m.get("title", ""), flags=re.I)[0].strip()
PROMPT = m.get("prompt") or (f"{COURSE} dersi." if COURSE else "Üniversite dersi.")


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def fetch(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    r = subprocess.run(["curl", "-sSfL", "--retry", "3", "-o", path + ".part", url], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    os.rename(path + ".part", path)


for f in m.get("files", []):
    name = re.sub(r"[/\\:]", "-", f["name"])
    target = os.path.join(dest, "Derste sunulan - " + name)
    try:
        fetch(f["url"], target)
        print("file ok:", name, flush=True)
    except Exception as e:
        print("file FAILED:", name, e, flush=True)

def stream_base(i, s):
    return os.path.join(work, "streams", f"{i:02d}_{s['start']:05d}_{re.sub(r'[^A-Za-z]', '', s['who'])}")


# Download every stream before transcribing: presigned links expire after 2 hours,
# and serialized whisper runs can take longer than that.
for i, s in enumerate(m["streams"]):
    try:
        fetch(s["url"], stream_base(i, s) + ".webm")
    except Exception as e:
        print("stream FAILED:", s["who"], s["start"], e, flush=True)
print("downloads done", flush=True)

segments = []
for i, s in enumerate(m["streams"]):
    base = stream_base(i, s)
    if not os.path.exists(base + ".webm"):
        continue
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", base + ".webm"], capture_output=True, text=True).stdout
    if "audio" not in probe:
        print("no audio:", s["who"], s["start"], flush=True)
        continue
    run(["ffmpeg", "-v", "error", "-y", "-i", base + ".webm", "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", base + ".wav"])
    if not os.path.exists(base + ".srt"):
        run(["whisper-cli", "-m", MODEL, "-f", base + ".wav", "-l", "tr", "-t", "8", "-osrt", "-of", base, "--prompt", PROMPT])
    for block in open(base + ".srt", encoding="utf-8").read().strip().split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        def ts(t):
            h, mm, rest = t.strip().split(":")
            sec, ms = rest.split(",")
            return int(h) * 3600 + int(mm) * 60 + int(sec) + int(ms) / 1000
        a, b = [ts(x) for x in lines[1].split("-->")]
        segments.append({"who": s["who"], "start": s["start"] + a, "end": s["start"] + b, "text": " ".join(l.strip() for l in lines[2:]).strip()})
    print("transcribed:", s["who"], s["start"], flush=True)

segments.sort(key=lambda x: x["start"])
json.dump(segments, open(os.path.join(work, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# No audio is kept by default: recordings are only transcribed. KEEP_AUDIO=1 writes the mixed m4a (git-ignored).
if os.environ.get("KEEP_AUDIO") == "1":
    subprocess.run([sys.executable, "-I", os.path.join(SCR, "mix_audio.py"), work, dest], check=False)

with open(os.path.join(dest, "Transkript (zaman damgali).txt"), "w", encoding="utf-8") as out:
    for sg in segments:
        t = int(sg["start"])
        out.write(f"[{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}] {sg['who']}: {sg['text']}\n")
print("DONE segments:", len(segments), flush=True)
