"""Flexible YouTube Cookie & Authentication Manager for ClipForge Studio.

Security guarantees:
- NEVER logs, prints, or returns raw cookie values, session IDs, or tokens.
- Restricts stored cookie files to chmod 0600 on POSIX systems.
- Excludes cookie files from git, artifacts, and exported ZIP bundles.
- Provides honest error classification without attempting to bypass CAPTCHA,
  age-verification, paywalls, or platform access controls.
"""
from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SUPPORTED_SOURCES = ("none", "upload", "github_secret", "colab_upload", "browser")
SUPPORTED_BROWSERS = ("chrome", "firefox", "edge", "brave", "chromium", "opera", "safari")

YOUTUBE_DOMAINS = (".youtube.com", "youtube.com", ".google.com", "google.com", ".youtu.be")
AUTH_COOKIE_NAMES = {
    "SAPISID", "HSID", "SSID", "APISID", "SID", "__Secure-1PSID", "__Secure-3PSID",
    "__Secure-1PAPISID", "__Secure-3PAPISID", "LOGIN_INFO",
}

DEFAULT_STORE_DIR = Path(__file__).resolve().parent.parent / "data" / "cookies"
DEFAULT_COOKIE_PATH = DEFAULT_STORE_DIR / "cookies.txt"


@dataclass
class CookieValidation:
    valid: bool
    format_type: str = "unknown"
    total_entries: int = 0
    youtube_entries: int = 0
    auth_cookie_count: int = 0
    expired_count: int = 0
    active_count: int = 0
    session_count: int = 0
    earliest_expiry: int | None = None
    latest_expiry: int | None = None
    malformed_lines: int = 0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    health: str = "missing"  # healthy | warning | expired | invalid | missing

    def to_public_dict(self) -> dict[str, Any]:
        """Return safe metadata with zero cookie values or names exposed."""
        return {
            "valid": self.valid,
            "health": self.health,
            "format_type": self.format_type,
            "total_entries": self.total_entries,
            "youtube_entries": self.youtube_entries,
            "auth_cookie_present": self.auth_cookie_count > 0,
            "auth_cookie_count": self.auth_cookie_count,
            "active_count": self.active_count,
            "session_count": self.session_count,
            "expired_count": self.expired_count,
            "earliest_expiry": self.earliest_expiry,
            "latest_expiry": self.latest_expiry,
            "malformed_lines": self.malformed_lines,
            "warnings": self.warnings,
            "errors": self.errors,
        }


def validate_netscape_cookies(content: str, now_ts: int | None = None) -> CookieValidation:
    """Validate Netscape-format cookies.txt without ever returning secret values."""
    now = int(now_ts if now_ts is not None else time.time())
    if not content or not content.strip():
        return CookieValidation(valid=False, health="missing", errors=["Cookie file is empty."])

    lines = content.splitlines()
    first_nonempty = next((ln.strip() for ln in lines if ln.strip()), "")
    has_header = first_nonempty.startswith("# Netscape HTTP Cookie File") or first_nonempty.startswith("# HTTP Cookie File")

    res = CookieValidation(valid=False, format_type="netscape" if has_header else "unverified")
    if not has_header:
        res.warnings.append("Missing standard '# Netscape HTTP Cookie File' header line.")

    expiries: list[int] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#") and not line.startswith("#HttpOnly_"):
            continue
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]

        parts = line.split("\t")
        if len(parts) != 7:
            res.malformed_lines += 1
            continue

        domain, _flag, _path, _secure, exp_str, name, value = parts
        if not domain or not name:
            res.malformed_lines += 1
            continue

        res.total_entries += 1
        dom_low = domain.lower()
        is_yt = any(dom_low == d or dom_low.endswith(d) for d in YOUTUBE_DOMAINS)
        if is_yt:
            res.youtube_entries += 1
            if name in AUTH_COOKIE_NAMES and value:
                res.auth_cookie_count += 1

        try:
            exp = int(float(exp_str))
        except ValueError:
            res.malformed_lines += 1
            continue

        if exp == 0:
            res.session_count += 1
        elif exp < now:
            res.expired_count += 1
        else:
            res.active_count += 1
            expiries.append(exp)

    if expiries:
        res.earliest_expiry = min(expiries)
        res.latest_expiry = max(expiries)

    if res.total_entries == 0:
        res.errors.append("No valid 7-column Netscape cookie entries found. Export cookies in Netscape cookies.txt format.")
        res.health = "invalid"
        return res

    if res.malformed_lines > 0:
        res.warnings.append(f"{res.malformed_lines} malformed line(s) were skipped during validation.")

    if res.youtube_entries == 0:
        res.warnings.append("No YouTube or Google domain cookies detected. YouTube may ignore this file.")

    if res.youtube_entries > 0 and res.auth_cookie_count == 0:
        res.warnings.append("YouTube cookies are present, but core signed-in session cookies were not detected.")

    if res.active_count == 0 and res.session_count == 0 and res.expired_count > 0:
        res.errors.append("All dated cookies in this file appear to be expired. Re-export fresh cookies.")
        res.health = "expired"
        res.valid = False
        return res

    if res.expired_count > res.active_count and res.active_count > 0:
        res.warnings.append("More than half of dated cookies have expired; authentication may be unreliable.")

    if res.latest_expiry and (res.latest_expiry - now) < 7 * 86400:
        res.warnings.append("Active cookies expire within 7 days. Refresh them soon.")

    res.valid = True
    if res.warnings:
        res.health = "warning"
    else:
        res.health = "healthy"
    return res


