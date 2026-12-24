/* Gestor de sincronización read-write (cola con reintentos, prevención de duplicados y preservación de fotos locales) */
(function () {
  let syncing = false;

  function csrfToken() {
    const el = document.querySelector('meta[name="csrf-token"]');
    return el ? el.getAttribute("content") : "";
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
  }

  function formatShortTime(iso) {
    if (!iso) return "Sin sincronizar aún";
    try {
      return new Intl.DateTimeFormat("es-ES", {
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit"
      }).format(new Date(iso));
    } catch {
      return iso;
    }
  }

  async function refreshRemoteCache() {
    if (!navigator.onLine || !window.NHOfflineDB) return;
    try {
      const resp = await fetch("/api/v1/memories?per_page=40", { credentials: "same-origin" });
      if (!resp.ok) return;
      const data = await resp.json();
      if (Array.isArray(data.items)) {
        await window.NHOfflineDB.saveCachedMemories(data.items);
      }
      renderLastSyncLabels();
    } catch {
      // Fallo silencioso cuando no hay conectividad real
    }
  }

  async function renderLastSyncLabels() {
    if (!window.NHOfflineDB) return;
    const lastSync = await window.NHOfflineDB.getMeta("last_sync_at");
    const formatted = formatShortTime(lastSync);
    const feedBadge = document.getElementById("lastSyncBadge");
    if (feedBadge && lastSync) {
      feedBadge.textContent = `· Última sincronización: ${formatted}`;
    }
    const accountLabel = document.getElementById("accountLastSync");
    if (accountLabel) {
      accountLabel.textContent = `Última sincronización local: ${formatted}`;
    }
    const offlineText = document.getElementById("offlineLastSyncText");
    if (offlineText) {
      offlineText.textContent = `Última copia sincronizada: ${formatted}`;
    }
  }

  async function renderPendingUI() {
    if (!window.NHOfflineDB) return;
    const queue = await window.NHOfflineDB.listQueue();
    const pendingBadge = document.getElementById("pendingSyncCount");
    const syncNowBtn = document.getElementById("syncNowBtn");
    const connBar = document.getElementById("connectivityBar");
    const connText = document.getElementById("connectivityText");

    if (pendingBadge) {
      pendingBadge.hidden = queue.length === 0;
      pendingBadge.textContent = `${queue.length} pendiente${queue.length === 1 ? "" : "s"}`;
    }
    if (syncNowBtn) {
      syncNowBtn.hidden = queue.length === 0 || !navigator.onLine;
    }
    if (connBar && connText) {
      if (!navigator.onLine) {
        connBar.hidden = false;
        connBar.classList.remove("connectivity-bar--syncing");
        connText.textContent = "Sin conexión. Puedes leer los recuerdos guardados y crear recuerdos pendientes.";
      } else if (queue.length > 0) {
        connBar.hidden = false;
        connBar.classList.add("connectivity-bar--syncing");
        connText.textContent = syncing
          ? "Sincronizando recuerdos pendientes..."
          : `Conexión disponible: tienes ${queue.length} recuerdo(s) pendiente(s) por subir.`;
      } else {
        connBar.hidden = true;
      }
    }

    // Mostrar recuerdos pendientes claramente identificados en el muro
    const pendingSection = document.getElementById("pendingOfflineSection");
    const pendingGrid = document.getElementById("pendingOfflineGrid");
    if (pendingSection && pendingGrid) {
      if (queue.length === 0) {
        pendingSection.hidden = true;
        pendingGrid.innerHTML = "";
      } else {
        pendingSection.hidden = false;
        pendingGrid.innerHTML = queue
          .map((item) => {
            const p = item.payload || {};
            const photoCount = (item.photos || []).length;
            const statusText =
              item.status === "syncing"
                ? "Sincronizando..."
                : item.status === "error"
                ? `Error al subir (reintentos: ${item.retries})`
                : item.status === "conflict"
                ? "Requiere revisión de conflicto"
                : "Pendiente de sincronizar";
            return `
              <article class="memory-card memory-card--pending">
                <div class="memory-card__meta">
                  <span class="memory-card__date">${escapeHtml(p.event_date || "")}</span>
                  <span class="badge badge--pending">${escapeHtml(statusText)}</span>
                </div>
                <h3 class="memory-card__title">${escapeHtml(p.title || "Recuerdo sin título")}</h3>
                <p class="memory-card__excerpt">${escapeHtml(p.description || "")}</p>
                ${
                  photoCount > 0
                    ? `<p class="muted" style="font-size:0.84rem; margin:0 0 0.5rem;">${photoCount} fotografía(s) protegidas localmente en este dispositivo.</p>`
                    : ""
                }
                ${
                  item.last_error
                    ? `<p style="font-size:0.82rem; color:var(--color-danger); margin:0 0 0.5rem;">${escapeHtml(item.last_error)}</p>`
                    : ""
                }
                <div class="memory-card__footer">
                  <small class="muted">Guardado local · ${formatShortTime(item.created_at)}</small>
                  <button type="button" class="btn btn-sm btn-sage" data-trigger-sync>Reintentar</button>
                </div>
              </article>
            `;
          })
          .join("");
      }
    }

    // Mostrar cola detallada en Mi Cuenta
    const accountList = document.getElementById("accountSyncQueueList");
    if (accountList) {
      if (queue.length === 0) {
        accountList.innerHTML = '<p class="muted" style="margin:0;">Todo está sincronizado. No hay operaciones pendientes en este dispositivo.</p>';
      } else {
        accountList.innerHTML = queue
          .map((item) => {
            const p = item.payload || {};
            return `
              <div class="paper-surface paper-surface--butter" style="padding:0.8rem 0.95rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap;">
                  <strong>${escapeHtml(p.title || "Sin título")}</strong>
                  <span class="badge badge--pending">${escapeHtml(item.status)}</span>
                </div>
                <small class="muted" style="display:block;">ID operación: ${escapeHtml(item.client_operation_id.slice(0, 12))} · Fotos locales: ${(item.photos || []).length}</small>
                ${item.last_error ? `<small style="display:block; color:var(--color-danger);">${escapeHtml(item.last_error)}</small>` : ""}
                <div style="display:flex; gap:0.5rem; margin-top:0.5rem;">
                  <button type="button" class="btn btn-sm btn-sage" data-trigger-sync>Sincronizar</button>
                  <button type="button" class="btn btn-sm btn-ghost" data-discard-op="${escapeHtml(item.client_operation_id)}" style="color:var(--color-danger);">Descartar copia local</button>
                </div>
              </div>
            `;
          })
          .join("");
      }
    }

    // Si estamos en /offline, pintar recuerdos descargados previamente
    const offlineWrap = document.getElementById("offlineCachedMemories");
    const offlineGrid = document.getElementById("offlineCachedGrid");
    if (offlineWrap && offlineGrid) {
      const cached = await window.NHOfflineDB.getCachedMemories();
      if (cached.length > 0) {
        offlineWrap.hidden = false;
        offlineGrid.innerHTML = cached
          .map(
            (m) => `
          <article class="memory-card">
            <div class="memory-card__meta">
              <span class="memory-card__date">${escapeHtml(m.event_date || "")}</span>
              <span class="badge badge--ivory">Copia offline</span>
            </div>
            <h3 class="memory-card__title">${escapeHtml(m.title)}</h3>
            <p class="memory-card__excerpt">${escapeHtml(m.description)}</p>
            <div class="memory-card__footer">
              <small class="muted">${escapeHtml(m.author ? m.author.display_name : "")}</small>
              <a href="/recuerdos/${m.id}" class="btn btn-sm btn-ghost">Abrir</a>
            </div>
          </article>
        `
          )
          .join("");
      }
    }
  }

  async function syncQueue() {
    if (syncing || !navigator.onLine || !window.NHOfflineDB) return;
    const isAuthenticated = document.body.dataset.authenticated === "true";
    const queue = await window.NHOfflineDB.listQueue();
    if (queue.length === 0) {
      await renderPendingUI();
      return;
    }
    if (!isAuthenticated) {
      if (window.NHToast) {
        window.NHToast("Inicia sesión para sincronizar tus recuerdos pendientes.");
      }
      return;
    }

    syncing = true;
    await renderPendingUI();
    let syncedCount = 0;

    for (const item of queue) {
      item.status = "syncing";
      await window.NHOfflineDB.updateQueueItem(item);
      await renderPendingUI();

      try {
        const formData = new FormData();
        const p = item.payload || {};
        formData.append("client_operation_id", item.client_operation_id);
        formData.append("title", p.title || "");
        formData.append("event_date", p.event_date || "");
        formData.append("description", p.description || "");
        formData.append("why_keep", p.why_keep || "");
        formData.append("photo_note", p.photo_note || "");
        formData.append("category_id", p.category_id || "");
        formData.append("tags", p.tags || "");
        formData.append("status", p.status || "published");
        formData.append("frame_style", p.frame_style || "classic");

        for (const photo of item.photos || []) {
          if (photo && photo.blob) {
            formData.append("photos", photo.blob, photo.name || "foto.jpg");
            formData.append("photo_captions", photo.caption || "");
          }
        }

        const response = await fetch("/api/v1/memories/sync", {
          method: "POST",
          headers: { "X-CSRFToken": csrfToken() },
          credentials: "same-origin",
          body: formData
        });

        if (response.ok) {
          // Sincronizado (201 creado o 200 deduplicado): ya es seguro retirar de la cola local
          await window.NHOfflineDB.removeQueueItem(item.client_operation_id);
          syncedCount += 1;
        } else {
          // Conservar intacta la copia local y sus fotografías en caso de fallo
          let errMsg = `El servidor devolvió estado ${response.status}.`;
          try {
            const body = await response.json();
            if (body.error) errMsg = body.error;
          } catch {}
          item.status = response.status === 409 ? "conflict" : "error";
          item.retries = (item.retries || 0) + 1;
          item.last_error = errMsg;
          await window.NHOfflineDB.updateQueueItem(item);
        }
      } catch (networkErr) {
        item.status = "error";
        item.retries = (item.retries || 0) + 1;
        item.last_error = "Conexión interrumpida. Tu recuerdo y sus fotos siguen a salvo en este dispositivo.";
        await window.NHOfflineDB.updateQueueItem(item);
      }
    }

    syncing = false;
    await refreshRemoteCache();
    await renderPendingUI();

    if (syncedCount > 0) {
      if (typeof window.NHRefreshAmbientPhotos === "function") {
        window.NHRefreshAmbientPhotos();
      }
      if (window.NHToast) {
        window.NHToast(`${syncedCount} recuerdo(s) sincronizado(s) correctamente.`);
      }
      if (window.location.pathname === "/recuerdos") {
        window.setTimeout(() => window.location.reload(), 900);
      }
    }
  }

  window.NHSyncManager = {
    refreshRemoteCache,
    renderPendingUI,
    syncQueue
  };

  document.addEventListener("DOMContentLoaded", () => {
    renderLastSyncLabels();
    renderPendingUI();
    if (navigator.onLine) {
      refreshRemoteCache();
      syncQueue();
    }

    document.addEventListener("click", async (event) => {
      const trigger = event.target.closest("[data-trigger-sync], #syncNowBtn");
      if (trigger) {
        await syncQueue();
        return;
      }
      const discard = event.target.closest("[data-discard-op]");
      if (discard && window.NHOfflineDB) {
        const opId = discard.getAttribute("data-discard-op");
        if (opId && window.confirm("¿Seguro que quieres descartar esta copia local no sincronizada?")) {
          await window.NHOfflineDB.removeQueueItem(opId);
          await renderPendingUI();
        }
      }
    });

    window.addEventListener("online", () => {
      renderPendingUI();
      syncQueue();
    });
    window.addEventListener("offline", () => {
      renderPendingUI();
    });
  });
})();
