---
name: gedik-lesson
description: Process a new Gedik University lesson end to end - find the recording and files in the LMS (ue.gedik.edu.tr) and Perculus replay, download every stored audio stream, shared PDF and screen share, transcribe Turkish speech locally with whisper.cpp, save the questions and solutions shown on screen as images, write a per-lecture study PDF (summary, announcements, topic notes, exam points, full timestamped transcript), rebuild the course master PDF, save everything into the GEDIK folder and push it. Use when the user says there is a new lesson / new lecture / new recording ("yeni ders", "new lesson", "yeni hafta", "dersin kaydı geldi"), asks to check all courses for new lessons ("check lessons", "yeni ders var mı", "dersleri kontrol et", "/gedik-lesson" with no course named), or asks to redo or add a lecture for any Gedik course.
---

# Gedik lesson pipeline

Nothing personal is written in this skill, and there is no config file. Everything about the student is read fresh on every run, so the same folder works for any student of the university on their own Mac:

| What | Where it comes from |
|---|---|
| The student's name | The LMS page header after sign-in (the name next to "Öğrenci"); write it in normal case. This is "the student" below. |
| The courses | Every course card under "Derslerim" on the LMS home page, whatever they are. |
| The lecturer of a course | The name shown on that course's page. |
| The repo | The git repository this skill folder sits in: `git rev-parse --show-toplevel` from this file's directory. Never assume a path; if the shell is not inside it, `cd` there first and stop if that fails. |
| The course folder | The existing top-level folder whose name is the course title without Turkish letters (ş may be written `s` or `sh`). If there is none, create one: ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u. |
| Time zone | The Mac's own time zone (`date +%Z%z`). Session times in the notes are Turkey time, as the LMS shows them; when telling the student a time, give Turkey time and, if the Mac's zone differs, the Mac's local time too. |
| Tools | Run `bash scripts/setup.sh` at the start of every run. It installs whatever is missing (Homebrew packages and the 1.6 GB speech model) and does nothing when all is present. On a first run tell the student what will be installed, then run it in the background. Exit code 2 means Homebrew itself is missing: its installer asks for the Mac password, so show the student the printed command to run themselves, and continue when they say it is done. |
| Whether to push | `git config --get gedik.push` in the repo. `true` means push after committing. Anything else means commit only and tell the student the commits are local. Set it only when the student says they want pushes: `git config --local gedik.push true`. |

Scripts are in `scripts/` next to this file. All study output is written in Turkish, because the courses and exams are Turkish; talk to the student in the language they write in.

**First run on a new Mac or in an empty folder:** run `scripts/setup.sh` first (see Tools above). If the folder is not a git repository, run `git init`. Sign-in is the student's own: if the LMS shows its sign-in page, ask them to sign in in the browser pane and never type a password. Then run the normal check below; course folders are created as courses are found.

**No audio or video is kept.** Recordings are downloaded only to be transcribed. Nothing with sound or picture in motion goes into the repo or stays on disk: no `.m4a`, `.mp3`, `.wav`, `.webm`, `.mp4`. What stays per lesson is the study PDF, the timestamped transcript, the files shown in class, the screen-share key frames (still images) and the `_pipeline` data. The audio alone was 88% of the repo before it was removed from the files and from the git history.

## Check all courses (default when no course is named)

When the student names a course, match it by meaning against the "Derslerim" cards: spelling mistakes, missing Turkish letters and partial names are fine. Ask only when the name fits two cards. Process only that course.

When the skill runs without a specific course, check every course below for new material and process all of it without asking.

