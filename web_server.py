#!/usr/bin/env python3
"""ClipForge Studio — FastAPI Backend Server & Static Frontend Host.

Run locally with:
    python web_server.py
or:
    uvicorn web_server:app --host 0.0.0.0 --port 8000

Reuses the existing `clipper.py` CLI and `streamclip` package without renaming
or breaking any existing entry points.
"""
from __future__ import annotations

import io
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from streamclip.cookie_manager import (
    CookieManager,
    classify_ytdlp_error,
    detect_js_runtimes,
    detect_ytdlp_status,
    sanitize_error_text,
    validate_netscape_cookies,
)
from streamclip.media import platform_of
from streamclip.niche_schema import (
    build_cli_args,
    build_workflow_inputs,
    get_schema_payload,
    sanitize_for_niche,
)

WEB_DIR = ROOT / "web"
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
JOBS_DIR = DATA_DIR / "jobs"
STORE_PATH = DATA_DIR / "clipforge_store.json"

DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
JOBS_DIR.mkdir(parents=True, exist_ok=True)

cookie_mgr = CookieManager(DATA_DIR / "cookies")
_store_lock = threading.Lock()
_active_procs: dict[str, subprocess.Popen[str]] = {}

PROCESSING_STAGES = [
    ("validating", "Validating source", 5),
    ("metadata", "Fetching video metadata", 12),
    ("downloading", "Downloading media", 24),
    ("audio", "Extracting audio", 36),
    ("transcribing", "Transcribing", 50),
    ("moments", "Detecting interesting moments", 64),
    ("faces", "Tracking faces", 74),
    ("crops", "Generating crops", 82),
    ("editing", "Editing clips", 88),
    ("rendering", "Rendering", 94),
    ("packaging", "Packaging results", 98),
]


def _load_store() -> dict[str, Any]:
    with _store_lock:
        if STORE_PATH.exists():
            try:
                return json.loads(STORE_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"jobs": []}


def _save_store(store: dict[str, Any]) -> None:
    with _store_lock:
        tmp = STORE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(store, indent=2), encoding="utf-8")
        tmp.replace(STORE_PATH)


def _update_job(job_id: str, **updates: Any) -> dict[str, Any] | None:
    store = _load_store()
    target = None
    for j in store["jobs"]:
        if j["id"] == job_id:
            j.update(updates)
            j["updated_at"] = time.time()
            target = j
            break
    if target is not None:
        _save_store(store)
    return target


def _infer_stage_from_line(line: str) -> tuple[str, str, int] | None:
    low = line.lower()
    if any(k in low for k in ("packaging", "manifest", "report.html", "completed")):
        return PROCESSING_STAGES[10]
    if any(k in low for k in ("encoding", "rendering clip", "ffmpeg")):
        return PROCESSING_STAGES[9]
    if any(k in low for k in ("editing", "jump cut", "audiofx", "loudnorm", "captions")):
        return PROCESSING_STAGES[8]
    if any(k in low for k in ("crop", "layout=", "split", "duo", "talk")):
        return PROCESSING_STAGES[7]
    if any(k in low for k in ("face detector", "yunet", "mediapipe", "facecam")):
        return PROCESSING_STAGES[6]
    if any(k in low for k in ("candidate moments", "picked", "llm scored", "hype")):
        return PROCESSING_STAGES[5]
    if any(k in low for k in ("transcrib", "whisper", "deepgram", "cohere")):
        return PROCESSING_STAGES[4]
    if any(k in low for k in ("audio analysed", "audio features", "decode_audio")):
        return PROCESSING_STAGES[3]
    if any(k in low for k in ("download", "yt-dlp", "section_source")):
        return PROCESSING_STAGES[2]
    if any(k in low for k in ("info lookup", "metadata", "probing")):
        return PROCESSING_STAGES[1]
    return None


