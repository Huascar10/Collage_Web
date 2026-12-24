/* Registro de Service Worker y experiencia de instalación PWA */
(function () {
  const DISMISS_KEY = "nh_pwa_install_dismissed";
  let deferredPrompt = null;

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    const banner = document.getElementById("pwaInstallBanner");
    const installBtn = document.getElementById("pwaInstallBtn");
    const dismissBtn = document.getElementById("pwaDismissBtn");

    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      deferredPrompt = event;
      if (banner && localStorage.getItem(DISMISS_KEY) !== "1") {
        banner.hidden = false;
      }
    });

    if (installBtn) {
      installBtn.addEventListener("click", async () => {
        if (!deferredPrompt) return;
        deferredPrompt.prompt();
        const choice = await deferredPrompt.userChoice;
        if (choice && choice.outcome === "accepted" && window.NHToast) {
          window.NHToast("¡Gracias! Nuestra Historia se está instalando en tu dispositivo.");
        }
        deferredPrompt = null;
        if (banner) banner.hidden = true;
      });
    }

    if (dismissBtn && banner) {
      dismissBtn.addEventListener("click", () => {
        banner.hidden = true;
        try {
          localStorage.setItem(DISMISS_KEY, "1");
        } catch {}
      });
    }

    window.addEventListener("appinstalled", () => {
      if (banner) banner.hidden = true;
      deferredPrompt = null;
    });
  });
})();