1. Open `https://ue.gedik.edu.tr/` in the browser pane. Read the student's name and the list of course cards. Open each course from its card on the home page by clicking it: a pasted course URL returns 404.
2. Run `scripts/capture_replay_urls.js` on the course page. For each "Tekrarını İzle" item, read the date from its header ("30 Eylül | 11:00").
3. A recording is new when no lesson folder in `02 Ders Kayitlari/` ends with that date (`<lesson> - YYYY-MM-DD`). A document is new when it is not already in `01 Ders Notlari/`, `03 Sinav/` or `04 Odev - Sunum/`. Also read new week items that are announcements (exam dates, postponements) and put them on the course cover.
4. Collect the new lessons of all courses first, then extract every manifest (the links last 2 hours), then run all pipelines in one `nohup` batch with `serialize_whisper.sh`, then continue with steps 5a-10 for each lesson.
5. Commit once per course that changed, then push. Report per course: new lessons, announcements that affect the user, and "no new lessons" for the others.
6. If a course card has no folder yet, create its folder with the layout below, and process it the same way.

The browser session must be signed in to `ue.gedik.edu.tr`; if a sign-in page shows, ask the user to sign in in the pane, then continue. A run of all four courses with several new lectures takes one to three hours, mostly whisper.

## Folder layout (keep it)

```
GEDIK/<Course>/
  01 Ders Notlari/        "<N>. hafta - Ders Notu.pdf"  (LMS notes + PDFs shown in class that are not in the LMS)
  02 Ders Kayitlari/<lesson> - <YYYY-MM-DD>/
      <lesson> - Ders Ozeti ve Transkript.pdf   Derste sunulan - *.pdf
      Transkript (zaman damgali).txt             (no audio or video file: see the rule above)
      Ekran paylasimi/ekran_HH-MM-SS.jpg          (screen-share key frames, when the lecturer shared a screen)
  03 Sinav/   04 Odev - Sunum/
  _pipeline/<NN - lesson>/  manifest.json (URLs stripped) segments.json summary.html report.json
  _pipeline/cover.html      master cover: course facts, presentation schedule, exam answer key
  <Course> - Tum Dersler.pdf  master PDF of all lectures
```

Lessons are named by the lecturer's numbering in the session title (for example "7. hafta"), not the LMS week. The LMS week can differ: the "1. hafta" recording sits under LMS Hafta 2.

## Prerequisites (one-time per Mac)

- `scripts/setup.sh` installs `ffmpeg whisper-cpp weasyprint poppler` with Homebrew. The scripts use the Homebrew copy of weasyprint, because on some Macs an older broken copy exists in the Python framework path.
- Model: `~/.cache/whisper/ggml-large-v3-turbo.bin` (about 1.6 GB), from huggingface `ggerganov/whisper.cpp`. Pass another file with the `WHISPER_MODEL` environment variable.
- Python's certificate store on this Mac is broken, so the scripts download with `curl`, not urllib.
- Run Python with `python3 -I`.

## Steps

