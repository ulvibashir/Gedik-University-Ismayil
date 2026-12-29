import html
import json
import os
import re
import subprocess
import sys
import tempfile

SCR = os.path.dirname(os.path.abspath(__file__))

FIXES = [
    ("beslem üyesi", "Bestem Esi"), ("Beslem", "Bestem"), ("Bestem Üyesi", "Bestem Esi"),
    ("Mühendiski Yönetim", "Mühendislik Yönetimi"), ("Durağın değildir", "Durağan değildir"),
    ("evreni anlama ve ayran tanımlama", "evreni anlama ve tanımlama"), ("aksında hakim", "aslında hakim"),
    ("iş birliğinin bir hastanesinde", "iş birliğinin bir ürünü"), ("ayırdığına", "ayırdına"),
    ("öğrene etkinliklerinin", "öğrenme etkinliklerinin"), ("Tepeki", "Tabii ki"),
    ("İlyada ve Odessa", "İlyada ve Odysseia"), ("Hasidarius'un Teogani", "Hesiodos'un Teogoni"),
    ("Ömer Ayyan", "Ömer Hayyam"), ("İbnül Heysem", "İbnü'l-Heysem"), ("görevlilik kuramı", "görelilik kuramı"),
    ("John Gribble'in", "John Gribbin'in"), ("büyük fayının", "büyük payının"),
    ("yordayı özelliğinden", "yordayıcı özelliğinden"), ("teknolojindeki", "teknolojideki"),
    ("ayandırmasını", "dayandırmasını"), ("Dünya anlayan bilgi bölgelerinde", "Dünya'nın hangi bölgelerinde"),
    ("anlamı olan anı vermesiyle", "anlama olanağı vermesiyle"), ("Ya akşamlar.", "İyi akşamlar."),
    ("geometriği", "geometriyi"), ("bilim insan adamlarının", "bilim insanlarının"),
    ("bilgi ve bilimin gelişine", "bilgi ve bilimin gelişimine"),
    ("Bir sonraki videoda görüşmek üzere.", ""), ("İzlediğiniz için teşekkür ederim.", ""),
    ("hipotezlerinin", "hipotezlerin"), ("SPS", "SPSS"), ("SPSSS", "SPSS"), ("APA7", "APA 7"),
    ("Yöne illim", "Yöneylem"), ("yöne illim", "yöneylem"), ("Yöne illem", "Yöneylem"), ("yöne illem", "yöneylem"),
    ("durum sağlık yaklaşım", "durumsallık yaklaşım"), ("Rothschildberger", "Roethlisberger"), ("Western Elektrik", "Western Electric"),
    ("MacGregor", "McGregor"), ("McRacker", "McGregor"), ("Brensiz Likert", "Rensis Likert"), ("Egris", "Argyris"),
    ("Masronlu", "Maslow'un"), ("Oichi", "Ouchi"), ("Telerizm", "Taylorizm"), ("Habikaze", "Kamikaze"),
    ("Alice Pressley", "Elvis Presley"), ("Mürgen", "Müjgan"), ("Fadayet", "Fadayat"), 
    ("Meman", "Mehman"), ("Mehnem", "Mehman"), ("ihtihdam", "istihdam"), ("hükümelenme", "kümelenme"),
    ("Adem'in merkezi yetkilik", "ademi merkeziyetçilik"), ("Adem'i merkeziyetçilik", "ademi merkeziyetçilik"),
    ("satmanlaşma", "departmanlaşma"), ("COBI", "KOBİ"), ("Beş anne 1K", "5N1K"), ("beşen bir K", "5N1K"),
    ("Samanla yol", "Samanyolu"), ("samanlı galaksisi", "Samanyolu galaksisi"), ("cam faunusu", "cam fanusu"),
    ("VUKA", "VUCA"), ("mulatlık", "muğlaklık"), ("Temet nosya", "Temet nosce"), ("Milletli Talese", "Miletli Thales'e"),
    ("insan karnayı", "insan kaynağı"), ("Strength, Witness", "Strengths, Weaknesses"), ("Treats", "Threats"),
    ("risk yararçısı", "risk hiyerarşisi"), ("PIKO döngüsü", "PUKÖ döngüsü"), ("Yalan üretim", "Yalın üretim"),
    ("demokrasinin kılıcı", "Demokles'in kılıcı"), ("Kolombiya uzay mekiği", "Columbia uzay mekiği"),
    ("Imperial Sugar testinde", "Imperial Sugar tesisinde"), ("Green isimli gemi", "Ever Given isimli gemi"),
    ("hürümüz boğazı", "Hürmüz Boğazı"), ("Hayat Aycı", "Hata Ağacı"), ("Olay Aycı", "Olay Ağacı"), ("Hezop", "HAZOP"),
    ("Bırak kılçığı", "Balık kılçığı"), ("kökler analizi", "kök neden analizi"), ("risk madresi", "risk matrisi"),
    ("tedavikçi", "tedarikçi"), ("tedaviçi", "tedarikçi"), ("terayakçi", "tedarikçi"), ("Altıl kapasite", "Atıl kapasite"),
    ("Bermuda şeytan üç kere", "Bermuda Şeytan Üçgeni"), ("Süreç kanalı", "Süveyş Kanalı"), ("nakit kışı", "nakit akışı"),
    ("bilirsizlik", "belirsizlik"),
    ("Ferrer Taylor", "Frederick Taylor"), ("Henry Fayol", "Henri Fayol"), ("Beberde", "Weber'de"), ("Beber'in", "Weber'in"),
    ("satanlatlaştırılabiliriz", "standartlaştırabiliriz"), ("silah şöller", "silahşörler"),
    ("Emman'cığım", "Mehman'cığım"), ("Vefancığım", "Mehman'cığım"), ("Megantropi", "Negentropi"), ("unsoft maddesi", "Ansoff matrisi"),
    ("RIDAN dediğimiz", "redundant dediğimiz"), ("Spot açısından", "SWOT açısından"), ("Çeviri ve Altyazı M.K.", ""), ("Altyazı M.K.", ""),
    ("Bir sonraki videoda görüşürüz.", ""), ("Fuat Valiza'da", "Fuad Valizada"),
    ("Aşkin Rızazade", "Agshin Rzazade"), ("Ken Kasımov", "Kanan Gasimov"), ("Kenan Gasimov", "Kanan Gasimov"), ("Kanan Gassimov", "Kanan Gasimov"),
    ("Kanaka Mamadol", "Khanagha Mammadov"), ("Mehmet Bey'den sonra", "Mehman Bey'den sonra"), ("OpenAli'de", "OpenAlex'te"),
    ("Prisma 2027", "PRISMA 2020"), ("izdiham", "istihdam"), (" uzam ", " UZEM "),
    ("Taysat", "TAYSAD"), ("kereyetsu", "keiretsu"), ("Kereyetsu", "Keiretsu"), ("kere yurtusu", "keiretsu"), ("keriyet su", "keiretsu"),
    ("kiriyotus", "keiretsu"), ("COSGAP", "KOSGEB"), ("net dörk", "network"), ("hetererşik", "heterarşik"), ("hiyererşik", "hiyerarşik"),
    ("Bençmark", "Benchmark"), ("bençmark", "benchmark"), ("Yağın üretimin", "Yalın üretimin"), ("şebiki", "şebeke"), ("Şebek örgüt", "Şebeke örgüt"),
]
# Corrections for this repo only (the student's own name, classmates, course terms): one "wrong > right" per line.
_LOCAL = os.path.abspath(os.path.join(SCR, "..", "..", "..", "..", "transcript_fixes.txt"))
if os.path.exists(_LOCAL):
    for _line in open(_LOCAL, encoding="utf-8"):
        if " > " in _line and not _line.startswith("#"):
            _a, _b = _line.rstrip("\n").split(" > ", 1)
            FIXES.append((_a, _b))
