import json
import sys
from collections import Counter

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_session_report import clean, detect_lecturer, hms, speaker

segs = json.load(open(sys.argv[1], encoding="utf-8"))
raw = len(segs)
segs = clean(segs)
detect_lecturer(segs)
counts = Counter(s["text"] for s in segs)
rep = [t for t, c in counts.most_common(8) if c > 3]
print(f"raw={raw} cleaned={len(segs)} frequent={rep}")
cur, t0, who = [], None, None
for s in segs:
    if cur and (s["start"] - t0 > 60 or s["who"] != who):
        print(f"[{hms(t0)}] {speaker(who)}: {' '.join(cur)}")
        cur = []
    if not cur:
        t0, who = s["start"], s["who"]
    cur.append(s["text"])
if cur:
    print(f"[{hms(t0)}] {speaker(who)}: {' '.join(cur)}")
