/* ClipForge Studio — SPA Controller
 * Works seamlessly in:
 *  1. Local / Self-Hosted FastAPI mode (/api/* live backend)
 *  2. Static GitHub Pages mode (dispatches directly to .github/workflows/clipper.yml)
 */
(function () {
  "use strict";

  // Fallback schema when hosted purely statically on GitHub Pages without FastAPI
  const FALLBACK_SCHEMA = {
    niches: {
      gaming: {
        id: "gaming", name: "Gaming",
        tagline: "Facecam + gameplay reframing, reactions, hype & game events.",
        description: "Detects streamer facecams, prioritizes gameplay action, tracks loudness spikes and chat hype.",
        styles: [
          { id: "auto", label: "Auto (Hype)", desc: "Balanced gaming hype preset." },
          { id: "hype", label: "Hype", desc: "Pop captions, medium zoom punch-ins, peak shake, SFX." },
          { id: "cinematic", label: "Cinematic", desc: "Minimal captions, filmic colour grade." },
          { id: "minimal", label: "Minimal", desc: "Clean framing, subtle captions, no hook." },
          { id: "clean", label: "Clean", desc: "Crisp bold captions, subtle zoom." },
        ],
        allowed_fields: ["layout", "facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size", "chat", "heatmap", "visual", "events", "face_detector", "track"],
        forbidden_fields: ["deep", "tighten", "jumpcut_zoom"],
        defaults: { style: "auto", layout: "auto", facecam: "auto", cam_size: 25, game_fit: "auto", game_zoom: 1.0, pip_pos: "top-right", pip_size: 0.34, chat: true, heatmap: true, visual: true, events: "auto", face_detector: "ensemble", track: true },
        controls: [
          { key: "layout", label: "Layout Mode", type: "select", options: ["auto", "split", "pip", "fill", "blur"] },
          { key: "facecam", label: "Facecam Position", type: "select", options: ["auto", "none", "top-left", "top-right", "bottom-left", "bottom-right"] },
          { key: "cam_size", label: "Facecam Size (%)", type: "range", min: 18, max: 42, step: 1 },
          { key: "game_fit", label: "Gameplay Framing", type: "select", options: ["auto", "smart", "fill", "wide"] },
          { key: "game_zoom", label: "Gameplay Extra Zoom", type: "range", min: 1.0, max: 1.6, step: 0.05 },
          { key: "pip_pos", label: "PiP Bubble Position", type: "select", options: ["top-left", "top-right", "top-center", "bottom-left", "bottom-right"], show_when: { layout: "pip" } },
          { key: "chat", label: "Chat Excitement Signal", type: "toggle" },
          { key: "events", label: "Reaction / Laughter Events", type: "select", options: ["auto", "on", "off"] },
          { key: "visual", label: "Motion & Gameplay Analysis", type: "toggle" },
          { key: "track", label: "Dynamic Action Tracking", type: "toggle" },
        ],
      },
      podcast: {
        id: "podcast", name: "Podcast",
        tagline: "Adaptive 1-person / 2-person framing & speaker switching.",
        description: "Solo speaker focus, top/bottom dual split, smooth dead-zone tracking, full-transcript mining.",
        styles: [
          { id: "auto", label: "Auto (Podcast)", desc: "Karaoke captions, subtle punch, jump cuts." },
          { id: "podcast", label: "Professional Podcast", desc: "Balanced speaker focus, light pause tightening." },
          { id: "clean", label: "Clean Subtitles", desc: "Crisp bold captions, natural pacing." },
          { id: "cinematic", label: "Cinematic Conversation", desc: "Minimal captions, cinematic tint." },
          { id: "minimal", label: "Minimal", desc: "Unobtrusive framing, no hook banner." },
        ],
        allowed_fields: ["layout", "deep", "tighten", "jumpcut_zoom", "focus", "face_detector", "track"],
        forbidden_fields: ["facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size", "chat"],
        defaults: { style: "auto", layout: "auto", deep: "auto", tighten: "light", jumpcut_zoom: "on", focus: "auto", face_detector: "ensemble", track: true },
        controls: [
          { key: "layout", label: "Speaker Layout", type: "select", options: ["auto", "talk", "duo", "fill"] },
          { key: "focus", label: "Framing Anchor", type: "select", options: ["auto", "center", "left", "right"] },
          { key: "deep", label: "Full-Transcript Mining", type: "select", options: ["auto", "on", "off"] },
          { key: "tighten", label: "Remove Long Pauses", type: "select", options: ["auto", "off", "light", "medium"] },
          { key: "jumpcut_zoom", label: "Alternate Jump-Cut Zoom", type: "select", options: ["auto", "on", "off"] },
          { key: "track", label: "Smooth Speaker Tracking", type: "toggle" },
        ],
      },
      irl: {
        id: "irl", name: "IRL / Live",
        tagline: "Adaptive multi-person tracking for outdoor & moving cameras.",
        description: "Preserves environmental context during camera movement, outdoor scenes, and multi-person shots.",
        styles: [
          { id: "auto", label: "Auto (Clean)", desc: "Natural documentary feel with bold captions." },
          { id: "clean", label: "Documentary", desc: "Clean grade, natural pacing." },
          { id: "hype", label: "Dynamic Vlog", desc: "Punchier pacing, pop captions." },
          { id: "cinematic", label: "Cinematic", desc: "Filmic look with minimal captions." },
          { id: "minimal", label: "Natural Tracking", desc: "Minimal overlays." },
        ],
        allowed_fields: ["layout", "deep", "tighten", "events", "visual", "chat", "focus", "face_detector", "track"],
        forbidden_fields: ["facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size"],
        defaults: { style: "auto", layout: "auto", deep: "auto", tighten: "off", events: "auto", visual: true, chat: true, focus: "auto", face_detector: "ensemble", track: true },
        controls: [
          { key: "layout", label: "Person / Scene Layout", type: "select", options: ["auto", "talk", "duo", "fill"] },
          { key: "focus", label: "Subject Anchor", type: "select", options: ["auto", "center", "left", "right"] },
          { key: "events", label: "Laughter / Scream / Cheer Detection", type: "select", options: ["auto", "on", "off"] },
          { key: "visual", label: "Scene & Motion Analysis", type: "toggle" },
          { key: "deep", label: "Full-Transcript Analysis", type: "select", options: ["auto", "on", "off"] },
          { key: "tighten", label: "Remove Long Pauses", type: "select", options: ["auto", "off", "light", "medium"] },
          { key: "chat", label: "Live Chat Excitement", type: "toggle" },
          { key: "track", label: "Dynamic Moving-Subject Tracking", type: "toggle" },
        ],
      },
      general: {
        id: "general", name: "General",
        tagline: "Clean vertical reframing for any video or commentary.",
        description: "Transcript-aware moment discovery and customizable captions for mixed content.",
        styles: [
          { id: "auto", label: "Auto (Clean)", desc: "Balanced clean grade with crisp bold captions." },
          { id: "clean", label: "Clean", desc: "Polished everyday vertical editing." },
          { id: "cinematic", label: "Cinematic", desc: "Warm filmic grade and minimal captions." },
          { id: "minimal", label: "Minimal", desc: "Subtle captions, no hook banner." },
        ],
        allowed_fields: ["layout", "bg", "deep", "visual", "heatmap", "focus", "face_detector", "track"],
        forbidden_fields: ["facecam", "cam_size", "game_fit", "game_zoom", "pip_pos", "pip_size", "chat"],
        defaults: { style: "auto", layout: "auto", bg: "blur", deep: "auto", visual: true, heatmap: true, focus: "auto", face_detector: "ensemble", track: true },
        controls: [
          { key: "layout", label: "Framing Mode", type: "select", options: ["auto", "fill", "blur", "letterbox"] },
          { key: "bg", label: "Letterbox / Blur Fill", type: "select", options: ["blur", "black"], show_when: { layout: ["blur", "letterbox"] } },
          { key: "focus", label: "Crop Anchor", type: "select", options: ["auto", "center", "left", "right"] },
          { key: "deep", label: "Full-Transcript Analysis", type: "select", options: ["auto", "on", "off"] },
          { key: "visual", label: "Motion / Scene Analysis", type: "toggle" },
          { key: "heatmap", label: "YouTube Most-Replayed Signal", type: "toggle" },
          { key: "track", label: "Smooth Subject Tracking", type: "toggle" },
        ],
      },
    },
    common_defaults: {
      mode: "auto", num_clips: 5, clip_len: 45, min_len: 0, max_len: 0,
      start: "", end: "", prompt: "", audio_language: "en", language: "auto",
      speech_engine: "auto", cohere_model: "cohere-transcribe-2.0-nano", whisper_model: "base",
      captions: true, caption_style: "auto", hook: true, hook_secs: 3.0,
      quality: "auto", resolution: 1080, post_encode: "off", music_db: -24.0, sfx: "auto",
    },
    audio_languages: [
      { code: "en", label: "English (Default)" }, { code: "auto", label: "Auto (Default Track)" },
      { code: "ur", label: "Urdu (ur)" }, { code: "hi", label: "Hindi (hi)" },
      { code: "es", label: "Spanish (es)" }, { code: "ar", label: "Arabic (ar)" },
      { code: "fr", label: "French (fr)" }, { code: "de", label: "German (de)" },
    ],
    speech_languages: [
      { code: "auto", label: "Auto-detect" }, { code: "en", label: "English" },
      { code: "ur", label: "Urdu" }, { code: "hi", label: "Hindi" },
      { code: "es", label: "Spanish" }, { code: "ar", label: "Arabic" },
    ],
    caption_styles: ["auto", "pop", "karaoke", "minimal", "neon", "box", "bold"],
    resolutions: [1080, 1440],
    qualities: ["auto", "fast", "high", "max"],
    speech_engines: ["auto", "deepgram", "cohere", "whisper"],
    whisper_models: ["tiny", "base", "small", "medium", "distil-large-v3", "large-v3-turbo"],
    cohere_models: ["cohere-transcribe-2.0-nano", "cohere-transcribe-2.0"],
    face_detectors: ["ensemble", "yunet", "mediapipe"],
    post_encoders: ["off", "handbrake"],
  };

  const state = {
    view: "dashboard",
    apiOnline: false,
    schema: FALLBACK_SCHEMA,
    dashboard: null,
    jobs: [],
    clips: [],
    cookies: null,
    integrations: [],
    doctor: null,
    engineEval: null,
    pollTimer: null,
    gh: {
      repo: sessionStorage.getItem("cf_gh_repo") || "",
      branch: sessionStorage.getItem("cf_gh_branch") || "main",
      token: "", // never persisted to localStorage
    },
    wizard: {
      step: 1,
      url: "",
      title: "",
      sourceInfo: null,
      inspecting: false,
      niche: "gaming",
      common: { ...FALLBACK_SCHEMA.common_defaults },
      nicheCfg: { ...FALLBACK_SCHEMA.niches.gaming.defaults },
    },
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function toast(msg, type = "info") {
    const stack = $("#toastStack");
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = msg;
    stack.appendChild(el);
    setTimeout(() => el.remove(), 3800);
  }

  function openModal(title, html) {
    $("#modalTitle").textContent = title;
    $("#modalBody").innerHTML = html;
    $("#modalBackdrop").classList.remove("hidden");
  }
  function closeModal() {
    $("#modalBackdrop").classList.add("hidden");
    $("#modalBody").innerHTML = "";
  }

  function formatDuration(sec) {
    if (!sec || sec <= 0) return "—";
    const s = Math.floor(sec);
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    return h ? `${h}:${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}` : `${m}:${String(r).padStart(2, "0")}`;
  }

  function formatTime(ts) {
    if (!ts) return "—";
    try { return new Date(ts * 1000).toLocaleString(); } catch { return "—"; }
  }

  async function apiFetch(path, opts = {}) {
    const res = await fetch(path, opts);
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try { const j = await res.json(); detail = j.detail || j.error || detail; } catch {}
      throw new Error(detail);
    }
    return res.json();
  }

  function getSanitizedPayload() {
    const spec = state.schema.niches[state.wizard.niche];
    const clean = {
      niche: state.wizard.niche,
      style: state.wizard.nicheCfg.style || "auto",
      ...state.wizard.common,
    };
    for (const k of spec.allowed_fields) {
      if (spec.forbidden_fields.includes(k)) continue;
      if (state.wizard.nicheCfg[k] !== undefined) clean[k] = state.wizard.nicheCfg[k];
      else if (spec.defaults[k] !== undefined) clean[k] = spec.defaults[k];
    }
    clean.url = state.wizard.url.trim();
    return clean;
  }

  function updateHeader() {
    const titles = {
      dashboard: ["Dashboard", "Overview of real projects, renders, and engine health"],
      wizard: ["Create Project", "Configure source, niche-specific editing, and audio language"],
      queue: ["Processing Queue", "Monitor real job stages, logs, retries, and cancellations"],
      clips: ["Clips & Results", "Preview generated vertical clips and download assets"],
      cookies: ["YouTube Authentication", "Manage cookies.txt, expiry health, JS runtime, and fallbacks"],
      integrations: ["Integrations & Cloud", "GitHub Actions connection and optional AI provider keys"],
      docs: ["Docs & Engine Evaluation", "Live diagnostics, engine comparisons, and GitHub deployment"],
    };
    const [t, s] = titles[state.view] || ["ClipForge Studio", ""];
    $("#topbarTitle").textContent = t;
    $("#topbarSub").textContent = s;

    document.querySelectorAll(".nav-item").forEach((b) => {
      b.classList.toggle("active", b.dataset.view === state.view);
    });
  }

  async function refreshAll() {
    if (!state.apiOnline) {
      render();
      return;
    }
    try {
      const [dash, jobs, clips, cookies] = await Promise.all([
        apiFetch("/api/dashboard"),
        apiFetch("/api/jobs"),
        apiFetch("/api/clips"),
        apiFetch("/api/cookies/status"),
      ]);
      state.dashboard = dash;
      state.jobs = jobs.jobs || [];
      state.clips = clips.clips || [];
      state.cookies = cookies;

      const active = state.jobs.filter((j) => j.status === "queued" || j.status === "running").length;
      const badge = $("#navActiveBadge");
      badge.textContent = String(active);
      badge.classList.toggle("hidden", active === 0);

      const dot = $("#navCookieDot");
      dot.className = `status-dot ${cookies?.validation?.health || ""}`;
    } catch (e) {
      console.warn("Refresh failed:", e);
    }
    render();
  }

  async function loadViewExtras(view) {
    if (!state.apiOnline) return;
    if (view === "integrations") {
      try { state.integrations = (await apiFetch("/api/integrations")).integrations || []; } catch {}
    } else if (view === "docs") {
      try {
        const [doc, ev] = await Promise.all([apiFetch("/api/doctor"), apiFetch("/api/engine-evaluation")]);
        state.doctor = doc;
        state.engineEval = ev;
      } catch {}
    }
    render();
  }

  function navigate(view) {
    state.view = view;
    $("#sidebar").classList.remove("open");
    updateHeader();
    render();
    loadViewExtras(view);
  }

  /* ------------------------------------------------------------- VIEWS */
  function renderDashboard() {
    const s = state.dashboard?.stats || { total_projects: 0, total_clips: 0, processing_jobs: 0, completed_jobs: 0, failed_jobs: 0 };
    const recent = state.dashboard?.recent_projects || [];
    const cookieHealth = state.cookies?.validation?.health || "missing";

    return `
      ${!state.apiOnline ? `
        <div class="alert warning">
          <strong>Static Cloud Mode (GitHub Pages):</strong> Python video processing cannot run inside a static webpage.
          Connect your GitHub repository under <strong>Integrations</strong> to dispatch real processing jobs to GitHub Actions, or run <code>python web_server.py</code> locally.
        </div>` : ""}

      <div class="stats-grid">
        <div class="stat-card"><div class="stat-label">Total Projects</div><div class="stat-value">${s.total_projects}</div></div>
        <div class="stat-card"><div class="stat-label">Generated Clips</div><div class="stat-value accent">${s.total_clips}</div></div>
        <div class="stat-card"><div class="stat-label">Processing</div><div class="stat-value">${s.processing_jobs}</div></div>
        <div class="stat-card"><div class="stat-label">Completed</div><div class="stat-value green">${s.completed_jobs}</div></div>
        <div class="stat-card"><div class="stat-label">Failed</div><div class="stat-value red">${s.failed_jobs}</div></div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div>
            <h2 class="panel-title">Recent Projects &amp; Activity</h2>
            <p class="panel-desc">Live data from your ClipForge backend store — zero placeholder statistics.</p>
          </div>
          <div style="display:flex;gap:8px;align-items:center;">
            <span class="badge ${cookieHealth}">YT Auth: ${esc(cookieHealth)}</span>
            <button class="btn btn-primary btn-sm" data-nav="wizard" type="button">New Project</button>
          </div>
        </div>
        ${recent.length === 0 ? `
          <div class="empty-state">
            <h3>No projects yet</h3>
            <p>Paste a YouTube, Twitch, or Kick link in the wizard to create your first clipping project.</p>
            <button class="btn btn-primary" data-nav="wizard" type="button">Create First Project</button>
          </div>
        ` : `
          <div class="table-wrap">
            <table>
              <thead><tr><th>Project</th><th>Platform</th><th>Niche</th><th>Audio</th><th>Status</th><th>Progress</th><th>Clips</th><th>Actions</th></tr></thead>
              <tbody>
                ${recent.map((j) => `
                  <tr>
                    <td>
                      <div style="font-weight:600">${esc(j.title)}</div>
                      <div class="help-text mono">${esc(j.id)}</div>
                    </td>
                    <td><span class="badge ${esc(j.platform)}">${esc(j.platform)}</span></td>
                    <td>${esc(j.niche)}</td>
                    <td class="mono">${esc(j.audio_language || "en")}</td>
                    <td><span class="badge ${esc(j.status)}">${esc(j.status)}</span></td>
                    <td style="min-width:130px">
                      <div class="progress-bar"><div class="progress-fill" style="width:${Number(j.progress || 0)}%"></div></div>
                      <div class="help-text">${esc(j.stage_label || "")} (${Number(j.progress || 0)}%)</div>
                    </td>
                    <td>${Number(j.clips_count || 0)}</td>
                    <td><button class="btn btn-ghost btn-sm" data-logs="${esc(j.id)}" type="button">Logs</button></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        `}
      </div>
    `;
  }

  function renderWizard() {
    const w = state.wizard;
    const spec = state.schema.niches[w.niche];
    const stepLabels = ["Video Source", "Niche & Framing", "Editing & Audio", "Review & Launch"];

    let body = "";
    if (w.step === 1) {
      const si = w.sourceInfo;
      body = `
        <div class="panel">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">Step 1 — Video Source</h2>
              <p class="panel-desc">Supports YouTube, Twitch, and Kick URLs with strict audio-language selection.</p>
            </div>
          </div>
          <div class="form-grid">
            <div class="field full">
              <label for="wizUrl">Video or Stream URL</label>
              <div class="input-row">
                <input id="wizUrl" type="url" placeholder="https://www.youtube.com/watch?v=..." value="${esc(w.url)}" />
                <button class="btn btn-primary" id="btnInspectSource" type="button" ${w.inspecting ? "disabled" : ""}>
                  ${w.inspecting ? "Inspecting…" : "Validate & Fetch"}
                </button>
              </div>
              <span class="help-text">English audio is selected by default so YouTube will never silently substitute another dub.</span>
            </div>
            <div class="field">
              <label for="wizTitle">Project Title (optional)</label>
              <input id="wizTitle" type="text" placeholder="Auto-filled from video title" value="${esc(w.title)}" />
            </div>
            <div class="field">
              <label for="wizAudioLang">YouTube Audio Track Language</label>
              <select id="wizAudioLang">
                ${state.schema.audio_languages.map((l) => `
                  <option value="${esc(l.code)}" ${w.common.audio_language === l.code ? "selected" : ""}>${esc(l.label)}</option>
                `).join("")}
              </select>
              <span class="help-text">Controls which audio track yt-dlp downloads (separate from transcription language).</span>
            </div>
          </div>
          ${si ? `
            <div class="source-card">
              ${si.thumbnail ? `<img class="source-thumb" src="${esc(si.thumbnail)}" alt="Video thumbnail" />` : `<div class="source-thumb" style="display:grid;place-items:center;color:#6b7382;font-size:12px;">${esc((si.platform || "video").toUpperCase())}</div>`}
              <div class="source-meta">
                <h4>${esc(si.title || si.url || "Source Validated")}</h4>
                <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:6px;">
                  <span class="badge ${esc(si.platform)}">${esc(si.platform)}</span>
                  ${si.channel ? `<span class="badge">${esc(si.channel)}</span>` : ""}
                  ${si.duration ? `<span class="badge mono">${formatDuration(si.duration)}</span>` : ""}
                  ${si.valid ? `<span class="badge ok">Eligible</span>` : `<span class="badge failed">Invalid</span>`}
                </div>
                ${si.notice ? `<div class="help-text" style="margin-top:6px;color:#fcd34d">${esc(si.notice)}</div>` : ""}
                ${si.error_action ? `<div class="help-text" style="margin-top:4px">${esc(si.error_action)}</div>` : ""}
              </div>
            </div>
          ` : ""}
        </div>`;
    } else if (w.step === 2) {
      const styleOptions = spec.styles || [];
      body = `
        <div class="panel">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">Step 2 — Choose Content Niche</h2>
              <p class="panel-desc">Only settings relevant to your selected niche are shown and sent to the backend.</p>
            </div>
          </div>
          <div class="niche-grid">
            ${Object.values(state.schema.niches).map((n) => `
              <button class="niche-card ${w.niche === n.id ? "selected" : ""}" data-niche="${esc(n.id)}" type="button">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                  <h3>${esc(n.name)}</h3>
                  ${w.niche === n.id ? `<span class="badge running">Selected</span>` : ""}
                </div>
                <p>${esc(n.tagline)}</p>
              </button>
            `).join("")}
          </div>
        </div>

        <div class="panel">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">${esc(spec.name)} Settings</h2>
              <p class="panel-desc">${esc(spec.description)}</p>
            </div>
            <span class="badge running">Strict ${esc(spec.name)} Schema</span>
          </div>
          <div class="form-grid">
            <div class="field">
              <label for="nicheStyle">${esc(spec.name)} Editing Style</label>
              <select id="nicheStyle">
                ${styleOptions.map((st) => `<option value="${esc(st.id)}" ${w.nicheCfg.style === st.id ? "selected" : ""}>${esc(st.label)} — ${esc(st.desc)}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label for="nicheFaceDetector">Face Detection Engine</label>
              <select id="nicheFaceDetector">
                ${state.schema.face_detectors.map((d) => `<option value="${esc(d)}" ${w.nicheCfg.face_detector === d ? "selected" : ""}>${esc(d)}</option>`).join("")}
              </select>
            </div>
            ${spec.controls.map((ctrl) => {
              if (ctrl.show_when) {
                const [depKey, depVal] = Object.entries(ctrl.show_when)[0];
                const cur = w.nicheCfg[depKey];
                const ok = Array.isArray(depVal) ? depVal.includes(cur) : cur === depVal;
                if (!ok) return "";
              }
              const val = w.nicheCfg[ctrl.key];
              if (ctrl.type === "toggle") {
                return `<div class="field"><div class="toggle-row"><span>${esc(ctrl.label)}</span><input type="checkbox" data-ncfg="${esc(ctrl.key)}" ${val ? "checked" : ""} /></div></div>`;
              }
              if (ctrl.type === "range") {
                return `<div class="field"><label>${esc(ctrl.label)}: <strong class="mono">${esc(val)}</strong></label><input type="range" data-ncfg="${esc(ctrl.key)}" min="${ctrl.min}" max="${ctrl.max}" step="${ctrl.step}" value="${esc(val)}" /></div>`;
              }
              return `
                <div class="field">
                  <label>${esc(ctrl.label)}</label>
                  <select data-ncfg="${esc(ctrl.key)}">
                    ${ctrl.options.map((opt) => `<option value="${esc(opt)}" ${String(val) === String(opt) ? "selected" : ""}>${esc(opt)}</option>`).join("")}
                  </select>
                </div>`;
            }).join("")}
          </div>
        </div>`;
    } else if (w.step === 3) {
      const c = w.common;
      body = `
        <div class="panel">
          <div class="panel-header">
            <div><h2 class="panel-title">Step 3 — Clip, Caption &amp; Transcription Settings</h2></div>
          </div>
          <div class="form-grid-3">
            <div class="field"><label>Number of Clips</label><input type="number" min="1" max="30" data-ccfg="num_clips" value="${esc(c.num_clips)}" /></div>
            <div class="field"><label>Target Duration (sec)</label><input type="number" min="10" max="180" data-ccfg="clip_len" value="${esc(c.clip_len)}" /></div>
            <div class="field"><label>Processing Mode</label><select data-ccfg="mode">${["auto", "vod", "live", "analyze", "preview"].map((m) => `<option value="${m}" ${c.mode === m ? "selected" : ""}>${m}</option>`).join("")}</select></div>
            <div class="field"><label>Start Timestamp (optional)</label><input type="text" placeholder="HH:MM:SS" data-ccfg="start" value="${esc(c.start)}" /></div>
            <div class="field"><label>End Timestamp (optional)</label><input type="text" placeholder="HH:MM:SS" data-ccfg="end" value="${esc(c.end)}" /></div>
            <div class="field"><label>Output Resolution</label><select data-ccfg="resolution">${state.schema.resolutions.map((r) => `<option value="${r}" ${Number(c.resolution) === r ? "selected" : ""}>${r} × ${r === 1440 ? 2560 : 1920}</option>`).join("")}</select></div>
            <div class="field"><label>Transcription Engine</label><select data-ccfg="speech_engine">${state.schema.speech_engines.map((e) => `<option value="${e}" ${c.speech_engine === e ? "selected" : ""}>${e}</option>`).join("")}</select></div>
            <div class="field"><label>Spoken Language (ASR)</label><select data-ccfg="language">${state.schema.speech_languages.map((l) => `<option value="${l.code}" ${c.language === l.code ? "selected" : ""}>${l.label}</option>`).join("")}</select></div>
            <div class="field"><label>Whisper Fallback Model</label><select data-ccfg="whisper_model">${state.schema.whisper_models.map((m) => `<option value="${m}" ${c.whisper_model === m ? "selected" : ""}>${m}</option>`).join("")}</select></div>
            <div class="field"><label>Caption Style</label><select data-ccfg="caption_style">${state.schema.caption_styles.map((s) => `<option value="${s}" ${c.caption_style === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
            <div class="field"><label>Render Quality</label><select data-ccfg="quality">${state.schema.qualities.map((q) => `<option value="${q}" ${c.quality === q ? "selected" : ""}>${q}</option>`).join("")}</select></div>
            <div class="field"><label>Optional Second-Pass</label><select data-ccfg="post_encode">${state.schema.post_encoders.map((p) => `<option value="${p}" ${c.post_encode === p ? "selected" : ""}>${p}</option>`).join("")}</select></div>
          </div>
          <div class="form-grid" style="margin-top:16px">
            <div class="field full">
              <label>Moment Discovery Prompt (optional)</label>
              <textarea data-ccfg="prompt" placeholder="e.g. funny rage moments, insane clutch plays, or when they discuss the trade">${esc(c.prompt)}</textarea>
            </div>
            <div class="field"><div class="toggle-row"><span>Word-synced captions</span><input type="checkbox" data-ccfg="captions" ${c.captions ? "checked" : ""} /></div></div>
            <div class="field"><div class="toggle-row"><span>Opening hook headline</span><input type="checkbox" data-ccfg="hook" ${c.hook ? "checked" : ""} /></div></div>
          </div>
        </div>`;
    } else {
      const payload = getSanitizedPayload();
      body = `
        <div class="panel">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">Step 4 — Review Sanitized Configuration &amp; Launch</h2>
              <p class="panel-desc">Irrelevant settings from other niches have been stripped automatically.</p>
            </div>
            <span class="badge ok">${esc(spec.name)} Payload Verified</span>
          </div>
          <pre class="code-box">${esc(JSON.stringify(payload, null, 2))}</pre>
          <div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap;">
            ${state.apiOnline ? `<button class="btn btn-primary" id="btnLaunchLocal" type="button">Launch Processing Job</button>` : ""}
            <button class="btn ${state.apiOnline ? "btn-ghost" : "btn-primary"}" id="btnDispatchGH" type="button">Dispatch to GitHub Actions</button>
          </div>
        </div>`;
    }

    return `
      <div class="stepper">
        ${stepLabels.map((lbl, i) => `
          <div class="step-item ${w.step === i + 1 ? "active" : (w.step > i + 1 ? "done" : "")}" data-step="${i + 1}">
            <span class="step-num">${w.step > i + 1 ? "✓" : i + 1}</span>
            <span style="font-size:13px;font-weight:500">${lbl}</span>
          </div>
        `).join("")}
      </div>
      ${body}
      <div class="wizard-footer">
        <button class="btn btn-ghost" id="btnWizPrev" type="button" ${w.step === 1 ? "disabled" : ""}>← Previous</button>
        <span class="help-text">Step ${w.step} of 4 · Niche: <strong>${esc(spec.name)}</strong></span>
        <button class="btn btn-primary" id="btnWizNext" type="button" ${w.step === 4 ? "disabled" : ""}>Next Step →</button>
      </div>
    `;
  }

  function renderQueue() {
    if (!state.jobs.length) {
      return `<div class="panel"><div class="empty-state"><h3>Processing queue is empty</h3><p>Launch a project to monitor real pipeline stages, logs, and results here.</p><button class="btn btn-primary" data-nav="wizard" type="button">Create Project</button></div></div>`;
    }
    return `
      <div class="panel">
        <div class="panel-header">
          <div><h2 class="panel-title">All Jobs (${state.jobs.length})</h2><p class="panel-desc">Real status updates polled from the ClipForge backend.</p></div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Job</th><th>Source</th><th>Niche / Style</th><th>Status</th><th>Progress</th><th>Created</th><th>Actions</th></tr></thead>
            <tbody>
              ${state.jobs.map((j) => `
                <tr>
                  <td><strong>${esc(j.title)}</strong><div class="help-text mono">${esc(j.id)}</div></td>
                  <td><span class="badge ${esc(j.platform)}">${esc(j.platform)}</span><div class="help-text mono">audio:${esc(j.audio_language || "en")}</div></td>
                  <td>${esc(j.niche)} / ${esc(j.style)}</td>
                  <td>
                    <span class="badge ${esc(j.status)}">${esc(j.status)}</span>
                    ${j.error_category ? `<div class="help-text" style="color:#fca5a5">${esc(j.error_category)}</div>` : ""}
                  </td>
                  <td style="min-width:150px">
                    <div class="progress-bar"><div class="progress-fill" style="width:${Number(j.progress || 0)}%"></div></div>
                    <div class="help-text">${esc(j.stage_label || "")}</div>
                  </td>
                  <td class="help-text">${formatTime(j.created_at)}</td>
                  <td style="white-space:nowrap">
                    <button class="btn btn-ghost btn-sm" data-logs="${esc(j.id)}" type="button">Logs</button>
                    ${j.status === "failed" || j.status === "cancelled" ? `<button class="btn btn-sm" data-retry="${esc(j.id)}" type="button">Retry</button>` : ""}
                    ${j.status === "running" || j.status === "queued" ? `<button class="btn btn-danger btn-sm" data-cancel="${esc(j.id)}" type="button">Cancel</button>` : ""}
                    <button class="btn btn-danger btn-sm" data-delete="${esc(j.id)}" type="button">Delete</button>
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>`;
  }

  function renderClips() {
    if (!state.clips.length) {
      return `<div class="panel"><div class="empty-state"><h3>No clips generated yet</h3><p>When a processing job finishes, real MP4 previews, thumbnails, and ZIP downloads will appear here.</p><button class="btn btn-primary" data-nav="wizard" type="button">Create Project</button></div></div>`;
    }
    return `
      <div class="panel">
        <div class="panel-header">
          <div><h2 class="panel-title">Generated Clips (${state.clips.length})</h2><p class="panel-desc">Preview and download finished vertical MP4 renders.</p></div>
        </div>
        <div class="clips-grid">
          ${state.clips.map((c) => `
            <div class="clip-card">
              <div class="clip-media">
                <video src="${esc(c.url)}" ${c.thumbnail_url ? `poster="${esc(c.thumbnail_url)}"` : ""} controls preload="metadata"></video>
              </div>
              <div class="clip-body">
                <h3 class="clip-title">${esc(c.title)}</h3>
                <div class="clip-meta"><span>${c.size_mb} MB</span><span class="mono">${esc(c.filename)}</span></div>
                <div class="clip-actions">
                  <a class="btn btn-primary btn-sm" href="${esc(c.url)}" download="${esc(c.filename)}">Download MP4</a>
                  <a class="btn btn-ghost btn-sm" href="/api/clips/${esc(c.job_id)}/download-all">Job ZIP</a>
                </div>
              </div>
            </div>
          `).join("")}
        </div>
      </div>`;
  }

  function renderCookies() {
    const ck = state.cookies;
    const val = ck?.validation || { health: "missing", warnings: [], errors: [] };
    return `
      <div class="alert warning">
        <strong>Security Warning:</strong> ${esc(ck?.security_notice || "Cookies grant access to the associated YouTube account. Treat them like passwords. Never commit cookies.txt to Git or include them in exported ZIPs.")}
      </div>

      <div class="form-grid">
        <div class="panel">
          <div class="panel-header">
            <div><h2 class="panel-title">Authentication Health</h2><p class="panel-desc">Secret values are never returned, logged, or displayed.</p></div>
            <span class="badge ${esc(val.health)}">${esc(val.health)}</span>
          </div>
          <div class="form-grid">
            <div><div class="help-text">Configured Source</div><strong class="mono">${esc(ck?.configured_source || "none")}</strong></div>
            <div><div class="help-text">Format</div><strong class="mono">${esc(val.format_type || "none")}</strong></div>
            <div><div class="help-text">Total Entries</div><strong>${val.total_entries ?? 0}</strong></div>
            <div><div class="help-text">YouTube Entries</div><strong>${val.youtube_entries ?? 0}</strong></div>
            <div><div class="help-text">Active / Session</div><strong>${val.active_count ?? 0} / ${val.session_count ?? 0}</strong></div>
            <div><div class="help-text">Expired Entries</div><strong>${val.expired_count ?? 0}</strong></div>
            <div><div class="help-text">JS Runtime</div><strong class="mono">${esc(ck?.js_runtime?.preferred || "missing")}</strong></div>
            <div><div class="help-text">yt-dlp Version</div><strong class="mono">${esc(ck?.ytdlp?.version || "not installed")}</strong></div>
          </div>
          ${(val.errors || []).map((e) => `<div class="alert danger" style="margin-top:12px;margin-bottom:0">${esc(e)}</div>`).join("")}
          ${(val.warnings || []).map((w) => `<div class="alert warning" style="margin-top:12px;margin-bottom:0">${esc(w)}</div>`).join("")}
          <div style="margin-top:14px;display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn btn-danger btn-sm" id="btnDeleteCookies" type="button" ${!state.apiOnline ? "disabled" : ""}>Remove Stored Cookies</button>
          </div>
        </div>

        <div class="panel">
          <div class="panel-header">
            <div><h2 class="panel-title">Upload or Switch Source</h2><p class="panel-desc">Supports Netscape cookies.txt, GitHub Secrets, Colab, or local browser profile.</p></div>
          </div>
          <div class="field" style="margin-bottom:14px">
            <label for="ckSourceSelect">Authentication Source</label>
            <select id="ckSourceSelect">
              <option value="none" ${ck?.configured_source === "none" ? "selected" : ""}>None (unauthenticated)</option>
              <option value="upload" ${ck?.configured_source === "upload" ? "selected" : ""}>Upload Netscape cookies.txt</option>
              <option value="github_secret" ${ck?.configured_source === "github_secret" ? "selected" : ""}>GitHub Actions Secret (YT_COOKIES)</option>
              <option value="colab_upload" ${ck?.configured_source === "colab_upload" ? "selected" : ""}>Google Colab File Upload</option>
              <option value="browser" ${ck?.configured_source === "browser" ? "selected" : ""}>Local Browser Extraction</option>
            </select>
          </div>
          <div class="field" style="margin-bottom:14px">
            <label for="ckFileInput">Upload Netscape cookies.txt</label>
            <input id="ckFileInput" type="file" accept=".txt" />
            <span class="help-text">Stored locally with 0600 permissions inside gitignored <code>data/cookies/</code>.</span>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" id="btnUploadCookie" type="button" ${!state.apiOnline ? "disabled" : ""}>Validate &amp; Upload File</button>
            <button class="btn btn-ghost btn-sm" id="btnSaveCookieSource" type="button" ${!state.apiOnline ? "disabled" : ""}>Save Source Setting</button>
          </div>
          <div class="alert" style="margin-top:14px;margin-bottom:0">
            <strong>Cloud Runner Note:</strong> ${esc(ck?.browser_support?.note || "Browser-cookie extraction is unavailable on GitHub Actions and Google Colab runners. Use repository secret YT_COOKIES instead.")}
          </div>
        </div>
      </div>`;
  }

  function renderIntegrations() {
    return `
      <div class="panel">
        <div class="panel-header">
          <div><h2 class="panel-title">GitHub Actions Cloud Execution</h2><p class="panel-desc">Dispatch jobs from any browser directly to <code>.github/workflows/clipper.yml</code>.</p></div>
          <span class="badge ${state.gh.repo && state.gh.token ? "connected" : "warn"}">${state.gh.repo && state.gh.token ? "Ready" : "Not Connected"}</span>
        </div>
        <div class="form-grid-3">
          <div class="field"><label>Repository (owner/repo)</label><input id="ghRepo" type="text" placeholder="username/clipforge-studio" value="${esc(state.gh.repo)}" /></div>
          <div class="field"><label>Branch</label><input id="ghBranch" type="text" value="${esc(state.gh.branch)}" /></div>
          <div class="field"><label>Fine-grained PAT (Actions R/W)</label><input id="ghToken" type="password" placeholder="Memory-only (never saved to disk)" value="${esc(state.gh.token)}" /></div>
        </div>
        <div style="margin-top:12px;"><button class="btn btn-primary btn-sm" id="btnSaveGH" type="button">Apply GitHub Connection</button></div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div><h2 class="panel-title">AI &amp; Transcription Integrations</h2><p class="panel-desc">Keys are read strictly from backend environment variables or GitHub Secrets.</p></div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Provider</th><th>Category</th><th>Environment Secret</th><th>Status</th><th>Notes</th></tr></thead>
            <tbody>
              ${(state.integrations || []).map((i) => `
                <tr>
                  <td><strong>${esc(i.name)}</strong></td>
                  <td>${esc(i.category)}</td>
                  <td class="mono">${esc(i.env)}</td>
                  <td><span class="badge ${i.configured ? "connected" : "warn"}">${i.configured ? "Connected" : "Optional"}</span></td>
                  <td class="help-text">${esc(i.docs)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>`;
  }

  function renderDocs() {
    const ev = state.engineEval;
    const checks = state.doctor?.checks || [];
    return `
      <div class="panel">
        <div class="panel-header">
          <div><h2 class="panel-title">Live System Doctor</h2><p class="panel-desc">Direct output from <code>python clipper.py --mode doctor</code>.</p></div>
        </div>
        ${checks.length ? `
          <div class="table-wrap">
            <table>
              <thead><tr><th>Status</th><th>Component</th><th>Details</th></tr></thead>
              <tbody>
                ${checks.map((c) => `<tr><td><span class="badge ${esc(c.status)}">${esc(c.status)}</span></td><td>${esc(c.name)}</td><td class="help-text">${esc(c.detail)}</td></tr>`).join("")}
              </tbody>
            </table>
          </div>
        ` : `<div class="help-text">Run <code>python web_server.py</code> locally to inspect live system diagnostics.</div>`}
      </div>

      ${ev ? `
        <div class="panel">
          <div class="panel-header"><div><h2 class="panel-title">Video Engine Evaluation</h2><p class="panel-desc">${esc(ev.video_engine.honest_note)}</p></div></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Engine</th><th>CI Fit</th><th>Transitions</th><th>Install</th><th>Verdict</th></tr></thead>
              <tbody>${ev.video_engine.candidates.map((r) => `<tr><td><strong>${esc(r.name)}</strong></td><td>${esc(r.ci_fit)}</td><td>${esc(r.transitions)}</td><td class="mono">${esc(r.install)}</td><td>${esc(r.verdict)}</td></tr>`).join("")}</tbody>
            </table>
          </div>
        </div>

        <div class="panel">
          <div class="panel-header"><div><h2 class="panel-title">Transcription Engine Comparison</h2><p class="panel-desc">${esc(ev.transcription.primary)}</p></div></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Engine</th><th>Word Timestamps</th><th>Languages</th><th>Offline</th><th>Verdict</th></tr></thead>
              <tbody>${ev.transcription.candidates.map((r) => `<tr><td><strong>${esc(r.name)}</strong></td><td>${esc(String(r.word_timestamps))}</td><td>${esc(r.languages)}</td><td>${r.offline ? "Yes" : "No"}</td><td>${esc(r.verdict)}</td></tr>`).join("")}</tbody>
            </table>
          </div>
        </div>
      ` : ""}
    `;
  }

  function render() {
    const container = $("#viewContainer");
    switch (state.view) {
      case "dashboard": container.innerHTML = renderDashboard(); break;
      case "wizard": container.innerHTML = renderWizard(); break;
      case "queue": container.innerHTML = renderQueue(); break;
      case "clips": container.innerHTML = renderClips(); break;
      case "cookies": container.innerHTML = renderCookies(); break;
      case "integrations": container.innerHTML = renderIntegrations(); break;
      case "docs": container.innerHTML = renderDocs(); break;
      default: container.innerHTML = renderDashboard();
    }
    bindViewEvents();
  }

  function bindViewEvents() {
    const c = $("#viewContainer");
    c.querySelectorAll("[data-nav]").forEach((el) => el.addEventListener("click", () => navigate(el.dataset.nav)));

    // Logs modal
    c.querySelectorAll("[data-logs]").forEach((el) => el.addEventListener("click", async () => {
      const id = el.dataset.logs;
      try {
        const res = await apiFetch(`/api/jobs/${id}/logs`);
        openModal(`Job Logs — ${id}`, `<pre class="code-box">${esc(res.logs || "No log output yet.")}</pre>`);
      } catch (e) { toast(e.message, "error"); }
    }));

    c.querySelectorAll("[data-retry]").forEach((el) => el.addEventListener("click", async () => {
      try { await apiFetch(`/api/jobs/${el.dataset.retry}/retry`, { method: "POST" }); toast("Job queued for retry", "success"); refreshAll(); } catch (e) { toast(e.message, "error"); }
    }));
    c.querySelectorAll("[data-cancel]").forEach((el) => el.addEventListener("click", async () => {
      try { await apiFetch(`/api/jobs/${el.dataset.cancel}/cancel`, { method: "POST" }); toast("Job cancelled", "info"); refreshAll(); } catch (e) { toast(e.message, "error"); }
    }));
    c.querySelectorAll("[data-delete]").forEach((el) => el.addEventListener("click", async () => {
      try { await apiFetch(`/api/jobs/${el.dataset.delete}`, { method: "DELETE" }); toast("Job removed", "info"); refreshAll(); } catch (e) { toast(e.message, "error"); }
    }));

    // Wizard bindings
    c.querySelectorAll("[data-step]").forEach((el) => el.addEventListener("click", () => {
      state.wizard.step = Number(el.dataset.step); render();
    }));
    $("#btnWizPrev")?.addEventListener("click", () => { state.wizard.step = Math.max(1, state.wizard.step - 1); render(); });
    $("#btnWizNext")?.addEventListener("click", () => { state.wizard.step = Math.min(4, state.wizard.step + 1); render(); });

    $("#wizUrl")?.addEventListener("input", (e) => { state.wizard.url = e.target.value; });
    $("#wizTitle")?.addEventListener("input", (e) => { state.wizard.title = e.target.value; });
    $("#wizAudioLang")?.addEventListener("change", (e) => { state.wizard.common.audio_language = e.target.value; });

    $("#btnInspectSource")?.addEventListener("click", async () => {
      const url = ($("#wizUrl")?.value || "").trim();
      state.wizard.url = url;
      if (!url) { toast("Paste a YouTube, Twitch, or Kick URL first.", "error"); return; }
      if (!state.apiOnline) {
        const plat = url.includes("youtu") ? "youtube" : url.includes("twitch.tv") ? "twitch" : url.includes("kick.com") ? "kick" : "other";
        state.wizard.sourceInfo = { valid: plat !== "other", platform: plat, url, notice: plat === "other" ? "Use YouTube, Twitch, or Kick." : "URL format validated locally. Live metadata requires backend server." };
        render(); return;
      }
      state.wizard.inspecting = true; render();
      try {
        const info = await apiFetch("/api/source/inspect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url }) });
        state.wizard.sourceInfo = info;
        if (info.title && !state.wizard.title) state.wizard.title = info.title;
      } catch (e) { toast(e.message, "error"); }
      state.wizard.inspecting = false; render();
    });

    c.querySelectorAll("[data-niche]").forEach((el) => el.addEventListener("click", () => {
      const n = el.dataset.niche;
      state.wizard.niche = n;
      state.wizard.nicheCfg = { ...state.schema.niches[n].defaults };
      render();
    }));
    $("#nicheStyle")?.addEventListener("change", (e) => { state.wizard.nicheCfg.style = e.target.value; });
    $("#nicheFaceDetector")?.addEventListener("change", (e) => { state.wizard.nicheCfg.face_detector = e.target.value; });
    c.querySelectorAll("[data-ncfg]").forEach((el) => el.addEventListener(el.type === "range" ? "input" : "change", (e) => {
      const k = e.target.dataset.ncfg;
      state.wizard.nicheCfg[k] = e.target.type === "checkbox" ? e.target.checked : (e.target.type === "range" ? Number(e.target.value) : e.target.value);
      if (k === "layout" || e.target.type === "range") render();
    }));
    c.querySelectorAll("[data-ccfg]").forEach((el) => el.addEventListener("change", (e) => {
      const k = e.target.dataset.ccfg;
      state.wizard.common[k] = e.target.type === "checkbox" ? e.target.checked : (e.target.type === "number" ? Number(e.target.value) : e.target.value);
    }));

    $("#btnLaunchLocal")?.addEventListener("click", async () => {
      const payload = getSanitizedPayload();
      if (!payload.url) { toast("Please enter a valid video URL in Step 1.", "error"); state.wizard.step = 1; render(); return; }
      try {
        await apiFetch("/api/jobs", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: payload.url, title: state.wizard.title, niche: payload.niche, config: payload }),
        });
        toast("Job launched successfully!", "success");
        navigate("queue");
        refreshAll();
      } catch (e) { toast(e.message, "error"); }
    });

    $("#btnDispatchGH")?.addEventListener("click", async () => {
      if (!state.gh.repo || !state.gh.token) {
        toast("Configure GitHub repository and token under Integrations first.", "error");
        navigate("integrations");
        return;
      }
      const payload = getSanitizedPayload();
      const extra = ["audio_language", "face_detector", "speech_engine", "cohere_model", "post_encode", "track", "deep", "tighten", "events", "jumpcut_zoom", "focus", "bg"]
        .filter((k) => payload[k] !== undefined && payload[k] !== "")
        .map((k) => `${k}=${payload[k]}`).join(" ");
      const inputs = {
        url: payload.url, mode: payload.mode, niche: payload.niche, style: payload.style,
        num_clips: String(payload.num_clips), clip_len: String(payload.clip_len),
        start_time: payload.start || "", end_time: payload.end || "",
        layout: payload.layout || "auto", facecam: payload.facecam || "auto",
        cam_size: String(payload.cam_size || 25), game_fit: payload.game_fit || "auto",
        captions: Boolean(payload.captions), caption_style: payload.caption_style || "auto",
        hook: Boolean(payload.hook), prompt: payload.prompt || "",
        language: payload.language || "auto", whisper_model: payload.whisper_model || "base",
        quality: payload.quality || "auto", resolution: String(payload.resolution || 1080),
        extra,
      };
      try {
        const res = await fetch(`https://api.github.com/repos/${state.gh.repo}/actions/workflows/clipper.yml/dispatches`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${state.gh.token}`,
            Accept: "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
          },
          body: JSON.stringify({ ref: state.gh.branch || "main", inputs }),
        });
        if (res.status !== 204 && res.status !== 201) throw new Error(`GitHub dispatch failed (HTTP ${res.status})`);
        toast("Dispatched to GitHub Actions!", "success");
      } catch (e) { toast(e.message, "error"); }
    });

    // Cookie manager
    $("#btnUploadCookie")?.addEventListener("click", async () => {
      const f = $("#ckFileInput")?.files?.[0];
      if (!f) { toast("Select a Netscape cookies.txt file first.", "error"); return; }
      const fd = new FormData();
      fd.append("file", f);
      try {
        state.cookies = await apiFetch("/api/cookies/upload", { method: "POST", body: fd });
        toast("Cookies validated and stored with 0600 permissions.", "success");
        render();
      } catch (e) { toast(e.message, "error"); }
    });
    $("#btnSaveCookieSource")?.addEventListener("click", async () => {
      try {
        state.cookies = await apiFetch("/api/cookies/source", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ source: $("#ckSourceSelect").value }),
        });
        toast("Cookie source updated.", "success");
        render();
      } catch (e) { toast(e.message, "error"); }
    });
    $("#btnDeleteCookies")?.addEventListener("click", async () => {
      try {
        state.cookies = await apiFetch("/api/cookies", { method: "DELETE" });
        toast("Stored cookies removed securely.", "info");
        render();
      } catch (e) { toast(e.message, "error"); }
    });

    // Integrations
    $("#btnSaveGH")?.addEventListener("click", () => {
      state.gh.repo = $("#ghRepo").value.trim();
      state.gh.branch = $("#ghBranch").value.trim() || "main";
      state.gh.token = $("#ghToken").value.trim();
      sessionStorage.setItem("cf_gh_repo", state.gh.repo);
      sessionStorage.setItem("cf_gh_branch", state.gh.branch);
      toast("GitHub connection updated (token kept in memory only).", "success");
      render();
    });
  }

  async function init() {
    document.querySelectorAll(".nav-item").forEach((b) => b.addEventListener("click", () => navigate(b.dataset.view)));
    $("#btnQuickNew").addEventListener("click", () => navigate("wizard"));
    $("#btnTopNew").addEventListener("click", () => navigate("wizard"));
    $("#btnRefresh").addEventListener("click", refreshAll);
    $("#mobileMenuBtn").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
    $("#modalCloseBtn").addEventListener("click", closeModal);
    $("#modalBackdrop").addEventListener("click", (e) => { if (e.target.id === "modalBackdrop") closeModal(); });

    try {
      await apiFetch("/api/health");
      state.apiOnline = true;
      $("#runtimeModeText").textContent = "Local Engine Online";
      state.schema = await apiFetch("/api/schema");
      state.wizard.common = { ...state.schema.common_defaults };
      state.wizard.nicheCfg = { ...state.schema.niches.gaming.defaults };
      await refreshAll();
      state.pollTimer = setInterval(() => {
        if (state.jobs.some((j) => j.status === "queued" || j.status === "running")) refreshAll();
      }, 3500);
    } catch {
      state.apiOnline = false;
      $("#runtimeModeText").textContent = "Cloud Mode (GitHub)";
      render();
    }
  }

  init();
})();
