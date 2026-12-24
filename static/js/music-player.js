/* Reproductor musical compacto fijo arriba a la izquierda (Fase 3)
   - Estado contraído por defecto: pequeño botón circular con vinilo fijo al viewport (top-left)
   - Al pulsarlo despliega un panel compacto y se cierra al pulsar fuera o con Escape
   - Una sola instancia global de <audio>: continúa sin reiniciarse al pasar de página
   - Respeta estrictamente políticas de autoplay (nunca reproduce sin interacción válida)
*/
(function () {
  if (window.__NHMusicPlayerInit) return;
  window.__NHMusicPlayerInit = true;

  const PREFS_KEY = "nh_album_music_prefs_v3";

  function loadPrefs() {
    try {
      return JSON.parse(localStorage.getItem(PREFS_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function savePrefs(patch) {
    try {
      const next = { ...loadPrefs(), ...patch };
      localStorage.setItem(PREFS_KEY, JSON.stringify(next));
    } catch {}
  }

  function formatTime(seconds) {
    if (!Number.isFinite(seconds) || seconds < 0) return "0:00";
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs < 10 ? "0" : ""}${secs}`;
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const dockEl = document.getElementById("albumPlayer");
    const triggerBtn = document.getElementById("soundDockTrigger");
    const popoverEl = document.getElementById("soundDockPopover");
    const closeBtn = document.getElementById("soundDockClose");
    const musicWrap = document.getElementById("musicControlsWrap");
    const audio = document.getElementById("ambientAudio");
    if (!dockEl || !triggerBtn || !popoverEl || !audio) return;

    const playBtn = document.getElementById("musicToggleBtn");
    const playIcon = playBtn ? playBtn.querySelector("[data-music-play-icon]") : null;
    const pauseIcon = playBtn ? playBtn.querySelector("[data-music-pause-icon]") : null;
    const prevBtn = document.getElementById("musicPrevBtn");
    const nextBtn = document.getElementById("musicNextBtn");
    const muteBtn = document.getElementById("musicMuteBtn");
    const volOnIcon = muteBtn ? muteBtn.querySelector("[data-vol-on]") : null;
    const volOffIcon = muteBtn ? muteBtn.querySelector("[data-vol-off]") : null;
    const volumeInput = document.getElementById("musicVolume");
    const progressInput = document.getElementById("musicProgress");
    const currentTimeEl = document.getElementById("musicCurrentTime");
    const durationEl = document.getElementById("musicDuration");
    const titleEl = document.getElementById("musicTrackLabel");
    const statusEl = document.getElementById("musicStatusLabel");
    const autoInteractChk = document.getElementById("musicAutoInteract");
    const errorEl = document.getElementById("musicErrorMsg");

    // Abrir / cerrar el panel desplegable suavemente
    function setPopoverOpen(open) {
      popoverEl.hidden = !open;
      triggerBtn.setAttribute("aria-expanded", open ? "true" : "false");
      dockEl.classList.toggle("is-open", open);
    }

    setPopoverOpen(false);

    triggerBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      setPopoverOpen(popoverEl.hidden);
    });

    if (closeBtn) {
      closeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        setPopoverOpen(false);
      });
    }

    // Cerrar al pulsar fuera sin interferir con controles internos
    document.addEventListener("click", (e) => {
      if (!popoverEl.hidden && !dockEl.contains(e.target)) {
        setPopoverOpen(false);
      }
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !popoverEl.hidden) {
        setPopoverOpen(false);
        triggerBtn.focus();
      }
    });

    // Consultar pistas reales desde Music/ y static/assets/music/
    let tracks = [];
    try {
      const resp = await fetch("/api/v1/music", { credentials: "same-origin" });
      if (resp.ok) {
        const data = await resp.json();
        if (data.available && Array.isArray(data.tracks)) {
          tracks = data.tracks;
        }
      }
    } catch {
      tracks = [];
    }

    if (tracks.length === 0) {
      if (musicWrap) musicWrap.hidden = true;
      if (statusEl) statusEl.textContent = "Sin pistas cargadas";
      if (titleEl) titleEl.textContent = "Banda sonora pendiente";
      window.NHMusicPlayer = {
        tracks: () => [],
        audio: () => audio,
        isPlaying: () => false,
        isPopoverOpen: () => !popoverEl.hidden
      };
      return;
    }

    if (musicWrap) musicWrap.hidden = false;

    const prefs = loadPrefs();
    let trackIndex = Number.isInteger(prefs.trackIndex) && prefs.trackIndex >= 0 && prefs.trackIndex < tracks.length ? prefs.trackIndex : 0;
    let isSeeking = false;
    let autoOnFirstInteract = Boolean(prefs.autoOnInteract);

    audio.volume = typeof prefs.volume === "number" ? Math.min(1, Math.max(0, prefs.volume)) : 0.45;
    audio.muted = Boolean(prefs.muted);
    audio.loop = tracks.length === 1;

    if (autoInteractChk) {
      autoInteractChk.checked = autoOnFirstInteract;
      autoInteractChk.addEventListener("change", () => {
        autoOnFirstInteract = autoInteractChk.checked;
        savePrefs({ autoOnInteract: autoOnFirstInteract });
      });
    }

    const hasMultiple = tracks.length > 1;
    if (prevBtn) prevBtn.hidden = !hasMultiple;
    if (nextBtn) nextBtn.hidden = !hasMultiple;

    function syncMuteUI() {
      const muted = audio.muted || audio.volume === 0;
      if (volOnIcon) volOnIcon.hidden = muted;
      if (volOffIcon) volOffIcon.hidden = !muted;
      if (muteBtn) muteBtn.setAttribute("aria-pressed", muted ? "true" : "false");
    }

    function syncPlayUI(playing) {
      dockEl.classList.toggle("is-playing", playing);
      if (playIcon) playIcon.hidden = playing;
      if (pauseIcon) pauseIcon.hidden = !playing;
      if (playBtn) {
        playBtn.setAttribute("aria-label", playing ? "Pausar música del álbum" : "Reproducir música del álbum");
        playBtn.setAttribute("aria-pressed", playing ? "true" : "false");
      }
      if (statusEl) {
        statusEl.textContent = playing ? "Sonando" : "En pausa";
      }
      triggerBtn.setAttribute(
        "aria-label",
        playing ? "Música sonando · abrir controles de sonido" : "Abrir controles de música y sonido de páginas"
      );
    }

    function showError(msg) {
      if (!errorEl) return;
      errorEl.textContent = msg || "";
      errorEl.hidden = !msg;
    }

    function loadTrack(idx, autoPlayAfterLoad = false) {
      trackIndex = ((idx % tracks.length) + tracks.length) % tracks.length;
      const track = tracks[trackIndex];
      showError("");
      audio.src = track.url;
      audio.load();
      if (titleEl) {
        titleEl.textContent = track.title;
        titleEl.title = `${track.title} (${track.filename})`;
      }
      if (currentTimeEl) currentTimeEl.textContent = "0:00";
      if (durationEl) durationEl.textContent = "0:00";
      if (progressInput) progressInput.value = "0";
      savePrefs({ trackIndex });
      if (autoPlayAfterLoad) {
        audio.play().catch(() => {
          syncPlayUI(false);
          showError("Pulsa reproducir para iniciar la pista.");
        });
      }
    }

    if (volumeInput) volumeInput.value = String(audio.volume);
    syncMuteUI();
    syncPlayUI(false);
    loadTrack(trackIndex, false);

    // Preferencia opcional del usuario: iniciar música tras su primera interacción válida (respeta autoplay)
    if (autoOnFirstInteract && !prefs.userPaused) {
      const startOnFirstGesture = (e) => {
        if (dockEl.contains(e.target)) return;
        document.removeEventListener("pointerdown", startOnFirstGesture, true);
        document.removeEventListener("keydown", startOnFirstGesture, true);
        if (audio.paused && autoOnFirstInteract && !loadPrefs().userPaused) {
          audio.play().then(() => syncPlayUI(true)).catch(() => {});
        }
      };
      document.addEventListener("pointerdown", startOnFirstGesture, true);
      document.addEventListener("keydown", startOnFirstGesture, true);
    }

    if (playBtn) {
      playBtn.addEventListener("click", async () => {
        showError("");
        if (audio.paused) {
          try {
            await audio.play();
            syncPlayUI(true);
            savePrefs({ userPaused: false });
          } catch {
            syncPlayUI(false);
            showError("No se pudo iniciar la reproducción. Intenta pulsar de nuevo.");
          }
        } else {
          audio.pause();
          syncPlayUI(false);
          savePrefs({ userPaused: true });
        }
      });
    }

    if (prevBtn) {
      prevBtn.addEventListener("click", () => loadTrack(trackIndex - 1, !audio.paused));
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", () => loadTrack(trackIndex + 1, !audio.paused));
    }

    if (muteBtn) {
      muteBtn.addEventListener("click", () => {
        audio.muted = !audio.muted;
        if (!audio.muted && audio.volume === 0) {
          audio.volume = 0.45;
          if (volumeInput) volumeInput.value = "0.45";
        }
        syncMuteUI();
        savePrefs({ muted: audio.muted, volume: audio.volume });
      });
    }

    if (volumeInput) {
      volumeInput.addEventListener("input", () => {
        const val = Number(volumeInput.value);
        audio.volume = Math.min(1, Math.max(0, val));
        if (audio.muted && audio.volume > 0) audio.muted = false;
        syncMuteUI();
        savePrefs({ volume: audio.volume, muted: audio.muted });
      });
    }

    if (progressInput) {
      progressInput.addEventListener("pointerdown", () => { isSeeking = true; });
      progressInput.addEventListener("pointerup", () => { isSeeking = false; });
      progressInput.addEventListener("input", () => {
        if (Number.isFinite(audio.duration) && audio.duration > 0) {
          const previewSec = (Number(progressInput.value) / 100) * audio.duration;
          if (currentTimeEl) currentTimeEl.textContent = formatTime(previewSec);
        }
      });
      progressInput.addEventListener("change", () => {
        if (Number.isFinite(audio.duration) && audio.duration > 0) {
          audio.currentTime = (Number(progressInput.value) / 100) * audio.duration;
        }
        isSeeking = false;
      });
    }

    audio.addEventListener("loadedmetadata", () => {
      if (durationEl) durationEl.textContent = formatTime(audio.duration);
    });

    audio.addEventListener("timeupdate", () => {
      if (isSeeking) return;
      if (currentTimeEl) currentTimeEl.textContent = formatTime(audio.currentTime);
      if (progressInput && Number.isFinite(audio.duration) && audio.duration > 0) {
        progressInput.value = String((audio.currentTime / audio.duration) * 100);
      }
    });

    audio.addEventListener("play", () => syncPlayUI(true));
    audio.addEventListener("pause", () => syncPlayUI(false));

    audio.addEventListener("ended", () => {
      if (tracks.length > 1) {
        loadTrack(trackIndex + 1, true);
      } else {
        syncPlayUI(false);
      }
    });

    audio.addEventListener("error", () => {
      syncPlayUI(false);
      showError("No se pudo cargar el archivo de audio.");
    });

    window.NHMusicPlayer = {
      tracks: () => tracks.slice(),
      audio: () => audio,
      isPlaying: () => !audio.paused,
      isPopoverOpen: () => !popoverEl.hidden,
      setPopoverOpen
    };
  });
})();