def detect_js_runtimes() -> dict[str, Any]:
    """Detect JavaScript runtimes needed by modern yt-dlp YouTube extractors."""
    found = {}
    for rt in ("node", "deno", "bun", "quickjs"):
        path = shutil.which(rt)
        if path:
            version = ""
            try:
                out = subprocess.run([rt, "--version"], capture_output=True, text=True, timeout=5)
                version = (out.stdout or out.stderr or "").strip().splitlines()[0][:60]
            except Exception:
                version = "installed"
            found[rt] = {"available": True, "path": path, "version": version}
        else:
            found[rt] = {"available": False, "path": None, "version": None}
    preferred = next((rt for rt in ("node", "deno", "bun", "quickjs") if found[rt]["available"]), None)
    return {
        "preferred": preferred,
        "runtimes": found,
        "guidance": (
            f"Using '{preferred}' JS runtime for yt-dlp signature extraction."
            if preferred
            else "No JavaScript runtime (node/deno/bun) detected. Install Node.js 18+ or Deno for reliable YouTube extraction."
        ),
    }


def detect_ytdlp_status() -> dict[str, Any]:
    """Inspect yt-dlp availability and version."""
    bin_path = shutil.which("yt-dlp")
    version = None
    has_js_flag = False
    if bin_path:
        try:
            v = subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True, timeout=5)
            version = (v.stdout or "").strip()[:40]
            h = subprocess.run(["yt-dlp", "--help"], capture_output=True, text=True, timeout=8)
            has_js_flag = "--js-runtimes" in (h.stdout or "")
        except Exception:
            pass
    return {
        "available": bool(bin_path),
        "version": version,
        "supports_js_runtimes": has_js_flag,
        "update_command": "pip install -U yt-dlp[default]",
    }