def _collect_job_clips(job_out_dir: Path, job_id: str) -> list[dict[str, Any]]:
    if not job_out_dir.exists():
        return []
    clips: list[dict[str, Any]] = []
    for p in sorted(job_out_dir.rglob("*.mp4")):
        if p.name.endswith(".tmp"):
            continue
        rel = p.relative_to(job_out_dir).as_posix()
        size_mb = round(p.stat().st_size / (1024 * 1024), 2)
        thumb = p.with_suffix(".jpg")
        txt = p.with_suffix(".txt")
        title = p.stem.replace("_", " ").replace("-", " ").title()
        if txt.exists():
            try:
                first_line = txt.read_text(encoding="utf-8", errors="ignore").splitlines()[0].strip()
                if first_line:
                    title = first_line[:120]
            except Exception:
                pass
        clips.append({
            "id": f"{job_id}:{rel}",
            "job_id": job_id,
            "filename": p.name,
            "rel_path": rel,
            "title": title,
            "size_mb": size_mb,
            "url": f"/api/clips/{job_id}/{rel}",
            "thumbnail_url": f"/api/clips/{job_id}/{thumb.relative_to(job_out_dir).as_posix()}" if thumb.exists() else None,
            "has_metadata": txt.exists(),
            "created_at": p.stat().st_mtime,
        })
    return clips


def _run_job_thread(job_id: str, sanitized_cfg: dict[str, Any], out_dir: Path, work_dir: Path) -> None:
    log_file = JOBS_DIR / f"{job_id}.log"
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    cmd = [sys.executable, str(ROOT / "clipper.py")] + build_cli_args(
        sanitized_cfg, out_dir=str(out_dir), work_dir=str(work_dir)
    )
    env = os.environ.copy()
    ck_file = cookie_mgr.active_cookie_file()
    if ck_file is not None:
        env["COOKIES_FILE"] = str(ck_file)

    _update_job(
        job_id,
        status="running",
        stage="validating",
        stage_label="Validating source",
        progress=5,
        started_at=time.time(),
    )

    try:
        with log_file.open("a", encoding="utf-8") as lf:
            lf.write(f"[ClipForge] Starting job {job_id} ({sanitized_cfg.get('niche')} / {sanitized_cfg.get('style')})\n")
            lf.write(f"[ClipForge] Audio language: {sanitized_cfg.get('audio_language', 'en')}\n")
            lf.flush()
            proc = subprocess.Popen(
                cmd,
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            _active_procs[job_id] = proc
            assert proc.stdout is not None
            last_stage_pct = 5
            recent_err_lines: list[str] = []
            for raw_line in proc.stdout:
                safe_line = sanitize_error_text(raw_line.rstrip()) if ("cookie" in raw_line.lower() or "authorization" in raw_line.lower()) else raw_line.rstrip()
                lf.write(safe_line + "\n")
                lf.flush()
                if any(k in safe_line.lower() for k in ("error", "failed", "traceback", "unavailable", "403", "429", "bot")):
                    recent_err_lines.append(safe_line)
                    recent_err_lines = recent_err_lines[-12:]
                st = _infer_stage_from_line(safe_line)
                if st and st[2] > last_stage_pct:
                    last_stage_pct = st[2]
                    _update_job(job_id, stage=st[0], stage_label=st[1], progress=last_stage_pct)

            code = proc.wait()
            _active_procs.pop(job_id, None)

        clips = _collect_job_clips(out_dir, job_id)
        if code == 0:
            _update_job(
                job_id,
                status="completed",
                stage="completed",
                stage_label="Completed",
                progress=100,
                finished_at=time.time(),
                clips_count=len(clips),
                clips=clips,
                error=None,
            )
        else:
            existing = next((j for j in _load_store()["jobs"] if j["id"] == job_id), None)
            if existing and existing.get("status") == "cancelled":
                return
            joined_err = "\n".join(recent_err_lines) or f"Process exited with code {code}."
            classification = classify_ytdlp_error(joined_err)
            _update_job(
                job_id,
                status="failed",
                stage="failed",
                stage_label=classification["title"],
                finished_at=time.time(),
                clips_count=len(clips),
                clips=clips,
                error=sanitize_error_text(joined_err),
                error_category=classification["category"],
                error_action=classification["user_action"],
            )
    except Exception as exc:
        _active_procs.pop(job_id, None)
        _update_job(
            job_id,
            status="failed",
            stage="failed",
            stage_label="Unexpected Execution Error",
            finished_at=time.time(),
            error=sanitize_error_text(f"{type(exc).__name__}: {exc}"),
        )


def _validate_url(url: str) -> tuple[bool, str, str]:
    u = str(url or "").strip()
    if not u:
        return False, "other", "Please enter a video or stream URL."
    if not re.match(r"^https?://", u, re.IGNORECASE):
        return False, "other", "URL must start with http:// or https://."
    plat = platform_of(u)
    if plat not in ("youtube", "twitch", "kick"):
        return False, plat, "Supported platforms: YouTube, Twitch, and Kick."
    return True, plat, ""


def _extract_audio_languages(info: dict[str, Any] | None) -> list[dict[str, str]]:
    if not info:
        return []
    langs: dict[str, str] = {}
    for fmt in info.get("formats") or []:
        code = (fmt.get("language") or "").strip()
        if not code:
            continue
        if fmt.get("acodec") in (None, "none"):
            continue
        note = (fmt.get("format_note") or "").strip()
        if code not in langs:
            langs[code] = note or code
    out = [{"code": k, "label": f"{k}" + (f" — {v}" if v and v != k else "")} for k, v in sorted(langs.items())]
    return out


app = FastAPI(title="ClipForge Studio API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": "ClipForge Studio",
        "version": "1.0.0",
        "execution_mode": "local_server",
        "python": sys.version.split()[0],
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "ffprobe": bool(shutil.which("ffprobe")),
        "ytdlp": bool(shutil.which("yt-dlp")),
        "js_runtime": detect_js_runtimes()["preferred"],
    }


@app.get("/api/doctor")
def api_doctor() -> dict[str, Any]:
    checks = []
    try:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "clipper.py"), "--mode", "doctor"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        raw = proc.stdout or ""
        for line in raw.splitlines():
            m = re.match(r"^\[\s*(ok|warn|fail)\s*\]\s+(\S.*?)\s{2,}(.*)$", line)
            if m:
                checks.append({"status": m.group(1), "name": m.group(2).strip(), "detail": m.group(3).strip()})
        return {"ok": proc.returncode == 0, "checks": checks, "raw": raw[-4000:]}
    except Exception as exc:
        return {"ok": False, "checks": [], "error": str(exc)}


