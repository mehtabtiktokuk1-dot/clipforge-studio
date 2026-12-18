"""Centralized niche configuration schema for ClipForge Studio.

Single source of truth for both the web frontend and backend job validation.
Guarantees that only settings relevant to the selected niche are displayed in
the UI and serialized/passed to `clipper.py`.
"""
from __future__ import annotations

from typing import Any

AUDIO_LANGUAGES = [
    {"code": "en", "label": "English (Default)", "note": "Matches en, en-US, en-GB; never silently falls back to another language."},
    {"code": "auto", "label": "Auto (Video Default Track)", "note": "Uses YouTube's default audio track."},
    {"code": "ur", "label": "Urdu (ur)"},
    {"code": "hi", "label": "Hindi (hi)"},
    {"code": "es", "label": "Spanish (es)"},
    {"code": "ar", "label": "Arabic (ar)"},
    {"code": "fr", "label": "French (fr)"},
    {"code": "de", "label": "German (de)"},
    {"code": "pt", "label": "Portuguese (pt)"},
    {"code": "ja", "label": "Japanese (ja)"},
    {"code": "zh", "label": "Chinese (zh)"},
    {"code": "ko", "label": "Korean (ko)"},
]

SPEECH_LANGUAGES = [
    {"code": "auto", "label": "Auto-detect"},
    {"code": "en", "label": "English"},
    {"code": "ur", "label": "Urdu"},
    {"code": "hi", "label": "Hindi"},
    {"code": "es", "label": "Spanish"},
    {"code": "ar", "label": "Arabic"},
    {"code": "fr", "label": "French"},
    {"code": "de", "label": "German"},
    {"code": "pt", "label": "Portuguese"},
    {"code": "ja", "label": "Japanese"},
    {"code": "zh", "label": "Chinese"},
]

CAPTION_STYLES = ["auto", "pop", "karaoke", "minimal", "neon", "box", "bold"]
RESOLUTIONS = [1080, 1440]
QUALITIES = ["auto", "fast", "high", "max"]
SPEECH_ENGINES = ["auto", "deepgram", "cohere", "whisper"]
WHISPER_MODELS = ["tiny", "base", "small", "medium", "distil-large-v3", "large-v3-turbo"]
COHERE_MODELS = ["cohere-transcribe-2.0-nano", "cohere-transcribe-2.0"]
FACE_DETECTORS = ["ensemble", "yunet", "mediapipe"]
POST_ENCODERS = ["off", "handbrake"]

