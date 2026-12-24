/* Motor de navegación 3D Page-Curl Anclado al Lomo (Fase 4) + Ambientación dinámica estable
   - Geometría corregida: anclaje absoluto al bloque de papel (#bookPaperBlock) y eje vertical del lomo (SIN rotateZ)
   - 12 franjas articuladas de ancho no uniforme: zona fina de bisagra pegada al lomo + curvatura orgánica exterior
   - Sombreado C0 continuo armonizado con la depresión del lomo en reposo (cero separación, cero bandas)
   - Sincronizado con el sonido real recortado de 0 a 2s (static/assets/sfx/page-flip.mp3)
   - Mantiene estables las fotografías ambientales de fondo y la música continua
*/
(function () {
  if (window.__NHBookNavInit) return;
  window.__NHBookNavInit = true;

  const CHAPTERS = [
    { path: "/", label: "Portada", view: "cover", leftPage: null, rightPage: 1 },
    { path: "/recuerdos", label: "Recuerdos", view: "spread", leftPage: 2, rightPage: 3 },
    { path: "/historia", label: "Nuestra historia", view: "spread", leftPage: 4, rightPage: 5 },
    { path: "/galeria", label: "Galería", view: "spread", leftPage: 6, rightPage: 7 },
    { path: "/favoritos", label: "Favoritos", view: "spread", leftPage: 8, rightPage: 9 },
    { path: "/sorprendeme", label: "Sorpréndeme", view: "spread", leftPage: 10, rightPage: 11 },
    { path: "/compartir", label: "Compartir y QR", view: "spread", leftPage: 12, rightPage: 13 }
  ];

  // 12 franjas no uniformes (suma exacta = 1.000): segmentos finos junto al lomo para bisagra realista sin desprendimiento
  const STRIP_FRACS = [0.035, 0.045, 0.06, 0.08, 0.095, 0.11, 0.115, 0.115, 0.11, 0.095, 0.075, 0.065];
  const STRIP_COUNT = STRIP_FRACS.length;
  const STRIP_OVERLAP_PX = 1.05;
  const FLIP_DURATION_MS = 1360; // 1.36s: inercia natural armonizada con el roce de papel real (0–2s)

  // Posiciones acumuladas normalizadas (0 en el lomo -> 1 en el canto exterior)
  const STRIP_EDGES = [0];
  for (let i = 0; i < STRIP_COUNT; i++) {
    STRIP_EDGES.push(STRIP_EDGES[i] + STRIP_FRACS[i]);
  }
  STRIP_EDGES[STRIP_COUNT] = 1;

  let isFlipping = false;
  let activeProgress = 0;
  let activeMode = "idle";
  let currentPath = normalizePath(window.location.pathname);

  function normalizePath(p) {
    if (!p) return "/";
    return p.length > 1 && p.endsWith("/") ? p.slice(0, -1) : p;
  }

  function isDoublePageViewport() {
    return window.innerWidth >= 920;
  }

  function chapterIndexFor(pathname) {
    const clean = normalizePath(pathname);
    const exact = CHAPTERS.findIndex((c) => c.path === clean);
    if (exact !== -1) return exact;
    if (clean.startsWith("/recuerdos/")) return 1.5;
    if (clean.startsWith("/mi-cuenta") || clean.startsWith("/iniciar-sesion")) return 7.5;
    if (clean.startsWith("/admin")) return 8.5;
    return -1;
  }

  function reducedMotionEnabled() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function sanitizeSliceHtml(html) {
    const tpl = document.createElement("template");
    tpl.innerHTML = html;
    tpl.content.querySelectorAll("script, audio, video, iframe").forEach((el) => el.remove());
    tpl.content.querySelectorAll("*").forEach((el) => {
      el.removeAttribute("id");
      el.removeAttribute("name");
      el.removeAttribute("for");
      el.removeAttribute("autofocus");
      if (el.tabIndex >= 0) el.setAttribute("tabindex", "-1");
    });
    return tpl.innerHTML;
  }

  function buildEndpaperHtml(subtitle = "Tres personas, cientos de recuerdos") {
    return `
      <div class="book-endpaper-art">
        <img src="/static/assets/branding/logo-symbol.png" alt="" class="book-endpaper-art__logo">
        <p class="book-endpaper-art__title">Nuestra Historia</p>
        <p class="book-endpaper-art__note">${subtitle}</p>
      </div>
    `;
  }

  function extractSpreadParts(rootEl) {
    if (!rootEl) return { hasSpread: false, leftHtml: "", rightHtml: "", fullHtml: "" };
    const leftEl = rootEl.querySelector("[data-book-left]");
    const rightEl = rootEl.querySelector("[data-book-right]");
    if (leftEl && rightEl) {
      return {
        hasSpread: true,
        leftHtml: sanitizeSliceHtml(leftEl.outerHTML),
        rightHtml: sanitizeSliceHtml(rightEl.outerHTML),
        fullHtml: sanitizeSliceHtml(rootEl.innerHTML)
      };
    }
    const clean = sanitizeSliceHtml(rootEl.innerHTML);
    return {
      hasSpread: false,
      leftHtml: buildEndpaperHtml("Nuestro álbum artesanal"),
      rightHtml: `<div class="book-half book-half--right">${clean}</div>`,
      fullHtml: clean
    };
  }

  function shouldInterceptLink(anchor, event) {
    if (!anchor || !anchor.href) return false;
    if (event && (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)) {
      return false;
    }
    if (anchor.hasAttribute("download") || anchor.hasAttribute("data-no-flip")) return false;
    const target = anchor.getAttribute("target");
    if (target && target !== "_self") return false;

    let url;
    try {
      url = new URL(anchor.href, window.location.origin);
    } catch {
      return false;
    }
    if (url.origin !== window.location.origin) return false;
    if (
      url.pathname.startsWith("/media/") ||
      url.pathname.startsWith("/api/") ||
      url.pathname.startsWith("/static/") ||
      url.pathname.startsWith("/og/") ||
      url.pathname === "/robots.txt"
    ) {
      return false;
    }
    if (normalizePath(url.pathname) === normalizePath(window.location.pathname) && url.search === window.location.search && url.hash) {
      return false;
    }
    return true;
  }

  function updateNavActiveStates(pathname) {
    const clean = normalizePath(pathname);
    document.querySelectorAll(".desktop-nav .nav-link, .mobile-bottom-nav .mobile-tab, .drawer-nav .drawer-link").forEach((el) => {
      if (!(el instanceof HTMLAnchorElement)) return;
      const linkPath = normalizePath(new URL(el.href, window.location.origin).pathname);
      let active = linkPath === clean;
      if (linkPath === "/recuerdos" && clean.startsWith("/recuerdos")) active = true;
      if (linkPath === "/admin" && clean.startsWith("/admin")) active = true;
      el.classList.toggle("is-active", active);
    });

    document.querySelectorAll("header [data-open-share]").forEach((btn) => {
      btn.setAttribute("data-share-path", pathname);
    });

    const drawer = document.getElementById("mobileDrawer");
    const openBtn = document.getElementById("openMobileDrawer");
    if (drawer && !drawer.hidden) {
      drawer.hidden = true;
      if (openBtn) openBtn.setAttribute("aria-expanded", "false");
    }
  }

  function updateFolioBar(pathname) {
    const folioLabel = document.getElementById("bookFolioLabel");
    const prevLink = document.getElementById("bookPrevPage");
    const nextLink = document.getElementById("bookNextPage");
    if (!folioLabel || !prevLink || !nextLink) return;

    const clean = normalizePath(pathname);
    const idx = CHAPTERS.findIndex((c) => c.path === clean);
    if (idx === -1) {
      const label = clean.startsWith("/recuerdos/")
        ? "Páginas interiores · Recuerdo"
        : clean.startsWith("/admin")
        ? "Cuaderno de administración"
        : clean.startsWith("/mi-cuenta")
        ? "Mi cuenta en el álbum"
        : "Nuestra Historia";
      folioLabel.textContent = label;
      prevLink.href = "/recuerdos";
      prevLink.querySelector("span").textContent = "Volver al muro";
      prevLink.hidden = false;
      nextLink.href = "/historia";
      nextLink.querySelector("span").textContent = "Nuestra historia";
      nextLink.hidden = false;
      return;
    }

    const chapter = CHAPTERS[idx];
    if (chapter.view === "cover") {
      folioLabel.textContent = `Portada · ${chapter.label}`;
    } else {
      folioLabel.textContent = `Páginas ${chapter.leftPage}–${chapter.rightPage} · ${chapter.label}`;
    }

    if (idx > 0) {
      const prev = CHAPTERS[idx - 1];
      prevLink.href = prev.path;
      prevLink.querySelector("span").textContent = prev.label;
      prevLink.hidden = false;
    } else {
      prevLink.hidden = true;
    }

    if (idx < CHAPTERS.length - 1) {
      const next = CHAPTERS[idx + 1];
      nextLink.href = next.path;
      nextLink.querySelector("span").textContent = next.label;
      nextLink.hidden = false;
    } else {
      nextLink.hidden = true;
    }
  }

  function applyParsedHeadAndMeta(doc) {
    if (doc.title) document.title = doc.title;
    const newCsrf = doc.querySelector('meta[name="csrf-token"]');
    const curCsrf = document.querySelector('meta[name="csrf-token"]');
    if (newCsrf && curCsrf) {
      curCsrf.setAttribute("content", newCsrf.getAttribute("content") || "");
    }

    // Sincronizar metadatos Open Graph, Twitter Card, descripción y URL canónica al pasar de página
    const syncMeta = (selector) => {
      const incoming = doc.querySelector(selector);
      const current = document.querySelector(selector);
      if (incoming && current) {
        current.setAttribute("content", incoming.getAttribute("content") || "");
      }
    };
    [
      'meta[name="description"]',
      'meta[property="og:type"]',
      'meta[property="og:title"]',
      'meta[property="og:description"]',
      'meta[property="og:url"]',
      'meta[property="og:image"]',
      'meta[property="og:image:url"]',
      'meta[property="og:image:alt"]',
      'meta[name="twitter:url"]',
      'meta[name="twitter:title"]',
      'meta[name="twitter:description"]',
      'meta[name="twitter:image"]',
      'meta[name="twitter:image:alt"]'
    ].forEach(syncMeta);

    const newCanonical = doc.querySelector('link[rel="canonical"]');
    const curCanonical = document.querySelector('link[rel="canonical"]');
    if (newCanonical && curCanonical) {
      curCanonical.setAttribute("href", newCanonical.getAttribute("href") || "");
    }

    if (doc.body) {
      if (doc.body.dataset.authenticated) {
        document.body.dataset.authenticated = doc.body.dataset.authenticated;
      }
      document.body.dataset.bookView = doc.body.dataset.bookView || "spread";
    }
  }

  /* Actualización estable de las fotografías ambientales (solo si cambia el conjunto publicado) */
  async function refreshAmbientPhotos() {
    const layer = document.getElementById("ambientPhotosLayer");
    if (!layer) return;
    try {
      const resp = await fetch("/api/v1/ambient-photos", { credentials: "same-origin" });
      if (!resp.ok) return;
      const data = await resp.json();
      const items = Array.isArray(data.items) ? data.items : [];
      const currentIds = Array.from(layer.querySelectorAll("[data-ambient-photo-id]")).map((el) => Number(el.dataset.ambientPhotoId));
      const nextIds = items.map((it) => Number(it.id));
      if (currentIds.length === nextIds.length && currentIds.every((id, idx) => id === nextIds[idx])) {
        return; // Sin cambios -> mantener estabilidad visual absoluta
      }
      layer.innerHTML = "";
      items.forEach((photo, idx) => {
        const fig = document.createElement("figure");
        fig.className = `ambient-polaroid ambient-polaroid--${idx + 1}`;
        fig.dataset.ambientPhotoId = String(photo.id);

        const tape = document.createElement("span");
        tape.className = "ambient-polaroid__tape";
        tape.setAttribute("aria-hidden", "true");

        const win = document.createElement("div");
        win.className = "ambient-polaroid__window";

        const img = document.createElement("img");
        img.src = photo.thumb_url;
        img.alt = "";
        img.loading = "lazy";
        img.decoding = "async";

        win.appendChild(img);
        fig.appendChild(tape);
        fig.appendChild(win);
        layer.appendChild(fig);
      });
    } catch {}
  }

  window.NHRefreshAmbientPhotos = refreshAmbientPhotos;

  function runPageHooks() {
    if (typeof window.NHInitMemoryForm === "function") {
      window.NHInitMemoryForm();
    }
    if (window.NHSyncManager && typeof window.NHSyncManager.renderPendingUI === "function") {
      window.NHSyncManager.renderPendingUI();
    }
  }

  /* ==========================================================================
     CINEMÁTICA ANCLADA AL LOMO (12 FRANJAS NO UNIFORMES)
     - Franjas 0..2 junto al lomo: permanecen articuladas en la depresión central sin despegarse
     - Franjas 3..11 hacia el canto exterior: desarrollan una curva flexible continua de papel real
     ========================================================================== */
  function computeStripWorldAngles(progress) {
    const p = Math.min(1, Math.max(0, progress));
    // Avance orgánico con arranque suave, paso fluido sobre el lomo y aterrizaje amortiguado
    const baseDeg = 180 * Math.pow(Math.sin(p * Math.PI * 0.5), 1.82);

    // Onda 1: despegue anticipado del canto exterior mientras el lomo permanece sujeto
    const liftWindow = p < 0.46 ? Math.pow(Math.sin((p / 0.46) * Math.PI), 1.18) : 0;
    // Onda 2: arco aerodinámico y desenrollado progresivo al posarse en el lado opuesto
    const dragWindow = p > 0.16 ? Math.pow(Math.sin(((p - 0.16) / 0.84) * Math.PI), 1.35) : 0;

    // Retardo suave de la raíz pegada al lomo durante el inicio para que el borde interior gire en bisagra real
    const spineRootLead = 180 * Math.pow(Math.sin(p * Math.PI * 0.5), 2.05);

    const worldAngles = new Array(STRIP_COUNT);
    for (let i = 0; i < STRIP_COUNT; i++) {
      // Centro normalizado de cada franja no uniforme (0 = lomo exacto, 1 = borde exterior)
      const u = (STRIP_EDGES[i] + STRIP_EDGES[i + 1]) * 0.5;
      // Mezcla suave entre el pivote sujeto del lomo y el cuerpo flexible de la hoja
      const bodyBlend = Math.min(1, Math.pow(u / 0.22, 1.15));
      const carrier = spineRootLead * (1 - bodyBlend) + baseDeg * bodyBlend;

      const lift = 42 * Math.pow(u, 1.65) * liftWindow;
      const drag = 54 * Math.pow(u, 1.25) * dragWindow;
      const raw = carrier + lift - drag;
      worldAngles[i] = Math.min(180, Math.max(0, raw));
    }
    return worldAngles;
  }

  /* Iluminación C0 continua por arista combinando ángulo 3D + sombra natural del valle del lomo */
  function shadeAtBoundary(angleDeg, uNorm, isFrontFace) {
    const rad = (angleDeg * Math.PI) / 180;
    const sinA = Math.sin(rad);
    // Sombra cálida de profundidad en la zona pegada al lomo (armoniza con .book-half en reposo)
    const spineValleyDark = Math.pow(Math.max(0, 1 - uNorm), 3.2) * 0.22;
    const tiltDark = sinA * (isFrontFace ? 0.26 : 0.30);

    // Brillo suave de luz cenital sobre la cresta curva de papel crema
    const specCenter = isFrontFace ? 48 : 132;
    const specDist = Math.abs(angleDeg - specCenter) / 42;
    const gloss = specDist < 1 ? Math.pow(1 - specDist, 2) * 0.14 * Math.min(1, uNorm * 3.5) : 0;

    const net = spineValleyDark + tiltDark - gloss;
    if (net >= 0) {
      return `rgba(82, 54, 30, ${Math.min(0.40, net).toFixed(3)})`;
    }
    return `rgba(255, 252, 239, ${Math.min(0.18, -net).toFixed(3)})`;
  }

  function buildArticulatedMesh(options) {
    const {
      blockWidth,
      blockLeft,
      blockTop,
      leafHeight,
      leafWidth,
      anchorLeft,
      direction, // +1: derecha->izquierda, -1: izquierda->derecha
      frontHtml,
      backHtml,
      underPaneSide, // "left" | "right" | null
      underPaneHtml,
      revealSide, // "left" | "right" | "full"
      showSpineContact // true en modo doble página
    } = options;

    const overlay = document.createElement("div");
    overlay.className = "curl-overlay";
    overlay.setAttribute("aria-hidden", "true");
    overlay.setAttribute("inert", "");
    overlay.style.left = `${blockLeft}px`;
    overlay.style.top = `${blockTop}px`;
    overlay.style.width = `${blockWidth}px`;
    overlay.style.height = `${leafHeight}px`;

    // 1. Panel estacionario opuesto
    if (underPaneSide && underPaneHtml) {
      const underPane = document.createElement("div");
      underPane.className = `curl-under-pane curl-under-pane--${underPaneSide}`;
      underPane.innerHTML = underPaneHtml;
      overlay.appendChild(underPane);
    }

    // 2. Sombra sobre la página descubierta
    const revealShadow = document.createElement("div");
    revealShadow.className = `curl-shadow-reveal curl-shadow-reveal--${revealSide}`;
    overlay.appendChild(revealShadow);

    // 3. Sombra móvil sobre la página donde se asienta la hoja
    let landShadow = null;
    if (underPaneSide) {
      landShadow = document.createElement("div");
      landShadow.className = `curl-shadow-land curl-shadow-land--${underPaneSide}`;
      overlay.appendChild(landShadow);
    }

    // 4. Sombra continua de contacto en el lomo central (evita sensación de hoja flotante)
    if (showSpineContact) {
      const spineContact = document.createElement("div");
      spineContact.className = "curl-spine-contact";
      overlay.appendChild(spineContact);
    }

    // 5. Eje vertical de bisagra exactamente en el lomo central (SIN rotateZ)
    const spineAnchor = document.createElement("div");
    spineAnchor.className = "curl-spine-anchor";
    spineAnchor.style.left = `${anchorLeft}px`;
    spineAnchor.style.width = "0px";
    spineAnchor.style.height = `${leafHeight}px`;
    spineAnchor.style.transform = "translateZ(0.5px)";

    const isForward = direction >= 0;
    const strips = [];
    const frontShades = [];
    const backShades = [];

    let parentNode = spineAnchor;
    let prevExactW = 0;

    for (let i = 0; i < STRIP_COUNT; i++) {
      const isOuter = i === STRIP_COUNT - 1;
      const exactW = STRIP_FRACS[i] * leafWidth;
      const offsetFromSpine = STRIP_EDGES[i] * leafWidth;
      const stripW = isOuter ? exactW : exactW + STRIP_OVERLAP_PX;

      const strip = document.createElement("div");
      strip.className = `curl-strip ${isForward ? "curl-strip--forward" : "curl-strip--backward"}${isOuter ? " curl-strip--outer" : ""}`;
      strip.style.width = `${stripW.toFixed(2)}px`;
      strip.style.height = `${leafHeight}px`;
      if (isForward) {
        strip.style.left = i === 0 ? "0px" : `${prevExactW.toFixed(2)}px`;
      } else {
        strip.style.right = i === 0 ? "0px" : `${prevExactW.toFixed(2)}px`;
      }

      // Cara frontal del segmento
      const front = document.createElement("div");
      front.className = "curl-face curl-face--front";
      const frontInner = document.createElement("div");
      frontInner.className = "curl-face-inner";
      frontInner.style.width = `${leafWidth}px`;
      if (isForward) {
        frontInner.style.left = `${(-offsetFromSpine).toFixed(2)}px`;
      } else {
        frontInner.style.right = `${(-offsetFromSpine).toFixed(2)}px`;
      }
      frontInner.innerHTML = frontHtml;
      const fShade = document.createElement("div");
      fShade.className = "curl-shade";
      front.appendChild(frontInner);
      front.appendChild(fShade);

      // Cara posterior (reverso real sin efecto espejo, pixel-perfect con anchos no uniformes)
      const back = document.createElement("div");
      back.className = "curl-face curl-face--back";
      const backInner = document.createElement("div");
      backInner.className = "curl-face-inner";
      backInner.style.width = `${leafWidth}px`;
      if (isForward) {
        backInner.style.right = `${(-offsetFromSpine).toFixed(2)}px`;
      } else {
        backInner.style.left = `${(-offsetFromSpine).toFixed(2)}px`;
      }
      backInner.innerHTML = backHtml;
      const bShade = document.createElement("div");
      bShade.className = "curl-shade";
      back.appendChild(backInner);
      back.appendChild(bShade);

      strip.appendChild(front);
      strip.appendChild(back);
      parentNode.appendChild(strip);

      strips.push(strip);
      frontShades.push(fShade);
      backShades.push(bShade);
      parentNode = strip;
      prevExactW = exactW;
    }

    overlay.appendChild(spineAnchor);

    return {
      overlay,
      spineAnchor,
      strips,
      frontShades,
      backShades,
      revealShadow,
      landShadow
    };
  }

  function applyMeshFrame(mesh, progress, direction, isSingleMobile) {
    const p = Math.min(1, Math.max(0, progress));
    const sign = direction >= 0 ? -1 : 1;
    const isForward = direction >= 0;
    const worldAngles = computeStripWorldAngles(p);

    // Ángulos interpolados en las N+1 aristas para sombreado C0 sin bandas
    const edgeAngles = new Array(STRIP_COUNT + 1);
    edgeAngles[0] = worldAngles[0];
    for (let k = 1; k < STRIP_COUNT; k++) {
      edgeAngles[k] = (worldAngles[k - 1] + worldAngles[k]) * 0.5;
    }
    edgeAngles[STRIP_COUNT] = worldAngles[STRIP_COUNT - 1];

    // Eje del lomo ESTRICTAMENTE bloqueado verticalmente (cero rotateZ -> cero separación del lomo)
    mesh.spineAnchor.style.transform = "translateZ(0.5px)";

    for (let i = 0; i < STRIP_COUNT; i++) {
      const localDeg = i === 0 ? worldAngles[0] : worldAngles[i] - worldAngles[i - 1];
      mesh.strips[i].style.transform = `rotateY(${(sign * localDeg).toFixed(2)}deg)`;

      const cFrontSpine = shadeAtBoundary(edgeAngles[i], STRIP_EDGES[i], true);
      const cFrontOuter = shadeAtBoundary(edgeAngles[i + 1], STRIP_EDGES[i + 1], true);
      const cBackSpine = shadeAtBoundary(edgeAngles[i], STRIP_EDGES[i], false);
      const cBackOuter = shadeAtBoundary(edgeAngles[i + 1], STRIP_EDGES[i + 1], false);

      if (isForward) {
        mesh.frontShades[i].style.background = `linear-gradient(90deg, ${cFrontSpine}, ${cFrontOuter})`;
        mesh.backShades[i].style.background = `linear-gradient(90deg, ${cBackOuter}, ${cBackSpine})`;
      } else {
        mesh.frontShades[i].style.background = `linear-gradient(90deg, ${cFrontOuter}, ${cFrontSpine})`;
        mesh.backShades[i].style.background = `linear-gradient(90deg, ${cBackSpine}, ${cBackOuter})`;
      }
    }

    const revealOpacity = Math.max(0, Math.pow(1 - p, 1.35) * 0.90);
    mesh.revealShadow.style.opacity = revealOpacity.toFixed(3);

    if (mesh.landShadow) {
      const landOpacity = p > 0.34 ? Math.sin(((p - 0.34) / 0.66) * Math.PI) * 0.86 : 0;
      mesh.landShadow.style.opacity = Math.max(0, landOpacity).toFixed(3);
    }

    if (isSingleMobile) {
      const fadeOut = p > 0.78 ? Math.max(0, 1 - (p - 0.78) / 0.22) : 1;
      mesh.spineAnchor.style.opacity = fadeOut.toFixed(3);
    }
  }

  function animateCurlMesh(mesh, direction, reverseTimeline, isSingleMobile, customDurationMs, onProgress) {
    const duration = typeof customDurationMs === "number" && customDurationMs > 0 ? customDurationMs : FLIP_DURATION_MS;
    return new Promise((resolve) => {
      const startTime = performance.now();

      function tick(now) {
        const rawT = Math.min(1, (now - startTime) / duration);
        const progress = reverseTimeline ? 1 - rawT : rawT;
        if (!customDurationMs) {
          activeProgress = rawT;
        }

        applyMeshFrame(mesh, progress, direction, isSingleMobile);
        if (typeof onProgress === "function") {
          try { onProgress(rawT, progress); } catch {}
        }

        if (rawT < 1) {
          requestAnimationFrame(tick);
        } else {
          if (!customDurationMs) activeProgress = 1;
          resolve();
        }
      }

      applyMeshFrame(mesh, reverseTimeline ? 1 : 0, direction, isSingleMobile);
      requestAnimationFrame(tick);
    });
  }

  /**
   * API pública para reutilizar el motor físico 3D Page-Curl anclado al lomo
   * en secuencias cinematográficas (ej. Introducción del libro de los tres mosqueteros)
   * sin alterar la navegación ni el estado de `navigateBook`.
   */
  async function runArticulatedTurn(hostContainer, options = {}) {
    if (!hostContainer) return;
    const {
      blockWidth,
      blockLeft = 0,
      blockTop = 0,
      leafHeight,
      leafWidth,
      anchorLeft,
      direction = 1,
      frontHtml = "",
      backHtml = "",
      underPaneSide = null,
      underPaneHtml = "",
      revealSide = direction >= 0 ? "right" : "left",
      showSpineContact = true,
      reverseTimeline = false,
      isSingleMobile = false,
      durationMs = FLIP_DURATION_MS,
      onProgress = null,
      onBeforeRemove = null
    } = options;

    const mesh = buildArticulatedMesh({
      blockWidth,
      blockLeft,
      blockTop,
      leafHeight,
      leafWidth,
      anchorLeft,
      direction,
      frontHtml: sanitizeSliceHtml(frontHtml),
      backHtml: sanitizeSliceHtml(backHtml),
      underPaneSide,
      underPaneHtml: underPaneHtml ? sanitizeSliceHtml(underPaneHtml) : "",
      revealSide,
      showSpineContact
    });

    hostContainer.appendChild(mesh.overlay);
    try {
      await animateCurlMesh(mesh, direction, reverseTimeline, isSingleMobile, durationMs, onProgress);
      if (typeof onBeforeRemove === "function") {
        try { onBeforeRemove(); } catch {}
      }
    } finally {
      mesh.overlay.remove();
    }
  }

  function measurePaperBlockRelativeToStage(stage, paperBlock) {
    const sRect = stage.getBoundingClientRect();
    const bRect = paperBlock.getBoundingClientRect();
    return {
      left: bRect.left - sRect.left,
      top: bRect.top - sRect.top,
      width: bRect.width,
      height: bRect.height
    };
  }

  async function navigateBook(targetUrl, options = {}) {
    if (isFlipping) return;
    const url = new URL(targetUrl, window.location.origin);
    const destPath = normalizePath(url.pathname);
    const pushHistory = options.pushHistory !== false;

    if (destPath === currentPath && url.search === window.location.search && destPath !== "/sorprendeme" && pushHistory) {
      return;
    }

    const fromIdx = chapterIndexFor(currentPath);
    const toIdx = chapterIndexFor(destPath);
    let direction = typeof options.direction === "number" ? options.direction : 1;
    if (typeof options.direction !== "number" && fromIdx !== -1 && toIdx !== -1 && fromIdx !== toIdx) {
      direction = toIdx > fromIdx ? 1 : -1;
    }

    const stage = document.getElementById("bookStage");
    const paperBlock = document.getElementById("bookPaperBlock") || document.getElementById("bookPageSheet");
    const pageMount = document.getElementById("bookPageContent");
    if (!stage || !paperBlock || !pageMount) {
      window.location.href = url.href;
      return;
    }

    isFlipping = true;
    activeProgress = 0;
    stage.classList.add("is-flipping");

    const safetyTimer = window.setTimeout(() => {
      isFlipping = false;
      activeMode = "idle";
      stage.classList.remove("is-flipping");
      stage.querySelectorAll(".curl-overlay").forEach((el) => el.remove());
    }, FLIP_DURATION_MS + 1800);

    try {
      const resp = await fetch(url.href, {
        headers: { "X-Book-Nav": "1" },
        credentials: "same-origin"
      });
      if (!resp.ok && resp.status !== 404 && resp.status !== 403) {
        window.clearTimeout(safetyTimer);
        window.location.href = url.href;
        return;
      }

      const finalUrl = new URL(resp.url || url.href, window.location.origin);
      const htmlText = await resp.text();
      const doc = new DOMParser().parseFromString(htmlText, "text/html");
      const incomingMount = doc.getElementById("bookPageContent");
      if (!incomingMount) {
        window.clearTimeout(safetyTimer);
        window.location.href = finalUrl.href;
        return;
      }

      const finalPath = normalizePath(finalUrl.pathname);
      const fromView = document.body.dataset.bookView || "spread";
      const toView = (doc.body && doc.body.dataset.bookView) || "spread";
      const incomingRawHtml = incomingMount.innerHTML;

      if (reducedMotionEnabled()) {
        applyParsedHeadAndMeta(doc);
        pageMount.innerHTML = incomingRawHtml;
        currentPath = finalPath;
        updateNavActiveStates(finalPath);
        updateFolioBar(finalPath);
        if (pushHistory) history.pushState({ url: finalUrl.href }, "", finalUrl.href);
        if (finalUrl.hash) {
          const anchorEl = document.querySelector(finalUrl.hash);
          if (anchorEl) anchorEl.scrollIntoView();
        } else {
          window.scrollTo(0, 0);
        }
        runPageHooks();
        window.clearTimeout(safetyTimer);
        isFlipping = false;
        activeMode = "idle";
        stage.classList.remove("is-flipping");
        return;
      }

      const oldParts = extractSpreadParts(pageMount);
      const newParts = extractSpreadParts(incomingMount);

      if (window.scrollY > 120) {
        window.scrollTo({ top: 0, behavior: "instant" });
      }

      const useDoubleSpread = isDoublePageViewport() && (toView === "spread" || fromView === "spread");

      applyParsedHeadAndMeta(doc);
      const closingToCover = useDoubleSpread && fromView === "spread" && toView === "cover";
      if (closingToCover) {
        document.body.dataset.bookView = "spread";
      }

      if (useDoubleSpread) {
        activeMode = "double-spread";
        if (closingToCover) {
          pageMount.innerHTML = `
            <div class="book-spread-grid">
              <div class="book-half book-half--left" data-book-left>${buildEndpaperHtml("Volver a abrir nuestro álbum")}</div>
              <div class="book-half book-half--right" data-book-right>${incomingRawHtml}</div>
            </div>
          `;
        } else {
          pageMount.innerHTML = incomingRawHtml;
        }
        updateNavActiveStates(finalPath);
        updateFolioBar(finalPath);

        // Medición EXACTA del bloque físico de papel (#bookPaperBlock) dentro de las tapas
        const geom = measurePaperBlockRelativeToStage(stage, paperBlock);
        const halfW = geom.width / 2;
        const leafH = Math.min(geom.height, Math.max(window.innerHeight * 1.15, 760));

        let mesh;
        if (direction >= 0) {
          const frontHalf = fromView === "cover"
            ? `<div class="book-half book-half--right">${oldParts.fullHtml}</div>`
            : oldParts.rightHtml;
          const underLeft = fromView === "cover"
            ? buildEndpaperHtml("Álbum colaborativo · 3 mejores amigos")
            : oldParts.leftHtml;
          const backHalf = newParts.leftHtml;

          mesh = buildArticulatedMesh({
            blockWidth: geom.width,
            blockLeft: geom.left,
            blockTop: geom.top,
            leafHeight: leafH,
            leafWidth: halfW,
            anchorLeft: halfW,
            direction: 1,
            frontHtml: frontHalf,
            backHtml: backHalf,
            underPaneSide: "left",
            underPaneHtml: underLeft,
            revealSide: "right",
            showSpineContact: true
          });
        } else {
          const backHalf = closingToCover
            ? `<div class="book-half book-half--right">${newParts.fullHtml}</div>`
            : newParts.rightHtml;

          mesh = buildArticulatedMesh({
            blockWidth: geom.width,
            blockLeft: geom.left,
            blockTop: geom.top,
            leafHeight: leafH,
            leafWidth: halfW,
            anchorLeft: halfW,
            direction: -1,
            frontHtml: oldParts.leftHtml,
            backHtml: backHalf,
            underPaneSide: "right",
            underPaneHtml: oldParts.rightHtml,
            revealSide: "left",
            showSpineContact: true
          });
        }

        stage.appendChild(mesh.overlay);

        // Sonido real recortado (0–2s) disparado en el instante exacto del despegue
        if (window.NHSfx) window.NHSfx.play("page-flip");

        await animateCurlMesh(mesh, direction, false, false);
        mesh.overlay.remove();

        if (closingToCover) {
          document.body.dataset.bookView = "cover";
          pageMount.innerHTML = incomingRawHtml;
        }
      } else {
        activeMode = "single-mobile";
        const geom = measurePaperBlockRelativeToStage(stage, paperBlock);
        const leafH = Math.min(geom.height, Math.max(window.innerHeight * 1.12, 680));

        let mesh;
        if (direction >= 0) {
          pageMount.innerHTML = incomingRawHtml;
          updateNavActiveStates(finalPath);
          updateFolioBar(finalPath);

          mesh = buildArticulatedMesh({
            blockWidth: geom.width,
            blockLeft: geom.left,
            blockTop: geom.top,
            leafHeight: leafH,
            leafWidth: geom.width,
            anchorLeft: 0,
            direction: 1,
            frontHtml: `<div style="padding:1rem;">${oldParts.fullHtml}</div>`,
            backHtml: buildEndpaperHtml("Pasando página..."),
            underPaneSide: null,
            underPaneHtml: "",
            revealSide: "full",
            showSpineContact: false
          });

          stage.appendChild(mesh.overlay);
          if (window.NHSfx) window.NHSfx.play("page-flip");
          await animateCurlMesh(mesh, 1, false, true);
          mesh.overlay.remove();
        } else {
          mesh = buildArticulatedMesh({
            blockWidth: geom.width,
            blockLeft: geom.left,
            blockTop: geom.top,
            leafHeight: leafH,
            leafWidth: geom.width,
            anchorLeft: 0,
            direction: 1,
            frontHtml: `<div style="padding:1rem;">${newParts.fullHtml}</div>`,
            backHtml: buildEndpaperHtml("Volviendo atrás..."),
            underPaneSide: null,
            underPaneHtml: "",
            revealSide: "full",
            showSpineContact: false
          });

          stage.appendChild(mesh.overlay);
          if (window.NHSfx) window.NHSfx.play("page-flip");
          await animateCurlMesh(mesh, 1, true, true);
          pageMount.innerHTML = incomingRawHtml;
          updateNavActiveStates(finalPath);
          updateFolioBar(finalPath);
          mesh.overlay.remove();
        }
      }

      currentPath = finalPath;
      if (pushHistory) {
        history.pushState({ url: finalUrl.href }, "", finalUrl.href);
      }
      if (finalUrl.hash) {
        const anchorEl = document.querySelector(finalUrl.hash);
        if (anchorEl) anchorEl.scrollIntoView({ behavior: "smooth" });
      }
      runPageHooks();
    } catch {
      window.location.href = url.href;
    } finally {
      window.clearTimeout(safetyTimer);
      isFlipping = false;
      activeMode = "idle";
      stage.classList.remove("is-flipping");
    }
  }

  function setupTouchSwipe() {
    const stage = document.getElementById("bookStage");
    if (!stage) return;

    const hintLeft = document.getElementById("swipeHintLeft");
    const hintRight = document.getElementById("swipeHintRight");

    let startX = 0;
    let startY = 0;
    let startTime = 0;
    let tracking = false;

    function isInteractiveOrScrollTarget(target) {
      if (document.body.classList.contains("nh-intro-active")) return true;
      if (!target || !(target instanceof Element)) return true;
      if (target.closest("input, textarea, select, button, [data-no-swipe], .modal-backdrop, .admin-table-wrap, .sound-dock")) {
        return true;
      }
      if (document.querySelector(".modal-backdrop:not([hidden]), .mobile-drawer:not([hidden])")) {
        return true;
      }
      return false;
    }

    function hideHints() {
      if (hintLeft) hintLeft.classList.remove("is-visible");
      if (hintRight) hintRight.classList.remove("is-visible");
    }

    stage.addEventListener("touchstart", (e) => {
      if (isFlipping || e.touches.length !== 1 || isInteractiveOrScrollTarget(e.target)) {
        tracking = false;
        return;
      }
      startX = e.touches[0].clientX;
      startY = e.touches[0].clientY;
      startTime = Date.now();
      tracking = true;
    }, { passive: true });

    stage.addEventListener("touchmove", (e) => {
      if (!tracking || e.touches.length !== 1) return;
      const dx = e.touches[0].clientX - startX;
      const dy = e.touches[0].clientY - startY;
      if (Math.abs(dy) > 36 && Math.abs(dy) > Math.abs(dx)) {
        tracking = false;
        hideHints();
        return;
      }
      const idx = CHAPTERS.findIndex((c) => c.path === currentPath);
      if (idx === -1) return;

      if (dx < -46 && Math.abs(dx) > Math.abs(dy) * 1.6 && idx < CHAPTERS.length - 1) {
        if (hintRight) {
          hintRight.textContent = `${CHAPTERS[idx + 1].label} →`;
          hintRight.classList.add("is-visible");
        }
        if (hintLeft) hintLeft.classList.remove("is-visible");
      } else if (dx > 46 && Math.abs(dx) > Math.abs(dy) * 1.6 && idx > 0) {
        if (hintLeft) {
          hintLeft.textContent = `← ${CHAPTERS[idx - 1].label}`;
          hintLeft.classList.add("is-visible");
        }
        if (hintRight) hintRight.classList.remove("is-visible");
      } else {
        hideHints();
      }
    }, { passive: true });

    stage.addEventListener("touchend", (e) => {
      hideHints();
      if (!tracking || !e.changedTouches.length) return;
      tracking = false;

      const dx = e.changedTouches[0].clientX - startX;
      const dy = e.changedTouches[0].clientY - startY;
      const elapsed = Date.now() - startTime;

      if (elapsed > 720 || Math.abs(dx) < 74 || Math.abs(dy) > 60 || Math.abs(dx) < Math.abs(dy) * 1.8) {
        return;
      }

      const idx = CHAPTERS.findIndex((c) => c.path === currentPath);
      if (idx === -1) return;

      if (dx < 0 && idx < CHAPTERS.length - 1) {
        navigateBook(CHAPTERS[idx + 1].path, { direction: 1 });
      } else if (dx > 0 && idx > 0) {
        navigateBook(CHAPTERS[idx - 1].path, { direction: -1 });
      }
    }, { passive: true });

    stage.addEventListener("touchcancel", () => {
      tracking = false;
      hideHints();
    }, { passive: true });
  }

  window.NHBookNav = {
    navigate: navigateBook,
    runArticulatedTurn,
    buildEndpaperHtml,
    isFlipping: () => isFlipping,
    progress: () => activeProgress,
    mode: () => activeMode,
    stripCount: () => STRIP_COUNT,
    durationMs: FLIP_DURATION_MS,
    chapters: CHAPTERS
  };

  document.addEventListener("DOMContentLoaded", () => {
    updateFolioBar(currentPath);
    setupTouchSwipe();

    document.addEventListener("click", (e) => {
      const anchor = e.target.closest("a[href]");
      if (!shouldInterceptLink(anchor, e)) return;
      e.preventDefault();
      const explicitDir = anchor.dataset.flipDir ? Number(anchor.dataset.flipDir) : undefined;
      navigateBook(anchor.href, { direction: explicitDir });
    });

    document.addEventListener("submit", (e) => {
      const form = e.target;
      if (!(form instanceof HTMLFormElement)) return;
      if ((form.method || "get").toLowerCase() !== "get") return;
      if (form.hasAttribute("data-no-flip")) return;
      e.preventDefault();
      const action = new URL(form.action || window.location.href, window.location.origin);
      const params = new URLSearchParams(new FormData(form));
      action.search = params.toString();
      navigateBook(action.href, { direction: 1 });
    });

    window.addEventListener("popstate", () => {
      navigateBook(window.location.href, { pushHistory: false });
    });
  });
})();