@app.get("/api/schema")
def api_schema() -> dict[str, Any]:
    return get_schema_payload()


@app.get("/api/dashboard")
def api_dashboard() -> dict[str, Any]:
    store = _load_store()
    jobs = store.get("jobs", [])
    running = sum(1 for j in jobs if j.get("status") in ("queued", "running"))
    completed = sum(1 for j in jobs if j.get("status") == "completed")
    failed = sum(1 for j in jobs if j.get("status") == "failed")
    total_clips = sum(len(_collect_job_clips(OUTPUT_DIR / j["id"], j["id"])) for j in jobs)

    # Also include any pre-existing clips in output/ directly
    root_mp4s = [p for p in OUTPUT_DIR.glob("*.mp4") if not p.name.endswith(".tmp")]
    total_clips += len(root_mp4s)

    recent = sorted(jobs, key=lambda x: x.get("created_at", 0), reverse=True)[:12]
    return {
        "stats": {
            "total_projects": len(jobs),
            "total_clips": total_clips,
            "processing_jobs": running,
            "completed_jobs": completed,
            "failed_jobs": failed,
        },
        "recent_projects": recent,
        "cookie_health": cookie_mgr.get_status()["validation"]["health"],
    }


@app.post("/api/source/inspect")
async def api_source_inspect(request: Request) -> dict[str, Any]:
    body = await request.json()
    url = str(body.get("url", "")).strip()
    valid, plat, err = _validate_url(url)
    if not valid:
        return {"valid": False, "platform": plat, "error": err, "eligible": False}

    base: dict[str, Any] = {
        "valid": True,
        "platform": plat,
        "url": url,
        "eligible": True,
        "metadata_fetched": False,
        "title": None,
        "channel": None,
        "duration": None,
        "thumbnail": None,
        "is_live": False,
        "audio_languages": [],
        "default_audio_language": "en",
        "ytdlp_status": detect_ytdlp_status(),
    }

    if not shutil.which("yt-dlp"):
        base["notice"] = "yt-dlp is not installed on this server yet. You can still configure and dispatch to GitHub Actions, or install requirements.txt locally."
        return base

    cmd = ["yt-dlp", "--no-warnings", "--no-playlist", "--ignore-config", "-J", url]
    js = detect_js_runtimes()["preferred"]
    if js:
        cmd += ["--js-runtimes", js]
    cmd += cookie_mgr.get_ytdlp_auth_args(use_auth=True)

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            cls = classify_ytdlp_error(proc.stderr or "")
            base["notice"] = cls["title"]
            base["error_category"] = cls["category"]
            base["error_action"] = cls["user_action"]
            base["error_detail"] = sanitize_error_text(proc.stderr or "")
            return base
        info = json.loads(proc.stdout)
        langs = _extract_audio_languages(info)
        base.update({
            "metadata_fetched": True,
            "title": info.get("title"),
            "channel": info.get("uploader") or info.get("channel"),
            "duration": info.get("duration"),
            "thumbnail": info.get("thumbnail"),
            "is_live": bool(info.get("is_live")),
            "audio_languages": langs,
            "english_available": any(l["code"].lower().startswith("en") for l in langs) if langs else True,
        })
        return base
    except subprocess.TimeoutExpired:
        base["notice"] = "Metadata lookup timed out. Verify the link or try again."
        return base
    except Exception as exc:
        base["notice"] = sanitize_error_text(f"Metadata error: {type(exc).__name__}: {exc}")
        return base