NICHE_SCHEMA: dict[str, dict[str, Any]] = {
    "gaming": {
        "id": "gaming",
        "name": "Gaming",
        "tagline": "Facecam + gameplay reframing, reactions, hype & game events.",
        "description": "Detects streamer facecams, prioritizes gameplay action, tracks loudness spikes and chat hype, and supports split, PiP, or full-screen gameplay layouts.",
        "accent": "#A3E635",
        "styles": [
            {"id": "auto", "label": "Auto (Hype)", "desc": "Balanced gaming hype preset with pop captions and dynamic zooms."},
            {"id": "hype", "label": "Hype", "desc": "Pop captions, medium zoom punch-ins, peak shake, SFX, progress bar."},
            {"id": "cinematic", "label": "Cinematic", "desc": "Minimal captions, filmic colour grade, no shake or SFX."},
            {"id": "minimal", "label": "Minimal", "desc": "Clean framing, subtle minimal captions, no hook banner."},
            {"id": "clean", "label": "Clean", "desc": "Crisp bold captions, subtle zoom, no harsh effects."},
        ],
        "layouts": [
            {"id": "auto", "label": "Automatic", "desc": "Split when facecam is found, else action-following gameplay."},
            {"id": "split", "label": "Split Layout", "desc": "Facecam panel above gameplay panel."},
            {"id": "pip", "label": "Picture-in-Picture", "desc": "Full gameplay with floating streamer cam bubble."},
            {"id": "fill", "label": "Gameplay Full-Screen", "desc": "Action-tracked vertical crop focused on gameplay."},
            {"id": "blur", "label": "Blur Letterbox", "desc": "Full 16:9 gameplay over blurred background."},
        ],
        "allowed_fields": [
            "layout", "facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size",
            "chat", "heatmap", "visual", "events", "face_detector", "track",
        ],
        "forbidden_fields": ["deep", "tighten", "jumpcut_zoom"],
        "defaults": {
            "style": "auto",
            "layout": "auto",
            "facecam": "auto",
            "cam_size": 25,
            "game_fit": "auto",
            "game_zoom": 1.0,
            "pip_pos": "top-right",
            "pip_size": 0.34,
            "chat": True,
            "heatmap": True,
            "visual": True,
            "events": "auto",
            "face_detector": "ensemble",
            "track": True,
        },
        "controls": [
            {"key": "layout", "label": "Layout Mode", "type": "select", "options": ["auto", "split", "pip", "fill", "blur"]},
            {"key": "facecam", "label": "Facecam Position", "type": "select", "options": ["auto", "none", "top-left", "top-right", "bottom-left", "bottom-right"]},
            {"key": "cam_size", "label": "Facecam Size (%)", "type": "range", "min": 18, "max": 42, "step": 1},
            {"key": "game_fit", "label": "Gameplay Framing", "type": "select", "options": ["auto", "smart", "fill", "wide"]},
            {"key": "game_zoom", "label": "Gameplay Extra Zoom", "type": "range", "min": 1.0, "max": 1.6, "step": 0.05},
            {"key": "pip_pos", "label": "PiP Bubble Position", "type": "select", "options": ["top-left", "top-right", "top-center", "bottom-left", "bottom-right"], "show_when": {"layout": "pip"}},
            {"key": "chat", "label": "Chat Excitement Signal", "type": "toggle"},
            {"key": "events", "label": "Reaction / Laughter Events", "type": "select", "options": ["auto", "on", "off"]},
            {"key": "visual", "label": "Motion & Gameplay Analysis", "type": "toggle"},
            {"key": "track", "label": "Dynamic Action Tracking", "type": "toggle"},
        ],
    },
    "podcast": {
        "id": "podcast",
        "name": "Podcast",
        "tagline": "Adaptive 1-person / 2-person framing & speaker switching.",
        "description": "Frames solo speakers cleanly with natural headroom, splits two simultaneous speakers top/bottom, smoothly follows moving speakers with dead-zone stabilization, and mines full transcripts.",
        "accent": "#22C55E",
        "styles": [
            {"id": "auto", "label": "Auto (Podcast)", "desc": "Karaoke captions, subtle punch, jump cuts, progress bar."},
            {"id": "podcast", "label": "Professional Podcast", "desc": "Balanced speaker focus, karaoke captions, light pause tightening."},
            {"id": "clean", "label": "Clean Subtitles", "desc": "Crisp bold captions, clean colour grade, natural pacing."},
            {"id": "cinematic", "label": "Cinematic Conversation", "desc": "Minimal captions, cinematic tint, smooth transitions."},
            {"id": "minimal", "label": "Minimal", "desc": "Unobtrusive framing and captions, no opening hook."},
        ],
        "layouts": [
            {"id": "auto", "label": "Adaptive Speaker Framing", "desc": "Auto-switches between solo crop, dual split, and wide."},
            {"id": "talk", "label": "Single Speaker Focus", "desc": "Follows the active speaker cleanly in vertical frame."},
            {"id": "duo", "label": "Dual-Speaker Split", "desc": "Top/bottom vertical split for two people."},
            {"id": "fill", "label": "Full-Frame Crop", "desc": "Centered vertical crop without splitting."},
        ],
        "allowed_fields": [
            "layout", "deep", "tighten", "jumpcut_zoom", "focus", "face_detector", "track",
        ],
        "forbidden_fields": ["facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size", "chat"],
        "defaults": {
            "style": "auto",
            "layout": "auto",
            "deep": "auto",
            "tighten": "light",
            "jumpcut_zoom": "on",
            "focus": "auto",
            "face_detector": "ensemble",
            "track": True,
        },
        "controls": [
            {"key": "layout", "label": "Speaker Layout", "type": "select", "options": ["auto", "talk", "duo", "fill"]},
            {"key": "focus", "label": "Framing Anchor", "type": "select", "options": ["auto", "center", "left", "right"]},
            {"key": "deep", "label": "Full-Transcript Mining", "type": "select", "options": ["auto", "on", "off"]},
            {"key": "tighten", "label": "Remove Long Pauses", "type": "select", "options": ["auto", "off", "light", "medium"]},
            {"key": "jumpcut_zoom", "label": "Alternate Jump-Cut Zoom", "type": "select", "options": ["auto", "on", "off"]},
            {"key": "track", "label": "Smooth Speaker Tracking", "type": "toggle"},
        ],
    },
    "irl": {
        "id": "irl",
        "name": "IRL / Live",
        "tagline": "Adaptive multi-person tracking for outdoor & moving cameras.",
        "description": "Reuses adaptive speaker framing while preserving environmental context during camera movement, outdoor scenes, and multi-person interactions.",
        "accent": "#84CC16",
        "styles": [
            {"id": "auto", "label": "Auto (Clean)", "desc": "Natural documentary feel with bold captions."},
            {"id": "clean", "label": "Documentary", "desc": "Clean grade, natural pacing, subtle zooms."},
            {"id": "hype", "label": "Dynamic Vlog", "desc": "Punchier pacing, pop captions, peak reactions."},
            {"id": "cinematic", "label": "Cinematic", "desc": "Filmic look with minimal captions."},
            {"id": "minimal", "label": "Natural Tracking", "desc": "Minimal overlays so the scene stays front and center."},
        ],
        "layouts": [
            {"id": "auto", "label": "Adaptive Scene Framing", "desc": "Balances subject focus with wider context when moving."},
            {"id": "talk", "label": "Subject Focus", "desc": "Follows active moving subject smoothly."},
            {"id": "duo", "label": "Dual-Person Split", "desc": "Stacked split when two people appear together."},
            {"id": "fill", "label": "Natural Vertical Fill", "desc": "Full-height tracking crop preserving background."},
        ],
        "allowed_fields": [
            "layout", "deep", "tighten", "events", "visual", "chat", "focus", "face_detector", "track",
        ],
        "forbidden_fields": ["facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size"],
        "defaults": {
            "style": "auto",
            "layout": "auto",
            "deep": "auto",
            "tighten": "off",
            "events": "auto",
            "visual": True,
            "chat": True,
            "focus": "auto",
            "face_detector": "ensemble",
            "track": True,
        },
        "controls": [
            {"key": "layout", "label": "Person / Scene Layout", "type": "select", "options": ["auto", "talk", "duo", "fill"]},
            {"key": "focus", "label": "Subject Anchor", "type": "select", "options": ["auto", "center", "left", "right"]},
            {"key": "events", "label": "Laughter / Scream / Cheer Detection", "type": "select", "options": ["auto", "on", "off"]},
            {"key": "visual", "label": "Scene & Motion Analysis", "type": "toggle"},
            {"key": "deep", "label": "Full-Transcript Analysis", "type": "select", "options": ["auto", "on", "off"]},
            {"key": "tighten", "label": "Remove Long Pauses", "type": "select", "options": ["auto", "off", "light", "medium"]},
            {"key": "chat", "label": "Live Chat Excitement", "type": "toggle"},
            {"key": "track", "label": "Dynamic Moving-Subject Tracking", "type": "toggle"},
        ],
    },
    "general": {
        "id": "general",
        "name": "General",
        "tagline": "Clean vertical reframing for any video or commentary.",
        "description": "Straightforward vertical framing, transcript-aware moment discovery, and customizable captions for essays, commentary, reactions, and mixed clips.",
        "accent": "#4ADE80",
        "styles": [
            {"id": "auto", "label": "Auto (Clean)", "desc": "Balanced clean grade with crisp bold captions."},
            {"id": "clean", "label": "Clean", "desc": "Polished everyday vertical editing."},
            {"id": "cinematic", "label": "Cinematic", "desc": "Warm filmic grade and minimal captions."},
            {"id": "minimal", "label": "Minimal", "desc": "Subtle captions, no hook banner, natural audio."},
        ],
        "layouts": [
            {"id": "auto", "label": "Automatic", "desc": "Chooses the cleanest vertical framing per clip."},
            {"id": "fill", "label": "Full-Screen Fill", "desc": "Crop to fill 9:16 vertical frame."},
            {"id": "blur", "label": "Blurred Background", "desc": "Original aspect ratio over blurred canvas."},
            {"id": "letterbox", "label": "Letterbox", "desc": "Preserve full frame with clean letterboxing."},
        ],
        "allowed_fields": [
            "layout", "bg", "deep", "visual", "heatmap", "focus", "face_detector", "track",
        ],
        "forbidden_fields": ["facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size", "chat"],
        "defaults": {
            "style": "auto",
            "layout": "auto",
            "bg": "blur",
            "deep": "auto",
            "visual": True,
            "heatmap": True,
            "focus": "auto",
            "face_detector": "ensemble",
            "track": True,
        },
        "controls": [
            {"key": "layout", "label": "Framing Mode", "type": "select", "options": ["auto", "fill", "blur", "letterbox"]},
            {"key": "bg", "label": "Letterbox / Blur Fill", "type": "select", "options": ["blur", "black"], "show_when": {"layout": ["blur", "letterbox"]}},
            {"key": "focus", "label": "Crop Anchor", "type": "select", "options": ["auto", "center", "left", "right"]},
            {"key": "deep", "label": "Full-Transcript Analysis", "type": "select", "options": ["auto", "on", "off"]},
            {"key": "visual", "label": "Motion / Scene Analysis", "type": "toggle"},
            {"key": "heatmap", "label": "YouTube Most-Replayed Signal", "type": "toggle"},
            {"key": "track", "label": "Smooth Subject Tracking", "type": "toggle"},
        ],
    },
}