HALLU = re.compile(r"^(İzlediğiniz için teşekkür(ler| ederim)\.?|Altyazı M\.K\.?|Abone olmayı unutmayın.*|Abone ol.*|Bu videoyu beğen.*|Videoyu beğenmeyi unutmayın.*|.*videoda görüşmek üzere\.?|\[.*\]|\(.*\))$")


def hms(sec):
    sec = int(round(sec))
    return f"{sec // 3600:02d}:{sec // 60 % 60:02d}:{sec % 60:02d}"


def clean(segments):
    out = []
    for s in segments:
        t = s["text"].strip()
        for a, b in FIXES:
            t = t.replace(a, b)
        if not t or HALLU.match(t) or s["end"] - s["start"] < 0.05:
            continue
        if out and t == out[-1]["text"] and out[-1]["who"] == s["who"]:
            continue
        if len(t.split()) >= 4 and any(t == o["text"] and o["who"] == s["who"] for o in out[-10:]):
            continue
        out.append({**s, "text": t})
    return out


LECTURER = {"name": None}


def detect_lecturer(segments, work=None):
    cfg = os.path.join(work, "report.json") if work else ""
    if cfg and os.path.exists(cfg):
        name = json.load(open(cfg, encoding="utf-8")).get("lecturer")
        if name:
            LECTURER["name"] = name
            return
    totals = {}
    for s in segments:
        if "(ekran)" not in s["who"]:
            totals[s["who"]] = totals.get(s["who"], 0) + s["end"] - s["start"]
    LECTURER["name"] = max(totals, key=totals.get) if totals else None