@app.get("/api/jobs")
def api_list_jobs() -> dict[str, Any]:
    store = _load_store()
    jobs = sorted(store.get("jobs", []), key=lambda x: x.get("created_at", 0), reverse=True)
    for j in jobs:
        j["clips"] = _collect_job_clips(OUTPUT_DIR / j["id"], j["id"])
        j["clips_count"] = len(j["clips"])
    return {"jobs": jobs}


@app.post("/api/jobs")
async def api_create_job(request: Request) -> JSONResponse:
    body = await request.json()
    url = str(body.get("url", "")).strip()
    valid, plat, err = _validate_url(url)
    if not valid:
        raise HTTPException(status_code=400, detail=err)

    niche = str(body.get("niche", "gaming")).strip().lower()
    raw_cfg = dict(body.get("config") or body)
    raw_cfg["url"] = url
    try:
        sanitized = sanitize_for_niche(niche, raw_cfg)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    sanitized["url"] = url

    job_id = "cf-" + uuid.uuid4().hex[:10]
    title = str(body.get("title") or "").strip() or f"{niche.title()} Project ({plat.title()})"
    job: dict[str, Any] = {
        "id": job_id,
        "title": title,
        "url": url,
        "platform": plat,
        "niche": sanitized["niche"],
        "style": sanitized["style"],
        "audio_language": sanitized["audio_language"],
        "status": "queued",
        "stage": "validating",
        "stage_label": "Queued",
        "progress": 0,
        "config": sanitized,
        "workflow_inputs": build_workflow_inputs(sanitized),
        "created_at": time.time(),
        "updated_at": time.time(),
        "started_at": None,
        "finished_at": None,
        "clips_count": 0,
        "clips": [],
        "error": None,
    }

    store = _load_store()
    store["jobs"].append(job)
    _save_store(store)

    if body.get("start_immediately", True):
        t = threading.Thread(
            target=_run_job_thread,
            args=(job_id, sanitized, OUTPUT_DIR / job_id, ROOT / "work" / job_id),
            daemon=True,
        )
        t.start()

    return JSONResponse(job, status_code=201)


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str) -> dict[str, Any]:
    store = _load_store()
    for j in store["jobs"]:
        if j["id"] == job_id:
            j["clips"] = _collect_job_clips(OUTPUT_DIR / job_id, job_id)
            j["clips_count"] = len(j["clips"])
            return j
    raise HTTPException(status_code=404, detail="Job not found")


