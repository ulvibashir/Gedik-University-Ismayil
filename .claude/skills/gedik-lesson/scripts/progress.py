"""Live progress of the Gedik repo you are standing in. Run: status   (or status --once for one snapshot)

The repo is found from the current folder, so every student's repo shows only its own lessons.
Lessons are the folders in "<course>/02 Ders Kayitlari/". For a running batch it also reads the file in
~/.cache/gedik-lesson/ whose "repo" is this repo; the skill writes it when a batch starts:
{"work": "<batch dir>", "repo": "<repo root>", "jobs": [{"key", "course", "lesson"}, ...]}
Per lesson it looks at <work>/<key>/ (streams, segments.json, report.json), at <work>/batch.log lines
"process <key> rc=0" and "gaps <key> done", and at the lesson PDF in the repo.
"""
import glob, json, os, re, shutil, subprocess, sys, time
R = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
LESSONS = glob.glob(glob.escape(R) + "/*/02 Ders Kayitlari/* - [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]") if R else []
if not LESSONS:
    sys.exit("Bu folderdə Gedik dərsləri yoxdur. Əvvəlcə dərs reposunun folderinə keç (cd ...), sonra status yaz.")
J = {"work": "", "jobs": []}
for f in sorted(glob.glob(os.path.expanduser("~/.cache/gedik-lesson/*.json")), key=os.path.getmtime):
    try:
        d = json.load(open(f, encoding="utf-8"))
        if os.path.realpath(d["repo"]) == os.path.realpath(R):
            J = d
    except Exception:
        pass
S = J["work"] or "/nonexistent"
KEYS = {(j["course"], j["lesson"]): j["key"] for j in J["jobs"]}
L = []
for course in sorted({p.split("/")[-3] for p in LESSONS}):
    names = sorted((os.path.basename(p) for p in LESSONS if p.split("/")[-3] == course), key=lambda n: n[-10:])
    L.append((course, course, [(KEYS.get((course, n), "-"), n) for n in names]))
WIDE = max(len(n[:-13]) for _, _, items in L for _, n in items) + 1
LOG = f"{S}/batch.log"

c = lambda n, s: f"\033[{n}m{s}\033[0m"
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

def whisper():
    """Every running whisper: {wav path: seconds since it started}."""
    run = {}
    out = subprocess.run(["ps", "-axo", "etime=,command="], capture_output=True, text=True).stdout
    for l in out.splitlines():
        m = re.search(r"^\s*([\d:-]+)\s+\S*whisper-cli .*-f (\S+\.wav)", l)
        if m and "/streams/" in m.group(2):
            sec = 0
            for p in m.group(1).replace("-", ":").split(":"):
                sec = sec * 60 + int(p)
            run[m.group(2)] = sec
    return run

def transcript(k, run):
    if os.path.exists(f"{S}/{k}/segments.json"):
        return 1
    done = tot = 0
    for w in glob.glob(f"{S}/{k}/streams/*.webm"):
        if "ekran" in w:
            continue
        n = os.path.getsize(w); b = w[:-5]; tot += n
        if os.path.exists(b + ".srt"):
            done += n
        elif b + ".wav" in run and os.path.exists(b + ".wav"):
            done += n * min(.95, run[b + ".wav"] * (15 if len(run) == 1 else 18 / len(run)) / max(1, os.path.getsize(b + ".wav") / 32000))
    return done / tot if tot else 0

def bar(p, w, col):
    f = int(round(p * w))
    return c(col, "█" * f) + c(90, "░" * (w - f))

def frame(i):
    log = open(LOG).read() if os.path.exists(LOG) else ""; run = whisper(); sp = SPIN[i % 10]
    unpushed = subprocess.run(["git", "-C", R, "status", "-sb", "--porcelain"], capture_output=True, text=True).stdout
    out, total, n, now = [], 0, 0, []
    for title, folder, items in L:
        out.append(""); out.append("  " + c("1;36", title))
        for k, les in items:
            n += 1
            gaps = f"gaps {k} done" in log
            p = 1 if gaps or f"process {k} rc=0" in log else transcript(k, run)
            summ = os.path.exists(f"{S}/{k}/report.json")
            pdf = bool(glob.glob(f"{R}/{glob.escape(folder)}/02 Ders Kayitlari/{glob.escape(les)}/*Ders Ozeti ve Transkript.pdf"))
            p = max(p, 1 if summ or pdf else 0); total += .1 + .5 * p + .25 * (summ or pdf) + .15 * pdf
            name, d = les.rsplit(" - ", 1); d = d[8:] + "." + d[5:7]
            if pdf: st = c(32, "✔ hazırdır")
            elif summ: st = c(32, "✔ xülasə") + c(90, " · PDF gözləyir")
            elif gaps: st = c(33, f"{sp} xülasə yazılır"); now.append(f"{title}, {name}: xülasə yazılır")
            elif p == 1: st = c(33, f"{sp} buraxılan yerlər düzəldilir")
            elif p > 0: st = c(33, f"{sp} transkript ~{p*100:.0f}%"); now.append(f"{title}, {name}: transkript")
            elif glob.glob(f"{S}/{k}/streams/*") and f"fetched {k} rc=0" not in log: st = c(36, "↓ yüklənir")
            elif f"fetched {k} rc=0" in log: st = c(90, "· yükləndi, növbədə")
            else: st = c(90, "· növbədə")
            out.append(f"    {name:<{WIDE}}{c(90, d)}  {bar(.1 + .5*p + .25*(summ or pdf) + .15*pdf, 20, 32 if summ or pdf else 33 if p else 90)}  {st}")
    t = total / n; fin = t > .999
    pushed = fin and "ahead" not in unpushed and unpushed.count("\n") <= 1
    head = ["", "  " + c("1;37", "GEDİK DƏRSLƏRİ") + c(90, f"  {os.path.basename(R)}   {time.strftime('%H:%M:%S')}"), "", f"  {bar(t, 40, 32)}  {c('1;37', f'{t*100:.0f}%')}"]
    tail = [""] + (["  " + c("1;32", "✔ Hamısı bitdi" + (" və push olundu" if pushed else ", push gözləyir"))] if fin else ["  " + c(90, "İndi: ") + x for x in now[:3]])
    return head + out + tail + ["", "  " + c(90, "Çıxmaq: Ctrl+C  (iş davam edir)")]

if "--once" in sys.argv:
    print("\n".join(frame(0))); sys.exit()
try:
    sys.stdout.write("\033[?1049h\033[?25l"); i = 0; lines = []
    while True:
        if i % 10 == 0 or not lines: lines = frame(i)
        s = "\n".join(re.sub("[" + SPIN + "]", SPIN[i % 10], l) + "\033[K" for l in lines[:shutil.get_terminal_size().lines - 1])
        sys.stdout.write("\033[H" + s + "\033[J"); sys.stdout.flush(); i += 1; time.sleep(.2)
except (KeyboardInterrupt, BrokenPipeError):
    pass
finally:
    sys.stdout.write("\033[?25h\033[?1049l"); sys.stdout.flush()
