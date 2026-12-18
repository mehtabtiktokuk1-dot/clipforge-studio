# ClipForge Studio — Deployment Guide

## Architecture Reality Check
GitHub Pages serves **static HTML, CSS, and JavaScript only** — it cannot execute Python, FFmpeg, yt-dlp, YuNet/MediaPipe, or Whisper.

ClipForge Studio solves this with a genuine dual-mode architecture:
1. **GitHub Pages + GitHub Actions (Zero-Server Cloud Mode)**
   - Frontend (`web/`) deploys automatically to GitHub Pages via `.github/workflows/pages.yml`.
   - Heavy video processing runs on GitHub Actions ubuntu-latest runners via `.github/workflows/clipper.yml`.
   - Clips are stored as GitHub Actions artifacts (`clips-<run_id>`, 7-day retention) and optional Releases.
   - Free-tier note: GitHub Actions public repositories get generous free minutes; private repositories have a monthly free minute quota (2,000 min/month on Free plans). Each run has a 6-hour max timeout.
2. **Local / Self-Hosted FastAPI Server Mode**
   - `python web_server.py` serves both the exact same web UI (`web/`) and a full REST API (`/api/*`) connected directly to `clipper.py`.
   - Gives you live URL metadata inspection, real-time job queue, log streaming, inline MP4 preview, ZIP download, Cookie Manager, and live `doctor` diagnostics.

## Option A: Deploy to GitHub (Recommended Free Setup)
1. Create a **new GitHub repository** (e.g., `clipforge-studio`).
2. Extract and push the complete project contents (verify `.gitignore` is included so `cookies.txt` is never pushed).
3. Enable GitHub Pages: **Settings → Pages → Source: GitHub Actions**.
4. Push to `main` (or manually trigger `.github/workflows/pages.yml` in the **Actions** tab).
5. (Optional) Add Repository Secrets under **Settings → Secrets and variables → Actions**:
   - `YT_COOKIES`: Contents of your Netscape-format `cookies.txt` (if YouTube blocks runner IPs).
   - `DEEPGRAM_API_KEY`: Optional cloud transcription (supports Urdu, Hindi, English with word timestamps).
   - `COHERE_API_KEY`: Optional Cohere transcription / LLM scoring.
   - `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`: Optional LLM scoring & hooks.
6. Open your GitHub Pages URL → go to **Integrations** → enter `owner/repo`, branch `main`, and a fine-grained PAT with **Actions: Read and write**. (The token stays strictly in browser memory and is never persisted to disk.)

## Option B: Run Locally (Full Control Center)
```bash
pip install -r requirements.txt -r requirements-web.txt
python web_server.py
```
Open `http://localhost:8000` in your browser.

The original CLI remains completely intact:
```bash
python clipper.py --mode doctor
python clipper.py --url "https://www.youtube.com/watch?v=..." --niche gaming --audio-language en
```

## Option C: Google Colab Compatibility
- Browser-cookie extraction is **not** available on Colab or GitHub Actions runners.
- Upload your Netscape `cookies.txt` using Colab's file upload into `data/cookies/cookies.txt` (or set `COOKIES_FILE=/path/to/cookies.txt`) and run `python clipper.py` or `python web_server.py`.

## YouTube Authentication & Security Rules
- **Treat cookies like passwords**: they grant access to the associated YouTube account.
- **Never commit `cookies.txt`** to Git (already excluded in `.gitignore`).
- **Never include cookies in ZIP exports or GitHub Artifacts** (blocked automatically by `web_server.py` and `.github/workflows/clipper.yml`).
- ClipForge classifies extraction errors honestly (`auth_required`, `http_403`, `http_429`, `po_token`, `audio_track_unavailable`, `access_restricted`, `js_runtime_missing`). It does **not** bypass CAPTCHA, age verification, paywalls, or membership gates.
- Keep `yt-dlp` updated (`pip install -U yt-dlp[default]`) and ensure Node.js 18+ or Deno is installed for YouTube JS challenge extraction.

## Troubleshooting
- **Missing English audio track**: `audio_language` defaults strictly to `en` (matching `en`, `en-US`, `en-GB`). If a video has no English track, processing fails explicitly rather than silently substituting Spanish or another dub. Switch to `auto` if you want the video's default track.
- **YouTube bot check on cloud IP**: Configure `YT_COOKIES` in GitHub Secrets and ensure the `bgutil` PO-token helper step succeeds.
- **MediaPipe not installed**: YuNet ONNX (`models/yunet.onnx`) is bundled and active immediately; Haar cascade is the fallback. Install `requirements-vision.txt` with `--no-deps` for MediaPipe Face Landmarker.