def detect_browser_cookie_support() -> dict[str, Any]:
    """Report honestly whether browser-cookie extraction is plausible in this runtime."""
    is_ci = any(os.getenv(k) for k in ("GITHUB_ACTIONS", "CI", "COLAB_RELEASE_TAG"))
    has_display = bool(os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY") or os.name == "nt")
    if is_ci:
        note = "Browser-cookie extraction is unavailable on cloud runners (GitHub Actions / Google Colab). Use a repository secret or upload cookies.txt."
    elif not has_display:
        note = "No desktop display detected. Browser-cookie extraction usually requires a local desktop browser profile."
    else:
        note = "Local desktop environment detected. Select an installed browser if yt-dlp has permission to read its profile."
    return {
        "available_in_runtime": not is_ci and has_display,
        "is_cloud_runner": is_ci,
        "browsers": list(SUPPORTED_BROWSERS),
        "note": note,
    }


def classify_ytdlp_error(stderr: str) -> dict[str, Any]:
    """Classify yt-dlp failure text into clear, actionable categories."""
    s = (stderr or "").strip()
    low = s.lower()

    if "requested youtube audio track" in low or "format is not available" in low and "language" in low:
        return {
            "category": "audio_track_unavailable",
            "title": "Requested Audio Track Unavailable",
            "retryable": False,
            "try_fallback_auth": False,
            "user_action": "Select another audio language or switch to 'auto' to use the video's default audio track.",
        }
    if "sign in to confirm you're not a bot" in low or "not a bot" in low:
        return {
            "category": "auth_required",
            "title": "YouTube Requested Sign-In / Verification",
            "retryable": False,
            "try_fallback_auth": True,
            "user_action": "Configure fresh cookies from an authorized session (or YT_COOKIES secret in GitHub Actions) and check optional PO Token provider.",
        }
    if "po token" in low or "potoken" in low or "gvs po token" in low:
        return {
            "category": "po_token",
            "title": "PO Token Required",
            "retryable": False,
            "try_fallback_auth": True,
            "user_action": "Enable the optional bgutil PO Token provider helper or update yt-dlp to the latest release.",
        }
    if "http error 429" in low or "too many requests" in low or "rate limit" in low:
        return {
            "category": "http_429",
            "title": "Rate Limited (HTTP 429)",
            "retryable": False,
            "try_fallback_auth": False,
            "user_action": "Stop repeated requests and wait before retrying. Avoid hammering YouTube from the same IP.",
        }
    if "http error 403" in low or "forbidden" in low:
        return {
            "category": "http_403",
            "title": "Access Forbidden (HTTP 403)",
            "retryable": True,
            "try_fallback_auth": True,
            "user_action": "Update yt-dlp, verify JS runtime availability, or try a compatible player client / fresh cookies.",
        }
    if "confirm your age" in low or "age-restricted" in low or "members-only" in low or "join this channel" in low:
        return {
            "category": "access_restricted",
            "title": "Account Access Restriction",
            "retryable": False,
            "try_fallback_auth": False,
            "user_action": "This video requires an authorized account with access. ClipForge does not bypass age verification, paywalls, or membership gates.",
        }
    if "private video" in low or "has been removed" in low or "video unavailable" in low or "this video is no longer available" in low:
        return {
            "category": "video_unavailable",
            "title": "Video Unavailable or Private",
            "retryable": False,
            "try_fallback_auth": False,
            "user_action": "Confirm the URL is valid and publicly accessible.",
        }
    if "no supported javascript runtime" in low or "js challenge" in low:
        return {
            "category": "js_runtime_missing",
            "title": "JavaScript Runtime Missing",
            "retryable": False,
            "try_fallback_auth": False,
            "user_action": "Install Node.js 18+ or Deno so yt-dlp can solve YouTube player challenges.",
        }
    if "requested format is not available" in low or "no video formats" in low:
        return {
            "category": "format_unavailable",
            "title": "Requested Format Unavailable",
            "retryable": True,
            "try_fallback_auth": False,
            "user_action": "Try a lower target resolution or switch audio_language to 'auto'.",
        }
    if any(k in low for k in ("timed out", "connection reset", "temporary failure", "network is unreachable", "ssl")):
        return {
            "category": "network_error",
            "title": "Temporary Network Error",
            "retryable": True,
            "try_fallback_auth": False,
            "user_action": "Retry after a short backoff.",
        }
    return {
        "category": "unknown",
        "title": "Extraction Error",
        "retryable": False,
        "try_fallback_auth": True,
        "user_action": "Check the error summary and ensure yt-dlp is up to date.",
    }


def sanitize_error_text(text: str) -> str:
    """Strip any accidental cookie values or bearer tokens from error messages."""
    if not text:
        return ""
    cleaned = re.sub(r"(?i)(cookie|authorization|bearer|sapisid|__secure-[0-9]psid)\s*[:=]\s*[^\s;\"']+", r"\1=[REDACTED]", text)
    return cleaned[-600:]


def _set_private_permissions(path: Path) -> None:
    try:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)  # 0600
    except OSError:
        pass


