/* Formulario de crear/editar recuerdo: vista previa múltiple, validación de fotos y cola offline */
(function () {
  const ALLOWED_MIMES = new Set(["image/jpeg", "image/png", "image/webp", "image/gif"]);

  function uuid() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    return "op-" + Date.now() + "-" + Math.random().toString(16).slice(2);
  }

  function initMemoryForm() {
    const form = document.getElementById("memoryForm");
    if (!form || form.dataset.formBound === "1") return;
    form.dataset.formBound = "1";

    const mode = form.dataset.mode || "create";
    const maxMb = Number(form.dataset.maxPhotoMb || 10);
    const maxPhotos = Number(form.dataset.maxPhotos || 10);
    const opInput = document.getElementById("clientOperationId");
    if (opInput && !opInput.value) opInput.value = uuid();

    const fileInput = document.getElementById("memPhotos");
    const dropzone = document.getElementById("photoDropzone");
    const previewGrid = document.getElementById("photoPreviewGrid");
    const errorBox = document.getElementById("photoValidationError");
    const offlineNotice = document.getElementById("offlineFormNotice");

    let selectedEntries = []; // [{ file, caption, objectUrl }]

    function syncOfflineBanner() {
      if (offlineNotice && mode === "create") {
        offlineNotice.hidden = navigator.onLine;
      }
    }
    syncOfflineBanner();
    window.addEventListener("online", syncOfflineBanner);
    window.addEventListener("offline", syncOfflineBanner);

    function showPhotoError(msg) {
      if (!errorBox) return;
      errorBox.textContent = msg;
      errorBox.hidden = !msg;
    }

    function syncInputFileList() {
      if (!fileInput || typeof DataTransfer === "undefined") return;
      const dt = new DataTransfer();
      selectedEntries.forEach((entry) => dt.items.add(entry.file));
      fileInput.files = dt.files;
    }

    function renderPreviews() {
      if (!previewGrid) return;
      previewGrid.innerHTML = "";
      selectedEntries.forEach((entry, index) => {
        const card = document.createElement("div");
        card.className = "upload-preview-item";

        const img = document.createElement("img");
        img.src = entry.objectUrl;
        img.alt = entry.file.name;

        const captionInput = document.createElement("input");
        captionInput.type = "text";
        captionInput.name = "photo_captions";
        captionInput.className = "form-control";
        captionInput.style.minHeight = "36px";
        captionInput.style.fontSize = "0.84rem";
        captionInput.placeholder = "Pie de foto opcional";
        captionInput.value = entry.caption;
        captionInput.addEventListener("input", (e) => {
          entry.caption = e.target.value;
        });

        const foot = document.createElement("div");
        foot.style.display = "flex";
        foot.style.justifyContent = "space-between";
        foot.style.alignItems = "center";
        foot.style.gap = "0.35rem";

        const sizeLabel = document.createElement("small");
        sizeLabel.className = "muted";
        sizeLabel.textContent = `${(entry.file.size / (1024 * 1024)).toFixed(2)} MB`;

        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "btn btn-ghost btn-sm";
        removeBtn.style.color = "var(--color-danger)";
        removeBtn.textContent = "Quitar";
        removeBtn.addEventListener("click", () => {
          URL.revokeObjectURL(entry.objectUrl);
          selectedEntries.splice(index, 1);
          syncInputFileList();
          renderPreviews();
        });

        foot.appendChild(sizeLabel);
        foot.appendChild(removeBtn);
        card.appendChild(img);
        card.appendChild(captionInput);
        card.appendChild(foot);
        previewGrid.appendChild(card);
      });
    }

    function addFiles(fileList) {
      showPhotoError("");
      const errors = [];
      for (const file of Array.from(fileList || [])) {
        if (selectedEntries.length >= maxPhotos) {
          errors.push(`Máximo ${maxPhotos} fotografías por recuerdo.`);
          break;
        }
        if (file.type && !ALLOWED_MIMES.has(file.type)) {
          errors.push(`"${file.name}" no tiene un formato de imagen soportado (usa JPG, PNG, WebP o GIF).`);
          continue;
        }
        if (file.size > maxMb * 1024 * 1024) {
          errors.push(`"${file.name}" supera los ${maxMb} MB máximos.`);
          continue;
        }
        selectedEntries.push({
          file,
          caption: "",
          objectUrl: URL.createObjectURL(file)
        });
      }
      if (errors.length) showPhotoError(errors.join(" "));
      syncInputFileList();
      renderPreviews();
    }

    if (fileInput) {
      fileInput.addEventListener("change", () => {
        if (fileInput.files && fileInput.files.length) {
          addFiles(fileInput.files);
        }
      });
    }

    if (dropzone) {
      ["dragenter", "dragover"].forEach((evt) => {
        dropzone.addEventListener(evt, (e) => {
          e.preventDefault();
          dropzone.classList.add("is-dragover");
        });
      });
      ["dragleave", "drop"].forEach((evt) => {
        dropzone.addEventListener(evt, (e) => {
          e.preventDefault();
          dropzone.classList.remove("is-dragover");
        });
      });
      dropzone.addEventListener("drop", (e) => {
        if (e.dataTransfer && e.dataTransfer.files) {
          addFiles(e.dataTransfer.files);
        }
      });
    }

    // Interceptar envío si no hay conexión (modo creación offline -> IndexedDB sync_queue)
    form.addEventListener("submit", async (e) => {
      if (mode !== "create" || navigator.onLine || !window.NHOfflineDB) return;
      e.preventDefault();

      const submitter = e.submitter;
      const submitAction = submitter && submitter.value === "draft" ? "draft" : form.elements["status"].value;
      const payload = {
        title: (form.elements["title"].value || "").trim(),
        event_date: form.elements["event_date"].value || "",
        description: (form.elements["description"].value || "").trim(),
        why_keep: (form.elements["why_keep"].value || "").trim(),
        photo_note: (form.elements["photo_note"].value || "").trim(),
        category_id: form.elements["category_id"].value || "",
        tags: (form.elements["tags"].value || "").trim(),
        status: submitAction,
        frame_style: form.elements["frame_style"].value || "classic"
      };

      if (!payload.title || !payload.event_date || !payload.description) {
        if (window.NHToast) window.NHToast("Completa título, fecha y descripción antes de guardar.");
        return;
      }

      const photosToStore = selectedEntries.map((entry) => ({
        name: entry.file.name,
        type: entry.file.type,
        blob: entry.file,
        caption: entry.caption || ""
      }));

      await window.NHOfflineDB.enqueueOperation({
        client_operation_id: opInput ? opInput.value : uuid(),
        type: "create_memory",
        payload,
        photos: photosToStore
      });

      if (window.NHToast) {
        window.NHToast("Recuerdo guardado localmente como pendiente de sincronizar.");
      }
      window.setTimeout(() => {
        window.location.href = "/recuerdos";
      }, 650);
    });
  }

  window.NHInitMemoryForm = initMemoryForm;
  document.addEventListener("DOMContentLoaded", initMemoryForm);
})();
