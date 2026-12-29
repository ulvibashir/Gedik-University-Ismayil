"""Write "Katilim ve adimiz gecen yerler.md" at the repo root from people.json and every _pipeline/*/people.json.
Usage: python3 -I people_page.py"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_session_report as b
os.chdir(b.ROOT)
names = [p["name"] for p in b.PEOPLE]
if not names:
    sys.exit("no people.json")
plain = lambda x: re.sub(r"</?b>", "**", x)
out, totals = [], []
for course in sorted({d.split("/")[0] for d in glob.glob("*/_pipeline/*/people.json")}):
    rows, seen, n, title = [], dict.fromkeys(names, 0), 0, course
    for d in sorted(glob.glob(glob.escape(course) + "/_pipeline/*/")):
        data = b.people_data(d)
        if not data:
            continue
        cfg = json.load(open(d + "report.json", encoding="utf-8"))
        title, n, cells = cfg.get("course", "İleri Araştırma Yöntemleri ve Etik"), n + 1, []
        for x in names:
            q = data.get(x, {"present": False, "items": []})
            seen[x] += q["present"]
            cells.append(("✅ Katıldı" if q["present"] else "➖ Listede yok") + "".join(f"<br>`{b.short_time(t)}` {plain(i)}" for t, i in q["items"]))
        rows.append(f"| {cfg['short']}<br>{cfg['subtitle'][:10]} | " + " | ".join(cells) + " |")
    out.append(f"## {title}\n\n| Ders | " + " | ".join(names) + " |\n|---" * 1 + "|---" * len(names) + "|\n" + "\n".join(rows) + "\n")
    totals.append(f"| {title} | " + " | ".join(f"{seen[x]} / {n}" for x in names) + " |")
head = f"# {' ve '.join(names)}: katılım ve adımızın geçtiği yerler\n\nKatılım, LMS oturumunun katılımcı listesine göre. Zamanlar kaydın oynatıcı zamanıdır.\n\n| Ders | " + " | ".join(names) + " |\n|---" + "|---" * len(names) + "|\n" + "\n".join(totals) + "\n\n"
open("Katilim ve adimiz gecen yerler.md", "w", encoding="utf-8").write(head + "\n".join(out))
print("ok", len(out), "courses")
