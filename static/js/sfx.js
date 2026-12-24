/* Motor de sonido real de pasar página (Fase 4)
   - Utiliza EXCLUSIVAMENTE el archivo real recortado a 0–1.49s en static/assets/sfx/page-flip.mp3
     (proveniente de Music/freesound_community-rustling-paper-46380.mp3, sin modificar el original).
   - Eliminado por completo el sintetizador procedural anterior.
   - Una sola reproducción por giro (sin bucle), corte estricto <= 1.50s con micro-fade de salida natural,
     cancelación inmediata ante cambios rápidos (cero superposición), control y volumen independientes.
*/
(function () {
  if (window.__NHSfxInit) return;
  window.__NHSfxInit = true;

  const ENABLED_KEY = "nh_sfx_enabled_v4";
  const VOLUME_KEY = "nh_sfx_volume_v4";
  const MAX_DURATION_SEC = 1.5; // Límite estricto de 0 a 1.5 segundos (solo el primer roce de hoja)
  const FADE_OUT_SEC = 0.08;

  let audioCtx = null;
  let externalFiles = {};
  let rawBytesCache = {};
  let decodedBuffers = {};
  let htmlAudioPool = {};
  let activeStopFn = null;
  let playCount = 0;

  function loadBool(key, fallback) {
    try {
      const v = localStorage.getItem(key);
      return v === null ? fallback : v === "1";
    } catch {
      return fallback;
    }
  }

  function loadNum(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      if (raw === null || raw === "") return fallback;
      const v = Number(raw);
      return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : fallback;
    } catch {
      return fallback;
    }
  }

  let enabled = loadBool(ENABLED_KEY, true);
  let volume = loadNum(VOLUME_KEY, 0.58);

  function ensureContext() {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    if (!audioCtx) {
      audioCtx = new Ctx();
    }
    if (audioCtx.state === "suspended") {
      audioCtx.resume().catch(() => {});
    }
    return audioCtx;
  }

  function stopActiveSound() {
    if (typeof activeStopFn === "function") {
      try {
        activeStopFn();
      } catch {}
      activeStopFn = null;
    }
  }

  async function preloadBytes(name, url) {
    if (!url || rawBytesCache[name]) return rawBytesCache[name] || null;
    try {
      const resp = await fetch(url, { credentials: "same-origin" });
      if (!resp.ok) return null;
      const buf = await resp.arrayBuffer();
      rawBytesCache[name] = buf;
      return buf;
    } catch {
      return null;
    }
  }

  async function getDecodedBuffer(name, url) {
    if (decodedBuffers[name]) return decodedBuffers[name];
    const ctx = ensureContext();
    if (!ctx) return null;
    const raw = rawBytesCache[name] || (await preloadBytes(name, url));
    if (!raw) return null;
    try {
      // slice(0) porque decodeAudioData desasocia el ArrayBuffer original
      const decoded = await ctx.decodeAudioData(raw.slice(0));
      decodedBuffers[name] = decoded;
      return decoded;
    } catch {
      return null;
    }
  }

  function playHtmlAudioFallback(name, url) {
    try {
      if (!htmlAudioPool[name]) {
        const clip = new Audio(url);
        clip.loop = false;
        clip.preload = "auto";
        htmlAudioPool[name] = clip;
      }
      const clip = htmlAudioPool[name];
      clip.loop = false;
      clip.volume = Math.min(1, Math.max(0, volume));
      clip.currentTime = 0;

      const cutoffTimer = window.setTimeout(() => {
        try {
          clip.pause();
          clip.currentTime = 0;
        } catch {}
      }, Math.round(MAX_DURATION_SEC * 1000));

      clip.play().catch(() => {
        window.clearTimeout(cutoffTimer);
      });

      activeStopFn = () => {
        window.clearTimeout(cutoffTimer);
        try {
          clip.pause();
          clip.currentTime = 0;
        } catch {}
      };
      playCount += 1;
      return true;
    } catch {
      return false;
    }
  }

  function playRealClip(name) {
    const url = externalFiles[name];
    if (!url || !enabled || volume <= 0.001) return false;

    stopActiveSound();

    const ctx = ensureContext();
    const cachedBuf = decodedBuffers[name];

    if (ctx && cachedBuf) {
      const now = ctx.currentTime + 0.002;
      const playDur = Math.min(MAX_DURATION_SEC, cachedBuf.duration);
      const src = ctx.createBufferSource();
      src.buffer = cachedBuf;
      src.loop = false;

      const gain = ctx.createGain();
      const targetVol = Math.min(1, Math.max(0.0001, volume));
      gain.gain.setValueAtTime(targetVol, now);
      if (playDur > FADE_OUT_SEC + 0.05) {
        gain.gain.setValueAtTime(targetVol, now + playDur - FADE_OUT_SEC);
        gain.gain.linearRampToValueAtTime(0.0001, now + playDur);
      }

      src.connect(gain);
      gain.connect(ctx.destination);
      src.start(now, 0, playDur);

      activeStopFn = () => {
        try {
          gain.gain.cancelScheduledValues(ctx.currentTime);
          gain.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.015);
          window.setTimeout(() => {
            try { src.stop(); } catch {}
            try { gain.disconnect(); } catch {}
          }, 45);
        } catch {}
      };
      playCount += 1;
      return true;
    }

    // Si aún no se había decodificado, decodificar en segundo plano para la siguiente vez y reproducir ya con límite estricto <= 2.0s
    if (ctx && !cachedBuf) {
      getDecodedBuffer(name, url).catch(() => {});
    }
    return playHtmlAudioFallback(name, url);
  }

  function syncControlsUI() {
    const toggle = document.getElementById("sfxToggleBtn");
    const volSlider = document.getElementById("sfxVolume");
    const hasFlip = Boolean(externalFiles["page-flip"]);
    if (toggle) {
      toggle.disabled = !hasFlip;
      toggle.setAttribute("aria-pressed", enabled && hasFlip ? "true" : "false");
      toggle.classList.toggle("is-active", enabled && hasFlip);
      const label = toggle.querySelector("[data-sfx-label]");
      if (label) label.textContent = !hasFlip ? "No disponible" : enabled ? "Activado" : "Silenciado";
    }
    if (volSlider) {
      volSlider.value = String(volume);
      volSlider.disabled = !enabled || !hasFlip;
    }
  }

  async function initSfx() {
    try {
      const resp = await fetch("/api/v1/sfx", { credentials: "same-origin" });
      if (resp.ok) {
        const data = await resp.json();
        if (data.available && data.effects) {
          externalFiles = data.effects;
        }
      }
    } catch {}

    // Precargar bytes del archivo recortado de 2s para arranque instantáneo al pasar hoja
    if (externalFiles["page-flip"]) {
      preloadBytes("page-flip", externalFiles["page-flip"]).then(() => {
        // Decodificar en el primer gesto válido del usuario para respetar políticas de AudioContext
        const warmDecode = () => {
          document.removeEventListener("pointerdown", warmDecode, true);
          document.removeEventListener("keydown", warmDecode, true);
          getDecodedBuffer("page-flip", externalFiles["page-flip"]).catch(() => {});
        };
        document.addEventListener("pointerdown", warmDecode, true);
        document.addEventListener("keydown", warmDecode, true);
      });
    }

    syncControlsUI();

    const toggle = document.getElementById("sfxToggleBtn");
    const volSlider = document.getElementById("sfxVolume");
    const testBtn = document.getElementById("sfxTestBtn");

    if (toggle) {
      toggle.addEventListener("click", () => {
        enabled = !enabled;
        try { localStorage.setItem(ENABLED_KEY, enabled ? "1" : "0"); } catch {}
        if (!enabled) stopActiveSound();
        syncControlsUI();
      });
    }

    if (volSlider) {
      volSlider.addEventListener("input", () => {
        volume = Math.min(1, Math.max(0, Number(volSlider.value)));
        try { localStorage.setItem(VOLUME_KEY, String(volume)); } catch {}
      });
    }

    if (testBtn) {
      testBtn.addEventListener("click", () => {
        if (!enabled) {
          enabled = true;
          try { localStorage.setItem(ENABLED_KEY, "1"); } catch {}
          syncControlsUI();
        }
        playRealClip("page-flip");
      });
    }
  }

  window.NHSfx = {
    isEnabled: () => enabled,
    getVolume: () => volume,
    setEnabled(val) {
      enabled = Boolean(val);
      try { localStorage.setItem(ENABLED_KEY, enabled ? "1" : "0"); } catch {}
      if (!enabled) stopActiveSound();
      syncControlsUI();
    },
    setVolume(val) {
      volume = Math.min(1, Math.max(0, Number(val)));
      try { localStorage.setItem(VOLUME_KEY, String(volume)); } catch {}
      syncControlsUI();
    },
    stop: stopActiveSound,
    sourceUrl: (name = "page-flip") => externalFiles[name] || null,
    maxDurationSec: () => MAX_DURATION_SEC,
    decodedDurationSec: (name = "page-flip") => (decodedBuffers[name] ? decodedBuffers[name].duration : null),
    playCount: () => playCount,
    play(name) {
      if (!enabled) return false;
      return playRealClip(name);
    }
  };

  document.addEventListener("DOMContentLoaded", initSfx);
})();