COMMON_DEFAULTS: dict[str, Any] = {
    "mode": "auto",
    "num_clips": 5,
    "clip_len": 45,
    "min_len": 0,
    "max_len": 0,
    "start": "",
    "end": "",
    "prompt": "",
    "audio_language": "en",
    "language": "auto",
    "speech_engine": "auto",
    "cohere_model": "cohere-transcribe-2.0-nano",
    "whisper_model": "base",
    "captions": True,
    "caption_style": "auto",
    "hook": True,
    "hook_secs": 3.0,
    "quality": "auto",
    "resolution": 1080,
    "post_encode": "off",
    "music_db": -24.0,
    "sfx": "auto",
    "segment_minutes": 10,
    "live_max_minutes": 330,
    "auto_continue": True,
}


def get_schema_payload() -> dict[str, Any]:
    """Return full JSON-serializable schema for the frontend."""
    return {
        "niches": NICHE_SCHEMA,
        "common_defaults": COMMON_DEFAULTS,
        "audio_languages": AUDIO_LANGUAGES,
        "speech_languages": SPEECH_LANGUAGES,
        "caption_styles": CAPTION_STYLES,
        "resolutions": RESOLUTIONS,
        "qualities": QUALITIES,
        "speech_engines": SPEECH_ENGINES,
        "whisper_models": WHISPER_MODELS,
        "cohere_models": COHERE_MODELS,
        "face_detectors": FACE_DETECTORS,
        "post_encoders": POST_ENCODERS,
    }


