"""Build manifest.json for a Perculus replay from its event-log index URL (no browser needed after that).
Usage: python3 -I extract_manifest.py '<index url>' <workdir> ['<title>'] ['<whisper prompt>']
The index URL is the /iapi/files/replay/<acct>/<sess>/<att>/index?t=<tok> request the replay page makes."""
import io, json, re, subprocess, sys, zipfile, os
from urllib.parse import urlparse, parse_qs, unquote
from datetime import datetime, timezone

idx, work = sys.argv[1], sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else ""
prompt = sys.argv[4] if len(sys.argv) > 4 else ""
acct, sess, att, tok = re.search(r"/iapi/files/replay/([^/]+)/([^/]+)/([^/]+)/index\?t=([^&]+)", idx).groups()
BASE = "https://gedik.perculus.com"

def get(url):
    r = subprocess.run(["curl", "-sSL", "--retry", "3", "-w", "\n%{http_code}", url], capture_output=True)
    body, _, code = r.stdout.rpartition(b"\n")
    return int(code or 0), body

code, body = get(idx)
assert code == 200, f"index {code}: {body[:200]}"
acts = []
for f in json.loads(body)["Files"]:
    code, buf = get(f"{BASE}/iapi/files/replay/{acct}/{sess}/{att}/{f}?t={tok}")
    assert code == 200, f"{f} {code}"
    z = zipfile.ZipFile(io.BytesIO(buf))
    for n in z.namelist():
        try:
            acts += json.loads(z.read(n).decode("utf-8")).get("actions") or []
        except Exception:
            pass
acts.sort(key=lambda a: a["timestamp"])
t0 = acts[0]["timestamp"]
sec = lambda ts: round((ts - t0) / 1000)
streams, cred, skipped = [], None, 0
for a in acts:
    if a.get("type") != "CORE:STREAM_RECORDING" or a.get("status") is not True:
        continue
    st = a["stream"]
    code, u = get(f"{BASE}/iapi/files/recording/{acct}/{sess}/{att}/{st['streamId']}.webm?t={tok}&mode=presign_read")
    if code != 200:
        skipped += 1
        continue
    u = u.decode().strip()
    try:
        j = json.loads(u); u = j.get("url", u) if isinstance(j, dict) else j
    except Exception:
        pass
    q = parse_qs(urlparse(u).query)
    cred = q["X-Amz-Credential"][0].split("/")[0]
    sid = unquote(urlparse(u).path.split("/")[-1])[:-5]
    who = st["nameSurname"] + (" (ekran)" if st["type"] == "Screen" else "")
    streams.append([who, "S" if st["type"] == "Screen" else "C", sec(a["timestamp"]), re.sub("^" + re.escape(sess) + "_", "", sid, flags=re.I), q["X-Amz-Date"][0], q["X-Amz-Signature"][0]])
files = {}
for a in acts:
    f = a.get("file")
    if a.get("type") == "FILE:LIST_CHANGED" and f and f.get("path") and not f.get("directory") and "/_shared/" not in f["path"]:
        files[f["name"]] = [sec(a["timestamp"]), f["name"], f["path"]]
users = []
for a in acts:
    u = a.get("user")
    if u:
        n = (u.get("name", "") + " " + u.get("surname", "")).strip()
        if n not in users:
            users.append(n)
events = []
for a in acts:
    t, ty = sec(a["timestamp"]), a.get("type")
    if ty == "CHAT:NEW_MESSAGE":
        x = re.sub(r"<[^>]+>", "", a["message"]["text"])
        x = re.sub(r"https?://chat\.whatsapp\.com/\S+", "(WhatsApp linki)", x)
        x = re.sub(r"\+?\d[\d ]{8,}\d", "(telefon numarası)", x)
        events.append([t, "chat", a["message"]["fromName"] + ": " + x])
    elif ty == "BOARD:TAB_ADD":
        tab = a.get("tab") or {}
        events.append([t, "board", "Tahtaya eklendi: " + (tab.get("title") or tab.get("name") or a.get("title") or a.get("name") or "")])
    elif ty == "BOARD:PAGE_CHANGED":
        events.append([t, "page", "Sayfa " + str(a.get("pageId"))])
    elif ty == "FILE:LIST_CHANGED" and (a.get("file") or {}).get("name"):
        events.append([t, "file", "Dosya: " + a["file"]["name"]])
cond = [e for i, e in enumerate(events) if e[1] != "page" or i + 1 >= len(events) or events[i + 1][1] != "page" or events[i + 1][0] - e[0] > 20]
m = {"title": title, "sess": sess, "tok": tok, "cred": cred,
     "startUTC": datetime.fromtimestamp(t0 / 1000, timezone.utc).isoformat().replace("+00:00", "Z"),
     "durationSec": sec(acts[-1]["timestamp"]), "participants": users, "streams": streams, "files": list(files.values()), "events": cond}
if prompt:
    m["prompt"] = prompt
os.makedirs(work, exist_ok=True)
json.dump(m, open(os.path.join(work, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"streams {len(streams)} (skipped {skipped}), files {len(files)}, events {len(cond)}, duration {m['durationSec']} s, start {m['startUTC']}")
for s in streams:
    print(" ", s[2], s[1], s[0])
