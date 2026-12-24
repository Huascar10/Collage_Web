/* Reproductor de música ambiental (solo pistas reales; respeta políticas de autoplay del navegador) */
(function () {
  const STORAGE_KEY = "nh_music_prefs";

  function loadPrefs() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function savePrefs(prefs) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
    } catch {}
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const mount = document.getElementById("ambientMusicMount");
    if (!mount || mount.dataset.hasTracks !== "true") return;

    const audio = document.getElementById("ambientAudio");
    const toggleBtn = document.getElementById("musicToggleBtn");
    const muteBtn = document.getElementById("musicMuteBtn");
    const volumeInput = document.getElementById("musicVolume");
    const trackLabel = document.getElementById("musicTrackLabel");
    if (!audio || !toggleBtn) return;

    let tracks = [];
    try {
      const resp = await fetch("/api/v1/music");
      const data = await resp.json();
      if (!data.available || !Array.isArray(data.tracks) || data.tracks.length === 0) {
        return;
      }
      tracks = data.tracks;
    } catch {
      return;
    }

    const prefs = loadPrefs();
    let trackIndex = Number.isInteger(prefs.trackIndex) && prefs.trackIndex < tracks.length ? prefs.trackIndex : 0;
    audio.volume = typeof prefs.volume === "number" ? prefs.volume : 0.45;
    audio.muted = Boolean(prefs.muted);
    if (volumeInput) volumeInput.value = String(audio.volume);

    function setPlayingIcons(isPlaying) {
      const playIcon = toggleBtn.querySelector("[data-music-play-icon]");
      const pauseIcon = toggleBtn.querySelector("[data-music-pause-icon]");
      if (playIcon) playIcon.hidden = isPlaying;
      if (pauseIcon) pauseIcon.hidden = !isPlaying;
    }

    function loadTrack(idx) {
      trackIndex = idx % tracks.length;
      const track = tracks[trackIndex];
      audio.src = track.url;
      if (trackLabel) trackLabel.textContent = track.title;
      savePrefs({ ...loadPrefs(), trackIndex });
    }

    loadTrack(trackIndex);

    toggleBtn.addEventListener("click", async () => {
      if (audio.paused) {
        try {
          await audio.play();
          setPlayingIcons(true);
        } catch {
          if (window.NHToast) window.NHToast("Pulsa de nuevo para iniciar la música ambiental.");
        }
      } else {
        audio.pause();
        setPlayingIcons(false);
      }
    });

    if (muteBtn) {
      muteBtn.addEventListener("click", () => {
        audio.muted = !audio.muted;
        muteBtn.style.opacity = audio.muted ? "0.5" : "1";
        savePrefs({ ...loadPrefs(), muted: audio.muted });
      });
    }

    if (volumeInput) {
      volumeInput.addEventListener("input", () => {
        audio.volume = Number(volumeInput.value);
        if (audio.muted && audio.volume > 0) audio.muted = false;
        savePrefs({ ...loadPrefs(), volume: audio.volume, muted: audio.muted });
      });
    }

    audio.addEventListener("ended", async () => {
      loadTrack(trackIndex + 1);
      try {
        await audio.play();
      } catch {
        setPlayingIcons(false);
      }
    });
  });
})();
