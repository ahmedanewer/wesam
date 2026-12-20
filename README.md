# Wesam — AI Video Studio

Wesam is a local, AI-assisted video studio that runs on your own machine. You open it in your
browser at `http://127.0.0.1:8000`, upload your footage, and describe the edit you want. The
program analyses the video, turns your words into a structured editing plan, executes it with
FFmpeg, and gives you a preview and a finished file.

No account, no cloud storage, no Docker. Your videos stay on your disk.

> **New here? Start with [INSTALL.md](INSTALL.md)** — every step in Arabic and English: downloading,
> installing Python and FFmpeg, the first run, the first project, adding an AI key, troubleshooting,
> and where your data lives.
>
> **Windows, nothing installed?** Double-click **`Wesam.bat`**. It fetches its own Python and FFmpeg
> on the first run (about 130 MB, once), installs the packages, and opens the app in your browser.
> No Python install, no PATH editing, no terminal. The manual route in INSTALL.md still works.

**Status: All seven phases are built and working** — foundation, the FFmpeg editing engine, the AI
assistant with allow-listed plans you approve, smart cuts measured from the real media, captions
transcribed on the machine, the audio studio, an interactive timeline, auto reels, AI tools, and the
export centre. See [Roadmap](#roadmap) for what is deliberately not there yet. This README describes exactly what works today, and nothing more.

## Screenshots

| Dashboard (Arabic, RTL) | Editor (Arabic, RTL) |
| --- | --- |
| ![Dashboard in Arabic](docs/screenshots/noor-dashboard.png) | ![Editor in Arabic](docs/screenshots/noor-editor.png) |

| Projects | New project |
| --- | --- |
| ![Projects page](docs/screenshots/noor-projects.png) | ![New project dialog](docs/screenshots/noor-new-project.png) |

| Editor: smart cuts, assistant, edit list, timeline | AI configuration |
| --- | --- |
| ![Editor panels](docs/screenshots/noor-editor-timeline.png) | ![AI key settings](docs/screenshots/noor-settings.png) |

| English interface |
| --- |
| ![Editor in English](docs/screenshots/noor-editor-en.png) |

These are real screenshots of this build running with real uploaded clips.

---

## What works today (Phase 1)

| Area | What is real right now |
| --- | --- |
| Dashboard | Live counts from SQLite: projects, video files, storage used, configured AI providers, recent projects, recent activity, disk space, FFmpeg status |
| Projects | Create, list, open, rename, change type / aspect / language, duplicate (copies files), delete (removes files from disk) |
| Uploads | Drag-and-drop or file picker, streamed to disk with a real progress bar (bytes actually sent), size and duration limits, extension allow-list, and FFprobe validation so a fake `.mp4` is rejected with a clear error |
| Media metadata | Duration, resolution, frame rate, codecs, audio presence, file size, thumbnail extracted by FFmpeg at a real frame |
| Preview player | Plays the uploaded file from the server with HTTP Range requests, seek bar, play/pause, real time readout |
| AI configuration | **Any OpenAI-compatible endpoint** (OpenRouter, Groq, DeepSeek, Together, Fireworks, Mistral, xAI, Ollama, LM Studio, your own server) with base URL, key, free-text model name and optional extra headers, plus native adapters for Gemini and Anthropic. **Test connection** makes a real call. Keys and extra headers are encrypted at rest, shown only as `********abcd`, never logged |
| AI assistant | Type an instruction in Arabic or English; the assistant returns a structured plan of allow-listed operations (add/trim/split/delete/reorder clips, speed, volume, export settings). You see the summary, every step and the resulting duration before anything changes. Nothing runs until you press Apply, and every apply is one undo step |
| Undo history | Every edit is a revision: undo, redo, and a per-project history with labels, including "AI: <summary>" for assistant edits |
| Settings | Storage paths, limits, allowed formats, transcription model, interface language |
| Language | Full Arabic (RTL) and English (LTR) interface, switchable from the top bar, remembered in the browser |
| Smart cuts | Real FFmpeg analysis of the media: silences (with a loudness envelope), black stretches, scene changes and repeated shots. Every cut shows the exact source ranges it will remove, with before and after duration, and applies as one undoable revision. Keep-highlights and split-at-scenes use the same measurements. The assistant can use these operations too |
| Captions | Real transcription on your machine with faster-whisper (word timings, Arabic or English), an editable cue list, SRT and VTT download, and ASS subtitles sized to the export frame for burn-in |
| Audio studio | Cleanup on the clips (FFT noise reduction with an adjustable strength, and loudness matching to -16 LUFS), plus one music bed: any audio file in the project, looped to the timeline, with its own level, automatic ducking under speech (sidechain compression), and fade in/out. All of it is real FFmpeg work at export time and undoable |
| Auto Reels | A long video becomes a vertical short in a new project: real cut selection from the measured scenes and loudness, reframed by cropping to fill the frame (no black bars), 9:16 / 1:1 / 16:9, 720p or 1080p, with optional burned captions. The original project is never touched |
| AI tools | A page of one-click jobs that need no AI key: clean the video (silences out, noise down, loudness matched), make it vertical, keep the best 30 seconds, remove black frames, start captions. Each one reports what it changed |
| Text overlays | Titles on the timeline with their own start, end, position, size and colour, rendered into the export as real subtitle events |
| Transitions | Per-clip fade in (video and audio), saved with the clip and applied at export |
| Export centre | A page of its own: five presets (YouTube 1080p, Reels/TikTok 9:16, Instagram square, web 720p, archive MOV), pick a project and start, a live queue with real percentages and a working stop, and the export history with file size, date and download for every past render |
| Timeline | Interactive and real: a time ruler, clips on a video lane, caption cues and the music bed on their own lanes, a playhead that follows playback, click or drag on the ruler to scrub, drag a clip edge to trim it, drag a clip to reorder, and zoom (buttons, slider, fit). Trims and reorders hit the same API as the edit list and are undoable |
| Edit list | Add any uploaded video as a clip, set in/out points, split at the playhead, reorder, delete, change speed (0.25x-4x) and volume per clip |
| Editing engine | FFmpeg renders the edit list: trim, merge, speed, volume, convert to MP4 / MOV / WebM (H.264+AAC or VP9+Opus), resolution 720p-4K, aspect 16:9 / 9:16 / 1:1 / 4:5, 24/25/30/60 fps, three quality presets |
| Export | Background job with real FFmpeg progress, stop button that actually kills the encode, download link, playback of the result in the preview, and the output stays in the project after a restart |
| Tests | 78 pytest tests covering health, project CRUD, real upload + metadata, Range streaming, thumbnails, key encryption, masking, provider validation, trim/speed/merge/volume/convert, 9:16 padding, cancellation, and the full export job lifecycle |

Every button in this phase calls a real endpoint. Areas that are not built are visibly marked with
their phase number and explain themselves when clicked; nothing pretends to work.

## What is not built yet

- **Phase 4** — Smart editing: scene detection, silence removal, highlight extraction, auto reels.
- **Phase 5** — Captions and audio studio: Whisper transcription, Arabic/English subtitles, SRT
  export, noise reduction, music with ducking, voice-over.
- **Phase 6** — Interactive timeline: dragging clips, video / text / audio tracks, transitions.
- **Phase 7** — Export center: formats, resolutions, aspect ratios, quality presets, queue.

Exports today are simple renders of the edit list: no transitions, no captions, no music tracks, and
no colour controls yet. Those are Phases 5-7.

---

## Requirements

- **Windows 10 or 11** (also runs on macOS and Linux)
- **Python 3.10 or newer** — [python.org/downloads](https://www.python.org/downloads/windows/).
  During setup tick **"Add python.exe to PATH"**.
- **FFmpeg** (includes FFprobe). On Windows the simplest way is:

  ```bat
  winget install --id Gyan.FFmpeg -e
  ```

  Then close and reopen the terminal so `ffmpeg` and `ffprobe` are on `PATH`. If you prefer a
  manual install, download a build from [ffmpeg.org/download.html](https://ffmpeg.org/download.html),
  unzip it (for example to `C:\ffmpeg`), add `C:\ffmpeg\bin` to PATH, or point Wesam at the
  binaries with `WESAM_FFMPEG` and `WESAM_FFPROBE` in `.env`.

Check both are visible:

```bat
python --version
ffmpeg -version
```

## Run it on Windows

Double-click **`Wesam.bat`**: it downloads its own Python and FFmpeg, installs the packages and opens
the app. Nothing else to install.

Already have Python 3.10+ and FFmpeg on PATH? Then the old one-liner still works:

```bat
start.bat
```

> Full walkthrough, including installing Python and FFmpeg and fixing the usual problems:
> [INSTALL.md](INSTALL.md) (Arabic first, then English).

The first run creates a virtual environment in `.venv`, installs the requirements, then starts the
server and opens your browser at <http://127.0.0.1:8000>. Every later run reuses the environment
and starts immediately.

### Run it manually

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

### macOS / Linux

```bash
./start.sh
```

`python run.py` serves only on `127.0.0.1` by default, so nothing is exposed to your network.

## First steps

1. Open <http://127.0.0.1:8000> — the dashboard shows FFmpeg status in the top bar.
2. **New Project** → name it, choose type, video size and language → **Create**.
3. In the editor, drag a video into the media bin. The progress bar shows real upload progress,
   then the file is probed and a thumbnail is generated.
4. Click the file to preview it and see its real metadata.
5. **Settings → AI configuration** when you want AI features (Phase 3). Pick a provider, paste a
   key, choose a model, press **Test connection** — you get the provider's real answer, including
   real error messages. **Save** stores it encrypted.

The app works fully without any AI key; AI actions stay disabled and everything else keeps working.

---

## Configuration

Copy `.env.example` to `.env` and edit. Every value has a working default.

| Variable | Default | Meaning |
| --- | --- | --- |
| `WESAM_STORAGE` | `storage` | Folder for uploads, previews, exports, temp and the database |
| `WESAM_HOST` | `127.0.0.1` | Bind address (keep it local) |
| `WESAM_PORT` | `8000` | Port |
| `WESAM_OPEN_BROWSER` | `true` | Open the browser when `run.py` starts |
| `WESAM_MAX_UPLOAD_MB` | `4096` | Per-file upload limit |
| `WESAM_MAX_VIDEO_MINUTES` | `240` | Reject videos longer than this |
| `WESAM_FFMPEG` / `WESAM_FFPROBE` | `ffmpeg` / `ffprobe` | Binary names or full paths |
| `WESAM_SECRET_KEY` | generated | 44-char Fernet key used to encrypt provider keys. Empty means Wesam generates one into `storage/secrets/master.key` on first run |
| `WESAM_WHISPER_MODEL` | `base` | Transcription model used from Phase 5 |
| `WESAM_LOG_LEVEL` | `INFO` | Log level |

Provider keys can also come from `GEMINI_API_KEY`, `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in `.env`
for a first run; they are read from the environment only, never written to the database.

## How it works

```
Browser (frontend/, vanilla HTML/CSS/JS)
   │  fetch / XHR upload with real progress
   ▼
FastAPI (backend/)
   ├── api/projects.py   project CRUD, duplicate, delete
   ├── api/uploads.py    streamed upload, ffprobe validation, Range streaming, thumbnails
   ├── api/settings.py   AI providers: encrypt, mask, test, remove
   ├── api/system.py     health, dashboard stats, activity
   ├── ai/               gemini.py, openai.py, claude.py, provider_manager.py
   ├── video/analyzer.py ffprobe metadata + ffmpeg thumbnails
   ├── security.py       Fernet encryption, masking, redaction
   └── database.py       SQLite: projects, assets, ai_providers, activity
   ▼
storage/  uploads/<project>/…  previews/…  exports/…  temp/…  wesam.sqlite3  secrets/master.key
```

Uploads are written to a `.part` file and only moved into place once complete. The original file is
never modified: later phases always write new files into `storage/exports` or `storage/previews`.

### Data and backups

Everything lives under `storage/`. To back up, stop the app and copy that folder. To start over,
delete it (and `.env` if you made one) — Wesam recreates the structure on the next start.

## Security notes

- Binds to `127.0.0.1` only; there is no login because there is no remote access.
- Provider keys are encrypted with Fernet (AES-128-CBC + HMAC-SHA256) before they reach SQLite.
- The master key sits in `storage/secrets/master.key` (created with owner-only permissions where the
  OS supports it) or in `WESAM_SECRET_KEY`.
- Keys are returned to the browser only as `********abcd`; the plaintext never leaves the server.
- Key material is redacted from every message that could be logged or returned.
- `.env`, `storage/secrets/`, uploads and the database are all in `.gitignore`.
- Uploads are limited by size and duration, checked by extension, and validated by FFprobe, so a
  renamed file that is not really media is rejected.
- If `cryptography` is missing, Wesam refuses to store keys instead of writing them in plain text.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | FFmpeg/FFprobe status, version, limits |
| GET | `/api/stats` | Dashboard numbers, recent projects, activity |
| GET | `/api/projects` | List projects |
| POST | `/api/projects` | Create a project |
| GET | `/api/projects/{id}` | Project with its assets |
| PATCH | `/api/projects/{id}` | Update name/type/aspect/language/status/notes |
| POST | `/api/projects/{id}/duplicate` | Copy a project and its files |
| DELETE | `/api/projects/{id}` | Delete a project and its files |
| POST | `/api/projects/{id}/assets` | Upload a video, audio file or image |
| GET | `/api/assets/{id}/file` | Stream the file (supports Range) |
| GET | `/api/assets/{id}/thumb` | JPEG thumbnail |
| DELETE | `/api/assets/{id}` | Delete a file from disk and database |
| GET | `/api/settings/ai/catalog` | Providers, purposes, hints |
| GET | `/api/settings/ai` | Saved providers, keys masked |
| POST | `/api/settings/ai` | Save a key (encrypted) |
| POST | `/api/settings/ai/test` | Real connection test |
| GET | `/api/settings/ai/models` | Live model list from the provider |
| DELETE | `/api/settings/ai/{provider}` | Remove a key |
| GET | `/api/settings/app` | Storage paths and limits |
| GET | `/api/assistant/operations` | The allow-list of operations the assistant may use |
| POST | `/api/projects/{id}/assistant/plan` | Turn an instruction into a plan (nothing applied yet) |
| POST | `/api/projects/{id}/assistant/apply` | Apply an approved plan |
| POST | `/api/projects/{id}/assistant/discard` | Drop a plan |
| GET | `/api/projects/{id}/assistant/plans` | Plans for this project |
| POST | `/api/projects/{id}/undo` / `/redo` | Move through the edit history |
| GET | `/api/projects/{id}/history` | Edit history with labels |
| GET | `/api/projects/{id}/edit` | The edit list, its duration, target size and estimate |
| PUT | `/api/projects/{id}/edit` | Replace the whole edit list |
| POST | `/api/projects/{id}/edit/segments` | Add a clip (asset, in, out) |
| PATCH | `/api/projects/{id}/edit/segments/{sid}` | Trim, speed or volume a clip |
| DELETE | `/api/projects/{id}/edit/segments/{sid}` | Remove a clip |
| POST | `/api/projects/{id}/edit/segments/{sid}/split` | Split a clip at a source time |
| POST | `/api/projects/{id}/edit/reorder` | Reorder the clips |
| PUT | `/api/projects/{id}/edit/export` | Format, resolution, aspect, fps, quality |
| POST | `/api/projects/{id}/export` | Start a real export job |
| GET | `/api/jobs` | Jobs, newest first |
| GET | `/api/jobs/{id}` | Job status, progress, error |
| POST | `/api/jobs/{id}/cancel` | Stop a running export |
| GET | `/api/jobs/{id}/file` | Download the finished file |
| DELETE | `/api/jobs/{id}` | Delete a job and its output |

Interactive docs while the app runs: <http://127.0.0.1:8000/docs>

## Tests

```bat
pip install -r requirements-dev.txt
python -m pytest tests -q
```

The suite builds a real two-second MP4 with FFmpeg, uploads it, and asserts on the metadata that
comes back, the byte ranges served to the player, the thumbnail, and the encrypted key storage.

## Roadmap

1. **Foundation** (done) — dashboard, projects, uploads, AI key management.
2. **Video engine** (done) — edit list, FFmpeg trim/split/merge/convert/speed/volume, background
   export jobs with real progress and cancellation.
3. **AI integration** (done) — provider-agnostic planner emitting a validated, allow-listed
   operation list, shown for approval before anything runs. No free-form code execution.
4. **Smart editing** (in progress) — real FFmpeg analysis (silences, black stretches, scene changes,
   repeated shots, loudness), smart cuts with a review list before applying, and the same operations
   available to the assistant.
5. **Captions and audio** — Whisper transcription with word timings, Arabic/English subtitles, SRT,
   burn-in, noise reduction, music with ducking, voice-over.
6. **Timeline editor** — video, text and audio tracks; split, trim, reorder, transitions, live
   preview.
7. **Export center** — MP4/MOV/WebM, 720p–4K, aspect ratios, frame rates, quality presets, queue,
   progress, download.


## Design

The interface is «نُور» Noor: a floating pill navigation instead of a sidebar, soft glass panels on
an ambient violet field, big rounded tiles, a bento dashboard whose hero is the latest project, and
generous Arabic typography. The look lives in `frontend/css/theme.css`, loaded after the base system
so every page and panel shares it.

Type is bundled, not fetched: IBM Plex Sans Arabic (body) and Almarai (display), both under the SIL
Open Font License, in `frontend/fonts/`. The app runs fully offline.

Screenshots of every page are in `docs/screenshots/` (`noor-*.png`).

## Known limits

- The edit list is edited through fields and buttons, not by dragging on the timeline (Phase 6).
- Exports always re-encode the whole timeline; there is no smart rendering of untouched parts.
- The assistant still cannot write captions or music, and it cannot see faces or read on-screen text.
  It measures silence, black frames, scene changes, repeated shots and loudness through FFmpeg, and
  it says plainly when a request needs something it cannot do yet.
- One export runs at a time (a single worker), so a second export waits its turn.
- Single user, single machine. No multi-user accounts or remote access.
- Uploads are validated but the app trusts files already on your disk; do not run it on an
  untrusted machine.
- Transcription (Phase 5) runs on CPU by default; long videos will be slow without a GPU build.
- The interface is Arabic-first with a full English translation; other languages are not started.

## License

MIT — see [LICENSE](LICENSE). Author: Ahmed Anwar.