def speaker(who):
    return "Hoca" if who == LECTURER["name"] or who.replace(" (ekran)", "") == LECTURER["name"] else who.title()


def transcript_html(segments, sections):
    parts = []
    bounds = sections + [(10 ** 9, "")]
    for i, (lo, title) in enumerate(sections):
        hi = bounds[i + 1][0]
        segs = [s for s in segments if lo <= s["start"] < hi]
        if not segs:
            continue
        parts.append(f'<h3>{html.escape(title)} <span class="t">{hms(lo)}</span></h3>')
        cur, cur_who, cur_t = [], None, None
        for s in segs:
            if cur and (s["who"] != cur_who or s["start"] - cur_t > 55):
                parts.append(para(cur_who, cur_t, cur))
                cur = []
            if not cur:
                cur_who, cur_t = s["who"], s["start"]
            cur.append(s["text"])
        if cur:
            parts.append(para(cur_who, cur_t, cur))
    return "\n".join(parts)


def para(who, t, texts):
    sp = speaker(who)
    label = "" if sp == "Hoca" else f'<b class="sp">{html.escape(sp)}:</b> '
    cls = "tr" if sp == "Hoca" else "tr st"
    return f'<p class="{cls}"><span class="t">{hms(t)}</span> {label}{html.escape(" ".join(texts))}</p>'


CSS = open(os.path.join(SCR, "report.css"), encoding="utf-8").read()


ROOT = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
_PEOPLE = os.path.join(ROOT, "people.json")
PEOPLE = json.load(open(_PEOPLE, encoding="utf-8"))["people"] if os.path.exists(_PEOPLE) else []


def highlight(body):
    """Mark the followed people's names (people.json at the repo root) in the visible text only."""
    if not PEOPLE:
        return body
    parts = re.split(r"(<[^>]+>)", body)
    for p in PEOPLE:
        last = p["name"][len(p["first"]):].strip()
        skip = "".join(rf"(?!\s+{re.escape(x)})" for x in p.get("not_followed_by", []))
        rx = re.compile(rf"\b{re.escape(p['first'])}\b{skip}(?:\s+{re.escape(last)}\b)?")
        parts = [x if x.startswith("<") else rx.sub(lambda m: f'<span class="{p["class"]}">{m.group(0)}</span>', x) for x in parts]
        parts = re.split(r"(<[^>]+>)", "".join(parts))
    return "".join(parts)


def short_time(sec):
    h, m, s = int(sec) // 3600, int(sec) // 60 % 60, int(sec) % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def people_data(work):
    f = os.path.join(work, "people.json")
    return json.load(open(f, encoding="utf-8")) if PEOPLE and os.path.exists(f) else None


def people_box(work):
    data = people_data(work)
    if not data:
        return ""
    rows = ""
    for p in PEOPLE:
        d = data.get(p["name"], {"present": False, "items": []})
        if d["items"]:
            what = "<ul>" + "".join(f'<li><span class="t">{short_time(t)}</span> {x}</li>' for t, x in d["items"]) + "</ul>"
        else:
            what = "Adı geçmedi, konuşmadı, sohbete yazmadı." if d["present"] else "Adı geçmedi."
        rows += f'<tr><td style="width:20%"><b>{html.escape(p["name"])}</b></td><td style="width:16%">{"Katıldı" if d["present"] else "Katılımcı listesinde yok"}</td><td>{what}</td></tr>'
    names = " ve ".join(p["name"] for p in PEOPLE)
    return f'<div class="people"><b>{html.escape(names)} bu derste</b><table><tr><th>Kim</th><th>Katılım</th><th>Adının geçtiği ve konuştuğu yerler</th></tr>{rows}</table></div>\n'


def people_table(works):
    data = [(json.load(open(os.path.join(w, "report.json"), encoding="utf-8")), people_data(w)) for w in works]
    data = [x for x in data if x[1]]
    if not data:
        return ""
    head = "".join(f'<th>{html.escape(p["name"])}</th>' for p in PEOPLE)
    rows, seen = "", {p["name"]: 0 for p in PEOPLE}
    for cfg, d in data:
        cells = ""
        for p in PEOPLE:
            q = d.get(p["name"], {"present": False, "items": []})
            seen[p["name"]] += q["present"]
            cells += "<td>" + ("✔ Katıldı" if q["present"] else "- Listede yok") + "".join(f'<br><span class="t">{short_time(t)}</span> {x}' for t, x in q["items"]) + "</td>"
        date = cfg["subtitle"].split(" - ")[0]
        rows += f'<tr><td><a href="#{cfg["id"]}">{html.escape(cfg["short"])}</a><br><span class="note">{html.escape(date[:10])}</span></td>{cells}</tr>'
    total = "".join(f"<td><b>{seen[p['name']]} / {len(data)} ders</b></td>" for p in PEOPLE)
    title = " ve ".join(p["name"] for p in PEOPLE)
    return f'<h2>{html.escape(title)}: katılım ve adlarının geçtiği yerler</h2>\n<table><tr><th style="width:14%">Ders</th>{head}</tr>{rows}<tr><td><b>Toplam</b></td>{total}</tr></table>\n'


