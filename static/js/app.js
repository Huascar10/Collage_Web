/* Interacciones globales de Nuestra Historia: menú móvil, modales, compartir/QR, favoritos y toasts */
(function () {
  function csrfToken() {
    const el = document.querySelector('meta[name="csrf-token"]');
    return el ? el.getAttribute("content") : "";
  }

  window.NHToast = function showToast(message) {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    container.appendChild(toast);
    window.setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 220ms ease";
      window.setTimeout(() => toast.remove(), 240);
    }, 3200);
  };

  async function copyToClipboard(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }

  document.addEventListener("DOMContentLoaded", () => {
    // 1. Menú móvil desplegable
    const drawer = document.getElementById("mobileDrawer");
    const openDrawerBtn = document.getElementById("openMobileDrawer");
    const closeDrawerBtn = document.getElementById("closeMobileDrawer");

    function setDrawer(open) {
      if (!drawer) return;
      drawer.hidden = !open;
      if (openDrawerBtn) openDrawerBtn.setAttribute("aria-expanded", open ? "true" : "false");
    }

    if (openDrawerBtn) openDrawerBtn.addEventListener("click", () => setDrawer(true));
    if (closeDrawerBtn) closeDrawerBtn.addEventListener("click", () => setDrawer(false));
    if (drawer) {
      drawer.addEventListener("click", (e) => {
        if (e.target === drawer) setDrawer(false);
      });
    }

    // 2. Cierre de alertas flash
    document.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-dismiss-alert]");
      if (btn) {
        const alertBox = btn.closest(".alert");
        if (alertBox) alertBox.remove();
      }
    });

    // 3. Cierre genérico de modales
    document.addEventListener("click", (e) => {
      if (e.target.closest("[data-modal-close]")) {
        const backdrop = e.target.closest(".modal-backdrop");
        if (backdrop) backdrop.hidden = true;
      } else if (e.target.classList.contains("modal-backdrop")) {
        e.target.hidden = true;
      }
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        document.querySelectorAll(".modal-backdrop:not([hidden])").forEach((m) => (m.hidden = true));
        setDrawer(false);
      }
    });

    // 4. Modal de Compartir y QR
    const shareModal = document.getElementById("shareModal");
    const shareUrlInput = document.getElementById("shareUrlInput");
    const shareQrImg = document.getElementById("shareQrImg");
    const downloadQrBtn = document.getElementById("downloadQrBtn");
    const copyShareLinkBtn = document.getElementById("copyShareLinkBtn");
    const webShareBtn = document.getElementById("webShareBtn");
    const whatsappShareBtn = document.getElementById("whatsappShareBtn");

    function getCurrentOgMeta() {
      const ogTitleEl = document.querySelector('meta[property="og:title"]');
      const ogDescEl = document.querySelector('meta[property="og:description"]');
      return {
        title: (ogTitleEl && ogTitleEl.getAttribute("content")) || document.title || "Nuestra Historia",
        description:
          (ogDescEl && ogDescEl.getAttribute("content")) ||
          "Tres personas, cientos de recuerdos y una historia que sigue creciendo."
      };
    }

    document.addEventListener("click", (e) => {
      const trigger = e.target.closest("[data-open-share]");
      if (!trigger || !shareModal) return;
      const path = trigger.getAttribute("data-share-path") || "/";
      const fullUrl = new URL(path, window.location.origin).href;
      const qrEndpoint = `/api/v1/qr.svg?path=${encodeURIComponent(path)}`;
      const meta = getCurrentOgMeta();

      if (shareUrlInput) shareUrlInput.value = fullUrl;
      if (shareQrImg) shareQrImg.src = qrEndpoint;
      if (downloadQrBtn) downloadQrBtn.href = qrEndpoint;
      if (whatsappShareBtn) {
        const waText = `${meta.title} — ${meta.description}\n${fullUrl}`;
        whatsappShareBtn.href = `https://wa.me/?text=${encodeURIComponent(waText)}`;
      }
      if (webShareBtn) webShareBtn.hidden = !navigator.share;
      shareModal.hidden = false;
    });

    if (copyShareLinkBtn && shareUrlInput) {
      copyShareLinkBtn.addEventListener("click", async () => {
        try {
          await copyToClipboard(shareUrlInput.value);
          window.NHToast("Enlace copiado al portapapeles.");
        } catch {
          window.NHToast("No se pudo copiar automáticamente.");
        }
      });
    }

    if (webShareBtn && shareUrlInput) {
      webShareBtn.addEventListener("click", async () => {
        if (!navigator.share) return;
        const meta = getCurrentOgMeta();
        try {
          await navigator.share({
            title: meta.title,
            text: meta.description,
            url: shareUrlInput.value
          });
        } catch {}
      });
    }

    // Botones de copiar y compartir directo en /compartir
    document.addEventListener("click", async (e) => {
      const copyBtn = e.target.closest("[data-copy-target]");
      if (copyBtn) {
        const target = document.querySelector(copyBtn.getAttribute("data-copy-target"));
        if (target) {
          await copyToClipboard(target.value);
          window.NHToast("Enlace copiado al portapapeles.");
        }
        return;
      }
      const nativeBtn = e.target.closest("[data-native-share]");
      if (nativeBtn) {
        const url = nativeBtn.getAttribute("data-share-url") || window.location.href;
        const title = nativeBtn.getAttribute("data-share-title") || getCurrentOgMeta().title;
        const text = nativeBtn.getAttribute("data-share-text") || getCurrentOgMeta().description;
        if (navigator.share) {
          try {
            await navigator.share({ title, text, url });
          } catch {}
        } else {
          await copyToClipboard(url);
          window.NHToast("Tu navegador no usa compartir nativo; copiamos el enlace por ti.");
        }
      }
    });

    // 5. Confirmación elegante para eliminaciones
    const confirmModal = document.getElementById("confirmModal");
    const confirmText = document.getElementById("confirmModalText");
    const confirmAccept = document.getElementById("confirmModalAccept");
    let pendingForm = null;

    document.addEventListener("submit", (e) => {
      const form = e.target;
      if (!(form instanceof HTMLFormElement)) return;
      const msg = form.getAttribute("data-confirm");
      if (!msg || form.dataset.confirmed === "true") return;
      e.preventDefault();
      if (!confirmModal || !confirmText || !confirmAccept) {
        if (window.confirm(msg)) {
          form.dataset.confirmed = "true";
          form.submit();
        }
        return;
      }
      pendingForm = form;
      confirmText.textContent = msg;
      confirmModal.hidden = false;
    });

    if (confirmAccept) {
      confirmAccept.addEventListener("click", () => {
        if (pendingForm) {
          pendingForm.dataset.confirmed = "true";
          const target = pendingForm;
          pendingForm = null;
          if (confirmModal) confirmModal.hidden = true;
          target.submit();
        }
      });
    }

    // 6. Toggle asíncrono de favoritos (personales y compartidos)
    document.addEventListener("click", async (e) => {
      const favBtn = e.target.closest("[data-fav-toggle]");
      if (!favBtn) return;
      const memoryId = favBtn.getAttribute("data-memory-id");
      const scope = favBtn.getAttribute("data-scope") || "personal";
      favBtn.disabled = true;

      try {
        const resp = await fetch(`/api/v1/memories/${memoryId}/favorite`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken(),
            "X-Requested-With": "XMLHttpRequest"
          },
          credentials: "same-origin",
          body: JSON.stringify({ scope })
        });
        const data = await resp.json();
        if (!resp.ok) {
          window.NHToast(data.error || "No se pudo actualizar favorito.");
          return;
        }
        const active = Boolean(data.favorited);
        favBtn.classList.toggle("is-active", active);
        favBtn.setAttribute("aria-pressed", active ? "true" : "false");
        const svg = favBtn.querySelector("svg");
        if (svg) svg.classList.toggle("icon-filled", active);
        window.NHToast(
          active
            ? scope === "shared"
              ? "Añadido a favoritos compartidos del grupo."
              : "Guardado en tus favoritos personales."
            : "Quitado de favoritos."
        );
      } catch {
        window.NHToast("Necesitas conexión para actualizar favoritos.");
      } finally {
        favBtn.disabled = false;
      }
    });
  });
})();
