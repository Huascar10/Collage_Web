/* Motor de navegación 3D Page-Curl Multi-Segmento Articulado (Fase 3) + Gestos táctiles
   - Libro físico de doble página enfrentada en escritorio/tablet (>= 920px) y hoja individual en móvil (< 920px)
   - Curvatura física real mediante cadena anidada de 8 segmentos articulados en 3D (1320ms)
   - Iluminación dinámica por segmento, sombra móvil sobre ambas páginas y reverso real sin efecto espejo
   - Sincronizado exactamente con el sonido orgánico de papel (Web Audio API)
   - Preserva música continua, formularios, rutas, historial y respeta prefers-reduced-motion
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

  const STRIP_COUNT = 10;
  const STRIP_OVERLAP_PX = 1.0;
  const FLIP_DURATION_MS = 1320; // 1.32s: natural, fluido y con inercia de papel real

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
    if (url.pathname.startsWith("/media/") || url.pathname.startsWith("/api/") || url.pathname.startsWith("/static/")) {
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
    if (doc.body) {
      if (doc.body.dataset.authenticated) {
        document.body.dataset.authenticated = doc.body.dataset.authenticated;
      }
      document.body.dataset.bookView = doc.body.dataset.bookView || "spread";
    }
  }

  function runPageHooks() {
    if (typeof window.NHInitMemoryForm === "function") {
      window.NHInitMemoryForm();
    }
    if (window.NHSyncManager && typeof window.NHSyncManager.renderPendingUI === "function") {
      window.NHSyncManager.renderPendingUI();
    }
  }

  /* ==========================================================================
     CINEMÁTICA DE CURVATURA REAL DEL PAPEL (8 FRANGAS ARTICULADAS EN 3D)
     - Fase 0.00 -> 0.28: la esquina/borde exterior se levanta primero (curvatura cóncava)
     - Fase 0.28 -> 0.72: arco cilíndrico amplio cruzando el lomo central (50° de flexión real)
     - Fase 0.72 -> 1.00: el lomo se asienta primero y el borde exterior cae con inercia suave
     ========================================================================== */
  function computeStripWorldAngles(progress) {
    const p = Math.min(1, Math.max(0, progress));
    // Curva de avance orgánica: arranque suave, cruce fluido y desaceleración amortiguada al caer
    const baseDeg = 180 * Math.pow(Math.sin(p * Math.PI * 0.5), 1.72);

    // Onda 1: levante adelantado del borde exterior al despegar la hoja del álbum
    const liftWindow = p < 0.48 ? Math.pow(Math.sin((p / 0.48) * Math.PI), 1.15) : 0;
    // Onda 2: arrastre aerodinámico e inercia de la punta mientras cruza el centro y se posa
    const dragWindow = p > 0.14 ? Math.pow(Math.sin(((p - 0.14) / 0.86) * Math.PI), 1.32) : 0;

    const worldAngles = new Array(STRIP_COUNT);
    for (let i = 0; i < STRIP_COUNT; i++) {
      const u = i / (STRIP_COUNT - 1); // 0 en el lomo, 1 en el borde exterior
      const lift = 46 * Math.pow(u, 1.55) * liftWindow;
      const drag = 56 * Math.pow(u, 1.30) * dragWindow;
      const raw = baseDeg + lift - drag;
      worldAngles[i] = Math.min(180, Math.max(0, raw));
    }
    return worldAngles;
  }

  function buildArticulatedMesh(options) {
    const {
      sheetWidth,
      sheetLeft = 0,
      sheetTop = 0,
      leafHeight,
      leafWidth,
      anchorLeft,
      direction, // +1: derecha->izquierda (hinge left), -1: izquierda->derecha (hinge right)
      frontHtml,
      backHtml,
      underPaneSide, // "left" | "right" | null
      underPaneHtml,
      revealSide // "left" | "right" | "full"
    } = options;

    const overlay = document.createElement("div");
    overlay.className = "curl-overlay";
    overlay.setAttribute("aria-hidden", "true");
    overlay.setAttribute("inert", "");
    overlay.style.left = `${sheetLeft}px`;
    overlay.style.top = `${sheetTop}px`;
    overlay.style.width = `${sheetWidth}px`;
    overlay.style.height = `${leafHeight}px`;

    // 1. Panel estacionario (mantiene visible la página opuesta mientras la hoja vuela sobre ella)
    let underPane = null;
    if (underPaneSide && underPaneHtml) {
      underPane = document.createElement("div");
      underPane.className = `curl-under-pane curl-under-pane--${underPaneSide}`;
      underPane.innerHTML = underPaneHtml;
      overlay.appendChild(underPane);
    }

    // 2. Sombra sobre la página que se va descubriendo
    const revealShadow = document.createElement("div");
    revealShadow.className = `curl-shadow-reveal curl-shadow-reveal--${revealSide}`;
    overlay.appendChild(revealShadow);

    // 3. Sombra móvil sobre la página donde va aterrizando la hoja
    let landShadow = null;
    if (underPaneSide) {
      landShadow = document.createElement("div");
      landShadow.className = `curl-shadow-land curl-shadow-land--${underPaneSide}`;
      overlay.appendChild(landShadow);
    }

    // 4. Cadena anidada de 8 franjas 3D desde el lomo hasta el borde exterior
    const spineAnchor = document.createElement("div");
    spineAnchor.className = "curl-spine-anchor";
    spineAnchor.style.left = `${anchorLeft}px`;
    spineAnchor.style.width = "0px";
    spineAnchor.style.height = `${leafHeight}px`;

    const sliceW = leafWidth / STRIP_COUNT;
    const isForward = direction >= 0;
    const strips = [];
    const frontShades = [];
    const backShades = [];

    let parentNode = spineAnchor;
    for (let i = 0; i < STRIP_COUNT; i++) {
      const isOuter = i === STRIP_COUNT - 1;
      const stripW = isOuter ? sliceW : sliceW + STRIP_OVERLAP_PX;

      const strip = document.createElement("div");
      strip.className = `curl-strip ${isForward ? "curl-strip--forward" : "curl-strip--backward"}${isOuter ? " curl-strip--outer" : ""}`;
      strip.style.width = `${stripW}px`;
      strip.style.height = `${leafHeight}px`;
      if (isForward) {
        strip.style.left = i === 0 ? "0px" : `${sliceW}px`;
      } else {
        strip.style.right = i === 0 ? "0px" : `${sliceW}px`;
      }

      // Cara frontal del segmento
      const front = document.createElement("div");
      front.className = "curl-face curl-face--front";
      const frontInner = document.createElement("div");
      frontInner.className = "curl-face-inner";
      frontInner.style.width = `${leafWidth}px`;
      if (isForward) {
        frontInner.style.left = `${-(i * sliceW)}px`;
      } else {
        frontInner.style.right = `${-(i * sliceW)}px`;
      }
      frontInner.innerHTML = frontHtml;
      const fShade = document.createElement("div");
      fShade.className = "curl-shade";
      front.appendChild(frontInner);
      front.appendChild(fShade);

      // Cara posterior (reverso real, alineado exactamente sin efecto espejo)
      const back = document.createElement("div");
      back.className = "curl-face curl-face--back";
      const backInner = document.createElement("div");
      backInner.className = "curl-face-inner";
      backInner.style.width = `${leafWidth}px`;
      if (isForward) {
        backInner.style.right = `${-(i * sliceW)}px`;
      } else {
        backInner.style.left = `${-(i * sliceW)}px`;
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

  /* Iluminación continua (C0) evaluada en cada arista k = 0..N para eliminar cualquier banda vertical */
  function shadeAtBoundary(angleDeg, isFrontFace) {
    const rad = (angleDeg * Math.PI) / 180;
    const sinA = Math.sin(rad);
    // Sombra cálida suave al cruzar 90° (máx 0.30), con ligero brillo de papel crema hacia 40° / 140°
    const dark = sinA * (isFrontFace ? 0.28 : 0.32);
    const specularCenter = isFrontFace ? 46 : 134;
    const specDist = Math.abs(angleDeg - specularCenter) / 42;
    const gloss = specDist < 1 ? Math.pow(1 - specDist, 2) * 0.14 : 0;
    // Mezclar en un único rgba continuo (valor negativo = luz crema cálida, positivo = sombra marrón cálida)
    const net = dark - gloss;
    if (net >= 0) {
      return `rgba(82, 54, 30, ${Math.min(0.36, net).toFixed(3)})`;
    }
    return `rgba(255, 252, 239, ${Math.min(0.2, -net).toFixed(3)})`;
  }

  function applyMeshFrame(mesh, progress, direction, isSingleMobile) {
    const p = Math.min(1, Math.max(0, progress));
    const sign = direction >= 0 ? -1 : 1;
    const isForward = direction >= 0;
    const worldAngles = computeStripWorldAngles(p);

    // Evaluar ángulos en las N+1 aristas para interpolación de luz 100% continua entre franjas vecinas
    const edgeAngles = new Array(STRIP_COUNT + 1);
    edgeAngles[0] = worldAngles[0];
    for (let k = 1; k < STRIP_COUNT; k++) {
      edgeAngles[k] = (worldAngles[k - 1] + worldAngles[k]) * 0.5;
    }
    edgeAngles[STRIP_COUNT] = worldAngles[STRIP_COUNT - 1];

    // Sutil elevación diagonal de la esquina inferior (simula tomar la hoja por la esquina)
    const archFactor = Math.sin(p * Math.PI);
    const cornerTiltDeg = sign * 2.1 * archFactor * (1 - Math.abs(p - 0.38));
    mesh.spineAnchor.style.transform = `translateZ(2px) rotateZ(${cornerTiltDeg.toFixed(2)}deg)`;

    for (let i = 0; i < STRIP_COUNT; i++) {
      const localDeg = i === 0 ? worldAngles[0] : worldAngles[i] - worldAngles[i - 1];
      mesh.strips[i].style.transform = `rotateY(${(sign * localDeg).toFixed(2)}deg)`;

      // Sombreado C0 continuo: el color del borde derecho de la franja i coincide EXACTAMENTE con el izquierdo de i+1
      const cFrontSpine = shadeAtBoundary(edgeAngles[i], true);
      const cFrontOuter = shadeAtBoundary(edgeAngles[i + 1], true);
      const cBackSpine = shadeAtBoundary(edgeAngles[i], false);
      const cBackOuter = shadeAtBoundary(edgeAngles[i + 1], false);

      if (isForward) {
        // Frente: izquierda=lomo (i), derecha=exterior (i+1) | Reverso (rotado 180°): izquierda=exterior (i+1), derecha=lomo (i)
        mesh.frontShades[i].style.background = `linear-gradient(90deg, ${cFrontSpine}, ${cFrontOuter})`;
        mesh.backShades[i].style.background = `linear-gradient(90deg, ${cBackOuter}, ${cBackSpine})`;
      } else {
        // Retroceso: Frente tiene derecha=lomo (i), izquierda=exterior (i+1) | Reverso tiene izquierda=lomo (i), derecha=exterior (i+1)
        mesh.frontShades[i].style.background = `linear-gradient(90deg, ${cFrontOuter}, ${cFrontSpine})`;
        mesh.backShades[i].style.background = `linear-gradient(90deg, ${cBackSpine}, ${cBackOuter})`;
      }
    }

    // Sombra proyectada sobre la página que se descubre (intensa al inicio, se disipa al abrirse)
    const revealOpacity = Math.max(0, Math.pow(1 - p, 1.35) * 0.92);
    mesh.revealShadow.style.opacity = revealOpacity.toFixed(3);

    // Sombra móvil sobre la página opuesta donde la hoja aterriza suavemente
    if (mesh.landShadow) {
      const landOpacity = p > 0.36 ? Math.sin(((p - 0.36) / 0.64) * Math.PI) * 0.88 : 0;
      mesh.landShadow.style.opacity = Math.max(0, landOpacity).toFixed(3);
    }

    // En móvil (hoja individual), al pasar 128° desvanecemos suavemente el borde fuera de pantalla
    if (isSingleMobile) {
      const fadeOut = p > 0.78 ? Math.max(0, 1 - (p - 0.78) / 0.22) : 1;
      mesh.spineAnchor.style.opacity = fadeOut.toFixed(3);
    }
  }

  function animateCurlMesh(mesh, direction, reverseTimeline, isSingleMobile) {
    return new Promise((resolve) => {
      const startTime = performance.now();

      function tick(now) {
        const rawT = Math.min(1, (now - startTime) / FLIP_DURATION_MS);
        const progress = reverseTimeline ? 1 - rawT : rawT;
        activeProgress = rawT;

        applyMeshFrame(mesh, progress, direction, isSingleMobile);

        if (rawT < 1) {
          requestAnimationFrame(tick);
        } else {
          activeProgress = 1;
          resolve();
        }
      }

      // Renderizar primer cuadro sincronizado antes del primer paint
      applyMeshFrame(mesh, reverseTimeline ? 1 : 0, direction, isSingleMobile);
      requestAnimationFrame(tick);
    });
  }

  async function navigateBook(targetUrl, options = {}) {
    if (isFlipping) return;
    const url = new URL(targetUrl, window.location.origin);
    const destPath = normalizePath(url.pathname);
    const pushHistory = options.pushHistory !== false;

    // Evitar giro redundante si ya estamos en la misma URL exacta (salvo /sorprendeme)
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
    const sheet = document.getElementById("bookPageSheet");
    const pageMount = document.getElementById("bookPageContent");
    if (!stage || !sheet || !pageMount) {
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

      // Respeto estricto a prefers-reduced-motion: cambio inmediato sin 3D preservando música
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

      // Capturar snapshot limpio ANTES de montar el nuevo contenido
      const oldParts = extractSpreadParts(pageMount);
      const newParts = extractSpreadParts(incomingMount);

      if (window.scrollY > 120) {
        window.scrollTo({ top: 0, behavior: "instant" });
      }

      const useDoubleSpread = isDoublePageViewport() && (toView === "spread" || fromView === "spread");

      // Montar el nuevo libro debajo para que revele progresivamente al levantarse la hoja
      applyParsedHeadAndMeta(doc);
      // Si cerramos hacia la portada desde doble página, mantenemos el ancho abierto durante el giro
      const closingToCover = useDoubleSpread && fromView === "spread" && toView === "cover";
      if (closingToCover) {
        document.body.dataset.bookView = "spread";
      }

      if (useDoubleSpread) {
        activeMode = "double-spread";
        // En cierre hacia portada, dejamos un spread temporal (contraportada + portada) durante el giro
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

        const sheetW = sheet.offsetWidth;
        const halfW = sheetW / 2;
        const leafH = Math.min(sheet.offsetHeight, Math.max(window.innerHeight * 1.15, 760));

        let mesh;
        if (direction >= 0) {
          // AVANZAR (derecha -> izquierda sobre el lomo central):
          // - Izquierda fija debajo: OLD Left (o guarda interior si venimos de Portada)
          // - Derecha descubriéndose debajo: NEW Right (ya montado en el DOM real)
          // - Hoja curva giratoria: Frente = OLD Right (o Portada), Reverso = NEW Left
          const frontHalf = fromView === "cover"
            ? `<div class="book-half book-half--right">${oldParts.fullHtml}</div>`
            : oldParts.rightHtml;
          const underLeft = fromView === "cover"
            ? buildEndpaperHtml("Álbum colaborativo · 3 mejores amigos")
            : oldParts.leftHtml;
          const backHalf = newParts.leftHtml;

          mesh = buildArticulatedMesh({
            sheetWidth: sheetW,
            sheetLeft: sheet.offsetLeft,
            sheetTop: sheet.offsetTop,
            leafHeight: leafH,
            leafWidth: halfW,
            anchorLeft: halfW,
            direction: 1,
            frontHtml: frontHalf,
            backHtml: backHalf,
            underPaneSide: "left",
            underPaneHtml: underLeft,
            revealSide: "right"
          });
        } else {
          // RETROCEDER (izquierda -> derecha sobre el lomo central):
          // - Izquierda descubriéndose debajo: NEW Left (ya montado en el DOM real)
          // - Derecha fija debajo: OLD Right
          // - Hoja curva giratoria: Frente = OLD Left, Reverso = NEW Right (o Portada si volvemos a /)
          const backHalf = closingToCover
            ? `<div class="book-half book-half--right">${newParts.fullHtml}</div>`
            : newParts.rightHtml;

          mesh = buildArticulatedMesh({
            sheetWidth: sheetW,
            sheetLeft: sheet.offsetLeft,
            sheetTop: sheet.offsetTop,
            leafHeight: leafH,
            leafWidth: halfW,
            anchorLeft: halfW,
            direction: -1,
            frontHtml: oldParts.leftHtml,
            backHtml: backHalf,
            underPaneSide: "right",
            underPaneHtml: oldParts.rightHtml,
            revealSide: "left"
          });
        }

        stage.appendChild(mesh.overlay);

        // Disparar sonido orgánico de papel sincronizado exactamente con el despegue de la esquina
        if (window.NHSfx) window.NHSfx.play("page-flip", FLIP_DURATION_MS / 1000);

        await animateCurlMesh(mesh, direction, false, false);
        mesh.overlay.remove();

        if (closingToCover) {
          document.body.dataset.bookView = "cover";
          pageMount.innerHTML = incomingRawHtml;
        }
      } else {
        // MODO MÓVIL / PANTALLA ESTRECHA (< 920px):
        // Hoja individual legible sin desbordamiento, conservando la misma curvatura 3D de 8 segmentos
        activeMode = "single-mobile";
        const sheetW = sheet.offsetWidth;
        const leafH = Math.min(sheet.offsetHeight, Math.max(window.innerHeight * 1.12, 680));

        let mesh;
        if (direction >= 0) {
          pageMount.innerHTML = incomingRawHtml;
          updateNavActiveStates(finalPath);
          updateFolioBar(finalPath);

          mesh = buildArticulatedMesh({
            sheetWidth: sheetW,
            sheetLeft: sheet.offsetLeft,
            sheetTop: sheet.offsetTop,
            leafHeight: leafH,
            leafWidth: sheetW,
            anchorLeft: 0,
            direction: 1,
            frontHtml: `<div style="padding:1rem;">${oldParts.fullHtml}</div>`,
            backHtml: buildEndpaperHtml("Pasando página..."),
            underPaneSide: null,
            underPaneHtml: "",
            revealSide: "full"
          });

          stage.appendChild(mesh.overlay);
          if (window.NHSfx) window.NHSfx.play("page-flip", FLIP_DURATION_MS / 1000);
          await animateCurlMesh(mesh, 1, false, true);
          mesh.overlay.remove();
        } else {
          // Retroceder en móvil: la hoja anterior cae curva desde la izquierda sobre la actual
          mesh = buildArticulatedMesh({
            sheetWidth: sheetW,
            sheetLeft: sheet.offsetLeft,
            sheetTop: sheet.offsetTop,
            leafHeight: leafH,
            leafWidth: sheetW,
            anchorLeft: 0,
            direction: 1,
            frontHtml: `<div style="padding:1rem;">${newParts.fullHtml}</div>`,
            backHtml: buildEndpaperHtml("Volviendo atrás..."),
            underPaneSide: null,
            underPaneHtml: "",
            revealSide: "full"
          });

          stage.appendChild(mesh.overlay);
          if (window.NHSfx) window.NHSfx.play("page-flip", FLIP_DURATION_MS / 1000);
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