1. **Plan.** Keep a task list. Ask nothing up front: the user wants the whole flow done.
2. **Find the lesson in the LMS.** Use the built-in browser pane. The user is signed in at `ue.gedik.edu.tr`; if a sign-in page shows, ask them to sign in there. Open the course from "Derslerim". Run `scripts/capture_replay_urls.js` in the page. It clicks every week header and every "Tekrarını İzle" and "İndir" button, captures the Perculus replay URLs (`https://gedik.perculus.com/app/?c=...`) and the presigned file URLs, and stores them in `window.__inventory`. If the tool call times out, read `window.__inventory` in a second call. Compare with `_pipeline/` to find what is new.
3. **Save new LMS documents** with `curl` into `01 Ders Notlari/` (notes) or `03 Sinav/` and `04 Odev - Sunum/`. Presigned S3 links last 2 hours.
4. **Open each new replay in a new tab.** Fastest path: the replay's event-log index request works with its `t=` token alone, without cookies. Read the index URL in the tab with `performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('/iapi/files/replay/') && n.includes('/index?'))`, pause the player, then run `python3 -I scripts/extract_manifest.py '<index url>' <workdir> '<session title>' '<whisper prompt>'`. It writes the compact `manifest.json` straight to disk, so no stream list passes through the conversation (a presentation session had 51 streams). Use the in-page script below only if that fails. Navigating straight to a file URL triggers a download dialog, so don't. Run `scripts/extract_manifest.js` in the replay tab and write the returned JSON to a scratch work dir as `manifest.json`. Store the script once in `localStorage` (key `__gx`) on gedik.perculus.com and run `await eval(localStorage.getItem('__gx'))` in later tabs. Prefer the compact output: streams as `[who, "C"|"S", start, streamId-without-session-prefix, X-Amz-Date, X-Amz-Signature]` and files as `[t, name, path]`, plus `sess` and `tok`. `process_session.py` rebuilds the presigned URLs from that, so less text passes through the conversation. The browser pane cannot reach a localhost receiver, so posting the manifest to a local server does not work. It pauses the player, unpacks the session event log, and asks Perculus for a presigned link for every recorded stream. Streams that were never stored return 404 and are skipped.
5. **Download and transcribe.** First run `python3 -I scripts/download_streams.py <workdir> 12 "<lesson folder>"` for every lesson, right after its manifest: the lesson folder argument also saves the files shown in class, whose token expires after about 30 minutes. Then: the storage serves about 130 KB/s per connection, so it fetches every stream over 12 parallel connections and splits large streams into byte ranges (a 320 MB session took under a minute; one connection needs half an hour and risks the 2-hour link expiry). `process_session.py` then skips the files that already exist. On the LMS home page, wait about 6 seconds after it loads before clicking a course card, or the click does nothing. Then run in the background:
   `python3 -I scripts/process_session.py <workdir> "<Course>/02 Ders Kayitlari/<lesson> - <date>"`
   It downloads the shared PDFs (`Derste sunulan - *.pdf`) and every stream, transcribes each with whisper (Turkish, prompt with course terms), merges the segments on the player clock with speaker names into `segments.json`, and stops there: it does not write an audio file. (`scripts/mix_audio.py` can still mix every participant's stream into one m4a, and `KEEP_AUDIO=1` makes `process_session.py` call it, but only when the user asks for the audio of a specific lesson; such a file is git-ignored and must not be committed.) The lecturer is detected as the speaker with the most audio, so it works for any course; the PDF labels that person "Hoca" and shades student turns. Rewrite `Transkript (zaman damgali).txt` from the cleaned segments with `python3 -I scripts/build_session_report.py transcript <workdir> "<lesson folder>/Transkript (zaman damgali).txt"`, so filler lines are gone and the lecturer is labelled "Hoca". It downloads every stream before transcribing anything, because the presigned links expire after 2 hours and the serialized whisper queue can take longer. The whisper prompt is the manifest `prompt` value, or "<course> dersi." from the session title, so add a `"prompt"` with course terms to the manifest. It skips work already done, so reruns are safe. A download that breaks with curl error 92 can be resumed with `curl -C -` while the link is valid. When running several sessions, start `bash scripts/serialize_whisper.sh` in the background so only one whisper runs at a time; four at once nearly ran out of RAM. Start the batch with `nohup ... &` so it survives a Claude Code restart, which kills ordinary background jobs. For many lessons, summaries can be written in parallel by subagents, one per lesson, each reading the full condensed transcript and the slides.
   **Progress screen.** When a batch starts, write `~/.cache/gedik-lesson/<repo folder name>.json`: `{"work": "<batch dir>", "repo": "<repo root>", "jobs": [{"key": "<work dir name>", "course": "<course folder>", "lesson": "<lesson folder>"}]}` with jobs of one course together, append `process <key> rc=0` and `gaps <key> done` lines to `<batch dir>/batch.log` as lessons finish, run `bash scripts/install_command.sh` once, and tell the student they can type `status` in a terminal inside the repo folder to watch it live (it shows the repo of the folder they stand in).
5a. **Check for Whisper filler loops (always).** Whisper sometimes repeats "İzlediğiniz için teşekkür ederim" or "Altyazı M.K." for 10-16 minutes while the lecturer is talking, and that stretch of the lecture is lost. Run `python3 -I scripts/find_gaps.py <workdir>...`. It prints one `fix_gaps.py` command per stretch that has no real text but speech-level audio. Run each one: it re-transcribes that range with `-mc 0` (no context carry-over, which breaks the loop) and splices it into `segments.json`. Keep `segments.orig.json` as a backup first. Breaks with music or a sound test also show up; their re-transcription is short and harmless. Do this before reading the transcript or writing the summary.
5b. **Keep every screen share (always, for every lesson).** If the manifest has a Screen stream (`"(ekran)"` in the name), run `python3 -I scripts/extract_screens.py <workdir> "<lesson folder>"`. It saves the last frame of every distinct scene, cropped to the content when a dark image viewer surrounds it, into `<lesson folder>/Ekran paylasimi/`, and writes `<workdir>/screens.json`. Then review every saved image:
   - Delete frames that are not lesson content: the Perculus "Ekran paylaşımı devam ediyor" page, the lecturer's file browser or desktop (also a privacy issue), blank or zoomed-out frames, and frames covered by taskbar pop-ups.
   - The lecturer often zooms and scrolls one photo for many minutes, so scene detection can miss views. Build a contact sheet with `ffmpeg -i <screen.webm> -vf "fps=1/45,scale=320:-1,tile=8x8" -frames:v 1 sheet.jpg`, where tile N is about N×45 s into the stream. Pick the clearest moment of each question, data table and solution, and extract it at full resolution. For a windowed viewer, crop by ratio; for a full-screen viewer, use `cropdetect=limit=0.25`.
   - Rewrite `screens.json` as a list of `{"player": <stream start + t>, "file": ..., "caption": "<Turkish caption: Örnek 1 - problem metni / veri tablosu / model / grafiksel çözüm>"}`. Put `"screens_dir": "<Course>/02 Ders Kayitlari/<lesson folder>/Ekran paylasimi"` (relative to the repo root) in `report.json`, and the PDF gets an "Ekran paylaşımı görüntüleri" section. When the images are not the lecturer's (for example students' presentation slides), set `"screens_note"` in `report.json` to a one-sentence Turkish description; it replaces the default intro line of that section. Read the images' content (problem text, numbers, model, solution steps) into the summary's topic notes too.