def lecture_body(work):
    cfg = json.load(open(os.path.join(work, "report.json"), encoding="utf-8"))
    segs = clean(json.load(open(os.path.join(work, "segments.json"), encoding="utf-8")))
    detect_lecturer(segs, work)
    summary = open(os.path.join(work, "summary.html"), encoding="utf-8").read()
    sections = [(int(a), b) for a, b in cfg["sections"]]
    body = f'<section class="lecture"><h1 id="{cfg["id"]}">{html.escape(cfg["heading"])}</h1>\n'
    body += f'<div class="sub">{html.escape(cfg["subtitle"])}</div>\n'
    body += people_box(work) + summary
    screens_file = os.path.join(work, "screens.json")
    if cfg.get("screens_dir") and os.path.exists(screens_file):
        shots = json.load(open(screens_file, encoding="utf-8"))
        root = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
        sdir = os.path.join(root, cfg["screens_dir"])
        if shots:
            body += '<h2 class="pb">Ekran paylaşımı görüntüleri</h2>\n<p class="note">' + html.escape(cfg.get("screens_note", "Hocanın ekranında gösterdiği soru, veri ve çözümler.")) + ' Dosyalar ders klasöründeki "Ekran paylasimi" alt klasöründe.</p>\n'
            for s in shots:
                path = os.path.join(sdir, s["file"])
                if os.path.exists(path):
                    body += (f'<figure class="shot"><img src="file://{html.escape(path)}">'
                             f'<figcaption><span class="t">{hms(s["player"])}</span> {html.escape(s.get("caption", ""))}</figcaption></figure>\n')
    body += '<h2 class="pb">Ek: Tam transkript</h2>\n<p class="note">Otomatik transkript (Whisper large-v3-turbo). Zamanlar Perculus oynatıcı zamanıdır. Özel isimler düzeltildi; ses tanıma aracının sessizlikte ürettiği tekrar satırları çıkarıldı. Öğrenci konuşmaları isimle işaretlidir.</p>\n'
    body += transcript_html(segs, sections) + "</section>"
    return cfg, highlight(body)


def page(title, body, footer):
    css = CSS.replace("@@FOOTER@@", footer)
    return f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{css}</style></head><body>{body}</body></html>'


def render(html_text, html_path, pdf_path):
    open(html_path, "w", encoding="utf-8").write(html_text)
    subprocess.run([next((p for p in ("/opt/homebrew/bin/weasyprint", "/usr/local/bin/weasyprint") if os.path.exists(p)), "weasyprint"), html_path, pdf_path], check=True, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "lecture":
        work, pdf = sys.argv[2], sys.argv[3]
        cfg, body = lecture_body(work)
        render(page(cfg["heading"], body, cfg.get("course", "İleri Araştırma Yöntemleri ve Etik") + " - " + cfg["short"]), os.path.join(tempfile.gettempdir(), "gedik_lecture.html"), pdf)
        print("ok", pdf)
    elif mode == "master":
        pdf, cover, works = sys.argv[2], sys.argv[3], sys.argv[4:]
        bodies, toc = [], []
        for w in works:
            cfg, body = lecture_body(w)
            bodies.append(body)
            toc.append(f'<li><a href="#{cfg["id"]}">{html.escape(cfg["heading"])}</a><br><span class="note">{html.escape(cfg["subtitle"])}</span></li>')
        cov = open(cover, encoding="utf-8").read().replace("<!--TOC-->", "<ol class=\"toc\">" + "".join(toc) + "</ol>")
        mark = "<h2>Dönemin konu haritası</h2>"
        cov = highlight(cov.replace(mark, people_table(works) + mark, 1))
        course = cfg.get("course", "İleri Araştırma Yöntemleri ve Etik")
        render(page(course + " - Tüm Dersler", cov + "".join(bodies), course + " - Tüm ders kayıtları"), os.path.join(tempfile.gettempdir(), "gedik_master.html"), pdf)
        print("ok", pdf)
    elif mode == "transcript":
        work, txt = sys.argv[2], sys.argv[3]
        segs = clean(json.load(open(os.path.join(work, "segments.json"), encoding="utf-8")))
        detect_lecturer(segs, work)
        with open(txt, "w", encoding="utf-8") as out:
            for s in segs:
                out.write(f"[{hms(s['start'])}] {speaker(s['who'])}: {s['text']}\n")
        print("ok", txt)
