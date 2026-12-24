/* Visor Lightbox para Galería y Detalle de Recuerdo (teclado + gestos táctiles) */
(function () {
  document.addEventListener("DOMContentLoaded", () => {
    const modal = document.getElementById("lightboxModal");
    if (!modal) return;

    const imgEl = document.getElementById("lightboxImg");
    const titleEl = document.getElementById("lightboxTitle");
    const metaEl = document.getElementById("lightboxMeta");
    const captionEl = document.getElementById("lightboxCaption");
    const linkEl = document.getElementById("lightboxMemoryLink");
    const prevBtn = document.getElementById("lightboxPrev");
    const nextBtn = document.getElementById("lightboxNext");

    let items = [];
    let currentIndex = 0;
    let touchStartX = 0;

    function renderSlide() {
      const item = items[currentIndex];
      if (!item) return;
      imgEl.src = item.dataset.fullSrc || item.getAttribute("src") || "";
      imgEl.alt = item.dataset.caption || item.dataset.title || "Fotografía";
      titleEl.textContent = item.dataset.title || "Fotografía";
      metaEl.textContent = `${item.dataset.meta || ""} (${currentIndex + 1} / ${items.length})`;
      captionEl.textContent = item.dataset.caption || "";
      if (item.dataset.memoryUrl) {
        linkEl.href = item.dataset.memoryUrl;
        linkEl.hidden = false;
      } else {
        linkEl.hidden = true;
      }
      const single = items.length <= 1;
      prevBtn.hidden = single;
      nextBtn.hidden = single;
    }

    function openAt(groupItems, index) {
      items = groupItems;
      currentIndex = index;
      renderSlide();
      modal.hidden = false;
      if (window.NHSfx) window.NHSfx.play("camera-shutter");
    }

    function step(delta) {
      if (items.length <= 1) return;
      currentIndex = (currentIndex + delta + items.length) % items.length;
      renderSlide();
    }

    document.addEventListener("click", (e) => {
      const target = e.target.closest("[data-lightbox-item]");
      if (!target) return;
      const group = target.closest("[data-lightbox-group]") || document;
      const groupItems = Array.from(group.querySelectorAll("[data-lightbox-item]"));
      const idx = groupItems.indexOf(target);
      openAt(groupItems, Math.max(0, idx));
    });

    if (prevBtn) prevBtn.addEventListener("click", () => step(-1));
    if (nextBtn) nextBtn.addEventListener("click", () => step(1));

    document.addEventListener("keydown", (e) => {
      if (modal.hidden) return;
      if (e.key === "ArrowLeft") step(-1);
      if (e.key === "ArrowRight") step(1);
    });

    modal.addEventListener("touchstart", (e) => {
      touchStartX = e.changedTouches[0].screenX;
    }, { passive: true });

    modal.addEventListener("touchend", (e) => {
      const diff = e.changedTouches[0].screenX - touchStartX;
      if (Math.abs(diff) > 45) {
        step(diff > 0 ? -1 : 1);
      }
    }, { passive: true });
  });
})();