def sanitize_for_niche(niche: str, raw_config: dict[str, Any]) -> dict[str, Any]:
    """Filter raw config so only common + niche-relevant keys are kept.

    Explicitly strips forbidden keys belonging to other niches so stale UI state
    can never leak into backend CLI/workflow invocations.
    """
    n = str(niche or "general").strip().lower()
    if n not in NICHE_SCHEMA:
        raise ValueError(f"Unsupported niche '{niche}'. Choose one of: {', '.join(NICHE_SCHEMA)}")
    spec = NICHE_SCHEMA[n]
    allowed_niche = set(spec["allowed_fields"])
    forbidden = set(spec["forbidden_fields"])

    clean: dict[str, Any] = {"niche": n}

    # Style validation constrained to the chosen niche
    valid_styles = {s["id"] for s in spec["styles"]}
    requested_style = str(raw_config.get("style", "auto") or "auto").strip().lower()
    clean["style"] = requested_style if requested_style in valid_styles else "auto"

    # Common fields
    for key, default in COMMON_DEFAULTS.items():
        if key in raw_config and raw_config[key] is not None:
            clean[key] = raw_config[key]
        else:
            clean[key] = default

    # Ensure audio_language defaults strictly to 'en' when empty
    al = str(clean.get("audio_language") or "en").strip()
    clean["audio_language"] = al if al else "en"

    # Niche-specific fields only
    for key in allowed_niche:
        if key in forbidden:
            continue
        if key in raw_config and raw_config[key] is not None:
            clean[key] = raw_config[key]
        elif key in spec["defaults"]:
            clean[key] = spec["defaults"][key]

    return clean