@app.get("/api/jobs/{job_id}/logs")
def api_job_logs(job_id: str) -> dict[str, Any]:
    log_file = JOBS_DIR / f"{job_id}.log"
    if not log_file.exists():
        return {"job_id": job_id, "logs": ""}
    text = log_file.read_text(encoding="utf-8", errors="ignore")
    return {"job_id": job_id, "logs": text[-20000:]}


@app.post("/api/jobs/{job_id}/retry")
def api_retry_job(job_id: str) -> dict[str, Any]:
    store = _load_store()
    job = next((j for j in store["jobs"] if j["id"] == job_id), None)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    _update_job(job_id, status="queued", stage="validating", stage_label="Queued for retry", progress=0, error=None)
    t = threading.Thread(
        target=_run_job_thread,
        args=(job_id, job["config"], OUTPUT_DIR / job_id, ROOT / "work" / job_id),
        daemon=True,
    )
    t.start()
    return {"ok": True, "job_id": job_id}


@app.post("/api/jobs/{job_id}/cancel")
def api_cancel_job(job_id: str) -> dict[str, Any]:
    proc = _active_procs.pop(job_id, None)
    if proc is not None:
        try:
            proc.terminate()
        except Exception:
            pass
    _update_job(job_id, status="cancelled", stage="cancelled", stage_label="Cancelled", finished_at=time.time())
    return {"ok": True, "job_id": job_id}


@app.delete("/api/jobs/{job_id}")
def api_delete_job(job_id: str) -> dict[str, Any]:
    proc = _active_procs.pop(job_id, None)
    if proc is not None:
        try:
            proc.terminate()
        except Exception:
            pass
    store = _load_store()
    store["jobs"] = [j for j in store["jobs"] if j["id"] != job_id]
    _save_store(store)
    return {"ok": True, "deleted": job_id}


@app.get("/api/clips")
def api_list_all_clips() -> dict[str, Any]:
    store = _load_store()
    all_clips: list[dict[str, Any]] = []
    for j in store.get("jobs", []):
        all_clips.extend(_collect_job_clips(OUTPUT_DIR / j["id"], j["id"]))
    return {"clips": sorted(all_clips, key=lambda c: c.get("created_at", 0), reverse=True)}


@app.get("/api/clips/{job_id}/download-all")
def api_download_all_clips(job_id: str) -> StreamingResponse:
    job_out = (OUTPUT_DIR / job_id).resolve()
    if not job_out.exists() or not str(job_out).startswith(str(OUTPUT_DIR.resolve())):
        raise HTTPException(status_code=404, detail="No clips found for this job")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(job_out.rglob("*")):
            if not p.is_file():
                continue
            # Security: never include cookies or temp files in clip archives
            if "cookie" in p.name.lower() or p.name.endswith(".tmp"):
                continue
            zf.write(p, arcname=p.relative_to(job_out).as_posix())
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{job_id}-clips.zip"'},
    )


@app.get("/api/clips/{job_id}/{rel_path:path}")
def api_serve_clip(job_id: str, rel_path: str) -> FileResponse:
    target = (OUTPUT_DIR / job_id / rel_path).resolve()
    if not str(target).startswith(str(OUTPUT_DIR.resolve())) or not target.is_file():
        raise HTTPException(status_code=404, detail="Clip file not found")
    if "cookie" in target.name.lower():
        raise HTTPException(status_code=403, detail="Forbidden")
    mime, _ = mimetypes.guess_type(str(target))
    return FileResponse(target, media_type=mime or "application/octet-stream", filename=target.name)


