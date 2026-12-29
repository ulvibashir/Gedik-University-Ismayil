"""Download every stream of a session over parallel connections, with the file names process_session.py expects.

Usage: python3 -I download_streams.py <workdir> [connections=12] [lesson folder]

With a lesson folder it first saves the files shown in class there: their token expires after about 30 minutes,
long before a transcription queue reaches the lesson.

The storage serves about 130 KB/s per connection, so a 250 MB lecture stream takes half an hour on one connection
and the presigned links expire after 2 hours. This script splits streams over 16 MB into byte ranges and downloads
all ranges in parallel. Run it before process_session.py, which then skips the files that already exist. Safe to rerun.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

work = sys.argv[1]
conns = int(sys.argv[2]) if len(sys.argv) > 2 else 12
CHUNK = 16 * 1024 * 1024
m = json.load(open(os.path.join(work, "manifest.json"), encoding="utf-8"))
S3 = ("https://s3.cloud2biz.com/prod-tr-groups-001/streams/{id}.webm?X-Amz-Expires=7200&X-Amz-Algorithm=AWS4-HMAC-SHA256"
      "&X-Amz-Credential={cred}%2F{day}%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date={date}&X-Amz-SignedHeaders=host&X-Amz-Signature={sig}")
os.makedirs(os.path.join(work, "streams"), exist_ok=True)


def info(i, s):
    if isinstance(s, dict):
        who, start, url = s["who"], s["start"], s.get("url")
        if not url:
            url = S3.format(id=s["id"], cred=m["cred"], day=s["date"][:8], date=s["date"], sig=s["sig"])
    else:
        who, start = s[0], s[2]
        url = S3.format(id=m["sess"] + "_" + s[3], cred=m["cred"], day=s[4][:8], date=s[4], sig=s[5])
    return os.path.join(work, "streams", f"{i:02d}_{start:05d}_{re.sub(r'[^A-Za-z]', '', who)}.webm"), url


def size(url):
    out = subprocess.run(["curl", "-sS", "-m", "60", "-r", "0-0", "-D", "-", "-o", "/dev/null", url], capture_output=True, text=True).stdout
    n = re.search(r"content-range: bytes 0-0/(\d+)", out, re.I)
    return int(n.group(1)) if n else -1


def fetch_range(job):
    path, url, a, b = job
    want = b - a + 1
    for _ in range(8):
        have = os.path.getsize(path) if os.path.exists(path) else 0
        if have >= want:
            return True
        subprocess.run(["curl", "-sSfL", "--connect-timeout", "20", "--speed-limit", "1000", "--speed-time", "30", "-r", f"{a + have}-{b}", "-o", path + ".tmp", url], capture_output=True)
        if os.path.exists(path + ".tmp"):
            with open(path, "ab") as o, open(path + ".tmp", "rb") as t:
                o.write(t.read())
            os.remove(path + ".tmp")
    return os.path.exists(path) and os.path.getsize(path) >= want


if len(sys.argv) > 3 and m.get("files"):
    dest = sys.argv[3]
    os.makedirs(dest, exist_ok=True)
    for f in m["files"]:
        name, fpath = (f["name"], f.get("path")) if isinstance(f, dict) else (f[1], f[2])
        target = os.path.join(dest, "Derste sunulan - " + re.sub(r"[/\\:]", "-", name))
        if not fpath or (os.path.exists(target) and os.path.getsize(target) > 0):
            continue
        r = subprocess.run(["curl", "-sSfL", "--retry", "3", "-m", "300", "-o", target + ".part",
                            f"https://gedik.perculus.com/iapi/files/{fpath}?t={m['tok']}"], capture_output=True, text=True)
        if r.returncode == 0:
            os.rename(target + ".part", target)
        print("file ok:" if r.returncode == 0 else "file FAILED (token expired? reopen the replay):", name, flush=True)

todo = [info(i, s) for i, s in enumerate(m["streams"])]
todo = [(p, u) for p, u in todo if not (os.path.exists(p) and os.path.getsize(p) > 0)]
with ThreadPoolExecutor(conns) as ex:
    sizes = list(ex.map(lambda t: size(t[1]), todo))
jobs, plan = [], []
for (path, url), n in zip(todo, sizes):
    if n <= 0:
        print("stream FAILED (no size):", os.path.basename(path), flush=True)
        continue
    parts = [(f"{path}.r{k:03d}", url, a, min(n - 1, a + CHUNK - 1)) for k, a in enumerate(range(0, n, CHUNK))]
    jobs += parts
    plan.append((path, n, [p[0] for p in parts]))
print(f"{len(plan)} streams, {sum(n for _, n, _ in plan) / 1e6:.0f} MB, {len(jobs)} ranges, {conns} connections", flush=True)
with ThreadPoolExecutor(conns) as ex:
    ok = dict(zip([j[0] for j in jobs], ex.map(fetch_range, jobs)))
for path, n, parts in plan:
    if not all(ok[p] for p in parts):
        print("stream FAILED:", os.path.basename(path), flush=True)
        continue
    with open(path + ".part", "wb") as o:
        for p in parts:
            with open(p, "rb") as t:
                while True:
                    chunk = t.read(1 << 22)
                    if not chunk:
                        break
                    o.write(chunk)
    if os.path.getsize(path + ".part") != n:
        print("stream FAILED (size mismatch):", os.path.basename(path), flush=True)
        continue
    os.rename(path + ".part", path)
    for p in parts:
        os.remove(p)
    print("ok", os.path.basename(path), f"{n / 1e6:.1f} MB", flush=True)
print("downloads done", flush=True)