def build_cli_args(sanitized: dict[str, Any], out_dir: str | None = None, work_dir: str | None = None) -> list[str]:
    """Convert sanitized niche config into safe `clipper.py` CLI arguments."""
    args: list[str] = []
    if sanitized.get("url"):
        args += ["--url", str(sanitized["url"]).strip()]

    flag_map = [
        ("mode", "--mode"),
        ("niche", "--niche"),
        ("style", "--style"),
        ("num_clips", "--num-clips"),
        ("clip_len", "--clip-len"),
        ("min_len", "--min-len"),
        ("max_len", "--max-len"),
        ("start", "--start"),
        ("end", "--end"),
        ("prompt", "--prompt"),
        ("audio_language", "--audio-language"),
        ("language", "--language"),
        ("speech_engine", "--speech-engine"),
        ("cohere_model", "--cohere-model"),
        ("whisper_model", "--whisper-model"),
        ("layout", "--layout"),
        ("facecam", "--facecam"),
        ("cam_size", "--cam-size"),
        ("game_fit", "--game-fit"),
        ("game_zoom", "--game-zoom"),
        ("pip_pos", "--pip-pos"),
        ("pip_size", "--pip-size"),
        ("bg", "--bg"),
        ("focus", "--focus"),
        ("deep", "--deep"),
        ("tighten", "--tighten"),
        ("jumpcut_zoom", "--jumpcut-zoom"),
        ("events", "--events"),
        ("face_detector", "--face-detector"),
        ("caption_style", "--caption-style"),
        ("hook_secs", "--hook-secs"),
        ("quality", "--quality"),
        ("resolution", "--resolution"),
        ("post_encode", "--post-encode"),
        ("sfx", "--sfx"),
        ("music_db", "--music-db"),
        ("segment_minutes", "--segment-minutes"),
        ("live_max_minutes", "--live-max-minutes"),
    ]
    for key, flag in flag_map:
        val = sanitized.get(key)
        if val is None or val == "":
            continue
        args += [flag, str(val)]

    for bkey in ("captions", "hook", "chat", "heatmap", "visual", "track", "auto_continue"):
        if bkey in sanitized:
            flag = bkey.replace("_", "-")
            args.append(f"--{flag}" if sanitized[bkey] else f"--no-{flag}")

    if out_dir:
        args += ["--out", str(out_dir)]
    if work_dir:
        args += ["--work", str(work_dir)]
    return args


def build_workflow_inputs(sanitized: dict[str, Any]) -> dict[str, Any]:
    """Build exact 25-input payload matching `.github/workflows/clipper.yml`."""
    import shlex

    extra_pairs: list[str] = []
    for k in ("audio_language", "face_detector", "speech_engine", "cohere_model", "post_encode",
              "track", "deep", "tighten", "events", "jumpcut_zoom", "focus", "bg", "game_zoom",
              "pip_pos", "pip_size", "min_len", "max_len", "sfx", "chat", "heatmap", "visual"):
        if k in sanitized and sanitized[k] not in (None, ""):
            v = sanitized[k]
            if isinstance(v, bool):
                v = "true" if v else "false"
            extra_pairs.append(f"{k}={v}")

    return {
        "url": str(sanitized.get("url", "")).strip(),
        "mode": str(sanitized.get("mode", "auto")),
        "niche": str(sanitized.get("niche", "general")),
        "style": str(sanitized.get("style", "auto")),
        "num_clips": str(int(sanitized.get("num_clips", 5))),
        "clip_len": str(int(sanitized.get("clip_len", 45))),
        "start_time": str(sanitized.get("start", "")),
        "end_time": str(sanitized.get("end", "")),
        "layout": str(sanitized.get("layout", "auto")),
        "facecam": str(sanitized.get("facecam", "auto")),
        "cam_size": str(int(sanitized.get("cam_size", 25))),
        "game_fit": str(sanitized.get("game_fit", "auto")),
        "captions": bool(sanitized.get("captions", True)),
        "caption_style": str(sanitized.get("caption_style", "auto")),
        "hook": bool(sanitized.get("hook", True)),
        "prompt": str(sanitized.get("prompt", "")),
        "language": str(sanitized.get("language", "auto")),
        "whisper_model": str(sanitized.get("whisper_model", "base")),
        "quality": str(sanitized.get("quality", "auto")),
        "resolution": str(sanitized.get("resolution", 1080)),
        "segment_minutes": str(sanitized.get("segment_minutes", 10)),
        "live_max_minutes": str(sanitized.get("live_max_minutes", 330)),
        "auto_continue": bool(sanitized.get("auto_continue", True)),
        "chain_index": "0",
        "extra": shlex.join(extra_pairs),
    }