# ------------------------------------------------------------------ Cookie Manager API
@app.get("/api/cookies/status")
def api_cookies_status() -> dict[str, Any]:
    return cookie_mgr.get_status()


@app.post("/api/cookies/validate")
async def api_cookies_validate(request: Request) -> dict[str, Any]:
    body = await request.json()
    content = str(body.get("content", ""))
    return validate_netscape_cookies(content).to_public_dict()


@app.post("/api/cookies/upload")
async def api_cookies_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Cookie file exceeds 5 MB limit.")
    try:
        text = raw.decode("utf-8", errors="ignore")
        return cookie_mgr.save_uploaded_cookies(text, source="upload")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/cookies/source")
async def api_cookies_source(request: Request) -> dict[str, Any]:
    body = await request.json()
    try:
        return cookie_mgr.set_source(
            source=str(body.get("source", "none")),
            browser=body.get("browser"),
            po_token_url=str(body.get("po_token_url", "")),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/cookies")
def api_cookies_delete() -> dict[str, Any]:
    return cookie_mgr.clear()


# ------------------------------------------------------------------ Integrations API
INTEGRATION_SPECS = [
    {"id": "github", "name": "GitHub Actions", "env": "GH_TOKEN", "required": False, "category": "Cloud Execution", "docs": "Fine-grained PAT with Actions: Read and write to dispatch clipper.yml runs."},
    {"id": "gemini", "name": "Google Gemini", "env": "GEMINI_API_KEY", "required": False, "category": "LLM Scoring & Hooks", "docs": "Optional API key for moment scoring and hook generation."},
    {"id": "deepgram", "name": "Deepgram Nova-3", "env": "DEEPGRAM_API_KEY", "required": False, "category": "Cloud Transcription", "docs": "Word-level cloud ASR with explicit Urdu/Hindi/English support."},
    {"id": "cohere", "name": "Cohere Transcribe & LLM", "env": "COHERE_API_KEY", "required": False, "category": "ASR & LLM", "docs": "Optional Cohere transcription (cohere-transcribe-2.0) and moment scoring."},
    {"id": "openrouter", "name": "OpenRouter", "env": "OPENROUTER_API_KEY", "required": False, "category": "LLM Gateway", "docs": "Access multiple LLMs through a single OpenAI-compatible key."},
    {"id": "groq", "name": "Groq", "env": "GROQ_API_KEY", "required": False, "category": "Fast LLM", "docs": "Low-latency LLM scoring option."},
    {"id": "anthropic", "name": "Anthropic Claude", "env": "ANTHROPIC_API_KEY", "required": False, "category": "LLM Scoring", "docs": "Optional Claude moment scoring and hooks."},
    {"id": "openai", "name": "OpenAI", "env": "OPENAI_API_KEY", "required": False, "category": "LLM Scoring", "docs": "Optional GPT moment scoring and hooks."},
    {"id": "puter", "name": "Puter (Client-Side Optional)", "env": "PUTER_OPTIONAL", "required": False, "category": "Experimental Client AI", "docs": "Puter.js runs strictly client-side in user browsers for optional Gemini prompts. Not required by the backend pipeline."},
]


@app.get("/api/integrations")
def api_integrations() -> dict[str, Any]:
    items = []
    for spec in INTEGRATION_SPECS:
        configured = bool(os.getenv(spec["env"], "").strip()) if spec["id"] != "puter" else False
        items.append({
            "id": spec["id"],
            "name": spec["name"],
            "env": spec["env"],
            "category": spec["category"],
            "required": spec["required"],
            "configured": configured,
            "status": "connected" if configured else ("optional_client" if spec["id"] == "puter" else "not_configured"),
            "docs": spec["docs"],
        })
    return {"integrations": items}


@app.get("/api/engine-evaluation")
def api_engine_evaluation() -> dict[str, Any]:
    return {
        "video_engine": {
            "primary": "FFmpeg + Python/NumPy Frame Compositor",
            "honest_note": "MLT, GStreamer, HandBrake, and Shutter Encoder rely on libavcodec/FFmpeg libraries under the hood for H.264/AAC decoding/encoding. Keeping the single-decode -> threaded NumPy/OpenCV compositor -> single-encode FFmpeg pipeline gives the best GitHub Actions compatibility, lowest dependency risk, and fastest per-frame crop animation.",
            "candidates": [
                {"name": "FFmpeg + NumPy Compositor (Active)", "ci_fit": "High", "transitions": "Full custom", "install": "apt install ffmpeg", "verdict": "Primary engine"},
                {"name": "HandBrakeCLI (Optional Post-Encode)", "ci_fit": "Medium", "transitions": "None", "install": "apt install handbrake-cli", "verdict": "Optional compression pass"},
                {"name": "MLT Framework (melt)", "ci_fit": "Low-Medium", "transitions": "Good XML", "install": "Heavy desktop deps", "verdict": "Still depends on FFmpeg libs"},
                {"name": "GStreamer", "ci_fit": "Medium", "transitions": "Pipeline plugins", "install": "Complex plugin graph", "verdict": "Higher maintenance for CI"},
                {"name": "Shutter Encoder", "ci_fit": "None (GUI)", "transitions": "GUI only", "install": "Desktop app", "verdict": "Not headless-automation ready"},
            ],
        },
        "transcription": {
            "primary": "Auto router: Deepgram Nova-3 -> Cohere Transcribe -> faster-whisper",
            "candidates": [
                {"name": "Deepgram Nova-3", "word_timestamps": True, "languages": "50+ incl. en, ur, hi", "offline": False, "verdict": "Best cloud option when DEEPGRAM_API_KEY is set"},
                {"name": "Cohere Transcribe 2.0", "word_timestamps": True, "languages": "14 core languages", "offline": False, "verdict": "Strong alternative when COHERE_API_KEY is set"},
                {"name": "faster-whisper (Local)", "word_timestamps": True, "languages": "99+", "offline": True, "verdict": "Best zero-API-key fallback"},
                {"name": "Gemini Audio", "word_timestamps": "Segment/approximate", "languages": "Multilingual", "offline": False, "verdict": "Best for hooks/scoring, not frame-exact karaoke timestamps"},
            ],
        },
        "vision": {
            "primary": "YuNet + MediaPipe Face Landmarker Ensemble (Haar fallback)",
            "detectors": [
                {"name": "YuNet ONNX (Bundled 232 KB)", "status": "Active", "strength": "Fast CPU inference, shipped in models/yunet.onnx"},
                {"name": "MediaPipe Face Landmarker", "status": "Optional (requirements-vision.txt)", "strength": "Dense landmarks for lip movement & head pose"},
                {"name": "OpenCV Haar Cascade", "status": "Built-in fallback", "strength": "Always available if neural models fail"},
            ],
        },
    }


@app.post("/api/workflow/preview")
async def api_workflow_preview(request: Request) -> dict[str, Any]:
    """Preview exact GitHub Actions workflow_dispatch inputs for a given config."""
    body = await request.json()
    niche = str(body.get("niche", "gaming")).strip().lower()
    raw_cfg = dict(body.get("config") or body)
    sanitized = sanitize_for_niche(niche, raw_cfg)
    return {
        "niche": sanitized["niche"],
        "sanitized_config": sanitized,
        "workflow_inputs": build_workflow_inputs(sanitized),
    }


# Serve static frontend
if WEB_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIR / "assets")), name="web-assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> Response:
        candidate = (WEB_DIR / full_path).resolve()
        if full_path and str(candidate).startswith(str(WEB_DIR.resolve())) and candidate.is_file():
            return FileResponse(candidate)
        index = WEB_DIR / "index.html"
        if index.is_file():
            return FileResponse(index)
        return JSONResponse({"error": "Frontend bundle not found in web/"}, status_code=404)


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    print(f"ClipForge Studio running at http://localhost:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")
