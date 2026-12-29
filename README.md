# Gedik University - Business Administration (PhD)

Course materials, lecture transcripts and study notes of **İsmayıl Namazov** for the 2026-2027 fall term. The notes are in Turkish, like the courses.

Which lessons İsmayıl attended, and every place a lecturer or classmate mentioned them, is in [Katilim ve adimiz gecen yerler.md](<Katilim ve adimiz gecen yerler.md>). Each lesson PDF starts with the same information, and the name is highlighted in the text.

| Course | Contents |
|---|---|
| Bütünleşik Pazarlama İletişimi (ISL607) | 12 transcribed lectures, the lecturer's weekly slides, homework and presentation, master study PDF |
| Finansman Teorileri (ISL629) | 12 transcribed lectures, topic schedule, all rules of the final paper, master study PDF |
| İleri Araştırma Yöntemleri ve Etik (AYE601) | 9 transcribed lectures, syllabus and slides, master study PDF |
| Yapay Zekâ, Nano Teknoloji ve Veri Bilimi (ISL609) | No recordings in the LMS; what is known is in `Bilgi.md` |

Each course folder:

- `01 Ders Notlari` - lecture notes, syllabus, schedule
- `02 Ders Kayitlari` - one folder per lecture: study PDF (summary, announcements, topic notes, exam points, full transcript), timestamped transcript, the lecturer's slides shown in class. No audio or video is kept: recordings are only transcribed
- `04 Odev - Sunum` - homework and presentation files
- `<Course> - Tum Dersler.pdf` - all lectures in one PDF; its first pages list the open tasks and deadlines
- `_pipeline` - data used to rebuild the PDFs

Transcripts were made by speech recognition and contain errors. Contact details and private remarks were removed. Classmates' presentation files are not in the repo.

New lectures are added with the Claude Code skill in `.claude/skills/gedik-lesson`. `python3 .claude/skills/gedik-lesson/scripts/progress.py` shows the progress of a running job.