class CookieManager:
    """Manages authorized YouTube cookie sources safely."""

    def __init__(self, store_dir: Path | None = None):
        self.store_dir = Path(store_dir or DEFAULT_STORE_DIR)
        self.cookie_path = self.store_dir / "cookies.txt"
        self.meta_path = self.store_dir / "meta.json"
        self.store_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.store_dir, stat.S_IRWXU)  # 0700
        except OSError:
            pass

    def _read_meta(self) -> dict[str, Any]:
        import json
        if self.meta_path.exists():
            try:
                return json.loads(self.meta_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"source": "none", "browser": None, "updated_at": None, "po_token_url": ""}

    def _write_meta(self, meta: dict[str, Any]) -> None:
        import json
        self.meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        _set_private_permissions(self.meta_path)

    def set_source(self, source: str, browser: str | None = None, po_token_url: str = "") -> dict[str, Any]:
        s = str(source or "none").strip().lower()
        if s not in SUPPORTED_SOURCES:
            raise ValueError(f"Unsupported cookie source '{source}'. Choose from: {', '.join(SUPPORTED_SOURCES)}")
        b = None
        if s == "browser":
            b = str(browser or "chrome").strip().lower()
            if b not in SUPPORTED_BROWSERS:
                raise ValueError(f"Unsupported browser '{browser}'. Choose from: {', '.join(SUPPORTED_BROWSERS)}")
        meta = self._read_meta()
        meta["source"] = s
        meta["browser"] = b
        meta["po_token_url"] = str(po_token_url or "").strip()
        meta["updated_at"] = int(time.time())
        self._write_meta(meta)
        return self.get_status()

    def save_uploaded_cookies(self, content: str, source: str = "upload") -> dict[str, Any]:
        """Validate and store uploaded Netscape cookies.txt with 0600 permissions."""
        val = validate_netscape_cookies(content)
        if val.total_entries == 0:
            raise ValueError(" ".join(val.errors) or "Invalid cookies.txt file.")
        self.cookie_path.write_text(content.replace("\r\n", "\n"), encoding="utf-8")
        _set_private_permissions(self.cookie_path)
        meta = self._read_meta()
        meta["source"] = source if source in ("upload", "colab_upload") else "upload"
        meta["browser"] = None
        meta["updated_at"] = int(time.time())
        self._write_meta(meta)
        return self.get_status()

    def clear(self) -> dict[str, Any]:
        """Securely delete stored cookies and reset source to none."""
        if self.cookie_path.exists():
            try:
                self.cookie_path.write_text("", encoding="utf-8")
                self.cookie_path.unlink()
            except OSError:
                pass
        meta = {"source": "none", "browser": None, "updated_at": None, "po_token_url": ""}
        self._write_meta(meta)
        return self.get_status()

    def active_cookie_file(self) -> Path | None:
        """Return path to active cookie file if present and readable."""
        env_ck = os.getenv("COOKIES_FILE", "").strip()
        if env_ck and Path(env_ck).is_file() and Path(env_ck).stat().st_size > 20:
            return Path(env_ck)
        if self.cookie_path.is_file() and self.cookie_path.stat().st_size > 20:
            return self.cookie_path
        root_ck = Path("cookies.txt")
        if root_ck.is_file() and root_ck.stat().st_size > 20:
            return root_ck
        return None

    def get_ytdlp_auth_args(self, use_auth: bool = True) -> list[str]:
        """Return yt-dlp CLI flags for the explicitly configured auth source."""
        if not use_auth:
            return []
        meta = self._read_meta()
        source = meta.get("source", "none")
        if source == "browser" and meta.get("browser"):
            return ["--cookies-from-browser", meta["browser"]]
        ck = self.active_cookie_file()
        if ck is not None:
            return ["--cookies", str(ck)]
        return []

    def get_status(self) -> dict[str, Any]:
        """Return complete, secret-free status payload for the Cookie Manager UI."""
        meta = self._read_meta()
        env_secret_present = bool(os.getenv("YT_COOKIES", "").strip())
        ck_file = self.active_cookie_file()
        validation = CookieValidation(valid=False, health="missing")
        if ck_file is not None:
            try:
                text = ck_file.read_text(encoding="utf-8", errors="ignore")
                validation = validate_netscape_cookies(text)
            except OSError:
                validation = CookieValidation(valid=False, health="invalid", errors=["Stored cookie file could not be read."])
        elif meta.get("source") == "github_secret" and env_secret_present:
            validation = CookieValidation(valid=True, health="healthy", format_type="github_secret")
        elif meta.get("source") == "browser" and meta.get("browser"):
            br = detect_browser_cookie_support()
            validation = CookieValidation(
                valid=br["available_in_runtime"],
                health="healthy" if br["available_in_runtime"] else "warning",
                format_type=f"browser:{meta['browser']}",
                warnings=[] if br["available_in_runtime"] else [br["note"]],
            )

        return {
            "configured_source": meta.get("source", "none"),
            "browser": meta.get("browser"),
            "po_token_url": meta.get("po_token_url", ""),
            "updated_at": meta.get("updated_at"),
            "cookie_file_present": ck_file is not None,
            "github_secret_present": env_secret_present,
            "validation": validation.to_public_dict(),
            "js_runtime": detect_js_runtimes(),
            "ytdlp": detect_ytdlp_status(),
            "browser_support": detect_browser_cookie_support(),
            "security_notice": (
                "Cookies grant access to the associated YouTube account. Treat them like passwords. "
                "Never commit cookies.txt to Git, never include them in exported ZIPs, and revoke/re-export them if compromised."
            ),
        }

    def cleanup_temp_file(self, path: str | Path | None) -> None:
        """Delete a temporary runtime copy of cookies after processing."""
        if not path:
            return
        p = Path(path)
        if p.exists() and p != self.cookie_path:
            try:
                p.write_text("", encoding="utf-8")
                p.unlink()
            except OSError:
                pass