6. **Read the transcript.** Run `python3 -I scripts/condense.py <workdir>/segments.json`, which applies the cleanup rules and prints one paragraph per minute. Read all of it. Also read the text of every PDF shown in class (`pdftotext -layout`). For slides that are images, render the page with `pdftoppm` and look at it. For screen shares, take frames with ffmpeg (`fps=1/15`) and look at them: they have shown the homework file and the presentation order list.
7. **Write `summary.html` and `report.json`** in the work dir. Copy the structure of an existing lecture in `_pipeline/` exactly. **When there is none yet (a new student's folder), start from `templates/summary.html`, `templates/report.json` and, for the course, `templates/cover.html`**: replace every `{{...}}`, and leave no placeholder in the output. The structure is:
   - meta table;
   - "1. Kısa özet";
   - an "Önemli duyurular" box with exam, presentation, deadline and group announcements, putting anything that affects the student (the signed-in name) first, and saying plainly whether the student is in the session's participant list;
   - "2. Ders akışı" (player time, topic, slide);
   - "3. Konu notları" with the lecturer's own examples and emphasis, not only the slide text;
   - "4. Sınav için önemli noktalar" with links to exam questions;
   - "5. Sohbet ve katılım".

   In a session of student presentations a student can talk longer than the lecturer. Then set `"lecturer"` in `report.json` to the lecturer's name exactly as in the manifest, or the transcript labels the wrong person "Hoca".

   `report.json` holds `id`, `heading`, `subtitle`, `short`, and `sections`: a list of [player-seconds, title] matching topic changes.

   Leave out phone numbers, WhatsApp links and student numbers. Correct misheard names in the `FIXES` list in `build_session_report.py` (general misheard words that help every student); put the student's own name, classmates' names and one-course terms in `transcript_fixes.txt` at the repo root, one `wrong > right` per line, and add new Whisper filler lines there too ("İzlediğiniz için teşekkür ederim", "Bir sonraki videoda görüşmek üzere").
7a. **Followed people (only when `people.json` exists at the repo root).** The repo can be shared by several students; that file lists their names and highlight class (`p1` yellow, `p2` blue). For each lesson write `people.json` in the work dir: `{"<name>": {"present": true, "items": [[player-seconds, "<Turkish note>"]]}}`, one entry per listed person. `present` means the name is in the session's participant list, nothing more. `items` are the places the lecturer said their name, what they said or wrote in the chat, and their presentation. Search the transcript for misheard forms of the names too, skip classmates with the same first name (`not_followed_by`), and read the original lines around each hit before quoting. Copy the file to `_pipeline/<NN - lesson>/`. The build script then adds the box at the top of the lesson PDF, the attendance table in the master PDF and the name highlighting. After building, run `python3 -I scripts/people_page.py` to refresh the overview page at the repo root, and update the cover rows that name these people.
8. **Build the PDFs.**
   - Per lecture: `python3 -I scripts/build_session_report.py lecture <workdir> "<lesson folder>/<lesson> - Ders Ozeti ve Transkript.pdf"`
   - Copy the work dir's `segments.json`, `summary.html`, `report.json`, `screens.json` and a stripped `manifest.json` into `_pipeline/<NN - lesson>/`. Remove every `url`, `sig`, `date` and `tok` value.
   - Give `report.json` a `"course"` value, which is used in footers and the master title.
   - Lessons whose session title has no week number are named `Ders <N> - <YYYY-MM-DD>` in date order.
   - Update `_pipeline/cover.html`: topic map row, schedule, answer key sources if the lecture covers exam questions.
   - Master: `python3 -I scripts/build_session_report.py master "<Course>/<Course> - Tum Dersler.pdf" "<Course>/_pipeline/cover.html" <Course>/_pipeline/*/`. Folder names sort in lesson order.
   - Render a page or two with `pdftoppm -r 60` and look at them before calling it done.
9. **Delete the media, then commit and push.** Once the lecture PDF is built and checked, delete the work dir's `streams/` folder (every `.webm` and `.wav`): `fix_gaps.py` and `extract_screens.py` need those files, so run them before this point, not after. Check that the lesson folder holds no audio or video file. In the repo folder, run `git add -A` and commit `Add <course> <lesson> lecture notes and transcript`, with no AI attribution lines. Push to `origin` only when `git config --get gedik.push` is `true`; otherwise tell the student the commits are local. Audio and video extensions are git-ignored as a second guard; PDFs, transcripts, still images and `_pipeline` data are committed.
10. **Report** to the student in the language they write in. Cover what was new, the announcements that affect them (exams, presentations, deadlines), new exam-relevant facts, and the PDF paths. Send the lecture PDF with SendUserFile.

## Gotchas learned

- Recordings: each speaker's microphone is a separate `.webm` on S3. The lecturer may have several streams after reconnects, and students' question clips are separate short streams. Stream offsets come from the `CORE:STREAM_RECORDING` events, and player time equals session time.
- The lecturer sometimes speaks before the "audio on" event, so use the stream start time, not the audio-on time.
- Whisper splits speech into many short segments. Never drop repeated short words; only drop identical back-to-back segments or repeats of 4 or more words.
- `window.open` and `HTMLAnchorElement.prototype.click` must be hooked before clicking LMS buttons, or the replay opens a blocked popup and downloads open a save dialog.
- Use bash, not zsh, for loops over PID lists.
- A stream's audio can start long after the file does (once 53 minutes, when a student's microphone stayed muted). `process_session.py` pads the start with silence (`aresample=async=1:first_pts=0`) so the times stay right; do not remove that filter.
