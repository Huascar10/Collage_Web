/* ==========================================================================
   NUESTRA HISTORIA — FASE 5
   Motor cinematográfico: El libro de los tres mosqueteros
   - Escena 1: Libro físico 3D cerrado con iluminación cálida y paralaje sutil
   - Escena 2: Apertura articulada por capas (cubierta rígida + guarda curva Page-Curl)
   - Escena 3: Prólogo narrativo + aparición progresiva y escritura manuscrita de
               Huáscar, Hallima y Melanie
   - Escena 4: Invitación a entrar + giro final integrado con el motor Page Flip
   - Sesiones limpias en sessionStorage (sin cookies invasivas), accesibilidad y Android
   ========================================================================== */
(function () {
  if (window.__NHStoryIntroInit) return;
  window.__NHStoryIntroInit = true;

  const SESSION_KEY = "nh_story_intro_seen_v1";
  const PUBLIC_ENTRY_PATHS = new Set(["/", "/recuerdos", "/historia", "/galeria", "/favoritos", "/sorprendeme"]);
  const AUTO_OPEN_DELAY_MS = 2800;
  const OPEN_COVER_DURATION_MS = 1750;
  const STORY_AUTO_TURN_DELAY_MS = 5200;

  let isActive = false;
  let currentScene = "idle";
  let runToken = 0;
  let timers = [];
  let rafId = null;
  let hasUserGesture = false;
  let isTurningPage = false;

  function normalizePath(pathname) {
    if (!pathname) return "/";
    return pathname.length > 1 && pathname.endsWith("/") ? pathname.slice(0, -1) : pathname;
  }

  function isReducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function readSessionSeen() {
    try {
      return window.sessionStorage.getItem(SESSION_KEY) === "1";
    } catch {
      return false;
    }
  }

  function markSessionSeen() {
    try {
      window.sessionStorage.setItem(SESSION_KEY, "1");
    } catch {}
  }

  function clearSessionSeen() {
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {}
  }

  function isSameOriginReferrer() {
    try {
      if (!document.referrer) return false;
      return new URL(document.referrer).origin === window.location.origin;
    } catch {
      return false;
    }
  }

  function hasExplicitReplayQuery() {
    try {
      const params = new URLSearchParams(window.location.search);
      return params.get("intro") === "1" || params.get("replay_intro") === "1";
    } catch {
      return false;
    }
  }

  function stripReplayQueryParam() {
    try {
      const url = new URL(window.location.href);
      if (url.searchParams.has("intro") || url.searchParams.has("replay_intro")) {
        url.searchParams.delete("intro");
        url.searchParams.delete("replay_intro");
        window.history.replaceState(window.history.state, "", url.pathname + url.search + url.hash);
      }
    } catch {}
  }

  function shouldShowIntroOnLoad() {
    if (hasExplicitReplayQuery()) return true;
    if (readSessionSeen()) return false;

    const path = normalizePath(window.location.pathname);
    if (path === "/") {
      // Si el visitante vino navegando internamente desde otra sección, no interrumpir
      if (isSameOriginReferrer()) {
        markSessionSeen();
        return false;
      }
      return true;
    }
    if (PUBLIC_ENTRY_PATHS.has(path) && !isSameOriginReferrer()) {
      return true;
    }
    return false;
  }

  function computeLayoutMode() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    if (w >= 860) return "spread";
    if (w >= 560 && h <= 540) return "spread";
    return "single";
  }

  function clearAllTimers() {
    timers.forEach((id) => window.clearTimeout(id));
    timers = [];
    if (rafId !== null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function schedule(fn, delayMs, token) {
    const id = window.setTimeout(() => {
      if (token !== runToken) return;
      fn();
    }, delayMs);
    timers.push(id);
    return id;
  }

  function canPlaySfxNow() {
    if (hasUserGesture) return true;
    try {
      if (navigator.userActivation && navigator.userActivation.hasBeenActive) return true;
    } catch {}
    return false;
  }

  function playPageFlipSfx(force = false) {
    if (!window.NHSfx) return;
    if (!force && !canPlaySfxNow()) return;
    try {
      window.NHSfx.play("page-flip");
    } catch {}
  }

  function setBackgroundInert(inert) {
    const selectors = [".site-header", "#contenido", ".site-footer", ".mobile-bottom-nav"];
    selectors.forEach((sel) => {
      const el = document.querySelector(sel);
      if (!el) return;
      if (inert) {
        el.setAttribute("inert", "");
      } else {
        el.removeAttribute("inert");
      }
    });
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  // Curva orgánica con peso real de cubierta dura (arranque suave, giro fluido, aterrizaje amortiguado)
  function easeHardcover(t) {
    const p = Math.min(1, Math.max(0, t));
    return p < 0.5
      ? 4 * p * p * p
      : 1 - Math.pow(-2 * p + 2, 3) / 2;
  }

  function easeOutQuart(t) {
    const p = Math.min(1, Math.max(0, t));
    return 1 - Math.pow(1 - p, 4);
  }

  function buildFlyleafFrontHtml() {
    return `
      <div class="nh-intro-flyleaf">
        <img src="/static/assets/branding/logo-symbol.png" alt="" class="nh-intro-flyleaf__logo">
        <p class="nh-intro-flyleaf__title">Nuestra Historia</p>
        <p class="nh-intro-flyleaf__sub">Prólogo · Los tres mosqueteros</p>
      </div>
    `;
  }

  function buildFlyleafBackHtml() {
    return `
      <div class="nh-page nh-page--left" style="width:100%; height:100%; box-sizing:border-box;">
        <img src="/static/assets/decorations/flowers-corner.png" alt="" class="nh-page__floral-corner nh-page__floral-corner--tl">
      </div>
    `;
  }

  document.addEventListener("DOMContentLoaded", () => {
    const overlay = document.getElementById("nhIntroOverlay");
    const bookRig = document.getElementById("nhIntroBookRig");
    const coverHinge = document.getElementById("nhIntroCoverHinge");
    const coverFrontShade = document.getElementById("nhIntroCoverFrontShade");
    const coverBackShade = document.getElementById("nhIntroCoverBackShade");
    const openShadow = document.getElementById("nhIntroOpenShadow");
    const leftBoard = document.getElementById("nhBookLeftBoard");
    const spine3d = document.getElementById("nhBookSpine3d");
    const foreedge = document.getElementById("nhBookForeedge");
    const bottomedge = document.getElementById("nhBookBottomedge");
    const bookPaper = document.getElementById("nhIntroBookPaper");
    const sceneStory = document.getElementById("nhIntroSceneStory");
    const sceneInvitation = document.getElementById("nhIntroSceneInvitation");
    const nextPageBtn = document.getElementById("nhIntroNextPageBtn");
    const prevPageBtn = document.getElementById("nhIntroPrevPageBtn");
    const prevPageBtnMobile = document.getElementById("nhIntroPrevPageBtnMobile");
    const enterBtn = document.getElementById("nhIntroEnterBtn");
    const reducedEnterBtn = document.getElementById("nhIntroReducedEnterBtn");
    const skipBtn = document.getElementById("nhIntroSkipBtn");
    const musicHintBtn = document.getElementById("nhIntroMusicHint");
    const triadConnector = overlay ? overlay.querySelector(".nh-triad-connector") : null;
    const hintText = document.getElementById("nhIntroHintText");

    if (!overlay || !bookRig || !coverHinge || !bookPaper) {
      document.documentElement.classList.remove("nh-intro-pending");
      return;
    }

    // Registrar primer gesto del usuario para habilitar audio de papel sin avisos de autoplay
    const markGesture = () => {
      hasUserGesture = true;
    };
    document.addEventListener("pointerdown", markGesture, { capture: true, passive: true });
    document.addEventListener("keydown", markGesture, { capture: true, passive: true });

    function setActiveDot(step) {
      overlay.querySelectorAll("[data-intro-dot]").forEach((dot) => {
        dot.classList.toggle("is-active", Number(dot.getAttribute("data-intro-dot")) === step);
      });
    }

    function setHint(text) {
      if (!hintText) return;
      hintText.textContent = text || "";
      hintText.style.opacity = text ? "0.86" : "0";
    }

    function applyRestingLayoutTransform(sceneName) {
      const layout = computeLayoutMode();
      overlay.dataset.layout = layout;

      if (sceneName === "closed") {
        bookRig.style.animation = "";
        bookRig.style.transform = "";
        coverHinge.style.transform = "rotateY(0deg) translateZ(1.5px)";
        coverHinge.style.opacity = "1";
        coverHinge.style.visibility = "visible";
      } else if (sceneName === "story" || sceneName === "invitation") {
        // En estado abierto en reposo usamos transformación neutra (none) para máxima nitidez
        // tipográfica y hit-testing nativo 100% fiable en todos los navegadores de escritorio y móvil
        bookRig.style.transform = "none";
        coverHinge.style.visibility = "hidden";
      }
    }

    function resetAllVisualStates() {
      clearAllTimers();
      isTurningPage = false;
      overlay.classList.remove("is-exiting", "is-skipping", "is-cover-past-half", "is-turning");
      bookPaper.querySelectorAll(".curl-overlay").forEach((el) => el.remove());

      if (sceneStory) sceneStory.hidden = false;
      if (sceneInvitation) sceneInvitation.hidden = true;
      if (triadConnector) triadConnector.classList.remove("is-visible");

      overlay.querySelectorAll(".nh-reveal-item, .nh-inv-reveal").forEach((el) => {
        el.classList.remove("is-revealed");
      });
      overlay.querySelectorAll(".nh-protagonist").forEach((card) => {
        card.classList.remove("is-shown", "is-writing");
      });
      if (nextPageBtn) nextPageBtn.classList.remove("is-ready");

      if (coverFrontShade) coverFrontShade.style.background = "transparent";
      if (coverBackShade) coverBackShade.style.background = "transparent";
      if (openShadow) openShadow.style.opacity = "0";
      if (leftBoard) leftBoard.style.opacity = "0";
      if (spine3d) spine3d.style.opacity = "1";
      if (foreedge) foreedge.style.opacity = "1";
      if (bottomedge) bottomedge.style.opacity = "1";
    }

    /* ======================================================================
       ESCENA 1: EL LIBRO CERRADO
       ====================================================================== */
    function startIntro(options = {}) {
      const token = ++runToken;
      isActive = true;
      currentScene = "closed";

      if (options.cleanUrl) {
        stripReplayQueryParam();
      }

      resetAllVisualStates();
      overlay.dataset.scene = "closed";
      overlay.hidden = false;
      applyRestingLayoutTransform("closed");

      document.documentElement.classList.remove("nh-intro-pending");
      document.documentElement.classList.add("nh-intro-active");
      document.body.classList.add("nh-intro-active");
      document.body.classList.remove("nh-intro-revealing");
      setBackgroundInert(true);

      setActiveDot(1);
      setHint("Toca el libro para abrirlo…");

      if (isReducedMotion()) {
        currentScene = "reduced";
        overlay.dataset.scene = "reduced";
        if (reducedEnterBtn) {
          schedule(() => reducedEnterBtn.focus({ preventScroll: true }), 60, token);
        }
        return;
      }

      // Auto-apertura elegante tras una breve contemplación de la portada
      schedule(() => {
        if (currentScene === "closed") {
          openPhysicalBook(false);
        }
      }, AUTO_OPEN_DELAY_MS, token);
    }

    /* ======================================================================
       ESCENA 2: APERTURA FÍSICA POR CAPAS (TAPA DURA + HOJA CURVA PAGE-CURL)
       ====================================================================== */
    function openPhysicalBook(userInitiated) {
      if (!isActive || currentScene !== "closed") return;
      const token = ++runToken;
      currentScene = "opening";
      overlay.dataset.scene = "opening";
      setActiveDot(2);
      setHint("Abriendo nuestras páginas…");

      const layout = computeLayoutMode();
      overlay.dataset.layout = layout;
      const isSpread = layout === "spread";

      // Medir ancho exacto de media página en coordenadas locales (sin distorsión 3D)
      const halfWidthPx = isSpread ? bookRig.offsetWidth * 0.5 : 0;

      // Cancelar animación de entrada CSS para tomar control 60fps fluido
      bookRig.style.animation = "none";

      let sfxFired = false;
      let flyleafPromise = null;
      let flyleafStarted = false;
      const startTime = performance.now();

      function launchFlyleafCurl() {
        if (flyleafStarted) return;
        flyleafStarted = true;
        if (!window.NHBookNav || typeof window.NHBookNav.runArticulatedTurn !== "function") {
          return;
        }
        const blockW = bookPaper.offsetWidth;
        const blockH = bookPaper.offsetHeight;

        if (isSpread) {
          flyleafPromise = window.NHBookNav.runArticulatedTurn(bookPaper, {
            blockWidth: blockW,
            blockLeft: 0,
            blockTop: 0,
            leafHeight: blockH,
            leafWidth: blockW * 0.5,
            anchorLeft: blockW * 0.5,
            direction: 1,
            frontHtml: buildFlyleafFrontHtml(),
            backHtml: buildFlyleafBackHtml(),
            underPaneSide: "left",
            underPaneHtml: window.NHBookNav.buildEndpaperHtml("Huáscar · Hallima · Melanie"),
            revealSide: "right",
            showSpineContact: true,
            isSingleMobile: false,
            durationMs: 1240
          });
        } else {
          flyleafPromise = window.NHBookNav.runArticulatedTurn(bookPaper, {
            blockWidth: blockW,
            blockLeft: 0,
            blockTop: 0,
            leafHeight: blockH,
            leafWidth: blockW,
            anchorLeft: 0,
            direction: 1,
            frontHtml: buildFlyleafFrontHtml(),
            backHtml: window.NHBookNav.buildEndpaperHtml("Prólogo · Los tres mosqueteros"),
            underPaneSide: null,
            underPaneHtml: "",
            revealSide: "full",
            showSpineContact: false,
            isSingleMobile: true,
            durationMs: 1020
          });
        }
      }

      function frame(now) {
        if (token !== runToken) return;
        const rawT = Math.min(1, (now - startTime) / OPEN_COVER_DURATION_MS);
        const rigT = easeOutQuart(Math.min(1, rawT / 0.86));
        const coverT = easeHardcover(Math.min(1, rawT / 0.92));

        // 1. Sonido real de papel sincronizado con el despegue de la cubierta
        if (!sfxFired && rawT >= 0.06) {
          sfxFired = true;
          playPageFlipSfx(Boolean(userInitiated));
        }

        // 2. Desplazamiento del libro cerrado al centro abierto + nivelación suave de inclinación 3D
        const tx = isSpread ? lerp(-halfWidthPx, 0, rigT) : 0;
        const rx = isSpread ? lerp(6.5, 0, rigT) : lerp(4.5, 0, rigT);
        const ry = isSpread ? lerp(12.5, 0, rigT) : lerp(9.5, 0, rigT);
        const rz = isSpread ? lerp(-0.9, 0, rigT) : lerp(-0.6, 0, rigT);
        bookRig.style.transform = `translateX(${tx.toFixed(2)}px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) rotateZ(${rz.toFixed(2)}deg)`;

        // 3. Levantamiento de la tapa dura desde la bisagra del lomo
        const maxAngle = isSpread ? 180 : 168;
        const coverAngle = maxAngle * coverT;
        coverHinge.style.transform = `rotateY(${(-coverAngle).toFixed(2)}deg) translateZ(1.5px)`;

        // En móvil vertical, la tapa se desvanece suavemente al pasar 108° para no obstruir la izquierda
        if (!isSpread) {
          const mobileCoverOpacity = coverAngle > 102 ? Math.max(0, 1 - (coverAngle - 102) / 56) : 1;
          coverHinge.style.opacity = mobileCoverOpacity.toFixed(3);
        }

        // 4. Iluminación dinámica sobre cubierta y sombra proyectada sobre las páginas interiores
        const rad = (Math.min(180, coverAngle) * Math.PI) / 180;
        const sinA = Math.sin(rad);

        if (coverFrontShade) {
          const dark = (sinA * 0.34).toFixed(3);
          coverFrontShade.style.background = `linear-gradient(90deg, rgba(64, 42, 24, ${dark}) 0%, rgba(64, 42, 24, ${(sinA * 0.16).toFixed(3)}) 68%, transparent 100%)`;
        }
        if (coverBackShade) {
          const backDark = (sinA * 0.30).toFixed(3);
          coverBackShade.style.background = `linear-gradient(270deg, rgba(64, 42, 24, ${backDark}) 0%, rgba(64, 42, 24, ${(sinA * 0.12).toFixed(3)}) 65%, transparent 100%)`;
        }
        if (openShadow) {
          const shadowOp = Math.max(0, Math.pow(1 - coverT, 1.15) * 0.86);
          openShadow.style.opacity = shadowOp.toFixed(3);
        }

        // 5. Transición orgánica del lomo cerrado al chasis abierto
        const closedEdgeOp = Math.max(0, 1 - rawT * 2.4);
        if (spine3d) spine3d.style.opacity = closedEdgeOp.toFixed(3);
        if (foreedge) foreedge.style.opacity = closedEdgeOp.toFixed(3);
        if (bottomedge) bottomedge.style.opacity = closedEdgeOp.toFixed(3);

        if (isSpread && coverAngle >= 84) {
          overlay.classList.add("is-cover-past-half");
          if (leftBoard) {
            const lbOp = Math.min(1, (coverAngle - 84) / 48);
            leftBoard.style.opacity = lbOp.toFixed(3);
          }
        }

        // 6. Lanzar la guarda curva flexible ligeramente desfasada tras la tapa dura
        if (rawT >= 0.30 && !flyleafStarted) {
          launchFlyleafCurl();
        }

        if (rawT < 1) {
          rafId = window.requestAnimationFrame(frame);
        } else {
          rafId = null;
          if (openShadow) openShadow.style.opacity = "0";
          const finishToStory = () => {
            if (token !== runToken) return;
            enterStoryScene();
          };
          if (flyleafPromise && typeof flyleafPromise.then === "function") {
            flyleafPromise.then(finishToStory).catch(finishToStory);
          } else {
            finishToStory();
          }
        }
      }

      rafId = window.requestAnimationFrame(frame);
    }

    /* ======================================================================
       ESCENA 3: LA HISTORIA DE LOS TRES MOSQUETEROS + PROTAGONISTAS
       ====================================================================== */
    function enterStoryScene(skipAutoTurn = false) {
      if (!isActive) return;
      const token = ++runToken;
      currentScene = "story";
      overlay.dataset.scene = "story";
      overlay.classList.add("is-cover-past-half");
      applyRestingLayoutTransform("story");

      if (sceneStory) sceneStory.hidden = false;
      if (sceneInvitation) sceneInvitation.hidden = true;
      setActiveDot(2);
      setHint("");

      // Reiniciar estado de revelación de Escena 3 por si venimos de «Ver protagonistas»
      sceneStory.querySelectorAll(".nh-reveal-item").forEach((el) => el.classList.remove("is-revealed"));
      sceneStory.querySelectorAll(".nh-protagonist").forEach((el) => el.classList.remove("is-shown", "is-writing"));
      if (triadConnector) triadConnector.classList.remove("is-visible");
      if (nextPageBtn) nextPageBtn.classList.remove("is-ready");

      const revealSchedule = [
        { sel: '[data-reveal="1"]', delay: 80 },
        { sel: '[data-reveal="2"]', delay: 260 },
        { sel: '[data-reveal="3"]', delay: 760 },
        { sel: '[data-reveal="4"]', delay: 1480 },
        { sel: '[data-reveal="5"]', delay: 1960 },
        { sel: '[data-reveal="6"]', delay: 2240 }
      ];

      revealSchedule.forEach((step) => {
        schedule(() => {
          sceneStory.querySelectorAll(step.sel).forEach((el) => el.classList.add("is-revealed"));
        }, step.delay, token);
      });

      // Aparición progresiva de HUÁSCAR -> HALLIMA -> MELANIE con efecto manuscrito en tinta
      const protagonists = [
        { slug: "huascar", showAt: 2200, writeAt: 2480 },
        { slug: "jalima",  showAt: 3180, writeAt: 3460 },
        { slug: "melanie", showAt: 4160, writeAt: 4440 }
      ];

      protagonists.forEach((p) => {
        schedule(() => {
          const card = sceneStory.querySelector(`[data-protagonist="${p.slug}"]`);
          if (card) card.classList.add("is-shown");
        }, p.showAt, token);

        schedule(() => {
          const card = sceneStory.querySelector(`[data-protagonist="${p.slug}"]`);
          if (card) card.classList.add("is-writing");
        }, p.writeAt, token);
      });

      // Mostrar conector punteado suave de los tres mosqueteros cuando aparecen las tarjetas
      schedule(() => {
        if (triadConnector) triadConnector.classList.add("is-visible");
      }, 2500, token);

      // Mostrar sugerencia suave para pasar a la última página
      schedule(() => {
        if (nextPageBtn) nextPageBtn.classList.add("is-ready");
        setHint("Pasa la página para continuar");
      }, 5320, token);

      // Avance cinematográfico automático tras una pausa generosa de lectura
      if (!skipAutoTurn) {
        const tryAutoAdvance = () => {
          if (token !== runToken || currentScene !== "story" || isTurningPage) return;
          // No interrumpir si el usuario tiene abierto el panel de música
          if (window.NHMusicPlayer && typeof window.NHMusicPlayer.isPopoverOpen === "function" && window.NHMusicPlayer.isPopoverOpen()) {
            schedule(tryAutoAdvance, 2400, token);
            return;
          }
          turnStoryToInvitation(false);
        };
        schedule(tryAutoAdvance, 5320 + STORY_AUTO_TURN_DELAY_MS, token);
      }
    }

    /* ======================================================================
       GIRO DE PÁGINA 3D ENTRE ESCENA 3 Y ESCENA 4 (USANDO MOTOR PAGE-CURL)
       ====================================================================== */
    async function turnStoryToInvitation(userInitiated) {
      if (!isActive || currentScene !== "story" || isTurningPage) return;
      const token = ++runToken;
      isTurningPage = true;
      setHint("Pasando página…");

      const layout = computeLayoutMode();
      const isSpread = layout === "spread";

      // Capturar vistas antes de intercambiar al spread de invitación
      const oldLeftEl = sceneStory.querySelector("[data-intro-left]");
      const oldRightEl = sceneStory.querySelector("[data-intro-right]");
      const newLeftEl = sceneInvitation.querySelector("[data-intro-left]");
      const oldLeftHtml = oldLeftEl ? oldLeftEl.outerHTML : "";
      const oldRightHtml = oldRightEl ? oldRightEl.outerHTML : "";
      const oldFullHtml = sceneStory.innerHTML;
      const newLeftHtml = newLeftEl ? newLeftEl.outerHTML : "";

      // Preparar Escena 4 lista debajo del giro
      sceneInvitation.querySelectorAll(".nh-inv-reveal").forEach((el) => el.classList.remove("is-revealed"));
      sceneStory.hidden = true;
      sceneInvitation.hidden = false;

      if (window.NHBookNav && typeof window.NHBookNav.runArticulatedTurn === "function") {
        const blockW = bookPaper.offsetWidth;
        const blockH = bookPaper.offsetHeight;
        overlay.classList.add("is-turning");
        playPageFlipSfx(Boolean(userInitiated));

        try {
          if (isSpread) {
            await window.NHBookNav.runArticulatedTurn(bookPaper, {
              blockWidth: blockW,
              blockLeft: 0,
              blockTop: 0,
              leafHeight: blockH,
              leafWidth: blockW * 0.5,
              anchorLeft: blockW * 0.5,
              direction: 1,
              frontHtml: oldRightHtml,
              backHtml: newLeftHtml,
              underPaneSide: "left",
              underPaneHtml: oldLeftHtml,
              revealSide: "right",
              showSpineContact: true,
              isSingleMobile: false,
              durationMs: 1280
            });
          } else {
            await window.NHBookNav.runArticulatedTurn(bookPaper, {
              blockWidth: blockW,
              blockLeft: 0,
              blockTop: 0,
              leafHeight: blockH,
              leafWidth: blockW,
              anchorLeft: 0,
              direction: 1,
              frontHtml: `<div class="nh-spread nh-spread--story" style="height:100%;">${oldFullHtml}</div>`,
              backHtml: window.NHBookNav.buildEndpaperHtml("Un paso más hacia nuestros recuerdos"),
              underPaneSide: null,
              underPaneHtml: "",
              revealSide: "full",
              showSpineContact: false,
              isSingleMobile: true,
              durationMs: 1080
            });
          }
        } catch {}
      }

      if (token !== runToken) return;
      overlay.classList.remove("is-turning");
      isTurningPage = false;
      enterInvitationScene();
    }

    async function turnInvitationBackToStory() {
      if (!isActive || currentScene !== "invitation" || isTurningPage) return;
      const token = ++runToken;
      isTurningPage = true;
      setHint("Volviendo a los protagonistas…");

      const layout = computeLayoutMode();
      const isSpread = layout === "spread";

      const oldLeftEl = sceneInvitation.querySelector("[data-intro-left]");
      const oldRightEl = sceneInvitation.querySelector("[data-intro-right]");
      const storyRightEl = sceneStory.querySelector("[data-intro-right]");
      const oldLeftHtml = oldLeftEl ? oldLeftEl.outerHTML : "";
      const oldRightHtml = oldRightEl ? oldRightEl.outerHTML : "";

      // Asegurar que la escena 3 ya esté revelada para verla limpia al voltear atrás
      sceneStory.querySelectorAll(".nh-reveal-item").forEach((el) => el.classList.add("is-revealed"));
      sceneStory.querySelectorAll(".nh-protagonist").forEach((el) => el.classList.add("is-shown", "is-writing"));
      if (nextPageBtn) nextPageBtn.classList.add("is-ready");
      const storyRightHtml = storyRightEl ? storyRightEl.outerHTML : "";
      const storyFullHtml = sceneStory.innerHTML;

      if (window.NHBookNav && typeof window.NHBookNav.runArticulatedTurn === "function") {
        const blockW = bookPaper.offsetWidth;
        const blockH = bookPaper.offsetHeight;
        overlay.classList.add("is-turning");
        playPageFlipSfx(true);

        if (isSpread) {
          sceneInvitation.hidden = true;
          sceneStory.hidden = false;
          try {
            await window.NHBookNav.runArticulatedTurn(bookPaper, {
              blockWidth: blockW,
              blockLeft: 0,
              blockTop: 0,
              leafHeight: blockH,
              leafWidth: blockW * 0.5,
              anchorLeft: blockW * 0.5,
              direction: -1,
              frontHtml: oldLeftHtml,
              backHtml: storyRightHtml,
              underPaneSide: "right",
              underPaneHtml: oldRightHtml,
              revealSide: "left",
              showSpineContact: true,
              isSingleMobile: false,
              durationMs: 1220
            });
          } catch {}
        } else {
          try {
            await window.NHBookNav.runArticulatedTurn(bookPaper, {
              blockWidth: blockW,
              blockLeft: 0,
              blockTop: 0,
              leafHeight: blockH,
              leafWidth: blockW,
              anchorLeft: 0,
              direction: 1,
              frontHtml: `<div class="nh-spread nh-spread--story" style="height:100%;">${storyFullHtml}</div>`,
              backHtml: window.NHBookNav.buildEndpaperHtml("Los tres mosqueteros"),
              underPaneSide: null,
              underPaneHtml: "",
              revealSide: "full",
              showSpineContact: false,
              reverseTimeline: true,
              isSingleMobile: true,
              durationMs: 1020
            });
          } catch {}
          sceneInvitation.hidden = true;
          sceneStory.hidden = false;
        }
      } else {
        sceneInvitation.hidden = true;
        sceneStory.hidden = false;
      }

      if (token !== runToken) return;
      overlay.classList.remove("is-turning");
      isTurningPage = false;
      currentScene = "story";
      overlay.dataset.scene = "story";
      setActiveDot(2);
      setHint("Pasa la página para continuar");
    }

    /* ======================================================================
       ESCENA 4: LA INVITACIÓN A ENTRAR
       ====================================================================== */
    function enterInvitationScene() {
      if (!isActive) return;
      const token = ++runToken;
      currentScene = "invitation";
      overlay.dataset.scene = "invitation";
      applyRestingLayoutTransform("invitation");
      if (sceneStory) sceneStory.hidden = true;
      if (sceneInvitation) sceneInvitation.hidden = false;

      setActiveDot(3);
      setHint("Nuestro álbum te espera al abrir esta página");

      const steps = [
        { sel: '[data-inv-reveal="1"]', delay: 70 },
        { sel: '[data-inv-reveal="2"]', delay: 200 },
        { sel: '[data-inv-reveal="3"]', delay: 420 },
        { sel: '[data-inv-reveal="4"]', delay: 600 },
        { sel: '[data-inv-reveal="5"]', delay: 800 }
      ];

      steps.forEach((st) => {
        schedule(() => {
          sceneInvitation.querySelectorAll(st.sel).forEach((el) => el.classList.add("is-revealed"));
        }, st.delay, token);
      });

      schedule(() => {
        if (enterBtn && document.activeElement !== skipBtn) {
          enterBtn.focus({ preventScroll: true });
        }
      }, 920, token);
    }

    /* ======================================================================
       TRANSICIÓN CINEMATOGRÁFICA FINAL: «ABRIR NUESTRA HISTORIA →»
       ====================================================================== */
    async function enterMainStory() {
      if (!isActive || isTurningPage) return;
      const token = ++runToken;
      isTurningPage = true;
      currentScene = "exiting";
      markSessionSeen();

      if (isReducedMotion()) {
        finishAndCleanup(false);
        return;
      }

      document.body.classList.add("nh-intro-revealing");
      setHint("");

      const layout = computeLayoutMode();
      const isSpread = layout === "spread";

      // Sonido real de pasar página en el clic de entrada (siempre con gesto válido)
      playPageFlipSfx(true);

      if (window.NHBookNav && typeof window.NHBookNav.runArticulatedTurn === "function" && sceneInvitation && !sceneInvitation.hidden) {
        const blockW = bookPaper.offsetWidth;
        const blockH = bookPaper.offsetHeight;
        overlay.classList.add("is-turning");
        overlay.dataset.scene = "exiting";
        const invLeftEl = sceneInvitation.querySelector("[data-intro-left]");
        const invRightEl = sceneInvitation.querySelector("[data-intro-right]");
        const invLeftHtml = invLeftEl ? invLeftEl.outerHTML : "";
        const invRightHtml = invRightEl ? invRightEl.outerHTML : "";
        const invFullHtml = sceneInvitation.innerHTML;

        // Preparar un cálido destello de papel bajo la hoja que se gira hacia la app real
        const underWelcomeHint = `
          <div class="nh-intro-flyleaf" style="background-color:#FFFCEF;">
            <img src="/static/assets/branding/logo-symbol.png" alt="" class="nh-intro-flyleaf__logo" style="opacity:0.42;">
            <p class="nh-intro-flyleaf__title">Bienvenidos</p>
            <p class="nh-intro-flyleaf__sub">Nuestra Historia</p>
          </div>
        `;

        let exitClassAdded = false;
        try {
          await window.NHBookNav.runArticulatedTurn(bookPaper, {
            blockWidth: blockW,
            blockLeft: 0,
            blockTop: 0,
            leafHeight: blockH,
            leafWidth: isSpread ? blockW * 0.5 : blockW,
            anchorLeft: isSpread ? blockW * 0.5 : 0,
            direction: 1,
            frontHtml: isSpread ? invRightHtml : `<div class="nh-spread nh-spread--invitation" style="height:100%;">${invFullHtml}</div>`,
            backHtml: underWelcomeHint,
            underPaneSide: isSpread ? "left" : null,
            underPaneHtml: isSpread ? invLeftHtml : "",
            revealSide: isSpread ? "right" : "full",
            showSpineContact: isSpread,
            isSingleMobile: !isSpread,
            durationMs: 1120,
            onProgress(rawT) {
              if (!exitClassAdded && rawT >= 0.44) {
                exitClassAdded = true;
                overlay.classList.add("is-exiting");
              }
            }
          });
        } catch {
          overlay.classList.add("is-exiting");
        }
      } else {
        overlay.classList.add("is-exiting");
      }

      if (token !== runToken) return;
      schedule(() => finishAndCleanup(true), 260, token);
    }

    function skipIntro() {
      if (!isActive) return;
      const token = ++runToken;
      currentScene = "skipping";
      isTurningPage = false;
      clearAllTimers();
      markSessionSeen();

      if (isReducedMotion()) {
        finishAndCleanup(false);
        return;
      }

      document.body.classList.add("nh-intro-revealing");
      overlay.classList.add("is-skipping");
      schedule(() => finishAndCleanup(true), 380, token);
    }

    function finishAndCleanup(restoreFocus) {
      clearAllTimers();
      isActive = false;
      isTurningPage = false;
      currentScene = "done";

      overlay.hidden = true;
      overlay.classList.remove("is-exiting", "is-skipping", "is-cover-past-half", "is-turning");
      overlay.dataset.scene = "done";
      bookPaper.querySelectorAll(".curl-overlay").forEach((el) => el.remove());

      document.documentElement.classList.remove("nh-intro-pending", "nh-intro-active");
      document.body.classList.remove("nh-intro-active", "nh-intro-revealing");
      setBackgroundInert(false);

      if (restoreFocus) {
        const mainHeading = document.querySelector("#bookPageContent h1, #contenido");
        if (mainHeading instanceof HTMLElement) {
          if (!mainHeading.hasAttribute("tabindex")) {
            mainHeading.setAttribute("tabindex", "-1");
          }
          mainHeading.focus({ preventScroll: true });
        }
      }
    }

    /* ======================================================================
       INTERACCIONES, PARALAJE SUTIL EN ESCRITORIO Y RESPONSIVE
       ====================================================================== */
    coverHinge.addEventListener("click", () => {
      hasUserGesture = true;
      openPhysicalBook(true);
    });

    coverHinge.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        hasUserGesture = true;
        openPhysicalBook(true);
      }
    });

    if (nextPageBtn) {
      nextPageBtn.addEventListener("click", () => {
        hasUserGesture = true;
        turnStoryToInvitation(true);
      });
    }

    if (prevPageBtn) {
      prevPageBtn.addEventListener("click", () => {
        hasUserGesture = true;
        turnInvitationBackToStory();
      });
    }

    if (prevPageBtnMobile) {
      prevPageBtnMobile.addEventListener("click", () => {
        hasUserGesture = true;
        turnInvitationBackToStory();
      });
    }

    if (enterBtn) {
      enterBtn.addEventListener("click", () => {
        hasUserGesture = true;
        enterMainStory();
      });
    }

    if (reducedEnterBtn) {
      reducedEnterBtn.addEventListener("click", () => {
        hasUserGesture = true;
        markSessionSeen();
        finishAndCleanup(true);
      });
    }

    if (skipBtn) {
      skipBtn.addEventListener("click", () => {
        hasUserGesture = true;
        skipIntro();
      });
    }

    // El botón discreto «Música» junto al vinilo abre directamente el único reproductor global
    if (musicHintBtn) {
      musicHintBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        hasUserGesture = true;
        const soundTrigger = document.getElementById("soundDockTrigger");
        if (soundTrigger) soundTrigger.click();
      });
    }

    // Tecla Escape para saltar de forma accesible (sin interferir con el popover del reproductor)
    document.addEventListener("keydown", (e) => {
      if (!isActive || e.key !== "Escape") return;
      if (window.NHMusicPlayer && typeof window.NHMusicPlayer.isPopoverOpen === "function" && window.NHMusicPlayer.isPopoverOpen()) {
        return;
      }
      e.preventDefault();
      skipIntro();
    });

    // Paralaje táctil/visual muy sutil con el puntero en escritorio mientras el libro está cerrado
    const hasFinePointer = Boolean(window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches);
    if (hasFinePointer) {
      overlay.addEventListener("pointermove", (e) => {
        if (!isActive || currentScene !== "closed" || isReducedMotion()) return;
        const layout = computeLayoutMode();
        if (layout !== "spread") return;
        const nx = (e.clientX / Math.max(1, window.innerWidth)) * 2 - 1;
        const ny = (e.clientY / Math.max(1, window.innerHeight)) * 2 - 1;
        const rx = 6.5 - ny * 2.2;
        const ry = 12.5 + nx * 3.4;
        bookRig.style.animation = "none";
        bookRig.style.transform = `translateX(calc(var(--ib-page-w) * -0.5)) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) rotateZ(-0.9deg)`;
      }, { passive: true });
    }

    // Adaptación inmediata ante rotación de pantalla Android (vertical <-> horizontal)
    let resizeDebounce = null;
    window.addEventListener("resize", () => {
      if (!isActive) return;
      window.clearTimeout(resizeDebounce);
      resizeDebounce = window.setTimeout(() => {
        if (!isActive || currentScene === "opening" || isTurningPage) return;
        applyRestingLayoutTransform(currentScene);
      }, 90);
    }, { passive: true });

    // Botón opcional en el pie de página para revivir la apertura del libro bajo demanda
    document.addEventListener("click", (e) => {
      const trigger = e.target.closest("[data-replay-intro]");
      if (!trigger) return;
      e.preventDefault();
      hasUserGesture = true;
      startIntro({ cleanUrl: false });
    });

    // API pública limpia para control, pruebas y re-apertura bajo demanda
    window.NHStoryIntro = {
      isActive: () => isActive,
      scene: () => currentScene,
      hasSeenInSession: readSessionSeen,
      openBook: () => openPhysicalBook(true),
      goToInvitation: () => turnStoryToInvitation(true),
      enterApp: () => enterMainStory(),
      skip: () => skipIntro(),
      replay: () => startIntro({ cleanUrl: false }),
      resetSession: clearSessionSeen,
      sessionKey: SESSION_KEY
    };

    // Arranque automático únicamente en nueva sesión/visita en ruta elegible
    if (shouldShowIntroOnLoad()) {
      startIntro({ cleanUrl: hasExplicitReplayQuery() });
    } else {
      document.documentElement.classList.remove("nh-intro-pending");
    }
  });
})();
