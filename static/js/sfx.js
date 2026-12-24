/* Motor de sonido realista de pasar página de papel (Web Audio API procedural + soporte para archivos reales)
   - Sin tonos electrónicos ni pitidos: 100% ruido rosa/blanco filtrado con envolventes orgánicas en 4 fases
   - Sincronizado con la duración real del giro curvo (1.30s): roce inicial -> levante -> susurro de papel -> asentamiento
   - Volumen y encendido independientes de la música; cancela sonidos previos para evitar superposiciones
*/
(function () {
  if (window.__NHSfxInit) return;
  window.__NHSfxInit = true;

  const ENABLED_KEY = "nh_sfx_enabled_v3";
  const VOLUME_KEY = "nh_sfx_volume_v3";

  let audioCtx = null;
  let noiseBuffer = null;
  let activeStopFn = null;
  let externalFiles = {};
  let externalPool = {};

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
      const v = Number(localStorage.getItem(key));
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
    if (!noiseBuffer && audioCtx) {
      // Construir buffer de ruido rosa orgánico (filtro Paul Kellet) de 1.8 segundos
      const sr = audioCtx.sampleRate;
      const len = Math.floor(sr * 1.8);
      const buf = audioCtx.createBuffer(1, len, sr);
      const out = buf.getChannelData(0);
      let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (let i = 0; i < len; i++) {
        const white = Math.random() * 2 - 1;
        b0 = 0.99886 * b0 + white * 0.0555179;
        b1 = 0.99332 * b1 + white * 0.0750759;
        b2 = 0.96900 * b2 + white * 0.1538520;
        b3 = 0.86650 * b3 + white * 0.3104856;
        b4 = 0.55000 * b4 + white * 0.5329522;
        b5 = -0.7616 * b5 - white * 0.0168980;
        const pink = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.11;
        b6 = white * 0.115926;
        // Mezclar 72% rosa + 28% grano fino para textura fibrosa de papel algodón
        out[i] = Math.max(-1, Math.min(1, pink * 0.72 + white * 0.18));
      }
      noiseBuffer = buf;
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

  function playProceduralPageFlip(durationSec = 1.32) {
    const ctx = ensureContext();
    if (!ctx || !noiseBuffer || volume <= 0.001) return false;
    stopActiveSound();

    const now = ctx.currentTime + 0.005;
    const dur = Math.max(0.7, Math.min(1.8, durationSec));
    const master = ctx.createGain();
    master.gain.setValueAtTime(volume * 0.85, now);
    master.connect(ctx.destination);

    const sources = [];

    function spawnNoise(offset) {
      const src = ctx.createBufferSource();
      src.buffer = noiseBuffer;
      src.loop = true;
      sources.push(src);
      src.start(now, offset % 0.45);
      src.stop(now + dur + 0.08);
      return src;
    }

    // FASE 1: Roce inicial de yema y esquina levantándose (0.00 -> 0.16 * dur)
    const srcLift = spawnNoise(0.02);
    const liftFilter = ctx.createBiquadFilter();
    liftFilter.type = "bandpass";
    liftFilter.Q.setValueAtTime(1.55, now);
    liftFilter.frequency.setValueAtTime(2200, now);
    liftFilter.frequency.exponentialRampToValueAtTime(3600, now + dur * 0.14);

    const liftGain = ctx.createGain();
    liftGain.gain.setValueAtTime(0.0001, now);
    liftGain.gain.exponentialRampToValueAtTime(0.18, now + 0.035);
    liftGain.gain.exponentialRampToValueAtTime(0.0001, now + dur * 0.18);

    srcLift.connect(liftFilter);
    liftFilter.connect(liftGain);
    liftGain.connect(master);

    // FASE 2: Movimiento de aire y curvatura del papel atravesando el centro (0.08 -> 0.84 * dur)
    const srcWhoosh = spawnNoise(0.19);
    const whooshFilter = ctx.createBiquadFilter();
    whooshFilter.type = "bandpass";
    whooshFilter.Q.setValueAtTime(0.8, now);
    whooshFilter.frequency.setValueAtTime(390, now + dur * 0.06);
    whooshFilter.frequency.exponentialRampToValueAtTime(940, now + dur * 0.48);
    whooshFilter.frequency.exponentialRampToValueAtTime(440, now + dur * 0.86);

    const whooshGain = ctx.createGain();
    whooshGain.gain.setValueAtTime(0.0001, now);
    whooshGain.gain.linearRampToValueAtTime(0.06, now + dur * 0.14);
    whooshGain.gain.exponentialRampToValueAtTime(0.28, now + dur * 0.46);
    whooshGain.gain.exponentialRampToValueAtTime(0.09, now + dur * 0.76);
    whooshGain.gain.exponentialRampToValueAtTime(0.0001, now + dur * 0.90);

    srcWhoosh.connect(whooshFilter);
    whooshFilter.connect(whooshGain);
    whooshGain.connect(master);

    // FASE 3: Susurro y crujido ligero de fibra de papel artesanal (0.14 -> 0.82 * dur)
    const srcCrinkle = spawnNoise(0.31);
    const crinkleHp = ctx.createBiquadFilter();
    crinkleHp.type = "bandpass";
    crinkleHp.Q.setValueAtTime(1.2, now);
    crinkleHp.frequency.setValueAtTime(3100, now);
    crinkleHp.frequency.linearRampToValueAtTime(4300, now + dur * 0.5);
    crinkleHp.frequency.linearRampToValueAtTime(2400, now + dur * 0.86);

    const crinkleGain = ctx.createGain();
    crinkleGain.gain.setValueAtTime(0.0001, now);
    // Micro-variaciones orgánicas simulando flexión de papel grueso
    const steps = [
      [0.14, 0.04],
      [0.26, 0.095],
      [0.38, 0.055],
      [0.50, 0.11],
      [0.64, 0.065],
      [0.78, 0.035],
      [0.88, 0.0001]
    ];
    for (const [frac, amp] of steps) {
      crinkleGain.gain.linearRampToValueAtTime(amp, now + dur * frac);
    }

    srcCrinkle.connect(crinkleHp);
    crinkleHp.connect(crinkleGain);
    crinkleGain.connect(master);

    // FASE 4: Asentamiento suave de la hoja sobre la página opuesta (0.74 -> 0.98 * dur)
    const srcSettle = spawnNoise(0.11);
    const settleLp = ctx.createBiquadFilter();
    settleLp.type = "lowpass";
    settleLp.frequency.setValueAtTime(480, now + dur * 0.72);
    settleLp.frequency.exponentialRampToValueAtTime(170, now + dur * 0.98);

    const settleGain = ctx.createGain();
    settleGain.gain.setValueAtTime(0.0001, now + dur * 0.70);
    settleGain.gain.exponentialRampToValueAtTime(0.20, now + dur * 0.83);
    settleGain.gain.exponentialRampToValueAtTime(0.0001, now + dur * 0.99);

    srcSettle.connect(settleLp);
    settleLp.connect(settleGain);
    settleGain.connect(master);

    activeStopFn = () => {
      try {
        master.gain.cancelScheduledValues(ctx.currentTime);
        master.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.02);
        window.setTimeout(() => {
          sources.forEach((s) => {
            try { s.stop(); } catch {}
          });
          try { master.disconnect(); } catch {}
        }, 60);
      } catch {}
    };

    return true;
  }

  function playExternalFile(name) {
    const url = externalFiles[name];
    if (!url || volume <= 0.001) return false;
    stopActiveSound();
    try {
      if (!externalPool[name]) {
        externalPool[name] = new Audio(url);
      }
      const clip = externalPool[name];
      clip.volume = volume;
      clip.currentTime = 0;
      clip.play().catch(() => {});
      activeStopFn = () => {
        try {
          clip.pause();
          clip.currentTime = 0;
        } catch {}
      };
      return true;
    } catch {
      return false;
    }
  }

  function syncControlsUI() {
    const toggle = document.getElementById("sfxToggleBtn");
    const volSlider = document.getElementById("sfxVolume");
    if (toggle) {
      toggle.setAttribute("aria-pressed", enabled ? "true" : "false");
      toggle.classList.toggle("is-active", enabled);
      const label = toggle.querySelector("[data-sfx-label]");
      if (label) label.textContent = enabled ? "Activado" : "Silenciado";
    }
    if (volSlider) {
      volSlider.value = String(volume);
      volSlider.disabled = !enabled;
    }
  }

  async function initSfx() {
    // Comprobar si existen archivos reales opcionales en static/assets/sfx/
    try {
      const resp = await fetch("/api/v1/sfx", { credentials: "same-origin" });
      if (resp.ok) {
        const data = await resp.json();
        if (data.available && data.effects) {
          externalFiles = data.effects;
        }
      }
    } catch {}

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
        window.NHSfx.play("page-flip", 1.25);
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
    play(name, durationSec = 1.32) {
      if (!enabled) return false;
      if (externalFiles[name]) {
        return playExternalFile(name);
      }
      if (name === "page-flip") {
        return playProceduralPageFlip(durationSec);
      }
      return false;
    }
  };

  document.addEventListener("DOMContentLoaded", initSfx);
})();
